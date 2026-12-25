"""Havuz bölme betiği: katmanlı, ayrık, tohumla tekrarlanabilir bölme ve çok turlu satır ayrıştırma (sentetik veri)."""
import hashlib
import sys

from recipe_assistant.config import ROOT

sys.path.insert(0, str(ROOT / "scripts"))
from build_pool import load_sources, seed_from, split_pool  # noqa: E402


def _records():
    return [{"id": f"{p}{i:02d}", "source": s, "messages": ["x"]}
            for s, p in (("gemini", "gm"), ("copilot", "cp"), ("chatgpt", "gp")) for i in range(1, 41)]


def test_split_is_stratified_disjoint_and_deterministic():
    recs = _records()
    dev, test = split_pool(recs, 12345)
    assert len(dev) == len(test) == 60
    assert {r["id"] for r in dev}.isdisjoint({r["id"] for r in test})
    for s in ("gemini", "copilot", "chatgpt"):
        assert sum(r["source"] == s for r in dev) == 20
    assert split_pool(recs, 12345) == (dev, test) and split_pool(recs, 54321)[0] != dev


def test_seed_from_first_8_hex_of_sha256():
    data = b"abc"
    assert seed_from(data) == int(hashlib.sha256(data).hexdigest()[:8], 16)


def test_load_sources_splits_turns_and_checks_hash(tmp_path):
    for name in ("gemini", "copilot", "chatgpt"):
        text = "soru bir\nçorba tarifi ver → mercimek olmasın → yoğurtlu olsun\n".encode()
        (tmp_path / f"{name}.txt").write_bytes(text)
        (tmp_path / f"{name}.sha256").write_text(hashlib.sha256(text).hexdigest() + f"  {name}.txt\n")
    recs = load_sources(tmp_path)
    assert [r["id"] for r in recs[:2]] == ["gm01", "gm02"] and len(recs) == 6
    assert recs[1]["messages"] == ["çorba tarifi ver", "mercimek olmasın", "yoğurtlu olsun"]
