"""Yükleyici entegrasyon testleri. Veritabanı yoksa atlanır."""
import json
from pathlib import Path

import pytest

psycopg = pytest.importorskip("psycopg")
from recipe_assistant.db.load_recipes import load, migrate  # noqa: E402

def counts(conn):
    return tuple(
        conn.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
        for t in ("recipes", "recipe_ingredients", "recipe_categories")
    )


def expected(recs):
    return (
        len(recs),
        sum(len(r["ingredients"]) for r in recs),
        sum(len(set(r["categories"])) for r in recs),
    )


def test_row_counts_match_jsonl(conn, sample):
    path, recs = sample
    load(conn, path)
    assert counts(conn) == expected(recs)


def test_load_is_idempotent(conn, sample):
    path, recs = sample
    load(conn, path)
    stats = load(conn, path)
    assert counts(conn) == expected(recs)
    assert stats["changed"] == 0


def test_changed_recipe_is_replaced_not_duplicated(conn, sample, tmp_path):
    path, recs = sample
    load(conn, path)
    recs[0]["ingredients"] = recs[0]["ingredients"][:1]
    recs[0]["content_hash"] = "x" * 64
    p2 = tmp_path / "changed.jsonl"
    p2.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in recs) + "\n", encoding="utf-8")
    stats = load(conn, p2)
    assert stats["changed"] == 1
    assert counts(conn) == expected(recs)


def test_foreign_keys_hold(conn, sample):
    path, _ = sample
    load(conn, path)
    orphans = conn.execute(
        "SELECT count(*) FROM recipe_ingredients ri LEFT JOIN recipes r USING (recipe_id) WHERE r.recipe_id IS NULL"
    ).fetchone()[0]
    assert orphans == 0
    fk = conn.execute(
        "SELECT count(*) FROM information_schema.table_constraints "
        "WHERE constraint_type = 'FOREIGN KEY' AND table_name IN ('recipe_ingredients', 'recipe_categories')"
    ).fetchone()[0]
    assert fk >= 3


def test_load_rolls_back_on_bad_input(conn, sample, tmp_path):
    path, recs = sample
    bad = tmp_path / "bad.jsonl"
    bad.write_text(path.read_text(encoding="utf-8") + "{not json\n", encoding="utf-8")
    with pytest.raises(Exception):
        load(conn, bad)
    conn.rollback()
    assert counts(conn) == (0, 0, 0)


def test_parser_change_without_new_content_hash_is_reloaded(conn, sample, tmp_path):
    path, recs = sample
    load(conn, path)
    recs[0]["ingredients"][0]["name"] = "yeniden ayrıştırılmış ad"  # aynı ham içerik, farklı ayrıştırma
    p2 = tmp_path / "reparsed.jsonl"
    p2.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in recs) + "\n", encoding="utf-8")
    assert load(conn, p2)["changed"] == 1
    assert conn.execute("SELECT count(*) FROM recipe_ingredients WHERE name = 'yeniden ayrıştırılmış ad'").fetchone()[0] == 1
    assert counts(conn) == expected(recs)
