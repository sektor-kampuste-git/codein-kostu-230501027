r"""Kompozisyon kökü: veritabanı, hibrit getirici, LLM'li ve LLM'siz asistanlar, oturum deposu -> FastAPI uygulaması.

Çalıştırma (yalnızca yerel):
  $env:PYTHONPATH="src"; .venv\Scripts\python.exe -m uvicorn recipe_assistant.api.main:build --factory --host 127.0.0.1 --port 8000
LLM'siz: aynı komuttan önce $env:API_NO_LLM="1".
"""
from __future__ import annotations

import atexit
import logging
import os

from fastapi import FastAPI

from recipe_assistant import config
from recipe_assistant.api.app import create_app
from recipe_assistant.api.schemas import HealthResponse
from recipe_assistant.api.service import ChatService
from recipe_assistant.api.sessions import InMemorySessionStore
from recipe_assistant.assistant import RecipeAssistant, build_hybrid
from recipe_assistant.db.pool import PooledConnection, make_pool
from recipe_assistant.db.recipes import RecipeRepository
from recipe_assistant.ingest.canonical import Dictionary
from recipe_assistant.llm import make_client
from recipe_assistant.llm.analysis import LLMAnalyzer, RuleAnalyzer
from recipe_assistant.llm.answer import GroundedAnswerer
from recipe_assistant.retrieval import title
from recipe_assistant.retrieval.query_parser import QueryParser
from recipe_assistant.trace import TraceLog

log = logging.getLogger(__name__)


def build() -> FastAPI:
    """Uygulamayı kurar. Embedding modeli ve hibrit getirici bir kez yüklenir, iki asistan paylaşır. Veritabanı
    erişimi bağlantı havuzundan (DB_POOL_MIN/DB_POOL_MAX): eşzamanlı istekler paralel işlenir."""
    settings = config.api_settings()
    session_sql = title.SESSION_SQL
    if config.semantic_search():  # kapalıyken numpy ve torch gerekmez
        from recipe_assistant.retrieval import semantic
        session_sql += semantic.SESSION_SQL
    pool = make_pool(*config.db_pool_settings(), configure_sql=session_sql)
    conn = PooledConnection(pool)
    parser = QueryParser(Dictionary.load())
    hybrid = build_hybrid(conn)
    hybrid.keyword.warm_up()
    repo = RecipeRepository(conn)

    def assistant(analyzer, llm) -> RecipeAssistant:  # noqa: ANN001
        """Verilen analizci ve LLM ile, paylaşılan getirici ve depo üzerinde asistan kurar."""
        return RecipeAssistant(analyzer, hybrid, GroundedAnswerer(llm, repo), coverage=hybrid.structured,
                               titles=hybrid.title, vocabulary=hybrid.keyword, relax=parser.relax)

    llm = None
    if os.environ.get("API_NO_LLM") != "1":
        try:
            llm = make_client(max_wait_s=settings["llm_max_wait_s"])
        except RuntimeError as e:
            log.warning("LLM kullanılamıyor, LLM'siz çalışılıyor: %s", e)
    tracing = config.trace_settings()
    provider, model = (config.llm_provider(), llm.model) if llm else (None, None)
    trace = TraceLog(config.TRACES_DIR, provider, model, tracing["with_messages"]) if tracing["enabled"] else None
    service = ChatService(assistant(LLMAnalyzer(llm, parser), llm) if llm else None,
                          assistant(RuleAnalyzer(parser), None), details=repo, groups=parser.exclusion_groups(), trace=trace)

    def health() -> HealthResponse:
        """Veritabanı bağlantısını dener; durumu, LLM sağlayıcısını ve modeli döner."""
        try:
            conn.execute("SELECT 1")
            db = True
        except Exception:  # noqa: BLE001 — sağlık kontrolü: ayrıntı istemciye dönmez
            db = False
        return HealthResponse(status="ok" if db else "degraded", db=db,
                              llm_provider=provider, llm_model=model)

    atexit.register(pool.close)  # süreç kapanırken havuz bağlantıları kapatılır
    return create_app(service, InMemorySessionStore(settings["session_ttl_s"], int(settings["max_sessions"])), health,
                      config.rate_limit())
