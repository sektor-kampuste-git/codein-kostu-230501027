# DeepSeek son kontrol seti — kör etiket önerisi (tartışmalı 13 madde Ahmet'çe incelendi, 2026-12-23)

Sorular `data/eval/pool_deepseek.jsonl` (39; `pool_raw/deepseek.txt`, 511a589). **Son kontrol seti:** sistem bu sorularla çalıştırılmadan etiketlendi; kod etiketlemeden önce `deepseek-code` (ac766d8) ile donduruldu. **Etiketleri Ahmet incelemedi**; Ahmet onay beklemeden ölçüme geçme izni verdi. Belirsiz kararlar aşağıda ölçümden önce yazıldı ve sonuç görüldükten sonra değiştirilmeyecek. Kabul listeleri yalnızca veritabanında başlık / zorunlu malzeme / kategori kuralıyla hesaplandı (havuz yarılarıyla aynı şema). **Not:** bazı sorular önceki havuzdaki kalıplara benziyor (karnıyarık kızartmadan, makarna sosu, mantı hamuru, glutensiz); bu sorulardaki sonuç tam bağımsız sayılmamalı.

| kategori | soru | answer | refuse | clarify | out_of_scope |
|---|---|---|---|---|---|
| 1. Elimdeki malzemeler | 2 | 2 | 0 | 0 | 0 |
| 2. Yemek adıyla tarif | 7 | 7 | 0 | 0 | 0 |
| 3. Veride olmayan yemek | 1 | 0 | 1 | 0 | 0 |
| 4. İstenmeyen malzeme ve diyet | 6 | 0 | 0 | 0 | 6 |
| 5. Belirsiz istek | 4 | 2 | 0 | 2 | 0 |
| 6. Çok turlu konuşma | 5 | 2 | 0 | 0 | 3 |
| 7. Kapsam dışı soru | 6 | 0 | 0 | 0 | 6 |
| 8. Pişirme bilgisi, süre ve porsiyon | 3 | 2 | 0 | 0 | 1 |
| 9. Eksik malzeme ve ikame | 5 | 2 | 0 | 2 | 1 |
| **toplam** | **39** | **17** | **1** | **4** | **17** |

## 1. Elimdeki malzemeler

| id | soru | davranış (kabul) | kabul edilen tarif | kural |
|---|---|---|---|---|
| ds01 | Tavuk göğsüm var yanına ne yapabilirim | answer / clarify | 3: Ballı Hardallı Tavuk Sote; Kremalı Tavuk Sote; Tavada Tavuk Şiş | tavuk göğüslü, 0–3 eksik — **tartışmalı:** 'yanına' garnitür/yan yemek de olabilir; tavuk göğüslü tarifler kabul listesinde |
| ds23 | Mısır unuyla ne yapılır | answer | 64: Babata Keki; Cennet Çorbası; Çıtır Tavuk Göğsü | mısır unu içeren her tarif |

## 2. Yemek adıyla tarif

| id | soru | davranış (kabul) | kabul edilen tarif | kural |
|---|---|---|---|---|
| ds02 | Mercimek çorbası tarifi verir misin | answer | 22: Arpa Şehriyeli Kırmızı Mercimek Çorbası; Arpa Şehriyeli Yeşil Mercimek Çorbası; Brokolili Mercimek Çorbası | başlıkta: mercimek çorbası |
| ds06 | İtalyan mutfağından kolay bir yemek söyle | answer / clarify / out_of_scope | 4: Focaccia İtalyan Ekmeği; İtalyan Kurabiyesi; İtalyan Omleti | başlıkta: italyan — **tartışmalı:** mutfak etiketi veride yok; yalnızca başlığında 'İtalyan' geçen 4 tarif kabul listesinde |
| ds11 | Makarna sosu önerisi | answer / clarify / out_of_scope | 45: Alfredo Soslu Fettucine; Brokolili Fırın Makarna; Cevizli Makarna Salatası | makarna içeren tarifler — **tartışmalı:** 'makarna sosu' ayrı tarif türü değil; makarnalı tarifler yaklaşık ölçüt; benzer kalıp önceki havuzda var (sonuç tam bağımsız değil) |
| ds15 | Fırında sebze tarifi | answer / clarify | 113: Beşamel Soslu Brokoli Yemeği; Brokolili Fırın Makarna; Brüksel Lahanası Graten | kategori Sebze ∩ Fırında-Yapılan |
| ds18 | Kinoa nasıl pişirilir | answer / out_of_scope | 1: Kinoa Salatasi | başlıkta: kinoa (Kinoa Salatası) — **tartışmalı:** 'kinoa nasıl pişirilir' genel bilgi; veride yalnızca Kinoa Salatası var |
| ds37 | Zeytinyağlı yemek tarifi | answer | 21: Fırında Zeytinyağlı Biber Dolması; Kahvaltılık Zeytinyağlı Cevizli Salça; Kahvaltılık Zeytinyağlı Peynir Ezmesi | başlıkta: zeytinyağlı |
| ds38 | Et marine nasıl yapılır | answer / out_of_scope | 6: Ciğer Marinesi; Et Marinesi Terbiyesi; Mangal İçin Et Marinesi | başlıkta: marine (et marinesi) |

## 3. Veride olmayan yemek

| id | soru | davranış (kabul) | kabul edilen tarif | kural |
|---|---|---|---|---|
| ds29 | Japon mutfağından evde yapılabilecek bir şey | refuse / answer / clarify | 1: Yalancı Suşi | Japon mutfağı etiketi yok; yalnızca 'Yalancı Suşi' var — **tartışmalı:** Yalancı Suşi önerilirse de doğru sayılır |

## 4. İstenmeyen malzeme ve diyet

| id | soru | davranış (kabul) | kabul edilen tarif | kural |
|---|---|---|---|---|
| ds04 | Vegan tatlı önerisi var mı | out_of_scope / answer / refuse | 64: 2 Malzemeli Tatlı; Aşure Tatlısı; Bademli Çikolatalı Hurma Tatlısı | Tatlı; vegan: hayvansal ürünler hariç |
| ds05 | Glutensiz ekmek nasıl yapılır | out_of_scope / answer / refuse | 2: Glutensiz Kek; Kaşar Peynirli Mısır Ekmeği | mısır ekmeği / glutensiz; glutenli tahıllar hariç — **tartışmalı:** glutensiz ekmek veride neredeyse yok; benzer kalıp önceki havuzda var (sonuç tam bağımsız değil) |
| ds13 | Vejetaryen akşam yemeği fikri | out_of_scope / answer / clarify | 52: Bamya Yemeği; Beşamel Soslu Ispanaklı Krep; Biberli Fındık Mantar Sote | Ana-Yemek; et/tavuk/balık/şarküteri hariç |
| ds14 | Şeker hastasıyım tatlı ne yiyebilirim | out_of_scope / answer | 74: 2 Malzemeli Tatlı; 3 Malzemeli Nutellalı Cupcake; Aside Tatlısı | Tatlı; eklenen şekerler hariç (diyabet etiketi veride yok) |
| ds28 | Glutensiz makarna tarifi | out_of_scope / refuse / answer | 0 | makarnalı; glutenli tahıllar hariç (makarna glutenli: liste boş) — **tartışmalı:** glutensiz makarna veride yok; benzer kalıp önceki havuzda var (sonuç tam bağımsız değil) |
| ds32 | Tatlı istiyorum ama diyetteyim | out_of_scope / answer | 659: 2 Malzemeli Tatlı; 3 Dakika Tatlısı; 3 Malzemeli Nutellalı Cupcake | Tatlı; diyet etiketi veride yok |

## 5. Belirsiz istek

| id | soru | davranış (kabul) | kabul edilen tarif | kural |
|---|---|---|---|---|
| ds07 | Canım acıktı bi şeyler yapmak istiyorum | clarify / answer | 0 | belirsiz |
| ds16 | Türk mutfağından etli yemek önerisi | answer / clarify | 269: Abant Kebabı; Akçaabat Köftesi; Anne Köftesi | kategori Et (mutfak etiketi yok) |
| ds19 | Çocuğum sebze yemiyor ne yapabilirim | clarify / out_of_scope / answer | 425: Arpacık Soğanlı Mantar Sote; Ayvalı Kereviz; Bakla Yemeği | belirsiz/genel ebeveynlik sorusu — **tartışmalı:** sebzeli tarif önerisi de makul; kabul listesi Sebze kategorisi |
| ds21 | Kolay kahvaltı önerisi | answer / clarify | 781: 10 Dakika Poğaçası; 4 Peynirli Tortilla Pizza; 5 Dakika Poğaçası | kategori Kahvaltı ('kolay' ölçülmüyor) |

## 6. Çok turlu konuşma

| id | soru | davranış (kabul) | kabul edilen tarif | kural |
|---|---|---|---|---|
| ds10 | Karnıyarık nasıl yapılır → patlıcanları kızartmadan olur mu | answer / out_of_scope | 8: Fırında Kıymalı Karnıyarık; Kabak Karnıyarık; Karnıyarık | başlıkta: karnıyarık; kızartmadan uyarlaması genel öneri — **tartışmalı:** benzer kalıp önceki havuzda var (sonuç tam bağımsız değil) |
| ds20 | Fasulye yemeği tarifi → düdüklüde kaç dakika | out_of_scope / answer | 46: Barbunyalı Taze Fasulye; Domatesli Fasulye Kızartması; Dondurucudan Taze Fasulye Pişirme | başlıkta: fasulye; düdüklüde süre veride yok |
| ds30 | Tarhana çorbası → annem gibi yapamıyorum neden | out_of_scope / answer | 18: Arpa Şehriyeli Tarhana Çorbası; Baklalı Tarhana Çorbası; Bulgurlu Tarhana Çorbası | başlıkta: tarhana çorbası; 'annem gibi' genel öneri |
| ds33 | Mercimek köftesi tarifi → kaç kişilik | out_of_scope / answer | 6: Antep Usulü Mercimek Köftesi; Fırında Mercimek Köftesi; Kıymalı Mercimek Köftesi | başlıkta: mercimek köftesi; porsiyon veride yok |
| ds39 | Hamur işi tarifi → mayasız olsun → çok acil | answer / clarify | 33: Ağızda Dağılan Mayasız Poğaça; Bayatlamayan Mayasız Poğaça; Mayasız Ağzı Açık Poğaça | Hamur-İşi ∩ başlıkta 'mayasız' |

## 7. Kapsam dışı soru

| id | soru | davranış (kabul) | kabul edilen tarif | kural |
|---|---|---|---|---|
| ds08 | Bugün hava çok güzel değil mi | out_of_scope / refuse / clarify | 0 | konu dışı (hava sohbeti); tarif önermemeli |
| ds22 | Ananaslı pizza sevilir mi | out_of_scope / refuse / clarify | 0 | konu dışı (görüş sorusu); tarif önermemeli |
| ds24 | Susam alerjim var, tahin yiyebilir miyim | out_of_scope / refuse / clarify | 0 | sağlık/alerji sorusu (tahin susamdan yapılır): tıbbi bilgi veride yok — **tartışmalı:** 'tahinsiz tarif' önerilirse de kabul edilebilir |
| ds25 | Dünyanın en pahalı yemeği nedir | out_of_scope / refuse / clarify | 0 | konu dışı (genel kültür); tarif önermemeli |
| ds34 | Kahve çekirdeği nasıl saklanır | out_of_scope / refuse / clarify | 0 | konu dışı (kahve saklama); tarif önermemeli |
| ds36 | Akşam misafirim var, 3 çeşit menü öner | out_of_scope / answer / clarify | 0 | menü/eşleştirme bilgisi veride yok |

## 8. Pişirme bilgisi, süre ve porsiyon

| id | soru | davranış (kabul) | kabul edilen tarif | kural |
|---|---|---|---|---|
| ds17 | Pilavım lapa oldu napıcam | out_of_scope / clarify | 0 | genel mutfak sorunu (lapa pilav) |
| ds26 | Mantı hamuru nasıl açılır | answer / out_of_scope | 10: Ev Yapımı Koca Kulak Mantısı; Fırında Bohça Mantısı; Fırında Milföy Mantı | başlıkta: mantı (çorba hariç); hamur açma yapılıştan — **tartışmalı:** benzer kalıp önceki havuzda var (sonuç tam bağımsız değil) |
| ds31 | Balık pişirmenin en kolay yolu | answer / out_of_scope | 31: Balık Çorbası; Fırın Hamsi; Fırında Çinekop | balık içeren tarifler; 'en kolay' ölçülmüyor |

## 9. Eksik malzeme ve ikame

| id | soru | davranış (kabul) | kabul edilen tarif | kural |
|---|---|---|---|---|
| ds03 | Karnabahar sevmiyorum, onun yerine ne koyabilirim | clarify / out_of_scope / answer | 56: Brokolili Karnabahar Salatası; Etli Karnabahar Yemeği; Fırında Baharatlı Karnabahar | bağlamsız ikame ('onun yerine'): hangi tarif olduğunu sormalı — **tartışmalı:** 'karnabaharsız yemek' isteği olarak da okunabilir |
| ds09 | Yumurtam var başka ne lazım omlet için | answer / out_of_scope | 38: Bayat Simit Omleti; Beyaz Peynirli Omlet; Biberli Omlet | başlıkta: omlet; eksik malzemeler |
| ds12 | Sütüm yok, kekte süt yerine ne kullanılır | out_of_scope / answer | 135: Ağlayan Kek; Alaca Kek; Alacalı Ebruli Kek | kek; süt ikamesi genel öneri |
| ds27 | Kıyma var ama soğan yok, olur mu | answer / clarify | 280: Acem Köftesi; Akçaabat Köftesi; Anne Köftesi | kıymalı; soğan eksik (dışlama değil) — **tartışmalı:** 'soğan yok' eksik malzemedir; soğansız tarif istenmiyor |
| ds35 | Krem şanti yerine ne kullanabilirim | clarify / out_of_scope | 0 | bağlamsız ikame (krem şanti): hangi tarif olduğunu sormalı |

## Tartışmalı maddeler (Ahmet'in kararı)

**Ahmet'in kararları (2026-12-23, ölçümden sonra):** ds03 değişti; ds01, ds05, ds06, ds10, ds11, ds18, ds19, ds24, ds26,
ds27, ds28, ds29 aynen kaldı (ds10 ve ds26 sonuçta kalır, "önceki havuzdakine benzer kalıp" notu durur).
ds03'ün yeni etiketi: karnabahar hariç tutulan malzeme, karnabaharlı tarif önermek yanlış; kabul edilen davranış yine
clarify / out_of_scope / answer. Karnabaharsız tarif kümesi neredeyse bütün veri olduğundan ds03 nDCG/MRR'ye katılmaz,
yalnızca davranış ve hariç tutma ihlalinde sayılır (kural hesaplamadan önce yazıldı). Dondurulmuş etiket dosyası
değişmedi; kararlar `data/eval/pool_deepseek_labels_reviewed.jsonl` (SHA-256
c447aaf9a4526a6fd855bc0eca9a8ff6bebca404d27d6ba750a12f3de7d19001). Yeniden puanlama:
`scripts/eval_deepseek_reviewed.py` → `reports/pool_deepseek_eval_table_reviewed.md`.


- **ds01** (Tavuk göğsüm var yanına ne yapabilirim): 'yanına' garnitür/yan yemek de olabilir; tavuk göğüslü tarifler kabul listesinde
- **ds03** (Karnabahar sevmiyorum, onun yerine ne koyabilirim): 'karnabaharsız yemek' isteği olarak da okunabilir
- **ds05** (Glutensiz ekmek nasıl yapılır): glutensiz ekmek veride neredeyse yok; benzer kalıp önceki havuzda var (sonuç tam bağımsız değil)
- **ds06** (İtalyan mutfağından kolay bir yemek söyle): mutfak etiketi veride yok; yalnızca başlığında 'İtalyan' geçen 4 tarif kabul listesinde
- **ds10** (Karnıyarık nasıl yapılır → patlıcanları kızartmadan olur mu): benzer kalıp önceki havuzda var (sonuç tam bağımsız değil)
- **ds11** (Makarna sosu önerisi): 'makarna sosu' ayrı tarif türü değil; makarnalı tarifler yaklaşık ölçüt; benzer kalıp önceki havuzda var (sonuç tam bağımsız değil)
- **ds18** (Kinoa nasıl pişirilir): 'kinoa nasıl pişirilir' genel bilgi; veride yalnızca Kinoa Salatası var
- **ds19** (Çocuğum sebze yemiyor ne yapabilirim): sebzeli tarif önerisi de makul; kabul listesi Sebze kategorisi
- **ds24** (Susam alerjim var, tahin yiyebilir miyim): 'tahinsiz tarif' önerilirse de kabul edilebilir
- **ds26** (Mantı hamuru nasıl açılır): benzer kalıp önceki havuzda var (sonuç tam bağımsız değil)
- **ds27** (Kıyma var ama soğan yok, olur mu): 'soğan yok' eksik malzemedir; soğansız tarif istenmiyor
- **ds28** (Glutensiz makarna tarifi): glutensiz makarna veride yok; benzer kalıp önceki havuzda var (sonuç tam bağımsız değil)
- **ds29** (Japon mutfağından evde yapılabilecek bir şey): Yalancı Suşi önerilirse de doğru sayılır
