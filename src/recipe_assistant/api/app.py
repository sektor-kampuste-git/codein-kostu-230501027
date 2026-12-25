"""FastAPI uygulama fabrikası: uç noktalar, sohbet sayfası ve statik dosyaları, genel hata yanıtı. Bileşenler dışarıdan verilir."""
from __future__ import annotations

import base64
import hashlib
import logging
import mimetypes
import re
import threading
import time
from collections import deque
from collections.abc import Callable
from pathlib import Path

from fastapi import APIRouter, FastAPI, HTTPException, Path as PathParam, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from recipe_assistant.api.schemas import (MAX_RECIPE_ID, RECIPE_ID_PATTERN, ChatRequest, ChatResponse,
                                          FilterRemoveRequest, HealthResponse, RecipeDetailOut, ResetRequest)
from recipe_assistant.api.service import ChatService
from recipe_assistant.api.sessions import SessionStore

log = logging.getLogger(__name__)
TOO_MANY = "Çok hızlı mesaj gönderdin. Bir dakika bekleyip yeniden dene."
STATIC = Path(__file__).parent / "static"
# Windows kayıt defteri .js için text/plain verebilir; tarayıcı o zaman modülü çalıştırmaz. Türler burada sabitlenir.
for _ext, _type in ((".js", "text/javascript"), (".css", "text/css"), (".webp", "image/webp"), (".woff2", "font/woff2"),
                    (".glb", "model/gltf-binary"), (".hdr", "application/octet-stream")):
    mimetypes.add_type(_type, _ext)


def _csp(page: str) -> str:
    """İçerik güvenliği ilkesi: yalnızca aynı köken. Sayfadaki iki satır içi betik özetiyle (SHA-256) tanınır; tarayıcı özeti
    LF satır sonuyla hesaplar. `blob:` 3B modellerin dokuları içindir."""
    hashes = " ".join(f"'sha256-{base64.b64encode(hashlib.sha256(s.encode()).digest()).decode()}'"
                      for s in re.findall(r"<script(?: type=\"module\")?>(.*?)</script>", page, re.DOTALL))
    return (f"default-src 'self'; script-src 'self' {hashes}; img-src 'self' data: blob:; connect-src 'self' blob:; "
            "object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'")


CSP = _csp((STATIC / "index.html").read_text(encoding="utf-8"))


def secure(request: Request, response: Response) -> Response:
    """Güvenlik başlıklarını ekler. HSTS yalnızca https ile gelen istekte (vekil arkasında X-Forwarded-Proto)."""
    response.headers.update({"X-Content-Type-Options": "nosniff", "Referrer-Policy": "same-origin",
                             "X-Frame-Options": "DENY", "Content-Security-Policy": CSP})
    if request.headers.get("x-forwarded-proto", request.url.scheme).split(",")[0].strip() == "https":
        response.headers["Strict-Transport-Security"] = "max-age=31536000"
    return response


class IpLimiter:
    """IP başına son 60 saniyedeki istek sayısı sınırı (bellekte, tek süreç)."""

    def __init__(self, per_min: int, clock: Callable[[], float] = time.monotonic) -> None:
        self.per_min, self._clock = per_min, clock
        self._seen: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def allow(self, ip: str) -> bool:
        """İstek sınır içindeyse sayılır ve True döner."""
        now = self._clock()
        with self._lock:
            if len(self._seen) > 5000:  # bellek sınırı: bir dakikadır görünmeyen adresler atılır
                self._seen = {k: v for k, v in self._seen.items() if now - v[-1] < 60}
            times = self._seen.setdefault(ip, deque())
            while times and now - times[0] >= 60:
                times.popleft()
            if len(times) >= self.per_min:
                return False
            times.append(now)
            return True


def create_app(service: ChatService, sessions: SessionStore, health: Callable[[], HealthResponse],
               rate: tuple[int, str] = (0, "")) -> FastAPI:
    """Uygulamayı kurar. CORS eklenmez (yalnızca aynı köken); API belgeleri kapalı (yerel demo). `rate`: `config.rate_limit`."""
    limiter = IpLimiter(rate[0]) if rate[0] > 0 else None
    app = FastAPI(title="Tarif Asistanı", docs_url=None, redoc_url=None, openapi_url=None)
    api = APIRouter(prefix="/api")

    @app.middleware("http")
    async def add_headers(request: Request, call_next) -> Response:  # noqa: ANN001
        """Her yanıta güvenlik başlıkları."""
        return secure(request, await call_next(request))

    @api.get("/health", response_model=HealthResponse)
    def get_health() -> HealthResponse:
        """Veritabanı ve LLM yapılandırması."""
        return health()

    @api.post("/chat", response_model=ChatResponse)
    def post_chat(req: ChatRequest, request: Request) -> ChatResponse:
        """Mesajı oturum durumuyla yanıtlar; dakikalık sınır aşılırsa 429."""
        ip = (request.headers.get(rate[1]) if rate[1] else None) or (request.client.host if request.client else "?")
        if limiter and not limiter.allow(ip[:64]):
            raise HTTPException(status_code=429, detail=TOO_MANY, headers={"Retry-After": "60"})
        sid, state = sessions.get_or_create(req.session_id)
        return service.chat(sid, req.message.strip(), state)

    @api.get("/recipes/{recipe_id}", response_model=RecipeDetailOut)
    def get_recipe(recipe_id: str = PathParam(pattern=RECIPE_ID_PATTERN, max_length=MAX_RECIPE_ID)) -> RecipeDetailOut:
        """Kartın 'Nasıl yapılır' ayrıntısı: kimlik biçimi doğrulanır (422), tarif yoksa 404."""
        detail = service.recipe(recipe_id)
        if detail is None:
            raise HTTPException(status_code=404, detail="Tarif bulunamadı.")
        return detail

    @api.post("/session/filter/remove", response_model=ChatResponse)
    def post_filter_remove(req: FilterRemoveRequest) -> ChatResponse:
        """Şeritten malzeme/dışlama çıkarır ve önerileri yeniler: oturum yoksa 404, çip oturumda yoksa 422."""
        state = sessions.get(req.session_id)
        if state is None:
            raise HTTPException(status_code=404, detail="Oturum bulunamadı.")
        resp = service.remove_filter(req.session_id, state, req.kind, req.label)
        if resp is None:
            raise HTTPException(status_code=422, detail="Bu malzeme oturumun şeridinde yok.")
        return resp

    @api.post("/session/reset")
    def post_reset(req: ResetRequest) -> dict[str, str]:
        """Oturumu siler; sonraki mesaj yeni oturum açar."""
        sessions.reset(req.session_id)
        return {"status": "ok"}

    @app.get("/", include_in_schema=False)
    def index() -> FileResponse:
        """Tek sayfalık sohbet ekranı."""
        return FileResponse(STATIC / "index.html")

    @app.get("/favicon.ico", include_in_schema=False)
    def favicon() -> FileResponse:
        """Sekme simgesi (üst çubuktaki tencere)."""
        return FileResponse(STATIC / "img" / "favicon.svg", media_type="image/svg+xml")

    @app.exception_handler(Exception)
    async def on_error(request: Request, exc: Exception) -> JSONResponse:
        """Beklenmeyen hata: ayrıntı loglanır (anahtar içermez), istemciye genel mesaj döner."""
        log.exception("İstek işlenemedi: %s %s", request.method, request.url.path)
        # bu yanıt ara katmanın dışında üretilir, başlıklar burada eklenir
        return secure(request, JSONResponse(status_code=500, content={"detail": "Sunucu hatası. Lütfen tekrar deneyin."}))

    app.include_router(api)
    app.mount("/static", StaticFiles(directory=STATIC), name="static")
    return app
