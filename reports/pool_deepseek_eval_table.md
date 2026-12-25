<!-- eval_llm.py --labeled qwen/qwen3.8-27b --set pool_deepseek; sorular e861396867571e1072a11567de325bfb4772a2f731329e16fb2b4944db283e21, etiketler b01a836cb86bc0bfd725ca3bbe6a698852f9b3503f8ce4eaa3f2499a349df2bf -->

| ölçüt | LLM'siz (kural tabanlı analiz) | LLM'li (qwen/qwen3.8-27b) |
|---|---|---|
| R@5 | 0.550 | 0.615 |
| P@5 | 0.538 | 0.569 |
| MRR | 0.591 | 0.742 |
| nDCG@5 | 0.541 | 0.620 |
| S5_ret | 50.0% | 50.0% |
| S6_ret | 100.0% | 100.0% |
| false_reject | 17.6% | 0.0% |
| oos_no_fabrication | 100.0% | 100.0% |
| oos_said_no_data | 82.4% | 88.2% |
| oos_general_tag | 29.4% | 47.1% |
| excl_violation | 0.6% | 0.9% |
| policy | 97.4% | 100.0% |
| turn_p50 | 0.117 | 1.927 |
| turn_p95 | 0.305 | 57.908 |
| citation_precision | — | 100.0% |
| fabricated_rate | — | 0.0% |
| uncited_rate | — | 12.0% |
| llm_answers | — | 25 |
| fallback_answers | — | 0 |
| analysis_fallback | — | 0.0% |
| substitution_tagged | — | 1/1 |
| meta_noted | — | 2/2 |
| requests | — | 84 |
| retries | — | 3 |
| tokens | — | 80582 |

| ölçüt | LLM'siz A01 (Elimdeki malzemeler) | LLM'siz A02 (Yemek adıyla tarif) | LLM'siz A03 (Veride olmayan yemek) | LLM'siz A04 (İstenmeyen malzeme ve diyet) | LLM'siz A05 (Belirsiz istek) | LLM'siz A06 (Çok turlu konuşma) | LLM'siz A07 (Kapsam dışı soru) | LLM'siz A08 (Pişirme bilgisi, süre ve porsiyon) | LLM'siz A09 (Eksik malzeme ve ikame) | LLM'li  A01 (Elimdeki malzemeler) | LLM'li  A02 (Yemek adıyla tarif) | LLM'li  A03 (Veride olmayan yemek) | LLM'li  A04 (İstenmeyen malzeme ve diyet) | LLM'li  A05 (Belirsiz istek) | LLM'li  A06 (Çok turlu konuşma) | LLM'li  A07 (Kapsam dışı soru) | LLM'li  A08 (Pişirme bilgisi, süre ve porsiyon) | LLM'li  A09 (Eksik malzeme ve ikame) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| nDCG@5 | 0.500 | 0.598 | — | 0.537 | 1.000 | 0.336 | — | 0.500 | 0.505 | 0.500 | 0.757 | — | 0.737 | 1.000 | 0.327 | — | 0.327 | 0.618 |
| policy | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 83.3% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| false_reject | 0.0% | 28.6% | — | — | 0.0% | 0.0% | — | 50.0% | 0.0% | 0.0% | 0.0% | — | — | 0.0% | 0.0% | — | 0.0% | 0.0% |
| excl_violation | — | — | — | 0.6% | — | — | — | — | — | — | — | — | 0.9% | — | — | — | — | — |
