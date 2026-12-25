# Sağlamlık ölçümü (LLM'siz, otomatik bozulmuş sorular)

Betik `scripts/eval_robustness.py` (tohum 42). Etiketler özgün setlerinkidir. Setler kirli (geliştirme ve düzeltme sırasında görüldü); amaç mutlak değer değil, özgün ile bozulmuş arasındaki **fark**.

## kullanici2 (45 soru)

| bozulma | nDCG@5 | MRR | davranış | yanlış ret | veride olmayanda ret |
|---|---|---|---|---|---|
| özgün | 0.793 | 0.921 | 97.8% | 0.0% | 100.0% |
| harf_hatasi | 0.385 | 0.466 | 80.0% | 42.9% | 100.0% |
| turkce_karaktersiz | 0.781 | 0.907 | 95.6% | 0.0% | 100.0% |
| buyuk_kucuk | 0.768 | 0.907 | 97.8% | 0.0% | 100.0% |
| kisaltma | 0.616 | 0.760 | 88.9% | 14.3% | 100.0% |

## pool_dev (60 soru)

| bozulma | nDCG@5 | MRR | davranış | yanlış ret | veride olmayanda ret |
|---|---|---|---|---|---|
| özgün | 0.729 | 0.878 | 98.3% | 0.0% | 88.9% |
| harf_hatasi | 0.458 | 0.575 | 95.0% | 14.8% | 100.0% |
| turkce_karaktersiz | 0.744 | 0.893 | 98.3% | 0.0% | 88.9% |
| buyuk_kucuk | 0.721 | 0.863 | 98.3% | 0.0% | 88.9% |
| kisaltma | 0.582 | 0.707 | 96.7% | 11.1% | 100.0% |

## pool_test (60 soru)

| bozulma | nDCG@5 | MRR | davranış | yanlış ret | veride olmayanda ret |
|---|---|---|---|---|---|
| özgün | 0.689 | 0.755 | 100.0% | 7.4% | 100.0% |
| harf_hatasi | 0.442 | 0.510 | 88.3% | 25.9% | 100.0% |
| turkce_karaktersiz | 0.702 | 0.773 | 100.0% | 7.4% | 100.0% |
| buyuk_kucuk | 0.686 | 0.759 | 100.0% | 7.4% | 100.0% |
| kisaltma | 0.528 | 0.603 | 98.3% | 18.5% | 100.0% |


## Gerileme düzeltmesi sonrası (2026-12-22)

Arayüz incelemesinde "Akşama ne yesem?" önceki bir tarif konuşmasından sonra netleştirme yerine ilgisiz tarifler
getirdi. Neden yazım toleransı değildi (bağlamsız soruda doğru netleştirme alıyordu): belirsiz tur, konuşmada tarif
varken önceki mesajla birleşmiş metinle ("ikincisi yesem") aranıyordu. Düzeltme: tur kendi başına belirsizse (malzeme,
kategori, yemek adı yok) bağlam olsa da netleştirme sorulur. Sık sözcük taramasında ayrıca "anne" → nane yanlış
eşleşmesi bulundu (kısa sözcükte harf yer değiştirmesi toleransı); kısa sözcüklerde yalnızca eksik harf toleransı kaldı.

| set | bozulma | önceki | sonra |
|---|---|---|---|
| kullanici2 | harf hatası | 0,392 | 0,385 |
| kullanici2 | Türkçe karaktersiz | 0,781 | 0,781 |
| pool_dev | harf hatası | 0,464 | 0,458 |
| pool_dev | Türkçe karaktersiz | 0,744 | 0,744 |
| pool_test | harf hatası | 0,465 | 0,442 |
| pool_test | Türkçe karaktersiz | 0,702 | 0,702 |

Özgün sorularda v1 0,850, kullanıcı 1–2, pool dev/test ve DeepSeek (kirli) değişmedi; ret, yanlış ret, hariç tutma aynı.
DeepSeek'in temiz ölçümü bu hatayı içeren kodla yapılmıştır; ölçülmüş sayılar değiştirilmedi.
