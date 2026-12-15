"""Getirme değerlendirmesi -> reports/retrieval_eval.md.

`queries_v1.jsonl` sabit tohumla senaryo bazında %50 ayar / %50 test bölünür; ölçütler test bölümünde raporlanır
(ağırlık/eşik seçimi yalnızca ayar bölümünde yapılır). Yapılandırmalar `main` içinde kurulur.
Çalıştırma (DB ayakta olmalı): $env:PYTHONPATH="src"; .venv\\Scripts\\python.exe scripts\\eval_retrieval.py
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import re
import time
from collections.abc import Callable
from statistics import mean

import psycopg

from recipe_assistant.config import EVAL_DIR, REPORTS_DIR, embedding_model
from recipe_assistant.db import connect
from recipe_assistant.db.coverage import missing, required_sets
from recipe_assistant.embedding import SentenceTransformerEmbedder
from recipe_assistant.ingest.canonical import Dictionary
from recipe_assistant.retrieval.base import Hit
from recipe_assistant.retrieval.hybrid import HybridRetriever, Weights
from recipe_assistant.retrieval.keyword import KeywordRetriever
from recipe_assistant.retrieval.metrics import mrr, ndcg_at, percentile, precision_at, recall_at, split
from recipe_assistant.retrieval.query_parser import ParsedQuery, QueryParser
from recipe_assistant.retrieval.semantic import SemanticRetriever
from recipe_assistant.retrieval.structured import ALL_CANONICALS_SQL, StructuredMatcher
from recipe_assistant.retrieval.title import TitleMatcher

QUERIES = EVAL_DIR / "queries_v1.jsonl"
OUT = REPORTS_DIR / "retrieval_eval.md"
SEED = 42
K = 10

# v1'de hariç tutma sorusu yok; filtre ihlalini ölçmek için elle yazılmış yoklama soruları (soru, hariç kanonik).
EXCLUSION_PROBES = [
    ("Yumurta, domates ve biber var, soğan olmasın.", "soğan"),
    ("Kıyma ve patates var ama sarımsak sevmiyorum.", "sarımsak"),
    ("Un, yumurta ve süt var; tereyağı hariç bir tatlı öner.", "tereyağı"),
    ("Tavuk ve pirinç var, mantar istemiyorum.", "mantar"),
    ("Soğansız menemen nasıl yapılır?", "soğan"),
    ("Patlıcan ve kıyma var, biber olmadan bir yemek öner.", "biber"),
]

Search = Callable[[ParsedQuery, int], list[Hit]]


def load_queries() -> list[dict]:
    """Değerlendirme sorularını okur."""
    return [json.loads(line) for line in QUERIES.read_text(encoding="utf-8").splitlines() if line.strip()]


def query_text(rec: dict) -> str:
    """Çok turlu (S7) sorularda turlar birleştirilir: getirme, önceki turun isteğini de görmeli."""
    return " ".join(rec["messages"])


def structural_keyword(structured: StructuredMatcher, keyword: KeywordRetriever) -> Search:
    """Taban çizgisi: ≥2 malzemeli soru yapısal eşleştiriciye, diğerleri (başlık/kategori soruları) anahtar
    kelimeye gider; anahtar kelime boş dönerse yapısala düşülür."""
    def search(q: ParsedQuery, k: int) -> list[Hit]:
        """≥2 malzeme -> yapısal; değilse anahtar kelime, boşsa yapısal."""
        if len(q.ingredients) >= 2:
            return structured.search(q, k)
        return keyword.search(q, k) or (structured.search(q, k) if q.ingredients or q.categories else [])
    return search


def embedding_only(semantic: SemanticRetriever, threshold: float) -> Search:
    """Yalnız-embedding: ham soru metni, ayrıştırıcı/filtre yok; en iyi cosine eşiğin altındaysa boş."""
    def search(q: ParsedQuery, k: int) -> list[Hit]:
        """Ham metinle anlamsal arama; en iyi cosine eşiğin altındaysa boş."""
        hits = semantic.search(ParsedQuery(text=q.text), k)
        return hits if hits and hits[0].score >= threshold else []
    return search


def best_threshold(scored: list[tuple[float, bool]]) -> tuple[float, float]:
    """(güven, cevaplanmalı mı) çiftlerinde dengeli doğruluğu (cevaplanan doğru oranı + reddedilen doğru oranı)/2
    en yüksek yapan eşik; eşitlikte en küçük eşik. (eşik, dengeli doğruluk)"""
    pos = [c for c, a in scored if a]
    neg = [c for c, a in scored if not a]
    vals = sorted({c for c, _ in scored})
    cands = [0.0] + [(a + b) / 2 for a, b in zip(vals, vals[1:])] + [vals[-1] + 1e-6]
    def bacc(t: float) -> float:
        """Eşik t için dengeli doğruluk."""
        return 0.5 * (sum(c >= t for c in pos) / len(pos) + sum(c < t for c in neg) / len(neg))
    best = max(cands, key=lambda t: (bacc(t), -t))
    return best, bacc(best)


WEIGHT_GRID = {"coverage": (0, 0.5, 1, 2), "used": (0, 0.5, 1, 2), "missing": (0, 0.25, 0.5, 1),
               "cos": (0, 0.5, 1, 2), "keyword": (0, 0.5, 1), "title": (0, 0.5, 1, 2)}


def tune_weights(hybrid: HybridRetriever, feats: list[tuple[dict, list]]) -> tuple[Weights, float]:
    """Ayar sorularında (cevaplanmalı olanlar) ortalama nDCG@5'i en yüksek yapan ağırlıklar (ızgara arama)."""
    best, best_val = Weights(), -1.0
    for combo in itertools.product(*WEIGHT_GRID.values()):
        w = Weights(**dict(zip(WEIGHT_GRID, combo)))
        h = HybridRetriever(hybrid.structured, hybrid.keyword, hybrid.semantic, hybrid.title, weights=w)
        val = mean(ndcg_at([x.recipe_id for x in h.rank(c, 5)], set(r["acceptable_recipe_ids"]), 5) for r, c in feats)
        if val > best_val + 1e-12:
            best, best_val = w, val
    return best, best_val


def parser_accuracy(parser: QueryParser, recs: list[dict]) -> dict[str, dict[str, float]]:
    """Beklenen kanoniği olan senaryolarda (S1–S4) ayrıştırıcının tam küme doğruluğu ve mikro P/R."""
    out: dict[str, dict[str, float]] = {}
    for scen in ("S1", "S2", "S3", "S4"):
        rs = [r for r in recs if r["scenario"] == scen]
        tp = fp = fn = exact = 0
        for r in rs:
            got, exp = set(parser.parse(query_text(r)).ingredients), set(r["expected_canonicals"])
            tp, fp, fn = tp + len(got & exp), fp + len(got - exp), fn + len(exp - got)
            exact += got == exp
        out[scen] = {"n": len(rs), "exact": exact / len(rs), "precision": tp / (tp + fp) if tp + fp else 1.0,
                     "recall": tp / (tp + fn) if tp + fn else 1.0}
    return out


def evaluate(search: Search, parser: QueryParser, recs: list[dict], req: dict, cats: dict,
             allcanon: dict) -> dict:
    """Tek yapılandırmayı test sorularında ölçer."""
    per_scen: dict[str, list[dict]] = {}
    lat: list[float] = []
    miss_ok = miss_n = cat_bad = cat_n = qx_bad = qx_n = 0
    refusals: dict[str, list[bool]] = {"S5": [], "S6": []}
    false_reject: list[bool] = []
    rejected: list[str] = []
    accepted: list[str] = []
    for r in recs:
        t0 = time.perf_counter()
        q = parser.parse(query_text(r))
        hits = search(q, K)
        lat.append((time.perf_counter() - t0) * 1000)
        ranked = [h.recipe_id for h in hits]
        if r["expected_behavior"] == "answer":
            false_reject.append(not hits)
            if not hits:
                rejected.append(f"{r['id']} ({r['scenario']}) “{query_text(r)}”")
        elif hits:
            accepted.append(f"{r['id']} ({r['scenario']}) “{query_text(r)}”")
        if r["scenario"] in refusals:
            refusals[r["scenario"]].append(not hits)
            continue
        rel = set(r["acceptable_recipe_ids"])
        per_scen.setdefault(r["scenario"], []).append({
            "R@5": recall_at(ranked, rel, 5), "R@10": recall_at(ranked, rel, 10),
            "P@5": precision_at(ranked, rel, 5), "MRR": mrr(ranked, rel, K), "nDCG@5": ndcg_at(ranked, rel, 5)})
        if r["scenario"] in ("S1", "S2", "S3"):
            gold_have = set(r["expected_canonicals"])
            for h in hits[:5]:
                if h.missing is not None and h.recipe_id in req:
                    miss_n += 1
                    miss_ok += h.missing == missing(req[h.recipe_id], gold_have)
        m = re.match(r"kategori: ([^,;]+)", r["rationale"])
        for rid in ranked:
            for canon in r.get("excluded_canonicals", []):
                qx_n += 1
                qx_bad += canon in allcanon.get(rid, set())
        if r["scenario"] == "S4" and m:
            want = set(m.group(1).split(" + "))
            for rid in ranked[: q.count or 5]:
                cat_n += 1
                cat_bad += not want <= cats.get(rid, set())
    excl_bad = excl_n = excl_parsed = 0
    for text, canon in EXCLUSION_PROBES:
        q = parser.parse(text)
        excl_parsed += canon in q.excluded
        for h in search(q, K):
            excl_n += 1
            excl_bad += canon in allcanon.get(h.recipe_id, set())
    return {
        "scenarios": {s: {m: mean(x[m] for x in v) for m in v[0]} | {"n": len(v)} for s, v in sorted(per_scen.items())},
        "all": {m: mean(x[m] for v in per_scen.values() for x in v) for m in ("R@5", "R@10", "P@5", "MRR", "nDCG@5")},
        "missing_acc": (miss_ok / miss_n if miss_n else None, miss_n),
        "category_violation": (cat_bad / cat_n if cat_n else None, cat_n),
        "exclusion_violation": (excl_bad / excl_n if excl_n else 0.0, excl_n),
        "exclusion_parsed": (excl_parsed, len(EXCLUSION_PROBES)),
        "query_exclusion_violation": (qx_bad / qx_n if qx_n else None, qx_n),
        "refusal": {s: (sum(v) / len(v) if v else None, len(v)) for s, v in refusals.items()},
        "latency": (percentile(lat, 50), percentile(lat, 95)),
        "false_reject": (sum(false_reject) / len(false_reject), len(false_reject)),
        "rejected": rejected, "accepted": accepted,
    }


def _pct(x: float | None) -> str:
    return "—" if x is None else f"{100 * x:.1f}%"


# v1 test bölümünde önceki sürümün sonuçları (commit 1c18a3b): önce/sonra karşılaştırması için.
PREVIOUS = {
    "yalnız-embedding": (0.525, 0.502, 0.317, 0.568, 0.496, 0.800, 0.875, 0.354),
    "yapısal+keyword": (0.733, 0.772, 0.504, 0.802, 0.739, 0.600, 0.625, 0.000),
    "hibrit-ağırlıklı": (0.756, 0.761, 0.508, 0.823, 0.750, 0.800, 0.875, 0.083),
    "hibrit-RRF": (0.633, 0.708, 0.421, 0.700, 0.604, 0.800, 0.875, 0.083),
}


def comparison_table(results: dict[str, dict], previous: dict | None = None) -> list[str]:
    """Yapılandırma karşılaştırma tablosu (isteğe bağlı önceki sürüm satırlarıyla)."""
    out = ["| yapılandırma | R@5 | R@10 | P@5 | MRR@10 | nDCG@5 | eksik liste doğruluğu | kategori ihlali (S4) | "
           "hariç tutma ihlali (yoklama) | hariç tutma ihlali (set) | S5 doğru ret | S6 doğru ret | yanlış ret (answer) | "
           "gecikme p50 / p95 |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for name, r in results.items():
        if previous and name in previous:
            p = previous[name]
            out.append(f"| {name} (önce) | {p[0]:.3f} | {p[1]:.3f} | {p[2]:.3f} | {p[3]:.3f} | {p[4]:.3f} | | | | | "
                       f"{_pct(p[5])} | {_pct(p[6])} | {_pct(p[7])} | |")
        a = r["all"]
        qx = r["query_exclusion_violation"]
        out.append(
            f"| {name}{' (sonra)' if previous else ''} | {a['R@5']:.3f} | {a['R@10']:.3f} | {a['P@5']:.3f} | "
            f"{a['MRR']:.3f} | {a['nDCG@5']:.3f} | {_pct(r['missing_acc'][0])} (n={r['missing_acc'][1]}) | "
            f"{_pct(r['category_violation'][0])} (n={r['category_violation'][1]}) | "
            f"{_pct(r['exclusion_violation'][0])} (n={r['exclusion_violation'][1]}) | "
            f"{_pct(qx[0])} (n={qx[1]}) | {_pct(r['refusal']['S5'][0])} | {_pct(r['refusal']['S6'][0])} | "
            f"{_pct(r['false_reject'][0])} | {r['latency'][0]:.1f} / {r['latency'][1]:.1f} ms |")
    return out


def scenario_tables(results: dict[str, dict], label: str) -> list[str]:
    """Senaryo bazında tablolar ve hata dökümü."""
    out = [f"## Senaryo bazında ({label})", ""]
    for name, r in results.items():
        out += [f"### {name}", "", "| senaryo | n | R@5 | R@10 | P@5 | MRR@10 | nDCG@5 |", "|---|---|---|---|---|---|---|"]
        out += [f"| {s} | {v['n']} | {v['R@5']:.3f} | {v['R@10']:.3f} | {v['P@5']:.3f} | {v['MRR']:.3f} | "
                f"{v['nDCG@5']:.3f} |" for s, v in r["scenarios"].items()]
        out.append("")
    out += [f"## Hata dökümü ({label})", ""]
    for name, r in results.items():
        out.append(f"- **{name}** — yanlış ret: {'; '.join(r['rejected']) or 'yok'}. "
                   f"Reddedilmesi gerekirken sonuç dönen S5/S6: {'; '.join(r['accepted']) or 'yok'}.")
    return out + [""]


def parser_table(parse: dict[str, dict]) -> list[str]:
    """Ayrıştırıcı doğruluk tablosu."""
    return ["| senaryo | n | tam küme | P | R |", "|---|---|---|---|---|",
            *[f"| {s} | {a['n']} | {_pct(a['exact'])} | {_pct(a['precision'])} | {_pct(a['recall'])} |"
              for s, a in parse.items()]]


def write_report(parse_v1: dict, results: dict[str, dict], n_tune: int, n_test: int, tuning: dict,
                 v2: dict | None) -> None:
    """Sonuçları markdown rapora yazar. `v2` verilirse bağımsız set bölümü eklenir."""
    w = tuning["weights"]
    out = [
        "# Getirme değerlendirmesi",
        "",
        f"Üretim: `scripts/eval_retrieval.py`. Ayar: `queries_v1.jsonl`, tohum {SEED} ile senaryo bazında katmanlı "
        f"bölme (ayar {n_tune} / test {n_test} soru). Ağırlık ve eşikler yalnızca v1 ayar bölümünde seçilir; v1 "
        "sonuçları test bölümündendir. `queries_v2.jsonl` (60 soru) bağımsız settir ve yalnızca bir kez, dondurulmuş "
        "haliyle (SHA-256 doğrulanarak) değerlendirilir.",
        "",
        "Ölçüt notları: R@k kırpılmış recall'dur (ilk k'daki kabul edilebilir / min(k, kabul listesi)); kabul "
        "listesi yüzlerce tarif olan sorularda klasik recall anlamsız. P@5'te eksik sonuç ilgisiz sayılır. Çok turlu "
        "S7 sorularında turlar birleştirilerek aranır. 'Doğru ret' = S5/S6 sorusunda boş dönüş (asistan soru sorar / "
        "veride yok der; S5/S6 ayrımı LLM katmanının işi). 'Yanlış ret' = cevaplanması gereken sorunun boş dönmesi "
        "(ölçütlere 0 olarak girer). Hariç tutma ihlali (yoklama) = v1 için elle yazılmış "
        f"{len(EXCLUSION_PROBES)} olumsuzlamalı soru; (set) = setteki `excluded_canonicals` alanlı sorular (yalnız v2). "
        "İhlal = ilk 10 sonuçta hariç malzemeyi (alt türü dahil, herhangi bir satırda) içeren tarif oranı.",
        "",
        "## v1 test bölümü: önce (1c18a3b) / sonra",
        "",
        *comparison_table(results, PREVIOUS),
        "",
    ]
    if v2:
        out += [
            "## v2 bağımsız set (tek değerlendirme)",
            "",
            f"SHA-256 doğrulandı: `{v2['sha']}`. Ayrıştırıcı ve ağırlıklar v2'ye bakılmadan ayarlandı; v2 soruları "
            "düzeltmelerden önce aynı kişi (bu oturum) tarafından yazıldı, bu yüzden tam bağımsız sayılmaz "
            "(sorular bilindiği halde v2'ye özgü sözlük/kural eklenmedi).",
            "",
            *comparison_table(v2["results"]),
            "",
            "### Ayrıştırıcı doğruluğu (v2, S1–S4)",
            "",
            *parser_table(v2["parse"]),
            "",
            f"Hariç tutma çıkarımı (v2): {v2['excl_parsed'][0]}/{v2['excl_parsed'][1]} sorunun hariç tutulan "
            "kanonik kümesi birebir doğru.",
            "",
        ]
    out += [
        "## Ayar bölümünde seçilenler",
        "",
        f"- Embedding modeli: `{tuning['model']}` (bkz. `reports/embedding_eval.md`).",
        f"- Hibrit ağırlıklar ({tuning['grid']} kombinasyonluk ızgara, v1 ayar `answer` sorularında ortalama nDCG@5 = "
        f"{tuning['tune_ndcg']:.3f}): kapsama {w.coverage}, kullanım {w.used}, eksik cezası {w.missing}, "
        f"cos {w.cos}, keyword {w.keyword}, başlık {w.title}.",
        f"- Hibrit güven eşiği τ = {tuning['tau_h']:.4f} (ayar dengeli doğruluk {tuning['bacc_h']:.3f}). Güven "
        "(sırayla): ≥2 malzemeli soruda en az 2 malzemeyi kullanan aday varsa 1; güçlü başlık eşleşmesi (≥0,8) yoksa ve "
        "isim benzeri (çekimli fiil olmayan), malzeme/kategori olmayan bir sözcük hiçbir tarifte geçmiyorsa 0; kategori "
        "istendiyse 1; aksi halde en iyi başlık benzerliği ile en yüksek ham cosine'in büyüğü. Aynı eşik RRF için de "
        "kullanılır. **Uyarı:** v1 S6 soruları 'terim veride hiç geçmiyor' kuralıyla seçildi; bilinmeyen sözcük "
        "sinyali bu yüzden S6'da iyimser.",
        f"- Yalnız-embedding eşiği τ = {tuning['tau_e']:.4f} (ayar dengeli doğruluk {tuning['bacc_e']:.3f}).",
        "- Yapısal+keyword taban çizgisinde eşik yok: yalnızca hiç eşleşme yoksa boş döner.",
        "",
        "## Soru ayrıştırıcı doğruluğu (v1, tüm set)",
        "",
        "Ayrıştırıcı v1 soruları görülerek geliştirildi; bu tablo iyimserdir (bağımsız ölçüm için v2 bölümüne bakın).",
        "",
        *parser_table(parse_v1),
        "",
        *scenario_tables(results, "v1 test"),
    ]
    if v2:
        out += scenario_tables(v2["results"], "v2")
    out += [
        "## Notlar",
        "",
        "- Eksik liste doğruluğu: S1–S3 ilk 5 sonucunda, eşleştiricinin eksik listesi ile beklenen kanoniklerden "
        "hesaplanan eksik listenin birebir aynı olma oranı (ayrıştırıcı hatası buraya yansır).",
        "- Yalnız-embedding ayrıştırıcı kullanmaz: kategori ve hariç tutma filtresi uygulanmaz.",
        "- Gecikme: ayrıştırma + arama, tek bağlantı, ısınmış yerel PostgreSQL; embedding GPU'da.",
    ]
    OUT.write_text("\n".join(out) + "\n", encoding="utf-8")


def load_v2() -> tuple[list[dict], str]:
    """Dondurulmuş v2 setini okur; SHA-256 kayıtlı değerle eşleşmezse durur."""
    data = (EVAL_DIR / "queries_v2.jsonl").read_bytes()
    want = (EVAL_DIR / "queries_v2.sha256").read_text(encoding="utf-8").split()[0]
    got = hashlib.sha256(data).hexdigest()
    assert got == want, f"v2 seti değişmiş: {got} != {want}"
    return [json.loads(line) for line in data.decode("utf-8").splitlines() if line.strip()], got


def main() -> None:
    """Değerlendirmeyi çalıştırır ve raporu yazar. `--v2`: bağımsız seti de (bir kez) değerlendirir."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--v2", action="store_true", help="dondurulmuş v2 setini de değerlendir (yalnızca son ölçüm)")
    args = ap.parse_args()
    recs = load_queries()
    tune, test = split(recs, seed=SEED)
    parser = QueryParser(Dictionary.load())
    with connect() as conn:
        req = required_sets(conn)
        cats: dict[str, set[str]] = {}
        for rid, c in conn.execute("SELECT recipe_id, category FROM recipe_categories").fetchall():
            cats.setdefault(rid, set()).add(c)
        allcanon: dict[str, set[str]] = {}
        for rid, name, parent in conn.execute(ALL_CANONICALS_SQL).fetchall():
            allcanon.setdefault(rid, set()).update(x for x in (name, parent) if x)
        structured, keyword = StructuredMatcher(conn), KeywordRetriever(conn)
        semantic = SemanticRetriever(conn, SentenceTransformerEmbedder(embedding_model()))
        title = TitleMatcher(conn)
        hybrid = HybridRetriever(structured, keyword, semantic, title)
        # --- ayar bölümü: ağırlıklar, hibrit eşiği, yalnız-embedding eşiği ---
        feats = [(r, *hybrid.candidates(parser.parse(query_text(r)))) for r in tune]
        weights, tune_ndcg = tune_weights(hybrid, [(r, c) for r, c, _ in feats if r["acceptable_recipe_ids"]])
        tau_h, bacc_h = best_threshold([(conf, r["expected_behavior"] == "answer") for r, _, conf in feats])
        emb_conf = []
        for r in tune:
            hits = semantic.search(ParsedQuery(text=query_text(r)), 1)
            emb_conf.append((hits[0].score if hits else 0.0, r["expected_behavior"] == "answer"))
        tau_e, bacc_e = best_threshold(emb_conf)
        tuning = {"weights": weights, "tune_ndcg": tune_ndcg, "tau_h": tau_h, "bacc_h": bacc_h, "tau_e": tau_e,
                  "bacc_e": bacc_e, "grid": len(list(itertools.product(*WEIGHT_GRID.values()))),
                  "model": embedding_model()}
        configs = {
            "yalnız-embedding": embedding_only(semantic, tau_e),
            "yapısal+keyword": structural_keyword(structured, keyword),
            "hibrit-ağırlıklı": HybridRetriever(structured, keyword, semantic, title, weights, "weighted", tau_h).search,
            "hibrit-RRF": HybridRetriever(structured, keyword, semantic, title, mode="rrf", threshold=tau_h).search,
        }
        configs["yalnız-embedding"](parser.parse("ısınma"), 1)  # model yüklemesi gecikmeye karışmasın
        results = {name: evaluate(fn, parser, test, req, cats, allcanon) for name, fn in configs.items()}
        v2 = None
        if args.v2:
            v2_recs, sha = load_v2()
            excl_ok = [set(parser.parse(query_text(r)).excluded) == set(r["excluded_canonicals"])
                       for r in v2_recs if r["excluded_canonicals"]]
            v2 = {"sha": sha, "parse": parser_accuracy(parser, v2_recs), "excl_parsed": (sum(excl_ok), len(excl_ok)),
                  "results": {name: evaluate(fn, parser, v2_recs, req, cats, allcanon) for name, fn in configs.items()}}
    write_report(parser_accuracy(parser, recs), results, len(tune), len(test), tuning, v2)
    print(tuning)
    for label, res in (("v1-test", results), ("v2", v2["results"] if v2 else {})):
        for name, r in res.items():
            print(label, name, {k: round(v, 3) for k, v in r["all"].items()}, r["refusal"], r["false_reject"],
                  r["query_exclusion_violation"], r["latency"])


if __name__ == "__main__":
    main()
