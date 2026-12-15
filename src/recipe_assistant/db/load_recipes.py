"""recipes.jsonl -> PostgreSQL. Idempotent: değişmeyen tarifler (load_hash) atlanır. Tek transaction."""
import hashlib
from pathlib import Path

import psycopg

from recipe_assistant.config import MIGRATIONS_DIR, PROCESSED_JSONL
from recipe_assistant.db import connect
from recipe_assistant.ingest.tips import is_tip_candidate
from recipe_assistant.schema import Recipe


UPSERT = """
INSERT INTO recipes (recipe_id, title, steps_text, servings, prep_min, cook_min,
                     source_name, source_dataset, license_note, content_hash, load_hash)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
ON CONFLICT (recipe_id) DO UPDATE SET
    title = EXCLUDED.title, steps_text = EXCLUDED.steps_text, servings = EXCLUDED.servings,
    prep_min = EXCLUDED.prep_min, cook_min = EXCLUDED.cook_min, source_name = EXCLUDED.source_name,
    source_dataset = EXCLUDED.source_dataset, license_note = EXCLUDED.license_note,
    content_hash = EXCLUDED.content_hash, load_hash = EXCLUDED.load_hash
"""
INSERT_ING = """
INSERT INTO recipe_ingredients (recipe_id, position, raw, grp, quantity_min, quantity_max,
                                unit, name, note, optional)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
"""


def load_hash(r: Recipe) -> str:
    """Ayrıştırılmış kaydın tamamının özeti; ayrıştırıcı değişince de yeniden yükleme tetiklenir."""
    return hashlib.sha256(r.model_dump_json().encode()).hexdigest()


def migrate(conn: psycopg.Connection) -> None:
    """db/migrations altındaki SQL dosyalarını sırayla uygular (hepsi idempotent)."""
    with conn.transaction():
        for sql in sorted(MIGRATIONS_DIR.glob("*.sql")):
            conn.execute(sql.read_text(encoding="utf-8"))


def load(conn: psycopg.Connection, path: Path = PROCESSED_JSONL) -> dict:
    """recipes.jsonl'i tek transaction'da yükler; load_hash değişmeyen tarifler atlanır.

    Değişen tariflerin malzeme ve kategori satırları silinip yeniden yazılır. (toplam, değişen) döner.
    """
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    recipes = [Recipe.model_validate_json(line) for line in lines if line.strip()]
    with conn.transaction(), conn.cursor() as cur:
        existing = dict(cur.execute("SELECT recipe_id, load_hash FROM recipes").fetchall())
        changed = [r for r in recipes if existing.get(r.recipe_id) != load_hash(r)]
        ids = [r.recipe_id for r in changed]
        cur.executemany(UPSERT, [
            (r.recipe_id, r.title, r.steps_text, r.servings, r.prep_min, r.cook_min,
             r.source_name, r.source_dataset, r.license_note, r.content_hash, load_hash(r))
            for r in changed
        ])
        cur.execute("DELETE FROM recipe_ingredients WHERE recipe_id = ANY(%s)", (ids,))
        cur.execute("DELETE FROM recipe_categories WHERE recipe_id = ANY(%s)", (ids,))
        cur.executemany(INSERT_ING, [
            (r.recipe_id, i, x.raw, x.group, x.quantity_min, x.quantity_max, x.unit, x.name, x.note, x.optional)
            for r in changed for i, x in enumerate(r.ingredients)
        ])
        cur.executemany(
            "INSERT INTO recipe_categories (recipe_id, category) VALUES (%s, %s)",
            [(r.recipe_id, c) for r in changed for c in dict.fromkeys(r.categories)],
        )
        cur.executemany(
            "UPDATE recipes SET is_tip_candidate = %s WHERE recipe_id = %s AND is_tip_candidate <> %s",
            [(is_tip_candidate(r.title), r.recipe_id, is_tip_candidate(r.title)) for r in recipes],
        )
    # shortcut: jsonl'den çıkarılan tarifler DB'den silinmez; gerekirse prune adımı eklenmeli.
    return {"total": len(recipes), "changed": len(changed)}


def main() -> None:
    """Migration'ları uygular, tarifleri yükler ve kanonik sözlüğü uygular."""
    from recipe_assistant.db.load_dictionary import apply_dictionary

    with connect() as conn:
        migrate(conn)
        print(load(conn))
        print(apply_dictionary(conn))


if __name__ == "__main__":
    main()
