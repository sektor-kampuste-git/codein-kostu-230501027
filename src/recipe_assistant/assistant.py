"""Asistan: soru analizi -> hibrit getirme -> kaynağa dayalı yanıt. Bileşenler dışarıdan verilir."""
from __future__ import annotations

import re
from collections.abc import Callable
import copy
from dataclasses import dataclass, replace

import psycopg

from recipe_assistant import config
from recipe_assistant.llm.analysis import ConversationState, QueryAnalyzer, followup_target, name_ordinal, named_recipe
from recipe_assistant.ingest.ingredients import tr_lower
from recipe_assistant.llm.answer import (ALLERGY_NOTE, ALLERGY_RE, NO_CALORIE_NOTE, OUT_OF_SCOPE, UNCLEAR_ALLERGY_NOTE, UNKNOWN_NOTE, Answer,
                                         GroundedAnswerer, names_dish)
from recipe_assistant.retrieval.base import CoverageIndex, Hit, NoRetriever, Retriever, TitleIndex, Vocabulary
from recipe_assistant.retrieval.hybrid import STRONG_TITLE, HybridRetriever
from recipe_assistant.retrieval.lexicon import GENERIC_OF
from recipe_assistant.retrieval.query_parser import ParsedQuery, fold, is_category_word, is_noun_like, is_stop


# Önceki bir tarife işaret: 'bu tarif', 'bu yemeği', 'bunu', 'onun'...
RECIPE_REF_RE = re.compile(r"\b(?:bu|şu|o)\s+(?:tarif|yemeğ|yemek|böre|çorba|tatlı|kek|pasta|kurabiye|köfte|salata"
                           r"|poğaça|pilav)|\b(?:bunu|onu|bunun|onun|bunda|onda)\b")
# Belirli yemek isteği: 'X yapmak istiyorum', 'X nasıl yapılır', 'X tarifi' (X = yemek adı adayı)
DISH_REQUEST_RE = re.compile(r"^(?P<dish>.+?)\s+(?:yapmak\s+istiyorum|nasıl\s+(?:yapılır|pişirilir|açılır)|tarifi"
                             r"|yap(?:acağım|cam)\b|(?<!\bne )yapal[ıi]m\b)")
# Yalnız mutfak adı verilen istek ('İtalyan mutfağından bir yemek' -> 'italyan'); başka bir yemek isteği kalıbı varsa
# ('Mısır mutfağından koshari tarifi') mutfak adı yemek sayılmaz
CUISINE_RE = re.compile(r"^(?P<dish>.+?)\s+mutfağından\b")
POSSESSIVE_RE = re.compile(r"[ıiuü]$")  # iyelik eki olabilir: 'hamuru', 'yapımı', 'pilavı'
MODIFIER_RE = re.compile(r"s[ıiuü]z[ıiuü]?$")  # '-sız' niteleyici ('fırınsız', 'şekersiz'): yemek adı değil
HAVE_RE = re.compile(r"\b(?:var|elimde|evde)\b")  # eldeki malzemeleri sayan cümle: malzeme sorusu kalır
# Malzeme ekleyip yemek adı söyleyen cümle: 'soğan da varmış, soğanlı omlet yapalım' -> 'soğanlı omlet'
HAVE_THEN_DISH_RE = re.compile(r"\bvar(?:mış|mis)?\b[\s,.;]*(?P<dish>[^,.;!?]+?)\s+(?:yapal[ıi]m|yapay[ıi]m|yapaca[ğg][ıi]m"
                               r"|yapmak\s+istiyorum)\b")
# Malzeme değişikliği sorusu: 'X yerine Y', 'Y kullansam olur mu', 'Y koysam olur mu', 'kullanabilir miyim'
SUBSTITUTION_RE = re.compile(r"\byerine\b|\b(?:kullan|koy|ekle)\w*\s+(?:olur|olmaz)\s+mu|kullanabilir\s+miyim")
# İkame sorusunda yemeğin yeri: 'menemende', 'mantıdaki', 'makarna yaparken', 'lazanya için'
SWAP_PLACE_RE = re.compile(r"(?:\b([a-zçğıöşüâîû]{3,})\s+)?\b(?:([a-zçğıöşüâîû]{4,}?)[dt][ae](?:ki)?"
                           r"|([a-zçğıöşüâîû]{4,})\s+(?:yap(?:arken|ıyorum|acağım)|için))\b")
# Kendi malzemelerine atıf, ama malzeme sayılmamış: 'elimdeki malzemelerle', 'malzemeleri saysam', 'ne varsa'
OWN_INGREDIENTS_RE = re.compile(r"elimdeki|malzemelerle|malzemeleri\s+say|ne\s+varsa")
NO_ALLERGY_RE = re.compile(r"alerj\w*\s+(?:yok|değil)")
CLARIFY_RECIPE = ("Hangi tarifi kastediyorsunuz? Konuşmada henüz bir tarif geçmedi; tarifin adını yazarsanız "
                  "veriden bakabilirim.")


@dataclass
class Turn:
    """Bir turun sonucu (değerlendirme ve CLI hata ayıklaması için)."""

    answer: Answer
    hits: list[Hit]
    intent: str
    source: str


class RecipeAssistant:
    """Konuşma durumunu taşıyan asistan."""

    def __init__(self, analyzer: QueryAnalyzer, retriever: Retriever, answerer: GroundedAnswerer, k: int = 10,
                 coverage: CoverageIndex | None = None, titles: TitleIndex | None = None,
                 vocabulary: Vocabulary | None = None,
                 relax: Callable[[ParsedQuery], ParsedQuery | None] | None = None) -> None:
        self.analyzer, self.retriever, self.answerer, self.k = analyzer, retriever, answerer, k
        self.relax = relax  # sonuçsuz soruda ana malzemeyle yeniden arama sorgusu ('tavada balık'); None = yok
        self.coverage = coverage  # takip sorusunda aktif tarifin eksikleri için (yoksa eksik gösterilmez)
        self.titles = titles  # yemek adı sorulduğunda aktif tarif = başlığı en iyi eşleşen
        self.vocabulary = vocabulary  # boş sonuçta: veride olmayan sözcük yoksa istek belirsizdir (netleştirme)

    def respond(self, message: str, state: ConversationState) -> Turn:
        """Mesajı yanıtlar; `state` güncellenir."""
        before = set(state.excluded)
        turn = self._respond(message, state)
        self._note_unfiltered(message, state, before, turn.answer)
        return turn

    def _note_unfiltered(self, message: str, state: ConversationState, before: set[str], answer: Answer) -> None:
        """Dışlanmak istenen ama tanınmayan sözcük varsa süzülmediğini söyler; hiçbir şey dışlanmadıysa 'dışlandı' diyen
        alerji notunu kaldırır."""
        parser = getattr(self.analyzer, "parser", None)
        if parser is None:
            return
        own = parser.parse(message)
        by_llm = set(state.excluded) - before - set(parser.with_derived(own.excluded))  # yazım hatasını LLM çözdü
        words = [] if by_llm or parser.swap(message) else own.unrecognized
        allergy = bool(ALLERGY_RE.search(message)) and not NO_ALLERGY_RE.search(tr_lower(message))
        note = (UNKNOWN_NOTE.format(words=", ".join(f'"{w}"' for w in words)) if words
                else UNCLEAR_ALLERGY_NOTE if allergy and not state.excluded else None)
        if not state.excluded or (words and not own.excluded):
            answer.text = answer.text.replace("\n" + ALLERGY_NOTE, "")
        if note:
            answer.text += "\n" + note

    def _respond(self, message: str, state: ConversationState) -> Turn:
        no_context = not (state.last_recipe_ids or state.active_recipe_id)
        a = self.analyzer.analyze(message, state)
        substitution = bool(SUBSTITUTION_RE.search(tr_lower(message)))
        leading = self._swap_dish(message, a) if a.swap else self._leading_dish(message, a.query) if substitution else None
        if a.swap and not no_context:
            self._swap_target(message, a, state, leading)
        many = len(a.query.ingredients) >= 3  # malzemelerini sayan mesajda 'bu tarif' geçse de istek malzemeyle aramadır
        if no_context and (RECIPE_REF_RE.search(tr_lower(message)) and not many
                           or ((substitution or a.swap) and not leading and not (a.swap and a.query.categories))):
            # bağlamsız 'bu tarif…' ya da ikame ('kaşar yok, beyaz peynir kullansam olur mu?'): arama yapılmaz,
            # hangi tarif olduğu sorulur ('bulunamadı' ya da ilgisiz tarif listesi verilmez)
            return Turn(Answer(CLARIFY_RECIPE, kind="clarify"), [], "clarify", a.source)
        if a.intent == "other_recipes":
            return self._other_recipes(message, a, state)
        if a.intent == "absent":
            if self.coverage is not None:
                return self._without(message, a, state)
            a.intent = "ingredients"  # kapsama dizini yoksa tarifler süzülemez: dışlamayla yeniden aranır
            a.query.ingredients = list(state.have)
        if a.intent == "followup" and a.target_recipe_id:
            # takip sorusu: yanıt yalnızca konuşulan tarifin kaynağına dayanır; önceki öneri listesi korunur
            hits = [Hit(a.target_recipe_id, 1.0)]
            ids = state.last_recipe_ids
            title = state.last_titles[ids.index(a.target_recipe_id)] \
                if a.target_recipe_id in ids and len(state.last_titles) == len(ids) else None
            # yanıt modeli yalnızca hedef tarifi görür: 'ikincisinin' yerine tarifin adı yazılır
            question = name_ordinal(message, title) if title else message
            hits = self._cards(hits, a.query, state)
            ans = self.answerer.answer(question, hits, a.intent, a.dish_name)
            ans = self._warn_excluded(ans, a.target_recipe_id, state)
            state.active_recipe_id, state.chosen = a.target_recipe_id, True
            return Turn(ans, hits, a.intent, a.source)
        if a.swap and leading and (rid := self._dish_despite_exclusion(leading, state)):
            state.last_search = (message, copy.deepcopy(a))
            hits = self._cards([Hit(rid, 1.0)], a.query, state)
            ans = self._warn_excluded(self.answerer.answer(message, hits, "followup", leading), rid, state)
            state.last_recipe_ids, state.last_titles = ans.recipe_ids, ans.titles
            state.active_recipe_id, state.chosen = rid, True
            return Turn(ans, hits, "followup", a.source)
        if (not a.query.ingredients and not a.query.categories and not state.have
                and OWN_INGREDIENTS_RE.search(tr_lower(message))):
            # 'Balık istemiyorum, elimdeki malzemelerle…': malzemeler sayılmadı -> arama yerine malzemeler sorulur
            return Turn(self.answerer.answer(message, [], "vague"), [], "vague", a.source)
        return self._search(message, a, state, leading, no_context, copy.deepcopy(a))

    def _other_recipes(self, message: str, a, state: ConversationState) -> Turn:  # noqa: ANN001 — TurnAnalysis
        """'Başka öner', 'beğenmedim', 'daha hafif': aynı istek, bu konuda gösterilenler atlanarak yeniden aranır (metin
        kodla). Kalmadıysa bunu söyler; önceki liste konuşulmaya devam edebilir."""
        before = replace(state)
        turn = self.refresh(state, "Aynı istek için başka tarifler", skip=set(state.shown))
        if turn is None or not turn.answer.recipe_ids:
            state.last_recipe_ids, state.last_titles = before.last_recipe_ids, before.last_titles
            state.active_recipe_id, state.chosen = before.active_recipe_id, before.chosen
            return Turn(Answer("Bu istek için gösterebileceğim başka tarif kalmadı; bulduklarımın hepsini gösterdim. Yeni bir "
                               "malzeme, tür ya da yemek adı yazarsan yeniden ararım.", kind="not_found"), [], a.intent, a.source)
        if a.lighter:
            turn.answer.text += "\n" + NO_CALORIE_NOTE
        return Turn(turn.answer, turn.hits, a.intent, a.source)

    def _without(self, message: str, a, state: ConversationState) -> Turn:  # noqa: ANN001 — TurnAnalysis
        """Öneriler varken 'X yok': X içeren tarifler elenir, kalanlar aynı sırayla sürer (arama yok, metin kodla).
        Hiçbiri kalmıyorsa aynı istek X'siz yeniden aranır. Seçilmiş tarif X içeriyorsa ya da arama da boşsa yanıt o
        tarif için ikame yanıtıdır."""
        titles = dict(zip(state.last_recipe_ids, state.last_titles))
        ids = [a.target_recipe_id] if a.target_recipe_id else state.last_recipe_ids
        kept = [i for i in ids if not self.coverage.contains(i, state.excluded)]
        what = a.absent
        if a.target_recipe_id is None and (a.refill or not kept):
            before = replace(state)
            lead = (f"Aynı istek için {what} olmadan bulduklarım" if a.refill else
                    f"Önceki önerilerin hepsinde {what} geçiyordu; {what} olmadan şunları buldum")
            turn = self.refresh(state, lead, message)
            if turn is not None and turn.answer.recipe_ids:
                return Turn(turn.answer, turn.hits, "absent", a.source)
            state.last_recipe_ids, state.last_titles = before.last_recipe_ids, before.last_titles
            state.active_recipe_id = before.active_recipe_id
            if a.refill and not kept:  # süzgeç isteği: dışlanan malzemeli tarif yine gösterilmez
                ans = Answer(f"Bu istek için {what} içermeyen bir tarif bulamadım. Süzgeç şeritte duruyor; oradan "
                             "kaldırabilir ya da başka bir yemek yazabilirsin.", kind="not_found")
                return Turn(ans, [], "absent", a.source)
        hits = [Hit(i, 1.0) for i in kept or [a.target_recipe_id or state.active_recipe_id or ids[0]]]
        hits = self._cards(hits, a.query, state)
        if not kept:
            rid = hits[0].recipe_id
            ans = self.answerer.answer(message, hits, "followup")
            state.active_recipe_id, state.chosen = rid, True
            if len(ids) > 1:
                ans.text = f"Önerdiğim tariflerin hepsinde {what} geçiyor; bu istek için {what} olmadan başka tarif de bulamadım.\n\n{ans.text}"
            return Turn(ans, hits, "followup", a.source)
        if len(kept) == len(ids):
            text = (f"{'Bu tarifte' if len(ids) == 1 else 'Önerdiğim tariflerde'} zaten {what} yok; "
                    "liste değişmedi")
        else:
            text = (f"Listeden çıkardım ({what} geçiyor): {', '.join(titles.get(i, i) for i in ids if i not in kept)}.\n\n"
                    f"Şu {'tarifte' if len(kept) == 1 else 'tariflerde'} {what} yok")
        ans = self.answerer.listing(text, hits, question=message)
        if a.target_recipe_id is None:
            state.last_recipe_ids, state.last_titles = ans.recipe_ids, ans.titles
            state.active_recipe_id = ans.recipe_ids[0]
        return Turn(ans, hits, "absent", a.source)

    def refresh(self, state: ConversationState, lead: str | None = None, question: str = "",
                skip: set[str] = frozenset()) -> Turn | None:
        """Şeritten malzeme/dışlama çıkarılınca son aramayı güncel durumla yineler (mesaj yeniden ayrıştırılmaz,
        böylece çıkarılan dışlama geri eklenmez). `lead` verilirse yanıt metni LLM'siz, bu cümleyle yazılır; `skip`teki tarifler gösterilmez. Önceki arama yoksa None."""
        if state.last_search is None:
            return None
        message, a = state.last_search[0], copy.deepcopy(state.last_search[1])
        a.query.excluded = list(state.excluded)
        a.query.ingredients = (list(state.have) if a.intent == "ingredients"
                               else [c for c in a.query.ingredients if c in state.have or c in a.wanted])
        substitution = bool(SUBSTITUTION_RE.search(tr_lower(message)))
        leading = self._swap_dish(message, a) if a.swap else self._leading_dish(message, a.query) if substitution else None
        return self._search(message, a, state, leading, False, None, lead, question, skip)

    def _search(self, message: str, a, state: ConversationState, leading: str | None,  # noqa: ANN001
                no_context: bool, original, lead: str | None = None, question: str = "",
                skip: set[str] = frozenset()) -> Turn:  # noqa: ANN001 — TurnAnalysis
        """Analizi yapılmış turun araması ve yanıtı (yemek adı, başlık önceliği, yeniden arama). `original`:
        değişmemiş analiz; arama yapılırsa şerit için saklanır (yinelemede None, saklı olan korunur)."""
        dish = self._dish_name(message) if a.intent in ("ingredients", "recipe", "category") else None
        dish = dish or leading  # ikame sorusunun başındaki yemek ('Brownie yaparken … yerine …') o yemeği öne alır
        dish_request, listed = dish is not None, a.intent == "ingredients"
        if dish and a.dish_name and self.titles is not None and not self.titles.has_dish(a.dish_name):
            # LLM adı veride olmayan bir ada çevirdi ('kızartmasız karnıyarık'): mesajdaki doğrulanmış ad kullanılır
            a.dish_name = a.query.dish_name = dish
        if dish_request:
            a.intent = "recipe"  # 'Fırında patatesli tavuk yapmak istiyorum': aktif tarif başlığı en iyi eşleşen olur
        q = a.query
        if a.intent == "other" and not (q.ingredients or q.categories or q.excluded or a.dish_name):
            # tarif dışı soru (hava durumu, döviz): arama yapılmaz, ilgisiz tarif kartı gösterilmez
            return Turn(Answer(OUT_OF_SCOPE, kind="not_found"), [], "other", a.source)
        if a.intent == "vague" and (no_context or not (q.ingredients or q.categories or a.dish_name)):
            # analiz (kural ya da LLM) belirsiz dedi: sonuç olsa da tarif önerilmez, ne istediği sorulur. Önceki tarif
            # konuşulmuş olsa da tur kendi başına belirsizse ('Akşama ne yesem?') önceki mesajla birleşik metinle aranmaz
            return Turn(self.answerer.answer(message, [], "vague"), [], "vague", a.source)
        if original is not None:
            previous = state.last_search[1] if state.last_search else None
            if not (previous and a.intent == previous.intent == "ingredients" and previous.query.ingredients
                    and set(previous.query.ingredients) <= set(q.ingredients)):
                state.shown = []  # yeni konu; listeye malzeme eklemek aynı konudur
            state.last_search = (message, original)
        hits = self.retriever.search(a.query, self.k + len(skip))
        if skip:  # 'başka öner': eldeki malzemelerden hiçbirini kullanmayan tarif seçenek sayılmaz
            hits = [h for h in hits if h.recipe_id not in skip and (h.matched or not q.ingredients)]
        # yeniden arama: yöntem/grup sözcüğü ya da veride olmayan yemek adındaki bilinen malzeme ('makarna sosu');
        # adın bir sözcüğü veride hiç geçmiyorsa (ramen) yapılmaz, ret korunur
        unknown_dish = bool(a.dish_name) and (self.vocabulary is None
                                              or bool(self.vocabulary.unknown_terms(a.dish_name.split())))
        relaxed = self.relax(a.query) if not hits and self.relax and not unknown_dish else None
        if relaxed is not None:
            hits = self.retriever.search(relaxed, self.k)
            a.dish_name = None  # yeniden aramanın sonuçları sorulan yemek adı değil, ana malzemeye göre
        shown = hits[: a.query.count] if a.query.count else hits  # '3 çorba' -> yanıtta en fazla 3 tarif
        if not hits and not dish_request and self._is_vague(a):
            a.intent = "vague"  # 'Akşama farklı bir şeyler…': 'bulunamadı' yerine ne istediği sorulur
        if dish_request:  # yemek adıyla başlık araması: malzeme ya da niteleyici sözcükler başlık eşleşmesini ezmez
            dq = replace(a.query, keywords=dish.split(), categories=[])
            # malzeme cümlesindeki yemek isteği en iyi başlığı alır; diğerlerinde yalnızca güçlü başlık öne geçer
            shown = self._best_title_first(dq, shown, state) if listed else self._title_first(dq, shown, state, True)
        elif a.intent == "recipe":
            shown = self._title_first(a.query, shown, state)
        if a.intent == "recipe":
            shown = self._full_name_first(dish or a.dish_name, shown, state)
        named = named_recipe(message, state)  # önceki önerilerden birinin adını yazdı: o tarif seçilmiştir
        if named and not a.query.categories and not (self.coverage and self.coverage.contains(named, state.excluded)):
            shown = [next((h for h in shown if h.recipe_id == named), Hit(named, 1.0)),
                     *(h for h in shown if h.recipe_id != named)]
        else:
            named = None
        shown = self._cards([h for h in shown if h.recipe_id not in skip], a.query, state)
        if lead:  # sorulan yemek bir başlıkta geçmiyorsa sonuç o istek için sayılmaz
            ans = self.answerer.listing(lead, shown, a.dish_name or dish, question) or Answer("", kind="not_found")
        else:
            ans = self.answerer.answer(message, shown, a.intent, a.dish_name)
        state.last_recipe_ids, state.last_titles = ans.recipe_ids, ans.titles
        state.active_recipe_id = ans.recipe_ids[0] if ans.recipe_ids else None
        state.chosen = named is not None
        state.shown += [r for r in ans.recipe_ids if r not in state.shown]
        # sonuç listesi yanıtın sırasını izler: başlıkla eklenen ya da öne alınan tarif ölçümde de ilk sıradadır
        ids = {h.recipe_id for h in shown}
        return Turn(ans, shown + [h for h in hits if h.recipe_id not in ids], a.intent, a.source)

    def _swap_dish(self, message: str, a) -> str | None:  # noqa: ANN001 — TurnAnalysis
        """İkame sorusunda adı geçen yemek ('Menemen yaparken biber yerine…', 'Makarnada krema yoksa…'): LLM'in verdiği
        ad, 'X'te / X yaparken' kalıbı, sonra mesajın malzeme olmayan sözcükleri; bir başlıkta geçmeli."""
        if self.titles is None:
            return None
        text = tr_lower(message)
        asked = [fold(w)[:5] for c in a.swap for w in c.split()]
        known = asked + [fold(c)[:5] for c in a.query.ingredients + a.query.excluded]
        words = re.findall(r"[a-zçğıöşüâîû]+", text)
        placed = [(before, x or y) for before, x, y in SWAP_PLACE_RE.findall(text)]
        pairs = [f"{before} {w}" for before, w in placed if before and not is_stop(before) and fold(before)[:5] not in asked]
        found = [w for _, w in placed if fold(w)[:5] not in asked] + [w for w in words if fold(w)[:5] not in known]
        found = [w for w in found if len(w) >= 4 and not is_stop(w) and not is_category_word(w) and is_noun_like(w)]
        return next((d for d in ([a.dish_name] if a.dish_name else []) + pairs + found if self.titles.has_dish(d)), None)

    @staticmethod
    def _swap_target(message: str, a, state: ConversationState, dish: str | None) -> None:  # noqa: ANN001
        """Öneriler varken ikame sorusu: başka bir yemek adı yoksa konuşulan tarif hakkındadır (iki modda aynı)."""
        target = a.target_recipe_id or followup_target(message, state)
        title = dict(zip(state.last_recipe_ids, state.last_titles)).get(target, "")
        heads = tuple(fold(t)[:5] for t in title.split() if len(t) >= 3)
        about = bool(heads) and any(fold(w).startswith(heads)  # LLM adı önceki turdan taşıyabilir
                                   for w in message.split() + (dish or "").split())
        if about or not (dish or a.query.categories):
            a.intent, a.target_recipe_id = "followup", target
        elif a.intent == "followup":
            a.intent, a.target_recipe_id = "recipe", None

    def _dish_despite_exclusion(self, dish: str, state: ConversationState) -> str | None:
        """Adı geçen yemeğin bütün tarifleri dışlanan malzemeli mi: öyleyse 'bulunamadı' denmesin diye en uygunu."""
        pick = getattr(self.titles, "dish_recipe", None)
        if pick is None or not state.excluded or pick(dish, state.excluded):
            return None
        return pick(dish, [])

    def _warn_excluded(self, ans: Answer, recipe_id: str, state: ConversationState) -> Answer:
        """Açıklanan tarif dışlanan malzeme içeriyorsa yanıtın başına kodla uyarı."""
        found = [c for c in state.excluded if self.coverage and self.coverage.contains(recipe_id, [c])]
        if found:
            ans.text = (f"Dikkat: bu tarifin aslında istemediğin malzeme var ({', '.join(found)}); "
                        f"olduğu gibi uygulama.\n\n{ans.text}")
        return ans

    def _leading_dish(self, message: str, query: ParsedQuery) -> str | None:
        """İkame sorusunun başındaki yemek adı ('Kısırın içine nar ekşisi koymak istemiyorum…' -> 'kısırın'): ilk durak
        olmayan sözcük bir malzeme değilse ve bir başlıkta geçiyorsa. Varsa 'hangi tarif?' sorulmaz, o yemek aranır."""
        if self.titles is None:
            return None
        first = next((w for w in re.findall(r"[a-zçğıöşüâîû]+", tr_lower(message)) if len(w) >= 4 and not is_stop(w)),
                     None)
        if first is None or any(fold(first)[:5] == fold(c)[:5] for c in query.ingredients + query.excluded):
            return None
        return first if self.titles.has_dish(first) else None

    def _dish_name(self, message: str) -> str | None:
        """Belirli yemek isteğindeki yemek adı: 'X yapmak istiyorum / nasıl yapılır / tarifi / yapacağım' kalıbı,
        eldeki malzeme bildirimi ('var', 'elimde') yok. Önce X'in tamamı, sonra '-sız' niteleyici ve kategori sözcüğü
        olmayan sözcükleri soldan sağa bir başlıkta güçlü eşleşiyor mu (`has_dish`) denenir: 'fırınsız cheesecake'
        -> 'cheesecake', 'mantı hamuru' -> 'mantı'. Yalnızca kategori sözcüğü ('bir çorba') ya da eşleşme yoksa None."""
        text = tr_lower(message).strip()
        added = HAVE_THEN_DISH_RE.search(text)
        if added and self.titles is not None and self.titles.has_dish(added.group("dish")) \
                and not any(is_stop(w) for w in added.group("dish").split()) \
                and not all(is_category_word(w) for w in added.group("dish").split()):  # 'çorba yapmak istiyorum': tür
            return added.group("dish")
        m = DISH_REQUEST_RE.search(text) or CUISINE_RE.search(text)
        if self.titles is None or not m or HAVE_RE.search(text):
            return None
        # 'X mutfağından Y tarifi': ad Y'dir, mutfak adı X değil (Y veride yoksa ret korunur)
        phrase = m.group("dish").split("mutfağından")[-1].strip(" ,.!?")
        if not phrase:
            return None
        words = [w for w in phrase.split() if len(w) >= 4 and not MODIFIER_RE.search(w) and not is_category_word(w)]
        if not words:
            return None
        if self.titles.has_dish(phrase):
            return phrase
        # tek sözcüğe düşmek için öbeğin diğer sözcükleri veride geçmeli: 'japon ramen' -> 'japon' olmaz (ret korunur)
        if self.vocabulary is None or self.vocabulary.unknown_terms([w for w in phrase.split() if len(w) >= 3]):
            return None
        # önce sondaki öbekler (Türkçede yemek adı sonda: 'bana geleneksel bir özbek pilavı' -> 'özbek pilavı'), sonra
        # tek sözcükler sağdan sola; son sözcük iyelikliyse ('mantı hamuru') tamlamanın başı odur, en sona kalır.
        # Öbekte kategori sözcüğü varsa ('nohutla farklı bir çorba') tek sözcüğe düşülmez: kategori isteğidir.
        parts = phrase.split()
        tails = [" ".join(parts[i:]) for i in range(1, len(parts) - 1)]
        order = list(reversed(words))
        if len(order) > 1 and order[0] == parts[-1] and POSSESSIVE_RE.search(order[0]):
            order = order[1:] + order[:1]
        if any(is_category_word(w) for w in parts):
            order = []
        return next((c for c in tails + order if self.titles.has_dish(c)), None)

    def _is_vague(self, a) -> bool:  # noqa: ANN001 — TurnAnalysis
        """Boş sonuçlu tur belirsiz mi: yemek adı, malzeme, kategori yok ve veride hiç geçmeyen (yemek adı olabilecek)
        bir sözcük de yok. 'Ramen tarifi' gibi bilinmeyen adlar 'bulunamadı' almaya devam eder."""
        q = a.query
        if a.intent not in ("recipe", "other", "vague") or a.dish_name or q.ingredients or q.categories:
            return False
        return self.vocabulary is None or not self.vocabulary.unknown_terms(q.free_words)

    def _title_first(self, query: ParsedQuery, hits: list[Hit], state: ConversationState,
                     named: bool = False) -> list[Hit]:
        """Belirli yemek sorusunda başlığı en iyi eşleşen tarifi başa alır: yanıtın ve takip sorularının (aktif tarif)
        dayanağı o olur ('Fırında patatesli tavuk' -> 'Fırında Patatesli Tavuk İncik', et yemeği değil). Güçlü başlık
        eşleşmesi (≥ STRONG_TITLE) getirici sonuçlarında yoksa da başa eklenir; getirici reddettiyse (boş) eklenmez,
        ama yemek adı bir başlıkta doğrulandıysa (`named`, `has_dish`) sonuç boşken en iyi başlık eklenir ('mantı' tek
        sözcüğü çok sözcüklü başlıklarla trigram benzerliğinde zayıf kalır)."""
        if self.titles is None or not (hits or named):
            return hits
        titles = self.titles.search(replace(query, categories=[]), 10)  # kategori (LLM: tavuk -> Et) adı süzmez
        ids = {h.recipe_id for h in hits}
        best = next((t.recipe_id for t in titles if t.recipe_id in ids), None)
        if named and best is None:
            # doğrulanmış ad ve sonuçların hiçbiri o yemek değil: adın geçtiği başlıklardan en benzeyeni öne
            # (sahte dizinlerde dish_recipe yoksa başlık aramasının ilki)
            pick = getattr(self.titles, "dish_recipe", None)
            rid = pick(" ".join(query.keywords), query.excluded) if pick else (titles[0].recipe_id if titles else None)
            if rid and rid not in ids:
                return [Hit(rid, 1.0)] + hits
        if titles and titles[0].recipe_id not in ids and titles[0].score >= STRONG_TITLE:
            rid = titles[0].recipe_id
            return [Hit(rid, 1.0)] + hits
        return sorted(hits, key=lambda h: h.recipe_id != best) if best else hits

    def _full_name_first(self, dish: str | None, hits: list[Hit], state: ConversationState) -> list[Hit]:
        """Çok sözcüklü yemek adında ('kremalı mantarlı makarna') ilk tarifin adında bütün sözcükler yoksa ve hepsini
        taşıyan bir başlık varsa o öne geçer; diğerlerinin sırası değişmez."""
        pick = getattr(self.titles, "dish_recipe", None)
        if pick is None or not hits or not dish or len([w for w in dish.split() if len(w) >= 3]) < 2:
            return hits
        rid = pick(dish, state.excluded)
        if rid is None or rid == hits[0].recipe_id:
            return hits
        titles = {c.recipe_id: c.title for c in self.answerer.repo.cards([hits[0].recipe_id, rid])}
        if names_dish(titles.get(hits[0].recipe_id, ""), dish) or not names_dish(titles.get(rid, ""), dish):
            return hits
        return [next((h for h in hits if h.recipe_id == rid), Hit(rid, 1.0)), *(h for h in hits if h.recipe_id != rid)]

    def _best_title_first(self, query: ParsedQuery, hits: list[Hit], state: ConversationState) -> list[Hit]:
        """Belirli yemek isteğinde başlığı en iyi eşleşen tarif, malzeme aramasının sonuçlarında olmasa da başa gelir."""
        best = self.titles.search(query, 1) if self.titles is not None else []
        if not best:
            return hits
        rid = best[0].recipe_id
        return [Hit(rid, 1.0)] + [h for h in hits if h.recipe_id != rid]

    def _cards(self, hits: list[Hit], query: ParsedQuery, state: ConversationState) -> list[Hit]:
        """Kart bilgisinin tek kaynağı: elinde var, eksik ve evde var sayılanlar aramanın o turdaki sorgusundan değil,
        şeritte görünen birikmiş listeden (`state.have`) hesaplanır; sıra ve skor değişmez. Evde var sayılanlara
        kullanıcının 'var', 'yok' ya da 'istemiyorum' dedikleri girmez."""
        if self.coverage is None:
            return hits
        known = {*query.removed, *state.have, *state.excluded}
        out = []
        for h in hits:
            missing = self._missing(h.recipe_id, state)
            matched = self.coverage.owned(h.recipe_id, set(state.have)) if missing is not None else []
            out.append(replace(h, missing=missing, matched=matched,
                               untyped=[m for m in matched if m in GENERIC_OF and m not in state.have],
                               assumed=self.coverage.assumed(h.recipe_id, known) if missing is not None else []))
        return out

    def _missing(self, recipe_id: str, state: ConversationState) -> list[str] | None:
        """Kullanıcının malzemeleri biliniyorsa aktif tarifin eksikleri (kapsama dizininden), yoksa None."""
        if self.coverage is None or not state.have:
            return None
        cov = self.coverage.coverage(ParsedQuery(text="", ingredients=list(state.have)), recipe_id)
        return cov[2] if cov else None


def build_assistant(conn: psycopg.Connection, analyzer: QueryAnalyzer, answerer: GroundedAnswerer) -> RecipeAssistant:
    """Kompozisyon kökü: hibrit getirici ve aynı yapısal eşleştiriciyi kapsama dizini olarak verir."""
    hybrid = build_hybrid(conn)
    parser = getattr(analyzer, "parser", None)  # kural/LLM analizcilerinin ortak sözlük ayrıştırıcısı
    return RecipeAssistant(analyzer, hybrid, answerer, coverage=hybrid.structured, titles=hybrid.title,
                           vocabulary=hybrid.keyword, relax=parser.relax if parser else None)


def _semantic(conn: psycopg.Connection) -> Retriever:
    """bge-m3 ile anlamsal getirici (GPU varsa); içe aktarmalar yalnızca anlam araması açıkken yapılır."""
    from recipe_assistant.embedding import SentenceTransformerEmbedder
    from recipe_assistant.retrieval.semantic import SemanticRetriever

    return SemanticRetriever(conn, SentenceTransformerEmbedder(config.embedding_model()))


def build_hybrid(conn: psycopg.Connection, semantic: bool | None = None) -> HybridRetriever:
    """Ayar bölümünde seçilmiş ağırlık/eşikle hibrit getirici. `semantic`: anlam araması (None: SEMANTIC_SEARCH ayarı)."""
    from recipe_assistant.retrieval.hybrid import Weights
    from recipe_assistant.retrieval.keyword import KeywordRetriever
    from recipe_assistant.retrieval.structured import StructuredMatcher
    from recipe_assistant.retrieval.title import TitleMatcher

    return HybridRetriever(StructuredMatcher(conn), KeywordRetriever(conn),
                           _semantic(conn) if (config.semantic_search() if semantic is None else semantic) else NoRetriever(),
                           TitleMatcher(conn), Weights(**config.HYBRID_WEIGHTS), "weighted", config.HYBRID_THRESHOLD)
