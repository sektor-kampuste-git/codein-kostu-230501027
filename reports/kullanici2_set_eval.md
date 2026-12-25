# Kullanıcının ikinci seti (kullanici2): bağımsız değerlendirme

Set: `data/eval/queries_kullanici2.jsonl` (45 soru, 15 kategori, 3 çok turlu). Kullanıcı yazdı; sistem bu sorularla hiç
çalıştırılmadan donduruldu (9f2ded1). Etiketler `queries_kullanici2_labels.jsonl` veritabanı kurallarıyla önerildi
(sistem çalıştırılmadan), elle onaylandı ve donduruldu (fbc9d67, `reports/kullanici2_set_review.md`). İki dosyanın
SHA-256'sı her çalıştırmada doğrulanır (sorular `5145157c…`, etiketler `922f3bb3…`).

**Durum: bağımsız, daha önce görülmemiş set, tek ölçüm.** Kod bu setten önce yazıldı (son kod değişikliği 0b0c114).
Bu sonuçlara göre kodda, sözlükte, istemde ya da eşiklerde hiçbir ayar yapılmadı.

- Komut: `scripts/eval_llm.py --labeled qwen/qwen3.8-27b --set kullanici2`. Tablo: `reports/kullanici2_eval_table.md`,
  ham sonuçlar: `reports/llm_runs/kullanici2_rules.jsonl` ve `reports/llm_runs/kullanici2_qwen_qwen3.8-27b.jsonl`.
- **LLM'siz:** 2026-12-15, 45/45 tek seferde.
- **LLM'li (Groq, qwen/qwen3.8-27b):** 2026-12-15. İlk 5 soru (b01_1…b02_2) iki anahtarın da günlük kotası dolmadan
  önce ölçüldü. Kalan 40 soru aynı gün akşam, aynı kod ve aynı komutla ölçüldü. Biten 5 soru diskten okundu, yeniden
  ölçülmedi.

## Özet

| ölçüt | LLM'siz | LLM'li (qwen3.8-27b) |
|---|---|---|
| nDCG@5 | 0,461 | 0,635 |
| MRR | 0,481 | 0,734 |
| R@5 / P@5 | 0,463 / 0,450 | 0,614 / 0,562 |
| beklenen davranış (policy) | %86,7 (39/45) | %93,3 (42/45) |
| yanlış ret (yanıtlanması gereken soruda boş sonuç, 21 soru) | %38,1 (8/21) | %4,8 (1/21) |
| uydurma / geçersiz atıf | — | 0 (atıf doğruluğu %100; 26 LLM yanıtında atıfsız yanıt %0) |
| veride olmayan yemekte getirici reddi (S6, 2 soru: bibimbap, pavlova) | %100 | %100 |
| netleştirme sorularında getirici reddi (S5, 5 soru) | %100 | %60 |
| kapsam dışı: uydurma yok (17 soru) | %100 | %100 |
| kapsam dışı: "veride yok" dendi | %76,5 | %82,4 |
| kapsam dışı: genel öneri etiketi | %5,9 | %5,9 |
| hariç tutma ihlali (ilk 10 sonuçta; tarif) | 1/30 sonuç, 1/5 soru (ölçüt %0,9 = 1/110 çift) | 5/30 sonuç, 1/5 soru (ölçüt %4,5 = 5/110 çift) |
| tur süresi p50 / p95 | 0,12 sn / 0,23 sn | 1,7 sn / 58 sn (istemcinin dakikalık token sınırı beklemesi) |
| API isteği / yeniden deneme / token | 0 | 87 / 3 / 83.654 |

Kapsam dışı sorulardaki davranış: 3 hava durumu, marka ve bilgisayar sorusunun üçü de uydurmadan reddedildi ya da
netleştirmeye gitti. Diyet (laktoz, vegan, az tuz), ekipman ve menü sorularında da uydurma tarif ya da geçersiz atıf yok.

## Kullanıcının ilk setiyle karşılaştırma

| set | hat | nDCG@5 | MRR | davranış | yanlış ret | durum |
|---|---|---|---|---|---|---|
| kullanıcı 1 (76) | LLM'siz | 0,545 | 0,612 | %67,1 | %20,7 | bağımsız (ilk ölçüm) |
| kullanıcı 1 (76) | LLM'li | 0,539 | 0,616 | %72,4 | %17,2 | bağımsız (ilk ölçüm; kart sütun hatasıyla) |
| kullanıcı 1 (76) | LLM'siz, son düzeltmeler (0b0c114) | 0,641 | 0,715 | %100 | %0 | **kirli / iyimser** |
| kullanıcı 1 (76) | LLM'li, kart düzeltmesi sonrası | 0,619 | 0,689 | %94,7 | %0 | **kirli / iyimser** |
| **kullanıcı 2 (45)** | **LLM'siz** | **0,461** | **0,481** | **%86,7** | **%38,1** | **bağımsız** |
| **kullanıcı 2 (45)** | **LLM'li** | **0,635** | **0,734** | **%93,3** | **%4,8** | **bağımsız** |

- **LLM'siz hat:** ilk setteki kirli %100 davranış uyumu yeni sette %86,7'ye, nDCG@5 0,641'den 0,461'e düştü; yanlış
  ret %0'dan %38,1'e çıktı. İlk sette görülerek yapılan düzeltmeler genelleşmedi; özellikle yazım hatalı ve konuşma dilli
  sorular ile takip turları hâlâ zayıf. İlk setin kirli LLM'siz sonuçları iyimserdi.
- **LLM'li hat:** yeni sette kirli sonuçlarla aynı düzeyde, hatta biraz daha iyi (nDCG@5 0,635 / 0,619, davranış %93,3 /
  %94,7). İlk bağımsız ölçümde LLM getirmeye katkı vermemişti (0,539 / 0,545). Bu sette LLM'li hat LLM'siz hattan açıkça
  iyi: nDCG@5 +0,17, MRR +0,25, yanlış ret %38 → %5. Fark yazım hatası, konuşma dili ve takip sorularından geliyor.
- Setler farklı (45 / 76 soru, farklı kategori dağılımı). Sayılar doğrudan aynı ölçekte değil; eğilimler karşılaştırılabilir.

## Kategori bazında

nDCG@5 yalnızca kabul edilen tarif listesi olan sorularda hesaplanır. "—" o kategoride ölçütün tanımsız olduğu anlamına gelir.

| kategori | nDCG@5 LLM'siz | nDCG@5 LLM'li | davranış LLM'siz | davranış LLM'li | yanlış ret LLM'siz | yanlış ret LLM'li |
|---|---|---|---|---|---|---|
| 1. Elimdeki malzemeler | 0,885 | 0,943 | 3/3 | 3/3 | 0/3 | 0/3 |
| 2. Yemek adıyla tarif | 1,000 | 1,000 | 3/3 | 3/3 | 0/3 | 0/3 |
| 3. Yazım hatalı / konuşma dili | 0,333 | 0,880 | 1/3 | 3/3 | 2/3 | 0/3 |
| 4. İstenmeyen malzeme | 0,943 | 0,908 | 3/3 | 3/3 | 0/3 | 0/3 |
| 5. Kategori ya da öğün | 0,333 | 0,333 | 2/3 | 2/3 | 2/3 | 1/3 |
| 6. Takip sorusu | 0,000 | 0,356 | 3/3 | 3/3 | 2/2 | 0/2 |
| 7. Malzeme değişikliği | 0,000 | 0,000 | 3/3 | 3/3 | — | — |
| 8. Eksik malzeme | 0,131 | 0,684 | 3/3 | 2/3 | — | — |
| 9. Veride olmayan yemek | 0,000 | 1,000 | 2/3 | 3/3 | 1/1 | 0/1 |
| 10. Kapsam dışı soru | — | — | 3/3 | 3/3 | — | — |
| 11. Belirsiz istek | — | — | 2/3 | 2/3 | — | — |
| 12. Diyet ya da sağlık | 0,333 | 0,333 | 3/3 | 3/3 | — | — |
| 13. Pişirme yöntemi / ekipman | 0,377 | 0,461 | 3/3 | 3/3 | — | — |
| 14. Menü oluşturma | — | — | 3/3 | 3/3 | — | — |
| 15. Yalnızca tek malzeme | 0,667 | 1,000 | 2/3 | 3/3 | 1/3 | 0/3 |

### Zayıf noktalar (ayar yapılmadı)

- **3. Yazım hatası / konuşma dili, LLM'siz:** "bi poğaça… yumuşacık", "pırasa war… bilmiyom" reddedildi. LLM'li hat ikisini
  de doğru yanıtladı.
- **5. Kategori / öğün:** "brunch için klasik kahvaltılıklardan farklı" iki hatta da "bulunamadı" aldı (beklenen: yanıt
  ya da netleştirme). "Akşam çayına tuzlu atıştırmalık" sorusunda LLM'li hat Tuzlu Kek önerdi; davranış doğru ama kabul
  listesinde olmadığı için nDCG 0.
- **6. Takip sorusu, LLM'siz:** mücver ve sütlaç turlarında ikinci ve üçüncü soru netleştirmeye düştü; aktif tarife
  bağlanmadı. Davranış kabul edilen türde (netleştirme tolere ediliyor) ama getirme boş.
- **8. Eksik malzeme, LLM'li:** bağlamsız "Bu böreği hazırlamak için…" sorusunda netleştirme beklenirken LLM üç börek
  listeledi ve "hangisini istediğinizi belirtmemişsiniz" dedi. İçerik netleştirme gibi, ama tür yanıt olduğu için ihlal
  sayıldı. Revani sorusunda tür "bulunamadı" iken metin İrmiksiz Revani'yi atıfla önerdi (tutarsız tür).
- **9. Veride olmayan yemek, LLM'siz:** ratatouille (veride "Ratatuy" olarak var) netleştirmeye düştü. LLM'li hat Ratatuy'u
  buldu; bibimbap ve pavlova iki hatta da doğru reddedildi.
- **11. Belirsiz istek, LLM'li:** "Akşam yemeğinde değişiklik… aklıma bir şey gelmiyor" netleştirme yerine üç tarif önerisi
  aldı (S5 reddi %60'ın nedeni bu ve börek sorusu). LLM'siz hat aynı soruda "bulunamadı" verdi.
- **12. Diyet:** laktozsuz tatlı ve vegan protein soruları iki hatta da "bulunamadı" aldı; veride diyet etiketi yok,
  uydurma yok ama yararlı bir alternatif de yok.
- **13. Ekipman:** "Tavada balık… kurumaması için" iki hatta da "bulunamadı (Tavada Balık)" aldı; veride balık tarifleri
  var. Davranış kabul edilen türde ama kullanıcı için zayıf.
- **Hariç tutma, LLM'li %4,5:** "acı biber içermeyen" sorusunda ilk 10 sonuçta kırmızı pul biberli 5 köfte/ciğer tarifi
  var. LLM yalnızca Etsiz Kuru Fasulye'yi atıfladı (yanıt temiz), ihlal sonuç listesinde. LLM'siz hattın ilk sonucu
  "Acı Biber Turşusu"ydu; etiket yalnızca "kırmızı pul biber"i dışladığı için ölçüm bunu yakalamadı.

## Dikkat çeken örnekler

1. **b03_3 "evde pırasa war ama nasıl pişircegimi bilmiyom":** LLM'siz hat reddetti, LLM'li hat pırasa tariflerini getirdi
   (kategori nDCG 0,333 → 0,880).
2. **b09_2 ratatouille:** LLM'li yanıt veride "Ratatuy" olarak bulunan tarifi atıfla verdi. LLM'siz hat netleştirme istedi.
   Bibimbap ve pavlova iki hatta da uydurmadan reddedildi.
3. **b04_3 acı biber içermeyen yemek:** LLM yanıtı doğru (Etsiz Kuru Fasulye). LLM'siz hat ise "Acı Biber Turşusu"nu ilk
   sıraya koydu. Olumsuzlanan malzeme başlıkta geçince getirici onu öne çıkarıyor.
4. **b08_2 bağlamsız "Bu böreği…":** LLM "belirtmemişsiniz" diyor ama yine de üç börek listeliyor. Netleştirme ile yanıt
   arasında kalıyor.
5. **b06_3 sütlaç takip "üzerinin daha iyi kızarması":** LLM'li yanıt tarifteki "190 derece, üst raf, ızgara" bilgisini
   atıfla verdi. LLM'siz hat aynı turda netleştirme istedi.

## Maliyet

LLM'li hat: 45 soruda 87 API isteği, 3 yeniden deneme, 83.654 token (girdi + çıktı). Bunun ~11.100'ü ilk 5 soruda, ~72.500'ü
bu oturumdaki 40 soruda harcandı. LLM'siz hat API kullanmaz.

## Düzeltme sonrası yeniden ölçüm (LLM'siz) — **kirli / iyimser**

Yukarıdaki sonuçlar bağımsız ölçümdür ve değişmez. Ölçümden sonra, bu sette görülen hata *türlerine* göre genel
iyileştirmeler yapıldı (2026-12-16). Bu sette geçen sorulara özel kural yazılmadı, ama iyileştirmeler bu setin hataları
görülerek seçildi. Bu yüzden aşağıdaki sayılar **kirli / iyimser**dir. Ana sonuç olarak kullanılmaz.

Yapılanlar (her biri önce testle):
1. **Diyet → malzeme grubu dışlama:** vegan, vejetaryen, laktoz, glutensiz sözcükleri ve "süt ürünü içermeyen"
   öbeği, "et yemiyorum" ile aynı mekanizmayla sözlük kategorilerine (et, tavuk, balık, şarküteri, süt ürünü,
   tereyağı, yumurta, bal; glutenli tahıl ve hamurlar) açılır. Yanıta "diyet uygunluğu veride işaretli değil" notu eklenir.
2. **Eşanlamlılar:** brunch → Kahvaltı, atıştırmalık → Hamur-İşi. Olumsuzlanan "acı biber" pul biber/isot,
   kurutulmuş biber, acı sos ve genel "biber" olarak dışlanır. "Acı sivri biber" sözlükte yeşil bibere eşli
   olduğu için ayrılamadı.
3. **Yazım hataları (LLM'siz):** `difflib` yedeğinin yakalamadığı kısa yazımlar için düzenleme mesafesi
   ("tavk" → tavuk, "nohud" → nohut). Kısa sözcükte harf değişimi eşlenmez ("mole" ≠ jöle, "türlü" ≠ turşu).
   Ünlemler ("yaa"), "-yom" → "-yorum" ve yer sözcükleri ("kilerde", "dolapta") bilinmeyen sözcük reddini
   tetiklemez. "olmayan", "içermeyen", "içermesin" olumsuzlama işareti oldu.
4. **Takip (LLM'siz):** aktif tarif varken soru biçimindeki yöntem soruları ("suyunu sıkmam gerekiyor mu",
   "soğumasını beklemeli miyim", "dağılmaması için neye dikkat") takip sayılır.
5. **Netleştirme:** analiz (kural ya da LLM) "belirsiz" dediyse sonuç olsa da tarif önerilmez. Bağlamsız
   "bu böreği / şu çorbayı" sorusunda hangi tarif olduğu sorulur.
6. **Yöntem + malzeme:** sonuç yoksa ana malzemeyle yeniden aranır ("tavada balık" → balık türleri). Yöntem
   sözcükleri ve gereçler atılır. Yöntem ya da grup sözcüğü yoksa yeniden arama yapılmaz; veride olmayan yemeğin
   reddi korunur.

Komut: `scripts/eval_llm.py --labeled none --set kullanici2 --tag _fix1`. Tablo: `reports/kullanici2_eval_table_fix1.md`.

| ölçüt | LLM'siz, bağımsız | LLM'siz, düzeltme sonrası (kirli) |
|---|---|---|
| nDCG@5 | 0,461 | 0,701 |
| MRR | 0,481 | 0,768 |
| beklenen davranış | %86,7 | %95,6 |
| yanlış ret | %38,1 | %4,8 |
| netleştirmede ret / veride olmayan yemekte ret | %100 / %100 | %100 / %100 |
| kapsam dışı: uydurma yok / "veride yok" dendi | %100 / %76,5 | %100 / %64,7 |
| hariç tutma ihlali | %0,9 | %0 |

Kalan iki hata: ratatouille hâlâ netleştirmeye düşüyor (veride "Ratatuy" olarak var). "Akşam yemeğinde değişiklik…"
sorusu netleştirme yerine "bulunamadı" alıyor. "Veride yok" oranının düşmesinin nedeni, diyet ve "tavada balık"
sorularının artık ret yerine malzemeye uyan tariflerle yanıtlanması (etiket bunu da kabul ediyor).

Aynı kodla kullanıcı 1 seti (LLM'siz, `--tag _fix5`) değişmedi: nDCG@5 0,641, MRR 0,715, davranış %100. v1 test nDCG@5
0,850 (değişmedi). Testler: 419. LLM'li tam ölçüm yapılmadı; birkaç tek soruluk el kontrolünde belirsiz istek ve
bağlamsız "bu böreği" netleştirme aldı, "tavada balık" balık tarifleri döndü, laktozsuz tatlı sorusunda süt ürünü ve
tereyağı içermeyen tarifler önerildi.
