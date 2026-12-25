"""StructuredMatcher ve KeywordRetriever entegrasyon testleri (sentetik tarifler). Veritabanı yoksa atlanır."""
import json
from dataclasses import replace

import pytest

from recipe_assistant.db.load_dictionary import apply_dictionary
from recipe_assistant.db.load_recipes import load
from recipe_assistant.ingest.canonical import Dictionary
from recipe_assistant.retrieval.base import Retriever
from recipe_assistant.retrieval.keyword import KeywordRetriever
from recipe_assistant.retrieval.query_parser import QueryParser
from recipe_assistant.retrieval.structured import StructuredMatcher


def recipe(rid, title, cats, lines, steps="Pişirin."):
    ings = [{"raw": l, "group": None, "quantity_min": None, "quantity_max": None, "unit": None, "name": l,
             "note": None, "optional": l.startswith("isteğe")} for l in lines]
    return {"recipe_id": rid, "title": title, "categories": cats, "source_name": "t", "source_dataset": "t",
            "license_note": "t", "ingredients": ings, "steps_text": steps, "servings": None, "prep_min": None,
            "cook_min": None, "content_hash": rid}


RECIPES = [
    recipe("menemen", "Menemen", ["Kahvaltı"], ["yumurta", "domates", "yeşil biber", "soğan", "tuz"],
           "Domatesleri doğrayın, yumurtaları kırın."),
    recipe("sogansiz-menemen", "Soğansız Menemen", ["Kahvaltı"], ["yumurta", "domates", "yeşil biber", "tuz"]),
    recipe("haslama", "Haşlanmış Yumurta", ["Kahvaltı"], ["yumurta", "su"]),
    recipe("mercimek", "Mercimek Çorbası", ["Çorba"], ["kırmızı mercimek", "soğan", "havuç", "tereyağı"],
           "Mercimeği yıkayın ve haşlayın."),
    recipe("ezogelin", "Ezogelin Çorbası", ["Çorba"], ["kırmızı mercimek", "bulgur", "pirinç", "soğan"]),
]


@pytest.fixture
def db(conn, tmp_path):
    p = tmp_path / "r.jsonl"
    p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in RECIPES), encoding="utf-8")
    load(conn, p)
    apply_dictionary(conn)
    conn.commit()
    return conn


@pytest.fixture(scope="module")
def parser():
    return QueryParser(Dictionary.load())


def ids(hits):
    return [h.recipe_id for h in hits]


def test_retrievers_follow_protocol(db):
    assert isinstance(StructuredMatcher(db), Retriever)
    assert isinstance(KeywordRetriever(db), Retriever)


def test_full_coverage_ranks_first_and_missing_list(db, parser):
    hits = StructuredMatcher(db).search(parser.parse("Yumurta, domates, biber ve soğan var"), 10)
    assert ids(hits)[0] == "menemen"  # üst malzeme 'biber' alt türü 'yeşil biber'i karşılar; tuz staple
    assert hits[0].missing == []
    assert "mercimek" in ids(hits)  # soğan ortak: kısmi eşleşme, eksikleriyle
    merc = next(h for h in hits if h.recipe_id == "mercimek")
    assert merc.missing == ["havuç", "kırmızı mercimek", "tereyağı"]


def test_assumed_staples_only_from_required_lines_and_not_when_mentioned(db):
    db.execute("UPDATE recipe_ingredients SET optional = true WHERE recipe_id = 'haslama' AND raw = 'su'")
    m = StructuredMatcher(db)
    assert m.assumed("menemen", {"yumurta"}) == ["tuz"]
    assert m.assumed("menemen", {"yumurta", "tuz"}) == []  # kullanıcı yazdı ya da dışladı
    assert m.assumed("haslama", set()) == [] and m.assumed("mercimek", set()) == []  # isteğe bağlı satır; temel yok


def test_excluded_ingredient_filters_recipe_and_parent(db, parser):
    hits = StructuredMatcher(db).search(parser.parse("Yumurta ve domates var, soğan olmasın"), 10)
    assert "menemen" not in ids(hits) and "sogansiz-menemen" in ids(hits)
    hits = StructuredMatcher(db).search(parser.parse("Yumurta var, biber istemiyorum"), 10)
    assert {"menemen", "sogansiz-menemen"}.isdisjoint(ids(hits))


def test_category_only_query(db, parser):
    hits = StructuredMatcher(db).search(parser.parse("2 çorba önerir misin?"), 10)
    assert set(ids(hits)) == {"mercimek", "ezogelin"}


def test_keyword_title_weighted(db, parser):
    hits = KeywordRetriever(db).search(parser.parse("Mercimek çorbası nasıl yapılır?"), 10)
    assert ids(hits)[0] == "mercimek"
    assert KeywordRetriever(db).search(parser.parse("Ramen tarifi verir misin?"), 10) == []


def test_keyword_filters(db, parser):
    r = KeywordRetriever(db)
    assert "menemen" not in ids(r.search(parser.parse("Menemen tarifi, soğan olmasın"), 10))
    assert ids(r.search(parser.parse("menemen çorba"), 10)) == []  # kategori sert filtre


class FakeEmbedder:
    """Sözcük varlığına göre 5 boyutlu, normalize vektör üreten sahte model (GPU/ağ gerekmez)."""

    model_id = "fake/model"
    dim = 5
    AXES = (("menemen", "yumurta"), ("çorba", "mercimek"), ("bulgur",), ("havuç",), ("ramen",))

    def __init__(self):
        self.encoded = 0

    def _enc(self, texts):
        import numpy as np
        out = np.array([[sum(w in t.lower() for w in ax) for ax in self.AXES] for t in texts], dtype=np.float32) + 0.01
        self.encoded += len(texts)
        return out / np.linalg.norm(out, axis=1, keepdims=True)

    encode_queries = encode_documents = _enc


def test_embedding_index_is_idempotent(db):
    from recipe_assistant.embedding.store import index_embeddings
    e = FakeEmbedder()
    first = index_embeddings(db, e)
    assert first["encoded"] == len(RECIPES) * 3 and first["skipped"] == 0
    again = index_embeddings(db, e)
    assert again["encoded"] == 0 and again["skipped"] == first["encoded"]
    db.execute("UPDATE recipes SET title = 'Bol Mercimek Çorbası' WHERE recipe_id = 'mercimek'")
    assert index_embeddings(db, e)["encoded"] == 1  # yalnızca değişen temsil yeniden kodlanır
    idx = db.execute("SELECT count(*) FROM pg_indexes WHERE tablename = 'recipe_embeddings' "
                     "AND indexdef LIKE '%hnsw%'").fetchone()[0]
    assert idx == 3


def test_semantic_retriever_ranks_and_filters(db, parser):
    from recipe_assistant.embedding.store import index_embeddings
    from recipe_assistant.retrieval.semantic import SemanticRetriever
    e = FakeEmbedder()
    index_embeddings(db, e)
    r = SemanticRetriever(db, e)
    assert isinstance(r, Retriever)
    hits = r.search(parser.parse("Mercimek çorbası tarifi"), 2)
    assert {h.recipe_id for h in hits} == {"mercimek", "ezogelin"} and hits[0].score <= 1.0001
    hits = r.search(parser.parse("menemen tarifi, soğan olmasın"), 5)
    assert "menemen" not in ids(hits) and "sogansiz-menemen" in ids(hits)


@pytest.fixture
def hybrid_parts(db):
    from recipe_assistant.embedding.store import index_embeddings
    from recipe_assistant.retrieval.semantic import SemanticRetriever
    e = FakeEmbedder()
    index_embeddings(db, e)
    from recipe_assistant.retrieval.title import TitleMatcher
    return StructuredMatcher(db), KeywordRetriever(db), SemanticRetriever(db, e), TitleMatcher(db)


@pytest.mark.parametrize("mode", ["weighted", "rrf"])
def test_hybrid_ranks_full_coverage_first_and_keeps_missing(hybrid_parts, parser, mode):
    from recipe_assistant.retrieval.hybrid import HybridRetriever
    h = HybridRetriever(*hybrid_parts, mode=mode)
    assert isinstance(h, Retriever)
    hits = h.search(parser.parse("Yumurta, domates, biber ve soğan var"), 3)
    top = hits[0] if mode == "weighted" else next(x for x in hits if x.recipe_id == "menemen")  # RRF yalnız sıraya bakar
    assert top.recipe_id == "menemen" and top.missing == [] and set(top.matched) == {"yumurta", "domates", "biber", "soğan"}


def test_hybrid_title_question_and_filters(hybrid_parts, parser):
    from recipe_assistant.retrieval.hybrid import HybridRetriever
    h = HybridRetriever(*hybrid_parts)
    assert ids(h.search(parser.parse("Mercimek çorbası nasıl yapılır?"), 1)) == ["mercimek"]
    assert "menemen" not in ids(h.search(parser.parse("Menemen tarifi, soğan olmasın"), 10))
    assert set(ids(h.search(parser.parse("2 çorba önerir misin?"), 10))) == {"mercimek", "ezogelin"}


def test_hybrid_threshold_returns_empty_when_unsure(hybrid_parts, parser):
    from recipe_assistant.retrieval.hybrid import HybridRetriever
    q = parser.parse("Ramen tarifi verir misin?")
    _, conf = HybridRetriever(*hybrid_parts).candidates(q)
    assert conf < 1.0
    assert HybridRetriever(*hybrid_parts, threshold=conf + 0.01).search(q, 5) == []
    assert HybridRetriever(*hybrid_parts, threshold=conf).search(q, 5) != []
    ing = parser.parse("Yumurta, domates, biber ve soğan var")
    assert HybridRetriever(*hybrid_parts, threshold=0.99).search(ing, 5) != []  # malzeme kanıtı güvendir


def test_unknown_terms_and_confidence(hybrid_parts, parser):
    from recipe_assistant.retrieval.hybrid import HybridRetriever
    _, kw, _, _ = hybrid_parts
    assert kw.unknown_terms(["ramen", "menemen", "nasıl"]) == ["ramen"]
    h = HybridRetriever(*hybrid_parts)
    assert h.candidates(parser.parse("Mercimekli ramen çorbası"))[1] == 0.0  # kategori olsa da bilinmeyen ad
    assert h.candidates(parser.parse("2 çorba önerir misin?"))[1] == 1.0


@pytest.mark.parametrize("text, first", [
    ("mercimek corbasi nasil yapilir", "mercimek"),
    ("ezo gelin çorbası tarifi", "ezogelin"),
    ("menmen tarifi lazım", "menemen"),  # yazım hatası
    ("SOĞANSIZ MENEMEN", "sogansiz-menemen"),
])
def test_title_matcher(db, parser, text, first):
    from recipe_assistant.retrieval.title import TitleMatcher
    hits = TitleMatcher(db).search(parser.parse(text), 3)
    assert hits[0].recipe_id == first and 0 < hits[0].score <= 1


@pytest.mark.parametrize("gram, word, other", [
    ("salata", "salatalik", True), ("salata", "salatalikli", True), ("kek", "kekikli", True), ("pasta", "pastane", True), ("balik", "balikkesir", True),
    ("elma", "elmas", True), ("borek", "borekotu", True), ("bal", "balik", True),
    ("salata", "salatasi", False), ("salata", "salatalari", False), ("salatalik", "salatalikli", False), ("pasta", "pastasi", False),
    ("kahvalti", "kahvaltilik", False), ("hamuru", "hamurundan", False), ("tereyagi", "tereyaginda", False), ("patates", "patatesli", False)])
def test_title_word_that_only_starts_like_the_query_is_another_word(gram, word, other):
    from recipe_assistant.retrieval.title import is_other_word
    assert is_other_word(gram, word) is other


def test_type_request_does_not_match_lookalike_title(db, parser):  # 'salata öner' -> 'Salatalık Turşusu' geliyordu
    from recipe_assistant.retrieval.title import TitleMatcher
    for rid, name in (("menemen", "Salatalık Turşusu"), ("haslama", "Salatalık Salatası"), ("ezogelin", "Mevsim Salatası")):
        db.execute("UPDATE recipes SET title = %s WHERE recipe_id = %s", (name, rid))
    t = TitleMatcher(db)
    assert set(ids(t.search(replace(parser.parse("salata öner"), categories=[]), 5))) == {"haslama", "ezogelin"}
    assert "menemen" in ids(t.search(parser.parse("Salatalık var, ne yapabilirim?"), 5))


def test_title_matcher_no_match_and_filters(db, parser):
    from recipe_assistant.retrieval.title import TitleMatcher
    t = TitleMatcher(db)
    assert isinstance(t, Retriever)
    assert t.search(parser.parse("Ramen tarifi verir misin?"), 3) == []
    assert "menemen" not in ids(t.search(parser.parse("menemen, soğan olmasın"), 5))


def test_hybrid_title_typo_beats_unknown_word_rejection(hybrid_parts, parser):
    from recipe_assistant.retrieval.hybrid import HybridRetriever
    h = HybridRetriever(*hybrid_parts)
    q = parser.parse("ezo gelin çorbası nasıl yapılır")  # 'gelin' veride yok ama başlık eşleşmesi güçlü
    hits, conf = h.search(q, 1), h.candidates(q)[1]
    assert ids(hits) == ["ezogelin"] and conf > 0.8


@pytest.mark.parametrize("dish, expected", [
    ("Mercimek Çorbası", True), ("ezogelin", True), ("mercimek corbasi", True),  # katlama
    ("Mercimek Menemeni", False),  # sözcükler ayrı ayrı var, bu adla tarif yok
    ("lincor", False),  # sözcük sınırını aşan alt dize ('Ezogelin Çorbası' içinde): eşleşme sayılmaz
    ("menemen soğansız", True),  # sözcük sırası farklı, ikisi de aynı başlıkta ('Soğansız Menemen')
    ("ramen", False),
])
def test_title_has_dish(db, dish, expected):
    from recipe_assistant.retrieval.title import TitleMatcher
    assert TitleMatcher(db).has_dish(dish) is expected


def test_title_grams_include_turkified_variants():
    from recipe_assistant.retrieval.title import grams
    assert "sufle" in grams(["souffle"]) and "spagettibolonez" in grams(["spaghetti", "bolonez"])


def test_hybrid_rejects_named_dish_absent_from_titles(hybrid_parts, parser):
    from recipe_assistant.retrieval.hybrid import HybridRetriever
    h = HybridRetriever(*hybrid_parts)
    q = parser.parse("Mercimek menemeni nasıl yapılır")
    assert h.candidates(q)[1] > 0  # ad bilgisi yokken sözcükler veride geçtiği için ret yok
    q.dish_name = "mercimek menemeni"
    assert h.candidates(q)[1] == 0.0
    q2 = parser.parse("Ezogelin çorbası nasıl yapılır")
    q2.dish_name = "ezogelin çorbası"
    assert h.candidates(q2)[1] == 1.0


def test_concrete_retrievers_satisfy_narrow_protocols(hybrid_parts):
    from recipe_assistant.db.recipes import RecipeRepository, RecipeSource
    from recipe_assistant.retrieval.base import CoverageIndex, TitleIndex, Vocabulary
    structured, keyword, semantic, title = hybrid_parts
    assert isinstance(structured, CoverageIndex) and isinstance(keyword, Vocabulary)
    assert isinstance(title, TitleIndex) and isinstance(semantic, Retriever)
    assert isinstance(RecipeRepository(keyword._conn), RecipeSource)


def test_hybrid_single_known_ingredient_is_confident(hybrid_parts, parser):
    from recipe_assistant.retrieval.hybrid import HybridRetriever
    h = HybridRetriever(*hybrid_parts)
    q = parser.parse("Havucum var, ne yapabilirim?")
    assert q.ingredients == ["havuç"]
    cands, conf = h.candidates(q)
    assert conf == 1.0 and "mercimek" in ids(h.rank(cands, 5))


def test_hybrid_exclusion_only_request_returns_compliant_recipes(hybrid_parts, parser):
    from recipe_assistant.retrieval.hybrid import HybridRetriever
    h = HybridRetriever(*hybrid_parts, threshold=0.99)
    hits = h.search(parser.parse("Soğan sevmiyorum, soğansız yemek önerir misin?"), 10)
    assert hits and {"menemen", "mercimek", "ezogelin"}.isdisjoint(ids(hits))


def test_hybrid_single_ingredient_with_unknown_dish_still_rejected(hybrid_parts, parser):
    from recipe_assistant.retrieval.hybrid import HybridRetriever
    q = parser.parse("Havuçlu ramen tarifi")  # bilinmeyen yemek adı: malzeme kuralı reddi ezmez
    assert HybridRetriever(*hybrid_parts).candidates(q)[1] == 0.0


def test_recipe_cards_fields_in_order(db):
    from recipe_assistant.db.recipes import RecipeRepository
    c = RecipeRepository(db).cards(["menemen"])[0]
    assert c.steps == "Domatesleri doğrayın, yumurtaları kırın." and "yumurta" in c.ingredients.split(", ")


def test_recipe_detail_from_db(conn, tmp_path):
    from recipe_assistant.db.recipes import RecipeRepository
    r = recipe("borek", "Börek", ["Börek"], [], "Yufkaları serin.Fırına verin.")
    r["ingredients"] = [
        {"raw": "2 adet yufka", "group": None, "quantity_min": 2, "quantity_max": 2, "unit": "adet", "name": "yufka",
         "note": None, "optional": False},
        {"raw": "1 kase yoğurt (süzme)", "group": "Üzeri İçin", "quantity_min": 1, "quantity_max": 1, "unit": "kase",
         "name": "yoğurt", "note": "süzme", "optional": False}]
    p = tmp_path / "r.jsonl"
    p.write_text(json.dumps(r, ensure_ascii=False) + "\n", encoding="utf-8")
    load(conn, p)
    apply_dictionary(conn)
    d = RecipeRepository(conn).detail("borek")
    assert d.title == "Börek" and d.steps_text == "Yufkaları serin.Fırına verin."
    assert [(i.group, i.raw, i.unit, i.name, i.note) for i in d.ingredients] == [
        (None, "2 adet yufka", "adet", "yufka", None), ("Üzeri İçin", "1 kase yoğurt (süzme)", "kase", "yoğurt", "süzme")]
    assert "yufka" in d.ingredients[0].canonicals and d.servings is None
    assert RecipeRepository(conn).detail("yok-1") is None


@pytest.mark.parametrize("dish, expected", [
    ("menemen", "menemen"),  # ada en benzeyen başlık ('Soğansız Menemen' değil)
    ("menemen soğansız", "sogansiz-menemen"),
    ("ramen", None),
])
def test_title_dish_recipe_picks_title_containing_the_name(db, dish, expected):
    from recipe_assistant.retrieval.title import TitleMatcher
    assert TitleMatcher(db).dish_recipe(dish) == expected


def test_title_has_dish_two_letter_word_must_match_whole_word(db):
    from recipe_assistant.retrieval.title import TitleMatcher
    t = TitleMatcher(db)  # 'su' kısa sözcüğü atılmaz, tam sözcük olarak aranır: 'su menemen' adlı tarif yok
    assert t.has_dish("su menemen") is False and t.has_dish("menemen") is True


def test_unknown_terms_tolerates_ascii_and_one_typo(db):
    """Türkçe karaktersiz ('corbasi') ya da tek harf hatalı ('menmen', 'mercimke') sözcük veride var sayılır;
    gerçekten olmayan ad ('ramen') bilinmeyen kalır (veride olmayan yemek reddi korunur)."""
    k = KeywordRetriever(db)
    assert k.unknown_terms(["corbasi", "menmen", "mercimke", "ramen"]) == ["ramen"]
    assert k._near_known("ramen") is False  # 5 harf: düzenleme toleransı yok (ragmen gibi sözcüklere düşmez)


def test_title_dish_recipe_respects_exclusions(db):
    from recipe_assistant.retrieval.title import TitleMatcher
    t = TitleMatcher(db)  # 'menemen' adlı tarif soğanlı; soğan dışlanınca seçilmez
    assert t.dish_recipe("menemen", excluded=["soğan"]) != "menemen"


def test_type_requests_return_only_that_type_and_ordinary_drinks_first(hybrid_parts, db, parser):
    from recipe_assistant.retrieval.hybrid import HybridRetriever
    for rid, title, cat in (("menemen", "Göbek Eritme Çayı", "Zayıflama"), ("sogansiz-menemen", "Diyarbakır Usulü Ayran", None),
                            ("haslama", "Kahveli Kek", None), ("mercimek", "Acur Turşusu", None), ("ezogelin", "Kemik Suyu", None)):
        db.execute("UPDATE recipes SET title = %s WHERE recipe_id = %s", (title, rid))
        if cat:
            db.execute("UPDATE recipe_categories SET category = %s WHERE recipe_id = %s", (cat, rid))
    h = HybridRetriever(StructuredMatcher(db), *hybrid_parts[1:])
    assert ids(h.search(parser.parse("içecek öner"), 5)) == ["sogansiz-menemen", "menemen"]  # zayıflama çayı sonda
    assert ids(h.search(parser.parse("sıcak bir şey içmek istiyorum"), 5)) == ["menemen"]
    assert ids(h.search(parser.parse("yumurta, domates ve biber var, içecek öner"), 5)) == ["sogansiz-menemen", "menemen"]
    assert ids(h.search(parser.parse("turşu öner"), 5)) == ["mercimek"]
    assert ids(hybrid_parts[3].search(parser.parse("turşu öner"), 5)) == ["mercimek"]


def test_lemonade_is_not_a_lemon_dish(db):
    from recipe_assistant.retrieval.title import TitleMatcher
    db.execute("UPDATE recipes SET title = 'Limon Reçeli' WHERE recipe_id = 'haslama'")
    t = TitleMatcher(db)
    assert t.has_dish("limonata") is False and t.has_dish("limonlu reçel") is True
