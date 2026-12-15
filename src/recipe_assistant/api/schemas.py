"""Web API istek/yanıt şemaları (Pydantic): girdi sınırları güven sınırında doğrulanır."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

MAX_MESSAGE = 500


class ChatRequest(BaseModel):
    """Sohbet isteği. `session_id` boşsa yeni oturum açılır."""

    session_id: str | None = Field(default=None, max_length=64)
    message: str = Field(min_length=1, max_length=MAX_MESSAGE)


class RecipeOut(BaseModel):
    """Yanıttaki kaynak tarif: başlık, eşleşen ve eksik malzemeler (kodla hesaplanır)."""

    id: str
    title: str
    matched: list[str] = []
    missing: list[str] | None = None


class ChatResponse(BaseModel):
    """Sohbet yanıtı. `notes` kodla eklenen bilgi notlarıdır ('veride yok', 'genel öneri')."""

    session_id: str
    answer: str
    recipes: list[RecipeOut]
    notes: list[str]
    kind: str
    mode: Literal["llm", "kural"]


class ResetRequest(BaseModel):
    """Oturum sıfırlama isteği."""

    session_id: str = Field(min_length=1, max_length=64)


class HealthResponse(BaseModel):
    """Sağlık durumu: veritabanı erişimi ve LLM yapılandırması (anahtar ya da gizli bilgi içermez)."""

    status: Literal["ok", "degraded"]
    db: bool
    llm_provider: str | None
    llm_model: str | None
