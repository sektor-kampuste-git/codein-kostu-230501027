"""FastAPI uygulama fabrikası: uç noktalar, statik sohbet sayfası, genel hata yanıtı. Bileşenler dışarıdan verilir."""
from __future__ import annotations

import logging
from collections.abc import Callable
from pathlib import Path

from fastapi import APIRouter, FastAPI, HTTPException, Path as PathParam, Request
from fastapi.responses import FileResponse, JSONResponse

from recipe_assistant.api.schemas import (MAX_RECIPE_ID, RECIPE_ID_PATTERN, ChatRequest, ChatResponse,
                                          HealthResponse, RecipeDetailOut, ResetRequest)
from recipe_assistant.api.service import ChatService
from recipe_assistant.api.sessions import SessionStore

log = logging.getLogger(__name__)
STATIC = Path(__file__).parent / "static"


def create_app(service: ChatService, sessions: SessionStore, health: Callable[[], HealthResponse]) -> FastAPI:
    """Uygulamayı kurar. CORS eklenmez (yalnızca aynı köken); API belgeleri kapalı (yerel demo)."""
    app = FastAPI(title="Tarif Asistanı", docs_url=None, redoc_url=None, openapi_url=None)
    api = APIRouter(prefix="/api")

    @api.get("/health", response_model=HealthResponse)
    def get_health() -> HealthResponse:
        """Veritabanı ve LLM yapılandırması."""
        return health()

    @api.post("/chat", response_model=ChatResponse)
    def post_chat(req: ChatRequest) -> ChatResponse:
        """Mesajı oturum durumuyla yanıtlar."""
        sid, state = sessions.get_or_create(req.session_id)
        return service.chat(sid, req.message.strip(), state)

    @api.get("/recipes/{recipe_id}", response_model=RecipeDetailOut)
    def get_recipe(recipe_id: str = PathParam(pattern=RECIPE_ID_PATTERN, max_length=MAX_RECIPE_ID)) -> RecipeDetailOut:
        """Kartın 'Nasıl yapılır' ayrıntısı: kimlik biçimi doğrulanır (422), tarif yoksa 404."""
        detail = service.recipe(recipe_id)
        if detail is None:
            raise HTTPException(status_code=404, detail="Tarif bulunamadı.")
        return detail

    @api.post("/session/reset")
    def post_reset(req: ResetRequest) -> dict[str, str]:
        """Oturumu siler; sonraki mesaj yeni oturum açar."""
        sessions.reset(req.session_id)
        return {"status": "ok"}

    @app.get("/", include_in_schema=False)
    def index() -> FileResponse:
        """Tek sayfalık sohbet ekranı."""
        return FileResponse(STATIC / "index.html")

    @app.exception_handler(Exception)
    async def on_error(request: Request, exc: Exception) -> JSONResponse:
        """Beklenmeyen hata: ayrıntı loglanır (anahtar içermez), istemciye genel mesaj döner."""
        log.exception("İstek işlenemedi: %s %s", request.method, request.url.path)
        return JSONResponse(status_code=500, content={"detail": "Sunucu hatası. Lütfen tekrar deneyin."})

    app.include_router(api)
    return app
