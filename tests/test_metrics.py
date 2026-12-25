import pytest

from recipe_assistant.retrieval.metrics import mrr, ndcg_at, percentile, precision_at, recall_at, split


def test_split_is_stratified_deterministic_and_disjoint():
    recs = [{"id": f"q{i:03d}", "scenario": f"S{i % 3}"} for i in range(30)]
    a = split(recs, seed=1)
    assert a == split(list(reversed(recs)), seed=1)
    tune, test = a
    assert len(tune) == len(test) == 15
    assert not {r["id"] for r in tune} & {r["id"] for r in test}
    assert sum(r["scenario"] == "S0" for r in test) == 5


def test_ranking_metrics():
    ranked = ["a", "x", "b", "y", "z"]
    rel = {"a", "b", "c"}
    assert recall_at(ranked, rel, 5) == pytest.approx(2 / 3)
    assert recall_at(ranked, {"a"}, 5) == 1.0
    assert recall_at(ranked, set("abcdefghijkl"), 5) == pytest.approx(2 / 5)  # payda min(k, |ilgili|)
    assert precision_at(ranked, rel, 5) == pytest.approx(0.4)
    assert precision_at(["a"], rel, 5) == pytest.approx(0.2)
    assert mrr(["x", "b"], rel) == 0.5 and mrr(["x"], rel) == 0.0
    assert ndcg_at(["a", "b", "c"], rel, 3) == pytest.approx(1.0)
    assert 0 < ndcg_at(["x", "a"], rel, 3) < 1


def test_percentile():
    assert percentile([5, 1, 3, 2, 4], 50) == 3
    assert percentile(list(range(1, 101)), 95) == 95
    assert percentile([], 50) == 0.0
