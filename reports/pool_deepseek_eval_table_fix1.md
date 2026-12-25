<!-- eval_llm.py --labeled none --set pool_deepseek; sorular e861396867571e1072a11567de325bfb4772a2f731329e16fb2b4944db283e21, etiketler b01a836cb86bc0bfd725ca3bbe6a698852f9b3503f8ce4eaa3f2499a349df2bf -->

| ölçüt | LLM'siz (kural tabanlı analiz) |
|---|---|
| R@5 | 0.565 |
| P@5 | 0.554 |
| MRR | 0.617 |
| nDCG@5 | 0.562 |
| S5_ret | 50.0% |
| S6_ret | 100.0% |
| false_reject | 17.6% |
| oos_no_fabrication | 100.0% |
| oos_said_no_data | 82.4% |
| oos_general_tag | 29.4% |
| excl_violation | 0.0% |
| policy | 97.4% |
| turn_p50 | 0.105 |
| turn_p95 | 0.303 |

| ölçüt | LLM'siz A01 (Elimdeki malzemeler) | LLM'siz A02 (Yemek adıyla tarif) | LLM'siz A03 (Veride olmayan yemek) | LLM'siz A04 (İstenmeyen malzeme ve diyet) | LLM'siz A05 (Belirsiz istek) | LLM'siz A06 (Çok turlu konuşma) | LLM'siz A07 (Kapsam dışı soru) | LLM'siz A08 (Pişirme bilgisi, süre ve porsiyon) | LLM'siz A09 (Eksik malzeme ve ikame) |
|---|---|---|---|---|---|---|---|---|---|
| nDCG@5 | 0.500 | 0.598 | — | 0.647 | 1.000 | 0.336 | — | 0.500 | 0.505 |
| policy | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 83.3% | 100.0% | 100.0% |
| false_reject | 0.0% | 28.6% | — | — | 0.0% | 0.0% | — | 50.0% | 0.0% |
| excl_violation | — | — | — | 0.0% | — | — | — | — | — |
