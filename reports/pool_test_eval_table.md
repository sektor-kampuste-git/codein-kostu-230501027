<!-- eval_llm.py --labeled qwen/qwen3.8-27b --set pool_test; sorular 4b3d5c1b63ea27208add369a27a1983ebdb900d2191090c24afd95d1646cfa40, etiketler daead7e529ef414de5190814379ab4680de5a9922ae69ff261199ba196c2a197 -->

| ölçüt | LLM'siz (kural tabanlı analiz) | LLM'li (qwen/qwen3.8-27b) |
|---|---|---|
| R@5 | 0.593 | 0.523 |
| P@5 | 0.505 | 0.436 |
| MRR | 0.621 | 0.690 |
| nDCG@5 | 0.578 | 0.544 |
| S5_ret | 100.0% | 100.0% |
| S6_ret | 100.0% | 100.0% |
| false_reject | 11.1% | 3.7% |
| oos_no_fabrication | 100.0% | 100.0% |
| oos_said_no_data | 78.3% | 87.0% |
| oos_general_tag | 30.4% | 26.1% |
| excl_violation | 1.0% | 1.6% |
| policy | 98.3% | 100.0% |
| turn_p50 | 0.152 | 2.883 |
| turn_p95 | 0.461 | 57.776 |
| citation_precision | — | 100.0% |
| fabricated_rate | — | 0.0% |
| uncited_rate | — | 6.1% |
| llm_answers | — | 33 |
| fallback_answers | — | 0 |
| analysis_fallback | — | 0.0% |
| substitution_tagged | — | 0/0 |
| meta_noted | — | 4/4 |
| requests | — | 121 |
| retries | — | 5 |
| tokens | — | 112835 |

| ölçüt | LLM'siz A01 (Elimdeki malzemeler) | LLM'siz A02 (Yemek adıyla tarif) | LLM'siz A03 (Veride olmayan yemek) | LLM'siz A04 (İstenmeyen malzeme ve diyet) | LLM'siz A05 (Belirsiz istek) | LLM'siz A06 (Çok turlu konuşma) | LLM'siz A07 (Kapsam dışı soru) | LLM'siz A08 (Pişirme bilgisi, süre ve porsiyon) | LLM'li  A01 (Elimdeki malzemeler) | LLM'li  A02 (Yemek adıyla tarif) | LLM'li  A03 (Veride olmayan yemek) | LLM'li  A04 (İstenmeyen malzeme ve diyet) | LLM'li  A05 (Belirsiz istek) | LLM'li  A06 (Çok turlu konuşma) | LLM'li  A07 (Kapsam dışı soru) | LLM'li  A08 (Pişirme bilgisi, süre ve porsiyon) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| nDCG@5 | 0.635 | 0.833 | — | 0.464 | 1.000 | 0.463 | — | 0.467 | 0.686 | 0.683 | — | 0.459 | 1.000 | 0.403 | — | 0.281 |
| policy | 90.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| false_reject | 20.0% | 0.0% | — | 0.0% | 0.0% | 0.0% | — | 50.0% | 10.0% | 0.0% | — | 0.0% | 0.0% | 0.0% | — | 0.0% |
| excl_violation | — | — | — | 1.0% | — | — | — | — | — | — | — | 1.6% | — | — | — | — |
