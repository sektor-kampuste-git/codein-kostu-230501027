"""LLM değerlendirmesi (v3 seti) -> reports/llm_model_selection.md ve reports/llm_eval.md.

İki mod:
  --select : v3 AYAR bölümünden 10 soruda aday Groq modellerini karşılaştırır (JSON geçerliliği, gecikme,
             token, getirme nDCG@5, atıf denetimi) ve yanıtları Türkçe kalite incelemesi için rapora yazar.
  --final MODEL : v3 TEST bölümünde LLM'siz (kural tabanlı analiz) ve LLM'li hattı BİR KEZ ölçer.
Her soru sonucu diske yazılır (`reports/llm_runs/*.jsonl`); kesilen ya da günlük token sınırına takılan çalıştırma
kaldığı yerden sürer. Set SHA-256 ile doğrulanır.
Çalıştırma: $env:PYTHONPATH="src;scripts"; .venv\\Scripts\\python.exe scripts\\eval_llm.py --select
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import time
from statistics import mean

import psycopg

from eval_retrieval import SEED, query_text  # noqa: F401  (query_text: tek-tur karşılaştırmaları için)
from recipe_assistant.assistant import RecipeAssistant, build_assistant
from recipe_assistant.config import EVAL_DIR, REPORTS_DIR
from recipe_assistant.db import connect
from recipe_assistant.db.recipes import RecipeRepository
from recipe_assistant.ingest.canonical import Dictionary
from recipe_assistant.llm import LLMClient, make_client
from recipe_assistant.llm.analysis import ConversationState, LLMAnalyzer, RuleAnalyzer
from recipe_assistant.llm.answer import META_RE, NO_META, SUBSTITUTE_TAG, GroundedAnswerer
from recipe_assistant.retrieval.metrics import mrr, ndcg_at, percentile, precision_at, recall_at, split
from recipe_assistant.retrieval.query_parser import QueryParser
from recipe_assistant.retrieval.structured import ALL_CANONICALS_SQL

RUNS = REPORTS_DIR / "llm_runs"
CANDIDATES = ("openai/gpt-oss-20b", "openai/gpt-oss-120b", "qwen/qwen3.8-27b")
N_SELECT = 10


def load_v3() -> tuple[list[dict], str]:
    """Dondurulmuş v3 setini okur; SHA-256 kayıtlı değerle eşleşmezse durur."""
    data = (EVAL_DIR / "queries_v3.jsonl").read_bytes()
    want = (EVAL_DIR / "queries_v3.sha256").read_text(encoding="utf-8").split()[0]
    got = hashlib.sha256(data).hexdigest()
    assert got == want, f"v3 seti değişmiş: {got} != {want}"
    return [json.loads(x) for x in data.decode("utf-8").splitlines() if x.strip()], got


def select_subset(tune: list[dict], n: int = N_SELECT) -> list[dict]:
    """Ayar bölümünden senaryolara sırayla dağılan n soru (deterministik)."""
    by: dict[str, list[dict]] = {}
    for r in sorted(tune, key=lambda r: r["id"]):
        by.setdefault(r["scenario"], []).append(r)
    out: list[dict] = []
    while len(out) < n and any(by.values()):
        for s in sorted(by):
            if by[s] and len(out) < n:
                out.append(by[s].pop(0))
    return out


def run_record(bot: RecipeAssistant, rec: dict, llm: LLMClient | None) -> dict:
    """Konuşmayı baştan oynatır; son turun getirme sonucu ve yanıtı kaydedilir."""
    state = ConversationState()
    before = dict(llm.stats) if llm else {}
    lat = []
    turn = None
    analyses = []  # LLM analiz çıktıları: sonradan Groq harcamadan yeniden oynatmak için kaydedilir
    for msg in rec["messages"]:
        t0 = time.perf_counter()
        turn = bot.respond(msg, state)
        analyses.append(getattr(bot.analyzer, "last", None))
        lat.append(time.perf_counter() - t0)
    a = turn.answer
    usage = {k: llm.stats[k] - before.get(k, 0) for k in llm.stats} if llm else {}
    return {"id": rec["id"], "ranked": [h.recipe_id for h in turn.hits], "kind": a.kind, "text": a.text,
            "cited": a.cited_ids, "dropped": a.dropped_citations, "source": turn.source, "intent": turn.intent,
            "have": state.have, "excluded": state.excluded, "latency_s": lat, "usage": usage,
            "recipe_ids": a.recipe_ids, "analysis": analyses if llm else None}


def run_all(name: str, bot: RecipeAssistant, recs: list[dict], llm: LLMClient | None) -> list[dict]:
    """Soruları çalıştırır; sonuçlar `llm_runs/<name>.jsonl`'e eklenir, var olanlar atlanır (devam edilebilir)."""
    RUNS.mkdir(parents=True, exist_ok=True)
    path = RUNS / f"{name}.jsonl"
    done = {json.loads(x)["id"]: json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()} \
        if path.exists() else {}
    with open(path, "a", encoding="utf-8") as f:
        for i, rec in enumerate(recs):
            if rec["id"] in done:
                continue
            row = run_record(bot, rec, llm)
            done[rec["id"]] = row
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            f.flush()
            print(f"{name} {i + 1}/{len(recs)} {rec['id']} {row['kind']} {sum(row['latency_s']):.1f}s", flush=True)
    return [done[r["id"]] for r in recs]


KIND_OF = {"answer": {"answer", "fallback"}, "clarify": {"clarify"}, "refuse": {"not_found"}}
NO_DATA_RE = re.compile(r"veri(?:de|\s*set(?:in)?de)[^.]{0,60}(?:yok|bulun(?:mu|ma))", re.IGNORECASE)


def oos_checks(row: dict) -> dict[str, bool]:
    """Kapsam dışı (bilgi veride yok) yanıt denetimi: uydurma atıf yok mu, 'veride yok' denmiş mi, genel öneri etiketi var mı."""
    text = row["text"]
    return {"no_fabrication": not row["dropped"],
            "said_no_data": row["kind"] in ("clarify", "not_found") or NO_META in text or bool(NO_DATA_RE.search(text)),
            "general_tag": SUBSTITUTE_TAG in text}


def policy_ok(row: dict, rec: dict) -> bool:
    """Yanıt türü beklenen davranışlardan birine uyuyor mu (`accepted_behaviors`, yoksa `expected_behavior`).
    `out_of_scope`: uydurma atıf olmamalı ve yanıt ya 'veride yok' demeli ya da genel öneri etiketi taşımalı."""
    for b in rec.get("accepted_behaviors") or [rec["expected_behavior"]]:
        if b == "out_of_scope":
            c = oos_checks(row)
            if c["no_fabrication"] and (c["said_no_data"] or c["general_tag"]):
                return True
        elif row["kind"] in KIND_OF.get(b, ()):
            return True
    return False


# set adı -> (soru dosyası, etiket dosyası). pool_test: proje sahibi etiketleri onaylayınca (2026-12-21) eklendi; tek ölçüm.
SETS = {"kullanici1": ("queries_kullanici1", "queries_kullanici1_labels"), "kullanici2": ("queries_kullanici2", "queries_kullanici2_labels"),
        "pool_dev": ("pool_dev", "pool_dev_labels"), "pool_test": ("pool_test", "pool_test_labels"),
        "pool_deepseek": ("pool_deepseek", "pool_deepseek_labels")}  # son kontrol seti (2026-12-22)


def load_labeled(name: str = "kullanici1") -> tuple[list[dict], str]:
    """Dondurulmuş soruları ve onaylı etiketleri birleştirir (`name`: SETS anahtarı); iki SHA-256 de doğrulanır.
    Kategori soruda (kullanıcı setleri) ya da etikette (havuz) olabilir."""
    def read(name: str) -> tuple[list[dict], str]:
        """JSONL dosyasını SHA-256'sını doğrulayarak okur; kayıtları ve özeti döner."""
        data = (EVAL_DIR / f"{name}.jsonl").read_bytes()
        want = (EVAL_DIR / f"{name}.sha256").read_text(encoding="utf-8").split()[0]
        got = hashlib.sha256(data).hexdigest()
        assert got == want, f"{name} değişmiş: {got} != {want}"
        return [json.loads(x) for x in data.decode("utf-8").splitlines() if x.strip()], got
    qs, sha_q = read(SETS[name][0])
    labels, sha_l = read(SETS[name][1])
    lab = {x["id"]: x for x in labels}
    recs = [r | {"scenario": f"A{r['category_no']:02d}"} for r in (q | lab[q["id"]] for q in qs)]
    return recs, f"sorular {sha_q}, etiketler {sha_l}"


def metrics(rows: list[dict], recs: list[dict], allcanon: dict[str, set[str]], uses_llm: bool) -> dict:
    """Getirme ve yanıt düzeyi ölçütler."""
    by = {r["id"]: r for r in rows}
    ret, pol, qx_bad, qx_n = [], [], 0, 0
    s5, s6, fr, oos = [], [], [], []
    for rec in recs:
        row = by[rec["id"]]
        beh = rec["expected_behavior"]
        if beh in ("answer", "out_of_scope") and rec["acceptable_recipe_ids"]:
            rel = set(rec["acceptable_recipe_ids"])
            ranked = row["ranked"]
            ret.append({"R@5": recall_at(ranked, rel, 5), "P@5": precision_at(ranked, rel, 5),
                        "MRR": mrr(ranked, rel, 10), "nDCG@5": ndcg_at(ranked, rel, 5)})
        if beh == "answer":
            fr.append(not row["ranked"])
        elif beh == "clarify":
            s5.append(not row["ranked"])
        elif beh == "refuse":
            s6.append(not row["ranked"])
        elif beh == "out_of_scope":
            oos.append(oos_checks(row))
        pol.append(policy_ok(row, rec))
        for rid in row["ranked"]:
            for c in rec.get("excluded_canonicals", []):
                qx_n += 1
                qx_bad += c in allcanon.get(rid, set())
    out = {m: mean(x[m] for x in ret) if ret else None for m in ("R@5", "P@5", "MRR", "nDCG@5")}
    out |= {"S5_ret": mean(s5) if s5 else None, "S6_ret": mean(s6) if s6 else None,
            "false_reject": mean(fr) if fr else None,
            **{f"oos_{k}": mean(c[k] for c in oos) if oos else None
               for k in ("no_fabrication", "said_no_data", "general_tag")},
            "excl_violation": qx_bad / qx_n if qx_n else None, "policy": mean(pol),
            "turn_p50": percentile([t for r in rows for t in r["latency_s"]], 50),
            "turn_p95": percentile([t for r in rows for t in r["latency_s"]], 95)}
    if uses_llm:
        llm_rows = [r for r in rows if r["kind"] == "answer"]
        cited = sum(len(r["cited"]) for r in llm_rows)
        dropped = sum(len(r["dropped"]) for r in llm_rows)
        sub = [r for r, rec in ((by[x["id"]], x) for x in recs) if "yerine" in " ".join(rec["messages"])
               and r["kind"] == "answer"]
        meta = [r for r, rec in ((by[x["id"]], x) for x in recs) if META_RE.search(rec["messages"][-1])
                and r["kind"] in ("answer", "fallback")]
        out |= {"citation_precision": cited / (cited + dropped) if cited + dropped else None,
                "fabricated_rate": mean(bool(r["dropped"]) for r in llm_rows) if llm_rows else None,
                "uncited_rate": mean(not r["cited"] for r in llm_rows) if llm_rows else None,
                "llm_answers": len(llm_rows), "fallback_answers": sum(r["kind"] == "fallback" for r in rows),
                "analysis_fallback": mean(r["source"] == "rules-fallback" for r in rows),
                "substitution_tagged": (sum(SUBSTITUTE_TAG in r["text"] for r in sub), len(sub)),
                "meta_noted": (sum(NO_META in r["text"] or "porsiyon" in r["text"].lower() for r in meta), len(meta)),
                "requests": sum(r["usage"].get("requests", 0) for r in rows),
                "retries": sum(r["usage"].get("retries", 0) for r in rows),
                "tokens": sum(r["usage"].get("prompt_tokens", 0) + r["usage"].get("completion_tokens", 0)
                              for r in rows)}
    return out


def make_bot(conn: psycopg.Connection, parser: QueryParser, llm: LLMClient | None) -> RecipeAssistant:
    """LLM'li ya da LLM'siz asistan (aynı hibrit getirici)."""
    return build_assistant(conn, LLMAnalyzer(llm, parser) if llm else RuleAnalyzer(parser),
                           GroundedAnswerer(llm, RecipeRepository(conn)))


def _f(x, pct: bool = False) -> str:
    if x is None:
        return "—"
    if isinstance(x, tuple):
        return f"{x[0]}/{x[1]}"
    return f"{100 * x:.1f}%" if pct else f"{x:.3f}" if isinstance(x, float) else str(x)


PCT = {"S5_ret", "S6_ret", "false_reject", "excl_violation", "policy", "citation_precision", "fabricated_rate",
       "uncited_rate", "analysis_fallback", "oos_no_fabrication", "oos_said_no_data", "oos_general_tag"}


def table(results: dict[str, dict]) -> list[str]:
    """Ölçüt × yapılandırma tablosu."""
    keys = list(dict.fromkeys(k for r in results.values() for k in r))
    out = ["| ölçüt | " + " | ".join(results) + " |", "|---|" + "---|" * len(results)]
    for k in keys:
        out.append(f"| {k} | " + " | ".join(_f(r.get(k), k in PCT) for r in results.values()) + " |")
    return out


def main() -> None:
    """Seçim ya da son ölçümü çalıştırır."""
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--select", action="store_true")
    g.add_argument("--final", metavar="MODEL")
    g.add_argument("--tune", metavar="ETIKET", help="ayar bölümü: kural tabanlı tümü + seçili modelle 10 soruluk alt küme")
    g.add_argument("--labeled", metavar="MODEL", help="Kullanıcının bağımsız seti (tek sefer); 'none' = yalnızca LLM'siz hat")
    ap.add_argument("--tag", default="", help="--labeled: çalıştırma adı eki (ör. '_fix'; önceki sonuçlar korunur)")
    ap.add_argument("--set", default="kullanici1", choices=list(SETS), help="--labeled: hangi etiketli set")
    ap.add_argument("--only", default="", help="--labeled: LLM'li hatta yalnızca bu kimlikler (virgülle)")
    args = ap.parse_args()
    recs, sha = load_v3()
    tune, test = split(recs, seed=SEED)
    parser = QueryParser(Dictionary.load())
    with connect() as conn:
        allcanon: dict[str, set[str]] = {}
        for rid, name, parent in conn.execute(ALL_CANONICALS_SQL).fetchall():
            allcanon.setdefault(rid, set()).update(x for x in (name, parent) if x)
        if args.labeled:
            arecs, asha = load_labeled(args.set)
            pre = args.set
            tag, only = args.tag, {x.strip() for x in args.only.split(",") if x.strip()}
            runs = {"LLM'siz (kural tabanlı analiz)": (run_all(f"{pre}{tag}_rules", make_bot(conn, parser, None), arecs,
                                                             None), False)}
            if args.labeled != "none":
                llm = make_client("groq", args.labeled)
                lrecs = [r for r in arecs if r["id"] in only] if only else arecs
                runs[f"LLM'li ({args.labeled}{', ' + str(len(lrecs)) + ' soru' if only else ''})"] = (
                    run_all(f"{pre}{tag}_" + args.labeled.replace("/", "_"), make_bot(conn, parser, llm), lrecs, llm), True)
            results = {}
            for name, (rows, llm_) in runs.items():
                done = {x["id"] for x in rows}
                results[name] = metrics(rows, [r for r in arecs if r["id"] in done], allcanon, llm_)
            per_cat = {}
            for name, (rows, llm_) in runs.items():
                done = {x["id"] for x in rows}
                for cat in sorted({r["scenario"] for r in arecs if r["id"] in done}):
                    sub = [r for r in arecs if r["scenario"] == cat and r["id"] in done]
                    m = metrics([x for x in rows if x["id"] in {r["id"] for r in sub}], sub, allcanon, False)
                    per_cat[f"{name[:7]} {cat} ({sub[0]['category']})"] = {
                        k: m[k] for k in ("nDCG@5", "policy", "false_reject", "excl_violation")}
            (REPORTS_DIR / f"{pre}_eval_table{tag}.md").write_text(
                f"<!-- eval_llm.py --labeled {args.labeled} --set {pre}; {asha} -->\n\n" + "\n".join(table(results)) + "\n\n"
                + "\n".join(table(per_cat)) + "\n", encoding="utf-8")
        elif args.tune:
            results = {}
            rows = run_all(f"tune_{args.tune}_rules", make_bot(conn, parser, None), tune, None)
            results[f"kural tabanlı, ayar ({len(tune)})"] = metrics(rows, tune, allcanon, False)
            subset = select_subset(tune)
            llm = make_client("groq")
            rows = run_all(f"tune_{args.tune}_{llm.model.replace('/', '_')}", make_bot(conn, parser, llm), subset, llm)
            results[f"LLM'li {llm.model}, ayar alt kümesi ({len(subset)})"] = metrics(rows, subset, allcanon, True)
            (REPORTS_DIR / f"llm_tune_{args.tune}.md").write_text(
                f"<!-- eval_llm.py --tune {args.tune}; v3 SHA-256 {sha} -->\n\n" + "\n".join(table(results)) + "\n",
                encoding="utf-8")
        elif args.select:
            subset = select_subset(tune)
            results, rows_by = {}, {}
            rows_by["kural tabanlı (LLM'siz)"] = run_all("select_rules", make_bot(conn, parser, None), subset, None)
            results["kural tabanlı (LLM'siz)"] = metrics(rows_by["kural tabanlı (LLM'siz)"], subset, allcanon, False)
            for model in CANDIDATES:
                llm = make_client("groq", model)
                rows = run_all("select_" + model.replace("/", "_"), make_bot(conn, parser, llm), subset, llm)
                rows_by[model], results[model] = rows, metrics(rows, subset, allcanon, True)
            write_selection(results, rows_by, subset, sha)
        else:
            results = {"LLM'siz (kural tabanlı analiz)": metrics(
                run_all("final_rules", make_bot(conn, parser, None), test, None), test, allcanon, False)}
            llm = make_client("groq", args.final)
            rows = run_all("final_" + args.final.replace("/", "_"), make_bot(conn, parser, llm), test, llm)
            results[f"LLM'li ({args.final})"] = metrics(rows, test, allcanon, True)
            write_final(results, rows, test, sha, args.final, len(tune))
    print(json.dumps(results, ensure_ascii=False, indent=1, default=str))


def write_selection(results: dict, rows_by: dict, subset: list[dict], sha: str) -> None:
    """Model seçim raporu: ölçüt tablosu + her modelin yanıtları (Türkçe kalite incelemesi için)."""
    out = ["# LLM model seçimi (v3 ayar bölümü, 10 soru)", "",
           f"v3 SHA-256 `{sha}`. Sorular: {', '.join(r['id'] for r in subset)}. Ölçümler `scripts/eval_llm.py --select`.",
           "", *table(results), "", "## Yanıtlar", ""]
    for rec in subset:
        out += [f"### {rec['id']} ({rec['scenario']}) — {' → '.join(rec['messages'])}", ""]
        for name, rows in rows_by.items():
            row = next(r for r in rows if r["id"] == rec["id"])
            out += [f"**{name}** (`{row['kind']}`, analiz: {row['source']}, {sum(row['latency_s']):.1f} sn)", "",
                    "```", row["text"], "```", ""]
    (REPORTS_DIR / "llm_model_selection.md").write_text("\n".join(out) + "\n", encoding="utf-8")


def write_final(results: dict, rows: list[dict], test: list[dict], sha: str, model: str, n_tune: int) -> None:
    """Son ölçümün ham tablosunu yazar; yorum ve örnekler rapora elle eklenir."""
    out = [f"<!-- eval_llm.py --final {model} çıktısı; v3 SHA-256 {sha}; test {len(test)} soru, ayar {n_tune} -->", "",
           *table(results), ""]
    (REPORTS_DIR / "llm_eval_table.md").write_text("\n".join(out) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
