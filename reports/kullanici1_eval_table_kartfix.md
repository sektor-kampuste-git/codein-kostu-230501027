<!-- eval_llm.py --labeled qwen/qwen3.8-27b; sorular c540fd015e1e24db94b462a3385b5030199ccfc947a2f57c67d058f6d6287b82, etiketler 1532cc4bf09afd36b9512133f0850d6ff236e8114d34dd0c5a6295a4d015c59d -->

| ölçüt | LLM'siz (kural tabanlı analiz) | LLM'li (qwen/qwen3.8-27b) |
|---|---|---|
| R@5 | 0.658 | 0.636 |
| P@5 | 0.564 | 0.549 |
| MRR | 0.715 | 0.689 |
| nDCG@5 | 0.641 | 0.619 |
| S5_ret | 94.1% | 94.1% |
| S6_ret | 100.0% | 75.0% |
| false_reject | 0.0% | 0.0% |
| oos_no_fabrication | 100.0% | 100.0% |
| oos_said_no_data | 96.2% | 100.0% |
| oos_general_tag | 38.5% | 46.2% |
| excl_violation | 0.0% | 0.0% |
| policy | 94.7% | 94.7% |
| turn_p50 | 0.121 | 4.082 |
| turn_p95 | 0.269 | 51.482 |
| citation_precision | — | 100.0% |
| fabricated_rate | — | 0.0% |
| uncited_rate | — | 2.4% |
| llm_answers | — | 41 |
| fallback_answers | — | 0 |
| analysis_fallback | — | 0.0% |
| substitution_tagged | — | 1/1 |
| meta_noted | — | 3/3 |
| requests | — | 136 |
| retries | — | 2 |
| tokens | — | 124232 |

| ölçüt | LLM'siz A01 (Malzemeye göre yemek önerisi) | LLM'siz A02 (Eksik malzemeyle tarif önerisi) | LLM'siz A03 (İstenmeyen malzemeler) | LLM'siz A04 (Yazım hataları ve günlük konuşma dili) | LLM'siz A05 (Doğrudan tarif isteme) | LLM'siz A06 (Veri setinde bulunmayan yemekler) | LLM'siz A07 (Belirsiz ve genel istekler) | LLM'siz A08 (Kategori ve malzemeye göre tarif) | LLM'siz A09 (Takip soruları ve konuşma devamlılığı) | LLM'siz A10 (Tarif hakkında ek bilgi isteme) | LLM'siz A11 (Malzeme değiştirme ve alternatifler) | LLM'siz A12 (Zaman ve pratiklik odaklı istekler) | LLM'siz A13 (Pişirme yöntemi ve mutfak ekipmanı) | LLM'siz A14 (Beslenme tercihlerine göre tarif) | LLM'siz A15 (Menü ve birden fazla yemek önerisi) | LLM'li  A01 (Malzemeye göre yemek önerisi) | LLM'li  A02 (Eksik malzemeyle tarif önerisi) | LLM'li  A03 (İstenmeyen malzemeler) | LLM'li  A04 (Yazım hataları ve günlük konuşma dili) | LLM'li  A05 (Doğrudan tarif isteme) | LLM'li  A06 (Veri setinde bulunmayan yemekler) | LLM'li  A07 (Belirsiz ve genel istekler) | LLM'li  A08 (Kategori ve malzemeye göre tarif) | LLM'li  A09 (Takip soruları ve konuşma devamlılığı) | LLM'li  A10 (Tarif hakkında ek bilgi isteme) | LLM'li  A11 (Malzeme değiştirme ve alternatifler) | LLM'li  A12 (Zaman ve pratiklik odaklı istekler) | LLM'li  A13 (Pişirme yöntemi ve mutfak ekipmanı) | LLM'li  A14 (Beslenme tercihlerine göre tarif) | LLM'li  A15 (Menü ve birden fazla yemek önerisi) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| nDCG@5 | 0.844 | 0.908 | 1.000 | 0.658 | 0.488 | 1.000 | — | 0.694 | 0.521 | — | — | 1.000 | 0.463 | 0.129 | — | 0.871 | 0.875 | 0.780 | 0.658 | 0.434 | 1.000 | — | 0.800 | 0.170 | — | — | 1.000 | 0.463 | 0.373 | — |
| policy | 100.0% | 100.0% | 80.0% | 80.0% | 100.0% | 100.0% | 80.0% | 100.0% | 100.0% | 100.0% | 80.0% | 100.0% | 100.0% | 100.0% | 100.0% | 80.0% | 100.0% | 80.0% | 100.0% | 80.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 80.0% | 100.0% |
| false_reject | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | — | 0.0% | 0.0% | — | — | — | — | 0.0% | — | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | — | 0.0% | 0.0% | — | — | — | — | 0.0% | — |
| excl_violation | — | — | 0.0% | — | — | — | — | — | — | — | — | — | — | 0.0% | — | — | — | 0.0% | — | — | — | — | — | — | — | — | — | — | 0.0% | — |
