"""PostgreSQL bağlantısı. Ayarlar `recipe_assistant.config` modülünden okunur."""
import logging
import re

import psycopg
from psycopg.conninfo import conninfo_to_dict, make_conninfo

from recipe_assistant import config

_IP_RE = re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b|\b[0-9a-f]{0,4}(?::[0-9a-f]{0,4}){3,7}\b", re.IGNORECASE)


def conninfo(dbname: str | None = None, url: str | None = None) -> str:
    """Bağlantı metni: `url` ya da DATABASE_URL, yoksa POSTGRES_* alanları; `dbname` verilirse o veritabanı.
    Sonuç şifre içerir, yazdırılmamalı."""
    url = url or config.database_url()
    timeout, sslmode = config.db_connection_settings()
    if not url:
        s = config.db_settings(dbname)
        d = {"host": s.host, "port": s.port, "user": s.user, "dbname": s.dbname, "password": s.password}
    else:
        try:
            d = conninfo_to_dict(url)
        except psycopg.Error:
            raise RuntimeError("DATABASE_URL geçerli bir PostgreSQL bağlantı adresi değil.") from None
        # Neon'un '-pooler' ucu oturum ayarlarını (SET) düşürür: başlık benzerliği eşiği sessizce kaybolurdu
        d["host"] = str(d.get("host", "")).replace("-pooler.", ".")
        d |= {"dbname": dbname} if dbname else {}
        sslmode = sslmode or d.get("sslmode") or "require"
    return make_conninfo(**d | {"connect_timeout": timeout} | ({"sslmode": sslmode} if sslmode else {}))


def redact(text: str, info: str | None = None) -> str:
    """Hata metninden sunucu, kullanıcı, veritabanı adı, şifre ve IP'leri çıkarır (yalnızca adresle bağlanırken)."""
    if not (info or config.database_url()):
        return text
    d = conninfo_to_dict(info or conninfo())
    for key in ("password", "host", "user", "dbname"):
        if d.get(key):
            text = text.replace(str(d[key]), "***")
    return _IP_RE.sub("***", text)


def hide_details_in_pool_log() -> None:
    """Bağlantı havuzunun kendi günlük satırlarındaki bağlantı bilgisini gizler."""
    def clean(record: logging.LogRecord) -> bool:
        record.msg, record.args = redact(record.getMessage()), None
        return True

    logger = logging.getLogger("psycopg.pool")
    if not logger.filters:
        logger.addFilter(clean)


def connect(dbname: str | None = None, autocommit: bool = False, url: str | None = None) -> psycopg.Connection:
    """Ayarlardaki veritabanına bağlanır; `dbname` verilirse o veritabanına (ör. testler için), `url` verilirse o adrese."""
    info = conninfo(dbname, url)
    try:
        return psycopg.connect(info, autocommit=autocommit)
    except psycopg.OperationalError as e:
        raise psycopg.OperationalError(redact(str(e), info if url else None)) from None
