"""Yapısal eşleştirici: kullanıcının malzemeleriyle tarif kapsamı, eksik zorunlu malzemeler ve filtreler.

Zorunlu malzeme kuralı `db/coverage.py` ile aynıdır (staple, gereç, isteğe bağlı hariç; üst malzeme alt türü
karşılar; ipucu adayları hariç). Veriler (~3.300 tarif) kurulumda tek seferde SQL ile okunur, skor Python'da
hesaplanır: soru başına veritabanı gidiş-dönüşü olmaz ve eksik listesi doğrudan üretilir.
shortcut: tüm zorunlu kümeler bellekte; tarif sayısı ~100 bini aşarsa skoru SQL'e (GROUP BY) taşı.
"""
from __future__ import annotations

import psycopg

from recipe_assistant.db.coverage import missing, required_sets
from recipe_assistant.retrieval.base import Hit
from recipe_assistant.retrieval.query_parser import ParsedQuery

# Herhangi bir satırdaki (staple/isteğe bağlı dahil) kanonik ve üst malzemesi: hariç tutma filtresi için.
ALL_CANONICALS_SQL = """
SELECT ri.recipe_id, i.canonical_name, p.canonical_name
FROM recipe_ingredients ri
JOIN recipe_ingredient_canonicals l ON l.recipe_ingredient_id = ri.id
JOIN ingredients i ON i.canonical_ingredient_id = l.canonical_ingredient_id
LEFT JOIN ingredients p ON p.canonical_ingredient_id = i.parent_id
"""

CATEGORY_BONUS = 0.1  # kategori ipucu: malzemeli soruda yumuşak tercih


class StructuredMatcher:
    """Malzeme kapsamına göre sıralayan getirici.

    Skor = 0,5 × kapsama (karşılanan zorunlu / zorunlu) + 0,5 × kullanıcının kullanılan malzeme oranı
    + kategori ipucu bonusu. En az bir kullanıcı malzemesi tarifte olmalı. Malzemesiz, yalnız kategorili soruda
    kategori(ler)in tümüne sahip tarifler az zorunlu malzemeliden çoğa doğru döner.
    """

    def __init__(self, conn: psycopg.Connection) -> None:
        self._required = required_sets(conn)
        self._all: dict[str, set[str]] = {}
        for rid, name, parent in conn.execute(ALL_CANONICALS_SQL).fetchall():
            self._all.setdefault(rid, set()).update(x for x in (name, parent) if x)
        self._cats: dict[str, set[str]] = {}
        for rid, cat in conn.execute("SELECT recipe_id, category FROM recipe_categories").fetchall():
            self._cats.setdefault(rid, set()).add(cat)

    def search(self, query: ParsedQuery, k: int) -> list[Hit]:
        """Kapsama skoruna göre en iyi `k` tarif; hariç tutulan malzemeyi içeren tarifler elenir."""
        hits = [h for rid in self._required if (h := self.hit_for(query, rid)) is not None]
        hits.sort(key=lambda h: (-h.score, len(h.missing or []), h.recipe_id))
        return hits[:k]

    def hit_for(self, query: ParsedQuery, recipe_id: str) -> Hit | None:
        """Tek tarifin skoru, eksikleri ve kullanılan malzemeleri; eşleşmiyor ya da filtreye takılıyorsa None."""
        req = self._required.get(recipe_id)
        if not req or set(query.excluded) & self._all.get(recipe_id, set()):
            return None
        have, cats = set(query.ingredients), set(query.categories)
        rcats = self._cats.get(recipe_id, set())
        miss = missing(req, have)
        if not have:
            return Hit(recipe_id, 1.0 / (1 + len(req)), miss, []) if cats and cats <= rcats else None
        used = sorted(u for u in have if any(u in (c, p) for c, p in req.items()))
        if not used:
            return None
        score = 0.5 * (len(req) - len(miss)) / len(req) + 0.5 * len(used) / len(have)
        if cats:
            score += CATEGORY_BONUS * len(cats & rcats) / len(cats)
        return Hit(recipe_id, score, miss, used)

    def coverage(self, query: ParsedQuery, recipe_id: str) -> tuple[float, int, list[str]] | None:
        """(karşılanan zorunlu oranı, zorunlu sayısı, eksikler); tarif yoksa ya da zorunlusu yoksa None."""
        req = self._required.get(recipe_id)
        if not req:
            return None
        miss = missing(req, set(query.ingredients))
        return (len(req) - len(miss)) / len(req), len(req), miss

    def in_categories(self, recipe_id: str, categories: list[str]) -> bool:
        """Tarif istenen kategorilerin tümüne sahip mi."""
        return set(categories) <= self._cats.get(recipe_id, set())
