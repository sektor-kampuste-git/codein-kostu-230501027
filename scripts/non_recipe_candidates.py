"""reports/non_recipe_candidates.md: başlığı ipucu/teknik anlatan kayıtlar (silinmez, yalnızca aday)."""
import json

from recipe_assistant.config import PROCESSED_JSONL, REPORTS_DIR
from recipe_assistant.ingest.tips import TIP_RE, is_tip_candidate


def main() -> None:
    """İpucu/teknik adaylarını listeleyen raporu yazar."""
    recs = [json.loads(line) for line in open(PROCESSED_JSONL, encoding="utf-8")]
    hits = sorted((r for r in recs if is_tip_candidate(r["title"])), key=lambda r: r["title"])
    out = [
        "# Tarif dışı (ipucu/teknik) aday kayıtlar",
        "",
        f"{len(hits)} / {len(recs)} kayıt başlık kuralıyla işaretlendi (`recipes.is_tip_candidate`). "
        "Hiçbiri silinmedi; retrieval'da dışlanıp dışlanmayacağına proje sahibi karar verecek.",
        "",
        f"Kural (`src/recipe_assistant/ingest/tips.py`): `{TIP_RE.pattern}`",
        "",
        "Not: 'Kışlık ... Konservesi' gibi saklama tarifleri gerçek tarif sayıldı, işaretlenmedi. "
        "'Erişte Nasıl Yapılır' gibi kayıtlar gerçek tarif olabilir; aday listesindedir.",
        "",
        "| başlık | recipe_id | malzeme sayısı |",
        "|---|---|---|",
        *[f"| {r['title']} | `{r['recipe_id']}` | {len(r['ingredients'])} |" for r in hits],
        "",
    ]
    (REPORTS_DIR / "non_recipe_candidates.md").write_text("\n".join(out), encoding="utf-8")
    print(len(hits))


if __name__ == "__main__":
    main()
