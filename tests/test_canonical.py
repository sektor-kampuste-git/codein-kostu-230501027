import pytest

from recipe_assistant.ingest.canonical import Dictionary, map_name, normalize, split_parts


@pytest.fixture(scope="module")
def d():
    return Dictionary.load()


def names(name, d):
    return [c for c, _ in map_name(name, d)]


@pytest.mark.parametrize("raw, expected", [
    ("Sıvıyağ", "sıvıyağ"),
    ("İRMİK", "irmik"),
    ("KIRMIZI  Biber.", "kırmızı biber"),
    ("tuz (isteğe göre)", "tuz"),
    ("  zeytin yağı ;", "zeytin yağı"),
])
def test_normalize(raw, expected):
    assert normalize(raw) == expected


@pytest.mark.parametrize("raw, expected", [
    ("tuz, karabiber", ["tuz", "karabiber"]),
    ("tuz ve karabiber", ["tuz", "karabiber"]),
    ("tuz, karabiber, kimyon", ["tuz", "karabiber", "kimyon"]),
    ("1 su bardağı un + 2 yemek kaşığı un", ["1 su bardağı un", "2 yemek kaşığı un"]),
    ("yumurta", ["yumurta"]),
    ("2,5 su bardağı un", ["2,5 su bardağı un"]),
])
def test_split_parts(raw, expected):
    assert split_parts(raw) == expected


@pytest.mark.parametrize("raw, expected", [
    ("Sıvıyağ", ["sıvı yağ"]),
    ("sıvı yağ", ["sıvı yağ"]),
    ("zeytin yağı", ["zeytinyağı"]),
    ("Zeytinyağı", ["zeytinyağı"]),
    ("rendelenmiş kaşar peyniri", ["kaşar peyniri"]),
    ("rendelenmiş kaşar peynir", ["kaşar peyniri"]),
    ("domates salçası", ["domates salçası"]),
    ("biber salçası", ["biber salçası"]),
    ("iri doğranmış domates", ["domates"]),
    ("Tuz, karabiber", ["tuz", "karabiber"]),
    ("kuru soğan", ["soğan"]),
    ("soğan", ["soğan"]),
    ("taze soğan", ["taze soğan"]),
    ("yumurta sarısı", ["yumurta sarısı"]),
    ("yumurta akı", ["yumurta akı"]),
    ("kuru fasulye", ["kuru fasulye"]),
    ("kuru üzüm", ["kuru üzüm"]),
    ("tavuk suyu", ["tavuk suyu"]),
    ("tavuk göğsü", ["tavuk göğsü"]),
    ("mısır unu", ["mısır unu"]),
    ("un", ["un"]),
    ("nişasta", ["nişasta"]),
    ("süt tozu", ["süt tozu"]),
    ("ılık süt", ["süt"]),
    ("süzme yoğurt", ["süzme yoğurt"]),
    ("beyaz peynir", ["beyaz peynir"]),
    ("lor peyniri", ["lor peyniri"]),
    ("peynir", ["peynir"]),
    ("sıcak su", ["su"]),
    ("haşlanmış nohut", ["nohut"]),
    ("kırmızı pulbiber", ["kırmızı pul biber"]),
    ("biber ya dadomates salçası", ["biber salçası"]),
    ("kuşbaşı doğranmış tavuk göğsü", ["tavuk göğsü"]),
    ("adetközlenmiş kırmızı biber", ["kırmızı biber"]),
    ("Taze sıkılmış portakal suyu", ["portakal suyu"]),
    ("1,5 su bardağı + 2 yemek kaşığı dolusu un", ["un"]),
    ("tavuk bonfile", ["tavuk göğsü"]),
    ("yağsız süt", ["süt"]),
])
def test_map_name(raw, expected, d):
    assert names(raw, d) == expected


def test_suffix_fallback_is_low_confidence(d):
    [(canon, how)] = map_name("su bardağından 1 parmak az toz şeker", d)
    assert canon == "toz şeker" and how == "suffix"


def test_alternative_is_flagged(d):
    [(canon, how)] = map_name("tereyağı ya da margarin", d)
    assert canon == "tereyağı" and how == "alternative"


def test_unknown_is_none(d):
    assert map_name("qwerty xyz", d) == [(None, "none")]


def test_parents_and_staples(d):
    assert d.parent["yeşil biber"] == "biber"
    assert d.parent["yumurta sarısı"] == "yumurta"
    # Proje kararı (2026-12-07): evde var sayılanlar
    assert {n for n, s in d.staple.items() if s} == {
        "tuz", "su", "karabiber", "sıvı yağ", "toz şeker", "zeytinyağı", "kırmızı pul biber"}
    assert not d.staple["un"] and not d.staple["tereyağı"] and not d.staple["domates salçası"]


def test_dictionary_keeps_distinctions(d):
    distinct = ["domates", "domates salçası", "biber salçası", "tavuk", "tavuk suyu", "un",
                "mısır unu", "nişasta", "süt", "süt tozu", "yoğurt", "süzme yoğurt"]
    assert len({d.lookup[x] for x in distinct}) == len(distinct)


@pytest.mark.parametrize("raw", ["buzdolabı poşeti", "yağlı kağıt", "döküm tava", "tahta çöp şiş", "kürdan", "streç film"])
def test_equipment_is_flagged(raw, d):
    [(canon, _)] = map_name(raw, d)
    assert canon is not None and d.equipment[canon]


def test_food_is_not_equipment(d):
    assert not d.equipment["sıvı yağ"]
    assert not d.equipment["domates"]


def test_aci_kirmizi_biber_is_fresh_pepper(d):
    assert names("acı kırmızı biber", d) == ["kırmızı biber"]
    assert names("acı kırmızı toz biber", d) == ["kırmızı toz biber"]


@pytest.mark.parametrize("raw, expected", [
    # dışlama gruplarına giren, önceden eşlenmeyen satırlar (2026-12-23 kapsam taraması)
    ("kuzu sırt", "kuzu eti"), ("kuzu külbastı", "kuzu eti"), ("kemikli bütün kuzu kol", "kuzu eti"),
    ("kuzu kaburga", "kuzu eti"), ("bütün kuzu/koyun kaburgası", "kuzu eti"), ("antrikot/bonfile", "dana eti"),
    ("ilikli dana kemiği", "kemik"), ("dana kemik", "kemik"), ("kuzu gömleği", "kuzu gömleği"),
    ("kuşbaşı doğranmış tavuk but eti", "tavuk but"), ("tavuk ciğeri", "ciğer"), ("hindi jambon", "jambon"),
    ("lüfer balığı", "lüfer"), ("istavrit balığı", "istavrit"), ("sardalya balığı", "sardalya"),
    ("kolyoz balığı", "kolyoz"), ("çupra", "çipura"), ("ton balığı konservesi", "ton balığı"),
    ("kırmızı havyar", "havyar"),
    ("tereyağ parçaları", "tereyağı"), ("rokfor peyniri", "peynir"), ("burger peyniri", "peynir"),
    ("rendelenmiş mihaliç peyniri", "peynir"), ("enize peyniri", "beyaz peynir"), ("kaşar peynr", "kaşar peyniri"),
    ("çökelek", "lor peyniri"), ("süt kaymağı", "kaymak"),
    ("kruton", "ekmek"), ("bazlama", "ekmek"), ("yuvarlak sandviç ekmeği", "ekmek"), ("gofret", "bisküvi"),
    ("çubuk kraker", "bisküvi"), ("eti burçak", "bisküvi"), ("kepek unu", "tam buğday unu"),
    ("çavdar unu", "çavdar unu"), ("milföy yaprağı", "milföy hamuru"), ("köy eriştesi", "erişte"),
    ("kesme hamur", "erişte"), ("hazır kayseri mantısı", "hazır mantı"), ("hazır dondurulmuş mantı", "hazır mantı"),
    ("hazır küçük mantı", "hazır mantı"), ("hazır kakaolu pandispanya keki", "hazır pandispanya"),
    ("hazır pandispanya keki", "hazır pandispanya"),
    ("seker", "toz şeker"), ("renkli şeker süsleri", "şeker süsü"), ("renkli şeker süslemeleri", "şeker süsü"),
    ("çekilmiş cevizi içi", "ceviz"), ("küçük bir kase iri ceviz parçaları", "ceviz"), ("fındık parçaları", "fındık"),
])
def test_exclusion_relevant_lines_are_mapped(raw, expected, d):
    assert names(raw, d) == [expected]


@pytest.mark.parametrize("raw, expected", [("küçük bir kasegaleta unu", "galeta unu"),
                                           ("çay kaşığıdomates salçası", "domates salçası"),
                                           ("normalbiber salçası", "biber salçası")])
def test_glued_word_before_multiword_name_is_matched(raw, expected, d):
    # ayrıştırmada boşluğu yutulmuş ölçü sözcüğü: çok sözcüklü uzun ad sonda bitişik aranır
    assert names(raw, d) == [expected]


from recipe_assistant.ingest.canonical import exclusion_tags, title_tags  # noqa: E402


@pytest.mark.parametrize("raw, must", [
    # 'güvenli taraf' (proje kararı, 2026-12-23): yalnızca dışlamada kullanılan ek etiketler
    ("2 yemek kaşığı su ya da et suyu", {"et suyu"}), ("margarin ya da tereyağı", {"tereyağı"}),
    ("80 gr bitter ya da sütlü çikolata", {"süt"}), ("1 paket sütlü çikolata", {"süt"}),
    ("damla sakızlı muhallebi", {"süt"}), ("vanilyalı dondurma", {"süt"}),
    ("kakaolu fındık kreması", {"fındık", "süt"}), ("tahin helvası", {"tahin"}), ("lotus kreması", {"bisküvi"}),
    ("kakaolu toz pasta kreması", {"un", "süt"}), ("robottan geçirilmiş kakaolu kek", {"un"}),
    ("dankek çikolatalı rulo pasta", {"un"}), ("2,5 su bardağı yulaf unu", {"yulaf ezmesi"}),
    ("et kuşbaşı et olabilir)", {"et"}),
])
def test_exclusion_tags_for_uncertain_lines(raw, must, d):
    assert must <= exclusion_tags(raw, d)


@pytest.mark.parametrize("raw", ["su", "ciğer baharatları", "sütlaç pirinci", "mısır unu", "2 su bardağı su"])
def test_exclusion_tags_skip_false_alarms(raw, d):
    assert not exclusion_tags(raw, d) - {c for c, _ in map_name(raw, d)}


@pytest.mark.parametrize("title, must, never", [
    ("Sebzeli Yumurta", {"yumurta"}, set()), ("Fırında Taze Soğanlı Kaşarlı Ekmek", {"taze soğan"}, set()),
    ("Etsiz Kuru Fasulye", set(), {"et"}), ("Bal Kabağı Tatlısı", set(), {"bal"}), ("Eti Cin Pastası", set(), {"et"}),
    ("Patlıcan Balığı", set(), {"balık"}), ("Sütlaç", set(), {"süt"}), ("Etli Ekmek", {"et", "ekmek"}, set()),
    ("Hindistan Cevizli Kek", set(), {"ceviz"}), ("Mısır Unlu Tavuk Kızartması", {"tavuk"}, {"un"}),
    ("Haşlama Süt Mısır", set(), {"süt"}), ("Bal Kabaklı Bisküvi Pastası", set(), {"bal"}),
    ("Yufkadan Fındık Lahmacun", set(), {"fındık"}), ("Mantar Kurabiye", set(), {"mantar"}),
    ("Yalancı Tavuk Göğsü Tatlısı", set(), {"tavuk göğsü"}),
])
def test_title_tags(title, must, never, d):
    tags = title_tags(title, d)
    assert must <= tags and not (never & tags)
