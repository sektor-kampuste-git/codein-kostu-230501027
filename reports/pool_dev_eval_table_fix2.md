<!-- eval_llm.py --labeled qwen/qwen3.8-27b --set pool_dev; sorular a7ddb5411ffdf8623ee1da7a3066d5c9fc1bc5b30cc76d458c1e8c45b8eac01a, etiketler 55dafbc1fbf42f00a573c0a1b45a26f403580f80acdb30d31d82b7a02c8a5a53 -->

| ölçüt | LLM'siz (kural tabanlı analiz) | LLM'li (qwen/qwen3.8-27b) |
|---|---|---|
| R@5 | 0.694 | 0.709 |
| P@5 | 0.506 | 0.494 |
| MRR | 0.773 | 0.775 |
| nDCG@5 | 0.675 | 0.691 |
| S5_ret | 100.0% | 100.0% |
| S6_ret | 88.9% | 88.9% |
| false_reject | 7.4% | 14.8% |
| oos_no_fabrication | 100.0% | 100.0% |
| oos_said_no_data | 83.3% | 100.0% |
| oos_general_tag | 27.8% | 27.8% |
| excl_violation | 0.2% | 0.5% |
| policy | 98.3% | 98.3% |
| turn_p50 | 0.125 | 6.853 |
| turn_p95 | 0.305 | 53.438 |
| citation_precision | — | 100.0% |
| fabricated_rate | — | 0.0% |
| uncited_rate | — | 0.0% |
| llm_answers | — | 29 |
| fallback_answers | — | 0 |
| analysis_fallback | — | 0.0% |
| substitution_tagged | — | 0/0 |
| meta_noted | — | 3/3 |
| requests | — | 114 |
| retries | — | 2 |
| tokens | — | 110857 |

| ölçüt | LLM'siz A01 (Elimdeki malzemeler) | LLM'siz A02 (Yemek adıyla tarif) | LLM'siz A03 (Veride olmayan yemek) | LLM'siz A04 (İstenmeyen malzeme ve diyet) | LLM'siz A05 (Belirsiz istek) | LLM'siz A06 (Çok turlu konuşma) | LLM'siz A07 (Kapsam dışı soru) | LLM'siz A08 (Pişirme bilgisi, süre ve porsiyon) | LLM'siz A09 (Eksik malzeme ve ikame) | LLM'li  A01 (Elimdeki malzemeler) | LLM'li  A02 (Yemek adıyla tarif) | LLM'li  A03 (Veride olmayan yemek) | LLM'li  A04 (İstenmeyen malzeme ve diyet) | LLM'li  A05 (Belirsiz istek) | LLM'li  A06 (Çok turlu konuşma) | LLM'li  A07 (Kapsam dışı soru) | LLM'li  A08 (Pişirme bilgisi, süre ve porsiyon) | LLM'li  A09 (Eksik malzeme ve ikame) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| nDCG@5 | 0.783 | 0.634 | — | 0.731 | 1.000 | 0.468 | — | 0.466 | 0.508 | 0.788 | 0.631 | — | 0.780 | 0.333 | 0.668 | — | 1.000 | 0.281 |
| policy | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 75.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 87.5% | 100.0% | 100.0% | 100.0% | 100.0% |
| false_reject | 0.0% | 28.6% | — | 0.0% | 0.0% | 0.0% | — | 0.0% | 0.0% | 0.0% | 28.6% | — | 0.0% | 66.7% | 0.0% | — | 0.0% | 0.0% |
| excl_violation | — | — | — | 0.2% | — | 0.0% | — | — | 0.0% | — | — | — | 0.6% | — | 0.0% | — | — | 0.0% |
