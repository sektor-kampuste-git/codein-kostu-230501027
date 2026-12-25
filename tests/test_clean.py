import unicodedata

from recipe_assistant.ingest.clean import (
    build_ingredients,
    clean_materials,
    fix_glued_unit,
    is_header,
    normalize_text,
    parse_materials,
    split_glued,
)


def test_parse_materials_literal_list():
    assert parse_materials("['500 gr kıyma', 'Tuz']") == ["500 gr kıyma", "Tuz"]
    assert parse_materials("bozuk [") is None
    assert parse_materials(None) is None


def test_normalize_text_nfc_and_spaces():
    decomposed = unicodedata.normalize("NFD", "  şeker   ve\tçörek otu ")
    out = normalize_text(decomposed)
    assert out == "şeker ve çörek otu"
    assert unicodedata.is_normalized("NFC", out)


def test_is_header():
    assert is_header("Üzeri İçin:")
    assert is_header("Pişirmek İçin")
    assert is_header("Şerbeti İçin:")
    assert not is_header("Kızartmak için sıvıyağ")
    assert not is_header("Tuz")


def test_fix_glued_unit():
    assert fix_glued_unit("1 tatlı kaşığıdomates salçası") == ("1 tatlı kaşığı domates salçası", True)
    assert fix_glued_unit("2 yemek kaşığıketçap") == ("2 yemek kaşığı ketçap", True)
    assert fix_glued_unit("1 çay bardağından 1 parmak az") == ("1 çay bardağından 1 parmak az", False)
    assert fix_glued_unit("500 gr kıyma") == ("500 gr kıyma", False)


def test_split_glued():
    assert split_glued("Hamuru İçin:1 su bardağı su1 adet yumurtaTuzKarabiber") == [
        "Hamuru İçin:", "1 su bardağı su", "1 adet yumurta", "Tuz", "Karabiber"]
    assert split_glued("Üzeri İçin:Pudra şekeri") == ["Üzeri İçin:", "Pudra şekeri"]
    assert split_glued("1/2 paket sıvı krema (100 ml)1 yemek kaşığı hardal") == [
        "1/2 paket sıvı krema (100 ml)", "1 yemek kaşığı hardal"]
    assert split_glued("3,5 yemek kaşığı nişasta") == ["3,5 yemek kaşığı nişasta"]


def test_clean_materials_drops_items_repeated_after_glued_summary():
    raw = ["A İçin:1 adet yumurta2 su bardağı un", "2 su bardağı un", "B İçin:", "Tuz"]
    items, stats = clean_materials(raw)
    assert items == ["A İçin:", "1 adet yumurta", "2 su bardağı un", "B İçin:", "Tuz"]
    assert stats["glued_split"] == 1


def test_clean_materials_counts_unit_fix():
    items, stats = clean_materials(["1 tatlı kaşığıdomates salçası", "Tuz"])
    assert items == ["1 tatlı kaşığı domates salçası", "Tuz"]
    assert stats["unit_fixed"] == 1


def test_build_ingredients_groups_and_skips_headers():
    lines = build_ingredients(["Tuz", "Üzeri İçin:", "Pudra şekeri"])
    assert [(l.name, l.group) for l in lines] == [("tuz", None), ("pudra şekeri", "Üzeri İçin")]


def test_clean_materials_nested_glued_summary_not_duplicated():
    raw = ["A İçin:1 adet yumurtaB İçin:2 su bardağı unTuz", "1 adet yumurta",
           "B İçin:2 su bardağı unTuz", "2 su bardağı un", "Tuz"]
    items, _ = clean_materials(raw)
    assert items == ["A İçin:", "1 adet yumurta", "B İçin:", "2 su bardağı un", "Tuz"]


def test_semicolon_header_is_split_and_recognised():
    assert split_glued("Domates Sosu İçin;5 adet domatesTuz") == ["Domates Sosu İçin;", "5 adet domates", "Tuz"]
    assert is_header("Domates Sosu İçin;")
