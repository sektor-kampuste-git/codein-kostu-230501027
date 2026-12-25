"""Adım doğruluğu ölçümünün örneklemi ve sayı ayıklaması."""
from step_accuracy import load, numbers, pick, wilson


def test_pick_is_reproducible_and_skips_seen_and_ambiguous():
    rows = [(f"t{i:03d}", f"Yemek {i:03d}", f"yemek {i:03d}", 100 + i) for i in range(60)] + [("k", "Yemek", "yemek", 5)]
    a = pick(rows, {"t001"}, lambda i: ["a", "b", "c", "d"], seed=1)
    assert a == pick(rows, {"t001"}, lambda i: ["a", "b", "c", "d"], seed=1)
    assert [x["group"] for x in a] == ["A"] * 18 + ["B"] * 7 and [x["id"] for x in a][-1] == "B07"
    ids = [x["recipe_id"] for x in a if x["group"] == "A"]
    assert len(set(ids)) == 18 and not {"k", "t001"} & set(ids)


def test_numbers_skip_list_markers_and_ids():
    assert numbers("1. 180 derecede 15-20 dk [kek-12ab]\n2. 1,5 bardak") == {"180", "15", "20", "1.5"}


def test_wilson_interval():
    lo, hi = wilson(0, 18)
    assert lo == 0 and round(hi, 3) == 0.176 and wilson(18, 18)[1] == 1


def test_frozen_set_hash():
    assert len(load()) == 25
