<!-- eval_llm.py --labeled qwen/qwen3.8-27b; sorular c540fd015e1e24db94b462a3385b5030199ccfc947a2f57c67d058f6d6287b82, etiketler 1532cc4bf09afd36b9512133f0850d6ff236e8114d34dd0c5a6295a4d015c59d -->

| ölçüt | LLM'siz (kural tabanlı analiz) | LLM'li (qwen/qwen3.8-27b) |
|---|---|---|
| R@5 | 0.547 | 0.533 |
| P@5 | 0.497 | 0.487 |
| MRR | 0.612 | 0.616 |
| nDCG@5 | 0.545 | 0.539 |
| S5_ret | 94.1% | 100.0% |
| S6_ret | 100.0% | 50.0% |
| false_reject | 20.7% | 17.2% |
| oos_no_fabrication | 100.0% | 100.0% |
| oos_said_no_data | 73.1% | 73.1% |
| oos_general_tag | 11.5% | 19.2% |
| excl_violation | 0.0% | 0.0% |
| policy | 67.1% | 72.4% |
| turn_p50 | 0.123 | 1.643 |
| turn_p95 | 0.262 | 866.976 |
| citation_precision | — | 100.0% |
| fabricated_rate | — | 0.0% |
| uncited_rate | — | 15.0% |
| llm_answers | — | 40 |
| fallback_answers | — | 0 |
| analysis_fallback | — | 0.0% |
| substitution_tagged | — | 1/1 |
| meta_noted | — | 3/3 |
| requests | — | 137 |
| retries | — | 9 |
| tokens | — | 145635 |

| ölçüt | LLM'siz A01 (Malzemeye göre yemek önerisi) | LLM'siz A02 (Eksik malzemeyle tarif önerisi) | LLM'siz A03 (İstenmeyen malzemeler) | LLM'siz A04 (Yazım hataları ve günlük konuşma dili) | LLM'siz A05 (Doğrudan tarif isteme) | LLM'siz A06 (Veri setinde bulunmayan yemekler) | LLM'siz A07 (Belirsiz ve genel istekler) | LLM'siz A08 (Kategori ve malzemeye göre tarif) | LLM'siz A09 (Takip soruları ve konuşma devamlılığı) | LLM'siz A10 (Tarif hakkında ek bilgi isteme) | LLM'siz A11 (Malzeme değiştirme ve alternatifler) | LLM'siz A12 (Zaman ve pratiklik odaklı istekler) | LLM'siz A13 (Pişirme yöntemi ve mutfak ekipmanı) | LLM'siz A14 (Beslenme tercihlerine göre tarif) | LLM'siz A15 (Menü ve birden fazla yemek önerisi) | LLM'li  A01 (Malzemeye göre yemek önerisi) | LLM'li  A02 (Eksik malzemeyle tarif önerisi) | LLM'li  A03 (İstenmeyen malzemeler) | LLM'li  A04 (Yazım hataları ve günlük konuşma dili) | LLM'li  A05 (Doğrudan tarif isteme) | LLM'li  A06 (Veri setinde bulunmayan yemekler) | LLM'li  A07 (Belirsiz ve genel istekler) | LLM'li  A08 (Kategori ve malzemeye göre tarif) | LLM'li  A09 (Takip soruları ve konuşma devamlılığı) | LLM'li  A10 (Tarif hakkında ek bilgi isteme) | LLM'li  A11 (Malzeme değiştirme ve alternatifler) | LLM'li  A12 (Zaman ve pratiklik odaklı istekler) | LLM'li  A13 (Pişirme yöntemi ve mutfak ekipmanı) | LLM'li  A14 (Beslenme tercihlerine göre tarif) | LLM'li  A15 (Menü ve birden fazla yemek önerisi) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| nDCG@5 | 0.844 | 0.500 | 0.667 | 0.500 | 0.488 | 1.000 | — | 0.694 | 0.404 | — | — | 1.000 | 0.463 | 0.129 | — | 0.871 | 0.500 | 0.446 | 0.500 | 0.434 | 1.000 | — | 0.800 | 0.170 | — | — | 1.000 | 0.463 | 0.373 | — |
| policy | 80.0% | 40.0% | 40.0% | 40.0% | 100.0% | 100.0% | 40.0% | 100.0% | 50.0% | 57.1% | 60.0% | 100.0% | 40.0% | 80.0% | 80.0% | 80.0% | 40.0% | 40.0% | 80.0% | 80.0% | 60.0% | 100.0% | 100.0% | 75.0% | 71.4% | 80.0% | 80.0% | 80.0% | 60.0% | 60.0% |
| false_reject | 0.0% | 50.0% | 33.3% | 50.0% | 0.0% | 0.0% | — | 0.0% | 100.0% | — | — | — | — | 0.0% | — | 0.0% | 50.0% | 33.3% | 25.0% | 20.0% | 0.0% | — | 0.0% | 0.0% | — | — | — | — | 0.0% | — |
| excl_violation | — | — | 0.0% | — | — | — | — | — | — | — | — | — | — | 0.0% | — | — | — | 0.0% | — | — | — | — | — | — | — | — | — | — | 0.0% | — |
