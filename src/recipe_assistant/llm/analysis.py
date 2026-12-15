"""Soru analizi ve konuşma durumu.

LLM yalnızca NORMALİZASYON yapar: yazım hatalarını düzeltir, yabancı yemek adlarının Türkçe yazımını verir, soruyu
konuşma bağlamıyla tek başına anlaşılır bir arama cümlesine çevirir ve niyeti söyler. Malzemelerin kanonik
karşılıkları yine KODLA (sözlük, `QueryParser`) bulunur; tarif eşlemesi veritabanındadır. LLM hata verir ya da
şemaya uymayan JSON dönerse kural tabanlı ayrıştırıcıya düşülür.
"""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from typing import Literal, Protocol

from pydantic import BaseModel, Field, ValidationError, field_validator

from recipe_assistant.llm import LLMClient, LLMError
from recipe_assistant.retrieval.query_parser import KNOWN_CATEGORIES, ParsedQuery, QueryParser, fold

log = logging.getLogger(__name__)
Intent = Literal["ingredients", "recipe", "category", "followup", "vague", "other"]
_ORDINALS = {"ilk": 0, "birinci": 0, "ikinci": 1, "ucuncu": 2, "dorduncu": 3, "sonunc": -1}
_REFERENCES = {"onu", "bunu", "onda", "bunda", "onun", "bunun", "ona", "buna", "icindeki", "icinde", "bunlardan", "bunlarin"}
# Yapılış ayrıntısı soran sözcük kökleri (katlanmış): aktif tarif varken 'Kaç derecede pişirmeliyim?' takiptir
_DETAIL_CUES = ("derece", "dakika", "kisilik", "porsiyon", "sure", "kizar", "pisirme")
_DETAIL_FILLERS = ("uzer", "ust", "yapma", "gerek")  # 'Üzerinin kızarması için ne yapmam gerekiyor?'


class LLMAnalysis(BaseModel):
    """LLM'in döndürmesi gereken JSON şeması (Pydantic ile doğrulanır)."""

    standalone_query: str = Field(min_length=1, max_length=400)
    intent: Intent
    ingredients: list[str] = Field(default_factory=list, max_length=30)
    excluded: list[str] = Field(default_factory=list, max_length=30)
    removed: list[str] = Field(default_factory=list, max_length=30)
    dish_name: str | None = Field(default=None, max_length=80)
    categories: list[str] = Field(default_factory=list, max_length=5)
    count: int | None = Field(default=None, ge=1, le=20)
    ref_index: int | None = Field(default=None, ge=0, le=9)

    @field_validator("ingredients", "excluded", "removed")
    @classmethod
    def _strip(cls, v: list[str]) -> list[str]:
        return [x.strip() for x in v if x and x.strip()][:30]


@dataclass
class ConversationState:
    """Turlar arasında taşınan durum: kullanıcının malzemeleri, hariç tuttukları, mesajlar, son önerilen tarifler."""

    have: list[str] = field(default_factory=list)
    excluded: list[str] = field(default_factory=list)
    messages: list[str] = field(default_factory=list)
    last_recipe_ids: list[str] = field(default_factory=list)
    last_titles: list[str] = field(default_factory=list)
    active_recipe_id: str | None = None  # son konuşulan tarif: takip soruları buna bağlanır

    def apply(self, add: list[str], remove: list[str], exclude: list[str]) -> None:
        """Malzeme listesini günceller: çıkarılanlar ve hariç tutulanlar listeden düşer."""
        for c in exclude:
            if c not in self.excluded:
                self.excluded.append(c)
        drop = set(remove) | set(self.excluded)
        self.have = [c for c in self.have if c not in drop]
        self.have += [c for c in add if c not in self.have and c not in drop]


@dataclass
class TurnAnalysis:
    """Bir turun analizi: getiriciye verilecek sorgu (durum uygulanmış), niyet, yemek adı ve kaynağı."""

    query: ParsedQuery
    intent: str
    dish_name: str | None
    source: str  # "llm" | "rules" | "rules-fallback"
    target_recipe_id: str | None = None  # niyet 'followup' ise yanıtın dayanacağı tek tarif


class QueryAnalyzer(Protocol):
    """Kullanıcı mesajını konuşma durumuyla birlikte analiz eder ve durumu günceller."""

    def analyze(self, message: str, state: ConversationState) -> TurnAnalysis:
        """Turu analiz eder; `state` yerinde güncellenir."""
        ...


def followup_target(message: str, state: ConversationState, ref_index: int | None = None) -> str | None:
    """Takip sorusunun bağlandığı tarif: sıra sözcüğü ('ikinci', 'sonuncusu') > LLM'in verdiği sıra > aktif tarif."""
    if not state.last_recipe_ids and not state.active_recipe_id:
        return None
    toks = [fold(t) for t in message.split()]
    for t in toks:
        for w, i in _ORDINALS.items():
            if t.startswith(w) and state.last_recipe_ids and (i < len(state.last_recipe_ids) or i == -1):
                return state.last_recipe_ids[i]
    if ref_index is not None and ref_index < len(state.last_recipe_ids):
        return state.last_recipe_ids[ref_index]
    return state.active_recipe_id or state.last_recipe_ids[0]


def _is_rule_followup(message: str, turn: ParsedQuery, state: ConversationState) -> bool:
    """Kural tabanlı takip tespiti: önceki yanıt varken atıf/sıra sözcüğü ya da yemek adı olmadan yapılış ayrıntısı
    (derece, süre, kişi sayısı) soruluyor ve yeni malzeme listesi yok
    ('Onu fırında yapabilir miyim?' kategori sözcüğü taşısa da takiptir)."""
    if not (state.last_recipe_ids or state.active_recipe_id) or len(turn.ingredients) >= 2:
        return False
    words = [fold(t) for t in message.replace("?", " ").replace(",", " ").split()]
    this_recipe = any(w in ("bu", "su", "o") and n.startswith(("tarif", "yemeg", "yemek"))
                      for w, n in zip(words, words[1:]))  # 'bu tarif kaç kişilik', 'bu yemeği'
    if this_recipe or set(words) & _REFERENCES or any(t.startswith(tuple(_ORDINALS)) for t in words):
        return True
    # atıfsız ayrıntı sorusu: malzeme/kategori yok ve serbest sözcüklerin hepsi ayrıntı/dolgu kökü (yemek adı yok)
    free = [fold(w) for w in turn.free_words]
    return (not turn.ingredients and not turn.categories and any(w.startswith(_DETAIL_CUES) for w in words)
            and all(w.startswith(_DETAIL_CUES + _DETAIL_FILLERS) for w in free))


def _rule_intent(q: ParsedQuery) -> str:
    if len(q.ingredients) >= 2 or q.removed or (q.excluded and not q.free_words and not q.categories):
        return "ingredients"  # 'sarımsak sevmiyorum' gibi yalnız tercih bildiren tur da malzeme konuşmasını sürdürür
    if q.categories:
        return "category"
    if q.free_words:
        return "recipe"
    return "ingredients" if q.ingredients else "vague"


def _finish(parser: QueryParser, text: str, state: ConversationState, add: list[str], remove: list[str],
            exclude: list[str], intent: str, dish: str | None, source: str,
            categories: list[str] | None = None, count: int | None = None) -> TurnAnalysis:
    """Durumu günceller ve getirici sorgusunu kurar. Hariç tutulanlar her zaman durumdan gelir; biriken malzeme
    listesi yalnızca malzeme niyetinde kullanılır (konu 'ramen tarifi'ne geçince eski malzemeler aramayı saptırmaz,
    ama durumda saklı kalır)."""
    state.apply(add, remove, exclude)
    q = parser.parse(text)
    q.ingredients = list(state.have) if intent == "ingredients" else [c for c in add if c not in state.excluded]
    q.excluded, q.removed = list(state.excluded), remove
    if categories is not None:
        q.categories = [c for c in dict.fromkeys(categories + q.categories) if c in KNOWN_CATEGORIES]
    q.count = count or q.count
    q.dish_name = dish if intent == "recipe" else None
    return TurnAnalysis(q, intent, dish, source)


class RuleAnalyzer:
    """LLM'siz analiz: kural tabanlı ayrıştırıcı. Çok turda önceki mesajlar metne eklenir (bağlam)."""

    def __init__(self, parser: QueryParser) -> None:
        self.parser = parser

    def analyze(self, message: str, state: ConversationState, source: str = "rules") -> TurnAnalysis:
        """Mesajı ayrıştırır; durum güncellenir."""
        turn = self.parser.parse(message)
        followup = _is_rule_followup(message, turn, state)
        state.messages.append(message)
        text = " ".join(state.messages[-2:])  # bir önceki tur bağlam: 'Onu fırında yapabilir miyim?'
        a = _finish(self.parser, text, state, turn.ingredients, turn.removed, turn.excluded,
                    "followup" if followup else _rule_intent(turn), None, source)
        a.target_recipe_id = followup_target(message, state) if followup else None
        return a


SYSTEM_PROMPT = """Türkçe yemek tarifi asistanının soru analizcisisin. Görevin yalnızca NORMALİZASYON: tarif önermezsin.
Kullanıcının son mesajını, konuşma bağlamıyla birlikte tek bir JSON nesnesine çevir. Alanlar:
- "standalone_query": son isteği bağlam olmadan anlaşılacak, yazım hataları düzeltilmiş tek bir Türkçe arama cümlesi.
  Yabancı ya da farklı yazılmış yemek adlarını Türkçe yaygın yazımıyla yaz (ör. "lasagna" -> "lazanya",
  "çizkek" -> "cheesecake" Türkçede de böyle yazılır, "hummus" -> "humus"); yabancı harf kalıplarını Türkçe okunuşa
  göre yaz ("sh" -> "ş", "ou" -> "u", "gh" -> "g", çift ünsüzleri Türkçedeki gibi). Önceki turda konuşulan yemeğe
  "onu/bunu" diye atıf varsa yemeğin adını yaz.
- "intent": "ingredients" (eldeki malzemelerle ne yapılır), "recipe" (belirli bir yemeğin tarifi/sorusu),
  "category" (bir türden birkaç öneri: çorba, tatlı...), "vague" (malzeme/yemek/tür yok, belirsiz), "other".
- "ingredients": son mesajda kullanıcının ELİNDE olduğunu söylediği ya da eklediği malzemeler, doğru yazımla,
  sade ad olarak (ör. "domatez" -> "domates", "tavk gögsü" -> "tavuk göğsü"). Yemek adı malzeme değildir.
- "excluded": istemediği malzemeler ("olmasın", "istemiyorum", "sevmiyorum", "-sız/-siz", "kullanmayalım").
  "X yok" / "X'im yok" yalnızca elde olmadığını söyler: bunu excluded'a YAZMA.
- "removed": listeden çıkarılacak malzemeler ("domatesi çıkar", "tereyağı bitti").
- "dish_name": sorulan yemeğin Türkçe adı ya da null.
- "categories": yalnızca şu listeden: {categories}.
- "count": istenen tarif sayısı ya da null.
- intent "followup": son mesaj önceki turda konuşulan/önerilen bir tarif HAKKINDA bir soruysa (ör. "onu fırında
  yapabilir miyim", "yoğurdunu sarımsaksız yapsak olur mu", "ikincisinin malzemeleri neler"). Bu durumda
  "ref_index": son_onerilen_tarifler listesindeki sırası (0'dan) ya da null.
Yalnızca JSON döndür."""


class LLMAnalyzer:
    """LLM ile normalizasyon + kodla sözlük eşleme; LLM hatasında `RuleAnalyzer`'a düşer."""

    def __init__(self, llm: LLMClient, parser: QueryParser, max_tokens: int = 1000, attempts: int = 2) -> None:
        self.llm, self.parser, self.max_tokens, self.attempts = llm, parser, max_tokens, attempts  # max_tokens: akıl yürütme dahil
        self.fallback = RuleAnalyzer(parser)
        self.fallbacks = 0

    def _canon(self, names: list[str]) -> list[str]:
        """LLM'in yazdığı malzeme adlarını sözlükle kanoniğe çevirir; eşlenemeyenler atlanır (loglanır)."""
        out: list[str] = []
        for n in names:
            found = self.parser.parse(n).ingredients
            if not found:
                log.info("LLM malzemesi sözlükte yok, atlandı: %s", n)
            out += [c for c in found if c not in out]
        return out

    def analyze(self, message: str, state: ConversationState) -> TurnAnalysis:
        """LLM analizi; başarısızsa kural tabanlı analiz (source='rules-fallback')."""
        context = {"onceki_mesajlar": state.messages[-3:], "eldeki_malzemeler": state.have,
                   "haric": state.excluded, "son_onerilen_tarifler": state.last_titles[:5]}
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT.format(categories=", ".join(sorted(KNOWN_CATEGORIES)))},
            {"role": "user", "content": f"Bağlam: {json.dumps(context, ensure_ascii=False)}\nSon mesaj: {message}"},
        ]
        a = None
        for attempt in range(self.attempts):  # JSON modu bazen geçersiz çıktı/400 döner: bir kez daha denenir
            try:
                a = LLMAnalysis.model_validate_json(self.llm.complete(messages, json_mode=True,
                                                                      max_tokens=self.max_tokens).text)
                break
            except (LLMError, ValidationError, ValueError) as e:
                log.warning("LLM analizi başarısız (deneme %d): %s", attempt + 1, type(e).__name__)
        if a is None:
            self.fallbacks += 1
            return self.fallback.analyze(message, state, source="rules-fallback")
        state.messages.append(message)
        text = a.standalone_query + (f" {a.dish_name}" if a.dish_name and a.dish_name not in a.standalone_query else "")
        followup = a.intent == "followup" and bool(state.last_recipe_ids or state.active_recipe_id)
        t = _finish(self.parser, text, state, self._canon(a.ingredients), self._canon(a.removed),
                    list(dict.fromkeys(self._canon(a.excluded) + self.parser.parse(message).excluded)),
                    a.intent if followup or a.intent != "followup" else "recipe",
                    a.dish_name, "llm", a.categories, a.count)
        t.target_recipe_id = followup_target(message, state, a.ref_index) if followup else None
        return t
