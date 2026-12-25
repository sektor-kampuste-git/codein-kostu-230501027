<!-- eval_llm.py --labeled none --set pool_test; sorular 4b3d5c1b63ea27208add369a27a1983ebdb900d2191090c24afd95d1646cfa40, etiketler daead7e529ef414de5190814379ab4680de5a9922ae69ff261199ba196c2a197 -->

| ölçüt | LLM'siz (kural tabanlı analiz) |
|---|---|
| R@5 | 0.699 |
| P@5 | 0.609 |
| MRR | 0.755 |
| nDCG@5 | 0.689 |
| S5_ret | 100.0% |
| S6_ret | 100.0% |
| false_reject | 7.4% |
| oos_no_fabrication | 100.0% |
| oos_said_no_data | 87.0% |
| oos_general_tag | 52.2% |
| excl_violation | 0.5% |
| policy | 100.0% |
| turn_p50 | 0.134 |
| turn_p95 | 0.392 |

| ölçüt | LLM'siz A01 (Elimdeki malzemeler) | LLM'siz A02 (Yemek adıyla tarif) | LLM'siz A03 (Veride olmayan yemek) | LLM'siz A04 (İstenmeyen malzeme ve diyet) | LLM'siz A05 (Belirsiz istek) | LLM'siz A06 (Çok turlu konuşma) | LLM'siz A07 (Kapsam dışı soru) | LLM'siz A08 (Pişirme bilgisi, süre ve porsiyon) |
|---|---|---|---|---|---|---|---|---|
| nDCG@5 | 0.720 | 0.898 | — | 0.701 | 1.000 | 0.463 | — | 0.368 |
| policy | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| false_reject | 10.0% | 0.0% | — | 0.0% | 0.0% | 0.0% | — | 50.0% |
| excl_violation | — | — | — | 0.5% | — | — | — | — |
