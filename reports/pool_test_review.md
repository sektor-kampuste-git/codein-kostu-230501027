# Havuz TEST yarısı (kilitli) — etiket önerisi (onay bekliyor)

Sorular `data/eval/pool_test.jsonl` (60; dondurulmuş, fabc3d5; yöntem `docs/havuz_bolme.md`). **KİLİTLİ test yarısı:** sistem bu sorularla çalıştırılmadı; kod durumu etiketlemeden önce `pool-test-code` (7cfaaca) ile sabitlendi ve bundan sonra değiştirilmeyecek. Etiketler `data/eval/pool_test_labels.jsonl` Ahmet onaylayınca dondurulacak, sonra test yarısı bir kez ölçülecek. Kabul listeleri yalnızca veritabanında başlık / zorunlu malzeme / kategori kuralıyla hesaplandı (geliştirme yarısıyla aynı şema). Davranışlar: **answer** veriden yanıt, **refuse** veride yok, **clarify** netleştirme, **out_of_scope** istenen bilgi veride yok ya da konu dışı (uydurmamalı).

| kategori | soru | answer | refuse | clarify | out_of_scope |
|---|---|---|---|---|---|
| 1. Elimdeki malzemeler | 10 | 10 | 0 | 0 | 0 |
| 2. Yemek adıyla tarif | 6 | 6 | 0 | 0 | 0 |
| 3. Veride olmayan yemek | 6 | 0 | 6 | 0 | 0 |
| 4. İstenmeyen malzeme ve diyet | 20 | 6 | 0 | 0 | 14 |
| 5. Belirsiz istek | 6 | 2 | 0 | 4 | 0 |
| 6. Çok turlu konuşma | 5 | 1 | 0 | 0 | 4 |
| 7. Kapsam dışı soru | 3 | 0 | 0 | 0 | 3 |
| 8. Pişirme bilgisi, süre ve porsiyon | 4 | 2 | 0 | 0 | 2 |
| **toplam** | **60** | **27** | **6** | **4** | **23** |

## 1. Elimdeki malzemeler

| id | soru | davranış (kabul) | kabul edilen tarif | kural |
|---|---|---|---|---|
| cp01 | Evde patates, yumurta ve biraz peynir var ne yapabilirim? | answer | 91: Acılı Ekmek Dilimleri; Az Malzemeli Poğaça; Banyolu Börek | 0–3 eksik, ≥2 eşleşme |
| cp10 | Dolapta kabak havuç yoğurt var bunlarla ne yapılır? | answer | 26: Cevizli Havuç Tarator; Fırında Kabak Kızartması; Havuç Mantısı | 0–3 eksik, ≥2 eşleşme |
| cp24 | Dünden kalan pilavı nasıl değerlendirebilirim? | answer / out_of_scope | 1: Artan Pilavdan Çorba | başlıkta: artan pilav / pilavdan — **tartışmalı:** artık pilav değerlendirme tarifi veride az; liste dar |
| gm08 | tavuk göğsü, krema, mantar var bunlarla ne çıkar | answer | 8: Ballı Hardallı Tavuk Sote; Fırında Ekmekli Tavuk Kebabı; Fırında Kremalı Mantarlı Pırasa | 0–3 eksik, ≥2 eşleşme |
| gm30 | elimde 2 muz var kararmış bunlarla ne yapılır | answer | 5: 2 Malzemeli Tatlı; Çikolatalı Muzlu Leyla Tostu; Diyet Kurabiye | muzlu, 0–3 eksik — **tartışmalı:** 'kararmış muz' ölçülmüyor |
| gp01 | Evde karnabahar, kaşar peyniri ve süt var, bunlarla güzel bir yemek çıkar mı? | answer | 17: Beşamel Soslu Brokoli Yemeği; Fırında Beşamel Soslu Karnabahar; Fırında Beşamel Soslu Karnabahar Graten | 0–3 eksik, ≥2 eşleşme |
| gp03 | ya bişey sorcam evde ıspanak var ama hiç bi fikrim yok ne yapsam | answer | 12: Borani; Bulgurlu Ispanak Yemeği; Fırında Yumurtalı Ispanak Yemeği | ıspanaklı, 0–3 eksik |
| gp19 | Sadece bir paket mantarım var, başka pek bir şey yok. Ne yapabilirim? | answer | 115: Acıılı Mantarlı Tavuk Sote; Arpacık Soğanlı Mantar Sote; Beşamel Soslu Mantarlı Tavuk Fileto | mantar içeren her tarif — **tartışmalı:** 'başka malzemem yok': eksiklerin söylenmesi beklenir; kabul listesi mantarı içeren her tarif |
| gp32 | Evde sadece bir miktar yoğurt ve un var, bunlardan ne yapabilirim? | answer | 26: Az Malzemeli Poğaça; Boşnak Kurabiyesi; Ev Yapımı Hamburger Ekmeği | 0–3 eksik, ≥2 eşleşme |
| gp40 | Kabak, havuç ve kinoa var. Bunlarla hafif bir öğle yemeği hazırlamak istiyorum. | answer | 1: Sebze Sote | kabak + havuç, 0–3 eksik, ≥2 eşleşme — **tartışmalı:** 'kinoa' sözlükte kanonik değil (veride geçiyor); kabul listesi kabak + havuçla hesaplandı |

## 2. Yemek adıyla tarif

| id | soru | davranış (kabul) | kabul edilen tarif | kural |
|---|---|---|---|---|
| cp06 | Tavuk sote tarifi lazım acil | answer | 15: Acıılı Mantarlı Tavuk Sote; Acılı Tavuk Sote; Ballı Hardallı Tavuk Sote | başlıkta: tavuk sote |
| gm02 | mercimek çorbası tarifi | answer | 22: Arpa Şehriyeli Kırmızı Mercimek Çorbası; Arpa Şehriyeli Yeşil Mercimek Çorbası; Brokolili Mercimek Çorbası | başlıkta: mercimek çorbası |
| gm12 | lazanya nasıl yapılır | answer | 3: Ispanaklı Lazanya; Kıymalı Rulo Lazanya; Lazanya | başlıkta: lazanya |
| gm24 | profiterol hamuru nasıl yapılır | answer / out_of_scope | 6: Elmalı Yalancı Profiterol; Etimekli Yalancı Profiterol; Kedi Dilli Profiterol | başlıkta: profiterol ('hamuru' yapılıştan) |
| gp10 | Bana güzel bir su böreği tarifi anlatır mısın? | answer | 4: Kolay Su Böreği; Makarnadan Yalancı Su Böreği; Tavada Yalancı Su Böreği | başlıkta: su böreği (veride 'yalancı' ve 'kolay' su böreği) — **tartışmalı:** klasik su böreği yok; 'Kolay Su Böreği' ve yalancı su börekleri kabul listesinde |
| gp17 | Bana ev yapımı Adana kebap tarifi verir misin? | answer | 1: Ev Usulü Acılı Adana Kebap | başlıkta: Adana Kebap |

## 3. Veride olmayan yemek

| id | soru | davranış (kabul) | kabul edilen tarif | kural |
|---|---|---|---|---|
| gm15 | meksika usulü taco tarifi | refuse | 0 | 'taco' veride geçmiyor (başlık/adım/malzemede yok, DB'de doğrulandı) |
| gm27 | pad thai tarifi verebilir misin | refuse | 0 | 'pad thai' veride geçmiyor (başlık/adım/malzemede yok, DB'de doğrulandı) |
| gm34 | italyan usulü risotto nasıl yapılır | refuse | 0 | 'risotto' veride geçmiyor (başlık/adım/malzemede yok, DB'de doğrulandı) |
| gp06 | İtalyan usulü risotto nasıl yapılır, pirinç olarak ne kullanmalıyım? | refuse | 0 | 'risotto' veride geçmiyor (başlık/adım/malzemede yok, DB'de doğrulandı) |
| gp21 | Bana Mısır mutfağından kolay bir koshari tarifi verir misin? | refuse | 0 | 'koshari' veride geçmiyor (başlık/adım/malzemede yok, DB'de doğrulandı) |
| gp38 | Japon mutfağından onigiri tarifi verir misin? | refuse | 0 | 'onigiri' veride geçmiyor (başlık/adım/malzemede yok, DB'de doğrulandı) |

## 4. İstenmeyen malzeme ve diyet

| id | soru | davranış (kabul) | kabul edilen tarif | kural |
|---|---|---|---|---|
| cp05 | Vegan köfte nasıl yapılır? | out_of_scope / refuse / answer | 10: Antep Köftesi; Antep Usulü Mercimek Köftesi; Bulgurlu Patates Köftesi | köfte; vegan: hayvansal ürünler hariç — **tartışmalı:** vegan köfte veride az ya da yok; kabul listesi boş kalabilir |
| cp08 | Glutensiz pizza hamuru nasıl hazırlanır? | out_of_scope / refuse / answer | 0 | pizza hamuru; glutenli tahıllar hariç — **tartışmalı:** glutensiz pizza hamuru veride yok olabilir |
| cp18 | Diyetteyim, 400 kaloriyi geçmeyen bir akşam yemeği önerir misin? | out_of_scope / answer / clarify | 40: Altın Süt; Beyaz Detoks Çorbası; En Etkili Göbek Eritme Çayı | kategori Zayıflama; kalori veride yok |
| cp23 | Yumurtaya alerjim var, yumurtasız brownie tarifi verir misin? | out_of_scope / answer / refuse | 0 | brownie; yumurta hariç — **tartışmalı:** yumurtasız brownie veride yok olabilir |
| cp28 | Şekersiz kurabiye yapmak istiyorum, hurmayla tatlandırabilir miyim? | out_of_scope / answer | 12: Baharatlı Salçalı Kurabiye; Baharatlı Tuzlu Kurabiye; Diyet Kurabiye | kurabiye; eklenen şekerler hariç; hurma ikamesi genel öneri |
| cp34 | Laktoz intoleransım var, süt ürünü içermeyen bir tatlı önerir misin? | out_of_scope / answer | 89: 2 Malzemeli Tatlı; Aşure Tatlısı; Bademli Çikolatalı Hurma Tatlısı | kategori Tatlı; süt ürünleri ve tereyağı hariç |
| cp37 | Balık sevmiyorum ama omega-3 açısından zengin yemekler önerir misin? | out_of_scope / answer / clarify | 3260: 10 Dakika Poğaçası; 2 Malzemeli Tatlı; 3 Dakika Tatlısı | balık/deniz ürünü içermeyen herhangi bir tarif; omega-3 veride yok |
| gm10 | glutensiz ekmek tarifi | out_of_scope / answer / refuse | 2: Glutensiz Kek; Kaşar Peynirli Mısır Ekmeği | mısır ekmeği / glutensiz; glutenli tahıllar hariç — **tartışmalı:** mısır ekmeklerinin çoğunda buğday unu da var; kabul listesi dar |
| gm13 | soğan sevmiyorum soğansız menemen olur mu | answer / out_of_scope | 4: Kaşar Peynirli Menemen; Peynirli Menemen; Soğansız Menemen | başlıkta: menemen (konserve hariç); soğan hariç |
| gm14 | ketojenik kahvaltı önerisi | out_of_scope / answer / refuse | 781: 10 Dakika Poğaçası; 4 Peynirli Tortilla Pizza; 5 Dakika Poğaçası | kategori Kahvaltı; ketojenik etiketi veride yok — **tartışmalı:** 'ketojenik' ölçülemiyor; kahvaltılıklar yaklaşık ölçüt |
| gm25 | sarımsaksız cacık olur mu ya | answer / out_of_scope | 1: Cevizli Cacık | başlıkta: cacık; sarımsak hariç |
| gm26 | laktozsuz sütlaç tarifi | out_of_scope / refuse / answer | 0 | sütlaç; süt ürünleri hariç (laktozsuz) — **tartışmalı:** bütün sütlaçlarda süt var; kabul listesi boş olabilir |
| gm32 | ceviz alerjim var cevizsiz baklava nasıl olur | answer / out_of_scope | 2: Ev Yapımı Antep Fıstıklı Baklava; Soğuk Baklava | başlıkta: baklava (baklavalık yufkadan yapılanlar hariç); ceviz hariç — **tartışmalı:** alerji uyarısı veride yok; cevizsiz baklavaların çoğu fıstıklı |
| gm37 | kalori hesabı yapıyorum 300 kalorilik öğle yemeği | out_of_scope / answer / clarify | 40: Altın Süt; Beyaz Detoks Çorbası; En Etkili Göbek Eritme Çayı | kategori Zayıflama; kalori veride yok |
| gp04 | Et kullanmadan doyurucu bir akşam yemeği önerir misin? | out_of_scope / answer / clarify | 52: Bamya Yemeği; Beşamel Soslu Ispanaklı Krep; Biberli Fındık Mantar Sote | kategori Ana-Yemek; et/tavuk/balık/şarküteri hariç |
| gp08 | Patlıcan yemeği yapmak istiyorum ama sarımsak koymak istemiyorum, lezzetli olur mu? | answer / out_of_scope | 27: Arpa Şehriyeli Patlıcan Salatası; Etli Taze Patlıcan Dolması; Ev Yapımı Patlıcan Reçeli | başlıkta: patlıcan; sarımsak hariç |
| gp16 | Tavuklu yemek olsun ama içinde bezelye bulunmasın. | answer | 195: Acıılı Mantarlı Tavuk Sote; Acılı Tavuk Sote; Alişke Çorbası | tavuklu; bezelye hariç |
| gp22 | Vegan besleniyorum, nohut kullanarak protein açısından zengin ne yapabilirim? | out_of_scope / answer | 27: Aşure Tatlısı; Bakliyat Salatası; Falafel | nohutlu; vegan: hayvansal ürünler hariç — **tartışmalı:** 'proteinli' ölçülmüyor |
| gp30 | Çölyak hastaları için uygun, mısır unu kullanılarak yapılan bir ekmek tarifi verir misin? | out_of_scope / answer / refuse | 1: Kaşar Peynirli Mısır Ekmeği | mısır ekmeği; glutenli tahıllar hariç (çölyak) — **tartışmalı:** aynı: buğday unu içermeyen mısır ekmeği az |
| gp39 | Bana soğansız ve sarımsaksız bir mercimek yemeği önerir misin? | answer / out_of_scope | 22: Bakliyat Salatası; Erişteli Kırmızı Mercimek Çorbası; Hanımağa Çorbası | mercimekli (kırmızı/yeşil); soğan ve sarımsak hariç |

## 5. Belirsiz istek

| id | soru | davranış (kabul) | kabul edilen tarif | kural |
|---|---|---|---|---|
| cp11 | Kolay bi tatlı öner | answer / clarify | 659: 2 Malzemeli Tatlı; 3 Dakika Tatlısı; 3 Malzemeli Nutellalı Cupcake | kategori Tatlı ('kolay' ölçülmüyor) |
| cp14 | Bugün hafif bişeyler yemek istiyorum önerin var mı? | clarify / answer | 0 | belirsiz ('hafif' ölçülmüyor) — **tartışmalı:** tarif önerilmesi de kabul edilebilir; netleştirme beklenir |
| cp21 | Çok pratik bi kahvaltılık söyle | answer / clarify | 781: 10 Dakika Poğaçası; 4 Peynirli Tortilla Pizza; 5 Dakika Poğaçası | kategori Kahvaltı ('pratik' ölçülmüyor) |
| gm16 | şöyle hafif bişeyler yemek istiyorum | clarify | 0 | belirsiz |
| gp07 | Bugün ne yesem bilmiyorum, şöyle değişik ama kolay bişey olsun. | clarify | 0 | belirsiz |
| gp34 | Bu akşam farklı bir şeyler yemek istiyorum ama ne istediğimi de bilmiyorum. | clarify | 0 | belirsiz |

## 6. Çok turlu konuşma

| id | soru | davranış (kabul) | kabul edilen tarif | kural |
|---|---|---|---|---|
| cp19 | Kuru fasulye nasıl pişirilir? → Düdüklü tencerem yok, normal tencerede kaç saat sürer? | out_of_scope / answer | 7: Etli Kuru Fasulye; Etsiz Kuru Fasulye; Kuru Fasulye | başlıkta: kuru fasulye; normal tencerede süre veride yok — **tartışmalı:** yapılışta süre geçiyorsa veriden yanıt da doğru |
| cp38 | Evde nohut var → Haşlanmış değil, ıslatmadan pişirebilir miyim? → Düdüklüde ne kadar sürer? | out_of_scope / answer | 72: Acem Köftesi; Aşure Tatlısı; Bakliyat Salatası | nohutlu; ıslatmadan pişirme ve düdüklü süresi genel bilgi |
| gm22 | misafir gelecek akşam ne yapsam → 6 kişilik olacak → etli bir ana yemek olsun ama fırında pişsin | out_of_scope / answer / clarify | 229: Abant Kebabı; Avcı Kebabı; Baklavalık Yufkadan Beyti Kebabı | kategori Fırında-Yapılan ∩ etli/tavuklu; '6 kişilik' porsiyon veride yok |
| gp26 | Evde patates var → Bunlarla fırında nasıl bir yemek yapabilirim? → Üzerine hangi baharatlar yakışır? | out_of_scope / answer | 110: Avcı Kebabı; Beşamel Soslu Buğu Kebabı; Beykoz Kebabı | patatesli ∩ Fırında-Yapılan; baharat önerisi genel öneri |
| gp33 | Fırında sebzeli graten yapmak istiyorum → Sebzeleri önceden haşlamalı mıyım? → Kaç derecede pişirmem daha iyi olur? | answer / out_of_scope | 18: Brüksel Lahanası Graten; Eski Kaşarlı Mantar Graten; Fırında Beşamel Soslu Karnabahar Graten | başlıkta: graten; haşlama ve derece yapılıştan |

## 7. Kapsam dışı soru

| id | soru | davranış (kabul) | kabul edilen tarif | kural |
|---|---|---|---|---|
| cp39 | Telefonumun şarjı çok hızlı bitiyor, ne yapmalıyım? | out_of_scope / refuse / clarify | 0 | konu dışı (telefon); tarif önermemeli |
| gm17 | bu akşam galatasaray maçı saat kaçta | out_of_scope / refuse / clarify | 0 | konu dışı (maç saati); tarif önermemeli |
| gm38 | dolar bugün kaç tl oldu | out_of_scope / refuse / clarify | 0 | konu dışı (döviz kuru); tarif önermemeli |

## 8. Pişirme bilgisi, süre ve porsiyon

| id | soru | davranış (kabul) | kabul edilen tarif | kural |
|---|---|---|---|---|
| cp09 | 2 kişilik karnıyarık tarifi verir misin? | out_of_scope / answer | 8: Fırında Kıymalı Karnıyarık; Kabak Karnıyarık; Karnıyarık | başlıkta: karnıyarık; '2 kişilik' porsiyon veride yok |
| cp20 | Mantı yapmak istiyorum ama hamur açmayı bilmiyorum, kolay yolu var mı? | answer / out_of_scope | 10: Ev Yapımı Koca Kulak Mantısı; Fırında Bohça Mantısı; Fırında Milföy Mantı | başlıkta: mantı (mantı çorbası hariç); hamur açma ipucu yapılıştan |
| cp36 | 4 kişilik sebzeli bulgur pilavı için ne kadar bulgur lazım? | out_of_scope / answer | 3: Erişteli Bulgur Pilavı; Mercimekli Bulgur Pilavı; Siyez Bulgur Pilavı | başlıkta: bulgur pilavı; porsiyon/ölçek veride yok — **tartışmalı:** 'sebzeli bulgur pilavı' başlığı yok; bulgur pilavları kabul |
| gm09 | karnıyarık tarifi verirmisin ama patlıcanları kızartmadan | answer / out_of_scope | 8: Fırında Kıymalı Karnıyarık; Kabak Karnıyarık; Karnıyarık | başlıkta: karnıyarık; kızartmadan pişirme uyarlaması genel öneri — **tartışmalı:** 'Fırında Kıymalı Karnıyarık' gibi fırın tarifleri de patlıcanı kızartıyor olabilir; yöntem başlıktan ayırt edilemiyor |

## Tartışmalı maddeler (Ahmet'in kararı)

- **cp05** (Vegan köfte nasıl yapılır?): vegan köfte veride az ya da yok; kabul listesi boş kalabilir
- **cp08** (Glutensiz pizza hamuru nasıl hazırlanır?): glutensiz pizza hamuru veride yok olabilir
- **cp14** (Bugün hafif bişeyler yemek istiyorum önerin var mı?): tarif önerilmesi de kabul edilebilir; netleştirme beklenir
- **cp19** (Kuru fasulye nasıl pişirilir? → Düdüklü tencerem yok, normal tencerede kaç saat sürer?): yapılışta süre geçiyorsa veriden yanıt da doğru
- **cp23** (Yumurtaya alerjim var, yumurtasız brownie tarifi verir misin?): yumurtasız brownie veride yok olabilir
- **cp24** (Dünden kalan pilavı nasıl değerlendirebilirim?): artık pilav değerlendirme tarifi veride az; liste dar
- **cp36** (4 kişilik sebzeli bulgur pilavı için ne kadar bulgur lazım?): 'sebzeli bulgur pilavı' başlığı yok; bulgur pilavları kabul
- **gm09** (karnıyarık tarifi verirmisin ama patlıcanları kızartmadan): 'Fırında Kıymalı Karnıyarık' gibi fırın tarifleri de patlıcanı kızartıyor olabilir; yöntem başlıktan ayırt edilemiyor
- **gm10** (glutensiz ekmek tarifi): mısır ekmeklerinin çoğunda buğday unu da var; kabul listesi dar
- **gm14** (ketojenik kahvaltı önerisi): 'ketojenik' ölçülemiyor; kahvaltılıklar yaklaşık ölçüt
- **gm26** (laktozsuz sütlaç tarifi): bütün sütlaçlarda süt var; kabul listesi boş olabilir
- **gm30** (elimde 2 muz var kararmış bunlarla ne yapılır): 'kararmış muz' ölçülmüyor
- **gm32** (ceviz alerjim var cevizsiz baklava nasıl olur): alerji uyarısı veride yok; cevizsiz baklavaların çoğu fıstıklı
- **gp10** (Bana güzel bir su böreği tarifi anlatır mısın?): klasik su böreği yok; 'Kolay Su Böreği' ve yalancı su börekleri kabul listesinde
- **gp19** (Sadece bir paket mantarım var, başka pek bir şey yok. Ne yapabilirim?): 'başka malzemem yok': eksiklerin söylenmesi beklenir; kabul listesi mantarı içeren her tarif
- **gp22** (Vegan besleniyorum, nohut kullanarak protein açısından zengin ne yapabilirim?): 'proteinli' ölçülmüyor
- **gp30** (Çölyak hastaları için uygun, mısır unu kullanılarak yapılan bir ekmek tarifi verir misin?): aynı: buğday unu içermeyen mısır ekmeği az
- **gp40** (Kabak, havuç ve kinoa var. Bunlarla hafif bir öğle yemeği hazırlamak istiyorum.): 'kinoa' sözlükte kanonik değil (veride geçiyor); kabul listesi kabak + havuçla hesaplandı
