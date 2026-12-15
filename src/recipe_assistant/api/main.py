r"""Kompozisyon kökü: veritabanı, hibrit getirici, LLM'li ve LLM'siz asistanlar, oturum deposu -> FastAPI uygulaması.

Çalıştırma (yalnızca yerel):
  $env:PYTHONPATH="src"; .venv\Scripts\python.exe -m uvicorn recipe_assistant.api.main:build --factory --host 127.0.0.1 --port 8000
LLM'siz: aynı komuttan önce $env:API_NO_LLM="1".
"""
from __future__ import annotations

import logging
import os

from fastapi import FastAPI

from recipe_assistant import config
from recipe_assistant.api.app import create_app
from recipe_assistant.api.schemas import HealthResponse
from recipe_assistant.api.service import ChatService
from recipe_assistant.api.sessions import InMemorySessionStore
from recipe_assistant.assistant import RecipeAssistant, build_hybrid
from recipe_assistant.db import connect
from recipe_assistant.db.recipes import RecipeRepository
from recipe_assistant.ingest.canonical import Dictionary
from recipe_assistant.llm import make_client
from recipe_assistant.llm.analysis import LLMAnalyzer, RuleAnalyzer
from recipe_assistant.llm.answer import GroundedAnswerer
from recipe_assistant.retrieval.query_parser import QueryParser

log = logging.getLogger(__name__)


def build() -> FastAPI:
    """Uygulamayı kurar. Embedding modeli ve hibrit getirici bir kez yüklenir, iki asistan paylaşır."""
    settings = config.api_settings()
    conn = connect()
    parser = QueryParser(Dictionary.load())
    hybrid = build_hybrid(conn)
    repo = RecipeRepository(conn)

    def assistant(analyzer, llm) -> RecipeAssistant:  # noqa: ANN001
        return RecipeAssistant(analyzer, hybrid, GroundedAnswerer(llm, repo), coverage=hybrid.structured,
                               titles=hybrid.title, vocabulary=hybrid.keyword)

    llm = None
    if os.environ.get("API_NO_LLM") != "1":
        try:
            llm = make_client(max_wait_s=settings["llm_max_wait_s"])
        except (RuntimeError, NotImplementedError) as e:
            log.warning("LLM kullanılamıyor, LLM'siz çalışılıyor: %s", e)
    service = ChatService(assistant(LLMAnalyzer(llm, parser), llm) if llm else None,
                          assistant(RuleAnalyzer(parser), None), details=repo)

    def health() -> HealthResponse:
        try:
            with connect() as c:
                c.execute("SELECT 1")
            db = True
        except Exception:  # noqa: BLE001 — sağlık kontrolü: ayrıntı istemciye dönmez
            db = False
        return HealthResponse(status="ok" if db else "degraded", db=db,
                              llm_provider=config.llm_provider() if llm else None, llm_model=llm.model if llm else None)

    return create_app(service, InMemorySessionStore(settings["session_ttl_s"], int(settings["max_sessions"])), health)
