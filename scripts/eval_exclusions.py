"""Hariç tutma denetimi (kirli): hariç tutma etiketi olan bütün sorular bugünkü kodla çalıştırılır.

Set başına ihlalli sonuç / toplam sonuç (ilk 10) ve ihlalli soru / soru; her ihlal için uygulanan süzgeçte malzemenin
olup olmadığı (yoksa 'a: dışlama algılanmamış', varsa 'b: algılanmış ama tarif süzülmemiş'). Sonuçlar
`reports/llm_runs/excl_check_<set>_<mod>.jsonl` dosyasına yazılır, var olan sorular atlanır (LLM'li koşu devam edebilir).
Çalıştırma: PYTHONPATH=src;scripts python scripts/eval_exclusions.py [--llm MODEL --set pool_test] [--tag _x]
"""
from __future__ import annotations

import argparse
import json
import re

from eval_llm import RUNS, load_labeled, make_bot
from recipe_assistant.config import EVAL_DIR, REPORTS_DIR
from recipe_assistant.db import connect
from recipe_assistant.ingest.canonical import Dictionary
from recipe_assistant.llm import make_client
from recipe_assistant.llm.analysis import ConversationState
from recipe_assistant.retrieval.query_parser import QueryParser, fold as _fold
from recipe_assistant.retrieval.structured import ALL_CANONICALS_SQL

SETS = ["kullanici1", "kullanici2", "pool_dev", "pool_test", "pool_deepseek", "v2", "v3"]

# Sözlükten bağımsız ikinci denetim: ham malzeme satırı ve tarif adında grubun açık sözcükleri (katlanmış, boşluklu).
# Sözlük bir satırı eşleyemezse ilk denetim ihlali göremez; bu denetim görür (yanlış alarmlar ayrıca elenir).
_MEAT = (r"kuzu|dana|sigir|koyun|bonfile|antrikot|biftek|kiyma|pirzola|kaburga|incik|ciger|kavurma|sucuk|pastirma|"
         r"salam|sosis|jambon|tavuk|hindi|pilic|ordek|kemik|kemigi|iskembe|paca|kelle|et|eti|etli|kusbasi|gerdan|"
         r"bulyon|kuyruk yagi|ic yag|gomlegi")
_FISH = r"balik|baligi|hamsi|levrek|somon|karides|midye|kalamar|ahtapot|sardalya|lufer|istavrit|havyar|ton|cipura|cupra|palamut|uskumru|mezgit|cinekop|kolyoz"
_DAIRY_W = (r"sut|sutu|peynir|peyniri|peynr|kasar|lor|cokelek|tulum|yogurt|yogurdu|ayran|kaymak|kaymagi|krema|kremasi|"
            r"tereyag|tereyagi|dondurma|labne|kefir|mozzarella|parmesan|cheddar|muhallebi|hellim")
_GLUTEN_W = (r"un|unu|ekmek|ekmegi|galeta|bulgur|irmik|makarna|eriste|eristesi|sehriye|yufka|milfoy|hamur|hamuru|kek|"
             r"keki|biskuvi|kraker|bazlama|lavas|pide|simit|manti|mantisi|kruton|gofret|pandispanya|kadayif|bugday|"
             r"cavdar|arpa|tarhana|gullac|etimek")
_RAW_GROUPS = {"Et, tavuk, balık ve et/tavuk suyu": rf"\b({_MEAT}|{_FISH})\b", "Balık ve deniz ürünü": rf"\b({_FISH})\b",
               "Süt ürünleri": rf"\b({_DAIRY_W})\b", "Gluten içerenler": rf"\b({_GLUTEN_W})\b",
               "Eklenen şeker": r"\b(seker|sekeri|pudra)\b",
               "Hayvansal ürünler (vegan)": rf"\b({_MEAT}|{_FISH}|{_DAIRY_W}|yumurta|yumurtasi|bal|bali)\b"}
# açık sözcük içeren ama grupta olmayan öbekler (yanlış alarm): bu aralıktaki eşleşme sayılmaz
_FALSE = ("hindistan cevizi", "bal kabag", "sut misir", "misir unu", "pirinc unu", "misir nisasta", "eti burcak",
          "eti kakaolu", "etli kirmizi kapya", "et mantari", "ciger baharat", "ceviz buyuklugunde", "findik mantar",
          "badem salatalik", "kuzukulag", "demirhindi", "karabugday unu", "nohut unu", "misir unlu", "pirinc unlu",
          "eti cin", "et marinesi")


def _f(s: str) -> str:
    return _fold(s.replace(" ", "\x00")).replace("\x00", " ")  # boşluklar korunur


def raw_patterns(excluded: list[str], groups: dict[str, list[str]]) -> list[re.Pattern]:
    """Etiketteki dışlamalar için ham metin kalıpları: grubun en az yarısı dışlanmışsa grubun sözcükleri, kalan
    kanonikler için kendi adı (çok sözcüklüde tüm öbek, son sözcük ekli olabilir; tek sözcükte ad + en çok 4 harf)."""
    pats, covered = [], set()
    for label, rx in _RAW_GROUPS.items():
        members = set(groups.get(label, []))
        if members and len(members & set(excluded)) * 2 >= len(members):
            pats.append(re.compile(rx)); covered |= members
    for c in excluded:
        if c not in covered:
            w = _f(c)
            pats.append(re.compile(rf"\b{re.escape(w)}\w{{0,4}}\b"))
    return pats


def raw_hits(text: str, pats: list[re.Pattern]) -> list[str]:
    """Kalıplara uyan sözcükler; '-sız' ekli ('etsiz') ve yanlış alarm öbeği içindekiler atılır."""
    t, out = _f(text), []
    spans = [(m.start(), m.end()) for ph in _FALSE for m in re.finditer(re.escape(ph), t)]
    for p in pats:
        for m in p.finditer(t):
            w = m.group(0)
            if re.search(r"(siz|suz)$", w) or any(a <= m.start() < b for a, b in spans):
                continue
            out.append(w)
    return out


def raw_violations(recs: list[dict], rows: list[dict], texts: dict[str, list[str]],
                   groups: dict[str, list[str]]) -> list[dict]:
    """İkinci denetim: ilk 10 sonuçta, ham malzeme satırında ya da tarif adında dışlanan sözcüğü geçen tarifler."""
    out, by = [], {r["id"]: r for r in rows}
    for rec in recs:
        pats = raw_patterns(rec["excluded_canonicals"], groups)
        for rid in by[rec["id"]]["ranked"]:
            title, *ings = texts.get(rid, [""])
            # adında '-sız' sözcüğü olan tarif adı ('Glutensiz Kek', 'Unsuz Ekmek') dışlamanın kendisini söyler
            names = ings if re.search(r"\w(siz|suz)\b", _f(title)) else [title, *ings]
            hits = [(t, h) for t in names for h in raw_hits(t, pats)]
            if hits:
                out.append({"id": rec["id"], "recipe": rid, "text": hits[0][0], "word": hits[0][1]})
    return out


def load(name: str) -> list[dict]:
    """Hariç tutma etiketli sorular (kullanıcı/havuz setleri SHA doğrulamalı; v2/v3 dondurulmuş dosyadan)."""
    if name in ("v2", "v3"):
        recs = [json.loads(x) for x in (EVAL_DIR / f"queries_{name}.jsonl").read_text(encoding="utf-8").splitlines()
                if x.strip()]
    else:
        recs = load_labeled(name)[0]
    return [r for r in recs if r.get("excluded_canonicals")]


def run(bot, recs: list[dict], path) -> list[dict]:  # noqa: ANN001
    """Her konuşmayı baştan oynatır; son turun sonuçları ve uygulanan süzgeç kaydedilir."""
    done = {json.loads(x)["id"]: json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()} \
        if path.exists() else {}
    with open(path, "a", encoding="utf-8") as f:
        for i, rec in enumerate(recs):
            if rec["id"] in done:
                continue
            state = ConversationState()
            for msg in rec["messages"]:
                turn = bot.respond(msg, state)
            row = {"id": rec["id"], "ranked": [h.recipe_id for h in turn.hits][:10], "applied": list(state.excluded),
                   "kind": turn.answer.kind, "source": turn.source}
            done[rec["id"]] = row
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            f.flush()
            print(f"{path.stem} {i + 1}/{len(recs)} {rec['id']} {row['kind']}", flush=True)
    return [done[r["id"]] for r in recs]


def violations(recs: list[dict], rows: list[dict], allcanon: dict[str, set[str]]) -> tuple[list[dict], int]:
    """İlk 10 sonuçta dışlanan malzemeyi içeren tarifler; neden (a/b) uygulanan süzgece göre."""
    out, total = [], 0
    by = {r["id"]: r for r in rows}
    for rec in recs:
        row = by[rec["id"]]
        for rid in row["ranked"]:
            total += 1
            hit = [c for c in rec["excluded_canonicals"] if c in allcanon.get(rid, set())]
            if hit:
                reason = "b" if all(c in row["applied"] for c in hit) else "a"
                out.append({"id": rec["id"], "message": rec["messages"][-1], "recipe": rid, "canonicals": hit,
                            "reason": reason, "applied_has": [c for c in hit if c in row["applied"]]})
    return out, total


def main() -> None:
    """Komut satırı: seçilen setlerde hariç tutma ihlallerini sözlüğe ve ham metne göre sayar, raporu yazar."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--llm", default="", help="LLM'li koşu modeli (yalnızca --set ile)")
    ap.add_argument("--set", default="", choices=[""] + SETS)
    ap.add_argument("--tag", default="")
    ap.add_argument("--ids", default="", help="virgülle soru kimlikleri (yalnızca bunlar)")
    args = ap.parse_args()
    names = [args.set] if args.set else SETS
    parser = QueryParser(Dictionary.load())
    lines = [f"<!-- eval_exclusions.py {'--llm ' + args.llm if args.llm else '(LLMsiz)'}; kirli: bugünkü kod -->", "",
             "Sözlüğe göre: sonuç tarifinin eşlenmiş kanoniklerinde dışlanan malzeme. Ham metne göre: ham malzeme satırı "
             "ya da tarif adında dışlanan sözcük (sözlükten bağımsız; yanlış alarm öbekleri elenir).", "",
             "| set | sözlüğe göre: ihlalli sonuç / sonuç | soru | ham metne göre: ihlalli sonuç | soru |",
             "|---|---|---|---|---|"]
    detail, rawonly = [], []
    groups = dict(parser.exclusion_groups())
    with connect() as conn:
        allcanon: dict[str, set[str]] = {}
        for rid, name, parent in conn.execute(ALL_CANONICALS_SQL).fetchall():
            allcanon.setdefault(rid, set()).update(x for x in (name, parent) if x)
        texts: dict[str, list[str]] = {}
        for rid, title in conn.execute("SELECT recipe_id, title FROM recipes").fetchall():
            texts[rid] = [title]
        for rid, raw in conn.execute("SELECT recipe_id, raw FROM recipe_ingredients").fetchall():
            texts.setdefault(rid, []).append(raw or "")
        llm = make_client("groq", args.llm) if args.llm else None
        bot = make_bot(conn, parser, llm)
        mode = args.llm.replace("/", "_") if args.llm else "rules"
        for name in names:
            recs = [r for r in load(name) if not args.ids or r["id"] in args.ids.split(",")]
            rows = run(bot, recs, RUNS / f"excl_check_{name}{args.tag}_{mode}.jsonl")
            bad, total = violations(recs, rows, allcanon)
            qs = {b["id"] for b in bad}
            raw = raw_violations(recs, rows, texts, groups)
            lines.append(f"| {name} | {len(bad)}/{total} | {len(qs)}/{len(recs)} | {len(raw)}/{total} | "
                         f"{len({r['id'] for r in raw})}/{len(recs)} |")
            seen = {(b["id"], b["recipe"]) for b in bad}
            rawonly += [f"| {name} | {r['id']} | {r['recipe']} | {r['text']} | {r['word']} |" for r in raw
                        if (r["id"], r["recipe"]) not in seen]
            detail += [f"| {name} | {b['id']} | {b['message']} | {b['recipe']} | {', '.join(b['canonicals'])} | "
                       f"{b['reason']} |" for b in bad]
    lines += ["", "Sözlüğe göre ihlaller:", "", "| set | soru | mesaj | tarif | malzeme | neden |", "|---|---|---|---|---|---|",
              *detail, "", "Yalnızca ham metne göre görülenler (iki denetimin farkı):", "",
              "| set | soru | tarif | satır / ad | sözcük |", "|---|---|---|---|---|", *rawonly]
    out = REPORTS_DIR / f"exclusion_check{args.tag}_{mode}.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
