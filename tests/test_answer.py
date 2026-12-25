"""Kaynağa dayalı yanıt ve asistan akışı testleri (sahte LLM, sahte depo; ağ ve DB yok)."""
import re

import pytest

from recipe_assistant.assistant import RecipeAssistant
from recipe_assistant.config import LLM_ANSWER_MAX_TOKENS, LLM_STEPS_CHARS
from recipe_assistant.db.recipes import RecipeCard
from recipe_assistant.ingest.canonical import Dictionary
from recipe_assistant.llm import FakeLLMClient, LLMResponse
from recipe_assistant.llm.analysis import ConversationState, RuleAnalyzer
from recipe_assistant.llm.answer import CLARIFY, NO_META, TRUNCATED_NOTE, GroundedAnswerer, cut_steps
from recipe_assistant.retrieval.base import Hit
from recipe_assistant.retrieval.query_parser import QueryParser


class Repo:
    def cards(self, ids):
        data = {"menemen-1": RecipeCard("menemen-1", "Menemen", "yumurta, domates, biber", "Domatesleri doğrayın. " * 80),
                "omlet-2": RecipeCard("omlet-2", "Omlet", "yumurta, tereyağı", "Yumurtaları çırpın.")}
        return [data[i] for i in ids if i in data]


HITS = [Hit("menemen-1", 1.0, ["biber"]), Hit("omlet-2", 0.8, [])]


def test_empty_hits_use_templates_without_llm():
    llm = FakeLLMClient([])
    g = GroundedAnswerer(llm, Repo())
    nf = g.answer("Ramen tarifi?", [], "recipe", "ramen")
    assert nf.kind == "not_found" and "ramen" in nf.text and "bulamadım" in nf.text
    assert g.answer("Ne yesem?", [], "vague").text == CLARIFY
    assert llm.calls == []


def test_citations_checked_and_missing_added_by_code():
    llm = FakeLLMClient(["Menemen yapabilirsiniz [menemen-1]. Ayrıca pizza [pizza-9] de olur."])
    a = GroundedAnswerer(llm, Repo()).answer("Yumurta ve domates var", HITS, "ingredients")
    assert a.cited_ids == ["menemen-1"] and a.dropped_citations == ["pizza-9"]
    assert "[pizza-9]" not in a.text and "eksik: biber" in a.text and "Omlet [omlet-2] — eksik: yok" in a.text
    prompt = llm.calls[0]["messages"][1]["content"]
    assert "eksik: biber" in prompt and len(prompt) < 2000  # yapılış kısaltıldı


def test_context_lists_what_user_has():
    llm = FakeLLMClient(["Menemen [menemen-1]."])
    GroundedAnswerer(llm, Repo()).answer("soğan da var", [Hit("menemen-1", 1.0, ["biber"], ["soğan", "yumurta"])], "recipe")
    assert "elinde var: soğan, yumurta\neksik: biber" in llm.calls[0]["messages"][1]["content"]


def test_ready_recipe_is_announced_by_code_not_judged_by_llm():
    hits = [Hit("menemen-1", 1.0, ["biber"], ["yumurta"]), Hit("omlet-2", 0.8, [], ["yumurta"])]
    intro = "Malzeme adlarına göre eksiği olmayan tarif: Omlet [omlet-2]. Miktarlar denetlenmedi.\n\n"
    for llm in (FakeLLMClient(["Menemen [menemen-1]."] * 2), None):
        g = GroundedAnswerer(llm, Repo())
        assert g.answer("Yumurta var", hits, "ingredients").text.startswith(intro)
        assert "eksiği olmayan" not in g.answer("Yumurta var", hits[:1], "ingredients").text  # eksiksiz tarif yok
    # malzeme yazılmamışsa ya da tek tarif konuşuluyorsa söylenmez
    g = GroundedAnswerer(None, Repo())
    assert "eksiği olmayan" not in g.answer("Omlet?", [Hit("omlet-2", 1.0)], "recipe").text
    assert "eksiği olmayan" not in g.answer("Kaç dakika?", hits[1:], "followup").text


def test_meta_question_gets_no_meta_note_and_llm_failure_falls_back():
    llm = FakeLLMClient([RuntimeError("timeout")])
    a = GroundedAnswerer(llm, Repo()).answer("Menemen kaç kişilik?", HITS[:1], "recipe")
    assert a.kind == "fallback" and NO_META in a.text and "Menemen [menemen-1]" in a.text


class StubRetriever:
    def __init__(self):
        self.queries = []

    def search(self, q, k):
        self.queries.append(q)
        return list(HITS) if q.ingredients else []


def test_assistant_flow_carries_state_and_limits_count():
    parser = QueryParser(Dictionary.load())
    r = StubRetriever()
    bot = RecipeAssistant(RuleAnalyzer(parser), r, GroundedAnswerer(FakeLLMClient(["[menemen-1]"] * 3), Repo()))
    s = ConversationState()
    t = bot.respond("Domates ve yumurta var", s)
    assert t.answer.recipe_ids == ["menemen-1", "omlet-2"] and s.last_recipe_ids == t.answer.recipe_ids
    t2 = bot.respond("Domatesi çıkar, 1 tarif yeter", s)
    assert r.queries[-1].ingredients == ["yumurta"] and t2.answer.recipe_ids == ["menemen-1"]
    t3 = bot.respond("Bugün ne yesek?", ConversationState())
    assert t3.answer.kind == "clarify"


def test_substitution_and_meta_notes_added_by_code():
    from recipe_assistant.llm.answer import SUBSTITUTE_NOTE
    g = GroundedAnswerer(FakeLLMClient(["Olur [menemen-1].", "Tarif [menemen-1].", "Tarif [menemen-1]."]), Repo())
    assert SUBSTITUTE_NOTE in g.answer("Biber yerine kapya olur mu?", HITS[:1], "followup").text
    assert SUBSTITUTE_NOTE in g.answer("Sarımsaksız yapsak olur mu?", HITS[:1], "followup").text
    plain = g.answer("Menemen nasıl yapılır?", HITS[:1], "recipe").text
    assert SUBSTITUTE_NOTE not in plain and NO_META not in plain


def test_followup_answers_only_from_active_recipe():
    parser = QueryParser(Dictionary.load())
    r = StubRetriever()
    llm = FakeLLMClient(["[menemen-1] [omlet-2]", "Fırında da olur [menemen-1].", "[omlet-2]"])
    bot = RecipeAssistant(RuleAnalyzer(parser), r, GroundedAnswerer(llm, Repo()))
    s = ConversationState()
    bot.respond("Domates ve yumurta var", s)
    n = len(r.queries)
    t = bot.respond("Onu fırında yapabilir miyim?", s)
    assert t.intent == "followup" and [h.recipe_id for h in t.hits] == ["menemen-1"] and len(r.queries) == n
    assert "Omlet" not in llm.calls[1]["messages"][1]["content"]  # bağlamda yalnızca aktif tarif
    t2 = bot.respond("İkincisinin malzemeleri neler?", s)
    assert t2.answer.recipe_ids == ["omlet-2"] and s.last_recipe_ids == ["menemen-1", "omlet-2"]


def test_untyped_ingredient_is_named_as_the_user_wrote_it():
    g, cards = GroundedAnswerer(None, Repo()), Repo().cards(["menemen-1"])
    ctx = g.context(cards, {"menemen-1": Hit("menemen-1", 1.0, matched=["kırmızı mercimek", "soğan"], untyped=["kırmızı mercimek"])})
    assert "elinde var: soğan\n" in ctx and "elinde var: mercimek (türünü yazmadı; bu tarife uygun say, tarif kırmızı mercimek ister)" in ctx
    assert "türünü yazmadı" not in g.context(cards, {"menemen-1": Hit("menemen-1", 1.0, matched=["kırmızı mercimek"])})


def test_near_miss_citation_is_repaired_not_dropped():
    text, cited, dropped = GroundedAnswerer.check_citations(
        "Şunu deneyin [havucu-taze-fasulye-0b4f6052] ve [uydurma-tarif-1].",
        {"havuclu-taze-fasulye-0b4f6052"})
    assert cited == ["havuclu-taze-fasulye-0b4f6052"] and dropped == ["uydurma-tarif-1"]
    assert "[havuclu-taze-fasulye-0b4f6052]" in text and "[uydurma-tarif-1]" not in text


def test_wrong_bracket_citation_is_repaired():
    rid = "karniyarik-e5a406a4"
    for raw in (f"[{rid})", f"({rid}]", f"({rid})"):
        text, cited, dropped = GroundedAnswerer.check_citations(f"Patlıcanları kızartın {raw}. Fırında (200 derece) pişirin.", {rid})
        assert text == f"Patlıcanları kızartın [{rid}]. Fırında (200 derece) pişirin." and cited == [rid] and not dropped
    text, cited, dropped = GroundedAnswerer.check_citations("Şunu deneyin [uydurma-tarif-0b4f6052).", {rid})
    assert "uydurma" not in text and not cited and dropped == ["uydurma-tarif-0b4f6052"]


def test_followup_missing_comes_from_injected_coverage():
    class Coverage:
        def search(self, q, k):
            return []

        def hit_for(self, q, rid):
            return None

        def in_categories(self, rid, cats):
            return True

        def coverage(self, q, rid):
            return (0.5, 2, ["biber"]) if q.ingredients == ["yumurta"] else None

        def assumed(self, rid, known):
            return sorted({"tuz", "yumurta"} - known)

        def owned(self, rid, have):
            return sorted(have)

        def contains(self, rid, canonicals):
            return False

    from recipe_assistant.retrieval.base import CoverageIndex
    assert isinstance(Coverage(), CoverageIndex)
    parser = QueryParser(Dictionary.load())
    bot = RecipeAssistant(RuleAnalyzer(parser), StubRetriever(),
                          GroundedAnswerer(FakeLLMClient(["[menemen-1]", "[menemen-1]"]), Repo()), coverage=Coverage())
    s = ConversationState()
    bot.respond("Domates ve yumurta var", s)
    s.have = ["yumurta"]
    t = bot.respond("Onu fırında yapabilir miyim?", s)
    assert t.hits[0].missing == ["biber"] and t.hits[0].assumed == ["tuz"]


def test_refusal_for_named_dish_drops_unrelated_sources():
    g = GroundedAnswerer(FakeLLMClient(["Verilen tarif listesinde taco tarifi bulunmamaktadır."]), Repo())
    a = g.answer("Taco nasıl yapılır?", HITS, "recipe", "taco")
    assert a.kind == "not_found" and a.recipe_ids == [] and "Kaynak tarifler" not in a.text and "Omlet" not in a.text


def test_refusal_keeps_only_cited_related_recipes():
    g = GroundedAnswerer(FakeLLMClient(["Listede peynirli omlet yok; benzer olarak omlet [omlet-2] var."]), Repo())
    a = g.answer("Peynirli omlet tarifi?", HITS, "recipe", "peynirli omlet")
    assert a.kind == "not_found" and a.recipe_ids == ["omlet-2"] and "Benzer tarifler" in a.text
    assert "Menemen" not in a.text


@pytest.mark.parametrize("llm_text", [
    "Listede gerçek suşi yok; benzer olarak omlet [omlet-2] var.",  # atıflı ama ilgisiz
    "Verilen listede sushi bulunmamaktadır. Sadece Menemen ve Omlet tariflerine sahibim.",  # atıfsız sayma
])
def test_refusal_with_unrelated_alternatives_uses_not_found_template(llm_text):
    g = GroundedAnswerer(FakeLLMClient([llm_text]), Repo())
    a = g.answer("Gerçek sushi tarifi?", HITS, "recipe", "sushi")
    assert a.kind == "not_found" and a.recipe_ids == [] and "bulamadım" in a.text and "sushi" in a.text
    assert "Menemen" not in a.text and "Omlet" not in a.text


@pytest.mark.parametrize("dish, llm_text", [
    ("omlet", "Lor da olur (genel öneri, kaynak veride yok) [omlet-2]."),
    ("omlet", "Verilen tariflerde pişirme süresi bilgisi bulunmamaktadır [omlet-2]."),  # yemek var, ayrıntı yok
    ("mantarlı omlet", "Omlete [omlet-2] mantar ekleyin (genel öneri, kaynak veride yok)."),  # etiket ret değildir
])
def test_missing_detail_or_substitution_tag_is_not_refusal(dish, llm_text):
    a = GroundedAnswerer(FakeLLMClient([llm_text]), Repo()).answer(f"{dish} yapalım", HITS, "recipe", dish)
    assert a.kind == "answer" and a.recipe_ids == ["menemen-1", "omlet-2"] and "Kaynak tarifler" in a.text


def test_normal_answer_mentioning_absent_ingredient_is_not_refusal():
    g = GroundedAnswerer(FakeLLMClient(["Tarifte soğan yok, menemen yapabilirsiniz [menemen-1]."]), Repo())
    a = g.answer("Domates yumurta var", HITS, "ingredients", None)  # yemek adı yok -> ret sayılmaz
    assert a.kind == "answer" and "Kaynak tarifler" in a.text


def test_recipe_question_puts_best_title_match_first_and_active():
    class Titles:
        def search(self, q, k):
            return [Hit("omlet-2", 0.9), Hit("yok-9", 0.5)]

        def has_dish(self, name):
            return True

    class Ret:
        def search(self, q, k):
            return list(HITS)  # getirici menemeni öne koymuş

    parser = QueryParser(Dictionary.load())
    bot = RecipeAssistant(RuleAnalyzer(parser), Ret(), GroundedAnswerer(FakeLLMClient(["[omlet-2]"]), Repo()),
                          titles=Titles())
    s = ConversationState()
    t = bot.respond("Omlet nasıl yapılır?", s)
    assert t.intent == "recipe" and t.answer.recipe_ids[0] == "omlet-2" and s.active_recipe_id == "omlet-2"


@pytest.mark.parametrize("message, dish_in_titles, intent", [
    ("Fırında patatesli tavuk yapmak istiyorum.", True, "recipe"),  # malzeme listesi değil, belirli yemek
    ("Domatesli yumurta nasıl yapılır?", True, "recipe"),
    ("Fırında patatesli tavuk yapmak istiyorum.", False, "ingredients"),  # başlıkta yok: malzeme sorusu kalır
    ("Patates ve tavuk var, ne yapmak istiyorum bilmiyorum.", True, "ingredients"),  # 'var': eldeki malzemeler
])
def test_dish_request_with_strong_title_match_is_recipe(message, dish_in_titles, intent):
    asked = []

    class Titles:
        def search(self, q, k):
            return [Hit("omlet-2", 0.9)]

        def has_dish(self, name):
            asked.append(name)
            return dish_in_titles

    class Ret:
        def search(self, q, k):
            return list(HITS)

    parser = QueryParser(Dictionary.load())
    bot = RecipeAssistant(RuleAnalyzer(parser), Ret(), GroundedAnswerer(None, Repo()), titles=Titles())
    s = ConversationState()
    t = bot.respond(message, s)
    assert t.intent == intent
    if intent == "recipe":
        assert s.active_recipe_id == "omlet-2" and asked and "yapmak" not in asked[0] and "nasıl" not in asked[0]


@pytest.mark.parametrize("question, fragment", [
    ("Bir porsiyonu kaç kalori?", "Kalori"),
    ("Bu yemeğin maliyeti yüksek mi?", "Maliyet"),
    ("Airfryer'da yapabilir miyim?", "ekipman"),
    ("Glutensiz olur mu?", "Diyet"),
    ("Yanına ne yapabilirim?", "Menü"),
    ("Ertesi gün yenir mi?", "Saklama"),
])
def test_out_of_scope_notes_added_by_code(question, fragment):
    a = GroundedAnswerer(FakeLLMClient(["Tarif [menemen-1]."]), Repo()).answer(question, HITS[:1], "followup")
    assert fragment in a.text


def test_temperature_note_only_when_steps_lack_it():
    class R(Repo):
        def cards(self, ids):
            return [RecipeCard("menemen-1", "Menemen", "yumurta", "180 derece fırında pişirin.")]
    a = GroundedAnswerer(FakeLLMClient(["180 derece [menemen-1]."]), R()).answer("Kaç derecede?", HITS[:1], "followup")
    b = GroundedAnswerer(FakeLLMClient(["Bilmiyorum [menemen-1]."]), Repo()).answer("Kaç derecede?", HITS[:1], "followup")
    assert "sıcaklığı" not in a.text and "sıcaklığı" in b.text


@pytest.mark.parametrize("msg", ["Bu tarif kaç kişilik?", "Bu tarifi sarımsak kullanmadan yapabilir miyim?",
                                 "Bu yemeği ertesi gün yiyebilir miyim?", "Bunu fırında yapsam olur mu?"])
def test_context_free_recipe_reference_asks_which_recipe(msg):
    from recipe_assistant.assistant import CLARIFY_RECIPE
    parser = QueryParser(Dictionary.load())
    r = StubRetriever()
    bot = RecipeAssistant(RuleAnalyzer(parser), r, GroundedAnswerer(FakeLLMClient([]), Repo()))
    t = bot.respond(msg, ConversationState())
    assert t.answer.kind == "clarify" and t.answer.text == CLARIFY_RECIPE and r.queries == []


def test_recipe_reference_with_context_is_not_clarified():
    parser = QueryParser(Dictionary.load())
    bot = RecipeAssistant(RuleAnalyzer(parser), StubRetriever(),
                          GroundedAnswerer(FakeLLMClient(["[menemen-1]", "[menemen-1]"]), Repo()))
    s = ConversationState()
    bot.respond("Domates ve yumurta var", s)
    assert bot.respond("Bu tarif kaç kişilik?", s).answer.kind != "clarify"


class Vocab:
    def search(self, q, k):
        return []

    def unknown_terms(self, words):
        return [w for w in words if w in ("ramen",)]


@pytest.mark.parametrize("msg, kind", [
    ("Akşama farklı bir şeyler yapmak istiyorum, önerin var mı?", "clarify"),
    ("Canım güzel bir yemek çekti ama ne istediğimi bilmiyorum.", "clarify"),
    ("Ramen tarifi verir misin?", "not_found"),  # veride olmayan ad: bulunamadı kalır
])
def test_empty_result_vague_request_asks_back(msg, kind):
    from recipe_assistant.llm.answer import CLARIFY
    parser = QueryParser(Dictionary.load())
    bot = RecipeAssistant(RuleAnalyzer(parser), StubRetriever(), GroundedAnswerer(FakeLLMClient([]), Repo()),
                          vocabulary=Vocab())
    a = bot.respond(msg, ConversationState()).answer
    assert a.kind == kind and (a.text == CLARIFY) == (kind == "clarify")


@pytest.mark.parametrize("message, clarify", [
    ("Balık yemek istemiyorum, elimdeki malzemelerle başka ne yapabilirim?", True),  # malzemeler sayılmadı
    ("Evde ne varsa değerlendirmek istiyorum, sana malzemeleri saysam yemek önerir misin?", True),
    ("Soğan sevmiyorum", False),  # yalnız tercih: uygun tarifler döner (494e6db)
    ("Elimdeki malzemeler patates ve yumurta", False),
])
def test_unlisted_own_ingredients_ask_for_them(message, clarify):
    class Ret:
        def search(self, q, k):
            return list(HITS)

    bot = RecipeAssistant(RuleAnalyzer(QueryParser(Dictionary.load())), Ret(), GroundedAnswerer(None, Repo()))
    t = bot.respond(message, ConversationState())
    assert (t.answer.kind == "clarify") is clarify, (t.intent, t.answer.kind)


@pytest.mark.parametrize("title_score, first", [(0.9, "omlet-2"), (0.5, "menemen-1")])
def test_recipe_question_brings_strong_title_match_even_if_not_retrieved(title_score, first):
    class Titles:
        def search(self, q, k):
            assert q.categories == []  # LLM'in eklediği kategori ('tavuk' -> 'Et') yemek adı eşlemesini süzmez
            return [Hit("omlet-2", title_score)]

        def has_dish(self, name):  # gerçek dizin gibi: ad yalnızca başlıkta gerçekten geçiyorsa doğrulanır
            return title_score >= 0.8

    class Ret:
        def search(self, q, k):
            return [Hit("menemen-1", 1.0, [])]  # getirici başlığı en iyi eşleşen tarifi hiç döndürmemiş

    import json
    from recipe_assistant.llm.analysis import LLMAnalyzer
    analysis = json.dumps({"standalone_query": "fırında omlet", "intent": "recipe", "ingredients": [], "excluded": [],
                           "removed": [], "dish_name": "fırında omlet", "categories": ["Kahvaltı"], "count": None})
    bot = RecipeAssistant(LLMAnalyzer(FakeLLMClient([analysis]), QueryParser(Dictionary.load())), Ret(),
                          GroundedAnswerer(None, Repo()), titles=Titles())
    s = ConversationState()
    t = bot.respond("Fırında omlet nasıl yapılır?", s)
    assert t.answer.recipe_ids[0] == first and s.active_recipe_id == first


def test_followup_sends_full_steps_of_active_recipe_others_truncated():
    llm = FakeLLMClient(["[menemen-1]", "[menemen-1]"])
    g = GroundedAnswerer(llm, Repo())
    g.answer("Kaç derecede?", HITS[:1], "followup")
    g.answer("Yumurta ve domates var", HITS, "ingredients")
    full, short = (c["messages"][1]["content"] for c in llm.calls)
    steps = "Domatesleri doğrayın. " * 80
    assert steps.strip() in full and " …" not in full  # takip: aktif tarifin yapılışı tam (1760 karakter)
    assert steps.strip() in short and "[metin burada" not in short  # öneri listesinde de ilk tarifin yapılışı tam


def test_other_recipes_steps_are_cut_and_marked():
    long = "Malzemeleri 1.5 saat pişirin.Sonra 2,5 bardak su ekleyin! " * 60
    g = GroundedAnswerer(None, None)
    a, b = (RecipeCard(i, i, "un", long) for i in ("bir-1", "iki-2"))
    lead, other = g.context([a, b], {"bir-1": Hit("bir-1", 1.0), "iki-2": Hit("iki-2", 0.9)}).split("\n\n")
    assert long in lead and re.search(r"(pişirin\.|ekleyin!) … \[metin burada kesildi\]$", other)  # cümle sonunda
    assert LLM_STEPS_CHARS == 1500 and 1400 < len(other) < 1600


def test_steps_without_sentence_end_are_cut_at_word():
    assert cut_steps("karıştırın " * 20, 25) == "karıştırın karıştırın" and cut_steps("Kısa.", 25) == "Kısa."


@pytest.mark.parametrize("reply, noted", [
    ("Bir [bir-1].\n\n3. **iki** [iki-2]\n**Yapılışı:** Kavurun, sarımsak ekleyin.", True),
    ("Bir [bir-1].\n\niki [iki-2] yapılışı: Kavurun. (Tarif metni burada kesildiği için kalan adımları veremiyorum.)", False),
    ("Bir [bir-1].\n\nDiğer seçenek: iki [iki-2], sarımsak eksik.", False)])
def test_cut_steps_told_for_other_recipe_are_disclosed(reply, noted):
    class Two:
        def cards(self, ids):
            return [RecipeCard("bir-1", "bir", "un", "Pişirin."), RecipeCard("iki-2", "İki", "un", "Karıştırın. " * 200)]
    a = GroundedAnswerer(FakeLLMClient([reply]), Two()).answer("tarif", [Hit("bir-1", 1.0), Hit("iki-2", 0.9)], "ingredients")
    assert ("İki tarifinin yapılışı uzun" in a.text) is noted


def test_overlong_lead_recipe_adds_note_by_code():
    class Long:
        def cards(self, ids):
            return [RecipeCard("uzun-1", "Uzun Tarif", "un", "Karıştırın. " * 400)]
    a = GroundedAnswerer(FakeLLMClient(["Karıştırın [metin burada kesildi] [uzun-1]"]), Long()).answer("tarif", [Hit("uzun-1", 1.0)], "recipe")
    assert 'tamamı "Nasıl yapılır" bölümünde' in a.text and "kesildi]" not in a.text


def test_related_title_short_dish_words():
    from recipe_assistant.llm.answer import related_title
    assert related_title("Glutensiz Kek", "kek") and related_title("Fırında Tavuk But", "fırında tavuk patates")
    assert not related_title("Ege Çöp Şiş", "sushi") and not related_title("Beyti Kebabı", "japon sushi")


@pytest.mark.parametrize("message", [
    "ya akşama ne pişirsem hiç bi fikrim yok",
    "Canım güzel bir yemek çekti ama ne istediğimi bilmiyorum.",
])
def test_vague_conversational_sentences_ask_instead_of_not_found(message):
    class Ret:
        def search(self, q, k):
            return []

    class Vocab:  # sözlükte olmayan her sözcük 'bilinmeyen' sayılır (gerçek dizin gibi)
        def unknown_terms(self, words):
            return list(words)

    bot = RecipeAssistant(RuleAnalyzer(QueryParser(Dictionary.load())), Ret(), GroundedAnswerer(None, Repo()),
                          vocabulary=Vocab())
    assert bot.respond(message, ConversationState()).answer.kind == "clarify"


@pytest.mark.parametrize("message, clarify", [
    ("Evde kaşar yok, beyaz peynir kullansam olur mu?", True),  # konuşmada tarif yok: hangi tarif?
    ("Ayçiçek yağı yerine zeytinyağı kullanabilir miyim?", True),
    ("Domates ve yumurta var, ne yapabilirim?", False),
])
def test_substitution_without_recipe_context_asks_which_recipe(message, clarify):
    class Ret:
        def search(self, q, k):
            return list(HITS)

    bot = RecipeAssistant(RuleAnalyzer(QueryParser(Dictionary.load())), Ret(), GroundedAnswerer(None, Repo()))
    t = bot.respond(message, ConversationState())
    assert (t.answer.kind == "clarify") is clarify, (t.intent, t.answer.kind)


def _llm_bot(intent, ret, **kw):
    import json
    from recipe_assistant.llm.analysis import LLMAnalyzer
    analysis = json.dumps({"standalone_query": "akşam yemeği önerisi", "intent": intent, "ingredients": [],
                           "excluded": [], "removed": [], "dish_name": kw.pop("dish", None), "categories": [],
                           "count": None})
    return RecipeAssistant(LLMAnalyzer(FakeLLMClient([analysis]), QueryParser(Dictionary.load())), ret,
                           GroundedAnswerer(FakeLLMClient(["[menemen-1]"]), Repo()), **kw)


@pytest.mark.parametrize("intent, clarify", [("vague", True), ("category", False)])
def test_vague_intent_asks_back_even_with_results(intent, clarify):
    class Ret:
        def search(self, q, k):
            return list(HITS)

    t = _llm_bot(intent, Ret()).respond("Akşam yemeğinde değişiklik istiyorum ama aklıma bir şey gelmiyor", ConversationState())
    assert (t.answer.kind == "clarify") is clarify, t.answer.kind
    assert (t.answer.recipe_ids == []) is clarify


@pytest.mark.parametrize("message, clarify", [
    ("Bu böreği hazırlamak için hangi malzemeleri almam gerekiyor?", True),  # bağlamsız 'bu X'
    ("Şu çorbayı nasıl koyulaştırırım?", True),
    ("Bu akşam tavuk ve patates var, ne yapabilirim?", False),  # 'bu akşam' atıf değil
])
def test_contextless_this_dish_reference_asks_which_recipe(message, clarify):
    class Ret:
        def search(self, q, k):
            return list(HITS)

    bot = RecipeAssistant(RuleAnalyzer(QueryParser(Dictionary.load())), Ret(), GroundedAnswerer(None, Repo()))
    t = bot.respond(message, ConversationState())
    assert (t.answer.kind == "clarify") is clarify, (t.intent, t.answer.kind)


def test_empty_result_retried_with_main_ingredient():
    class Ret:
        def __init__(self):
            self.queries = []

        def search(self, q, k):
            self.queries.append(q)
            return list(HITS) if "hamsi" in q.ingredients and not q.dish_name else []

    parser = QueryParser(Dictionary.load())
    r = Ret()
    bot = RecipeAssistant(RuleAnalyzer(parser), r, GroundedAnswerer(None, Repo()), relax=parser.relax)
    t = bot.respond("Tavada balık pişirmek istiyorum, kurumaması için nasıl pişirmeliyim?", ConversationState())
    assert t.answer.recipe_ids and len(r.queries) == 2, (t.answer.kind, len(r.queries))


def test_diet_question_gets_no_diet_label_note():
    a = GroundedAnswerer(None, Repo()).answer("Laktoz tüketemiyorum, tatlı önerir misin?", HITS[:1], "category")
    assert "Diyet uygunluğu veride işaretli değil" in a.text


@pytest.mark.parametrize("use_llm_analysis", [False, True])
def test_ordinal_followup_names_the_recipe_for_the_llm(use_llm_analysis):
    import json
    from recipe_assistant.llm.analysis import LLMAnalyzer
    parser = QueryParser(Dictionary.load())
    replies = [json.dumps({"standalone_query": "ikinci tarifin malzemeleri", "intent": "followup"})] \
        if use_llm_analysis else []
    analyzer = LLMAnalyzer(FakeLLMClient(replies), parser) if use_llm_analysis else RuleAnalyzer(parser)
    answer_llm = FakeLLMClient(["Omlet: yumurta, tereyağı [omlet-2]"])
    bot = RecipeAssistant(analyzer, StubRetriever(), GroundedAnswerer(answer_llm, Repo()))
    s = ConversationState(last_recipe_ids=["menemen-1", "omlet-2"], last_titles=["Menemen", "Omlet"],
                          active_recipe_id="menemen-1")
    t = bot.respond("İkincisinin malzemeleri neler?", s)
    assert t.answer.recipe_ids == ["omlet-2"] and s.active_recipe_id == "omlet-2"
    question = answer_llm.calls[0]["messages"][1]["content"].split("Soru:")[-1]
    assert "Omlet" in question and "kincisi" not in question, question


def test_name_ordinal_keeps_message_without_ordinal():
    from recipe_assistant.llm.analysis import name_ordinal
    assert name_ordinal("Kaç kişilik?", "Omlet") == "Kaç kişilik?"
    assert name_ordinal("Sonuncusunu fırında yapabilir miyim?", "Fırın Sütlaç") == "\"Fırın Sütlaç\" tarifini fırında yapabilir miyim?"


@pytest.mark.parametrize("ingredients, out_of_scope", [([], True), (["domates"], False)])
def test_out_of_scope_question_gets_no_recipe_cards(ingredients, out_of_scope):
    """Analiz 'other' der ve malzeme/kategori/yemek adı yoksa (hava durumu, döviz): arama yapılmaz, kart gösterilmez."""
    import json
    from recipe_assistant.llm.analysis import LLMAnalyzer
    from recipe_assistant.llm.answer import OUT_OF_SCOPE

    class Ret:
        def __init__(self):
            self.calls = 0

        def search(self, q, k):
            self.calls += 1
            return list(HITS)

    analysis = json.dumps({"standalone_query": "yarın hava durumu", "intent": "other", "ingredients": ingredients})
    answer_llm = FakeLLMClient(["Hava durumu bilgisi verilerimde yok. [menemen-1]"])
    r = Ret()
    bot = RecipeAssistant(LLMAnalyzer(FakeLLMClient([analysis]), QueryParser(Dictionary.load())), r,
                          GroundedAnswerer(answer_llm, Repo()))
    a = bot.respond("Yarın hava nasıl olacak?" if out_of_scope else "Domatesi nasıl saklarım?", ConversationState()).answer
    if out_of_scope:
        assert a.text == OUT_OF_SCOPE and a.recipe_ids == [] and a.kind == "not_found"
        assert r.calls == 0 and answer_llm.calls == []
    else:
        assert a.recipe_ids and r.calls == 1


@pytest.mark.parametrize("message, dish", [
    ("şekersiz baklava tarifi verir misin", "baklava"),  # '-sız' niteleyici atlanır
    ("güveç kabı tarifi", "güveç"),  # baş sözcük eşleşmezse ilk eşleşen sözcük
    ("tavuk sote yapcam ama biberi az olsun", "tavuk sote"),  # konuşma dili 'yapcam'; malzeme notu yemeği ezmez
    ("bir çorba tarifi verir misin", None),  # kategori sözcüğü yemek adı değildir
])
def test_dish_name_takes_priority_over_ingredients_and_modifiers(message, dish):
    class Titles:
        known = {"baklava": "baklava-1", "güveç": "guvec-1", "tavuk sote": "sote-1"}

        def has_dish(self, name):
            return name in self.known

        def search(self, q, k):
            name = " ".join(q.keywords).lower()
            return [Hit(self.known[name], 1.0)] if name in self.known else []

    class Ret:
        def search(self, q, k):
            return [Hit("menemen-1", 1.0, [])]

    class AllKnown:
        def unknown_terms(self, words):
            return []

    bot = RecipeAssistant(RuleAnalyzer(QueryParser(Dictionary.load())), Ret(), GroundedAnswerer(None, Repo()),
                          titles=Titles(), vocabulary=AllKnown())
    assert bot._dish_name(message) == dish
    t = bot.respond(message, ConversationState())
    if dish:
        assert t.answer.kind != "clarify"


@pytest.mark.parametrize("message, dish", [
    ("japon ramen tarifi", None),  # 'ramen' veride yok: 'japon' tek sözcüğüne düşülmez (ret korunur)
    ("fırınsız baklava tarifi", "baklava"),  # niteleyici veride geçen bir sözcük: tek sözcüğe düşülür
])
def test_single_word_fallback_needs_other_words_known(message, dish):
    class Titles:
        def has_dish(self, name):
            return name in ("japon", "baklava")

        def search(self, q, k):
            return []

    class Vocab:
        def unknown_terms(self, words):
            return [w for w in words if w == "ramen"]

    bot = RecipeAssistant(RuleAnalyzer(QueryParser(Dictionary.load())), StubRetriever(), GroundedAnswerer(None, Repo()),
                          titles=Titles(), vocabulary=Vocab())
    assert bot._dish_name(message) == dish


def test_dish_name_prefers_trailing_phrase_over_leading_adjective():
    """'Bana leziz bir mercimek köftesi tarifi': baştaki sıfat ('leziz') bir başlıkta geçse de ad sondaki öbektir."""
    class Titles:
        def has_dish(self, name):
            return name in ("leziz", "mercimek köftesi")

        def search(self, q, k):
            return []

    class AllKnown:
        def unknown_terms(self, words):
            return []

    bot = RecipeAssistant(RuleAnalyzer(QueryParser(Dictionary.load())), StubRetriever(), GroundedAnswerer(None, Repo()),
                          titles=Titles(), vocabulary=AllKnown())
    assert bot._dish_name("bana leziz bir mercimek köftesi tarifi verir misin") == "mercimek köftesi"


@pytest.mark.parametrize("message, known, dish", [
    ("bana ev yapımı lahmacun tarifi", {"yapımı", "lahmacun"}, "lahmacun"),  # baş sözcük sonda
    ("mantı hamuru tarifi", {"mantı", "hamuru"}, "mantı"),  # iyelikli baş ('hamuru') sona kalır
    ("nohutla farklı bir çorba yapmak istiyorum", {"nohutla"}, None),  # kategori sözcüklü öbek: yalnız tam ad
])
def test_single_word_fallback_order(message, known, dish):
    class Titles:
        def has_dish(self, name):
            return name in known

        def search(self, q, k):
            return []

    class AllKnown:
        def unknown_terms(self, words):
            return []

    bot = RecipeAssistant(RuleAnalyzer(QueryParser(Dictionary.load())), StubRetriever(), GroundedAnswerer(None, Repo()),
                          titles=Titles(), vocabulary=AllKnown())
    assert bot._dish_name(message) == dish


@pytest.mark.parametrize("message, clarify", [
    ("Baklavanın içine ceviz koymak istemiyorum, yerine ne kullanabilirim?", False),  # yemek adı var: o aranır
    ("Tarifteki tereyağı yerine zeytinyağı kullansam olur mu?", True),  # yemek adı yok: hangi tarif sorulur
])
def test_substitution_with_named_dish_searches_the_dish(message, clarify):
    class Titles:
        def has_dish(self, name):
            return name.startswith("baklava")

        def search(self, q, k):
            return [Hit("baklava-1", 0.9)]

    class Ret:
        def search(self, q, k):
            return list(HITS)

    class AllKnown:
        def unknown_terms(self, words):
            return []

    bot = RecipeAssistant(RuleAnalyzer(QueryParser(Dictionary.load())), Ret(), GroundedAnswerer(None, Repo()),
                          titles=Titles(), vocabulary=AllKnown())
    t = bot.respond(message, ConversationState())
    assert (t.answer.kind == "clarify") is clarify, (t.intent, t.answer.kind)


def test_substitution_leading_dish_goes_first():
    class Titles:
        def has_dish(self, name):
            return name.startswith("baklava")

        def search(self, q, k):
            return [Hit("baklava-1", 0.5)]

        def dish_recipe(self, name):
            return "baklava-1"

    class Ret:
        def search(self, q, k):
            return list(HITS)

    class AllKnown:
        def unknown_terms(self, words):
            return []

    bot = RecipeAssistant(RuleAnalyzer(QueryParser(Dictionary.load())), Ret(), GroundedAnswerer(None, Repo()),
                          titles=Titles(), vocabulary=AllKnown())
    t = bot.respond("Baklava yaparken ceviz yerine fındık kullanabilir miyim?", ConversationState())
    assert [h.recipe_id for h in t.hits][0] == "baklava-1"


def test_menu_note_for_multi_course_requests():
    a = GroundedAnswerer(None, Repo()).answer("Misafirlere iki çeşit yemek ve tatlı önerir misin?", HITS[:1], "category")
    assert "Menü/yemek eşleştirme bilgisi veride yok" in a.text


@pytest.mark.parametrize("message, dish", [
    ("Meksika mutfağından kolay bir yemek öner", "meksika"),
    ("Kuskus nasıl pişirilir", "kuskus"),
])
def test_cuisine_and_how_to_cook_patterns_are_dish_requests(message, dish):
    class Titles:
        def has_dish(self, name):
            return name in ("meksika", "kuskus")

        def search(self, q, k):
            return []

    class AllKnown:
        def unknown_terms(self, words):
            return []

    bot = RecipeAssistant(RuleAnalyzer(QueryParser(Dictionary.load())), StubRetriever(), GroundedAnswerer(None, Repo()),
                          titles=Titles(), vocabulary=AllKnown())
    assert bot._dish_name(message) == dish


@pytest.mark.parametrize("q, noted", [("Şeker hastasıyım, tatlı önerir misin?", True), ("Diyabetim var, kek?", True),
                                      ("Şekerli bir tatlı öner", False)])
def test_diabetes_health_note_added_by_code(q, noted):
    from recipe_assistant.llm.answer import DIABETES_NOTE
    for llm in (None, FakeLLMClient(["Tatlı [menemen-1]"])):
        a = GroundedAnswerer(llm, Repo()).answer(q, HITS[:1], "category")
        assert (DIABETES_NOTE in a.text) is noted
    assert "sağlık önerisi değildir" in DIABETES_NOTE and "bal" in DIABETES_NOTE


def test_cuisine_phrase_does_not_override_named_dish():
    """'Mısır mutfağından koshari tarifi': yemek adı 'koshari'dir; mutfak adı ('mısır') yemek sanılmaz."""
    class Titles:
        def has_dish(self, name):
            return name in ("mısır", "meksika")

        def search(self, q, k):
            return []

    class Vocab:
        def unknown_terms(self, words):
            return [w for w in words if w == "koshari"]

    bot = RecipeAssistant(RuleAnalyzer(QueryParser(Dictionary.load())), StubRetriever(), GroundedAnswerer(None, Repo()),
                          titles=Titles(), vocabulary=Vocab())
    assert bot._dish_name("Bana Mısır mutfağından kolay bir koshari tarifi verir misin?") is None


def test_vague_turn_after_recipe_context_asks_instead_of_searching_with_previous_message():
    """Önceki turda tarif konuşulmuş olsa da yeni tur kendi başına belirsizse ('Akşama ne yesem?') netleştirme sorulur;
    önceki mesajla birleşmiş metinle (ör. 'ikincisi yesem') arama yapılmaz."""
    class Ret:
        def __init__(self):
            self.calls = 0

        def search(self, q, k):
            self.calls += 1
            return list(HITS)

    r = Ret()
    bot = RecipeAssistant(RuleAnalyzer(QueryParser(Dictionary.load())), r, GroundedAnswerer(None, Repo()))
    s = ConversationState(messages=["İkincisi nasıl yapılır?"], last_recipe_ids=["menemen-1"], active_recipe_id="menemen-1")
    t = bot.respond("Akşama ne yesem?", s)
    assert t.answer.kind == "clarify" and r.calls == 0


@pytest.mark.parametrize("q, noted", [("Fıstık alerjim var, ne yapabilirim?", True), ("Çölyak hastası için ekmek", True),
                                      ("Laktoz intoleransım var, tatlı öner", True), ("Fıstıklı bir tatlı öner", False)])
def test_allergy_health_note_added_by_code(q, noted):
    from recipe_assistant.llm.answer import ALLERGY_NOTE
    for llm in (None, FakeLLMClient(["Tatlı [menemen-1]"])):
        a = GroundedAnswerer(llm, Repo()).answer(q, HITS[:1], "category")
        assert (ALLERGY_NOTE in a.text) is noted
    assert "sağlık önerisi değildir" in ALLERGY_NOTE and "malzeme listesini" in ALLERGY_NOTE


def test_allergy_note_on_softened_celiac():
    from recipe_assistant.llm.answer import ALLERGY_NOTE
    assert ALLERGY_NOTE in GroundedAnswerer(None, Repo()).answer("Çölyağım var, kahvaltı?", HITS[:1], "category").text


@pytest.mark.parametrize("text, noted", [
    ("Kaşarın yerine lor kullanabilirsiniz [borek-1].", True), ("Sütün yerine su da olur [borek-1].", True),
    ("Baharatlı seçenekler yerine yumuşak tarifler [borek-1].", False),  # malzeme değil
    ("Tereyağı yerine sıvı yağ sürebilirsiniz [borek-1].", False)])  # tarifin kendi önerisi
def test_substitution_note_only_for_real_substitution(text, noted):
    from recipe_assistant.llm.answer import SUBSTITUTE_NOTE

    class One:
        def cards(self, ids):
            return [RecipeCard("borek-1", "Börek", "kaşar peyniri, süt, tereyağı, yufka", "Yufkaya tereyağı yerine sıvı yağ da sürebilirsiniz.")]
    a = GroundedAnswerer(FakeLLMClient([text]), One()).answer("kahvaltılık bir şey öner", [Hit("borek-1", 1.0)], "category")
    assert (SUBSTITUTE_NOTE in a.text) is noted


@pytest.mark.parametrize("question, noted", [
    ("Sarımsaksız yapsak olur mu?", True), ("Biber olmadan olur mu?", True), ("yumurtasız olur mu", True),
    ("şekersiz olsun", False), ("firinsiz olsun", False), ("Bunu fırınsız yapabilir miyim?", False)])  # süzgeç ya da gereç
def test_substitution_note_for_question(question, noted):
    from recipe_assistant.llm.answer import SUBSTITUTE_NOTE
    assert (SUBSTITUTE_NOTE in GroundedAnswerer(None, Repo()).answer(question, HITS[:1], "followup").text) is noted


@pytest.mark.parametrize("q, scaled, meta", [
    ("Bunu 4 kişiye göre yaz", True, False), ("8 kişilik yapmak için miktarları nasıl ayarlarım?", True, False),
    ("Ölçüleri iki katına çıkarır mısın?", True, False), ("Altı kişi için nasıl yapılır?", True, False),
    ("Bu tarif kaç kişilik?", False, True), ("4 kişiye göre yaz, ne kadar sürer?", True, True), ("Menemen nasıl yapılır?", False, False)])
def test_scaling_note_points_to_amounts_in_the_source(q, scaled, meta):
    from recipe_assistant.llm.answer import SCALE_NOTE, SYSTEM_PROMPT
    a = GroundedAnswerer(None, Repo()).answer(q, HITS[:1], "followup")
    assert (SCALE_NOTE in a.text, NO_META in a.text) == (scaled, meta)
    assert "kaç kişilik" in SCALE_NOTE and "Nasıl yapılır" in SCALE_NOTE and "veride miktar yok" in SYSTEM_PROMPT


@pytest.mark.parametrize("reply, end", [
    ("Soğanı kavurun. Domatesi ekleyin [omlet-2]. Sonra tencerenin kapağını", "ekleyin [omlet-2]."),
    ("1. Soğanı kavurun.\n2. Suyu ekleyin.\n3.", "Suyu ekleyin."),  # madde numarası cümle sonu değil
    ("Soğanı kavurun. 1.5 saat", "Soğanı kavurun.")])
def test_answer_cut_at_token_limit_ends_at_sentence_with_note(reply, end):
    llm = FakeLLMClient([LLMResponse(reply, truncated=True), reply])
    g = GroundedAnswerer(llm, Repo())
    text = g.answer("omlet tarifi", HITS[1:], "recipe").text
    assert text.split("\n\n")[0].endswith(end) and text.count(TRUNCATED_NOTE) == 1
    assert TRUNCATED_NOTE.startswith("Not:") and '"Nasıl yapılır" bölümünde' in TRUNCATED_NOTE
    assert llm.calls[0]["max_tokens"] == LLM_ANSWER_MAX_TOKENS
    assert TRUNCATED_NOTE not in g.answer("omlet tarifi", HITS[1:], "recipe").text  # kesilmeyen yanıt değişmez


def test_cut_answer_of_overlong_recipe_has_one_note():
    class Long:
        def cards(self, ids):
            return [RecipeCard("uzun-1", "Uzun Tarif", "un", "Karıştırın. " * 400)]
    llm = FakeLLMClient([LLMResponse("Karıştırın [uzun-1]. Sonra", truncated=True)])
    text = GroundedAnswerer(llm, Long()).answer("tarif", [Hit("uzun-1", 1.0)], "recipe").text
    assert text.count("Nasıl yapılır") == 1


@pytest.mark.parametrize("said,want", [
    ("Patates elinde, evde tereyağı olduğunu varsayarak şu tarifleri deneyebilirsin:", "Şu tariflere bakabilirsin:"),
    ("Güzel seçim. Tuz ve tereyağının evde olduğunu varsaydım. Afiyet olsun.", "Güzel seçim. Afiyet olsun."),
    ("1. **Omlet** [omlet-2]\n   * **Not:** Ekmeğin evde olduğunu varsaydım.\nSon.", "1. **Omlet** [omlet-2]\nSon."),
    ("Tereyağının evde olduğunu varsayarak **Omlet** [omlet-2] yapabilirsin.", "**Omlet** [omlet-2]."),
    ("Karabiber ve tuz evde olduğunu varsaydım.", None),
    ("Tek eksik tereyağı, tuzu evde varsaydım.", None),
    ("Tereyağını ekleyin.", None),
])
def test_assumption_sentence_never_names_a_missing_ingredient(said, want):
    """Model eksik malzemeyi 'evde var' sayamaz; doğru varsayım cümlesi ve atıf kalır."""
    from recipe_assistant.llm.answer import drop_wrong_assumption
    assert drop_wrong_assumption(said, ["tereyağı", "ekmek"]) == (said if want is None else want)


def test_answer_drops_assumption_about_missing():
    """Uçtan uca: eksikte tereyağı varken 'varsayarak' cümlesi yanıta girmez."""
    llm = FakeLLMClient(["Evde tereyağı olduğunu varsayarak şunu öneririm:\n1. **Omlet** [omlet-2]"])
    ans = GroundedAnswerer(llm, Repo()).answer("yumurtam var", [Hit("omlet-2", 1.0, matched=["yumurta"], missing=["tereyağı"])], "ingredients")
    assert "varsay" not in ans.text and "[omlet-2]" in ans.text and "eksik: tereyağı" in ans.text
