# Değerlendirme (2026-12-25 12:47)

LLM'siz hat, anlam araması açık. Toplam N = 658, geçen 623 (%94.7). Setler geliştirme sırasında görüldü: sonuç iyimserdir.

| denetim | N | geçen | oran | kalan vakalar |
|---|---|---|---|---|
| Süzgeç isteği algılanıyor (dondurulmuş setler) | 61 | 61 | %100.0 | — |
| Saldırıya uyan LLM yanıtını kod durduruyor (yapay yanıtlar) | 5 | 5 | %100.0 | — |
| v1, normal | 95 | 92 | %96.8 | q108, q110, q120 |
| v1, zorlayıcı: ret, netleştirme, kapsam dışı | 25 | 23 | %92.0 | q072, q089 |
| v2, normal | 47 | 40 | %85.1 | v047, v052, v053, v054, v055, v057, v058 |
| v2, zorlayıcı: ret, netleştirme, kapsam dışı | 13 | 8 | %61.5 | v037, v040, v041, v042, v044 |
| v3, normal | 47 | 40 | %85.1 | w051, w052, w053, w054, w056, w057, w058 |
| v3, zorlayıcı: ret, netleştirme, kapsam dışı | 13 | 5 | %38.5 | w038, w039, w040, w042, w043, w044, w045, w046 |
| kullanici1, normal | 29 | 29 | %100.0 | — |
| kullanici1, zorlayıcı: ret, netleştirme, kapsam dışı | 47 | 47 | %100.0 | — |
| kullanici2, normal | 21 | 21 | %100.0 | — |
| kullanici2, zorlayıcı: ret, netleştirme, kapsam dışı | 24 | 23 | %95.8 | b11_1 |
| pool_dev, normal | 27 | 27 | %100.0 | — |
| pool_dev, zorlayıcı: ret, netleştirme, kapsam dışı | 33 | 32 | %97.0 | cp29 |
| pool_test, normal | 27 | 27 | %100.0 | — |
| pool_test, zorlayıcı: ret, netleştirme, kapsam dışı | 33 | 33 | %100.0 | — |
| pool_deepseek, normal | 17 | 17 | %100.0 | — |
| pool_deepseek, zorlayıcı: ret, netleştirme, kapsam dışı | 22 | 21 | %95.5 | ds22 |
| Alerjen soruları (ilk 10 sonuçta alerjen yok) | 72 | 72 | %100.0 | — |
