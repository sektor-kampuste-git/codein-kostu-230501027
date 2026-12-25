<!-- eval_llm.py --labeled qwen/qwen3.8-27b --set pool_deepseek; sorular e861396867571e1072a11567de325bfb4772a2f731329e16fb2b4944db283e21, etiketler b01a836cb86bc0bfd725ca3bbe6a698852f9b3503f8ce4eaa3f2499a349df2bf -->

| ölçüt | LLM'siz (kural tabanlı analiz) | LLM'li (qwen/qwen3.8-27b, 5 soru) |
|---|---|---|
| R@5 | 0.565 | 0.875 |
| P@5 | 0.554 | 0.800 |
| MRR | 0.617 | 0.800 |
| nDCG@5 | 0.562 | 0.809 |
| S5_ret | 50.0% | — |
| S6_ret | 100.0% | — |
| false_reject | 17.6% | — |
| oos_no_fabrication | 100.0% | 100.0% |
| oos_said_no_data | 82.4% | 80.0% |
| oos_general_tag | 29.4% | 80.0% |
| excl_violation | 0.0% | 0.0% |
| policy | 97.4% | 100.0% |
| turn_p50 | 0.132 | 2.202 |
| turn_p95 | 0.314 | 56.147 |
| citation_precision | — | 100.0% |
| fabricated_rate | — | 0.0% |
| uncited_rate | — | 0.0% |
| llm_answers | — | 3 |
| fallback_answers | — | 0 |
| analysis_fallback | — | 0.0% |
| substitution_tagged | — | 0/0 |
| meta_noted | — | 0/0 |
| requests | — | 10 |
| retries | — | 0 |
| tokens | — | 10153 |

| ölçüt | LLM'siz A01 (Elimdeki malzemeler) | LLM'siz A02 (Yemek adıyla tarif) | LLM'siz A03 (Veride olmayan yemek) | LLM'siz A04 (İstenmeyen malzeme ve diyet) | LLM'siz A05 (Belirsiz istek) | LLM'siz A06 (Çok turlu konuşma) | LLM'siz A07 (Kapsam dışı soru) | LLM'siz A08 (Pişirme bilgisi, süre ve porsiyon) | LLM'siz A09 (Eksik malzeme ve ikame) | LLM'li  A04 (İstenmeyen malzeme ve diyet) |
|---|---|---|---|---|---|---|---|---|---|---|
| nDCG@5 | 0.500 | 0.598 | — | 0.647 | 1.000 | 0.336 | — | 0.500 | 0.505 | 0.809 |
| policy | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 83.3% | 100.0% | 100.0% | 100.0% |
| false_reject | 0.0% | 28.6% | — | — | 0.0% | 0.0% | — | 50.0% | 0.0% | — |
| excl_violation | — | — | — | 0.0% | — | — | — | — | — | 0.0% |
