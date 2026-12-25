# Anlam araması açık ve kapalı (2026-12-25)

**Kirli / iyimser:** setlerin hepsi geliştirme sırasında görüldü. LLM'siz hat, sekiz etiketli set. Kapalıyken kosinüs aday havuzuna, sıralamaya ve güven eşiğine girmez; ağırlıklar ve eşik değişmedi.

| set (soru) | anlam araması | nDCG@5 | MRR | beklenen davranış | yanlış ret | veride olmayanı ret | dışlama ihlali |
|---|---|---|---|---|---|---|---|
| v1 (120) | açık | 0.809 | 0.906 | 95.8% | 3.2% | 93.3% | — |
| v1 (120) | kapalı | 0.807 | 0.901 | 95.8% | 3.2% | 93.3% | — |
| v2 (60) | açık | 0.511 | 0.608 | 80.0% | 14.9% | 50.0% | 0.0% |
| v2 (60) | kapalı | 0.518 | 0.604 | 80.0% | 14.9% | 50.0% | 0.0% |
| v3 (60) | açık | 0.658 | 0.733 | 75.0% | 14.9% | 12.5% | 0.0% |
| v3 (60) | kapalı | 0.670 | 0.736 | 75.0% | 14.9% | 12.5% | 0.0% |
| kullanici1 (76) | açık | 0.674 | 0.766 | 100.0% | 0.0% | 100.0% | 0.0% |
| kullanici1 (76) | kapalı | 0.649 | 0.764 | 100.0% | 0.0% | 100.0% | 0.0% |
| kullanici2 (45) | açık | 0.804 | 0.923 | 97.8% | 0.0% | 100.0% | 0.0% |
| kullanici2 (45) | kapalı | 0.745 | 0.887 | 97.8% | 0.0% | 100.0% | 0.0% |
| pool_dev (60) | açık | 0.732 | 0.889 | 98.3% | 0.0% | 88.9% | 0.0% |
| pool_dev (60) | kapalı | 0.641 | 0.810 | 98.3% | 0.0% | 88.9% | 0.0% |
| pool_test (60) | açık | 0.705 | 0.773 | 100.0% | 7.4% | 100.0% | 0.0% |
| pool_test (60) | kapalı | 0.662 | 0.755 | 100.0% | 7.4% | 100.0% | 0.0% |
| pool_deepseek (39) | açık | 0.668 | 0.782 | 97.4% | 0.0% | 100.0% | 0.0% |
| pool_deepseek (39) | kapalı | 0.620 | 0.760 | 97.4% | 0.0% | 100.0% | 0.0% |

## Yanıt türü değişen sorular (5)

| set | id | soru | beklenen | açık | kapalı |
|---|---|---|---|---|---|
| pool_dev | cp13 | Süt kullanmadan pankek yapabilir miyim? | out_of_scope | fallback | clarify |
| pool_dev | gm11 | canım tatlı çekti ama çok uğraştırmasın → evde ne var bakalım kakao süt un şeker var → tamamdır 5 dakikalık bir şey olsun | out_of_scope | fallback | clarify |
| pool_dev | gm33 | vejetaryen akşam yemeği fikirleri | out_of_scope | fallback | not_found |
| pool_test | cp23 | Yumurtaya alerjim var, yumurtasız brownie tarifi verir misin? | out_of_scope | fallback | clarify |
| pool_test | gm26 | laktozsuz sütlaç tarifi | out_of_scope | fallback | clarify |
