# Getirme değerlendirmesi

Üretim: `scripts/eval_retrieval.py`. Ayar: `queries_v1.jsonl`, tohum 42 ile senaryo bazında katmanlı bölme (ayar 59 / test 61 soru). Ağırlık ve eşikler yalnızca v1 ayar bölümünde seçilir; v1 sonuçları test bölümündendir. `queries_v2.jsonl` (60 soru) bağımsız settir ve yalnızca bir kez, dondurulmuş haliyle (SHA-256 doğrulanarak) değerlendirilir.

Ölçüt notları: R@k kırpılmış recall'dur (ilk k'daki kabul edilebilir / min(k, kabul listesi)); kabul listesi yüzlerce tarif olan sorularda klasik recall anlamsız. P@5'te eksik sonuç ilgisiz sayılır. Çok turlu S7 sorularında turlar birleştirilerek aranır. 'Doğru ret' = S5/S6 sorusunda boş dönüş (asistan soru sorar / veride yok der; S5/S6 ayrımı LLM katmanının işi). 'Yanlış ret' = cevaplanması gereken sorunun boş dönmesi (ölçütlere 0 olarak girer). Hariç tutma ihlali (yoklama) = v1 için elle yazılmış 6 olumsuzlamalı soru; (set) = setteki `excluded_canonicals` alanlı sorular (yalnız v2). İhlal = ilk 10 sonuçta hariç malzemeyi (alt türü dahil, herhangi bir satırda) içeren tarif oranı.

## v1 test bölümü: önce (1c18a3b) / sonra

| yapılandırma | R@5 | R@10 | P@5 | MRR@10 | nDCG@5 | eksik liste doğruluğu | kategori ihlali (S4) | hariç tutma ihlali (yoklama) | hariç tutma ihlali (set) | S5 doğru ret | S6 doğru ret | yanlış ret (answer) | gecikme p50 / p95 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| yalnız-embedding (önce) | 0.525 | 0.502 | 0.317 | 0.568 | 0.496 | | | | | 80.0% | 87.5% | 35.4% | |
| yalnız-embedding (sonra) | 0.525 | 0.502 | 0.317 | 0.568 | 0.496 | — (n=0) | 0.0% (n=2) | 50.0% (n=30) | — (n=0) | 80.0% | 87.5% | 35.4% | 89.0 / 92.7 ms |
| yapısal+keyword (önce) | 0.733 | 0.772 | 0.504 | 0.802 | 0.739 | | | | | 60.0% | 62.5% | 0.0% | |
| yapısal+keyword (sonra) | 0.750 | 0.784 | 0.521 | 0.810 | 0.754 | 100.0% (n=140) | 0.0% (n=12) | 0.0% (n=50) | — (n=0) | 60.0% | 62.5% | 0.0% | 11.1 / 17.3 ms |
| hibrit-ağırlıklı (önce) | 0.756 | 0.761 | 0.508 | 0.823 | 0.750 | | | | | 80.0% | 87.5% | 8.3% | |
| hibrit-ağırlıklı (sonra) | 0.842 | 0.835 | 0.567 | 0.921 | 0.850 | 100.0% (n=140) | 0.0% (n=12) | 0.0% (n=60) | — (n=0) | 60.0% | 100.0% | 2.1% | 100.5 / 160.3 ms |
| hibrit-RRF (önce) | 0.633 | 0.708 | 0.421 | 0.700 | 0.604 | | | | | 80.0% | 87.5% | 8.3% | |
| hibrit-RRF (sonra) | 0.708 | 0.789 | 0.463 | 0.750 | 0.666 | 100.0% (n=140) | 0.0% (n=12) | 0.0% (n=60) | — (n=0) | 60.0% | 100.0% | 2.1% | 104.0 / 156.3 ms |

## Ayar bölümünde seçilenler

- Embedding modeli: `BAAI/bge-m3` (bkz. `reports/embedding_eval.md`).
- Hibrit ağırlıklar (3072 kombinasyonluk ızgara, v1 ayar `answer` sorularında ortalama nDCG@5 = 0.822): kapsama 0.5, kullanım 2, eksik cezası 1, cos 0.5, keyword 0, başlık 2.
- Hibrit güven eşiği τ = 0.7138 (ayar dengeli doğruluk 0.979). Güven (sırayla): ≥2 malzemeli soruda en az 2 malzemeyi kullanan aday varsa 1; güçlü başlık eşleşmesi (≥0,8) yoksa ve isim benzeri (çekimli fiil olmayan), malzeme/kategori olmayan bir sözcük hiçbir tarifte geçmiyorsa 0; kategori istendiyse 1; aksi halde en iyi başlık benzerliği ile en yüksek ham cosine'in büyüğü. Aynı eşik RRF için de kullanılır. **Uyarı:** v1 S6 soruları 'terim veride hiç geçmiyor' kuralıyla seçildi; bilinmeyen sözcük sinyali bu yüzden S6'da iyimser.
- Yalnız-embedding eşiği τ = 0.6898 (ayar dengeli doğruluk 0.872).
- Yapısal+keyword taban çizgisinde eşik yok: yalnızca hiç eşleşme yoksa boş döner.

## Soru ayrıştırıcı doğruluğu (v1, tüm set)

Ayrıştırıcı v1 soruları görülerek geliştirildi; bu tablo iyimserdir (bağımsız ölçüm için v2 bölümüne bakın).

| senaryo | n | tam küme | P | R |
|---|---|---|---|---|
| S1 | 15 | 100.0% | 100.0% | 100.0% |
| S2 | 20 | 100.0% | 100.0% | 100.0% |
| S3 | 20 | 100.0% | 100.0% | 100.0% |
| S4 | 10 | 100.0% | 100.0% | 100.0% |

## Senaryo bazında (v1 test)

### yalnız-embedding

| senaryo | n | R@5 | R@10 | P@5 | MRR@10 | nDCG@5 |
|---|---|---|---|---|---|---|
| S1 | 8 | 0.775 | 0.711 | 0.275 | 0.713 | 0.675 |
| S2 | 10 | 0.640 | 0.517 | 0.640 | 0.833 | 0.673 |
| S3 | 10 | 0.430 | 0.445 | 0.300 | 0.475 | 0.392 |
| S4 | 5 | 0.160 | 0.160 | 0.160 | 0.200 | 0.174 |
| S7 | 5 | 0.200 | 0.200 | 0.080 | 0.200 | 0.170 |
| S8 | 10 | 0.650 | 0.700 | 0.240 | 0.650 | 0.604 |

### yapısal+keyword

| senaryo | n | R@5 | R@10 | P@5 | MRR@10 | nDCG@5 |
|---|---|---|---|---|---|---|
| S1 | 8 | 0.925 | 0.896 | 0.325 | 1.000 | 0.944 |
| S2 | 10 | 0.720 | 0.710 | 0.720 | 0.850 | 0.735 |
| S3 | 10 | 0.810 | 0.837 | 0.600 | 0.850 | 0.802 |
| S4 | 5 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| S7 | 5 | 0.700 | 0.700 | 0.360 | 0.800 | 0.723 |
| S8 | 10 | 0.480 | 0.650 | 0.240 | 0.490 | 0.466 |

### hibrit-ağırlıklı

| senaryo | n | R@5 | R@10 | P@5 | MRR@10 | nDCG@5 |
|---|---|---|---|---|---|---|
| S1 | 8 | 0.900 | 0.871 | 0.300 | 1.000 | 0.926 |
| S2 | 10 | 0.780 | 0.758 | 0.780 | 0.920 | 0.798 |
| S3 | 10 | 0.940 | 0.903 | 0.720 | 1.000 | 0.959 |
| S4 | 5 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| S7 | 5 | 0.700 | 0.700 | 0.360 | 0.800 | 0.698 |
| S8 | 10 | 0.750 | 0.800 | 0.300 | 0.800 | 0.733 |

### hibrit-RRF

| senaryo | n | R@5 | R@10 | P@5 | MRR@10 | nDCG@5 |
|---|---|---|---|---|---|---|
| S1 | 8 | 0.775 | 0.829 | 0.175 | 0.714 | 0.659 |
| S2 | 10 | 0.660 | 0.610 | 0.660 | 0.800 | 0.671 |
| S3 | 10 | 0.670 | 0.817 | 0.480 | 0.867 | 0.663 |
| S4 | 5 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| S7 | 5 | 0.500 | 0.900 | 0.320 | 0.494 | 0.437 |
| S8 | 10 | 0.700 | 0.750 | 0.280 | 0.617 | 0.616 |

## Hata dökümü (v1 test)

- **yalnız-embedding** — yanlış ret: q012 (S1) “Kavun, süt ve krema var. Serinletici bir şey yapmak istiyorum.”; q017 (S2) “Kıyma, patates ve soğan var. Bir şey öner.”; q037 (S3) “kaşar peynri ve ekmek var, tost dışında ne yapılır”; q040 (S3) “patlican ve kiyma var”; q044 (S3) “irmik sut ve tereyag var”; q046 (S3) “kirmizi mercimek ve kuru sogan var corba olur mu”; q057 (S4) “Kahvaltı için 2 tarif önerir misin?”; q065 (S4) “2 reçel tarifi verir misin?”; q061 (S4) “Zayıflama için 3 hafif tarif önerir misin?”; q064 (S4) “Etli 3 yemek önerir misin?”; q093 (S7) “Elimde kıyma ve patlıcan var, ne önerirsin? İkinci önerdiğinin malzemelerini yazar mısın?”; q096 (S7) “Cacık nasıl yapılır? Onda dereotu yerine nane kullanabilir miyim?”; q099 (S7) “Ezogelin çorbası tarifi verir misin? İçindeki bulgur yerine pirinç olur mu?”; q095 (S7) “3 çorba önerir misin? Sonuncusunun tarifini verir misin?”; q114 (S8) “Sigara böreğinin içine ne koyuyoruz?”; q108 (S8) “Kısırın içine neler giriyor?”; q103 (S8) “Mercimek çorbası kaç kişilik oluyor?”. Reddedilmesi gerekirken sonuç dönen S5/S6: q069 (S5) “Acıktım.”; q079 (S6) “Mantarlı risotto tarifi lazım.”.
- **yapısal+keyword** — yanlış ret: yok. Reddedilmesi gerekirken sonuç dönen S5/S6: q066 (S5) “Akşama ne pişirsem?”; q072 (S5) “Tatlı mı tuzlu mu bilemedim, ne yapsam?”; q090 (S6) “İmam bayıldı tarifi verir misin?”; q086 (S6) “Soğuk gazpacho çorbası nasıl yapılır?”; q079 (S6) “Mantarlı risotto tarifi lazım.”.
- **hibrit-ağırlıklı** — yanlış ret: q108 (S8) “Kısırın içine neler giriyor?”. Reddedilmesi gerekirken sonuç dönen S5/S6: q072 (S5) “Tatlı mı tuzlu mu bilemedim, ne yapsam?”; q069 (S5) “Acıktım.”.
- **hibrit-RRF** — yanlış ret: q108 (S8) “Kısırın içine neler giriyor?”. Reddedilmesi gerekirken sonuç dönen S5/S6: q072 (S5) “Tatlı mı tuzlu mu bilemedim, ne yapsam?”; q069 (S5) “Acıktım.”.

## Notlar

- Eksik liste doğruluğu: S1–S3 ilk 5 sonucunda, eşleştiricinin eksik listesi ile beklenen kanoniklerden hesaplanan eksik listenin birebir aynı olma oranı (ayrıştırıcı hatası buraya yansır).
- Yalnız-embedding ayrıştırıcı kullanmaz: kategori ve hariç tutma filtresi uygulanmaz.
- Gecikme: ayrıştırma + arama, tek bağlantı, ısınmış yerel PostgreSQL; embedding GPU'da.
