import sys

from recipe_assistant.config import ROOT

sys.path.insert(0, str(ROOT / "scripts"))

import eval_retrieval as ev  # noqa: E402


def test_best_threshold_separates_and_prefers_smallest():
    t, bacc = ev.best_threshold([(0.9, True), (0.8, True), (0.5, False), (0.4, False)])
    assert bacc == 1.0 and 0.5 < t < 0.8 and t == 0.65


def test_best_threshold_balanced_when_overlapping():
    t, bacc = ev.best_threshold([(0.9, True), (0.6, True), (0.7, False), (0.3, False)])
    assert bacc == 0.75


def test_query_text_joins_turns():
    assert ev.query_text({"messages": ["Menemen tarifi?", "Soğanlı mı?"]}) == "Menemen tarifi? Soğanlı mı?"
