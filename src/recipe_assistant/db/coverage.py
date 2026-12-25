"""Kullanıcının malzemelerine göre tarif kapsamı (yapısal eşleştirme).

Zorunlu malzeme = isteğe bağlı olmayan satırların kanonikleri; staple ve gereçler sayılmaz.
Eşlenmemiş zorunlu satır '?ham ad' olarak eksik sayılır. Üst malzeme (parent) kullanıcıdaysa çocuğu da karşılanır.
"""
import psycopg

from recipe_assistant.retrieval.lexicon import GENERIC_OF

REQUIRED_SQL = """
SELECT ri.recipe_id, i.canonical_name, p.canonical_name
FROM recipe_ingredients ri
JOIN recipe_ingredient_canonicals l ON l.recipe_ingredient_id = ri.id
JOIN ingredients i ON i.canonical_ingredient_id = l.canonical_ingredient_id
LEFT JOIN ingredients p ON p.canonical_ingredient_id = i.parent_id
WHERE NOT ri.optional AND NOT i.is_pantry_staple AND NOT i.is_equipment
UNION ALL
SELECT ri.recipe_id, '?' || coalesce(ri.name, ri.raw), NULL FROM recipe_ingredients ri
WHERE NOT ri.optional
  AND NOT EXISTS (SELECT 1 FROM recipe_ingredient_canonicals l WHERE l.recipe_ingredient_id = ri.id)
"""

STAPLE_SQL = """
SELECT DISTINCT ri.recipe_id, i.canonical_name
FROM recipe_ingredients ri
JOIN recipe_ingredient_canonicals l ON l.recipe_ingredient_id = ri.id
JOIN ingredients i ON i.canonical_ingredient_id = l.canonical_ingredient_id
WHERE NOT ri.optional AND i.is_pantry_staple AND NOT i.is_equipment
"""


def staple_sets(conn: psycopg.Connection) -> dict[str, set[str]]:
    """recipe_id -> zorunlu satırlardaki temel malzemeler (eksik sayılmayanlar)."""
    out: dict[str, set[str]] = {}
    for rid, name in conn.execute(STAPLE_SQL).fetchall():
        out.setdefault(rid, set()).add(name)
    return out


def required_sets(conn: psycopg.Connection) -> dict[str, dict[str, str | None]]:
    """recipe_id -> {zorunlu kanonik: parent}. Yalnızca ipucu adayı olmayan tarifler."""
    tips = {r for r, in conn.execute("SELECT recipe_id FROM recipes WHERE is_tip_candidate").fetchall()}
    out: dict[str, dict[str, str | None]] = {
        r: {} for r, in conn.execute("SELECT recipe_id FROM recipes WHERE NOT is_tip_candidate").fetchall()
    }
    for rid, name, parent in conn.execute(REQUIRED_SQL).fetchall():
        if rid not in tips:
            out[rid][name] = parent or GENERIC_OF.get(name)
    return out


def missing(required: dict[str, str | None], have: set[str]) -> list[str]:
    """Kullanıcının sahip olmadığı zorunlu malzemeler; üst malzemesi kullanıcıda olan alt tür karşılanmış sayılır."""
    return sorted(c for c, p in required.items() if c not in have and p not in have)
