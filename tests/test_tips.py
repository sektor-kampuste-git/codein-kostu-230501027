import pytest

from recipe_assistant.ingest.tips import is_tip_candidate


@pytest.mark.parametrize("title, expected", [
    ("Kırmızı Biber Nasıl Közlenir", True),
    ("Sıkma Mantı Nasıl Yapılır", True),
    ("Buzlukta Yemeklik Biber Saklama Yöntemi", True),
    ("Taze Sarımsak Nasıl Saklanır", True),
    ("Benmari Yöntemi İle Çikolata Eritme", True),
    ("Et Nasıl Mühürlenir", True),
    ("Kışlık Konserve Menemen", False),
    ("Fırında Köfte", False),
    ("Mantı Çorbası", False),
    ("En Etkili Göbek Eritme Çayı", False),
])
def test_is_tip_candidate(title, expected):
    assert is_tip_candidate(title) is expected
