"""Getirici (retriever) arayüzü ve sonuç tipi. Birleştirici katman (hibrit) yalnızca bu protokole bağlıdır."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable

from recipe_assistant.retrieval.query_parser import ParsedQuery

# Ortak SQL filtresi (`r` = recipes): ipucu adayı değil, istenen kategorilerin tümüne sahip, hariç tutulan
# malzemeyi (alt türleri dahil, isteğe bağlı/staple satırlar da) içermiyor. Parametreler: %(cats)s, %(excl)s.
FILTER_SQL = """NOT r.is_tip_candidate
  AND (SELECT count(*) FROM recipe_categories c
       WHERE c.recipe_id = r.recipe_id AND c.category = ANY(%(cats)s)) = cardinality(%(cats)s::text[])
  AND NOT EXISTS (
      SELECT 1 FROM recipe_ingredients ri
      JOIN recipe_ingredient_canonicals l ON l.recipe_ingredient_id = ri.id
      JOIN ingredients i ON i.canonical_ingredient_id = l.canonical_ingredient_id
      LEFT JOIN ingredients p ON p.canonical_ingredient_id = i.parent_id
      WHERE ri.recipe_id = r.recipe_id
        AND (i.canonical_name = ANY(%(excl)s) OR p.canonical_name = ANY(%(excl)s)))"""


@dataclass
class Hit:
    """Tek tarif sonucu. `missing`/`matched` yalnızca yapısal eşleştirici tarafından doldurulur."""

    recipe_id: str
    score: float
    missing: list[str] | None = None
    matched: list[str] = field(default_factory=list)


@runtime_checkable
class Retriever(Protocol):
    """Ayrıştırılmış sorudan skora göre azalan sıralı en fazla `k` tarif döner."""

    def search(self, query: ParsedQuery, k: int) -> list[Hit]:
        """Sorgu için en iyi `k` sonucu döner."""
        ...


@runtime_checkable
class CoverageIndex(Retriever, Protocol):
    """Malzeme kapsamı sağlayan getirici (yapısal eşleştirici): hibrit skor ve takip sorusu eksikleri için."""

    def hit_for(self, query: ParsedQuery, recipe_id: str) -> Hit | None:
        """Tek tarifin skoru, eksikleri ve kullanılan malzemeleri; eşleşmiyorsa None."""
        ...

    def coverage(self, query: ParsedQuery, recipe_id: str) -> tuple[float, int, list[str]] | None:
        """(karşılanan zorunlu oranı, zorunlu sayısı, eksikler) ya da None."""
        ...

    def in_categories(self, recipe_id: str, categories: list[str]) -> bool:
        """Tarif istenen kategorilerin tümüne sahip mi."""
        ...


@runtime_checkable
class Vocabulary(Retriever, Protocol):
    """Sözcük dağarcığı bilen getirici (tam metin): veride hiç geçmeyen sözcükleri bulur."""

    def unknown_terms(self, words: list[str]) -> list[str]:
        """Hiçbir tarifte geçmeyen sözcükler."""
        ...


@runtime_checkable
class TitleIndex(Retriever, Protocol):
    """Başlık dizini: yemek adının bir başlıkta geçip geçmediğini söyler."""

    def has_dish(self, dish_name: str) -> bool:
        """Ad (katlanmış/benzer yazımıyla) bir başlıkta geçiyor mu."""
        ...
