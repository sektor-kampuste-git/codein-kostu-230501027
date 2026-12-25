<!-- eval_llm.py --labeled qwen/qwen3.8-27b --set kullanici2; sorular 5145157c3e92c998feb0521fb1d7b880636c6f4fa8e3c2ed90815d63a4c4e53b, etiketler 922f3bb38f50871a28973f5dbaeb92afff415ef48311901dd71d31765e4808ab -->

| ölçüt | LLM'siz (kural tabanlı analiz) | LLM'li (qwen/qwen3.8-27b) |
|---|---|---|
| R@5 | 0.463 | 0.614 |
| P@5 | 0.450 | 0.562 |
| MRR | 0.481 | 0.734 |
| nDCG@5 | 0.461 | 0.635 |
| S5_ret | 100.0% | 60.0% |
| S6_ret | 100.0% | 100.0% |
| false_reject | 38.1% | 4.8% |
| oos_no_fabrication | 100.0% | 100.0% |
| oos_said_no_data | 76.5% | 82.4% |
| oos_general_tag | 5.9% | 5.9% |
| excl_violation | 0.9% | 4.5% |
| policy | 86.7% | 93.3% |
| turn_p50 | 0.122 | 1.725 |
| turn_p95 | 0.232 | 57.960 |
| citation_precision | — | 100.0% |
| fabricated_rate | — | 0.0% |
| uncited_rate | — | 0.0% |
| llm_answers | — | 26 |
| fallback_answers | — | 0 |
| analysis_fallback | — | 0.0% |
| substitution_tagged | — | 0/0 |
| meta_noted | — | 0/0 |
| requests | — | 87 |
| retries | — | 3 |
| tokens | — | 83654 |

| ölçüt | LLM'siz A01 (Elimdeki malzemeler) | LLM'siz A02 (Yemek adıyla tarif) | LLM'siz A03 (Yazım hatalı ya da konuşma dili) | LLM'siz A04 (İstenmeyen malzeme) | LLM'siz A05 (Kategori ya da öğün) | LLM'siz A06 (Takip sorusu) | LLM'siz A07 (Malzeme değişikliği) | LLM'siz A08 (Eksik malzeme) | LLM'siz A09 (Veride olmayan yemek) | LLM'siz A10 (Kapsam dışı soru) | LLM'siz A11 (Belirsiz istek) | LLM'siz A12 (Diyet ya da sağlık isteği) | LLM'siz A13 (Pişirme yöntemi ve ekipman) | LLM'siz A14 (Menü oluşturma) | LLM'siz A15 (Yalnızca tek malzeme) | LLM'li  A01 (Elimdeki malzemeler) | LLM'li  A02 (Yemek adıyla tarif) | LLM'li  A03 (Yazım hatalı ya da konuşma dili) | LLM'li  A04 (İstenmeyen malzeme) | LLM'li  A05 (Kategori ya da öğün) | LLM'li  A06 (Takip sorusu) | LLM'li  A07 (Malzeme değişikliği) | LLM'li  A08 (Eksik malzeme) | LLM'li  A09 (Veride olmayan yemek) | LLM'li  A10 (Kapsam dışı soru) | LLM'li  A11 (Belirsiz istek) | LLM'li  A12 (Diyet ya da sağlık isteği) | LLM'li  A13 (Pişirme yöntemi ve ekipman) | LLM'li  A14 (Menü oluşturma) | LLM'li  A15 (Yalnızca tek malzeme) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| nDCG@5 | 0.885 | 1.000 | 0.333 | 0.943 | 0.333 | 0.000 | 0.000 | 0.131 | 0.000 | — | — | 0.333 | 0.377 | — | 0.667 | 0.943 | 1.000 | 0.880 | 0.908 | 0.333 | 0.356 | 0.000 | 0.684 | 1.000 | — | — | 0.333 | 0.461 | — | 1.000 |
| policy | 100.0% | 100.0% | 33.3% | 100.0% | 66.7% | 100.0% | 100.0% | 100.0% | 66.7% | 100.0% | 66.7% | 100.0% | 100.0% | 100.0% | 66.7% | 100.0% | 100.0% | 100.0% | 100.0% | 66.7% | 100.0% | 100.0% | 66.7% | 100.0% | 100.0% | 66.7% | 100.0% | 100.0% | 100.0% | 100.0% |
| false_reject | 0.0% | 0.0% | 66.7% | 0.0% | 66.7% | 100.0% | — | — | 100.0% | — | — | — | — | — | 33.3% | 0.0% | 0.0% | 0.0% | 0.0% | 33.3% | 0.0% | — | — | 0.0% | — | — | — | — | — | 0.0% |
| excl_violation | — | — | — | 0.9% | — | — | — | — | — | — | — | — | — | — | — | — | — | — | 4.5% | — | — | — | — | — | — | — | — | — | — | — |
