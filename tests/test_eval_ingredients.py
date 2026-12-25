import sys

import pytest

from recipe_assistant.config import PROCESSED_JSONL, ROOT  # noqa: E402

sys.path.insert(0, str(ROOT / "scripts"))

import eval_ingredients as ev  # noqa: E402
import sample_gold  # noqa: E402

from recipe_assistant.ingest.canonical import Dictionary  # noqa: E402


@pytest.mark.skipif(not PROCESSED_JSONL.exists(), reason="işlenmiş veri depoda yok")
def test_gold_matches_reproducible_sample():
    gold = ev.load_gold()
    assert len(gold) == 100 and len({g["id"] for g in gold}) == 100
    assert [g["raw"] for g in gold] == [x["raw"] for x in sample_gold.sample(42)]


def test_gold_canonicals_exist_in_dictionary():
    d = Dictionary.load()
    for g in ev.load_gold():
        assert all(c in d.parent for c in g["canonicals"]), g


def test_perfect_prediction_scores_100():
    gold = ev.load_gold()
    res = ev.evaluate(gold, lambda g: dict(g))
    assert all(v == 1.0 for v in res["accuracy"].values())
    assert res["errors"] == []


def test_wrong_unit_only_hits_unit_field():
    gold = ev.load_gold()
    res = ev.evaluate(gold, lambda g: {**g, "unit": "xx"} if g["id"] == 1 else dict(g))
    assert res["accuracy"]["unit"] == 0.99
    assert res["accuracy"]["canonicals"] == 1.0
    assert [e["id"] for e in res["errors"]] == [1]
