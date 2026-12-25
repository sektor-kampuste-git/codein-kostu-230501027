"""Alerji ve dışlama: yaygın alerjenlerin hiçbiri sessizce boşa düşmez; süzülemeyen sözcük açıkça söylenir."""
import json

import pytest

from recipe_assistant.assistant import RecipeAssistant
from recipe_assistant.db.recipes import RecipeCard
from recipe_assistant.ingest.canonical import Dictionary
from recipe_assistant.llm import FakeLLMClient
from recipe_assistant.llm.analysis import ConversationState, LLMAnalyzer, RuleAnalyzer
from recipe_assistant.llm.answer import ALLERGY_NOTE, GroundedAnswerer
from recipe_assistant.retrieval.base import Hit
from recipe_assistant.retrieval.query_parser import QueryParser

PARSER = QueryParser(Dictionary.load())
NUTS = {"ceviz", "fındık", "fıstık", "badem", "çikolata sosu"}
# AB'nin 14 alerjeninden yiyecek olarak sorulan 12'si: söyleyiş -> dışlanması gereken kanonikler
ALLERGENS = {
    "gluten": {"un", "bulgur", "makarna", "ekmek", "soya sosu"}, "süt": {"süt", "yoğurt", "tereyağı"},
    "yumurta": {"yumurta", "mayonez"}, "balık": {"hamsi", "somon", "karides"}, "kabuklu deniz ürünü": {"karides"},
    "yumuşakça": {"karides", "havyar"}, "yer fıstığı": {"fıstık"}, "soya": {"soya sosu"}, "sert kabuklu yemiş": NUTS,
    "susam": {"susam", "tahin", "tahin helvası", "simit"}, "hardal": {"hardal"},
    "kereviz": {"kereviz", "kereviz sapı", "kereviz yaprağı"}}


class Search:
    def search(self, q, k):
        self.query = q
        return [Hit("omlet-1", 1.0)]


class Repo:
    def cards(self, ids):
        return [RecipeCard(i, "Omlet", "domates", "Pişirin.") for i in ids]


def ask(message, state=None, llm=None):
    """(yanıt metni, durum); `llm` verilirse LLM'in analiz çıktısı (sözlük)."""
    fake = FakeLLMClient([json.dumps(llm, ensure_ascii=False), "Omlet [omlet-1]"]) if llm else None
    state = state or ConversationState()
    bot = RecipeAssistant(LLMAnalyzer(fake, PARSER) if fake else RuleAnalyzer(PARSER), Search(), GroundedAnswerer(None, Repo()))
    return bot.respond(message, state).answer.text, state


@pytest.mark.parametrize("name", ALLERGENS)
def test_each_common_allergen_is_filtered(name):
    text, state = ask(f"{name} alerjim var, bir tatlı öner")
    assert ALLERGENS[name] <= set(state.excluded) and ALLERGY_NOTE in text and "süzemedim" not in text


@pytest.mark.parametrize("text", ["Kuruyemişe alerjim var", "kuruyemiş yemiyorum", "kuru yemiş alerjisi", "Kuruyemişsiz bir kek"])
def test_nut_group_without_coconut_and_nutmeg(text):
    excluded = set(PARSER.parse(text).excluded)
    assert excluded == NUTS and dict(PARSER.exclusion_groups())["Kuruyemişler"]


@pytest.mark.parametrize("text", ["Yumurtaya intoleransım var", "Oğlum yumurta yiyemiyor", "yumurtaya karşı hassasiyetim var",
                                  "Yumurtadan uzak durmam lazım", "Yumurta bana dokunuyor"])
def test_other_ways_to_say_it(text):
    q = PARSER.parse(text)
    assert "yumurta" in q.excluded and not q.unrecognized


@pytest.mark.parametrize("text, excluded, unknown", [
    ("Fındık, ceviz ve bademe alerjim var", {"fındık", "ceviz", "badem"}, []), ("Süt, yumurta ve fıstık yiyemem", {"süt", "yumurta", "fıstık"}, []),
    ("Deniz ürünleri, kuruyemiş ve susam alerjim var", {"karides", "ceviz", "susam"}, []), ("Kaju, fındık ve cevize alerjim var", {"fındık", "ceviz"}, ["kaju"]),
    ("Bu arada susam alerjim var", {"susam"}, []), ("Bir de fındığa alerjim var sanırım", {"fındık"}, []),
    ("Unutmadan söyleyeyim kajuya alerjim var", set(), ["kajuya"])])
def test_allergen_lists_and_filler_words(text, excluded, unknown):
    q = PARSER.parse(text)
    assert excluded <= set(q.excluded) and not q.ingredients and q.unrecognized == unknown


@pytest.mark.parametrize("text", ["Bu arada susam alerjim var", "Bir de susama alerjim var", "Unutmadan söyleyeyim susam alerjim var"])
def test_allergy_with_filler_words_only_adds_a_filter(text):  # önceki istek ('patates ve yoğurt') korunur, LLM'e sorulmaz
    assert "susam" in PARSER.restriction(text)[1] and not PARSER.parse(text).free_words


@pytest.mark.parametrize("text, have", [("Elimde domates, biber var, süt yiyemem", ["domates", "biber"]), ("Tavuklu bir şey öner, süte alerjim var", ["tavuk"]),
                                        ("Elimde domates, peynir, soğan olmasın", ["domates", "peynir"])])
def test_owned_ingredients_before_an_allergy_stay_owned(text, have):
    assert PARSER.parse(text).ingredients == have


def test_coconut_and_nutmeg_are_not_nuts():
    assert PARSER.parse("hindistan cevizi yemiyorum").excluded == ["hindistan cevizi"]
    assert PARSER.parse("muskat cevizi sevmiyorum").excluded == ["muskat"]


def test_plain_dislike_does_not_exclude_related_products():
    assert PARSER.parse("susam sevmiyorum").excluded == ["susam"]
    assert set(PARSER.parse("fındığa alerjim var").excluded) == {"fındık", "çikolata sosu"}
    assert not PARSER.parse("sebze soyacağım yok").excluded and PARSER.parse("fındık var, kuruyemişli kek").ingredients == ["fındık"]


@pytest.mark.parametrize("message, word", [("Kajuya alerjim var, tatlı öner", "kajuya"), ("Tatlı öner, polen içermesin", "polen")])
def test_unknown_exclusion_is_admitted_not_claimed(message, word):
    text, state = ask(message)
    assert not state.excluded and f'"{word}"' in text and "süzemedim" in text and ALLERGY_NOTE not in text


def test_partly_known_exclusion_says_both():
    text, state = ask("Fındık ve kajuya alerjim var, tatlı öner")
    assert "fındık" in state.excluded and '"kajuya"' in text and ALLERGY_NOTE in text


def test_allergy_without_a_name_asks_what_it_is():
    text, _ = ask("Alerjim var, bir tatlı öner")
    assert "Neye alerjiniz" in text and ALLERGY_NOTE not in text
    text, _ = ask("Alerjim var demiştim, bir tatlı öner", ConversationState(excluded=["fındık"]))
    assert "Neye alerjiniz" not in text


@pytest.mark.parametrize("message", ["Hiçbir şeye alerjim yok, tatlı öner", "Bir tatlı öner", "Vaktim yok, çorba öner", "Çocuğumun fıstık alerjisi var, kahvaltıda ne yapsam?",
                                     "Eşimin ciddi süt alerjisi var", "Arkadaşım yumurta yiyemiyor, alerjisi var",
                                     "Kısırın içine nar ekşisi koymak istemiyorum, yerine ne kullanabilirim?"])
def test_no_note_without_an_unknown_ingredient(message):
    assert "süzemedim" not in ask(message)[0]


def test_llm_exclusion_names_go_through_the_same_groups():
    base = {"standalone_query": "tatlı", "intent": "category", "categories": ["Tatlı"]}
    text, state = ask("Kuruyemşlere alerjm var, tatlı öner", llm=base | {"excluded": ["kuruyemiş"]})
    assert NUTS <= set(state.excluded) and "süzemedim" not in text
    text, state = ask("Kajuya alerjim var, tatlı öner", llm=base | {"excluded": ["kaju"]})
    assert not state.excluded and "süzemedim" in text
