"""Sohbet servisi: LLM'li asistanı dener, LLM kullanılamadıysa turu LLM'siz hatla yanıtlar; yanıtı API şemasına çevirir."""
from __future__ import annotations

import threading
from typing import Protocol

from recipe_assistant.api.schemas import (ChatResponse, CookingDetailOut, IngredientOut, RecipeDetailOut,
                                          RecipeOut)
from recipe_assistant.assistant import Turn
from recipe_assistant.db.recipes import RecipeDetail, RecipeDetailSource
from recipe_assistant.llm.analysis import ConversationState
from recipe_assistant.recipe_text import cooking_details, split_steps

FALLBACK_NOTE = ("LLM'siz mod: dil modeli şu an kullanılamadı (kota/zaman aşımı); bu yanıt kural tabanlı analiz ve "
                 "veriden kodla üretildi.")


class Assistant(Protocol):
    """`RecipeAssistant` yüzeyi: mesajı konuşma durumuyla yanıtlar."""

    def respond(self, message: str, state: ConversationState) -> Turn:
        """Turu yanıtlar; durum yerinde güncellenir."""
        ...


def split_answer(text: str) -> tuple[str, list[str]]:
    """Yanıt metnini (kaynak listesi bölümü olmadan) ve kodla eklenen 'Not:' satırlarını ayırır."""
    body, notes, in_sources = [], [], False
    for line in text.splitlines():
        if line.startswith("Not:"):
            notes.append(line)
        elif line.endswith("(veriden):") or line.endswith("sorduğunuz yemek değil):"):
            in_sources = True
        elif not (in_sources and line.startswith("- ")):
            in_sources = False
            body.append(line)
    return "\n".join(body).strip(), notes


def _quantity(lo: float | None, hi: float | None) -> str | None:
    """Miktar metni Türkçe ondalıkla: 0.5 -> '0,5', 1-2 aralığı -> '1-2'."""
    if lo is None:
        return None
    fmt = lambda x: f"{x:g}".replace(".", ",")  # noqa: E731
    return fmt(lo) if hi is None or hi == lo else f"{fmt(lo)}-{fmt(hi)}"


def detail_out(d: RecipeDetail) -> RecipeDetailOut:
    """Veritabanı ayrıntısını API şemasına çevirir: yapılış adımlara bölünür, derece/süre regex ile çıkarılır."""
    steps = split_steps(d.steps_text)
    total = (d.prep_min or 0) + (d.cook_min or 0) or None
    return RecipeDetailOut(
        id=d.recipe_id, title=d.title, steps=steps, servings=d.servings, total_min=total,
        ingredients=[IngredientOut(group=i.group, raw=i.raw, quantity=_quantity(i.quantity_min, i.quantity_max),
                                   unit=i.unit, name=i.name, note=i.note, optional=i.optional,
                                   canonicals=i.canonicals) for i in d.ingredients],
        cooking_details=[CookingDetailOut(text=c.text, kind=c.kind, step=c.step) for c in cooking_details(steps)])


class ChatService:
    """İki asistan alır (LLM'li ya da None, LLM'siz). Veritabanı bağlantısı tek olduğu için turlar sırayla işlenir."""

    def __init__(self, llm_bot: Assistant | None, rule_bot: Assistant,
                 details: RecipeDetailSource | None = None) -> None:
        self.llm_bot, self.rule_bot, self.details = llm_bot, rule_bot, details
        self._lock = threading.Lock()  # shortcut: tek bağlantı + kilit; çok kullanıcıda bağlantı havuzu gerekir

    def chat(self, session_id: str, message: str, state: ConversationState) -> ChatResponse:
        """Mesajı yanıtlar. LLM analizi ya da yanıtı başarısız olduysa mod 'kural' ve kullanıcıya not eklenir."""
        with self._lock:
            turn = (self.llm_bot or self.rule_bot).respond(message, state)
        fell_back = self.llm_bot is None or turn.source == "rules-fallback" or turn.answer.kind == "fallback"
        answer, notes = split_answer(turn.answer.text)
        if fell_back and self.llm_bot is not None:
            notes.append(FALLBACK_NOTE)
        by_id = {h.recipe_id: h for h in turn.hits}
        recipes = [RecipeOut(id=rid, title=title, matched=by_id[rid].matched if rid in by_id else [],
                             missing=[m.lstrip("?") for m in by_id[rid].missing]
                             if rid in by_id and by_id[rid].missing is not None else None)
                   for rid, title in zip(turn.answer.recipe_ids, turn.answer.titles)]
        return ChatResponse(session_id=session_id, answer=answer, recipes=recipes, notes=notes, kind=turn.answer.kind,
                            mode="kural" if fell_back else "llm")

    def recipe(self, recipe_id: str) -> RecipeDetailOut | None:
        """Tarif ayrıntısı (aynı bağlantı kilidiyle); kaynak verilmemişse ya da tarif yoksa None."""
        if self.details is None:
            return None
        with self._lock:
            d = self.details.detail(recipe_id)
        return detail_out(d) if d else None
