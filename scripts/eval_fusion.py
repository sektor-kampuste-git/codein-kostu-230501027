r"""Kural + LLM sonuç birleştirme denemesi (çevrim dışı, Groq harcamadan): aynı kodla alınmış LLM'siz ve LLM'li
çalıştırma satırlarının sonuç listeleri sıra tabanlı (RRF) birleştirilir; davranış (yanıt türü) LLM'li hattan kalır.

  $env:PYTHONPATH="src;scripts"; .venv\Scripts\python.exe scripts\eval_fusion.py

Ayar `pool_dev`'de yapılır (RRF ağırlığı), kontrol DeepSeek'in kayıtlı çıktılarıyla. Çıktı: reports/fusion_eval.md.
"""
from __future__ import annotations

import json

from eval_llm import ALL_CANONICALS_SQL, RUNS, _f, connect, load_labeled, metrics
from recipe_assistant.config import REPORTS_DIR

PAIRS = {"pool_dev": ("pool_dev_fuse_rules", "pool_dev_fuse_qwen_qwen3.8-27b"),
         "pool_deepseek": ("pool_deepseek_rules", "pool_deepseek_qwen_qwen3.8-27b")}
K = 60  # RRF sabiti (hibrit getiricideki gibi)


def fuse(rule: list[str], llm: list[str], w: float, k: int = 10) -> list[str]:
    """Ağırlıklı RRF: llm listesine `w`, kural listesine 1-w ağırlık; ilk `k` kimlik. w=1 yalnız LLM, w=0 yalnız kural."""
    score: dict[str, float] = {}
    for weight, ranked in ((w, llm), (1 - w, rule)):
        for i, rid in enumerate(ranked):
            score[rid] = score.get(rid, 0.0) + weight / (K + i + 1)
    return [rid for rid, _ in sorted(score.items(), key=lambda x: (-x[1], x[0]))][:k]


def rows(name: str) -> dict[str, dict]:
    """Çalıştırma satırları (kimlik -> satır)."""
    return {json.loads(x)["id"]: json.loads(x) for x in (RUNS / f"{name}.jsonl").read_text(encoding="utf-8").splitlines()}


def main() -> None:
    """Her set ve ağırlık için ölçütler; rapor yazılır."""
    with connect() as conn:
        allcanon: dict[str, set[str]] = {}
        for rid, name, parent in conn.execute(ALL_CANONICALS_SQL).fetchall():
            allcanon.setdefault(rid, set()).update(x for x in (name, parent) if x)
    out = ["# Kural + LLM sonuç birleştirme denemesi (çevrim dışı)", "",
           "Betik `scripts/eval_fusion.py`. Aynı kodla alınmış LLM'siz ve LLM'li satırların sonuç listeleri ağırlıklı RRF "
           "ile birleştirildi; yanıt türü LLM'li hattan. w = LLM listesinin ağırlığı (1 = yalnız LLM, 0 = yalnız kural). "
           "Setler kirli; ayar pool_dev'de, kontrol DeepSeek'te.", ""]
    for st, (rname, lname) in PAIRS.items():
        recs, _ = load_labeled(st)
        R, L = rows(rname), rows(lname)
        recs = [r for r in recs if r["id"] in R and r["id"] in L]  # LLM'li ölçüm yarım kaldıysa yalnız biten sorular
        out += [f"## {st} ({len(recs)} soru)", "", "| w | nDCG@5 | MRR | yanlış ret | veride olmayanda ret | hariç tutma ihlali |",
                "|---|---|---|---|---|---|"]
        for w in (1.0, 0.8, 0.65, 0.5, 0.35, 0.0):
            fused = [L[r["id"]] | {"ranked": fuse(R[r["id"]]["ranked"], L[r["id"]]["ranked"], w)} for r in recs]
            m = metrics(fused, recs, allcanon, False)
            out.append(f"| {w} | {_f(m['nDCG@5'])} | {_f(m['MRR'])} | {_f(m['false_reject'], True)} | "
                       f"{_f(m['S6_ret'], True)} | {_f(m['excl_violation'], True)} |")
        out.append("")
    (REPORTS_DIR / "fusion_eval.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out))


if __name__ == "__main__":
    main()
