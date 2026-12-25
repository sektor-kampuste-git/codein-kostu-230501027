"""Anlamsal getirici: soru embedding'i ile tarif temsilleri arasında cosine benzerliği (pgvector, HNSW)."""
from __future__ import annotations

from collections.abc import Sequence

import psycopg
from psycopg import sql

from recipe_assistant.embedding import Embedder
from recipe_assistant.embedding.store import REPRESENTATIONS, to_pgvector
from recipe_assistant.retrieval.base import FILTER_SQL, Hit
from recipe_assistant.retrieval.query_parser import ParsedQuery

# Model ve temsil SQL'e sabit (Literal) olarak girer: kısmi HNSW indeksinin koşuluyla birebir eşleşmeli.
_SEARCH = """
SELECT e.recipe_id, 1 - (e.embedding::vector({dim}) <=> %(v)s::vector({dim})) AS cos
FROM recipe_embeddings e JOIN recipes r ON r.recipe_id = e.recipe_id
WHERE e.model_id = {model} AND e.representation = {rep} AND """ + FILTER_SQL + """
ORDER BY e.embedding::vector({dim}) <=> %(v)s::vector({dim})
LIMIT %(n)s
"""


# Filtreli HNSW taramasında sonuç eksik kalmasın diye (pgvector 0.8) yinelemeli tarama açılır. Bağlantı havuzunda
# her bağlantıya kurulumda da uygulanır (`db.pool.make_pool(configure_sql=...)`).
SESSION_SQL = ("SET hnsw.iterative_scan = relaxed_order", "SET hnsw.ef_search = 200")


class SemanticRetriever:
    """Seçilen temsillerin her birinde en yakın `candidates` tarifi alır; tarif skoru = temsiller arası en yüksek
    cosine. Embedder dışarıdan verilir (bağımlılık enjeksiyonu)."""

    def __init__(self, conn: psycopg.Connection, embedder: Embedder,
                 representations: Sequence[str] = REPRESENTATIONS, candidates: int = 100) -> None:
        self._conn = conn
        self._embedder = embedder
        self._candidates = candidates
        self._queries = [sql.SQL(_SEARCH).format(dim=sql.Literal(embedder.dim), model=sql.Literal(embedder.model_id),
                                                 rep=sql.Literal(rep)) for rep in representations]

    def search(self, query: ParsedQuery, k: int) -> list[Hit]:
        """En yüksek cosine'e göre en iyi `k` tarif (filtreler: base.FILTER_SQL)."""
        vec = to_pgvector(self._embedder.encode_queries([query.text])[0])
        params = {"v": vec, "cats": query.categories, "excl": query.excluded, "n": max(k, self._candidates)}
        for stmt in SESSION_SQL:
            self._conn.execute(stmt)
        best: dict[str, float] = {}
        for q in self._queries:
            for rid, cos in self._conn.execute(q, params).fetchall():
                best[rid] = max(best.get(rid, -1.0), float(cos))
        ranked = sorted(best.items(), key=lambda x: (-x[1], x[0]))[:k]
        return [Hit(rid, cos) for rid, cos in ranked]
