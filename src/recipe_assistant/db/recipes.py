"""Yanıt üretimi için tarif kartları: başlık, kanonik malzemeler ve yapılış metni."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable

import psycopg

CARDS_SQL = """
SELECT r.recipe_id, r.title, r.steps_text,
       coalesce((SELECT string_agg(DISTINCT i.canonical_name, ', ')
                 FROM recipe_ingredients ri
                 JOIN recipe_ingredient_canonicals l ON l.recipe_ingredient_id = ri.id
                 JOIN ingredients i ON i.canonical_ingredient_id = l.canonical_ingredient_id
                 WHERE ri.recipe_id = r.recipe_id AND NOT i.is_equipment), '')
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
