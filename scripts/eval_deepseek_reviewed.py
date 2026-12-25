"""DeepSeek son kontrol seti: proje sahibinin incelemesi sonrası etiketlerle (2026-12-23) yeniden puanlama.

Sistem yeniden çalıştırılmaz: temiz ölçümün kayıtlı yanıtları (f4b1f6b LLM'siz, cf81056 LLM'li) yeni etiketlerle
puanlanır. Etiket sonuç görüldükten sonra değiştiği için bu sonuç ana sonucun yerine geçmez; ayrı satır olarak raporlanır.
Çalıştırma: PYTHONPATH=src;scripts python scripts/eval_deepseek_reviewed.py
"""
from __future__ import annotations

import hashlib
import json

from eval_llm import RUNS, load_labeled, metrics, table
from recipe_assistant.config import EVAL_DIR, REPORTS_DIR
from recipe_assistant.db import connect
from recipe_assistant.retrieval.structured import ALL_CANONICALS_SQL

RUN_FILES = {"LLM'siz (temiz koşu f4b1f6b)": ("pool_deepseek_rules", False),
             "LLM'li qwen/qwen3.8-27b (temiz koşu cf81056)": ("pool_deepseek_qwen_qwen3.8-27b", True)}


def reviewed_recs() -> tuple[list[dict], str]:
    """Dondurulmuş sorular + incelenmiş etiketler (SHA-256 doğrulanır); dondurulmuş etiket dosyası değişmez."""
    recs, _ = load_labeled("pool_deepseek")  # soru ve özgün etiket SHA'ları da doğrulanır
    data = (EVAL_DIR / "pool_deepseek_labels_reviewed.jsonl").read_bytes()
    want = (EVAL_DIR / "pool_deepseek_labels_reviewed.sha256").read_text(encoding="utf-8").split()[0]
    got = hashlib.sha256(data).hexdigest()
    assert got == want, f"incelenmiş etiketler değişmiş: {got} != {want}"
    lab = {x["id"]: x for x in map(json.loads, data.decode("utf-8").splitlines()) if x}
    return [r | lab[r["id"]] for r in recs], got


def main() -> None:
    """Komut satırı: kayıtlı koşuları incelenmiş etiketlerle yeniden puanlar ve tabloyu yazar."""
    recs, sha = reviewed_recs()
    with connect() as conn:
        allcanon: dict[str, set[str]] = {}
        for rid, name, parent in conn.execute(ALL_CANONICALS_SQL).fetchall():
            allcanon.setdefault(rid, set()).update(x for x in (name, parent) if x)
    results = {}
    for name, (fname, llm) in RUN_FILES.items():
        rows = [json.loads(x) for x in (RUNS / f"{fname}.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
        assert {r["id"] for r in rows} == {r["id"] for r in recs}, f"{fname}: eksik koşu"
        results[name] = metrics(rows, recs, allcanon, llm)
    n_rank = sum(1 for r in recs if r["expected_behavior"] in ("answer", "out_of_scope") and r["acceptable_recipe_ids"])
    (REPORTS_DIR / "pool_deepseek_eval_table_reviewed.md").write_text(
        f"<!-- eval_deepseek_reviewed.py; incelenmiş etiketler {sha}; nDCG/MRR'ye giren soru: {n_rank}/{len(recs)} -->\n\n"
        + "\n".join(table(results)) + "\n", encoding="utf-8")
    print(f"nDCG/MRR'ye giren soru: {n_rank}/{len(recs)}")
    for name, m in results.items():
        print(name, {k: m[k] for k in ("nDCG@5", "MRR", "policy", "false_reject", "excl_violation")})


if __name__ == "__main__":
    main()
