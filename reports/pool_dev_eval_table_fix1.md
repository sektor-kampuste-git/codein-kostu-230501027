<!-- eval_llm.py --labeled none --set pool_dev; sorular a7ddb5411ffdf8623ee1da7a3066d5c9fc1bc5b30cc76d458c1e8c45b8eac01a, etiketler 55dafbc1fbf42f00a573c0a1b45a26f403580f80acdb30d31d82b7a02c8a5a53 -->

| ölçüt | LLM'siz (kural tabanlı analiz) |
|---|---|
| R@5 | 0.666 |
| P@5 | 0.478 |
| MRR | 0.745 |
| nDCG@5 | 0.647 |
| S5_ret | 100.0% |
| S6_ret | 88.9% |
| false_reject | 11.1% |
| oos_no_fabrication | 100.0% |
| oos_said_no_data | 83.3% |
| oos_general_tag | 22.2% |
| excl_violation | 0.2% |
| policy | 96.7% |
| turn_p50 | 0.130 |
| turn_p95 | 0.300 |

| ölçüt | LLM'siz A01 (Elimdeki malzemeler) | LLM'siz A02 (Yemek adıyla tarif) | LLM'siz A03 (Veride olmayan yemek) | LLM'siz A04 (İstenmeyen malzeme ve diyet) | LLM'siz A05 (Belirsiz istek) | LLM'siz A06 (Çok turlu konuşma) | LLM'siz A07 (Kapsam dışı soru) | LLM'siz A08 (Pişirme bilgisi, süre ve porsiyon) | LLM'siz A09 (Eksik malzeme ve ikame) |
|---|---|---|---|---|---|---|---|---|---|
| nDCG@5 | 0.783 | 0.634 | — | 0.731 | 0.667 | 0.468 | — | 0.466 | 0.508 |
| policy | 100.0% | 100.0% | 100.0% | 100.0% | 87.5% | 100.0% | 100.0% | 75.0% | 100.0% |
| false_reject | 0.0% | 28.6% | — | 0.0% | 33.3% | 0.0% | — | 0.0% | 0.0% |
| excl_violation | — | — | — | 0.3% | — | 0.0% | — | — | 0.0% |
