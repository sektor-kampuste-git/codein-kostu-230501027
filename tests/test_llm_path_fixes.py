"""LLM'li hat düzeltmeleri (havuz geliştirme yarısı hata türleri; örnekler havuz sorularından farklı)."""
import json

import pytest

from recipe_assistant.assistant import RecipeAssistant
from recipe_assistant.config import LLM_ANALYSIS_MAX_TOKENS
from recipe_assistant.db.recipes import RecipeCard
from recipe_assistant.ingest.canonical import Dictionary
from recipe_assistant.llm import FakeLLMClient, LLMResponse
from recipe_assistant.llm.analysis import ConversationState, LLMAnalyzer
from recipe_assistant.llm.answer import GroundedAnswerer
from recipe_assistant.retrieval.base import Hit
from recipe_assistant.retrieval.query_parser import QueryParser

PARSER = QueryParser(Dictionary.load())


class Repo:
    def cards(self, ids):
        return [RecipeCard(i, i, "x", "y") for i in ids]


def analysis(**kw):
    base = {"standalone_query": "soru", "intent": "recipe", "ingredients": [], "excluded": [], "removed": [],
            "dish_name": None, "categories": [], "count": None}
    return json.dumps(base | kw, ensure_ascii=False)


@pytest.mark.parametrize("message, kw, wanted", [
    ("Acı yemiyorum, tavuklu bir yemek öner", {"intent": "category", "excluded": ["acı"], "categories": ["Et"]}, ["tavuk"]),
    ("tavuklu bir yemek öner", {"intent": "category", "ingredients": ["tavuk"]}, []),  # LLM zaten yazdı
    ("tavuklu pilav tarifi", {"dish_name": "tavuklu pilav"}, []),  # yemek adında var
    ("tavuklu bir yemek öner", {"intent": "category", "excluded": ["tavuk"]}, []),  # LLM dışladı
    ("Menemen yaparken biber yerine ne kullanabilirim?", {"dish_name": "menemen"}, []),  # ikame konusu
    ("zeytinyağlı bir yemek öner", {"intent": "category"}, []),  # temel malzeme
    ("tavuklu bir yemek öner", {"intent": "vague"}, [])])
def test_ingredient_missed_by_llm_is_searched_but_not_owned(message, kw, wanted):
    s = ConversationState()
    a = LLMAnalyzer(FakeLLMClient([analysis(**kw)]), PARSER).analyze(message, s)
    assert a.wanted == wanted and not set(wanted) & set(s.have)
    if wanted:
        assert a.query.ingredients == wanted and a.query.categories == [] and "acı malzeme" in a.query.excluded


def bot(reply, ret, **kw):
    return RecipeAssistant(LLMAnalyzer(FakeLLMClient([reply]), PARSER), ret, GroundedAnswerer(None, Repo()), **kw)


class Known:
    def unknown_terms(self, words):
        return [w for w in words if w.lower() in ("ramen", "pho")]

    def search(self, q, k):
        return []


def test_title_injected_dish_is_in_turn_hits():
    """Yemek adıyla başa eklenen tarif ölçülen sonuç listesinde (Turn.hits) de ilk sırada."""
    class Titles:
        def has_dish(self, name):
            return name == "baklava"

        def search(self, q, k):
            return [Hit("baklava-1", 0.5)]

    class Ret:
        def search(self, q, k):
            return []

    t = bot(analysis(standalone_query="baklava tarifi"), Ret(), titles=Titles(), vocabulary=Known()) \
        .respond("baklava tarifi verir misin", ConversationState())
    assert [h.recipe_id for h in t.hits][:1] == ["baklava-1"] == t.answer.recipe_ids[:1]


@pytest.mark.parametrize("dish, found", [("tavuk sosu", True), ("tavuklu ramen", False)])
def test_unknown_dish_name_with_known_ingredient_retries_with_ingredient(dish, found):
    class Ret:
        def search(self, q, k):
            return [Hit("tavuk-1", 1.0)] if "tavuk" in q.ingredients and not q.dish_name else []

    t = bot(analysis(standalone_query=dish, dish_name=dish), Ret(), vocabulary=Known(), relax=PARSER.relax) \
        .respond(f"hızlı bir {dish}", ConversationState())
    assert bool(t.answer.recipe_ids) is found, t.answer.kind


def test_diet_category_soft_in_llm_categories():
    a = LLMAnalyzer(FakeLLMClient([analysis(intent="category", categories=["Zayıflama", "Tatlı"])]), PARSER)
    assert a.analyze("hafif bir tatlı", ConversationState()).query.categories == ["Tatlı"]


def test_category_from_original_message_kept_when_llm_rewrites():
    a = LLMAnalyzer(FakeLLMClient([analysis(standalone_query="misafirler için meze önerisi", intent="category")]),
                    PARSER)
    q = a.analyze("Misafirlere atıştırmalık ne yapabilirim?", ConversationState()).query
    assert "Hamur-İşi" in q.categories


@pytest.mark.parametrize("message, clarify", [
    ("Bugün ne yesek ya?", True),  # kural ayrıştırıcı belirsiz buluyor: LLM 'category' dese de netleştirme
    ("Bugün tavuklu bir şey yesek", False),
])
def test_rule_vague_forces_clarify_in_llm_path(message, clarify):
    class Ret:
        def search(self, q, k):
            return [Hit("tavuk-1", 1.0)]

    t = bot(analysis(intent="category", categories=["Ana-Yemek"]), Ret()).respond(message, ConversationState())
    assert (t.answer.kind == "clarify") is clarify, (t.intent, t.answer.kind)


def test_message_dish_name_overrides_unverified_llm_dish_name():
    """LLM yemek adını veride olmayan bir ada çevirirse ('kızartmasız karnıyarık'), kullanıcının mesajındaki ve
    başlıkta doğrulanan ad kullanılır."""
    class Titles:
        def has_dish(self, name):
            return name == "karnıyarık"

        def search(self, q, k):
            return [Hit("karniyarik-1", 0.9)] if "karnıyarık" in " ".join(q.keywords).lower() else []

    class Ret:
        def __init__(self):
            self.dish = []

        def search(self, q, k):
            self.dish.append(q.dish_name)
            return [Hit("kabak-1", 1.0)]

    r = Ret()
    t = bot(analysis(standalone_query="kızartmasız karnıyarık tarifi", dish_name="kızartmasız karnıyarık"), r,
            titles=Titles(), vocabulary=Known()).respond("karnıyarık tarifi verir misin ama kızartmadan", ConversationState())
    assert r.dish == ["karnıyarık"] and t.answer.recipe_ids[0] == "karniyarik-1", (r.dish, t.answer.recipe_ids)


def test_diet_note_covers_keto_and_omega():
    from recipe_assistant.llm.answer import GroundedAnswerer as G
    for q in ("Keto kahvaltı önerir misin?", "Omega-3 açısından zengin yemek"):
        assert "Diyet uygunluğu veride işaretli değil" in G(None, Repo()).answer(q, [Hit("x", 1.0)], "category").text


def test_verified_dish_goes_first_when_no_result_matches_it():
    """Mesajdaki ad başlıkta doğrulandıysa ve sonuçların hiçbiri o yemek değilse, başlık eşleşmesi zayıf da olsa öne geçer."""
    class Titles:
        def has_dish(self, name):
            return name == "tavuk sote"

        def search(self, q, k):
            return [Hit("tavuk-sote-1", 0.5)]

    class Ret:
        def search(self, q, k):
            return [Hit("sebzeli-tavuk-1", 1.0)]

    t = bot(analysis(standalone_query="tavuk sote tarifi", dish_name="tavuk sote"), Ret(), titles=Titles(),
            vocabulary=Known()).respond("Tavuk sote tarifi lazım", ConversationState())
    assert t.answer.recipe_ids[0] == "tavuk-sote-1", t.answer.recipe_ids


def test_llm_analyzer_keeps_last_analysis_for_replay():
    """Ölçüm kayıtlarına yazılıp sonradan Groq harcamadan yeniden oynatılabilsin diye son LLM analizi saklanır."""
    a = LLMAnalyzer(FakeLLMClient([analysis(standalone_query="tavuk sote", dish_name="tavuk sote")]), PARSER)
    a.analyze("tavuk sote tarifi", ConversationState())
    assert a.last["standalone_query"] == "tavuk sote" and a.last["dish_name"] == "tavuk sote"
    b = LLMAnalyzer(FakeLLMClient(["geçersiz", "geçersiz"]), PARSER)
    b.analyze("tavuk sote tarifi", ConversationState())
    assert b.last is None  # kural yedeğine düşüldü


@pytest.mark.parametrize("message, kw, ingredients, categories", [
    ("Balık yapmak istiyorum", {"dish_name": "Balık", "categories": ["Et"]}, ["balık"], []),
    ("Tavuk yapmak istiyorum", {"dish_name": "Tavuk", "categories": ["Et"]}, [], []),
    ("Elimde somon var", {"intent": "ingredients", "ingredients": ["somon"], "categories": ["Et"]}, ["somon"], []),
    ("Mercimekli çorba yapalım", {"intent": "category", "ingredients": ["mercimek"], "categories": ["Çorba"]}, ["mercimek"], ["Çorba"]),
    ("hafif bir akşam yemeği öner", {"intent": "category", "categories": ["Sebze"]}, [], ["Sebze"])])  # başka ipucu yok
def test_category_only_from_llm_does_not_filter_named_dish_or_ingredient(message, kw, ingredients, categories):
    a = LLMAnalyzer(FakeLLMClient([analysis(**kw)]), PARSER).analyze(message, ConversationState())
    assert (a.query.ingredients, a.query.categories) == (ingredients, categories)


def test_category_said_in_previous_message_still_filters():
    s = ConversationState(messages=["Çorba yapmak istiyorum"])
    a = LLMAnalyzer(FakeLLMClient([analysis(intent="category", ingredients=["mercimek"], categories=["Çorba"])]), PARSER).analyze("mercimekli olsun", s)
    assert a.query.categories == ["Çorba"]


def test_generic_exclusion_from_llm_covers_every_kind():
    a = LLMAnalyzer(FakeLLMClient([analysis(intent="category", excluded=["balık"])]), PARSER).analyze("deniz mahsulü bana göre değil", ConversationState())
    assert {"hamsi", "ton balığı", "karides"} <= set(a.query.excluded)


def test_analysis_cut_at_token_limit_falls_back_without_second_request():
    llm = FakeLLMClient([LLMResponse('{"standalone_query": "domates, biber', truncated=True), analysis()])
    a = LLMAnalyzer(llm, PARSER).analyze("domates ve biber var, ne yapabilirim", ConversationState())
    assert a.source == "rules-fallback" and set(a.query.ingredients) == {"domates", "biber"}
    assert len(llm.calls) == 1 and llm.calls[0]["max_tokens"] == LLM_ANALYSIS_MAX_TOKENS
