"""Tarif ve malzeme satırı şemaları (Pydantic)."""
from __future__ import annotations

from pydantic import BaseModel

LICENSE_NOTE = (
    "Tarifler ye-mek.net kaynaklıdır; mertbozkurt/turkish-recipe (Hugging Face, MIT) üzerinden alınmıştır. "
    "Yalnızca akademik/araştırma amaçlı kullanım; kaynak atfı zorunludur."
)


class IngredientLine(BaseModel):
    """Tek bir malzeme satırı: ham metin ve ayrıştırılmış miktar/birim/ad/not alanları."""
    raw: str
    group: str | None = None
    quantity_min: float | None = None
    quantity_max: float | None = None
    unit: str | None = None
    name: str | None = None
    note: str | None = None
    optional: bool = False


class Recipe(BaseModel):
    """Temizlenmiş tarif kaydı; kaynak atfı ve lisans notu her kayıtta tutulur."""
    recipe_id: str
    title: str
    categories: list[str]
    source_name: str = "ye-mek.net"
    source_dataset: str = "mertbozkurt/turkish-recipe"
    license_note: str = LICENSE_NOTE
    ingredients: list[IngredientLine]
    steps_text: str
    servings: int | None = None  # veri setinde yok
    prep_min: int | None = None
    cook_min: int | None = None
    content_hash: str
