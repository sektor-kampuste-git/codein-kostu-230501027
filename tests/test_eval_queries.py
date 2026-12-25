import json
from collections import Counter

import pytest

from recipe_assistant.config import EVAL_DIR, PROCESSED_JSONL
from recipe_assistant.db.coverage import missing
from recipe_assistant.ingest.canonical import Dictionary

QUERIES = [json.loads(line) for line in open(EVAL_DIR / "queries_v1.jsonl", encoding="utf-8")]


def test_missing_uses_parent():
    req = {"yeşil biber": "biber", "kıyma": None}
    assert missing(req, {"biber"}) == ["kıyma"]
    assert missing(req, {"yeşil biber", "kıyma"}) == []


def test_distribution_and_ids():
    assert len(QUERIES) == 120
    assert len({q["id"] for q in QUERIES}) == 120
    assert Counter(q["scenario"] for q in QUERIES) == {
        "S1": 15, "S2": 20, "S3": 20, "S4": 10, "S5": 10, "S6": 15, "S7": 10, "S8": 20}


@pytest.mark.skipif(not PROCESSED_JSONL.exists(), reason="işlenmiş veri depoda yok")
def test_behaviors_and_acceptable_lists():
    recipe_ids = {json.loads(line)["recipe_id"] for line in open(PROCESSED_JSONL, encoding="utf-8")}
    for q in QUERIES:
        assert q["expected_behavior"] in {"answer", "clarify", "refuse"}
        if q["scenario"] in ("S5", "S6"):
            assert q["acceptable_recipe_ids"] == [] and q["expected_behavior"] != "answer"
        else:
            assert q["acceptable_recipe_ids"], q["id"]
        assert set(q["acceptable_recipe_ids"]) <= recipe_ids
        assert q["rationale"]


def test_two_turn_and_canonicals():
    d = Dictionary.load()
    for q in QUERIES:
        assert len(q["messages"]) == (2 if q["scenario"] == "S7" else 1)
        assert all(c in d.parent for c in q["expected_canonicals"]), q["id"]
