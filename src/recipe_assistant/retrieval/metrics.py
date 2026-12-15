"""Getirme değerlendirme ölçütleri ve sabit tohumlu ayar/test bölmesi (eval scriptleri ortak kullanır)."""
from __future__ import annotations

import math
import random
from collections.abc import Sequence


def split(records: Sequence[dict], seed: int = 42, key: str = "scenario") -> tuple[list[dict], list[dict]]:
    """Kayıtları senaryo bazında katmanlı olarak yarı yarıya (ayar, test) böler; aynı tohum aynı bölmeyi verir."""
    rng = random.Random(seed)
    tune: list[dict] = []
    test: list[dict] = []
    for group in sorted({r[key] for r in records}):
        rs = sorted((r for r in records if r[key] == group), key=lambda r: r["id"])
        rng.shuffle(rs)
        half = len(rs) // 2
        tune += rs[:half]
        test += rs[half:]
    return tune, test


def recall_at(ranked: Sequence[str], relevant: set[str], k: int) -> float:
    """Kırpılmış recall: ilk k'daki ilgili sayısı / min(k, |ilgili|). Yüzlerce kabul edilebilir tarifi olan
    sorularda klasik recall anlamsız kaldığından payda k ile sınırlanır."""
    return len(set(ranked[:k]) & relevant) / min(k, len(relevant)) if relevant else 0.0


def precision_at(ranked: Sequence[str], relevant: set[str], k: int) -> float:
    """İlk k sonuçtaki ilgili oranı (eksik sonuç ilgisiz sayılır)."""
    return len(set(ranked[:k]) & relevant) / k


def mrr(ranked: Sequence[str], relevant: set[str], k: int = 10) -> float:
    """İlk ilgili sonucun ters sırası (ilk k içinde yoksa 0)."""
    return next((1 / (i + 1) for i, r in enumerate(ranked[:k]) if r in relevant), 0.0)


def ndcg_at(ranked: Sequence[str], relevant: set[str], k: int) -> float:
    """İkili ilgililikle nDCG@k."""
    dcg = sum(1 / math.log2(i + 2) for i, r in enumerate(ranked[:k]) if r in relevant)
    ideal = sum(1 / math.log2(i + 2) for i in range(min(k, len(relevant))))
    return dcg / ideal if ideal else 0.0


def percentile(values: Sequence[float], p: float) -> float:
    """En yakın sıra yöntemiyle yüzdelik (p 0–100)."""
    if not values:
        return 0.0
    s = sorted(values)
    return s[min(len(s) - 1, max(0, math.ceil(p / 100 * len(s)) - 1))]
