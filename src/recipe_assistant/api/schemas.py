"""Web API istek/yanıt şemaları (Pydantic): girdi sınırları güven sınırında doğrulanır."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator

MAX_MESSAGE = 500
RECIPE_ID_PATTERN = r"^[a-z0-9]+(?:-[a-z0-9]+)*$"  # veri hattının ürettiği kimlik biçimi (slug + özet)
MAX_RECIPE_ID = 120


class ChatRequest(BaseModel):
    """Sohbet isteği. `session_id` boşsa yeni oturum açılır."""

    session_id: str | None = Field(default=None, max_length=64)
    message: str = Field(min_length=1, max_length=MAX_MESSAGE)

    @field_validator("message")
    @classmethod
    def _not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("mesaj boş")
        return v


class RecipeOut(BaseModel):
    """Yanıttaki kaynak tarif: başlık, eşleşen, eksik ve evde var sayılan malzemeler (kodla hesaplanır)."""

    id: str
    title: str
    matched: list[str] = []
    missing: list[str] | None = None
    assumed: list[str] = []
    warning: str | None = None  # dışlanan malzeme (acı baharat, alerjen) yapılışta geçiyorsa


class FilterChip(BaseModel):
    """Şeritteki bir dışlama: grup dışlaması (glutensiz, vegan…) tek çip, `items` aramada uygulanan kanonik adlar."""

    label: str
    items: list[str]


class ChatResponse(BaseModel):
    """Sohbet yanıtı. `notes` kodla eklenen bilgi notlarıdır ('veride yok', 'genel öneri'). `have` ve `excluded`
    oturumun malzeme şeridi: aramada uygulanan süzgecin kendisi."""

    session_id: str
    answer: str
    recipes: list[RecipeOut]
    notes: list[str]
    kind: str
    mode: Literal["llm", "kural"]
    have: list[str] = []
    excluded: list[FilterChip] = []


class FilterRemoveRequest(BaseModel):
    """Şeritten çıkarma: `label` oturumdaki bir malzeme ya da dışlama çipinin adı olmalı (sunucuda doğrulanır)."""

    session_id: str = Field(min_length=1, max_length=64)
    kind: Literal["have", "excluded"]
    label: str = Field(min_length=1, max_length=80)


class ResetRequest(BaseModel):
    """Oturum sıfırlama isteği."""

    session_id: str = Field(min_length=1, max_length=64)


class HealthResponse(BaseModel):
    """Sağlık durumu: veritabanı erişimi ve LLM yapılandırması (anahtar ya da gizli bilgi içermez)."""

    status: Literal["ok", "degraded"]
    db: bool
    llm_provider: str | None
    llm_model: str | None


class IngredientOut(BaseModel):
    """Kaynaktaki malzeme satırı: grup başlığı, ham metin, miktar/birim/ad/not ve eşlendiği kanonik adlar."""

    group: str | None
    raw: str
    quantity: str | None
    unit: str | None
    name: str | None
    note: str | None
    optional: bool
    canonicals: list[str]


class CookingDetailOut(BaseModel):
    """Yapılışta geçen derece ya da süre ifadesi ve geçtiği adım (1'den başlar)."""

    text: str
    kind: Literal["sicaklik", "sure"]
    step: int


class RecipeDetailOut(BaseModel):
    """'Nasıl yapılır' ayrıntısı: içerik doğrudan veritabanından (LLM yok). Porsiyon/süre kaynakta yoksa None."""

    id: str
    title: str
    ingredients: list[IngredientOut]
    steps: list[str]
    cooking_details: list[CookingDetailOut]
    servings: int | None
    total_min: int | None
