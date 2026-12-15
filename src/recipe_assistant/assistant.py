"""Asistan: soru analizi -> hibrit getirme -> kaynağa dayalı yanıt. Bileşenler dışarıdan verilir."""
from __future__ import annotations

import re
from dataclasses import dataclass

import psycopg

from recipe_assistant import config
from recipe_assistant.llm.analysis import ConversationState, QueryAnalyzer
from recipe_assistant.ingest.ingredients import tr_lower
from recipe_assistant.llm.answer import Answer, GroundedAnswerer
from recipe_assistant.retrieval.base import CoverageIndex, Hit, Retriever, TitleIndex, Vocabulary
from recipe_assistant.retrieval.hybrid import HybridRetriever
from recipe_assistant.retrieval.query_parser import ParsedQuery


# Önceki bir tarife işaret: 'bu tarif', 'bu yemeği', 'bunu', 'onun'...
RECIPE_REF_RE = re.compile(r"\b(?:bu|şu|o)\s+(?:tarif|yemeğ|yemek)|\b(?:bunu|onu|bunun|onun|bunda|onda)\b")
# Belirli yemek isteği: 'X yapmak istiyorum', 'X nasıl yapılır', 'X tarifi' (X = yemek adı adayı)
DISH_REQUEST_RE = re.compile(r"^(?P<dish>.+?)\s+(?:yapmak\s+istiyorum|nasıl\s+yapılır|tarifi)\b")
HAVE_RE = re.compile(r"\b(?:var|elimde|evde)\b")  # eldeki malzemeleri sayan cümle: malzeme sorusu kalır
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
                 vocabulary: Vocabulary | None = None) -> None:
        self.analyzer, self.retriever, self.answerer, self.k = analyzer, retriever, answerer, k
        self.coverage = coverage  # takip sorusunda aktif tarifin eksikleri için (yoksa eksik gösterilmez)
        self.titles = titles  # yemek adı sorulduğunda aktif tarif = başlığı en iyi eşleşen
        self.vocabulary = vocabulary  # boş sonuçta: veride olmayan sözcük yoksa istek belirsizdir (netleştirme)

    def respond(self, message: str, state: ConversationState) -> Turn:
        """Mesajı yanıtlar; `state` güncellenir."""
        no_context = not (state.last_recipe_ids or state.active_recipe_id)
        a = self.analyzer.analyze(message, state)
        if no_context and RECIPE_REF_RE.search(tr_lower(message)):
            # bağlamsız 'bu tarif…': arama yapılmaz, hangi tarif olduğu sorulur ('bulunamadı' denmez)
            return Turn(Answer(CLARIFY_RECIPE, kind="clarify"), [], "clarify", a.source)
        if a.intent == "followup" and a.target_recipe_id:
            # takip sorusu: yanıt yalnızca konuşulan tarifin kaynağına dayanır; önceki öneri listesi korunur
            hits = [Hit(a.target_recipe_id, 1.0, self._missing(a.target_recipe_id, state))]
            ans = self.answerer.answer(message, hits, a.intent, a.dish_name)
            state.active_recipe_id = a.target_recipe_id
            return Turn(ans, hits, a.intent, a.source)
        dish_request = a.intent == "ingredients" and self._is_dish_request(message)
        if dish_request:
            a.intent = "recipe"  # 'Fırında patatesli tavuk yapmak istiyorum': aktif tarif başlığı en iyi eşleşen olur
        hits = self.retriever.search(a.query, self.k)
        shown = hits[: a.query.count] if a.query.count else hits  # '3 çorba' -> yanıtta en fazla 3 tarif
        if not hits and self._is_vague(a):
            a.intent = "vague"  # 'Akşama farklı bir şeyler…': 'bulunamadı' yerine ne istediği sorulur
        if dish_request:
            shown = self._best_title_first(a.query, shown, state)
        elif a.intent == "recipe":
            shown = self._title_first(a.query, shown)
        ans = self.answerer.answer(message, shown, a.intent, a.dish_name)
        state.last_recipe_ids, state.last_titles = ans.recipe_ids, ans.titles
        state.active_recipe_id = ans.recipe_ids[0] if ans.recipe_ids else None
        return Turn(ans, hits, a.intent, a.source)

    def _is_dish_request(self, message: str) -> bool:
        """Malzeme sayılan cümle aslında belirli yemek isteği mi: 'X yapmak istiyorum / nasıl yapılır / tarifi'
        kalıbı, eldeki malzeme bildirimi ('var', 'elimde') yok ve X bir başlıkta güçlü eşleşiyor (`has_dish`)."""
        text = tr_lower(message).strip()
        m = DISH_REQUEST_RE.search(text)
        if self.titles is None or not m or HAVE_RE.search(text):
            return False
        return self.titles.has_dish(m.group("dish").strip(" ,.!?"))

    def _is_vague(self, a) -> bool:  # noqa: ANN001 — TurnAnalysis
        """Boş sonuçlu tur belirsiz mi: yemek adı, malzeme, kategori yok ve veride hiç geçmeyen (yemek adı olabilecek)
        bir sözcük de yok. 'Ramen tarifi' gibi bilinmeyen adlar 'bulunamadı' almaya devam eder."""
        q = a.query
        if a.intent not in ("recipe", "other", "vague") or a.dish_name or q.ingredients or q.categories:
            return False
        return self.vocabulary is None or not self.vocabulary.unknown_terms(q.free_words)

    def _title_first(self, query: ParsedQuery, hits: list[Hit]) -> list[Hit]:
        """Belirli yemek sorusunda başlığı en iyi eşleşen tarifi başa alır: yanıtın ve takip sorularının (aktif tarif)
        dayanağı o olur ('Fırında patatesli tavuk' -> 'Fırında Patatesli Tavuk But Yemeği', et yemeği değil)."""
        if self.titles is None or not hits:
            return hits
        ids = {h.recipe_id for h in hits}
        best = next((t.recipe_id for t in self.titles.search(query, 10) if t.recipe_id in ids), None)
        return sorted(hits, key=lambda h: h.recipe_id != best) if best else hits

    def _best_title_first(self, query: ParsedQuery, hits: list[Hit], state: ConversationState) -> list[Hit]:
        """Belirli yemek isteğinde başlığı en iyi eşleşen tarif, malzeme aramasının sonuçlarında olmasa da başa gelir."""
        best = self.titles.search(query, 1) if self.titles is not None else []
        if not best:
            return hits
        rid = best[0].recipe_id
        return [Hit(rid, 1.0, self._missing(rid, state))] + [h for h in hits if h.recipe_id != rid]

    def _missing(self, recipe_id: str, state: ConversationState) -> list[str] | None:
        """Kullanıcının malzemeleri biliniyorsa aktif tarifin eksikleri (kapsama dizininden), yoksa None."""
        if self.coverage is None or not state.have:
            return None
        cov = self.coverage.coverage(ParsedQuery(text="", ingredients=list(state.have)), recipe_id)
        return cov[2] if cov else None


def build_assistant(conn: psycopg.Connection, analyzer: QueryAnalyzer, answerer: GroundedAnswerer) -> RecipeAssistant:
    """Kompozisyon kökü: hibrit getirici ve aynı yapısal eşleştiriciyi kapsama dizini olarak verir."""
    hybrid = build_hybrid(conn)
    return RecipeAssistant(analyzer, hybrid, answerer, coverage=hybrid.structured, titles=hybrid.title,
                           vocabulary=hybrid.keyword)


def build_hybrid(conn: psycopg.Connection) -> HybridRetriever:
    """Ayar bölümünde seçilmiş ağırlık/eşikle hibrit getirici (bge-m3 GPU varsa)."""
    from recipe_assistant.embedding import SentenceTransformerEmbedder
    from recipe_assistant.retrieval.hybrid import Weights
    from recipe_assistant.retrieval.keyword import KeywordRetriever
    from recipe_assistant.retrieval.semantic import SemanticRetriever
    from recipe_assistant.retrieval.structured import StructuredMatcher
    from recipe_assistant.retrieval.title import TitleMatcher

    return HybridRetriever(StructuredMatcher(conn), KeywordRetriever(conn),
                           SemanticRetriever(conn, SentenceTransformerEmbedder(config.embedding_model())),
                           TitleMatcher(conn), Weights(**config.HYBRID_WEIGHTS), "weighted", config.HYBRID_THRESHOLD)
