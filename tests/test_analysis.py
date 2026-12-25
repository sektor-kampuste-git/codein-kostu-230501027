"""Soru analizi ve konuşma durumu testleri (sahte LLM, ağ yok)."""
import json

import pytest

from recipe_assistant.ingest.canonical import Dictionary
from recipe_assistant.llm import FakeLLMClient
from recipe_assistant.llm.analysis import ConversationState, LLMAnalyzer, RuleAnalyzer
from recipe_assistant.retrieval.query_parser import QueryParser


@pytest.fixture(scope="module")
def parser():
    return QueryParser(Dictionary.load())


def reply(**kw):
    base = {"standalone_query": "x", "intent": "ingredients", "ingredients": [], "excluded": [], "removed": [],
            "dish_name": None, "categories": [], "count": None}
    return json.dumps(base | kw, ensure_ascii=False)


def test_state_apply_add_remove_exclude():
    s = ConversationState(have=["domates", "biber"])
    s.apply(["patates"], ["domates"], ["sarımsak"])
    assert s.have == ["biber", "patates"] and s.excluded == ["sarımsak"]
    s.apply(["sarımsak"], [], [])  # hariç tutulan geri eklenmez
    assert "sarımsak" not in s.have


def test_llm_normalizes_and_code_maps_to_canonicals(parser):
    llm = FakeLLMClient([reply(standalone_query="mantar soğan krema ile ne yapılır",
                               ingredients=["mantar", "soğan", "krema", "uzay tozu"], excluded=["sarımsak"])])
    a = LLMAnalyzer(llm, parser).analyze("mantr, sogn ve krma var, sarımsak olmasın", ConversationState())
    assert a.source == "llm" and a.query.ingredients == ["mantar", "soğan", "krema"]  # sözlük dışı atlandı
    assert a.query.excluded[:1] == ["sarımsak"] and llm.calls[0]["json_mode"] is True


def test_llm_dish_name_reaches_keywords(parser):
    llm = FakeLLMClient([reply(standalone_query="lazanya nasıl yapılır", intent="recipe", dish_name="lazanya")])
    a = LLMAnalyzer(llm, parser).analyze("Lasagna nasıl yapılıyor?", ConversationState())
    assert a.intent == "recipe" and a.dish_name == "lazanya" and "lazanya" in a.query.keywords


def test_llm_categories_limited_to_known(parser):
    llm = FakeLLMClient([reply(standalone_query="3 çorba öner", intent="category", categories=["Çorba", "Uydurma"],
                               count=3)])
    a = LLMAnalyzer(llm, parser).analyze("3 çorba?", ConversationState())
    assert a.query.categories == ["Çorba"] and a.query.count == 3


@pytest.mark.parametrize("bad", ["bu json değil", json.dumps({"intent": "uçmak"}), RuntimeError("429")])
def test_fallback_to_rules_on_error_or_invalid_json(parser, bad):
    an = LLMAnalyzer(FakeLLMClient([bad, bad]), parser)
    a = an.analyze("Patates ve yumurta var, soğan olmasın", ConversationState())
    assert a.source == "rules-fallback" and an.fallbacks == 1
    assert a.query.ingredients == ["patates", "yumurta"] and a.query.excluded[:1] == ["soğan"]


def test_multi_turn_state_with_rules(parser):
    an, s = RuleAnalyzer(parser), ConversationState()
    an.analyze("Domates, biber ve yumurta var.", s)
    a = an.analyze("Domatesi çıkar, yerine patates ekle.", s)
    assert a.query.ingredients == ["biber", "yumurta", "patates"]
    a = an.analyze("Sarımsak sevmiyorum.", s)
    assert a.query.excluded[:1] == ["sarımsak"] and a.query.ingredients == ["biber", "yumurta", "patates"]


def test_multi_turn_state_with_llm(parser):
    llm = FakeLLMClient([reply(standalone_query="domates biber yumurta", ingredients=["domates", "biber", "yumurta"]),
                         reply(standalone_query="biber yumurta patates", ingredients=["patates"], removed=["domates"])])
    an, s = LLMAnalyzer(llm, parser), ConversationState()
    an.analyze("Domates, biber ve yumurta var.", s)
    a = an.analyze("Domatesi çıkar, patates ekle", s)
    assert a.query.ingredients == ["biber", "yumurta", "patates"]
    assert "domates" in json.dumps(llm.calls[1]["messages"], ensure_ascii=False)  # bağlam gönderildi


def test_topic_switch_does_not_carry_ingredients_into_search(parser):
    an, s = RuleAnalyzer(parser), ConversationState()
    an.analyze("Domates, biber ve yumurta var.", s)
    a = an.analyze("Ramen tarifi verir misin?", s)
    assert a.intent == "recipe" and a.query.ingredients == [] and s.have == ["domates", "biber", "yumurta"]


def test_llm_analysis_retried_once_before_fallback(parser):
    llm = FakeLLMClient(["bozuk", reply(standalone_query="patates yumurta", ingredients=["patates", "yumurta"])])
    a = LLMAnalyzer(llm, parser).analyze("patatez yumurta", ConversationState())
    assert a.source == "llm" and len(llm.calls) == 2


def test_llm_followup_intent_targets_ref_index_or_active(parser):
    from recipe_assistant.llm.analysis import followup_target
    s = ConversationState(last_recipe_ids=["a", "b", "c"], active_recipe_id="a")
    llm = FakeLLMClient([reply(standalone_query="mantı yoğurdu sarımsaksız", intent="followup", ref_index=1)])
    a = LLMAnalyzer(llm, parser).analyze("Yoğurdunu sarımsaksız yapsak olur mu?", s)
    assert a.intent == "followup" and a.target_recipe_id == "b"
    assert followup_target("sonuncusunun tarifi", s) == "c" and followup_target("onu fırında", s) == "a"
    fresh = LLMAnalyzer(FakeLLMClient([reply(intent="followup")]), parser).analyze("onu?", ConversationState())
    assert fresh.intent == "recipe" and fresh.target_recipe_id is None  # önceki tarif yoksa takip olamaz


def test_dish_name_only_for_recipe_intent(parser):
    llm = FakeLLMClient([reply(standalone_query="sufle nasıl yapılır", intent="recipe", dish_name="sufle"),
                         reply(standalone_query="patates yumurta", ingredients=["patates", "yumurta"],
                               dish_name="omlet")])
    an = LLMAnalyzer(llm, parser)
    assert an.analyze("souffle?", ConversationState()).query.dish_name == "sufle"
    assert an.analyze("patates yumurta", ConversationState()).query.dish_name is None


def test_llm_path_also_applies_code_negation_groups(parser):
    llm = FakeLLMClient([reply(standalone_query="protein zengin yemek", intent="other", excluded=["et"])])
    a = LLMAnalyzer(llm, parser).analyze("Et yemiyorum, protein zengin bir yemek öner", ConversationState())
    assert {"et", "tavuk", "hamsi"} <= set(a.query.excluded)


@pytest.mark.parametrize("message, followup", [
    ("Kaç derecede pişirmeliyim?", True),  # atıf sözcüğü yok ama konu aktif tarifin yapılışı
    ("Kaç dakika pişiyor?", True),
    ("Kaç kişilik?", True),
    ("Pişirme süresi ne kadar?", True),
    ("Üzerinin kızarması için ne yapmam gerekiyor?", True),
    ("Karnıyarık kaç kişilik?", False),  # yeni yemek adı: yeni arama
    ("Akşama ne pişirsem?", False),
    ("Kolay bir şey var mı?", False),
])
def test_rule_followup_on_recipe_detail_question(parser, message, followup):
    s = ConversationState(last_recipe_ids=["tavuk-1", "tavuk-2"], active_recipe_id="tavuk-1")
    a = RuleAnalyzer(parser).analyze(message, s)
    assert (a.intent == "followup") is followup, a.intent
    assert a.target_recipe_id == ("tavuk-1" if followup else None)


def test_recipe_detail_question_without_context_is_not_followup(parser):
    assert RuleAnalyzer(parser).analyze("Kaç derecede pişirmeliyim?", ConversationState()).intent != "followup"


@pytest.mark.parametrize("message, followup", [
    ("Kabakların suyunu tamamen sıkmam gerekiyor mu?", True),  # yöntem sorusu: aktif tarife bağlanır
    ("Dağılmaması için neye dikkat etmeliyim?", True),
    ("Fırına koymadan önce soğumasını beklemeli miyim?", True),
    ("Hamurunu önceden hazırlayıp bekletebilir miyim?", True),
    ("Üzerinin daha iyi kızarması için ne yapabilirim?", True),
    ("Tavuk sote nasıl yapılır?", False),  # yeni yemek
    ("Patates ve yumurta var, ne pişirebilirim?", False),  # yeni malzeme listesi
    ("Bir çorba tarifi verir misin?", False),
])
def test_rule_followup_on_method_question(parser, message, followup):
    s = ConversationState(last_recipe_ids=["tavuk-1", "tavuk-2"], active_recipe_id="tavuk-1")
    a = RuleAnalyzer(parser).analyze(message, s)
    assert (a.intent == "followup") is followup, a.intent


def test_method_question_without_context_is_not_followup(parser):
    assert RuleAnalyzer(parser).analyze("Dağılmaması için neye dikkat etmeliyim?", ConversationState()).intent != "followup"


@pytest.mark.parametrize("message, followup", [
    ("İçinde soğan olmayan bir çorba önerir misin?", False),  # yeni kategori isteği: 'içinde' atıf değil
    ("İçinde soğan var mı?", True),  # kategori yok: aktif tarifin içeriği
    ("Onu fırında yapabilir miyim?", True),  # açık atıf: kategori sözcüğü olsa da takip
])
def test_weak_reference_with_new_category_is_not_followup(parser, message, followup):
    s = ConversationState(last_recipe_ids=["karniyarik-1"], active_recipe_id="karniyarik-1")
    assert (RuleAnalyzer(parser).analyze(message, s).intent == "followup") is followup


def test_category_carries_over_to_refinement_turns(parser):
    s = ConversationState()
    a = RuleAnalyzer(parser)
    a.analyze("Bir tatlı tarifi istiyorum", s)
    a.analyze("çikolata olmasın", s)
    q = a.analyze("muzlu bir şey olabilir", s).query
    assert q.categories == ["Tatlı"] and "çikolata" in q.excluded, (q.categories, q.excluded)


@pytest.mark.parametrize("message, inherit", [
    ("muzlu bir şey olabilir", True),
    ("Elimde patates ve soğan var", False),  # yeni malzeme listesi: konu değişti
    ("Karnıyarık nasıl yapılır?", False),  # yeni yemek adı
])
def test_category_inheritance_only_for_refinements(parser, message, inherit):
    s = ConversationState()
    a = RuleAnalyzer(parser)
    a.analyze("Bir tatlı tarifi istiyorum", s)
    a.analyze("çikolata olmasın", s)  # bir önceki mesaj bağlamı zaten taşınır; kalıtım üçüncü turda sınanır
    assert ("Tatlı" in a.analyze(message, s).query.categories) is inherit


@pytest.mark.parametrize("message, followup", [
    ("8 kişilik yapmak için miktarları nasıl ayarlarım?", True),
    ("4 kişiye göre yaz", True), ("Bunu 6 kişi için ayarlar mısın?", True), ("Karnıyarık 4 kişiye göre yaz", False),
    ("Tenceremde en fazla 5 kişilik olur, sorun olur mu?", True),
    ("Karnıyarık kaç kişilik?", False),
])
def test_detail_followup_with_kitchen_filler_words(parser, message, followup):
    s = ConversationState(last_recipe_ids=["asure-1"], active_recipe_id="asure-1")
    assert (RuleAnalyzer(parser).analyze(message, s).intent == "followup") is followup


def test_llm_analysis_validators():
    """Boş arama cümlesi reddedilir, boş yemek adı None olur, boş malzeme adları atılır; dolu değerler aynen kalır."""
    from pydantic import ValidationError
    from recipe_assistant.llm.analysis import LLMAnalysis
    with pytest.raises(ValidationError):
        LLMAnalysis(standalone_query="  ", intent="recipe")
    a = LLMAnalysis(standalone_query="muhallebi tarifi", intent="recipe", dish_name=" ", ingredients=["süt", " "])
    assert (a.dish_name, a.ingredients) == (None, ["süt"])
    assert LLMAnalysis(standalone_query="x", intent="recipe", dish_name="Muhallebi").dish_name == "Muhallebi"
