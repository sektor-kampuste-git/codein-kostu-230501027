"""Yanıt üretimi için tarif kartları: başlık, kanonik malzemeler ve yapılış metni."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable

import psycopg

CARDS_SQL = """
-- sütun sırası RecipeCard alan sırasıyla aynı: (id, başlık, malzemeler, yapılış)
SELECT r.recipe_id, r.title,
       coalesce((SELECT string_agg(DISTINCT i.canonical_name, ', ')
                 FROM recipe_ingredients ri
                 JOIN recipe_ingredient_canonicals l ON l.recipe_ingredient_id = ri.id
                 JOIN ingredients i ON i.canonical_ingredient_id = l.canonical_ingredient_id
                 WHERE ri.recipe_id = r.recipe_id AND NOT i.is_equipment), ''),
       r.steps_text
FROM recipes r WHERE r.recipe_id = ANY(%s)
"""


@dataclass
class RecipeCard:
    """LLM bağlamına giden tarif özeti."""

    recipe_id: str
    title: str
    ingredients: str
    steps: str


@runtime_checkable
class RecipeSource(Protocol):
    """Tarif kartı kaynağı (yanıt üretimi bu arayüze bağlıdır)."""

    def cards(self, ids: list[str]) -> list[RecipeCard]:
        """Verilen sırayla kartlar (bulunmayan ID atlanır)."""
        ...


class RecipeRepository:
    """Tarif kartlarını veritabanından okur."""

    def __init__(self, conn: psycopg.Connection) -> None:
        self._conn = conn

    def cards(self, ids: list[str]) -> list[RecipeCard]:
        """Verilen sırayla kartlar (bulunmayan ID atlanır)."""
        rows = {r[0]: RecipeCard(*r) for r in self._conn.execute(CARDS_SQL, (ids,)).fetchall()}
        return [rows[i] for i in ids if i in rows]

    def detail(self, recipe_id: str) -> RecipeDetail | None:
        """Başlık, malzeme satırları (konum sırasıyla, kanonik adlarıyla) ve yapılış; tarif yoksa None."""
        row = self._conn.execute(DETAIL_SQL, (recipe_id,)).fetchone()
        if row is None:
            return None
        lines = [IngredientRow(*r[:8], list(r[8])) for r in self._conn.execute(LINES_SQL, (recipe_id,)).fetchall()]
        title, steps, servings, prep, cook = row
        return RecipeDetail(recipe_id, title, lines, steps, servings, prep, cook)


DETAIL_SQL = "SELECT title, steps_text, servings, prep_min, cook_min FROM recipes WHERE recipe_id = %s"
LINES_SQL = """
SELECT ri.grp, ri.raw, ri.quantity_min, ri.quantity_max, ri.unit, ri.name, ri.note, ri.optional,
       coalesce(array_agg(i.canonical_name ORDER BY i.canonical_name) FILTER (WHERE i.canonical_name IS NOT NULL),
                '{}')
FROM recipe_ingredients ri
LEFT JOIN recipe_ingredient_canonicals l ON l.recipe_ingredient_id = ri.id
LEFT JOIN ingredients i ON i.canonical_ingredient_id = l.canonical_ingredient_id AND NOT i.is_equipment
WHERE ri.recipe_id = %s
GROUP BY ri.id ORDER BY ri.position
"""


@dataclass
class IngredientRow:
    """Kaynaktaki bir malzeme satırı (grup başlığı, ham metin, ayrıştırılmış alanlar) ve eşlendiği kanonik adlar."""

    group: str | None
    raw: str
    quantity_min: float | None
    quantity_max: float | None
    unit: str | None
    name: str | None
    note: str | None
    optional: bool
    canonicals: list[str]


@dataclass
class RecipeDetail:
    """Tarif ayrıntısı: veritabanından olduğu gibi (LLM yok)."""

    recipe_id: str
    title: str
    ingredients: list[IngredientRow]
    steps_text: str
    servings: int | None
    prep_min: int | None
    cook_min: int | None


@runtime_checkable
class RecipeDetailSource(Protocol):
    """Tarif ayrıntısı kaynağı (web API'nin 'Nasıl yapılır' bölümü)."""

    def detail(self, recipe_id: str) -> RecipeDetail | None:
        """Tarif yoksa None."""
        ...

