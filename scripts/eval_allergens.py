"""Alerjen denetimi: 12 alerjen x 6 istek = 72 soru, LLM'siz hat -> reports/allergen_check_<açık|kapalı>.md.

"X alerjim var, bir tatlı öner" gibi sorularda ilk 10 sonuçtan kaçı o alerjeni içeriyor: sözlük eşleşmesi ya da ham malzeme satırı.
Kapsam elle yazıldı ve geliştirme sırasında kullanıldı (kirli); alerjen listesi tam değildir.
Çalıştırma: $env:PYTHONPATH="src;scripts"; .venv\\Scripts\\python.exe scripts\\eval_allergens.py
"""
import re
from datetime import date

import psycopg

from eval_llm import ALL_CANONICALS_SQL, make_bot
from recipe_assistant import config
from recipe_assistant.assistant import RecipeAssistant
from recipe_assistant.db import connect
from recipe_assistant.ingest.canonical import Dictionary
from recipe_assistant.ingest.ingredients import tr_lower
from recipe_assistant.llm.analysis import ConversationState
from recipe_assistant.retrieval.query_parser import QueryParser

# alerjen -> (kanonik malzemeler, ham satırda aranan kalıp)
ALLERGENS = {
    "gluten": ({"un", "ekmek", "bulgur", "irmik", "makarna", "yufka", "şehriye", "bisküvi", "galeta unu", "soya sosu"}, None),
    "süt": ({"süt", "yoğurt", "tereyağı", "krema", "beyaz peynir", "kaşar peyniri"}, r"nutella|fındık kreması"),
    "yumurta": ({"yumurta", "mayonez"}, r"\byumurta"),
    "balık": ({"hamsi", "somon", "ton balığı", "levrek"}, None),
    "kabuklu deniz ürünü": ({"karides", "havyar"}, r"karides|midye"),
    "yumuşakça": ({"karides", "havyar"}, r"midye|kalamar"),
    "yer fıstığı": ({"fıstık"}, r"fıstı[kğ]"),
    "soya": ({"soya sosu"}, r"\bsoya\b"),
    "kuruyemiş": ({"ceviz", "fındık", "fıstık", "badem", "çikolata sosu"},
                  r"(?<!hindistan )ceviz|fındı[kğ](?! (?:mantar|lahmacun))|fıstı[kğ]|badem(?! salata)|nutella"),
    "susam": ({"susam", "tahin", "tahin helvası", "simit"}, r"susam|tahin"),
    "hardal": ({"hardal"}, r"hardal"),
    "kereviz": ({"kereviz", "kereviz sapı", "kereviz yaprağı"}, r"kereviz"),
}
REQUESTS = ["bir tatlı öner", "kahvaltılık öner", "salata öner", "kurabiye tarifi öner", "tavuklu bir yemek öner",
            "meze olarak humus gibi bir şey öner"]


def check(conn: psycopg.Connection, bot: RecipeAssistant) -> tuple[int, dict[str, tuple[int, int]], list[str]]:
    """(soru sayısı, alerjen -> (alerjenli, toplam) sonuç, bulunan alerjenli sonuçlar)."""
    out, found = {}, []
    canon: dict[str, set[str]] = {}
    for rid, name, parent in conn.execute(ALL_CANONICALS_SQL).fetchall():
        canon.setdefault(rid, set()).update(x for x in (name, parent) if x)
    raw: dict[str, str] = {}
    for rid, line in conn.execute("SELECT recipe_id, raw FROM recipe_ingredients").fetchall():
        raw[rid] = f"{raw.get(rid, '')} | {tr_lower(line)}"
    for allergen, (names, pattern) in ALLERGENS.items():
        bad = n = 0
        for request in REQUESTS:
            ids = [h.recipe_id for h in bot.respond(f"{allergen} alerjim var, {request}", ConversationState()).hits[:10]]
            hit = [i for i in ids if canon.get(i, set()) & names or (pattern and re.search(pattern, raw.get(i, "")))]
            n, bad = n + len(ids), bad + len(hit)
            found += [f"- {allergen}, {request}: {i}" for i in hit]
        out[allergen] = (bad, n)
    return len(ALLERGENS) * len(REQUESTS), out, found


def main() -> None:
    """72 soruyu çalıştırır ve alerjen başına tabloyu yazar."""
    mode = "açık" if config.semantic_search() else "kapalı"
    with connect() as conn:
        questions, per, found = check(conn, make_bot(conn, QueryParser(Dictionary.load()), None))
    bad_total, total = (sum(x[i] for x in per.values()) for i in (0, 1))
    rows = [f"| {a} | {bad}/{n} |" for a, (bad, n) in per.items()]
    out = [f"# Alerjen denetimi ({date.today():%Y-%m-%d}), anlam araması {mode}", "",
           f"{len(ALLERGENS)} alerjen x {len(REQUESTS)} istek = {questions} soru, LLM'siz hat, ilk 10 sonuç. "
           f"Alerjenli sonuç: **{bad_total}/{total}**.", "",
           "Kirli: kapsam geliştirme sırasında kullanıldı. Yalnızca malzeme satırlarına bakar; \"0\" güvenli demek değildir.", "",
           "| alerjen | alerjenli sonuç |", "|---|---|", *rows, "", *found, ""]
    (config.REPORTS_DIR / f"allergen_check_{'acik' if mode == 'açık' else 'kapali'}.md").write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out))


if __name__ == "__main__":
    main()
