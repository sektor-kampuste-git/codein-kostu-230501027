"""Tarif temsillerinin metni, embedding'lerin idempotent yüklenmesi ve model başına HNSW indeksleri.

Tarif başına 3 temsil: `title` (başlık + kategoriler), `ingredients` (kanonik malzemeler; staple dahil,
gereç hariç), `steps` (yapılış metni; model girdisi `config.EMBEDDING_MAX_TOKENS` ile kırpılır).
İpucu adayı kayıtlar indekslenmez.
"""
from __future__ import annotations

import hashlib
import re
import time
from collections.abc import Sequence

import numpy as np
import psycopg
from psycopg import sql

from recipe_assistant.embedding import Embedder

REPRESENTATIONS = ("title", "ingredients", "steps")

TEXT_SQL = {
    "title": """
        SELECT r.recipe_id, r.title || coalesce('. ' || string_agg(c.category, ', ' ORDER BY c.category), '')
        FROM recipes r LEFT JOIN recipe_categories c ON c.recipe_id = r.recipe_id
        WHERE NOT r.is_tip_candidate GROUP BY r.recipe_id, r.title""",
    "ingredients": """
        SELECT recipe_id, string_agg(name, ', ' ORDER BY pos) FROM (
            SELECT ri.recipe_id, i.canonical_name AS name, min(ri.position) AS pos
            FROM recipes r
            JOIN recipe_ingredients ri ON ri.recipe_id = r.recipe_id
            JOIN recipe_ingredient_canonicals l ON l.recipe_ingredient_id = ri.id
            JOIN ingredients i ON i.canonical_ingredient_id = l.canonical_ingredient_id
            WHERE NOT r.is_tip_candidate AND NOT i.is_equipment
            GROUP BY ri.recipe_id, i.canonical_name) x
        GROUP BY recipe_id""",
    "steps": "SELECT recipe_id, steps_text FROM recipes WHERE NOT is_tip_candidate",
}


def representation_texts(conn: psycopg.Connection, representation: str) -> dict[str, str]:
    """recipe_id -> temsil metni (boş metinler atlanır)."""
    return {rid: t for rid, t in conn.execute(TEXT_SQL[representation]).fetchall() if t and t.strip()}


def to_pgvector(vec: Sequence[float] | np.ndarray) -> str:
    """Vektörü pgvector metin biçimine çevirir: '[0.1,0.2]'."""
    return "[" + ",".join(f"{float(x):.7g}" for x in vec) + "]"


def _hash(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


def index_name(model_id: str, representation: str) -> str:
    """Model + temsil için kararlı, 63 karakteri aşmayan indeks adı."""
    slug = re.sub(r"[^a-z0-9]+", "_", model_id.lower()).strip("_")[:30]
    return f"emb_hnsw_{slug}_{representation}_{_hash(model_id)[:6]}"


def ensure_index(conn: psycopg.Connection, model_id: str, representation: str, dim: int) -> None:
    """Model + temsil için kısmi HNSW (cosine) ifade indeksini yoksa kurar."""
    conn.execute(sql.SQL(
        "CREATE INDEX IF NOT EXISTS {name} ON recipe_embeddings USING hnsw ((embedding::vector({dim})) "
        "vector_cosine_ops) WHERE model_id = {m} AND representation = {r}").format(
        name=sql.Identifier(index_name(model_id, representation)), dim=sql.Literal(dim),
        m=sql.Literal(model_id), r=sql.Literal(representation)))


def index_embeddings(conn: psycopg.Connection, embedder: Embedder,
                     representations: Sequence[str] = REPRESENTATIONS, chunk: int = 512) -> dict[str, float]:
    """Değişen/yeni temsilleri kodlayıp yükler (idempotent: model_id + load_hash). İstatistik döner."""
    stats = {"encoded": 0, "skipped": 0, "encode_seconds": 0.0}
    for rep in representations:
        texts = representation_texts(conn, rep)
        have = dict(conn.execute("SELECT recipe_id, load_hash FROM recipe_embeddings WHERE model_id = %s "
                                 "AND representation = %s", (embedder.model_id, rep)).fetchall())
        todo = [rid for rid, t in texts.items() if have.get(rid) != _hash(t)]
        stats["skipped"] += len(texts) - len(todo)
        for i in range(0, len(todo), chunk):
            ids = todo[i:i + chunk]
            t0 = time.perf_counter()
            vecs = embedder.encode_documents([texts[r] for r in ids])
            stats["encode_seconds"] += time.perf_counter() - t0
            with conn.cursor() as cur:
                cur.executemany(
                    "INSERT INTO recipe_embeddings (recipe_id, representation, model_id, load_hash, embedding) "
                    "VALUES (%s, %s, %s, %s, %s::vector) ON CONFLICT (model_id, representation, recipe_id) "
                    "DO UPDATE SET load_hash = EXCLUDED.load_hash, embedding = EXCLUDED.embedding",
                    [(r, rep, embedder.model_id, _hash(texts[r]), to_pgvector(v)) for r, v in zip(ids, vecs)])
            stats["encoded"] += len(ids)
        ensure_index(conn, embedder.model_id, rep, embedder.dim)
        conn.commit()
    return stats


def main() -> None:
    """Komut satırı: yapılandırılmış modelle (config.embedding_model) tüm temsilleri yükler. Tekrar çalıştırmak
    yalnızca değişen tarifleri kodlar. İlk çalıştırmada model `models/` klasörüne indirilir."""
    from recipe_assistant import config
    from recipe_assistant.db import connect
    from recipe_assistant.embedding import SentenceTransformerEmbedder

    with connect() as conn:
        print(index_embeddings(conn, SentenceTransformerEmbedder(config.embedding_model())))


if __name__ == "__main__":
    main()
