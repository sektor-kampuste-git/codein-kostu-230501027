"""LLM'in anlattığı yapılış adımlarının kaynak tarifle uyumu: örneklem (bir kez dondurulur) ve çalıştırma.

  --freeze : 18 tarif sorusu (A; yapılış uzunluğuna göre 6 kısa, 6 orta, 6 uzun) ve 7 malzeme sorusu (B) seçer,
             ölçütle birlikte data/eval/step_accuracy.jsonl + .sha256 yazar. Dosya varsa durur.
  --run    : soruları uygulamanın yanıt hattından (ChatService) bir kez geçirir -> reports/llm_runs/step_accuracy_*.jsonl.
             En fazla 60 HTTP isteği; uzun beklemeli 429'da durur, yeniden çalıştırınca kaldığı sorudan sürer.
  --summary: okunarak yazılan iddiaların (reports/step_accuracy_claims.jsonl) alıntılarını kaynakta arar, sayıları basar.
Değerlendirme (iddiaların sınıflanması) kodla değil okunarak yapılır: reports/step_accuracy_claims.jsonl.
Çalıştırma: $env:PYTHONPATH="src;scripts"; .venv\\Scripts\\python.exe scripts\\step_accuracy.py --run
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import re

from recipe_assistant.config import EVAL_DIR, REPORTS_DIR
from recipe_assistant.db import connect

SEED = 20261224
MAX_REQUESTS = 60
SET = EVAL_DIR / "step_accuracy.jsonl"
CRITERION = {
    "iddia": "Yanıttaki her yapılış iddiası: bir işlem (kesme, ekleme, pişirme...), nesnesi ve varsa süre, derece, araç, "
             "kıvam koşulu. Bir cümlede birden çok işlem varsa her biri ayrı iddia. Aynı işlemin yinelenmesi bir kez sayılır.",
    "sayılmaz": "'Afiyet olsun' gibi sözler, tat övgüsü, eksik/elde malzeme listesi, 'genel öneri, kaynak veride yok' etiketli "
                "öneriler (ayrı yazılır). Kaynaktaki bir adımın yanıtta hiç anlatılmaması hata sayılmaz.",
    "var": "Kaynağın yapılış metni ya da ham malzeme satırları aynı şeyi söylüyor (eş anlamlı ve kısaltılmış anlatım olur). "
           "Dayanılan kaynak cümlesi yazılır.",
    "yok": "İşlem, malzeme, araç, süre, derece ya da koşul kaynakta geçmiyor ve kaynağın söylediğiyle çatışmıyor.",
    "çelişiyor": "Kaynak aynı adım için başka bir değer, malzeme, yöntem ya da sonucu değiştiren başka bir sıra veriyor.",
    "belirsiz": "Kaynak metni eksik ya da iki anlamlı olduğu için karar verilemiyor.",
    "sayılar": "Derece, süre ve miktar sayıları kodla da kaynak metindeki sayılarla karşılaştırılır.",
    "tarif sırası": "B grubunda her iddia anlattığı tarife yazılır; birinci tarif ile ikinci ve üçüncü tarif ayrı sayılır."}
RECIPES_SQL = """SELECT recipe_id, title, title_key, length(steps_text) FROM recipes
WHERE NOT is_tip_candidate AND length(steps_text) > 0 ORDER BY recipe_id"""
MAIN_SQL = """SELECT DISTINCT i.canonical_name FROM recipe_ingredients ri
JOIN recipe_ingredient_canonicals l ON l.recipe_ingredient_id = ri.id
JOIN ingredients i ON i.canonical_ingredient_id = l.canonical_ingredient_id
WHERE ri.recipe_id = %s AND NOT i.is_equipment AND NOT i.is_pantry_staple ORDER BY 1"""


def pick(rows: list[tuple], seen: set[str], main_of, seed: int = SEED) -> list[dict]:
    """Örneklem: adı yalnızca bir başlıkta geçen ve daha önce okunmamış tarifler; `main_of(id)` temel olmayan malzemeler."""
    rng = random.Random(seed)
    keys = [r[2] for r in rows]
    by_len = sorted(rows, key=lambda r: (r[3], r[0]))
    n, out = len(by_len), []
    for j, band in enumerate(("kısa", "orta", "uzun")):
        pool = by_len[j * n // 3:(j + 1) * n // 3]
        rng.shuffle(pool)
        fit = (r for r in pool if r[0] not in seen and sum(r[2] in k for k in keys) == 1)
        out += [{"id": f"A{len(out) + i + 1:02d}", "group": "A", "band": band, "recipe_id": r[0], "steps_len": r[3],
                 "question": f"{r[1]} nasıl yapılır?"} for i, r in enumerate(next(fit) for _ in range(6))]
    pool = sorted(rows)
    rng.shuffle(pool)
    for r in pool:
        main = main_of(r[0])
        if r[0] not in seen and len(main) >= 3:
            x, y, z = rng.sample(main, 3)
            out.append({"id": f"B{len(out) - 17:02d}", "group": "B", "from_recipe": r[0], "ingredients": [x, y, z],
                        "question": f"Elimde {x}, {y} ve {z} var, ne yapabilirim?"})
        if len(out) == 25:
            return out
    raise SystemExit("yeterli tarif yok")


def freeze(seen_file: str) -> None:
    """Seti ve ölçütü yazar; var olan dosyanın üstüne yazmaz."""
    if SET.exists():
        raise SystemExit(f"{SET.name} zaten dondurulmuş")
    seen = set(json.loads(open(seen_file, encoding="utf-8").read()))
    with connect() as conn:
        items = pick(conn.execute(RECIPES_SQL).fetchall(), seen,
                     lambda i: [r[0] for r in conn.execute(MAIN_SQL, (i,)).fetchall()])
    head = {"seed": SEED, "criterion": CRITERION, "excluded_seen_recipes": sorted(seen)}
    data = "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in [head, *items]).encode("utf-8")
    SET.write_bytes(data)
    SET.with_suffix(".sha256").write_bytes(f"{hashlib.sha256(data).hexdigest()}  {SET.name}\n".encode())


def load() -> list[dict]:
    """Dondurulmuş soruları okur; SHA-256 uymazsa durur."""
    data = SET.read_bytes()
    assert hashlib.sha256(data).hexdigest() == SET.with_suffix(".sha256").read_text(encoding="utf-8").split()[0]
    return [json.loads(x) for x in data.decode("utf-8").splitlines()][1:]


def numbers(text: str) -> set[str]:
    """Metindeki sayılar ('1.' gibi madde numaraları hariç); '1,5' ile '1.5' aynı, '15-20' iki sayı."""
    text = re.sub(r"(?m)^\s*\d+[.)]\s", "", re.sub(r"\[[a-z0-9-]+\]", "", text))
    return {m.replace(",", ".") for m in re.findall(r"\d+(?:[.,]\d+)?", text)}


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """k/n oranı için %95 Wilson güven aralığı."""
    p, d = k / n, 1 + z * z / n
    mid, half = (p + z * z / (2 * n)) / d, z * (p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5 / d
    return max(0.0, mid - half), min(1.0, mid + half)


def summary() -> None:
    """Yanıt ve iddia düzeyinde sayılar; alıntısı kaynakta geçmeyen iddia varsa durur."""
    rows = [json.loads(x) for x in next((REPORTS_DIR / "llm_runs").glob("step_accuracy_*.jsonl")).read_text("utf-8").splitlines()]
    claims = [json.loads(x) for x in (REPORTS_DIR / "step_accuracy_claims.jsonl").read_text("utf-8").splitlines()]
    with connect() as conn:
        src = {i: conn.execute("SELECT steps_text, (SELECT string_agg(raw, ' | ' ORDER BY position) FROM recipe_ingredients x "
                               "WHERE x.recipe_id = r.recipe_id) FROM recipes r WHERE recipe_id = %s", (i,)).fetchone()
               for i in {i for r in rows for i in r["recipes"]} | {c["recipe_id"] for c in claims}}
    for c in claims:
        assert any(c["source_quote"] in re.sub(r"\s+", " ", s) for s in src[c["recipe_id"]]), c
    for g in "AB":
        ids = [r["id"] for r in rows if r["group"] == g]
        for lab in ("yok", "çelişiyor", "belirsiz"):
            k = len({c["id"] for c in claims if c["id"] in ids and c["label"] == lab})
            lo, hi = wilson(k, len(ids))
            print(f"{g} en az bir '{lab}' içeren yanıt {k}/{len(ids)} (%95: {100 * lo:.0f}-{100 * hi:.0f}%)")
        for name, ranks in (("birinci tarif", {1}), ("ikinci/üçüncü tarif", {2, 3})):
            sub = [c for c in claims if c["id"] in ids and c["rank"] in ranks]
            print(f"  {name}: {len(sub)} iddia, {len({(c['id'], c['rank']) for c in sub})} tarif,",
                  {x: sum(c["label"] == x for c in sub) for x in ("var", "yok", "çelişiyor", "belirsiz")})
        print("  yapılış anlatmayan yanıt", len(set(ids) - {c["id"] for c in claims}))
    late = [c for c in claims if c["rank"] > 1 and c["source_quote"] not in re.sub(r"\s+", " ", src[c["recipe_id"]][0][:500])]
    print("ikinci/üçüncü tarifte ilk 500 karakterin dışına dayanan iddia:", late)
    print("anlatılan tariflerin kaynağında geçmeyen sayı:", {r["id"]: x for r in rows if (x := numbers(r["answer"]) - numbers(
        " ".join(p or "" for i in {c["recipe_id"] for c in claims if c["id"] == r["id"]} for p in src[i])))})


def run() -> None:
    """Soruları bir kez çalıştırır; her satır hemen diske yazılır."""
    from recipe_assistant.api.service import ChatService
    from recipe_assistant.assistant import RecipeAssistant, build_hybrid
    from recipe_assistant.db.recipes import RecipeRepository
    from recipe_assistant.ingest.canonical import Dictionary
    from recipe_assistant.llm import make_client
    from recipe_assistant.llm.analysis import ConversationState, LLMAnalyzer, RuleAnalyzer
    from recipe_assistant.llm.answer import GroundedAnswerer
    from recipe_assistant.retrieval import semantic, title
    from recipe_assistant.retrieval.query_parser import QueryParser

    llm = make_client()
    out = REPORTS_DIR / "llm_runs" / f"step_accuracy_{llm.model.replace('/', '_')}.jsonl"
    done = [json.loads(x) for x in out.read_text(encoding="utf-8").splitlines()] if out.exists() else []
    used, limits, sent, calls = sum(r["requests"] for r in done), {}, llm._transport, []

    def capped(*a):  # noqa: ANN002, ANN202 — istek sayısı burada kesin sınırlanır
        """İsteği gönderir ve sayar; istek sınırında ya da günlük kota dolunca durur."""
        nonlocal used
        if used >= MAX_REQUESTS:
            raise SystemExit(f"{MAX_REQUESTS} istek sınırı doldu")
        used += 1
        r = sent(*a)
        limits.update({k.lower(): v for k, v in r[1].items() if k.lower().startswith("x-ratelimit")})
        if r[0] == 429 and float({k.lower(): v for k, v in r[1].items()}.get("retry-after", 0) or 0) > 90:
            raise SystemExit("günlük sınır: uzun bekleme isteniyor, duruldu")
        return r

    llm._transport, complete = capped, llm.complete

    def recorded(messages, **kw):  # noqa: ANN001, ANN202, ANN003
        """LLM çağrısını yapar; son mesajı, yanıtı ve token sayılarını kaydeder."""
        r = complete(messages, **kw)
        calls.append({"json": bool(kw.get("json_mode")), "user": messages[-1]["content"], "reply": r.text,
                      "tokens": [r.prompt_tokens, r.completion_tokens]})
        return r

    llm.complete = recorded
    parser = QueryParser(Dictionary.load())
    with connect() as conn:
        for s in semantic.SESSION_SQL + title.SESSION_SQL:
            conn.execute(s)
        hybrid, repo = build_hybrid(conn), RecipeRepository(conn)

        def bot(analyzer, client):  # noqa: ANN001, ANN202 — api/main.py'deki kurulumun aynısı
            """Verilen analizci ve LLM istemcisiyle asistan kurar."""
            return RecipeAssistant(analyzer, hybrid, GroundedAnswerer(client, repo), coverage=hybrid.structured,
                                   titles=hybrid.title, vocabulary=hybrid.keyword, relax=parser.relax)

        service = ChatService(bot(LLMAnalyzer(llm, parser), llm), bot(RuleAnalyzer(parser), None), details=repo,
                              groups=parser.exclusion_groups())
        for q in load():
            if q["id"] in {r["id"] for r in done}:
                continue
            calls.clear()
            before, res = used, service.chat("olcum", q["question"], ConversationState())
            row = q | {"requests": used - before, "mode": res.mode, "kind": res.kind, "answer": res.answer,
                       "notes": res.notes, "recipes": [r.id for r in res.recipes], "calls": list(calls), "limits": dict(limits)}
            with out.open("a", encoding="utf-8", newline="\n") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(q["id"], res.mode, res.kind, len(res.answer), "istek", used, limits.get("x-ratelimit-remaining-requests"), flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--freeze", metavar="OKUNANLAR.json", help="daha önce okunan tarif kimlikleri (liste)")
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--summary", action="store_true")
    args = ap.parse_args()
    if args.freeze:
        freeze(args.freeze)
    elif args.run:
        run()
    elif args.summary:
        summary()
    else:
        ap.print_help()
