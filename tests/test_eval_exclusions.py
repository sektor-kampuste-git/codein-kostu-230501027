import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import eval_exclusions as ex  # noqa: E402

GROUPS = {"Et, tavuk, balık ve et/tavuk suyu": ["et", "tavuk", "kuzu eti"]}


def test_raw_audit_sees_unmapped_meat_and_skips_false_alarms():
    pats = ex.raw_patterns(["et", "tavuk", "kuzu eti"], GROUPS)
    assert ex.raw_hits("500 gr kuzu sırt", pats) == ["kuzu"]
    assert ex.raw_hits("Lokum Et", pats) == ["et"]
    for text in ("Etsiz Kuru Fasulye", "1 adet etli kırmızı kapya biber", "eti burçak bisküvi", "2 su bardağı su"):
        assert ex.raw_hits(text, pats) == []


def test_raw_audit_uses_ingredient_name_when_group_not_excluded():
    pats = ex.raw_patterns(["tavuk"], GROUPS)  # tek malzeme: grubun tamamı değil
    assert ex.raw_hits("tavuk göğsü", pats) == ["tavuk"]
    assert ex.raw_hits("500 gr kuzu sırt", pats) == []
    assert ex.raw_hits("2 su bardağı hindistan cevizi", ex.raw_patterns(["ceviz"], {})) == []
