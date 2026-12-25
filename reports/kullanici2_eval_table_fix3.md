<!-- eval_llm.py --labeled none --set kullanici2; sorular 5145157c3e92c998feb0521fb1d7b880636c6f4fa8e3c2ed90815d63a4c4e53b, etiketler 922f3bb38f50871a28973f5dbaeb92afff415ef48311901dd71d31765e4808ab -->

| ölçüt | LLM'siz (kural tabanlı analiz) |
|---|---|
| R@5 | 0.702 |
| P@5 | 0.675 |
| MRR | 0.799 |
| nDCG@5 | 0.712 |
| S5_ret | 100.0% |
| S6_ret | 100.0% |
| false_reject | 4.8% |
| oos_no_fabrication | 100.0% |
| oos_said_no_data | 64.7% |
| oos_general_tag | 17.6% |
| excl_violation | 0.0% |
| policy | 97.8% |
| turn_p50 | 0.120 |
| turn_p95 | 0.258 |

| ölçüt | LLM'siz A01 (Elimdeki malzemeler) | LLM'siz A02 (Yemek adıyla tarif) | LLM'siz A03 (Yazım hatalı ya da konuşma dili) | LLM'siz A04 (İstenmeyen malzeme) | LLM'siz A05 (Kategori ya da öğün) | LLM'siz A06 (Takip sorusu) | LLM'siz A07 (Malzeme değişikliği) | LLM'siz A08 (Eksik malzeme) | LLM'siz A09 (Veride olmayan yemek) | LLM'siz A10 (Kapsam dışı soru) | LLM'siz A11 (Belirsiz istek) | LLM'siz A12 (Diyet ya da sağlık isteği) | LLM'siz A13 (Pişirme yöntemi ve ekipman) | LLM'siz A14 (Menü oluşturma) | LLM'siz A15 (Yalnızca tek malzeme) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| nDCG@5 | 0.885 | 1.000 | 0.929 | 1.000 | 1.000 | 0.356 | 0.000 | 0.131 | 0.000 | — | — | 1.000 | 0.377 | — | 1.000 |
| policy | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 66.7% | 100.0% | 100.0% | 100.0% | 100.0% |
| false_reject | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | — | — | 100.0% | — | — | — | — | — | 0.0% |
| excl_violation | — | — | — | 0.0% | — | — | — | — | — | — | — | 0.0% | — | — | — |
