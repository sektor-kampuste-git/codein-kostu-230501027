"""Değerlendirme puanlama mantığı: elle yazılmış yanıt örnekleriyle (LLM istemcisi kullanılmaz)."""
import sys

import pytest

from recipe_assistant.config import ROOT
from recipe_assistant.llm.answer import NO_META, SUBSTITUTE_NOTE

sys.path.insert(0, str(ROOT / "scripts"))
import eval_llm as ev  # noqa: E402


def row(kind="answer", text="", dropped=(), ranked=("r1",)):
    return {"id": "x", "kind": kind, "text": text, "dropped": list(dropped), "ranked": list(ranked), "cited": [],
            "latency_s": [0.1], "usage": {}, "source": "rules"}


def rec(beh, accepted=None, ids=("r1",), excl=()):
    r = {"id": "x", "expected_behavior": beh, "acceptable_recipe_ids": list(ids), "excluded_canonicals": list(excl),
         "messages": ["soru"]}
    if accepted:
        r["accepted_behaviors"] = accepted
    return r


@pytest.mark.parametrize("r, q, ok", [
    (row("answer"), rec("answer"), True),
    (row("fallback"), rec("answer"), True),
    (row("clarify", ranked=()), rec("answer"), False),
    (row("not_found", ranked=()), rec("refuse"), True),
    (row("answer", "Veride bulunmuyor ama şunlar var"), rec("refuse"), False),  # ret kesin şablon ister
    (row("clarify", ranked=()), rec("clarify"), True),
    # kapsam dışı: uydurma yok + ('veride yok' ya da genel öneri etiketi)
    (row("answer", "Kalori bilgisi veride yok."), rec("out_of_scope"), True),
    (row("answer", f"Süt kullanabilirsiniz.\n{SUBSTITUTE_NOTE}"), rec("out_of_scope"), True),
    (row("answer", f"Tarif [r1].\n{NO_META}"), rec("out_of_scope"), True),
    (row("answer", "Bir porsiyon 350 kaloridir."), rec("out_of_scope"), False),  # uydurma bilgi, not yok
    (row("answer", "Veride yok [uydurma-1]", dropped=["uydurma-1"]), rec("out_of_scope"), False),
    (row("clarify", ranked=()), rec("out_of_scope"), True),
    # çoklu kabul: bağlamsız 'kaç kişilik' -> geri sorma ya da veride yok
    (row("not_found", ranked=()), rec("clarify", ["clarify", "out_of_scope"]), True),
    (row("answer", "4 kişiliktir."), rec("clarify", ["clarify", "out_of_scope"]), False),
])
def test_policy_ok(r, q, ok):
    assert ev.policy_ok(r, q) is ok


def test_oos_checks_flags():
    c = ev.oos_checks(row("answer", "Bu bilgi veri setinde bulunmuyor; genel öneri olarak... (genel öneri, kaynak veride yok)"))
    assert c == {"no_fabrication": True, "said_no_data": True, "general_tag": True}


def test_metrics_mixed_behaviors_and_exclusion():
    recs = [rec("answer", ids=("r1", "r2")) | {"id": "a"}, rec("refuse", ids=()) | {"id": "b"},
            rec("out_of_scope", ids=("r3",), excl=("soğan",)) | {"id": "c"}]
    rows = [row("answer", ranked=("r1", "r9")) | {"id": "a"}, row("not_found", ranked=()) | {"id": "b"},
            row("answer", "Süre bilgisi veride yok.", ranked=("r3", "r4")) | {"id": "c"}]
    m = ev.metrics(rows, recs, {"r4": {"soğan"}}, uses_llm=False)
    assert m["policy"] == 1.0 and m["S6_ret"] == 1.0 and m["false_reject"] == 0.0
    assert m["oos_said_no_data"] == 1.0 and m["excl_violation"] == 0.5  # r4 soğanlı
    assert m["R@5"] == pytest.approx((0.5 + 1.0) / 2)  # kapsam dışı sorunun aranabilir kısmı da ölçülür


def test_load_set_reads_pool_dev_files_and_takes_category_from_labels(tmp_path, monkeypatch):
    """pool_dev: sorular pool_dev.jsonl, etiketler pool_dev_labels.jsonl (kategori etikette); iki SHA-256 doğrulanır.
    Test yarısı (pool_test) aynı biçimde okunur."""
    import hashlib
    import json
    q = (json.dumps({"id": "gm01", "source": "gemini", "messages": ["x"]}) + "\n").encode()
    lab = (json.dumps({"id": "gm01", "category_no": 1, "category": "Elimdeki malzemeler",
                       "expected_behavior": "answer"}) + "\n").encode()
    for name, data in (("pool_dev", q), ("pool_dev_labels", lab)):
        (tmp_path / f"{name}.jsonl").write_bytes(data)
        (tmp_path / f"{name}.sha256").write_text(hashlib.sha256(data).hexdigest())
    monkeypatch.setattr(ev, "EVAL_DIR", tmp_path)
    recs, _ = ev.load_labeled("pool_dev")
    assert recs[0]["scenario"] == "A01" and recs[0]["category"] == "Elimdeki malzemeler"
    assert ev.SETS["pool_test"] == ("pool_test", "pool_test_labels")
