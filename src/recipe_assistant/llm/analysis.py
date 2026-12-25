"""Soru analizi ve konuşma durumu.

LLM yalnızca NORMALİZASYON yapar: yazım hatalarını düzeltir, yabancı yemek adlarının Türkçe yazımını verir, soruyu
konuşma bağlamıyla tek başına anlaşılır bir arama cümlesine çevirir ve niyeti söyler. Malzemelerin kanonik
karşılıkları yine KODLA (sözlük, `QueryParser`) bulunur; tarif eşlemesi veritabanındadır. LLM hata verir ya da
şemaya uymayan JSON dönerse kural tabanlı ayrıştırıcıya düşülür.
"""
from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass, field
from typing import Literal, Protocol

from pydantic import BaseModel, Field, ValidationError, field_validator

from recipe_assistant.config import LLM_ANALYSIS_MAX_TOKENS
from recipe_assistant.ingest.ingredients import tr_lower
from recipe_assistant.llm import LLMClient, LLMError
from recipe_assistant.retrieval.lexicon import GENERIC, TITLE_TYPES
from recipe_assistant.retrieval.query_parser import KNOWN_CATEGORIES, ParsedQuery, QueryParser, fold

log = logging.getLogger(__name__)
Intent = Literal["ingredients", "recipe", "category", "followup", "vague", "other"]
_ORDINALS = {"ilk": 0, "birinci": 0, "ikinci": 1, "ucuncu": 2, "dorduncu": 3, "sonunc": -1}
_WEAK_REFERENCES = {"icinde", "icindeki"}  # kategori sözcüğüyle birlikteyse atıf sayılmaz
_REFERENCES = {"onu", "bunu", "onda", "bunda", "onun", "bunun", "ona", "buna", "icindeki", "icinde", "bunlardan", "bunlarin"}
# Yapılış ayrıntısı soran sözcük kökleri (katlanmış): aktif tarif varken 'Kaç derecede pişirmeliyim?' takiptir
_DETAIL_CUES = ("derece", "dakika", "kisi", "porsiyon", "sure", "kizar", "pisirme")
_DETAIL_FILLERS = ("uzer", "ust", "yapma", "gerek",  # 'Üzerinin kızarması için ne yapmam gerekiyor?'
                   "olcu", "miktar", "ayar", "gore", "uyarla", "firin", "tencere", "ocag", "ocak", "fazla", "sorun")  # mutfak ayrıntısı
_DETAIL_WORDS = {"en", "daha", "cok", "az", "yaz", "yazar"}  # tam sözcük (önek olarak 'enginar'ı da kapsardı)
_HAVE_WORDS = {"var", "varmis", "elimde", "evde"}  # yeni malzeme listesi bildirimi
_ONLY_RE = re.compile(r"\b(?:yaln[ıi]z(?:ca)?|sadece|bu\s+sefer)\b")  # 'bu sefer yalnızca patates var': liste baştan
# Yapılış yöntemi soran kökler (katlanmış): aktif tarif varken soru biçimindeki 'suyunu sıkmam gerekiyor mu',
# 'soğumasını beklemeli miyim', 'dağılmaması için neye dikkat etmeliyim' takiptir
_METHOD_CUES = ("bekle", "sogu", "dagil", "kizar", "kabar", "dinlen", "karistir", "sikm", "sikil", "sakla", "dondur",
                "isit", "pisirme", "pism", "kurum", "yapis", "kivam", "dikkat", "puf", "onceden", "sicaklig", "hamur",
                "erit", "kesil", "topak", "sertles", "yumusa", "koyulas")
_QUESTION_WORDS = ("mi", "mu", "nasil", "neye", "miyim", "misin", "miyiz", "muyum", "musun")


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

    @field_validator("standalone_query")
    @classmethod
    def _not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("arama cümlesi boş")
        return v

    @field_validator("dish_name")
    @classmethod
    def _blank_is_none(cls, v: str | None) -> str | None:
        return v if v and v.strip() else None


@dataclass
class ConversationState:
    """Turlar arasında taşınan durum: kullanıcının malzemeleri, hariç tuttukları, mesajlar, son önerilen tarifler."""

    have: list[str] = field(default_factory=list)
    excluded: list[str] = field(default_factory=list)
    messages: list[str] = field(default_factory=list)
    last_recipe_ids: list[str] = field(default_factory=list)
    last_titles: list[str] = field(default_factory=list)
    active_recipe_id: str | None = None  # son konuşulan tarif: takip soruları buna bağlanır
    categories: list[str] = field(default_factory=list)  # son istenen kategori: niteleyici turlarda korunur
    chosen: bool = False  # kullanıcı öneriler arasından bir tarif seçti (aktif tarif): 'X yok' onun hakkındadır
    released: list[str] = field(default_factory=list)  # şeritten çıkarılanlar: LLM bağlamdan geri ekleyemez
    shown: list[str] = field(default_factory=list)  # bu istek için gösterilen tarifler: 'başka öner' bunları atlar
    last_search: tuple[str, TurnAnalysis] | None = None  # son aramanın mesajı ve analizi: şeritten çıkarınca yeniden arama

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
    refill: bool = False  # niyet 'absent' ve mesaj yalnızca süzgeç ekliyor: aynı istek yeni süzgeçle yeniden aranır
    absent: str | None = None  # niyet 'absent' ise olmadığı söylenen malzemenin adı ('X yok')
    target_recipe_id: str | None = None  # niyet 'followup' ise yanıtın dayanacağı tek tarif
    wanted: list[str] = field(default_factory=list)  # 'tavuklu bir yemek': aranır ama elde var sayılmaz
    swap: list[str] = field(default_factory=list)  # ikame sorusunda yerine başka malzeme sorulanlar
    lighter: bool = False  # niyet 'other_recipes' ve 'daha hafif' istendi


class QueryAnalyzer(Protocol):
    """Kullanıcı mesajını konuşma durumuyla birlikte analiz eder ve durumu günceller."""

    def analyze(self, message: str, state: ConversationState) -> TurnAnalysis:
        """Turu analiz eder; `state` yerinde güncellenir."""
        ...


def followup_target(message: str, state: ConversationState, ref_index: int | None = None) -> str | None:
    """Takip sorusunun bağlandığı tarif: sıra sözcüğü ('ikinci', 'sonuncusu') > adı yazılan
    öneri > LLM'in verdiği sıra > aktif tarif."""
    if not state.last_recipe_ids and not state.active_recipe_id:
        return None
    toks = [fold(t) for t in message.split()]
    for t in toks:
        for w, i in _ORDINALS.items():
            if t.startswith(w) and state.last_recipe_ids and (i < len(state.last_recipe_ids) or i == -1):
                return state.last_recipe_ids[i]
    if named := named_recipe(message, state):
        return named
    if ref_index is not None and ref_index < len(state.last_recipe_ids):
        return state.last_recipe_ids[ref_index]
    return state.active_recipe_id or state.last_recipe_ids[0]


def named_recipe(message: str, state: ConversationState) -> str | None:
    """Mesajda adı geçen önceki öneri. Tek sözcüklü başlık ('Muhallebi') yemeğin genel adı olabilir, sayılmaz;
    birden çok başlık geçiyorsa en uzunu."""
    key = lambda s: re.sub(r"\W", "", fold(re.sub(r"\(.*?\)", "", s)))  # noqa: E731
    found = [(len(key(t)), rid) for rid, t in zip(state.last_recipe_ids, state.last_titles)
             if len(re.sub(r"\(.*?\)", "", t).split()) > 1 and key(t) in key(message)]
    return max(found)[1] if found else None


def _absent_turn(parser: QueryParser, message: str, state: ConversationState) -> TurnAnalysis | None:
    """Öneriler varken 'tahin yok elimde': LLM'e sorulmadan, iki modda aynı biçimde çözülür (LLM bunu tahinli tarif
    hakkında takip sorusu sayıyordu). Malzeme oturumun dışlamasına girer; hangi tarifin kalacağına asistan karar verir.
    Yalnızca süzgeç ekleyen mesaj ('acı yemiyorum', 'tuzsuz olsun') de böyledir: önceki istek korunur."""
    other = parser.asks_other(message, state.last_search[1].query) if state.shown and state.last_search else None
    if other:  # mesaj saklanmaz: sonraki turun bağlamı asıl istek olarak kalır
        return TurnAnalysis(ParsedQuery(text=message, excluded=list(state.excluded)), "other_recipes", None, "rules",
                            lighter=other == "lighter")
    found = parser.absent(message) if state.last_recipe_ids else None
    if found is None and state.last_recipe_ids:
        found = parser.picks(message)  # 'hangisi sütsüz?': yalnızca önerilenler arasından
    refill = found is None and bool(state.last_recipe_ids)
    if refill:
        found = parser.restriction(message)
    if found is None:
        return None
    said, names = found
    state.apply([], [], parser.with_derived(names))
    state.messages.append(message)
    ordinal = any(fold(w).startswith(tuple(_ORDINALS)) for w in message.split())
    target = followup_target(message, state) if ordinal else named_recipe(message, state)
    return TurnAnalysis(ParsedQuery(text=message, excluded=list(state.excluded)), "absent", None, "rules", refill, said,
                        target or (state.active_recipe_id if state.chosen else None))


def name_ordinal(message: str, title: str) -> str:
    """Sıra atfını tarifin adıyla değiştirir ('İkincisinin malzemeleri' -> '"Omlet" tarifinin malzemeleri'): yanıt
    modeli bağlamda tek tarif gördüğü için 'ikinci tarif yok' demesin. Hal eki korunur; sıra sözcüğü yoksa aynen döner."""
    out = []
    for word in message.split():
        core = word.rstrip("?.!,;:")
        f = fold(core)
        stem = next((s for s in _ORDINALS if f.startswith(s)), None)
        if stem is None or (f != stem and f[len(stem)] not in "isu"):
            out.append(word)  # sıra sözcüğü değil ('ilkbahar')
            continue
        case = next((c for e, c in (("nin", "nin"), ("nun", "nin"), ("nde", "nde"), ("nda", "nde"), ("ni", "ni"),
                                    ("nu", "ni"), ("ne", "ne"), ("na", "ne")) if f.endswith(e) and len(f) > len(stem) + 2), "")
        name = f'"{title}"' if f == stem else f'"{title}" tarifi{case}'
        out.append(name + word[len(core):])
    return " ".join(out)


def _is_rule_followup(message: str, turn: ParsedQuery, state: ConversationState) -> bool:
    """Kural tabanlı takip tespiti: önceki yanıt varken atıf/sıra sözcüğü ya da yemek adı olmadan yapılış ayrıntısı
    (derece, süre, kişi sayısı) soruluyor ve yeni malzeme listesi yok
    ('Onu fırında yapabilir miyim?' kategori sözcüğü taşısa da takiptir)."""
    if not (state.last_recipe_ids or state.active_recipe_id) or len(turn.ingredients) >= 2:
        return False
    words = [fold(t) for t in message.replace("?", " ").replace(",", " ").split()]
    this_recipe = any(w in ("bu", "su", "o") and n.startswith(("tarif", "yemeg", "yemek"))
                      for w, n in zip(words, words[1:]))  # 'bu tarif kaç kişilik', 'bu yemeği'
    refs = set(words) & _REFERENCES
    if turn.categories and refs <= _WEAK_REFERENCES:
        refs = set()  # 'İçinde soğan olmayan bir çorba': yeni kategori isteği, 'içinde' atıf değil
    if this_recipe or refs or any(t.startswith(tuple(_ORDINALS)) for t in words):
        return True
    if (not turn.categories and ("?" in message or any(w in _QUESTION_WORDS for w in words))
            and any(w.startswith(_METHOD_CUES) for w in words)
            and not any(w.startswith("tarif") or w in ("var", "elimde", "evde") for w in words)):
        return True  # atıfsız yöntem sorusu ('Kabakların suyunu sıkmam gerekiyor mu?'): yeni tarif/malzeme isteği yok
    # atıfsız ayrıntı sorusu: malzeme/kategori yok ve serbest sözcüklerin hepsi ayrıntı/dolgu kökü (yemek adı yok)
    free = [fold(w) for w in turn.free_words]
    return (not turn.ingredients and not turn.categories and any(w.startswith(_DETAIL_CUES) for w in words)
            and all(w in _DETAIL_WORDS or w.startswith(_DETAIL_CUES + _DETAIL_FILLERS) for w in free))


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
    ama durumda saklı kalır). İkame sorusunda ('X yerine ne kullanabilirim?') X ne dışlanır ne eldekilere eklenir; LLM
    öyle işaretlese de karar mesajın kendisinden verilir. Önceki listeye ekleme bildiren turda ('soğan da varmış, omlet yapalım') niyet ne olursa
    olsun liste bütün olarak aranır; 'yalnızca patates var' listeyi baştan başlatır."""
    message = tr_lower(state.messages[-1])
    swap = parser.swap(message)
    if swap:
        asked = {*swap.names, *parser.parse(message).excluded} - set(swap.excluded)
        add = [c for c in add if c not in swap.names]
        exclude = list(dict.fromkeys([c for c in exclude if c not in asked] + swap.excluded))
    adding = intent != "followup" and bool(add) and bool({fold(w.strip(".,;!?")) for w in message.split()} & _HAVE_WORDS)
    if adding and _ONLY_RE.search(message):
        state.have = []
    adding = adding and intent != "category" and bool(set(state.have) - set(add))
    if adding and not dish:
        intent = "ingredients"
    state.apply(add, remove, parser.with_derived(exclude))
    q = parser.parse(text)
    q.ingredients = list(state.have) if intent == "ingredients" or adding else [c for c in add if c not in state.excluded]
    q.excluded, q.removed = list(state.excluded), remove
    if categories is not None:
        q.categories = [c for c in dict.fromkeys(categories + q.categories) if c in KNOWN_CATEGORIES or c in TITLE_TYPES]
    if any(c in TITLE_TYPES for c in q.categories):  # 'turşu öner': LLM'in eklediği tür ('Sebze') turşuları elemesin
        q.categories = [c for c in q.categories if c in TITLE_TYPES]
    if "Zayıflama" in q.categories and len(q.categories) > 1:
        q.categories.remove("Zayıflama")  # 'diyet' başka kategoriyle: sert süzgeç değil (ayrıştırıcıdaki kural)
    q.count = count or q.count
    q.dish_name = dish if intent == "recipe" else None
    return TurnAnalysis(q, intent, dish, source, swap=swap.names if swap else [])


class RuleAnalyzer:
    """LLM'siz analiz: kural tabanlı ayrıştırıcı. Çok turda önceki mesajlar metne eklenir (bağlam)."""

    def __init__(self, parser: QueryParser) -> None:
        self.parser = parser

    def analyze(self, message: str, state: ConversationState, source: str = "rules") -> TurnAnalysis:
        """Mesajı ayrıştırır; durum güncellenir."""
        if (absent := _absent_turn(self.parser, message, state)) is not None:
            return absent
        turn = self.parser.parse(message)
        followup = _is_rule_followup(message, turn, state)
        state.messages.append(message)
        text = " ".join(state.messages[-2:])  # bir önceki tur bağlam: 'Onu fırında yapabilir miyim?'
        a = _finish(self.parser, text, state, turn.ingredients, turn.removed, turn.excluded,
                    "followup" if followup else _rule_intent(turn), None, source)
        a.target_recipe_id = followup_target(message, state) if followup else None
        words = {fold(w) for w in message.split()}
        if turn.categories:
            state.categories = list(turn.categories)
        elif (not followup and state.categories and not turn.free_words and len(turn.ingredients) <= 1
              and not words & _HAVE_WORDS):
            # niteleyici tur ('mercimek olmasın' -> 'yoğurtlu bir şey olabilir'): önceki kategori korunur
            a.query.categories = list(dict.fromkeys(a.query.categories + state.categories))
        else:
            state.categories = []  # konu değişti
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

    def __init__(self, llm: LLMClient, parser: QueryParser, max_tokens: int = LLM_ANALYSIS_MAX_TOKENS,
                 attempts: int = 2) -> None:
        self.llm, self.parser, self.max_tokens, self.attempts = llm, parser, max_tokens, attempts  # max_tokens: akıl yürütme dahil
        self.fallback = RuleAnalyzer(parser)
        self.fallbacks = 0
        self.last: dict | None = None  # son turun doğrulanmış LLM analizi (ölçüm kaydı; yedeğe düşüldüyse None)

    def _canon(self, names: list[str], excluded: bool = False) -> list[str]:
        """LLM'in yazdığı malzeme adlarını sözlükle kanoniğe çevirir; eşlenemeyenler atlanır (loglanır). Dışlanan ad
        malzeme değilse grup olarak denenir ('kuruyemiş')."""
        out: list[str] = []
        for n in names:
            found = self.parser.parse(n).ingredients or (self.parser.parse(f"{n} yemiyorum").excluded if excluded else [])
            if not found:
                log.info("LLM malzemesi sözlükte yok, atlandı: %s", n)
            out += [c for c in found if c not in out]
        return out

    def analyze(self, message: str, state: ConversationState) -> TurnAnalysis:
        """LLM analizi; başarısızsa kural tabanlı analiz (source='rules-fallback')."""
        if (absent := _absent_turn(self.parser, message, state)) is not None:
            self.last = None
            return absent
        context = {"onceki_mesajlar": state.messages[-3:], "eldeki_malzemeler": state.have,
                   "haric": state.excluded, "son_onerilen_tarifler": state.last_titles[:5]}
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT.format(categories=", ".join(sorted(KNOWN_CATEGORIES)))},
            {"role": "user", "content": f"Bağlam: {json.dumps(context, ensure_ascii=False)}\nSon mesaj: {message}"},
        ]
        a = None
        for attempt in range(self.attempts):  # JSON modu bazen geçersiz çıktı/400 döner: bir kez daha denenir
            try:
                r = self.llm.complete(messages, json_mode=True, max_tokens=self.max_tokens)
                if r.truncated:  # yarım JSON: aynı soru yine kesilir (Groq bunu 400 ile bildirir, aşağıda)
                    log.warning("LLM analizi token sınırında kesildi")
                    break
                a = LLMAnalysis.model_validate_json(r.text)
                break
            except (LLMError, ValidationError, ValueError) as e:
                log.warning("LLM analizi başarısız (deneme %d): %s", attempt + 1, type(e).__name__)
        self.last = a.model_dump() if a is not None else None
        if a is None:
            self.fallbacks += 1
            return self.fallback.analyze(message, state, source="rules-fallback")
        state.messages.append(message)
        text = a.standalone_query + (f" {a.dish_name}" if a.dish_name and a.dish_name not in a.standalone_query else "")
        followup = a.intent == "followup" and bool(state.last_recipe_ids or state.active_recipe_id)
        own = self.parser.parse(message)  # özgün mesaj: LLM yeniden yazınca kaybolan hariç tutma ve kategoriler
        intent = a.intent if followup or a.intent != "followup" else "recipe"
        if (a.intent not in ("followup", "other") and not state.last_recipe_ids and not a.dish_name
                and _rule_intent(own) == "vague"):
            intent = "vague"  # kural ayrıştırıcı belirsiz buldu ('Bugün ne yesek?'): LLM kategori uydursa da sorulur
        # şeritten çıkarılan malzeme/dışlama, kullanıcı kendi mesajında yeniden söylemedikçe LLM'den gelmez
        add = [c for c in self._canon(a.ingredients) if c not in state.released or c in own.ingredients]
        excluded = [c for c in self._canon(a.excluded, excluded=True) if c not in state.released or c in own.excluded]
        t = _finish(self.parser, text, state, add, self._canon(a.removed),
                    list(dict.fromkeys(excluded + own.excluded)), intent,
                    a.dish_name, "llm", a.categories + own.categories, a.count)
        t.target_recipe_id = followup_target(message, state, a.ref_index) if followup else None
        if not followup and intent in ("ingredients", "recipe", "category"):
            self._add_unmentioned(t, own, a)
            if t.query.ingredients or t.query.dish_name:  # LLM'in eklediği tür ('balık' -> 'Et') adı geçen yemeği elemesin
                said = {c for m in state.messages[-4:] for c in self.parser.parse(m).categories}
                t.query.categories = [c for c in t.query.categories if c in said]
        return t

    def _add_unmentioned(self, t: TurnAnalysis, own: ParsedQuery, a: LLMAnalysis) -> None:
        """Mesajda olumlu geçen ama LLM'in hiçbir alanda anmadığı malzeme ('tavuklu bir yemek') sorguya eklenir.
        LLM'in dışladığı, çıkardığı, yemek adında yazdığı ya da ikamesi sorulan malzeme eklenmez; temel malzeme de
        eklenmez ('zeytinyağlı yemek'): hemen her tarifte var, aramayı daraltmaz."""
        dish = a.dish_name if a.dish_name and fold(a.dish_name) not in map(fold, GENERIC) else None  # 'balık' yemek adı değil
        known = {*t.query.ingredients, *t.query.excluded, *t.swap, *self.parser.staples,
                 *self._canon(a.ingredients + a.excluded + a.removed + ([dish] if dish else []))}
        t.wanted = [c for c in own.ingredients if c not in known]
        t.query.ingredients += t.wanted
