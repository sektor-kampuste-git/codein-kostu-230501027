"""Yerel veritabanını uzak bir PostgreSQL'e (ör. Neon) kopyalar.

Hedef adres yalnızca .env içindeki NEON_DATABASE_URL değerinden okunur ve yazdırılmaz. Kopya tek işlemdir: yarıda
kalırsa hedef eski hâlinde kalır. Embedding'ler yalnızca --embeddings ile ve yalnızca kullanılan modelin satırlarıyla
gider (vektör indeksi kurulmaz).
Çalıştırma: $env:PYTHONPATH="src"; .venv\\Scripts\\python.exe scripts\\copy_db.py [--replace] [--embeddings]
"""
import argparse
import os

import psycopg
from psycopg import sql

from recipe_assistant import config
from recipe_assistant.db import connect
from recipe_assistant.db.load_recipes import migrate

# Yabancı anahtar sırası: önce başvurulan tablolar
TABLES = ["recipes", "ingredients", "recipe_categories", "ingredient_synonyms", "recipe_ingredients",
          "recipe_ingredient_canonicals", "recipe_exclusion_tags"]
COLUMNS_SQL = """SELECT column_name FROM information_schema.columns
WHERE table_schema = 'public' AND table_name = %s AND is_generated = 'NEVER' ORDER BY ordinal_position"""


def rows_of(table: str) -> sql.Composable:
    """Kopyalanan satırların FROM parçası: embedding tablosunda yalnızca kullanılan model."""
    where = sql.SQL(" WHERE model_id = {}").format(sql.Literal(config.embedding_model())) if table == "recipe_embeddings" else sql.SQL("")
    return sql.SQL("FROM {}{}").format(sql.Identifier(table), where)


def count(conn: psycopg.Connection, table: str) -> int:
    """Tablodaki (kopyalanan) satır sayısı."""
    return conn.execute(sql.SQL("SELECT count(*) {}").format(rows_of(table))).fetchone()[0]


def copy(source: psycopg.Connection, target: psycopg.Connection, tables: list[str], replace: bool = False) -> dict[str, int]:
    """Şemayı kurar, tabloları kopyalar ve satır sayılarını karşılaştırır. Hedef doluysa yalnızca `replace` ile yazar."""
    with target.transaction():
        migrate(target)
        if count(target, "recipes") and not replace:
            raise SystemExit("Hedefte tarif var. Üzerine yazmak için --replace verin.")
        target.execute(sql.SQL("TRUNCATE {} CASCADE").format(sql.SQL(", ").join(map(sql.Identifier, tables))))
        # aynı tablodaki üst malzeme bağı (ingredients.parent_id) satır sırasından bağımsızdır: COPY sonunda denetlenir
        for t in tables:
            cols = sql.SQL(", ").join(sql.Identifier(c) for (c,) in source.execute(COLUMNS_SQL, (t,)).fetchall())
            out = sql.SQL("COPY (SELECT {} {}) TO STDOUT").format(cols, rows_of(t))
            into = sql.SQL("COPY {} ({}) FROM STDIN").format(sql.Identifier(t), cols)
            with source.cursor().copy(out) as r, target.cursor().copy(into) as w:
                for block in r:
                    w.write(block)
        for t, c in (("ingredients", "canonical_ingredient_id"), ("recipe_ingredients", "id")):
            target.execute(sql.SQL("SELECT setval(pg_get_serial_sequence({}, {}), (SELECT max({}) FROM {}))").format(
                sql.Literal(t), sql.Literal(c), sql.Identifier(c), sql.Identifier(t)))
        counts = {t: count(target, t) for t in tables}
        if counts != (want := {t: count(source, t) for t in tables}):
            raise RuntimeError(f"satır sayıları farklı: {counts} != {want}")
    target.execute("ANALYZE")
    return counts


def main() -> None:
    """Kaynak: ayarlardaki veritabanı; hedef: NEON_DATABASE_URL."""
    ap = argparse.ArgumentParser(description="Veritabanını uzak PostgreSQL'e kopyalar")
    ap.add_argument("--replace", action="store_true", help="hedefteki tarif tablolarını boşaltıp yeniden yaz")
    ap.add_argument("--embeddings", action="store_true", help="embedding tablosunu da kopyala")
    args = ap.parse_args()
    url = os.environ.get("NEON_DATABASE_URL", "").strip()
    if not url:
        raise SystemExit("NEON_DATABASE_URL tanımlı değil: .env dosyasına ekleyin.")
    if config.database_url():
        raise SystemExit("DATABASE_URL dolu: kaynak yerel veritabanı olmalı, kopyalarken boşaltın.")
    with connect() as source, connect(url=url, autocommit=True) as target:
        for t, n in copy(source, target, TABLES + ["recipe_embeddings"] * args.embeddings, args.replace).items():
            print(f"{t}: {n}")
        print("veritabanı boyutu:", target.execute("SELECT pg_size_pretty(pg_database_size(current_database()))").fetchone()[0])


if __name__ == "__main__":
    main()
