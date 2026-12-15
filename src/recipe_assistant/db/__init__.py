"""PostgreSQL bağlantısı. Ayarlar `recipe_assistant.config` modülünden okunur."""
import psycopg

from recipe_assistant.config import db_settings


def connect(dbname: str | None = None, autocommit: bool = False) -> psycopg.Connection:
    """Ayarlardaki veritabanına bağlanır; `dbname` verilirse o veritabanına (ör. testler için)."""
    s = db_settings(dbname)
    return psycopg.connect(
        host=s.host, port=s.port, user=s.user, password=s.password, dbname=s.dbname,
        autocommit=autocommit, connect_timeout=5,
    )
