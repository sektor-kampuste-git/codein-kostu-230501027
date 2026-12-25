"""Bağlantı havuzu: `PooledConnection` her çağrıda havuzdan bağlantı alır; ayarlar .env'den; gerçek DB ile eşzamanlılık."""
import threading
import time
from contextlib import contextmanager

import pytest

from recipe_assistant import config
from recipe_assistant.db.pool import PooledConnection


class FakeCursor:
    def __init__(self, rows):
        self.rows, self.description = rows, ([("c",)] if rows is not None else None)

    def fetchall(self):
        return self.rows


class FakeConn:
    def __init__(self, log):
        self.log = log

    def execute(self, query, params=None):
        self.log.append((query, params))
        return FakeCursor(None if query.startswith("SET") else [(1, "a"), (2, "b")])


class FakePool:
    def __init__(self):
        self.log, self.borrowed, self.returned = [], 0, 0

    @contextmanager
    def connection(self):
        self.borrowed += 1
        yield FakeConn(self.log)
        self.returned += 1


def test_pooled_connection_materializes_rows_and_returns_connection():
    pool = FakePool()
    c = PooledConnection(pool)
    assert c.execute("SELECT x", {"a": 1}).fetchall() == [(1, "a"), (2, "b")]
    assert c.execute("SELECT x").fetchone() == (1, "a")
    assert c.execute("SET foo = 1").fetchall() == [] and c.execute("SET foo = 1").fetchone() is None
    assert pool.borrowed == pool.returned == 4 and pool.log[0] == ("SELECT x", {"a": 1})


@pytest.mark.parametrize("env, expected", [({}, (1, 4)), ({"DB_POOL_MIN": "2", "DB_POOL_MAX": "8"}, (2, 8))])
def test_pool_settings_from_env(monkeypatch, env, expected):
    for k in ("DB_POOL_MIN", "DB_POOL_MAX"):
        monkeypatch.delenv(k, raising=False)
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    assert config.db_pool_settings() == expected


def test_pool_settings_reject_bad_sizes(monkeypatch):
    monkeypatch.setenv("DB_POOL_MIN", "5")
    monkeypatch.setenv("DB_POOL_MAX", "2")
    with pytest.raises(ValueError):
        config.db_pool_settings()


def test_real_pool_runs_queries_concurrently_and_applies_session_settings():
    psycopg = pytest.importorskip("psycopg")
    from recipe_assistant.db.pool import make_pool
    try:
        pool = make_pool(1, 4, configure_sql=("SET pg_trgm.word_similarity_threshold = 0.42",))
    except (psycopg.OperationalError, RuntimeError) as e:
        pytest.skip(f"veritabanı yok: {e}")
    with pool:
        c = PooledConnection(pool)
        assert c.execute("SELECT current_setting('pg_trgm.word_similarity_threshold')").fetchone()[0] == "0.42"
        t0 = time.perf_counter()
        threads = [threading.Thread(target=lambda: c.execute("SELECT pg_sleep(0.3)")) for _ in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        assert time.perf_counter() - t0 < 0.9  # sırayla 1,2 sn sürerdi
