"""Malzeme şeridi: yanıttaki 'Elimde var' / 'İstemiyorum' listeleri ve çıkarma uç noktası. Şerit, aramaya giden
süzgeçle (sorgunun `excluded` listesi) her zaman aynı olmalı; grup dışlamaları tek parça gösterilir ve tek parça çıkar."""
import pytest
from fastapi.testclient import TestClient

from recipe_assistant.api.app import create_app
from recipe_assistant.api.schemas import HealthResponse
from recipe_assistant.api.service import ChatService, exclusion_chips
from recipe_assistant.api.sessions import InMemorySessionStore
from recipe_assistant.assistant import RecipeAssistant
from recipe_assistant.db.recipes import RecipeCard
from recipe_assistant.ingest.canonical import Dictionary
from recipe_assistant.llm.analysis import RuleAnalyzer
from recipe_assistant.llm.answer import DIABETES_NOTE, GroundedAnswerer
from recipe_assistant.retrieval.base import Hit
from recipe_assistant.retrieval.lexicon import _SUGARS
from recipe_assistant.retrieval.query_parser import QueryParser

PARSER = QueryParser(Dictionary.load())
GROUPS = dict(PARSER.exclusion_groups())


class Repo:
    def cards(self, ids):
        return [RecipeCard(i, i.title(), "", "Pişirin.") for i in ids]


class Recorder:
    """Aramaya giden sorguyu kaydeder: şerit bununla karşılaştırılır."""

    def __init__(self):
        self.queries = []

    def search(self, q, k):
        self.queries.append(q)
        return [Hit("tarif-1", 1.0, [], list(q.ingredients))]


def make():
    r = Recorder()
    bot = RecipeAssistant(RuleAnalyzer(PARSER), r, GroundedAnswerer(None, Repo()))
    health = lambda: HealthResponse(status="ok", db=True, llm_provider=None, llm_model=None)  # noqa: E731
    return TestClient(create_app(ChatService(None, bot, groups=PARSER.exclusion_groups()), InMemorySessionStore(1800, 10), health)), r


def chip_items(chips):
    return [i for c in chips for i in c["items"]]


def assert_strip_matches_filter(resp, rec):
    """Şeritteki her dışlama aramada uygulanandır ve aramada uygulanan her dışlama şeritte tam bir kez görünür."""
    items = chip_items(resp["excluded"])
    assert len(items) == len(set(items))
    assert set(items) == set(rec.queries[-1].excluded)


@pytest.mark.parametrize("message", ["Glutensiz bir makarna var mı?", "Vegan bir tatlı öner", "Et yemiyorum, ne yapsam?",
                                     "Şeker hastasıyım, tatlı önerir misin?", "Kıymam var ama soğan sevmiyorum",
                                     "Laktozsuz ve glutensiz bir kek", "Fıstığa alerjim var, kurabiye öner"])
def test_strip_always_equals_applied_filter(message):
    c, rec = make()
    r = c.post("/api/chat", json={"message": message}).json()
    assert_strip_matches_filter(r, rec)


def test_group_exclusion_is_one_chip_with_group_label():
    c, _ = make()
    r = c.post("/api/chat", json={"message": "Glutensiz bir makarna var mı?"}).json()
    gluten = [ch for ch in r["excluded"] if set(ch["items"]) == set(GROUPS["Gluten içerenler"])]
    assert len(gluten) == 1 and len(r["excluded"]) == 1 and gluten[0]["label"] != gluten[0]["items"][0]


def test_exclusion_chips_partition_overlapping_groups():
    vegan = GROUPS["Hayvansal ürünler (vegan)"]
    chips = exclusion_chips(vegan + ["fıstık"], PARSER.exclusion_groups())
    assert [ch["label"] for ch in chips][-1] == "fıstık" and len(chips) == 2  # vegan ⊃ laktoz, vejetaryen: tek çip
    items = chip_items(chips)
    assert sorted(items) == sorted(vegan + ["fıstık"]) and len(items) == len(set(items))


def test_removing_group_removes_whole_group_and_research_uses_new_filter():
    c, rec = make()
    r = c.post("/api/chat", json={"message": "Laktozsuz ve glutensiz bir kek"}).json()
    sid = r["session_id"]
    label = next(ch["label"] for ch in r["excluded"] if set(ch["items"]) == set(GROUPS["Gluten içerenler"]))
    n = len(rec.queries)
    r2 = c.post("/api/session/filter/remove", json={"session_id": sid, "kind": "excluded", "label": label}).json()
    assert len(rec.queries) == n + 1  # öneriler güncellendi (yeniden arandı)
    assert not set(GROUPS["Gluten içerenler"]) & set(rec.queries[-1].excluded)
    assert set(GROUPS["Süt ürünleri"]) <= set(rec.queries[-1].excluded)
    assert [ch["label"] for ch in r2["excluded"]] == ["Süt ürünleri"]
    assert_strip_matches_filter(r2, rec)
    assert any(label in note and "kaldırıldı" in note for note in r2["notes"])  # kaldırıldığı açıkça görünür


def test_removing_sugar_group_drops_diabetes_note():
    c, rec = make()
    r = c.post("/api/chat", json={"message": "Şeker hastasıyım, tatlı önerir misin?"}).json()
    assert DIABETES_NOTE in r["notes"]
    label = next(ch["label"] for ch in r["excluded"] if set(ch["items"]) == set(_SUGARS))
    r2 = c.post("/api/session/filter/remove",
                json={"session_id": r["session_id"], "kind": "excluded", "label": label}).json()
    assert DIABETES_NOTE not in r2["notes"] and r2["excluded"] == []
    assert_strip_matches_filter(r2, rec)


def test_removing_have_item():
    c, rec = make()
    r = c.post("/api/chat", json={"message": "Patates, yumurta ve soğan var"}).json()
    assert set(r["have"]) == {"patates", "yumurta", "soğan"}
    r2 = c.post("/api/session/filter/remove",
                json={"session_id": r["session_id"], "kind": "have", "label": "soğan"}).json()
    assert set(r2["have"]) == {"patates", "yumurta"} and set(rec.queries[-1].ingredients) == {"patates", "yumurta"}


def test_remove_validates_label_and_session():
    c, _ = make()
    r = c.post("/api/chat", json={"message": "Kıymam var ama soğan sevmiyorum"}).json()
    sid = r["session_id"]
    bad = c.post("/api/session/filter/remove", json={"session_id": sid, "kind": "excluded", "label": "kıyma"})
    assert bad.status_code == 422  # oturumda dışlanmış değil
    part = c.post("/api/session/filter/remove", json={"session_id": sid, "kind": "have", "label": "soğan"})
    assert part.status_code == 422  # elde var listesinde değil
    gone = c.post("/api/session/filter/remove", json={"session_id": "yok", "kind": "excluded", "label": "soğan"})
    assert gone.status_code == 404
    wrong = c.post("/api/session/filter/remove", json={"session_id": sid, "kind": "baska", "label": "soğan"})
    assert wrong.status_code == 422


@pytest.mark.parametrize("message,label", [("Vegan bir tatlı öner", "Hayvansal ürünler (vegan)"),
                                           ("Et yemiyorum, ne yapsam?", "Et, tavuk, balık ve et/tavuk suyu"),
                                           ("Laktozsuz kek", "Süt ürünleri"),
                                           ("Balık sevmiyorum", "Balık ve deniz ürünü"),
                                           ("Şeker hastasıyım, tatlı önerir misin?", "Eklenen şeker"),
                                           ("Mercimek olmasın, çorba öner", "Mercimek")])
def test_known_groups_show_as_single_chip(message, label):
    c, rec = make()
    r = c.post("/api/chat", json={"message": message}).json()
    assert [ch["label"] for ch in r["excluded"]] == [label]
    assert_strip_matches_filter(r, rec)


def test_removed_exclusion_is_not_brought_back_by_llm_context():
    """Kullanıcı şeritten 'soğan'ı kaldırdıktan sonra LLM, önceki mesajdaki 'soğan sevmiyorum'u bağlamdan okuyup
    dışlamayı geri eklememeli; kullanıcı kendi mesajında yeniden söylerse eklenir."""
    import json
    from recipe_assistant.llm import FakeLLMClient
    from recipe_assistant.llm.analysis import LLMAnalyzer

    def an(**kw):
        return json.dumps({"standalone_query": "x", "intent": "ingredients"} | kw, ensure_ascii=False)

    llm = FakeLLMClient([an(ingredients=["kıyma"], excluded=["soğan"]), "Yanıt [tarif-1].",
                         an(ingredients=["domates"], excluded=["soğan"]), "Yanıt [tarif-1].",
                         an(ingredients=[], excluded=["soğan"]), "Yanıt [tarif-1]."])
    rec = Recorder()
    llm_bot = RecipeAssistant(LLMAnalyzer(llm, PARSER), rec, GroundedAnswerer(llm, Repo()))
    rule_bot = RecipeAssistant(RuleAnalyzer(PARSER), rec, GroundedAnswerer(None, Repo()))
    health = lambda: HealthResponse(status="ok", db=True, llm_provider=None, llm_model=None)  # noqa: E731
    c = TestClient(create_app(ChatService(llm_bot, rule_bot, groups=PARSER.exclusion_groups()),
                              InMemorySessionStore(1800, 10), health))
    r0 = c.post("/api/chat", json={"message": "Kıymam var ama soğan sevmiyorum"}).json()
    sid, label = r0["session_id"], r0["excluded"][0]["label"]  # soğan ve türleri tek çip
    c.post("/api/session/filter/remove", json={"session_id": sid, "kind": "excluded", "label": label})
    r = c.post("/api/chat", json={"session_id": sid, "message": "Biraz da domates ekleyelim"}).json()
    assert "soğan" not in rec.queries[-1].excluded and chip_items(r["excluded"]) == []
    r = c.post("/api/chat", json={"session_id": sid, "message": "Yine de soğan olmasın"}).json()
    assert "soğan" in rec.queries[-1].excluded and "soğan" in chip_items(r["excluded"])


def test_derived_exclusions_share_one_chip():
    from recipe_assistant.api.service import exclusion_chips
    chips = exclusion_chips(["soğan", "taze soğan", "kırmızı soğan", "domates"], [])
    assert [sorted(c["items"]) for c in chips] == [["kırmızı soğan", "soğan", "taze soğan"], ["domates"]]
    assert "taze soğan" in chips[0]["label"]
