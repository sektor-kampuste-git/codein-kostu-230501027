"""Ortak veritabanı fikstürleri: geçici recipes_test veritabanı. Veritabanı yoksa testler atlanır."""
import json
import os

import pytest

os.environ["DATABASE_URL"] = ""  # testler veritabanı kurup siler: .env'deki uzak adrese asla bağlanmasın

psycopg = pytest.importorskip("psycopg")
from recipe_assistant.config import PROCESSED_JSONL  # noqa: E402
from recipe_assistant.db import connect  # noqa: E402
from recipe_assistant.db.load_recipes import migrate  # noqa: E402

JSONL = PROCESSED_JSONL
TEST_DB = "recipes_test"


@pytest.fixture
def conn():
    try:
        admin = connect(autocommit=True)
    except (psycopg.OperationalError, RuntimeError) as e:  # RuntimeError: .env yok
        pytest.skip(f"veritabanı yok: {e}")
    admin.execute(f"DROP DATABASE IF EXISTS {TEST_DB}")
    admin.execute(f"CREATE DATABASE {TEST_DB}")
    c = connect(dbname=TEST_DB)
    migrate(c)
    yield c
    c.close()
    admin.execute(f"DROP DATABASE IF EXISTS {TEST_DB}")
    admin.close()


@pytest.fixture
def sample(tmp_path):
    if not JSONL.exists():
        pytest.skip("işlenmiş veri yok (python -m recipe_assistant.ingest)")
    lines = JSONL.read_text(encoding="utf-8").splitlines()[:40]
    p = tmp_path / "sample.jsonl"
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return p, [json.loads(line) for line in lines]


