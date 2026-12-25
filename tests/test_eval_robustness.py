"""Sağlamlık bozulmaları: tohumla tekrarlanabilir, etiketleri değiştirmez, her biri beklenen dönüşümü yapar."""
import random
import sys

from recipe_assistant.config import ROOT

sys.path.insert(0, str(ROOT / "scripts"))
import eval_robustness as rb  # noqa: E402


def test_perturbations():
    rng = random.Random(1)
    assert rb.ascii_tr("Şehriye çorbası ığdır", rng) == "Sehriye corbasi igdir"
    assert rb.abbrev("Bir şey var mı, nasıl yapabilirim?", rng) == "bi şy varmı, nsl yapabilrm?"
    assert rb.case("Işık", random.Random(0)) in ("IŞIK", "ışık")
    t = rb.typo("mercimek çorbası tarifi", random.Random(3), rate=1.0)
    assert t != "mercimek çorbası tarifi" and abs(len(t) - len("mercimek çorbası tarifi")) <= 3


def test_perturb_is_deterministic_and_keeps_labels():
    recs = [{"id": "x1", "messages": ["kabak ve havuç var", "fırında olur mu"], "expected_behavior": "answer"}]
    a, b = rb.perturb(recs, rb.typo), rb.perturb(recs, rb.typo)
    assert a == b and a[0]["id"] == "x1" and a[0]["expected_behavior"] == "answer" and len(a[0]["messages"]) == 2
