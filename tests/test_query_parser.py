import pytest

from recipe_assistant.ingest.canonical import Dictionary
from recipe_assistant.api.service import exclusion_chips
from recipe_assistant.retrieval.lexicon import GENERIC
from recipe_assistant.retrieval.query_parser import QueryParser


@pytest.fixture(scope="module")
def p():
    return QueryParser(Dictionary.load())


def ing(p, text):
    return sorted(p.parse(text).ingredients)


@pytest.mark.parametrize("text, expected", [
    ("Evde sadece patlıcan, sarımsak ve yoğurt var.", ["patlıcan", "sarımsak", "yoğurt"]),
    ("Yufka, kaşar peyniri ve pastırma var", ["kaşar peyniri", "pastırma", "yufka"]),  # çok sözcüklü
    ("Yumurta ve tereyağım var, başka bir şey yok.", ["tereyağı", "yumurta"]),  # iyelik eki
    ("Yeşil mercimek, şehriye, soğan ve salça var", ["domates salçası", "soğan", "yeşil mercimek", "şehriye"]),
])
def test_dictionary_and_suffix_matching(p, text, expected):
    assert ing(p, text) == expected


@pytest.mark.parametrize("text, expected", [
    ("domatez sogan ve yumurta var", ["domates", "soğan", "yumurta"]),
    ("kaşar peynri ve ekmek var", ["ekmek", "kaşar peyniri"]),
    ("zeytin yağı limon ve maydonoz var", ["limon", "maydanoz", "zeytinyağı"]),
    ("patlican ve kiyma var", ["kıyma", "patlıcan"]),  # Türkçe karaktersiz yazım
])
def test_typos(p, text, expected):
    assert ing(p, text) == expected


@pytest.mark.parametrize("text, have, excluded", [
    ("Patates ve yumurta var, soğan olmasın.", ["patates", "yumurta"], ["soğan"]),
    ("Kıyma var ama sarımsak ve soğan sevmiyorum", ["kıyma"], ["sarımsak", "soğan"]),
    ("Mantar hariç bir şey öner, tavuk var", ["tavuk"], ["mantar"]),
    ("Soğansız menemen nasıl yapılır?", [], ["soğan"]),
    ("tuzsuz tereyağı var", ["tereyağı"], []),  # sıfat olan -sız hariç tutma değildir
])
def test_negation(p, text, have, excluded):
    q = p.parse(text)
    assert sorted(q.ingredients) == have
    assert sorted(q.excluded) == excluded


@pytest.mark.parametrize("text, cats, count", [
    ("3 çorba önerir misin?", ["Çorba"], 3),
    ("Fırında yapılan 3 sebze yemeği öner.", ["Fırında-Yapılan", "Sebze"], 3),
    ("Misafirler için 3 farklı kek ya da kurabiye önerir misin?", ["Kek-Pasta-Kurabiye"], 3),
    ("Tavuklu 2 ana yemek öner.", ["Ana-Yemek"], 2),
    ("Etli üç yemek önerir misin?", ["Et"], 3),
    ("Bir şey öner.", [], None),
])
def test_categories_and_count(p, text, cats, count):
    q = p.parse(text)
    assert sorted(q.categories) == sorted(cats)
    assert q.count == count


def test_category_word_is_not_an_ingredient(p):
    q = p.parse("Tavuklu 2 ana yemek öner.")
    assert q.ingredients == ["tavuk"]
    assert p.parse("Etli 3 yemek önerir misin?").ingredients == []


def test_no_false_ingredients_in_vague_questions(p):
    for text in ["Akşama ne pişirsem?", "Kolay bir şey var mı?", "Ramen tarifi verir misin?"]:
        assert p.parse(text).ingredients == [], text


def test_text_is_kept(p):
    assert p.parse("Karnıyarık nasıl yapılır?").text == "Karnıyarık nasıl yapılır?"


def test_keywords_drop_stopwords_numbers_and_excluded(p):
    assert p.parse("Karnıyarık nasıl yapılır?").keywords == ["karnıyarık"]
    assert p.parse("3 çorba önerir misin?").keywords == ["çorba"]
    assert p.parse("Soğansız menemen tarifi").keywords == ["menemen"]


def test_free_words_exclude_ingredients_and_categories(p):
    assert p.parse("Tavuklu enchilada nasıl yapılır?").free_words == ["enchilada"]
    assert p.parse("domatez sogan ve yumurta var").free_words == []
    assert p.parse("Soğuk gazpacho çorbası nasıl yapılır?").free_words == ["soğuk", "gazpacho"]


def test_dish_name_is_not_an_ingredient(p):
    q = p.parse("Lazanya tarifi var mı?")
    assert q.ingredients == [] and q.free_words == ["lazanya"]


@pytest.mark.parametrize("text, free", [
    ("Yayla çorbasına yumurta konuyor mu?", ["yayla"]),
    ("Sigara böreğinin içine ne koyuyoruz?", ["sigara", "böreğinin"]),
    ("3 çorba önerir misin? Sonuncusunun tarifini verir misin?", []),
    ("Hünkar beğendi nasıl hazırlanıyor?", ["hünkar", "beğendi"]),
    ("Pilakiyi barbunyayla yapabilir miyiz?", ["pilakiyi"]),  # barbunya malzeme
])
def test_free_words_are_noun_like(p, text, free):
    assert p.parse(text).free_words == free


def test_removal_cues(p):
    q = p.parse("Domatesi çıkar, yerine patates ekle.")
    assert q.removed == ["domates"] and q.ingredients == ["patates"]
    assert p.parse("tereyağım bitti, un var").removed == ["tereyağı"]
    assert p.parse("Mor lahana ile sirke var, bunlardan salata çıkar mı?").removed == []


@pytest.mark.parametrize("word, expected", [
    ("souffle", "sufle"), ("spaghetti", "spagetti"), ("shakshuka", "saksuka"), ("lasagna", "lasagna"),
])
def test_turkify(word, expected):
    from recipe_assistant.retrieval.query_parser import fold, turkify
    assert turkify(fold(word)) == expected


def test_spelling_variants_collapse_doubles():
    from recipe_assistant.retrieval.query_parser import spelling_variants
    assert {"hummus", "humus"} <= spelling_variants("hummus")
    assert "spagetti" in spelling_variants("spaghetti") and "sumuhallebisi" in spelling_variants("sumuhallebisi")


@pytest.mark.parametrize("text, must, must_not", [
    ("Et yemiyorum, protein açısından zengin bir yemek önerir misin?", ["et", "tavuk", "dana eti", "hamsi"], []),
    ("Balık yemek istemiyorum, elimdeki malzemelerle ne yapabilirim?", ["hamsi", "somon"], ["tavuk"]),
    ("Soğan yemem ama domates var", ["soğan"], ["domates"]),
    ("Sarımsak sevmem", ["sarımsak"], []),
    ("Etli 3 yemek önerir misin?", [], ["et", "tavuk"]),  # olumsuzlama yok: hariç tutma yok
    ("Bal ve ceviz var", [], ["hamsi"]),  # 'bal' balık öneki değil
])
def test_negation_cues_and_group_exclusion(p, text, must, must_not):
    q = p.parse(text)
    assert all(c in q.excluded for c in must), q.excluded
    assert not any(c in q.excluded for c in must_not), q.excluded
    assert "domates" in q.ingredients if "domates" in text else True


@pytest.mark.parametrize("text, ingredients, free", [
    ("evde makarna war ama sos yok ne önerirsin", ["makarna"], ["sos"]),
    ("patates yumurta var bişey yapcam", ["patates", "yumurta"], []),
    ("kıyma var napsam", ["kıyma"], []),
])
def test_colloquial_spellings_normalized(p, text, ingredients, free):
    q = p.parse(text)
    assert q.ingredients == ingredients and q.free_words == free


def test_filler_adjectives_and_question_verbs_are_not_free_words(p):
    q = p.parse("tavuk gogsuyle guzel bişeyler yapabilirmiyim")
    assert q.ingredients == ["tavuk göğsü"] and q.free_words == []


@pytest.mark.parametrize("text", [
    "Balık yemek istemiyorum, elimdeki malzemelerle başka ne yapabilirim?",
    "Et yemiyorum, ne önerirsin?",
])
def test_negated_group_word_is_not_a_search_word(p, text):
    q = p.parse(text)  # 'balık' başlık aramasına gitmez ('Bal Kabağı', 'Balkız Tatlısı' eşleşmesi)
    assert q.excluded and q.free_words == [] and not {"balık", "et"} & set(q.keywords), (q.keywords, q.free_words)


# --- genellenebilir iyileştirmeler (2026-12-16) ---

@pytest.mark.parametrize("text, must, must_not", [
    ("Vegan besleniyorum, ne yapabilirim?", ["et", "tavuk", "hamsi", "süt", "peynir", "yumurta", "bal"], ["domates"]),
    ("Vejetaryenim, akşam için bir yemek öner", ["et", "tavuk", "hamsi", "sucuk"], ["süt", "yumurta"]),
    ("Laktoz tüketemiyorum, bir tatlı öner", ["süt", "yoğurt", "krema", "beyaz peynir", "tereyağı"], ["yumurta", "un"]),
    ("Süt ürünü içermeyen bir kek tarifi", ["süt", "krema", "kaşar peyniri"], ["un"]),
    ("Glutensiz bir kahvaltılık öner", ["un", "bulgur", "makarna", "yufka", "ekmek", "irmik"], ["pirinç", "mısır unu"]),
])
def test_diet_preferences_become_group_exclusions(p, text, must, must_not):
    q = p.parse(text)
    assert all(c in q.excluded for c in must), q.excluded
    assert not any(c in q.excluded for c in must_not), q.excluded
    assert not {"vegan", "vejetaryenim", "laktoz", "glutensiz"} & set(q.free_words), q.free_words


@pytest.mark.parametrize("text, excluded", [
    ("İçinde soğan olmayan bir çorba önerir misin?", ["soğan"]),
    ("Mantar içermeyen bir yemek", ["mantar"]),
    ("Sarımsak içermesin lütfen, kıyma var", ["sarımsak"]),
])
def test_participle_negation_cues(p, text, excluded):
    q = p.parse(text)
    assert all(c in q.excluded and c not in q.ingredients for c in excluded), (q.excluded, q.ingredients)
    assert not any(e.split()[0] in " ".join(q.keywords).lower() for e in excluded), q.keywords


def test_negated_hot_pepper_excludes_hot_pepper_forms(p):
    q = p.parse("Çocuklar için acı biber içermeyen bir yemek")
    assert {"kırmızı pul biber", "kurutulmuş biber", "acı sos"} <= set(q.excluded), q.excluded
    assert "acı" not in q.keywords and "biber" not in q.ingredients, (q.keywords, q.ingredients)


@pytest.mark.parametrize("text, category", [
    ("Hafta sonu brunch için ne yapabilirim?", "Kahvaltı"),
    ("Çayın yanına tuzlu atıştırmalık ne hazırlayabilirim?", "Hamur-İşi"),
])
def test_category_synonyms(p, text, category):
    q = p.parse(text)
    assert category in q.categories and not {"brunch", "atıştırmalık"} & set(q.free_words), (q.categories, q.free_words)


@pytest.mark.parametrize("text, expected", [
    ("maydonos ve limon var", ["limon", "maydanoz"]),
    ("nohud ve pirinç var", ["nohut", "pirinç"]),
    ("tavk ve patates var", ["patates", "tavuk"]),
    ("kabk ve yumurta var", ["kabak", "yumurta"]),
    ("sogn ve domates var", ["domates", "soğan"]),
])
def test_edit_distance_fallback_for_misspelled_ingredients(p, text, expected):
    assert ing(p, text) == expected


@pytest.mark.parametrize("text, forbidden", [
    ("Bal ve ceviz var", {"balık"}),
    ("Balık pişireceğim", {"bal"}),
    ("Güzel bir şey olsun, bunu yapalım", set()),
    ("Kola ve kek var", set()),
    ("Mole sosunun tarifini biliyor musun?", {"jöle"}),  # kısa sözcükte harf değişimi eşlenmez
    ("ne yapacağımı bir türlü seçemedim", {"kornişon turşu"}),
])
def test_edit_distance_fallback_has_no_false_positives(p, text, forbidden):
    q = p.parse(text)
    assert not forbidden & set(q.ingredients), q.ingredients
    if not forbidden:
        assert q.ingredients == [] or text.startswith("Kola"), q.ingredients


@pytest.mark.parametrize("text, ingredients", [
    ("evde pırasa war ama nasıl pişircegimi bilmiyom", ["pırasa"]),
    ("yaa bana bi poğaça tarifi lazım", []),
    ("Kilerde bir paket yulaf buldum", ["yulaf ezmesi"]),
    ("dolapta biraz elma kaldı, ne yapıyom", ["elma"]),
])
def test_colloquial_and_place_words_are_not_free_words(p, text, ingredients):
    q = p.parse(text)
    assert q.ingredients == ingredients
    assert not {"bilmiyom", "yaa", "kilerde", "dolapta", "yapıyom"} & set(q.free_words), q.free_words


def test_relaxed_query_maps_group_word_and_drops_method_and_equipment(p):
    q = p.parse("Tavada balık pişirmek istiyorum, kurumaması için nasıl pişirmeliyim?")
    r = p.relax(q)
    assert r is not None and {"hamsi", "somon", "levrek"} <= set(r.ingredients), r
    assert "döküm tava" not in r.ingredients and r.dish_name is None and "tavada" not in r.keywords
    assert p.relax(p.parse("Mercimek çorbası nasıl yapılır?")) is None  # değişecek bir şey yok


# --- havuz geliştirme yarısı hata türleri (2026-12-21; havuz sorularından farklı örneklerle) ---

@pytest.mark.parametrize("text, excluded, not_ing", [
    ("Peynir eklemeden börek yapılır mı?", ["peynir"], "peynir"),
    ("Tereyağı katmadan kurabiye olur mu?", ["tereyağı"], "tereyağı"),
    ("Akşam havuç kullanmadan bir çorba", ["havuç"], "havuç"),
])
def test_converb_madan_meden_is_negation(p, text, excluded, not_ing):
    q = p.parse(text)
    assert all(c in q.excluded for c in excluded) and not_ing not in q.ingredients, (q.excluded, q.ingredients)


def test_converb_before_once_is_temporal_not_negation(p):
    q = p.parse("Patatesleri pişirmeden önce soymalı mıyım?")
    assert "patates" not in q.excluded


@pytest.mark.parametrize("text, must, cat_gone", [
    ("Akşama bir yemek, etli olmasın", ["et", "kıyma", "dana eti"], "Et"),
    ("Balıklı olmasın, hafif bir şey", ["hamsi", "somon"], None),
    ("Çorba olmasın, ana yemek olsun", [], "Çorba"),
])
def test_negated_category_word_becomes_exclusion(p, text, must, cat_gone):
    q = p.parse(text)
    assert all(c in q.excluded for c in must), q.excluded
    assert cat_gone is None or cat_gone not in q.categories, q.categories


def test_generic_lentil_word_is_a_group():
    from recipe_assistant.ingest.canonical import Dictionary as D
    q = QueryParser(D.load()).parse("mercimek olmasın, başka bir çorba")
    assert {"kırmızı mercimek", "yeşil mercimek"} <= set(q.excluded) and "Çorba" in q.categories


@pytest.mark.parametrize("text, cats", [
    ("diyet bir çorba önerir misin", ["Çorba"]),  # 'diyet' başka kategoriyle: sert süzgeç değil
    ("diyet yemekleri", ["Zayıflama"]),  # tek başına: kategori kalır
])
def test_diet_word_is_soft_with_another_category(p, text, cats):
    assert p.parse(text).categories == cats


def test_time_words_are_not_free_words(p):
    assert p.parse("kabak olmasın dün yaptım, yarın sabah için").free_words == []


@pytest.mark.parametrize("text", [
    "Pratik tatlı fikirlerin var mı?",  # durak sözcük ekli biçimde ('fikir' + 'lerin')
    "Misafirlerim gelecek, şöyle güzel bir tatlı",  # konuşma dolgusu ve kişi sözcükleri
    "Çocuklar için öneriler lazım",
])
def test_inflected_stopwords_and_people_words_are_not_free_words(p, text):
    assert p.parse(text).free_words == [], p.parse(text).free_words


def test_dish_words_still_free_after_stem_stop(p):
    assert "ramen" in p.parse("Japon ramen tarifi").free_words  # veride olmayan ad ret sinyali olarak kalır


# --- zayıf alanlar (2026-12-21; havuz sorularından farklı örnekler) ---

@pytest.mark.parametrize("text", [
    "Gluten intoleransım var, bir çorba önerir misin?",
    "Omega-3 açısından zengin bir salata",
    "Keto beslenmeye uygun kahvaltı",
    "Kalorisi düşük, proteini yüksek bir yemek",
    "Şeker hastasıyım, diyabetik tatlı",
])
def test_health_words_are_not_dish_candidates(p, text):
    assert p.parse(text).free_words == [], p.parse(text).free_words


@pytest.mark.parametrize("text, excluded", [
    ("Fıstığa alerjim var, bir tatlı öner", "fıstık"),
    ("Susam alerjisi olan biri için poğaça", "susam"),
])
def test_allergy_is_negation(p, text, excluded):
    q = p.parse(text)
    assert excluded in q.excluded and excluded not in q.ingredients, (q.excluded, q.ingredients)


@pytest.mark.parametrize("text, not_excluded", [
    ("Kabakları kızartmadan mücver olur mu?", "kabak"),  # pişirme yöntemi fiili: malzeme dışlanmaz
    ("Nohudu haşlamadan pişirebilir miyim?", "nohut"),
])
def test_method_converb_is_not_ingredient_negation(p, text, not_excluded):
    assert not_excluded not in p.parse(text).excluded


def test_bulunmasin_is_negation(p):
    q = p.parse("Etli yemek olsun ama içinde patates bulunmasın")
    assert "patates" in q.excluded and "patates" not in q.ingredients


@pytest.mark.parametrize("text", ["evde patates var ne yapcam bilmiyorum", "bi şey sorcam, elimde kabak var"])
def test_colloquial_future_verbs_are_not_free_words(p, text):
    assert p.parse(text).free_words == [], p.parse(text).free_words


@pytest.mark.parametrize("text", ["Şeker hastasıyım, bir kek önerir misin?", "Diyabetim var, tatlı ne yiyebilirim"])
def test_diabetes_excludes_added_sugars(p, text):
    q = p.parse(text)
    assert {"toz şeker", "pudra şekeri"} <= set(q.excluded), q.excluded
    assert not any(k.lower().startswith("şeker") for k in q.keywords), q.keywords  # 'şeker' başlık araması yapmaz



@pytest.mark.parametrize("text", ["annem gibi yapamıyorum", "anne usulü olsun"])
def test_short_word_transposition_is_not_ingredient(p, text):
    assert p.parse(text).ingredients == []  # 'anne' ~ 'nane' yer değiştirmesi malzeme sayılmaz


@pytest.mark.parametrize("text,must", [
    ("Etsiz 3 ana yemek söyler misin?", {"et", "tavuk", "kıyma"}),
    ("Bezelye ve patates var, etsiz bir yemek olsun", {"et", "kıyma"}),
    ("Mercimeksiz bir çorba", {"kırmızı mercimek", "yeşil mercimek"}),
    ("Şekersiz kurabiye yapmak istiyorum", {"toz şeker", "pudra şekeri", "esmer şeker", "kesme şeker"}),
    ("İçine şeker olmasın", {"toz şeker", "pudra şekeri"}),
    ("Çölyak hastaları için ekmek tarifi", {"un", "ekmek", "bulgur"}),
])
def test_group_exclusion_via_suffix_negation_and_diet_words(p, text, must):
    assert must <= set(p.parse(text).excluded)


def test_group_suffix_does_not_touch_unrelated_words(p):
    q = p.parse("Etli bir yemek, şekerli bir tatlı")
    assert q.excluded == []


@pytest.mark.parametrize("text", ["Et yemiyorum, ne yapsam?", "Etsiz bir yemek", "Et kullanmadan doyurucu bir akşam yemeği",
                                  "Vejetaryenim", "Vegan bir çorba"])
def test_meat_group_exclusion_includes_meat_and_chicken_stock(p, text):
    # proje kararı (2026-12-23): et grubu dışlanınca et ve tavuk suyu da dışlanır
    assert {"et suyu", "tavuk suyu"} <= set(p.parse(text).excluded)


def test_single_ingredient_parse_keeps_one_canonical(p):
    # ayrıştırma tek kanonik döner; türevler (tavuk suyu) durum güncellenirken eklenir (with_derived)
    assert p.parse("Tavuk olmasın").excluded == ["tavuk"]


def test_meat_group_exclusion_includes_bone_caul_and_suet(p):
    # Et suyu kararının devamı (2026-12-23): kemik, kuzu gömleği, iç yağ/kuyruk yağı
    assert {"kemik", "kuzu gömleği", "iç yağ"} <= set(p.parse("Et yemiyorum").excluded)


def test_gluten_and_sugar_groups_include_new_items(p):
    assert {"çavdar unu", "hazır mantı", "hazır pandispanya"} <= set(p.parse("Glutensiz bir tatlı").excluded)
    assert "şeker süsü" in p.parse("Şekersiz kurabiye").excluded


@pytest.mark.parametrize("c, must, never", [
    ("soğan", {"taze soğan", "kırmızı soğan"}, set()), ("sarımsak", {"sarımsaklı yoğurt", "sarımsak tozu"}, set()),
    ("tavuk", {"tavuk suyu"}, set()), ("bal", set(), {"bal kabağı"}), ("limon", {"limon suyu"}, {"limon tuzu"}),
    ("et", {"et suyu"}, {"etimek"}),
])
def test_single_exclusion_takes_derived_canonicals(p, c, must, never):
    got = set(p.with_derived([c]))
    assert c in got and must <= got and not (never & got)


def test_derived_only_on_exclusion_side(p):
    assert p.parse("Elimde soğan ve tavuk var").ingredients == ["soğan", "tavuk"]


def test_safe_side_groups(p):
    assert {"krema", "peynir", "yoğurt", "tereyağı"} <= set(p.parse("Sütsüz bir tatlı").excluded)
    assert {"nişasta", "yulaf ezmesi"} <= set(p.parse("Glutensiz kek").excluded)
    assert "mısır nişastası" not in p.parse("Glutensiz kek").excluded
    assert "peynir mayası" in p.parse("Vegan bir yemek").excluded


@pytest.mark.parametrize("q", ["Çölyağım var, kahvaltıda ne yiyebilirim", "Çölyağı olan biri için ekmek"])
def test_celiac_softened_form_excludes_gluten(p, q):
    assert "un" in p.parse(q).excluded


FISH = {c for c, cat in Dictionary.load().category.items() if cat == "balık"}


def test_generic_fish_covers_every_fish_in_dictionary():
    assert set(GENERIC["balık"]) == FISH


@pytest.mark.parametrize("text, ingredients", [
    ("Balık yapmak istiyorum", ["balık"]), ("elimde balık ve patates var", ["balık", "patates"]), ("balıklı bir şey öner", ["balık"]),
    ("ton balığı var", ["ton balığı"]), ("Balık çorbası nasıl yapılır?", []), ("balık kraker var", []),
    ("Patlıcan balığı nasıl yapılır?", ["patlıcan"]), ("balkabağı var", ["bal kabağı"]), ("Balıkesir höşmerimi", []),
    ("bal ve ceviz var", ["bal", "ceviz"])])
def test_generic_fish_word(text, ingredients):
    assert QueryParser(Dictionary.load()).parse(text).ingredients == ingredients


@pytest.mark.parametrize("text", ["balık yemiyorum", "balık alerjim var", "balıksız olsun", "et yemiyorum"])
def test_fish_exclusion_keeps_every_kind(text):
    p = QueryParser(Dictionary.load())
    q = p.parse(text)
    assert FISH | {"karides", "havyar"} <= set(q.excluded) and "balık" not in q.ingredients
    assert "balık" not in [c["label"] for c in exclusion_chips(q.excluded, p.exclusion_groups())]


@pytest.mark.parametrize("text, cats", [
    ("içecek öner", ["İçecek"]), ("ne içsem?", ["İçecek"]), ("yemeğin yanına ne içilir", ["İçecek"]),
    ("soğuk bir şey içmek istiyorum", ["Soğuk-İçecek"]), ("serinletici bir içecek", ["Soğuk-İçecek"]),
    ("sıcak bir şeyler içmek istiyorum", ["Sıcak-İçecek"]), ("kahve öner", ["Kahve"]), ("çay tarifi", ["Çay"]), ("ayran öner", ["İçecek"]),
    ("kahvaltı için içecek öner", ["İçecek"]), ("diyet içecek öner", ["İçecek"]),
    ("turşu öner", ["Turşu"]), ("turşu kurmak istiyorum", ["Turşu"]), ("sos tarifi", ["Sos"]),
    # içecek/turşu/sos sözcüğü geçen ama başka şey isteyenler
    ("çorba içmek istiyorum", ["Çorba"]), ("içeceklerin yanına kurabiye öner", ["Kek-Pasta-Kurabiye"]),
    ("kahveli kurabiye öner", ["Kek-Pasta-Kurabiye"]), ("çay saati kurabiyesi öner", ["Kek-Pasta-Kurabiye"]),
    ("kahveli kek tarifi", ["Kek-Pasta-Kurabiye"]), ("ayran çorbası tarifi", ["Çorba"]), ("kahve ve süt var", []),
    ("evde turşu var", []), ("soslu makarna öner", []), ("evde makarna var, sos yapmak istiyorum", []), ("iç harcı nasıl yapılır", []), ("soğuk bir şey içmek istemiyorum", [])])
def test_types_without_category_in_data(p, text, cats):
    assert p.parse(text).categories == cats


def test_type_word_is_not_an_ingredient(p):
    assert p.parse("turşu öner").ingredients == [] and p.parse("evde turşu var").ingredients == ["kornişon turşu"]
    assert p.parse("limonata öner").ingredients == [] and p.parse("limonum var").ingredients == ["limon"]
