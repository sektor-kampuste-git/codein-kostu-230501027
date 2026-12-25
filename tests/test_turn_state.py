"""Çok turlu durum testleri: 'X yok' turu (kodla süzme) iki modda aynı. Gerçek kapsama kuralı, sahte LLM ve depo."""
import json
import re

import pytest

from recipe_assistant.api.app import create_app
from recipe_assistant.api.service import ChatService
from recipe_assistant.api.sessions import InMemorySessionStore
from recipe_assistant.assistant import RecipeAssistant
from recipe_assistant.db.recipes import RecipeCard
from recipe_assistant.ingest.canonical import Dictionary
from recipe_assistant.llm import FakeLLMClient
from recipe_assistant.llm.analysis import LLMAnalyzer, RuleAnalyzer
from recipe_assistant.llm.answer import GroundedAnswerer
from recipe_assistant.retrieval.base import Hit
from recipe_assistant.retrieval.lexicon import GENERIC_OF
from recipe_assistant.retrieval.query_parser import QueryParser, fold
from recipe_assistant.retrieval.structured import StructuredMatcher
from recipe_assistant.retrieval.traits import _HOT as HOT_LINE, OVEN, SPICY
from fastapi.testclient import TestClient

PARSER = QueryParser(Dictionary.load())
TITLES = {"muhallebi-1": "Muhallebi", "tahinli-muhallebi-2": "Tahinli Muhallebi", "klasik-muhallebi-3": "Klasik Muhallebi",
          "domatesli-yumurta-4": "Fırında Domatesli Yumurta", "soganli-yumurta-5": "Soğanlı Domatesli Yumurta (Tavada)",
          "soganlama-6": "Soğanlama", "patates-7": "Patates Sote",
          "su-muhallebisi-8": "Su Muhallebisi", "ezogelin-9": "Ezogelin", "piyaz-10": "Piyaz"}
REQUIRED = {"muhallebi-1": ["süt", "pirinç unu"], "tahinli-muhallebi-2": ["süt", "tahin"], "klasik-muhallebi-3": ["süt", "nişasta"],
            "domatesli-yumurta-4": ["domates", "yumurta", "biber"],
            "soganli-yumurta-5": ["domates", "domates salçası", "soğan", "tereyağı", "yumurta"],
            "soganlama-6": ["soğan", "ekmek", "salça"], "patates-7": ["patates", "kekik"],
            "su-muhallebisi-8": ["pirinç unu"],
            "ezogelin-9": ["bulgur", "kırmızı mercimek"], "piyaz-10": ["kuru fasulye", "sirke"]}


class Index(StructuredMatcher):
    """Veritabanısız kapsama dizini (kural aynı); başlık dizini ve getirici de budur."""

    def __init__(self):
        self._required = {r: {x: GENERIC_OF.get(x) for x in c} for r, c in REQUIRED.items()}
        self._staples = {r: {"tuz"} for r in REQUIRED}
        self._all = {r: {*c, "tuz", *([SPICY] if "biber" in c else []), *([OVEN] if "Fırın" in TITLES[r] else [])} for r, c in REQUIRED.items()}
        self._cats = {}

    def search(self, query, k):
        if query.ingredients:
            return super().search(query, k)
        return [Hit(r, 0.9) for r, t in TITLES.items() if not self.contains(r, query.excluded)
                and any(fold(w)[:5] in fold(t) for w in query.keywords)][:k]

    def has_dish(self, name):
        return any(all(fold(w)[:5] in fold(t) for w in name.split()) for t in TITLES.values())

    def dish_recipe(self, name, excluded=None):
        return next((r for r, t in TITLES.items() if all(fold(w)[:5] in fold(t) for w in name.split())
                     and not self.contains(r, excluded or [])), None)

    def unknown_terms(self, words):
        return []


class Repo:
    def cards(self, ids):
        return [RecipeCard(i, TITLES[i], ", ".join(REQUIRED[i]), "Pişirin.") for i in ids]


def client(llm=None):
    """llm yoksa kural tabanlı mod; varsa sahte LLM'li yol."""
    index = Index()
    bot = RecipeAssistant(LLMAnalyzer(llm, PARSER) if llm else RuleAnalyzer(PARSER), index, GroundedAnswerer(llm, Repo()),
                          coverage=index, titles=index, vocabulary=index)
    rule = bot if llm is None else client.__wrapped__(index)
    service = ChatService(bot if llm else None, rule, groups=PARSER.exclusion_groups())
    c = TestClient(create_app(service, InMemorySessionStore(1800, 100), lambda: None))
    session = {"id": None}

    def say(message):
        r = c.post("/api/chat", json={"session_id": session["id"], "message": message}).json()
        session["id"] = r["session_id"]
        return r

    say.remove = lambda kind, label: c.post("/api/session/filter/remove", json={"session_id": session["id"], "kind": kind,
                                                                         "label": label}).json()
    return say


client.__wrapped__ = lambda index: RecipeAssistant(RuleAnalyzer(PARSER), index, GroundedAnswerer(None, Repo()),
                                                   coverage=index, titles=index, vocabulary=index)


def analysis(**kw):
    return json.dumps({"standalone_query": "muhallebi tarifi", "intent": "recipe", "dish_name": "muhallebi"} | kw,
                      ensure_ascii=False)


def ids(r):
    return [c["id"] for c in r["recipes"]]


MUHALLEBI = ["muhallebi-1", "tahinli-muhallebi-2", "klasik-muhallebi-3"]


@pytest.fixture(params=["kural", "llm"])
def start(request):
    """Üç muhallebi önerilmiş konuşma; LLM'li yolda ilk turdan sonra LLM'e yalnızca verilen yanıtlar kalır."""
    def begin(*replies):
        llm = FakeLLMClient([analysis(), "Muhallebi [muhallebi-1]", *replies]) if request.param == "llm" else None
        say = client(llm)
        assert ids(say("Muhallebi yapmak istiyorum")) == MUHALLEBI
        return say, llm
    return begin


@pytest.mark.parametrize("message", ["tahin yok elimde", "elimde tahin yok", "tahinim yok", "tahin kalmamış",
                                     "maalesef tahinim kalmadı", "tahin bitmiş", "Tahin bitti"])
def test_absent_ingredient_drops_only_its_recipes_and_can_be_undone(start, message):
    say, llm = start()
    r = say(message)
    assert ids(r) == ["muhallebi-1", "klasik-muhallebi-3"] and r["kind"] == "answer"
    assert "Listeden çıkardım (tahin geçiyor): Tahinli Muhallebi.\n" in r["answer"]
    assert "Şu tariflerde tahin yok: Muhallebi [muhallebi-1], Klasik Muhallebi" in r["answer"]
    assert "tahin" in r["excluded"][0]["items"] and r["have"] == []
    assert llm is None or len(llm.calls) == 2  # karar kodda: bu tur LLM'e gitmez
    assert ids(say.remove("excluded", r["excluded"][0]["label"])) == MUHALLEBI


def test_absent_everywhere_searches_again_then_falls_back_to_substitution(start):
    say, llm = start("Pirinç unu yerine nişasta [su-muhallebisi-8].")
    r = say("süt yok")  # üç önerinin üçü sütlü: aynı istek sütsüz yeniden aranır (LLM'siz)
    assert ids(r) == ["su-muhallebisi-8"] and r["kind"] == "answer"
    assert r["answer"].startswith("Önceki önerilerin hepsinde süt ya da aynı gruptan bir malzeme geçiyordu")
    assert llm is None or len(llm.calls) == 2
    r = say("pirinç unu yok")  # başka muhallebi kalmadı; başka yemek (ör. Patates Sote) muhallebi diye önerilmez
    assert ids(r) == ["su-muhallebisi-8"] and r["kind"] in ("answer", "fallback")
    assert llm is None or len(llm.calls) == 3


def test_absent_everywhere_in_ingredient_request_keeps_ingredients():
    say = client()
    assert ids(say("Elimde süt ve pirinç unu var"))[0] == "muhallebi-1"
    r = say("süt kalmadı")
    assert r["have"] == ["pirinç unu"] and ids(r) == ["su-muhallebisi-8"]


def test_absent_nowhere_keeps_list(start):
    r = start()[0]("evde ıspanak yok")
    assert ids(r) == MUHALLEBI and "zaten ıspanak yok" in r["answer"]


@pytest.mark.parametrize("message", ["ikincisinde tahin var ama tahin yok bende", "Tahinli Muhallebi için tahin yok"])
def test_named_recipe_keeps_substitution_answer(start, message):
    r = start("Tahin yerine fındık ezmesi [tahinli-muhallebi-2].")[0](message)
    assert ids(r) == ["tahinli-muhallebi-2"] and "çıkardım" not in r["answer"]


def test_chosen_recipe_keeps_substitution_answer(start):
    say, _ = start(analysis(intent="followup", dish_name=None, ref_index=1), "Tamam [tahinli-muhallebi-2].",
                   "Fındık ezmesi [tahinli-muhallebi-2].")
    assert ids(say("ikincisini yapacağım")) == ["tahinli-muhallebi-2"]
    assert ids(say("tahin yok")) == ["tahinli-muhallebi-2"]


def test_only_plain_absence_statements_are_recognised():
    assert PARSER.absent("tahin yok") == ("tahin", ["tahin"])
    for other in ("tahin yerine ne kullanabilirim?", "tahin yok, yerine ne koyayım?", "tahin yok mu?", "tahin olmasın",
                  "tahin yok ama süt var", "tahin yok, bir çorba öner", "fırınım yok", "vaktim yok"):
        assert PARSER.absent(other) is None, other


def test_first_message_absence_is_unchanged():
    r = client()("elimde tahin yok")
    assert "tahinli-muhallebi-2" not in ids(r) and "çıkardım" not in r["answer"]


@pytest.mark.parametrize("message, names, kept", [
    ("Menemen yaparken biber yerine ne kullanabilirim?", ["biber"], []),
    ("Biber olmadan menemen olur mu?", ["biber"], []),
    ("Menemende biber yok, ne koyabilirim?", ["biber"], []),
    ("biber bulamadım ne koyabilirim", ["biber"], []),
    ("yumurtam yok, yerine ne koyabilirim?", ["yumurta"], []),
    ("biber ve yumurta yerine ne kullanabilirim?", ["biber", "yumurta"], []),
    ("soğan sevmiyorum, yumurta yerine ne koyabilirim", ["yumurta"], ["soğan"]),
    ("biberi sevmiyorum yerine ne koyabilirim", ["biber"], ["biber"]),
    ("biberim yok, alerjim var, yerine ne koyabilirim", ["biber"], ["biber"]),
    ("biber yerine ne kullanabilirim, alerjim var", ["biber"], ["biber"]),
    ("biber bana dokunuyor, biber yerine ne kullanabilirim?", ["biber"], ["biber"]),
])
def test_substitution_question_does_not_exclude_unless_refused(message, names, kept):
    s = PARSER.swap(message)
    assert (s.names, s.excluded) == (names, kept)


@pytest.mark.parametrize("message", ["biberi sevmiyorum", "biberim yok, alerjim var", "tahin yok", "soğansız menemen tarifi",
                                     "yumurta olmadan bir tatlı öner", "fırın yerine ne kullanabilirim?",
                                     "domatesi çıkar, yerine patates ekle. Şimdi ne yapabilirim?",
                                     "sütüm yok, ne yapabilirim?", "tereyağı yerine sıvı yağ var"])
def test_other_messages_are_not_substitution_questions(message):
    assert PARSER.swap(message) is None


SWAP_LLM = dict(standalone_query="muhallebide süt yerine ne kullanılır", excluded=["süt"], dish_name="muhallebi")


@pytest.mark.parametrize("message", ["Muhallebi yaparken süt yerine ne kullanabilirim?", "Muhallebide süt yok, ne koyabilirim?"])
@pytest.mark.parametrize("llm", [None, 1])
def test_single_substitution_question_finds_dish_even_if_llm_excludes(message, llm):
    say = client(FakeLLMClient([analysis(**SWAP_LLM), "Badem içeceği (genel öneri, kaynak veride yok) [muhallebi-1]."]) if llm else None)
    r = say(message)
    assert ids(r)[0] == "muhallebi-1" and r["excluded"] == [] and r["have"] == [] and r["kind"] != "not_found"


@pytest.mark.parametrize("intent", ["followup", "recipe", "ingredients"])
def test_followup_substitution_question_is_about_active_recipe(start, intent):
    say, _ = start(analysis(**SWAP_LLM | {"intent": intent, "dish_name": None}), "Olur [muhallebi-1].")
    r = say("süt yerine ne kullanabilirim?")
    assert ids(r) == ["muhallebi-1"] and r["excluded"] == [] and r["have"] == [] and "Dikkat" not in r["answer"]


def test_allergy_with_substitution_keeps_exclusion_and_still_explains(start):
    say, _ = start(analysis(**SWAP_LLM | {"intent": "followup"}), "Olur [muhallebi-1].")
    r = say("süte alerjim var, süt yerine ne kullanabilirim?")
    assert ids(r) == ["muhallebi-1"] and "süt" in r["excluded"][0]["items"] and r["kind"] != "not_found"
    assert r["answer"].startswith("Dikkat: bu tarifin aslında istemediğin malzeme var (süt)")
    assert "sağlık önerisi değildir" in json.dumps(r, ensure_ascii=False)


@pytest.mark.parametrize("llm", [None, 1])
def test_allergy_when_every_recipe_of_dish_has_it(llm):
    fake = FakeLLMClient([analysis(**SWAP_LLM | {"excluded": ["patates"], "dish_name": "patates sote"}), "Olur [patates-7]."])
    r = client(fake if llm else None)("Patatese alerjim var, sote yaparken patates yerine ne kullanabilirim?")
    assert ids(r) == ["patates-7"] and r["answer"].startswith("Dikkat") and r["excluded"]


@pytest.mark.parametrize("message, spicy", [
    ("acı yemiyorum", True), ("aci yemiyorum", True), ("acı sevmem", True), ("acısız olsun", True), ("acı olmasın", True),
    ("çok acı olmasın", True), ("acılı yemek istemiyorum", True), ("acıya dayanamıyorum", True),
    ("acı badem istemiyorum", False), ("acıktım, ne yesem", False), ("acı sos var", False), ("acı biber olmasın", False)])
def test_spicy_patterns(message, spicy):
    q = PARSER.parse(message)
    assert (SPICY in q.excluded) is spicy
    assert not spicy or not set(q.free_words) - {"olsun"}


def test_filter_only_message_keeps_request(start):
    """'acı yemiyorum' eskiden 'ne istersin' sorusuna, 'tuzsuz olsun' ilgisiz tariflere gidiyordu."""
    say, llm = start()
    r = say("tahin olmasın")
    assert ids(r) == ["muhallebi-1", "klasik-muhallebi-3", "su-muhallebisi-8"]
    assert r["answer"].startswith("Aynı istek için tahin olmadan bulduklarım: Muhallebi [muhallebi-1]")
    assert llm is None or len(llm.calls) == 2
    r = say("tuzsuz olsun")  # hepsinde tuz var: ilgisiz tarif değil, açık yanıt
    assert ids(r) == [] and r["kind"] == "not_found" and "tuz içermeyen bir tarif bulamadım" in r["answer"]
    assert ids(say.remove("excluded", "tuz")) == ["muhallebi-1", "klasik-muhallebi-3", "su-muhallebisi-8"]


def test_no_spicy_after_ingredients_keeps_them():
    say = client()
    assert ids(say("Elimde yumurta ve domates var"))[0] == "domatesli-yumurta-4"
    r = say("acı yemiyorum")
    assert ids(r) == ["soganli-yumurta-5"] and r["have"] == ["yumurta", "domates"]
    assert [c["label"] for c in r["excluded"]] == ["Acı malzemeler"]
    assert ids(say.remove("excluded", "Acı malzemeler"))[0] == "domatesli-yumurta-4"


@pytest.mark.parametrize("message, oven", [
    ("fırınım yok", True), ("evde fırın yok", True), ("fırınsız olsun", True), ("fırın kullanmadan", True), ("firinim bozuk", True),
    ("fırınım bozuldu", True), ("fırınım çalışmıyor", True), ("fırın olmadan", True), ("fırınsız kek tarifi", True),
    ("mikrodalga fırınım yok", False), ("fırın poşetim yok", False), ("fırında tavuk", False),
    ("Fırınım en fazla 200 dereceye çıkıyor, sorun olur mu?", False)])
def test_oven_patterns(message, oven):
    assert (OVEN in PARSER.parse(message).excluded) is oven


def test_no_oven_drops_oven_recipes_and_can_be_undone():
    say = client()
    assert set(ids(say("Elimde yumurta ve domates var"))) == {"domatesli-yumurta-4", "soganli-yumurta-5"}
    r = say("fırınım yok")
    assert ids(r) == ["soganli-yumurta-5"] and r["have"] == ["yumurta", "domates"]
    assert [c["label"] for c in r["excluded"]] == ["Fırın"] and "yapılış metninde fırın" in json.dumps(r, ensure_ascii=False)
    assert "domatesli-yumurta-4" in ids(say.remove("excluded", "Fırın"))


def test_allergy_statement_keeps_safety_note(start):
    r = start()[0]("süte alerjim var")
    assert ids(r) == ["su-muhallebisi-8"] and "sağlık önerisi değildir" in json.dumps(r, ensure_ascii=False)


EGGS = ["domatesli-yumurta-4", "soganli-yumurta-5"]


@pytest.mark.parametrize("message", ["soğanda varmış soğanlı domatesli yumurta yapalım",
                                     "soğan da var, soğanlı domatesli yumurta olsun"])
@pytest.mark.parametrize("intent, ref", [("recipe", None), ("ingredients", None), ("followup", 1), (None, None)])
def test_added_ingredient_and_named_recipe_use_whole_list(message, intent, ref):
    """LLM son mesajı 'recipe' sayıp yalnızca soğanı döndürünce kart 1/5 oluyordu: liste artık şeritten."""
    first = analysis(intent="ingredients", dish_name=None, ingredients=["yumurta", "salça", "domates"],
                     standalone_query="yumurta salça domates")
    second = analysis(intent=intent, dish_name="soğanlı domatesli yumurta", ingredients=["soğan"], ref_index=ref,
                      standalone_query="soğanlı domatesli yumurta tarifi")
    llm = FakeLLMClient([first, "[domatesli-yumurta-4]", second, "[soganli-yumurta-5]"]) if intent else None
    say = client(llm)
    assert set(EGGS) <= set(ids(say("Elimde yumurta, salça ve domates var ne yapabilirim?")))
    r = say(message)
    top = r["recipes"][0]
    assert r["have"] == ["yumurta", "domates salçası", "domates", "soğan"]
    assert top["id"] == "soganli-yumurta-5" and top["missing"] == ["tereyağı"]
    assert top["matched"] == ["domates", "domates salçası", "soğan", "yumurta"]
    if llm:
        assert "eksik: tereyağı\n" in llm.calls[-1]["messages"][1]["content"]
    r = say("tereyağı yok") if not llm else r  # adını yazdığı tarif seçilmiştir: ikame yanıtı o tarif için
    assert r["recipes"][0]["id"] == "soganli-yumurta-5"


def test_typed_staple_is_shown_as_owned_without_changing_order():
    before = client()("Elimde yumurta ve domates var")
    r = client()("Elimde yumurta, domates ve tuz var")
    assert ids(r) == ids(before)
    for old, new in zip(before["recipes"], r["recipes"]):  # halka: elde ve toplam birer artar
        assert new["matched"] == sorted([*old["matched"], "tuz"]) and new["missing"] == old["missing"]
        assert "tuz" in old["assumed"] and "tuz" not in new["assumed"]


@pytest.mark.parametrize("name, rid, own, missing", [("mercimek", "ezogelin-9", "kırmızı mercimek", "bulgur"),
                                                     ("fasulye", "piyaz-10", "kuru fasulye", "sirke")])
def test_generic_name_matches_any_kind(name, rid, own, missing):
    say = client()
    r = say(f"{name} var")
    assert r["have"] == [name] and ids(r) == [rid]
    card = r["recipes"][0]  # kartta tarifin kendi malzemesi yazar
    assert card["matched"] == [own] and card["missing"] == [missing]
    r = say(f"{name} sevmiyorum")
    assert r["have"] == [] and ids(r) == []
    assert len(r["excluded"]) == 1 and {name, own} <= set(r["excluded"][0]["items"])


def test_generic_name_inside_dish_name_is_not_an_ingredient():
    for text in ("mercimek çorbası tarifi", "mercimek köftesi nasıl yapılır", "fasulye piyazı"):
        assert not set(PARSER.parse(text).ingredients) & {"mercimek", "fasulye"}, text
    assert PARSER.parse("kırmızı mercimek var").ingredients == ["kırmızı mercimek"]
    assert PARSER.parse("mercimek ve bulgur var").ingredients == ["mercimek", "bulgur"]


@pytest.mark.parametrize("message", ["Klasik muhallebi yapalım", "Klasik muhallebi tarifi", "süt de varmış klasik muhallebi yapalım"])
def test_full_dish_name_comes_first(message):
    assert ids(client()(message))[0] == "klasik-muhallebi-3"


def test_category_after_ingredients_is_not_a_dish_name():
    from types import SimpleNamespace
    bot = RecipeAssistant(RuleAnalyzer(PARSER), None, GroundedAnswerer(None, Repo()), titles=SimpleNamespace(has_dish=lambda n: True))
    assert bot._dish_name("Kırmızı mercimek ve soğan var. Çorba yapmak istiyorum") is None
    assert bot._dish_name("Soğan var, mercimek çorbası yapmak istiyorum") == "mercimek çorbası"


def test_ingredient_question_order_is_not_touched_by_names():
    assert ids(client()("süt var, ne yapalım")) == ids(client()("Elimde süt var"))


def test_addition_keeps_list_and_only_restarts_it():
    say = client()
    say("Elimde yumurta ve domates var")
    r = say("bir de patates var")
    assert r["have"] == ["yumurta", "domates", "patates"] and ids(r)[0] == "domatesli-yumurta-4"
    r = say("bu sefer yalnızca patates var")
    assert r["have"] == ["patates"] and ids(r) == ["patates-7"]


CONVERSATIONS = [
    ["Elimde yumurta ve domates var", "soğan da var", "domatesi çıkar", "biber yok"],
    ["Elimde yumurta ve domates var", "Muhallebi nasıl yapılır?", "tahin yok", "ikincisini yapacağım"],
    ["Muhallebi yapmak istiyorum", "tahin yok", "süt var", "nişasta yok", "pirinç unu kalmadı"],
    ["Elimde soğan var", "yumurta ve domatesde var", "soğan sevmiyorum", "sadece patates var"],
    ["Elimde yumurta, tuz ve domates var", "biber yerine ne kullanabilirim?", "tuz yok"],
    ["yumrta ve domats var", "sogan bitti", "kekik yok", "patates sote yapalım"],
]


class EchoLLM(FakeLLMClient):
    """Her turda aynı niyeti dayatan, malzemeyi yalnızca son mesajdan alan LLM: şerit ile kart yine ayrışmamalı."""

    def __init__(self, intent):
        super().__init__([])
        self.intent = intent

    def complete(self, messages, *, json_mode=False, **kw):
        last = messages[-1]["content"].split("Son mesaj: ")[-1]
        self._replies = [analysis(intent=self.intent, dish_name=None, ref_index=0, standalone_query=last,
                                  ingredients=PARSER.parse(last).ingredients) if json_mode else "Tamam."]
        return super().complete(messages, json_mode=json_mode, **kw)


@pytest.mark.parametrize("intent", [None, "recipe", "ingredients", "followup", "category"])
@pytest.mark.parametrize("turns", CONVERSATIONS)
def test_cards_always_agree_with_strip(turns, intent):
    """Değişmez: elinde var ⊆ şerit, eksik ∩ şerit = ∅, eksik + var = zorunlular; dışlanan malzemeli tarif yalnızca
    kullanıcının seçtiği tarif için (ikame yanıtı) görünür; metindeki tarif adları kartlarda ya da çıkarılanlarda."""
    say, index = client(EchoLLM(intent) if intent else None), Index()
    for message in turns:
        r = say(message)
        have, excluded = set(r["have"]), {i for c in r["excluded"] for i in c["items"]}
        assert not have & excluded
        for c in r["recipes"]:
            required = set(REQUIRED[c["id"]])
            assert set(c["matched"]) == (required | {"tuz"}) & have, (message, c)
            assert c["missing"] == (sorted(required - have) if have else None), (message, c)
            assert not set(c["assumed"]) & (have | excluded)
            if index.contains(c["id"], sorted(excluded)):
                assert len(r["recipes"]) == 1, (message, c)
        shown = r["answer"].split("\n\n")[-1]
        assert all(i in ids(r) for i in TITLES if f"[{i}]" in shown), (message, shown)


@pytest.mark.parametrize("line, hot", [("10 dilim sucuk", True), ("Peynir, domates, zeytin, sucuk", True), ("1/2 kangal sucuğu doğrayın", True),
                                       ("sucuksuz karışım", False), ("3 dilim salam", False), ("1 su bardağı su", False)])
def test_sausage_line_counts_as_possibly_hot(line, hot):
    assert bool(re.search(HOT_LINE.replace(r"\m", r"\b").replace(r"\M", r"\b"), line)) is hot


@pytest.mark.parametrize("question, noted", [("Acı yemiyorum, kahvaltılık bir şey öner", True), ("acısız bir kahvaltı", True),
                                             ("Acıktım, kahvaltı öner", False), ("acı biber olmasın", False)])
def test_spicy_filter_says_sausage_is_left_out(question, noted):
    text = GroundedAnswerer(None, Repo()).answer(question, [Hit("muhallebi-1", 1.0)], "category").text
    assert ("sucuk acı olabileceği için" in text) is noted


MODES = pytest.mark.parametrize("llm", [False, True])


def muhallebi_chat(llm):
    """'Başka öner' LLM'e hiç gitmez: sahte LLM'in yalnızca ilk turu yanıtlayacak kadar çıktısı var."""
    say = client(FakeLLMClient([analysis(), "Muhallebi [muhallebi-1]"]) if llm else None)
    return say, [c["id"] for c in say("Muhallebi yapmak istiyorum")["recipes"]]


@MODES
@pytest.mark.parametrize("ask", ["başka öner", "Bunları beğenmedim", "Başka bir muhallebi yok mu?", "Başka tarifler var mı?"])
def test_other_suggestions_skip_shown_until_exhausted(llm, ask):
    say, first = muhallebi_chat(llm)
    r = say(ask)
    assert len(first) == 3 and [c["id"] for c in r["recipes"]] == ["su-muhallebisi-8"] and "başka" in r["answer"]
    r = say(ask)
    assert not r["recipes"] and "başka tarif kalmadı" in r["answer"]
    r = say("Muhallebi yapmak istiyorum") if not llm else None  # aynı istek yeniden yazılınca liste baştan başlar
    assert r is None or [c["id"] for c in r["recipes"]] == first


@MODES
def test_lighter_request_says_no_calorie_data(llm):
    say, first = muhallebi_chat(llm)
    r = say("Daha hafif bir şey yok mu?")
    assert not {c["id"] for c in r["recipes"]} & set(first) and r["recipes"]
    assert any("kalori" in n.lower() for n in r["notes"]) and "hafif" not in r["answer"]


def test_other_suggestions_keep_owned_and_excluded():
    say = client()
    say("Elimde domates ve yumurta var")
    say("soğan olmasın")
    r = say("başka öner")
    assert set(r["have"]) == {"domates", "yumurta"} and "soğan" in [i for c in r["excluded"] for i in c["items"]]
    assert not {"soganli-yumurta-5", "domatesli-yumurta-4"} & {c["id"] for c in r["recipes"]} and "kalmadı" in r["answer"]


def test_other_suggestions_after_adding_an_ingredient_still_skip_shown():
    say = client()
    shown = {c["id"] for c in say("Elimde domates ve yumurta var")["recipes"]}
    shown |= {c["id"] for c in say("soğan da var")["recipes"]}
    assert not shown & {c["id"] for c in say("başka öner")["recipes"]}


@pytest.mark.parametrize("text, kind", [
    ("başka öner", "other"), ("daha hafif bir şey yok mu", "lighter"), ("Hiçbiri hoşuma gitmedi", "other"), ("farklı bir şey göster", "other"),
    ("başka çorba yok mu", "other"), ("başka bir tatlı öner", None), ("başka ne koyabilirim", None), ("bunu başka türlü nasıl yaparım", None),
    ("başka malzemem yok", None), ("hafif bir çorba tarifi", None), ("soğan yok başka öner", None), ("tavuklu başka bir şey", None),
    ("ikincisi nasıl yapılır", None)])
def test_which_messages_ask_for_other_recipes(text, kind):
    assert PARSER.asks_other(text, PARSER.parse("bir çorba öner")) == kind


def test_other_without_a_previous_list_is_a_normal_question():
    assert client()("başka öner")["kind"] == "clarify"
