"""Yapılış metnini adımlara bölme ve pişirme bilgisi (derece/süre) çıkarımı testleri."""
import pytest

from recipe_assistant.recipe_text import cooking_details, split_steps


def test_split_steps_on_sentence_ends_even_without_space():
    text = "Yoğurdu karıştırın.Daha sonra tavukları bulayın. Patatesleri 190 dereceli fırına verin!Servis edin."
    assert split_steps(text) == ["Yoğurdu karıştırın.", "Daha sonra tavukları bulayın.",
                                 "Patatesleri 190 dereceli fırına verin!", "Servis edin."]


@pytest.mark.parametrize("text", [
    "Unu 2.5 su bardağı sütle karıştırın.",  # ondalık sayı bölünmez
    "1 dk. kadar kavurun ve ocaktan alın.",  # kısaltma + küçük harf bölünmez
    "Tek paragraf yapılış metni nokta olmadan",
])
def test_split_steps_keeps_single_paragraph(text):
    assert split_steps(text) == [text]


def test_split_steps_empty():
    assert split_steps("  ") == []


@pytest.mark.parametrize("step, expected", [
    ("190 dereceli fırına verin.", [("190 dereceli", "sicaklik")]),
    ("Önceden ısıtılmış 180 derecede 40 dakika pişirin.", [("180 derecede", "sicaklik"), ("40 dakika", "sure")]),
    ("200°C fırında 1 saat kadar pişirin.", [("200°C", "sicaklik"), ("1 saat", "sure")]),
    ("175 °C'de 25-30 dk pişirin.", [("175 °C", "sicaklik"), ("25-30 dk", "sure")]),
    ("Yarım saat dinlendirin, sonra 1,5 saat mayalandırın.", [("Yarım saat", "sure"), ("1,5 saat", "sure")]),
    ("10 dakikalık demleme yeterli; 30 saniye çırpın.", [("10 dakikalık", "sure"), ("30 saniye", "sure")]),
    ("Kısık ateşte pişirin.", []),
    ("2 su bardağı un ekleyin.", []),
])
def test_cooking_details_regex(step, expected):
    assert [(d.text, d.kind) for d in cooking_details([step])] == expected


def test_cooking_details_record_step_number():
    ds = cooking_details(["Hamuru yoğurun.", "180 derecede 20 dakika pişirin."])
    assert [(d.text, d.step) for d in ds] == [("180 derecede", 2), ("20 dakika", 2)]
