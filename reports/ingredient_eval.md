# Malzeme ayrıştırma + eşleme değerlendirmesi (altın küme v1)

Altın küme: `data/eval/ingredient_gold.csv`, 100 satır (seed=42; 90 rastgele + 10 zor satır, `scripts/sample_gold.py`). Etiketler satır okunarak elle girildi. Bu rapor yalnızca ölçer; düzeltme sonraki turda.

## Alan bazında doğruluk

| alan | doğruluk |
|---|---|
| quantity_min | %100 |
| quantity_max | %100 |
| unit | %100 |
| name | %100 |
| canonicals | %100 |
| optional | %100 |
| **tüm alanlar doğru** | **%100** |

## Hata sayısı (alan başına)


## Hatalı satırlar

| id | ham satır | alan | beklenen | bulunan |
|---|---|---|---|---|

## Etiketleme kuralları

- Ad: miktar, birim, boy sözcükleri (büyük/orta/küçük boy) ve parantez içi not hariç; hazırlık sözcükleri (rendelenmiş, ılık) ada dahil. Karşılaştırma küçük harf ve boşluk normalize edilerek.
- Yaklaşık miktarlar ('1 parmak az', 'biraz fazla') nominal değerle etiketlendi.
- 'X ya da Y': kanonik olarak ilk seçenek (proje kararı). Çoklu satırlar ('Tuz, karabiber') tüm kanonikleri içerir.
- Kanonik etiketi satırın anlamına göre girildi (sözlüğün o anki eşlemesine göre değil): ör. 'adet' ile sayılan 'acı kırmızı biber' taze biberdir.
