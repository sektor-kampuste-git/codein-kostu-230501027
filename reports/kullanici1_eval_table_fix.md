<!-- eval_llm.py --labeled none; sorular c540fd015e1e24db94b462a3385b5030199ccfc947a2f57c67d058f6d6287b82, etiketler 1532cc4bf09afd36b9512133f0850d6ff236e8114d34dd0c5a6295a4d015c59d -->

| ölçüt | LLM'siz (kural tabanlı analiz) |
|---|---|
| R@5 | 0.624 |
| P@5 | 0.554 |
| MRR | 0.676 |
| nDCG@5 | 0.613 |
| S5_ret | 100.0% |
| S6_ret | 100.0% |
| false_reject | 10.3% |
| oos_no_fabrication | 100.0% |
| oos_said_no_data | 96.2% |
| oos_general_tag | 38.5% |
| excl_violation | 5.9% |
| policy | 84.2% |
| turn_p50 | 0.116 |
| turn_p95 | 0.200 |

| ölçüt | LLM'siz A01 (Malzemeye göre yemek önerisi) | LLM'siz A02 (Eksik malzemeyle tarif önerisi) | LLM'siz A03 (İstenmeyen malzemeler) | LLM'siz A04 (Yazım hataları ve günlük konuşma dili) | LLM'siz A05 (Doğrudan tarif isteme) | LLM'siz A06 (Veri setinde bulunmayan yemekler) | LLM'siz A07 (Belirsiz ve genel istekler) | LLM'siz A08 (Kategori ve malzemeye göre tarif) | LLM'siz A09 (Takip soruları ve konuşma devamlılığı) | LLM'siz A10 (Tarif hakkında ek bilgi isteme) | LLM'siz A11 (Malzeme değiştirme ve alternatifler) | LLM'siz A12 (Zaman ve pratiklik odaklı istekler) | LLM'siz A13 (Pişirme yöntemi ve mutfak ekipmanı) | LLM'siz A14 (Beslenme tercihlerine göre tarif) | LLM'siz A15 (Menü ve birden fazla yemek önerisi) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| nDCG@5 | 0.844 | 0.908 | 1.000 | 0.500 | 0.488 | 1.000 | — | 0.694 | 0.404 | — | — | 1.000 | 0.463 | 0.129 | — |
| policy | 80.0% | 100.0% | 80.0% | 40.0% | 100.0% | 100.0% | 40.0% | 100.0% | 75.0% | 71.4% | 80.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| false_reject | 0.0% | 0.0% | 0.0% | 50.0% | 0.0% | 0.0% | — | 0.0% | 100.0% | — | — | — | — | 0.0% | — |
| excl_violation | — | — | 0.0% | — | — | — | — | — | — | — | — | — | — | 6.7% | — |
