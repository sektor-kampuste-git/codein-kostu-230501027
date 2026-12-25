import pytest

from recipe_assistant.ingest.ingredients import parse_line

# (raw, quantity_min, quantity_max, unit, name)
CASES = [
    ("500 gr kıyma", 500, 500, "gr", "kıyma"),
    ("1 adet büyük boy kuru soğan", 1, 1, "adet", "kuru soğan"),
    ("1/2 çay bardağı süt", 0.5, 0.5, "çay bardağı", "süt"),
    ("2-3 diş sarımsak", 2, 3, "diş", "sarımsak"),
    ("1,5 su bardağı un", 1.5, 1.5, "su bardağı", "un"),
    ("Tuz", None, None, None, "tuz"),
    ("Kızartmak için sıvıyağ", None, None, None, "sıvıyağ"),
    ("1 tatlı kaşığıdomates salçası", 1, 1, "tatlı kaşığı", "domates salçası"),
    ("Yarım limonun suyu", 0.5, 0.5, None, "limonun suyu"),
    ("1 paket kabartma tozu", 1, 1, "paket", "kabartma tozu"),
    ("İsteğe göre pul biber", None, None, None, "pul biber"),
    ("300-400 gr ıspanak", 300, 400, "gr", "ıspanak"),
    ("1 kilo kebaplık kestane", 1, 1, "kg", "kebaplık kestane"),
    ("4 adet yumurta (Oda ısısında)", 4, 4, "adet", "yumurta"),
    ("1 yemek kaşığı tepeleme nişasta", 1, 1, "yemek kaşığı", "nişasta"),
    ("2 büyük dilim kaşar peynir", 2, 2, "dilim", "kaşar peynir"),
    ("1 litre süt", 1, 1, "lt", "süt"),
    ("Az miktar tuz", None, None, None, "tuz"),
    ("1 1/2 su bardağı toz şeker", 1.5, 1.5, "su bardağı", "toz şeker"),
    ("Bir tutam tuz", 1, 1, "tutam", "tuz"),
    ("1 su bardağı ılık su", 1, 1, "su bardağı", "ılık su"),
    ("1 adet limon, kabuğu rendelenmiş", 1, 1, "adet", "limon"),
    ("Tuz, karabiber", None, None, None, "tuz, karabiber"),
    ("1 kahve fincanı zeytinyağı", 1, 1, "kahve fincanı", "zeytinyağı"),
    ("3 yemek kaşığıgaleta unu", 3, 3, "yemek kaşığı", "galeta unu"),
    ("yarim çay bardağı su", 0.5, 0.5, "çay bardağı", "su"),
    ("Çeyrek demet maydanoz", 0.25, 0.25, "demet", "maydanoz"),
    ("200 g tereyağı", 200, 200, "gr", "tereyağı"),
    ("2 yemek kaşığı dolusu un", 2, 2, "yemek kaşığı", "un"),
    ("1,5-2 su bardağı un", 1.5, 2, "su bardağı", "un"),
    ("1 çay kaşığı Karabiber", 1, 1, "çay kaşığı", "karabiber"),
    ("2 adet İtalyan biberi", 2, 2, "adet", "italyan biberi"),
    ("6 adet İri domates", 6, 6, "adet", "domates"),
]


@pytest.mark.parametrize("raw,qmin,qmax,unit,name", CASES)
def test_parse_line(raw, qmin, qmax, unit, name):
    p = parse_line(raw)
    assert p.raw == raw
    assert (p.quantity_min, p.quantity_max, p.unit, p.name) == (qmin, qmax, unit, name)


def test_size_goes_to_note():
    assert parse_line("1 adet büyük boy kuru soğan").note == "büyük boy"


def test_parenthesis_goes_to_note():
    assert parse_line("4 adet yumurta (Oda ısısında)").note == "Oda ısısında"


def test_comma_tail_goes_to_note_when_quantity_present():
    assert parse_line("1 adet limon, kabuğu rendelenmiş").note == "kabuğu rendelenmiş"


def test_purpose_goes_to_note():
    assert parse_line("Kızartmak için sıvıyağ").note == "Kızartmak için"


def test_optional_phrase():
    p = parse_line("İsteğe göre pul biber")
    assert p.optional is True and p.note is None
    p = parse_line("2 adet yumurta (isteğe bağlı)")
    assert p.optional is True and p.name == "yumurta" and p.note is None
    assert parse_line("500 gr kıyma").optional is False


def test_unparseable_keeps_raw_and_name_is_none():
    raw = "1 su bardağı un + 2 yemek kaşığı un"  # yaklaşık ifadeler artık ayrıştırılıyor; bileşik miktar hâlâ değil
    p = parse_line(raw)
    assert p.raw == raw and p.name is None and p.unit is None and p.quantity_min is None


def test_group_is_passed_through():
    assert parse_line("Pudra şekeri", group="Üzeri İçin").group == "Üzeri İçin"


@pytest.mark.parametrize("raw, qty, unit, name", [
    ("1 su bardağından 1 parmak az süt", 1, "su bardağı", "süt"),
    ("Yarım demetten biraz fazla dereotu", 0.5, "demet", "dereotu"),
    ("1/2 su bardağından 2 parmak fazla toz şeker", 0.5, "su bardağı", "toz şeker"),
    ("1 çay bardağından biraz az sıvıyağ", 1, "çay bardağı", "sıvıyağ"),
    ("su bardağından biraz fazla süt", 1, "su bardağı", "süt"),
    ("1 paketten biraz eksik sıvı krema", 1, "paket", "sıvı krema"),
])
def test_approximate_quantity(raw, qty, unit, name):
    p = parse_line(raw)
    assert (p.quantity_min, p.quantity_max, p.unit, p.name) == (qty, qty, unit, name)
    assert "yaklaşık" in p.note


@pytest.mark.parametrize("raw, name, note", [
    ("1 su bardağı orta dövülmüş ceviz", "orta dövülmüş ceviz", None),
    ("2 adet orta boy patlıcan", "patlıcan", "orta boy"),
    ("1 adet orta büyüklükte soğan", "soğan", "orta büyüklükte"),
    ("1 adet büyük boy kuru soğan", "kuru soğan", "büyük boy"),
])
def test_orta_only_as_size_phrase(raw, name, note):
    p = parse_line(raw)
    assert (p.name, p.note) == (name, note)
