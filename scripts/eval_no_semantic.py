"""Anlam araması açık/kapalı karşılaştırması: sekiz etiketli set, LLM'siz hat -> reports/no_semantic_eval.md.

Ücretsiz sunucuda bge-m3 için bellek yok; bu ölçüm kapalıyken ne kaybedildiğini gösterir. Kapalı durumda kosinüs ne aday
havuzuna, ne sıralamaya, ne güven eşiğine girer. Setler geliştirme sırasında görüldü: sonuçlar iyimserdir.
Çalıştırma: $env:PYTHONPATH="src;scripts"; .venv\\Scripts\\python.exe scripts\\eval_no_semantic.py
"""
from datetime import date

from eval_llm import ALL_CANONICALS_SQL, SETS, _f, connect, load_labeled, load_v3, metrics, run_record
from eval_retrieval import load_queries, load_v2
from recipe_assistant.assistant import RecipeAssistant, build_hybrid
from recipe_assistant.config import REPORTS_DIR
from recipe_assistant.db.recipes import RecipeRepository
from recipe_assistant.ingest.canonical import Dictionary
from recipe_assistant.llm.analysis import RuleAnalyzer
from recipe_assistant.llm.answer import GroundedAnswerer
from recipe_assistant.retrieval.query_parser import QueryParser

COLUMNS = {"nDCG@5": ("nDCG@5", False), "MRR": ("MRR", False), "policy": ("beklenen davranış", True),
           "false_reject": ("yanlış ret", True), "S6_ret": ("veride olmayanı ret", True), "excl_violation": ("dışlama ihlali", True)}


def main() -> None:
    """İki yapılandırmayı aynı veritabanında, aynı ayrıştırıcıyla çalıştırır ve raporu yazar."""
    sets = {"v1": load_queries(), "v2": load_v2()[0], "v3": load_v3()[0], **{n: load_labeled(n)[0] for n in SETS}}
    parser = QueryParser(Dictionary.load())
    out = [f"# Anlam araması açık ve kapalı ({date.today():%Y-%m-%d})", "",
           "**Kirli / iyimser:** setlerin hepsi geliştirme sırasında görüldü. LLM'siz hat, sekiz etiketli set. Kapalıyken kosinüs "
           "aday havuzuna, sıralamaya ve güven eşiğine girmez; ağırlıklar ve eşik değişmedi.", "",
           "| set (soru) | anlam araması | " + " | ".join(c for c, _ in COLUMNS.values()) + " |", "|---|---|" + "---|" * len(COLUMNS)]
    changed = []
    with connect() as conn:
        allcanon: dict[str, set[str]] = {}
        for rid, name, parent in conn.execute(ALL_CANONICALS_SQL).fetchall():
            allcanon.setdefault(rid, set()).update(x for x in (name, parent) if x)
        rows = {}
        for on in (True, False):
            hybrid = build_hybrid(conn, semantic=on)
            bot = RecipeAssistant(RuleAnalyzer(parser), hybrid, GroundedAnswerer(None, RecipeRepository(conn)),
                                  coverage=hybrid.structured, titles=hybrid.title, vocabulary=hybrid.keyword, relax=parser.relax)
            rows[on] = {name: [run_record(bot, r, None) for r in recs] for name, recs in sets.items()}
        for name, recs in sets.items():
            for on in (True, False):
                m = metrics(rows[on][name], recs, allcanon, False)
                out.append(f"| {name} ({len(recs)}) | {'açık' if on else 'kapalı'} | "
                           + " | ".join(_f(m[k], pct) for k, (_, pct) in COLUMNS.items()) + " |")
            for rec, a, b in zip(recs, rows[True][name], rows[False][name]):
                if a["kind"] != b["kind"] or bool(a["ranked"]) != bool(b["ranked"]):
                    changed.append(f"| {name} | {rec['id']} | {' → '.join(rec['messages'])} | {rec['expected_behavior']} "
                                   f"| {a['kind']} | {b['kind']} |")
    out += ["", f"## Yanıt türü değişen sorular ({len(changed)})", "", "| set | id | soru | beklenen | açık | kapalı |",
            "|---|---|---|---|---|---|", *changed, ""]
    (REPORTS_DIR / "no_semantic_eval.md").write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out))


if __name__ == "__main__":
    main()
