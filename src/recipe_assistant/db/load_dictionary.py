"""Sözlüğü (data/dictionary/ingredients.csv) DB'ye yükler ve tüm malzeme satırlarını yeniden eşler.

Idempotent: her çalıştırmada eşanlamlar ve bağlantılar sözlükten baştan kurulur. Tek transaction.
"""
import psycopg

from recipe_assistant.ingest.canonical import Dictionary, exclusion_tags, map_name, title_tags


def apply_dictionary(conn: psycopg.Connection, d: Dictionary | None = None) -> dict:
    """Sözlüğü ingredients/ingredient_synonyms tablolarına yazar ve tüm satırları yeniden eşler.

    Idempotent ve tek transaction; (kanonik sayısı, satır sayısı, eşlenen satır) sözlüğü döner.
    """
    d = d or Dictionary.load()
    with conn.transaction(), conn.cursor() as cur:
        cur.executemany(
            "INSERT INTO ingredients (canonical_name, is_pantry_staple, is_equipment, category) VALUES (%s, %s, %s, %s)"
            " ON CONFLICT (canonical_name) DO UPDATE SET is_pantry_staple = EXCLUDED.is_pantry_staple,"
            " is_equipment = EXCLUDED.is_equipment, category = EXCLUDED.category",
            [(n, d.staple[n], d.equipment[n], d.category[n]) for n in d.parent],
        )
        # shortcut: sözlükten çıkarılan kanonikler DB'de kalır (eşanlamları/bağlantıları silinir).
        ids = dict(cur.execute("SELECT canonical_name, canonical_ingredient_id FROM ingredients").fetchall())
        cur.executemany(
            "UPDATE ingredients SET parent_id = %s WHERE canonical_ingredient_id = %s",
            [(ids[p] if p else None, ids[n]) for n, p in d.parent.items()],
        )
        cur.execute("DELETE FROM ingredient_synonyms")
        cur.executemany(
            "INSERT INTO ingredient_synonyms (synonym, canonical_ingredient_id) VALUES (%s, %s)",
            [(syn, ids[n]) for syn, n in d.lookup.items()],
        )

        rows = cur.execute("SELECT id, recipe_id, coalesce(name, raw) FROM recipe_ingredients").fetchall()
        links, first, linked, tags = [], [], {}, {}
        for rid, recipe, name in rows:
            matched = [(c, how) for c, how in map_name(name, d) if c]
            links += [(rid, ids[c], how) for c, how in matched]
            first.append((rid, ids[matched[0][0]] if matched else None))
            linked.setdefault(recipe, set()).update(c for c, _ in matched)
            for c in exclusion_tags(name, d):
                tags.setdefault((recipe, c), "line")
        for recipe, title in cur.execute("SELECT recipe_id, title FROM recipes").fetchall():
            for c in title_tags(title, d):
                tags.setdefault((recipe, c), "title")
        tag_rows = [(r, ids[c], src) for (r, c), src in tags.items() if c not in linked.get(r, set())]
        cur.execute("DELETE FROM recipe_ingredient_canonicals")
        with cur.copy("COPY recipe_ingredient_canonicals (recipe_ingredient_id, canonical_ingredient_id,"
                      " match_method) FROM STDIN") as cp:
            for row in links:
                cp.write_row(row)
        cur.execute("DELETE FROM recipe_exclusion_tags")
        with cur.copy("COPY recipe_exclusion_tags (recipe_id, canonical_ingredient_id, source) FROM STDIN") as cp:
            for row in tag_rows:
                cp.write_row(row)
        cur.execute("CREATE TEMP TABLE _first (id bigint, cid integer) ON COMMIT DROP")
        with cur.copy("COPY _first FROM STDIN") as cp:
            for row in first:
                cp.write_row(row)
        cur.execute(
            "UPDATE recipe_ingredients ri SET canonical_ingredient_id = f.cid FROM _first f"
            " WHERE ri.id = f.id AND ri.canonical_ingredient_id IS DISTINCT FROM f.cid"
        )
    mapped = sum(1 for _, c in first if c)
    return {"canonicals": len(d.parent), "lines": len(rows), "lines_with_canonical": mapped, "exclusion_tags": len(tag_rows)}
