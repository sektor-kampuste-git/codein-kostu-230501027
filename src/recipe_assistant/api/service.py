"""Sohbet servisi: LLM'li asistanı dener, LLM kullanılamadıysa turu LLM'siz hatla yanıtlar; yanıtı API şemasına çevirir."""
from __future__ import annotations

import re
import time
from typing import Protocol

from recipe_assistant.api.schemas import (ChatResponse, CookingDetailOut, FilterChip, IngredientOut,
                                          RecipeDetailOut, RecipeOut)
from recipe_assistant.assistant import Turn
from recipe_assistant.db.recipes import RecipeDetail, RecipeDetailSource
from recipe_assistant.ingest.ingredients import tr_lower
from recipe_assistant.llm import collect_usage
from recipe_assistant.llm.analysis import ConversationState
from recipe_assistant.llm.answer import ALLERGY_RE, DIABETES_NOTE, DIABETES_RE, drop_assurance
from recipe_assistant.retrieval.lexicon import _SUGARS, derived_of
from recipe_assistant.retrieval.traits import SPICY, excluded_in_steps, hot_in_steps
from recipe_assistant.recipe_text import cooking_details, split_steps
from recipe_assistant.trace import TraceLog

FALLBACK_NOTE = ("LLM'siz mod: dil modeli şu an kullanılamadı (kota/zaman aşımı); bu yanıt kural tabanlı analiz ve "
                 "veriden kodla üretildi.")


_LEAVE_OUT = re.compile(r"(?:ekleme|koyma|kullanma)[yzd]|atla|çıkar", re.IGNORECASE)


def exclusion_chips(excluded: list[str], groups: list[tuple[str, list[str]]]) -> list[dict]:
    """Dışlamaları şerit çiplerine böler: grubun tamamı dışlanmışsa grup tek çip (`QueryParser.exclusion_groups`),
    kalanlar tek tek. Her dışlama tam bir çipte yer alır (çiplerin birleşimi = aramadaki süzgeç)."""
    have, covered, chips = set(excluded), set(), []
    for label, members in groups:
        rest = [m for m in members if m not in covered]
        if set(members) <= have and rest:
            chips.append({"label": label, "items": rest})
            covered |= set(rest)
    for c in sorted((c for c in excluded if c not in covered), key=lambda c: " " in c):  # tek sözcük önce
        if c in covered:
            continue
        items = [c] + [k for k in excluded if k not in covered and derived_of(c, k)]
        label = c if len(items) == 1 else ", ".join(items) if len(items) <= 3 else f"{c} ve {len(items) - 1} türü"
        chips.append({"label": label, "items": items})
        covered |= set(items)
    return chips


class Assistant(Protocol):
    """`RecipeAssistant` yüzeyi: mesajı konuşma durumuyla yanıtlar."""

    def respond(self, message: str, state: ConversationState) -> Turn:
        """Turu yanıtlar; durum yerinde güncellenir."""
        ...

    def refresh(self, state: ConversationState) -> Turn | None:
        """Son aramayı güncel süzgeçle yineler; önceki arama yoksa None."""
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


# toz şeker olmadan da şeker getiren malzemeler (diyabet uyarısı); taze meyvelerden yalnızca muz ve hurma
_SWEET_RE = re.compile(r"pekmez|\bbalı?\b(?! kaba)|reçel|marmela[td]|hurma|kuru (?:üzüm|incir|kayısı|erik|dut|meyve)|\bmuz|çikolata|nutella"
                       r"|bisküvi|krem şanti|puding|lokum|dondurma|şurup|şerbet")
_NUT_TO = {"ceviz": "cevize", "fındık": "fındığa", "fıstık": "fıstığa", "badem": "bademe"}


def _nut_allergies(state: ConversationState) -> list[str]:
    """Alerjisi olduğu yazılan ve hâlâ dışlanan tek tek kuruyemişler ('fıstık alerjim var').
    shortcut: aynı mesajdaki 'cevizi sevmiyorum' da alerji sayılır; ayırmak gerekirse ayrıştırıcı gerekçeyi taşımalı."""
    said = " ".join(m for m in state.messages if ALLERGY_RE.search(m))
    return [n for n in excluded_in_steps(said, list(_NUT_TO)) if n in state.excluded]


def _llm_warned(answer: str, recipe_id: str, excluded: list[str]) -> bool:
    """LLM bu tarifi anlatırken dışlanan malzemeyi koymamayı zaten söyledi mi (aynı uyarı iki kez çıkmasın)."""
    told = re.split(r"\[[a-z0-9-]+\]", answer.partition(f"[{recipe_id}]")[2])[0]
    return any((hot_in_steps(s) or excluded_in_steps(s, excluded)) and _LEAVE_OUT.search(s) for s in re.split(r"[.!?\n]", told))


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
    """İki asistan alır (LLM'li ya da None, LLM'siz). Kilit yok: eşzamanlı turlar veritabanı bağlantı havuzuyla
    paralel işlenir (`db.pool`); paylaşılan bileşenler (hız sınırlayıcı, embedding modeli) kendi kilitlerini tutar."""

    def __init__(self, llm_bot: Assistant | None, rule_bot: Assistant,
                 details: RecipeDetailSource | None = None, groups: list[tuple[str, list[str]]] | None = None,
                 trace: TraceLog | None = None) -> None:
        self.llm_bot, self.rule_bot, self.details = llm_bot, rule_bot, details
        self.trace = trace  # None: iz yazılmaz
        self.groups = groups or []  # şerit dışlama grupları; verilmezse her dışlama tek çip

    def chat(self, session_id: str, message: str, state: ConversationState) -> ChatResponse:
        """Mesajı yanıtlar. LLM analizi ya da yanıtı başarısız olduysa mod 'kural' ve kullanıcıya not eklenir."""
        started = time.perf_counter()
        with collect_usage() as used:
            turn = (self.llm_bot or self.rule_bot).respond(message, state)
        fell_back = self.llm_bot is None or turn.source == "rules-fallback" or turn.answer.kind == "fallback"
        answer, notes = split_answer(turn.answer.text)
        if fell_back and self.llm_bot is not None:
            notes.append(FALLBACK_NOTE)
        allergy = any(ALLERGY_RE.search(m) for m in [*state.messages, message])
        if allergy or any(DIABETES_RE.search(m) for m in [*state.messages, message]):
            answer = drop_assurance(answer)
        resp = self._response(session_id, turn, answer, notes, state, "kural" if fell_back else "llm")
        if self.trace:
            checks = {"dışlama süzgeci": state.excluded, "atıf çıkarıldı": turn.answer.dropped_citations,
                      "alerji güvencesi denetimi": allergy, "yapılış uyarısı": any(r.warning for r in resp.recipes),
                      "LLM'siz yedek": fell_back and self.llm_bot, "tarif önerilmedi": not resp.recipes}
            self.trace.write(message, used, time.perf_counter() - started, intent=turn.intent, kind=turn.answer.kind,
                             mode=resp.mode, recipe_ids=turn.answer.recipe_ids, checks=[k for k, v in checks.items() if v])
        return resp

    def remove_filter(self, session_id: str, state: ConversationState, kind: str, label: str) -> ChatResponse | None:
        """Şeritten malzeme ya da dışlama çipini (grubun tamamını) çıkarır ve son aramayı yeni süzgeçle LLM'siz
        yineler (Groq harcanmaz). Çip oturumda yoksa None."""
        if kind == "have":
            if label not in state.have:
                return None
            state.have.remove(label)
            state.released.append(label)
            note = f"Not: '{label}' elindeki malzemelerden çıkarıldı; öneriler yeniden arandı."
        else:
            chip = next((c for c in exclusion_chips(state.excluded, self.groups) if c["label"] == label), None)
            if chip is None:
                return None
            state.excluded = [c for c in state.excluded if c not in chip["items"]]
            state.released += chip["items"]
            note = f"Not: '{label}' dışlaması kaldırıldı; öneriler artık bu malzemeleri içerebilir."
        turn = self.rule_bot.refresh(state)
        if turn is None:
            return ChatResponse(session_id=session_id, answer="Süzgeç güncellendi.", recipes=[], notes=[note],
                                kind="filter", mode="kural", have=list(state.have),
                                excluded=[FilterChip(**c) for c in exclusion_chips(state.excluded, self.groups)])
        answer, notes = split_answer(turn.answer.text)
        return self._response(session_id, turn, answer, [note, *notes], state, "kural")

    def _response(self, session_id: str, turn: Turn, answer: str, notes: list[str], state: ConversationState,
                  mode: str) -> ChatResponse:
        """Turu API şemasına çevirir; şerit durumdan (aramadaki süzgeç) gelir."""
        if DIABETES_NOTE in notes and not set(_SUGARS) <= set(state.excluded):
            notes = [n for n in notes if n != DIABETES_NOTE]  # şeker dışlaması kaldırıldıysa 'dışlandı' denmez
        warnings = self._step_warnings(turn, state)
        notes = notes + [f"Not: {title}: {w[0].lower()}{w[1:]}" for rid, title in zip(turn.answer.recipe_ids, turn.answer.titles)
                         if (w := warnings.get(rid)) and not _llm_warned(answer, rid, state.excluded)]
        nuts, advice = self._other_nuts(turn, state)
        if nuts:
            named = ", ".join(f"{title} ({', '.join(nuts[rid])})" for rid, title in zip(turn.answer.recipe_ids, turn.answer.titles) if rid in nuts)
            notes.append(f"Not: Diğer kuruyemişler: {named}; {advice}")
            warnings |= {rid: " ".join(filter(None, [warnings.get(rid), f"Tarifte {', '.join(n)} var; {advice}"])) for rid, n in nuts.items()}
        sweet = self._sweeteners(turn, state)
        if sweet:
            advice = "bunlar da şeker içerir. Size uygun olup olmadığını doktorunuza sorun."
            named = ", ".join(f"{title} ({', '.join(sweet[rid])})" for rid, title in zip(turn.answer.recipe_ids, turn.answer.titles) if rid in sweet)
            notes.append(f"Not: Toz şeker dışındaki şeker kaynakları: {named}; {advice}")
            warnings |= {rid: " ".join(filter(None, [warnings.get(rid), f"Tarifte {', '.join(s)} var; {advice}"])) for rid, s in sweet.items()}
        by_id = {h.recipe_id: h for h in turn.hits}
        recipes = [RecipeOut(id=rid, title=title, matched=by_id[rid].matched if rid in by_id else [],
                             missing=[m.lstrip("?") for m in by_id[rid].missing]
                             if rid in by_id and by_id[rid].missing is not None else None,
                             assumed=by_id[rid].assumed if rid in by_id else [], warning=warnings.get(rid))
                   for rid, title in zip(turn.answer.recipe_ids, turn.answer.titles)]
        return ChatResponse(session_id=session_id, answer=answer, recipes=recipes, notes=notes, kind=turn.answer.kind,
                            mode=mode, have=list(state.have),
                            excluded=[FilterChip(**c) for c in exclusion_chips(state.excluded, self.groups)])

    def _step_warnings(self, turn: Turn, state: ConversationState) -> dict[str, str]:
        """Yapılışında dışlanan malzeme geçen tarifler: {kimlik: uyarı}. Süzgeç yalnızca malzeme satırına bakar."""
        if not state.excluded or self.details is None:
            return {}
        out = {}
        for rid, title in zip(turn.answer.recipe_ids, turn.answer.titles):
            if (d := self.details.detail(rid)) is None:
                continue
            hot = hot_in_steps(d.steps_text) if SPICY in state.excluded else []
            named = excluded_in_steps(f"{title}. {d.steps_text}", state.excluded)
            texts = ([f"Yapılışta {', '.join(hot)} geçiyor; acı yemiyorsanız koymayın."] if hot else []) + (
                [f"Yapılışta {', '.join(named)} geçiyor; alerjiniz varsa ya da istemiyorsanız koymayın."] if named else [])
            if texts:
                out[rid] = " ".join(texts)
        return out

    def _sweeteners(self, turn: Turn, state: ConversationState) -> dict[str, list[str]]:
        """Diyabet yazıldıysa pekmez, bal, çikolata gibi şeker kaynağı geçen tarifler: {kimlik: malzemeler}. Tarif elenmez."""
        if self.details is None or not any(DIABETES_RE.search(m) for m in state.messages):
            return {}
        return {rid: found for rid in turn.answer.recipe_ids if (d := self.details.detail(rid))
                and (found := list(dict.fromkeys(_SWEET_RE.findall(tr_lower(". ".join(i.raw for i in d.ingredients))))))}

    def _other_nuts(self, turn: Turn, state: ConversationState) -> tuple[dict[str, list[str]], str]:
        """Tek bir kuruyemişe alerji yazıldıysa başka kuruyemiş geçen tarifler ({kimlik: kuruyemişler}) ve öneri metni.
        Tarif elenmez; 'kuruyemiş alerjim var' hepsini zaten dışladığından orada uyarı çıkmaz."""
        own = _nut_allergies(state)
        others = [n for n in _NUT_TO if n not in state.excluded]
        if not own or not others or self.details is None:
            return {}, ""
        out = {}
        for rid in turn.answer.recipe_ids:
            if (d := self.details.detail(rid)) and (found := excluded_in_steps(". ".join([*(i.raw for i in d.ingredients), d.steps_text]), others)):
                out[rid] = found
        return out, (f"{' ya da '.join(_NUT_TO[n] for n in own)} alerjisi olan bazı kişiler diğer kuruyemişlere de tepki verebilir. "
                     "Emin değilseniz doktorunuza danışın ya da 'kuruyemiş alerjim var' yazın.")

    def recipe(self, recipe_id: str) -> RecipeDetailOut | None:
        """Tarif ayrıntısı; kaynak verilmemişse ya da tarif yoksa None."""
        if self.details is None:
            return None
        d = self.details.detail(recipe_id)
        return detail_out(d) if d else None
