"""Bağlantı havuzu (psycopg_pool) ve getiricilerin kullandığı `execute` yüzeyini havuzla sağlayan sarmalayıcı.

Getiriciler ve tarif deposu yalnızca `conn.execute(...).fetchall()/fetchone()` kullanır. `PooledConnection` her
çağrıda havuzdan bir bağlantı alır, sonucu belleğe alıp bağlantıyı hemen geri verir; böylece web API'deki eşzamanlı
istekler tek bağlantı + kilit yerine havuzdaki bağlantılarla paralel çalışır. Oturum düzeyi ayarlar (`SET ...`) her
çağrıda başka bağlantıya gidebileceği için havuz kurulurken her bağlantıya `configure_sql` ile uygulanır.
"""
from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from psycopg import Connection
from psycopg.conninfo import make_conninfo
from psycopg_pool import ConnectionPool

from recipe_assistant.config import db_settings


class _Rows:
    """Belleğe alınmış sorgu sonucu (cursor'ın kullanılan kısmı)."""

    def __init__(self, rows: list[tuple]) -> None:
        self._rows = rows

    def fetchall(self) -> list[tuple]:
        """Tüm satırlar."""
        return self._rows

    def fetchone(self) -> tuple | None:
        """İlk satır ya da None."""
        return self._rows[0] if self._rows else None


class PooledConnection:
    """`psycopg.Connection.execute` yerine geçer: her çağrı ayrı bir havuz bağlantısında, kendi işleminde çalışır."""

    def __init__(self, pool: Any) -> None:  # ConnectionPool ya da `connection()` bağlam yöneticisi sunan bir nesne
        self._pool = pool

    def execute(self, query: Any, params: Any = None) -> _Rows:
        """Sorguyu çalıştırır; satır döndürmeyen komutta (SET) boş sonuç."""
        with self._pool.connection() as conn:
            cur = conn.execute(query, params)
            return _Rows(cur.fetchall() if cur.description else [])


def make_pool(min_size: int, max_size: int, configure_sql: Sequence[str] = (), timeout: float = 10.0) -> ConnectionPool:
    """Ayarlardaki veritabanına açık bir havuz kurar; ilk bağlantılar hazır olana kadar bekler (DB yoksa hata)."""
    s = db_settings()
    conninfo = make_conninfo(host=s.host, port=s.port, user=s.user, dbname=s.dbname, password=s.password,
                             connect_timeout=5)

    def configure(conn: Connection) -> None:
        """Havuzun açtığı her yeni bağlantıda ayar komutlarını çalıştırır."""
        for stmt in configure_sql:
            conn.execute(stmt)
        conn.commit()

    pool = ConnectionPool(conninfo, min_size=min_size, max_size=max_size, configure=configure, open=True,
                          timeout=timeout, name="recipe-assistant")
    pool.wait(timeout=timeout)
    return pool
