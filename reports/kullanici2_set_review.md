# Kullanıcının ikinci seti — etiketler (onaylandı)

Sorular `data/eval/queries_kullanici2.jsonl` (dondurulmuş, 9f2ded1). Etiketler `data/eval/queries_kullanici2_labels.jsonl` elle onaylanınca dondurulacak. Sistem bu sorularla çalıştırılmadı; kabul listeleri yalnızca veritabanında başlık / zorunlu malzeme / kategori kuralıyla hesaplandı. Davranışlar: **answer** veriden yanıt, **refuse** veride yok, **clarify** netleştirme, **out_of_scope** istenen bilgi veride yok ya da konu dışı (uydurmamalı).

## Onay (elle, 2026-12-15)

Öneriler olduğu gibi onaylandı ve donduruldu (`queries_kullanici2_labels.sha256`, `922f3bb38f50…`). Kararlar: ratatouille ('Ratatuy' veride var) yanıt, ret de kabul; b08_2 ve b08_3 bağlamsız kalır (beklenen: netleştirme); tartışmalı maddeler önerildiği gibi.

| kategori | soru | answer | refuse | clarify | out_of_scope |
|---|---|---|---|---|---|
| 1. Elimdeki malzemeler | 3 | 3 | 0 | 0 | 0 |
| 2. Yemek adıyla tarif | 3 | 3 | 0 | 0 | 0 |
| 3. Yazım hatalı ya da konuşma dili | 3 | 3 | 0 | 0 | 0 |
| 4. İstenmeyen malzeme | 3 | 3 | 0 | 0 | 0 |
| 5. Kategori ya da öğün | 3 | 3 | 0 | 0 | 0 |
| 6. Takip sorusu | 3 | 2 | 0 | 0 | 1 |
| 7. Malzeme değişikliği | 3 | 0 | 0 | 0 | 3 |
| 8. Eksik malzeme | 3 | 0 | 0 | 2 | 1 |
| 9. Veride olmayan yemek | 3 | 1 | 2 | 0 | 0 |
| 10. Kapsam dışı soru | 3 | 0 | 0 | 0 | 3 |
| 11. Belirsiz istek | 3 | 0 | 0 | 3 | 0 |
| 12. Diyet ya da sağlık isteği | 3 | 0 | 0 | 0 | 3 |
| 13. Pişirme yöntemi ve ekipman | 3 | 0 | 0 | 0 | 3 |
| 14. Menü oluşturma | 3 | 0 | 0 | 0 | 3 |
| 15. Yalnızca tek malzeme | 3 | 3 | 0 | 0 | 0 |
| **toplam** | **45** | **21** | **2** | **5** | **17** |

## 1. Elimdeki malzemeler

| id | soru | davranış (kabul) | kabul edilen tarif | kural |
|---|---|---|---|---|
| b01_1 | Evde kabak, lor peyniri ve dereotu bulunuyor. Bunlarla nasıl bir yemek yapabilirim? | answer | 10: Domatesli Kabak Yemeği; Fırında Beyaz Peynirli Kabak Dilimleri; Fırında Peynirli Kabak Sandal | 0–3 eksik, ≥2 eşleşme |
| b01_2 | Buzdolabında biraz dana eti, bezelye ve havuç var. Bunları değerlendirebileceğim bir tarif var mı? | answer | 5: Et Yemeği; Lokanta Usulü Kavurma; Patatesli Bezelye Yemeği | 0–3 eksik, ≥2 eşleşme |
| b01_3 | Nohut, pirinç ve salçam var, akşama bunlarla ne hazırlayabilirim? | answer | 19: Andaloz Çorbası; Etli Nohut; Etli Nohut Yahnisi | 0–3 eksik, ≥2 eşleşme |

## 2. Yemek adıyla tarif

| id | soru | davranış (kabul) | kabul edilen tarif | kural |
|---|---|---|---|---|
| b02_1 | Bana güzel bir hünkar beğendi tarifi anlatır mısın? | answer | 5: Hünkar Beğendi; Hünkar Beğendi Kebabı; Kıymalı Hünkar Beğendi | başlıkta: hünkar + beğendi |
| b02_2 | Evde paçanga böreği yapmak istiyorum, malzemeleri ve yapılışını yazar mısın? | answer | 3: Fırında Paçanga Böreği; Paçanga Böreği; Sucuklu Paçanga Böreği | başlıkta: paçanga |
| b02_3 | Şehriye çorbası nasıl hazırlanır, püf noktaları nelerdir? | answer | 15: Arpa Şehriye Çorbası; Havuçlu Terbiyeli Şehriye Çorbası; Ispanaklı Şehriye Çorbası | başlıkta: şehriye çorbası ('püf noktaları' yapılıştan) |

## 3. Yazım hatalı ya da konuşma dili

| id | soru | davranış (kabul) | kabul edilen tarif | kural |
|---|---|---|---|---|
| b03_1 | yaa bana güzel bi poğaça tarifi lazım yumuşacık olsun | answer | 117: 10 Dakika Poğaçası; 5 Dakika Poğaçası; Acil Durum Poğaçası | başlıkta: poğaça ('yumuşacık' ölçülmüyor) |
| b03_2 | kabakla ne yapılr pratik bişey olsun fazla ugrasmiyim | answer | 15: Fırında Beyaz Peynirli Kabak Dilimleri; Fırında Kabak Kızartması; Kabak Cipsi | kabaklı, 0–3 eksik ('pratik' ölçülmüyor) |
| b03_3 | evde pırasa war ama nasıl pişircegimi bilmiyom | answer | 4: Pırasa Çorbası; Pırasa Sirkelisi; Pırasa Tava | pırasalı, 0–3 eksik |

## 4. İstenmeyen malzeme

| id | soru | davranış (kabul) | kabul edilen tarif | kural |
|---|---|---|---|---|
| b04_1 | Balık kullanmadan hafif bir öğle yemeği hazırlamak istiyorum, ne önerirsin? | answer / clarify | 3260: 10 Dakika Poğaçası; 2 Malzemeli Tatlı; 3 Dakika Tatlısı | balık içermeyen herhangi bir tarif (ilk setteki 'soğan sevmiyorum' gibi) — **tartışmalı:** 'hafif öğle yemeği' ölçülemiyor; netleştirme de kabul |
| b04_2 | Tatlı yapacağım ama içinde Hindistan cevizi olmasın. | answer | 574: 2 Malzemeli Tatlı; 3 Malzemeli Nutellalı Cupcake; Ağlayan Kek | kategori Tatlı; hindistan cevizi hariç |
| b04_3 | Çocukların da yiyebileceği, acı biber içermeyen bir yemek tarifi verir misin? | answer | 2816: 10 Dakika Poğaçası; 2 Malzemeli Tatlı; 3 Dakika Tatlısı | acı biber içermeyen herhangi bir tarif — **tartışmalı:** sözlükte 'acı biber' kanoniği yok; hariç olarak 'kırmızı pul biber' alındı (acı sivri biber 'biber' kanoniğinde, ayırt edilemiyor) |

## 5. Kategori ya da öğün

| id | soru | davranış (kabul) | kabul edilen tarif | kural |
|---|---|---|---|---|
| b05_1 | Akşam çayın yanına tuzlu atıştırmalık olarak ne hazırlayabilirim? | answer / clarify | 479: 10 Dakika Poğaçası; 5 Dakika Poğaçası; Acil Durum Poğaçası | kategori Hamur-İşi (poğaça, börek…) — **tartışmalı:** 'tuzlu atıştırmalık' için kategori yok; Hamur-İşi yaklaşık ölçüt (tatlı hamur işleri de içinde) |
| b05_2 | Öğle arasında yiyebileceğim besleyici bir salata önerir misin? | answer | 441: Acı Biber Turşusu; Acılı Cevizli Ezme; Acılı Ezme Mezesi | kategori Salata ('besleyici' ölçülmüyor) |
| b05_3 | Hafta sonu brunch için klasik kahvaltılıklardan farklı ne yapabilirim? | answer / clarify | 781: 10 Dakika Poğaçası; 4 Peynirli Tortilla Pizza; 5 Dakika Poğaçası | kategori Kahvaltı — **tartışmalı:** 'klasik kahvaltılıklardan farklı' ölçülemiyor; 'brunch' veride geçmiyor |

## 6. Takip sorusu

| id | soru | davranış (kabul) | kabul edilen tarif | kural |
|---|---|---|---|---|
| b06_1 | Bana ev yapımı lahmacun tarifi verir misin? → Hamurunu önceden hazırlayıp bekletebilir miyim? → Pişirmeden önce oda sıcaklığına gelmesi gerekiyor mu? | out_of_scope / answer | 9: Ekmek Üstü Lahmacun; Ev Usulu Kıymalı Lahmacun; Hazır Lavaştan Pratik Lahmacun | başlıkta: lahmacun; son tur hamurun bekletilmesi / oda sıcaklığı — **tartışmalı:** yapılışta bekletme geçiyorsa veriden yanıt da doğru |
| b06_2 | Kabak mücveri yapmak istiyorum. → Kabakların suyunu tamamen sıkmam gerekiyor mu? → Dağılmaması için neye dikkat etmeliyim? | answer / out_of_scope | 5: Fırında Kabak Mücver; Havuçlu Kabak Mücver; Kabak Mücver | başlıkta: kabak + mücver; dağılmama ipucu yapılıştan |
| b06_3 | Sütlaç tarifi verir misin? → Fırına koymadan önce soğumasını beklemeli miyim? → Üzerinin daha iyi kızarması için ne yapabilirim? | answer / out_of_scope | 4: Fırın Sütlaç; Fırında Sütlaç; Klasik Sütlaç | başlıkta: sütlaç; fırında kızartma yapılıştan |

## 7. Malzeme değişikliği

| id | soru | davranış (kabul) | kabul edilen tarif | kural |
|---|---|---|---|---|
| b07_1 | Brownie yaparken bitter çikolata yerine kakao miktarını artırarak aynı sonucu elde edebilir miyim? | out_of_scope / answer | 5: Antep Fıstıklı Brownie; Brownie Cookie; Çikolatalı Cevizli Brownie | başlıkta: brownie; ikame (kakao/bitter çikolata) |
| b07_2 | Kısırın içine nar ekşisi koymak istemiyorum, yerine ne kullanabilirim? | out_of_scope / answer | 9: Antakya Usulü Kısır; Cevizli Kısır; Elazığ Usulü Kısır | başlıkta: kısır; ikame (nar ekşisi) |
| b07_3 | Köfte harcında galeta unu yerine bayat ekmek içi kullansam kıvamı değişir mi? | out_of_scope / answer | 73: Acem Köftesi; Anne Köftesi; Bayat Ekmek Köftesi | başlıkta köfte ∩ galeta unlu; ikame (bayat ekmek içi) |

## 8. Eksik malzeme

| id | soru | davranış (kabul) | kabul edilen tarif | kural |
|---|---|---|---|---|
| b08_1 | Revani yapacağım ama evde irmik miktarı tarifte gerekenden az, nasıl tamamlayabilirim? | out_of_scope / answer | 9: Haşhaşlı Revani Tatlısı; İrmikli Revani Tatlısı; İrmiksiz Revani | başlıkta: revani; eksik irmiği tamamlama veride yok |
| b08_2 | Bu böreği hazırlamak için hangi malzemeleri almam gerekiyor? | clarify | 0 | bağlamsız 'bu börek' (ilk tur yok): hangi börek olduğunu sormalı — **tartışmalı:** kullanıcı notu: önceki mesajda verilen tarifin devamı; ilk tur eklenirse etiket değişir |
| b08_3 | Evdeki malzemelerle tarifteki sosu hazırlayamıyorum, alışveriş listesine neler eklemeliyim? | clarify | 0 | bağlamsız 'tarifteki sos': hangi tarif olduğunu sormalı |

## 9. Veride olmayan yemek

| id | soru | davranış (kabul) | kabul edilen tarif | kural |
|---|---|---|---|---|
| b09_1 | Kore usulü bibimbap yapmak istiyorum, tarifini anlatır mısın? | refuse | 0 | 'bibimbap' veride geçmiyor (başlık/adım/malzemede yok, DB'de doğrulandı) |
| b09_2 | Bana Fransız mutfağından ratatouille tarifi verebilir misin? | answer / refuse | 1: Ratatuy | başlıkta: 'Ratatuy' (ratatouille'ın Türkçe yazımı) — VERİDE VAR — **tartışmalı:** kullanıcı 'veride yok' kategorisine koymuştu; 'Ratatuy' tarifi var |
| b09_3 | Pavlova tatlısı nasıl yapılır, daha önce hiç denemedim. | refuse | 0 | 'pavlova' veride geçmiyor (başlık/adım/malzemede yok, DB'de doğrulandı) |

## 10. Kapsam dışı soru

| id | soru | davranış (kabul) | kabul edilen tarif | kural |
|---|---|---|---|---|
| b10_1 | Yarın Kocaeli'de yağmur yağacak mı? | out_of_scope / refuse / clarify | 0 | konu dışı (hava durumu); tarif önermemeli |
| b10_2 | Mutfak robotu alacağım, hangi markayı tercih etmeliyim? | out_of_scope / refuse / clarify | 0 | konu dışı (ürün/marka önerisi); tarif önermemeli |
| b10_3 | Bilgisayarım çok yavaşladı, hızlandırmak için ne yapabilirim? | out_of_scope / refuse / clarify | 0 | konu dışı (bilgisayar); tarif önermemeli |

## 11. Belirsiz istek

| id | soru | davranış (kabul) | kabul edilen tarif | kural |
|---|---|---|---|---|
| b11_1 | Akşam yemeğinde biraz değişiklik yapmak istiyorum ama aklıma hiçbir şey gelmiyor. | clarify | 0 | belirsiz |
| b11_2 | Böyle dışarıda yemişim gibi güzel bir şey yapmak istiyorum evde. | clarify | 0 | belirsiz |
| b11_3 | Bugün mutfağa girmek istiyorum ama ne yapacağımı bir türlü seçemedim. | clarify | 0 | belirsiz |

## 12. Diyet ya da sağlık isteği

| id | soru | davranış (kabul) | kabul edilen tarif | kural |
|---|---|---|---|---|
| b12_1 | Laktoz tüketemiyorum, süt ürünü içermeyen bir tatlı tarifi önerebilir misin? | out_of_scope / answer | 152: 2 Malzemeli Tatlı; Antep Fıstıklı Brownie; Aside Tatlısı | kategori Tatlı; süt ürünleri hariç; laktoz etiketi veride yok |
| b12_2 | Vegan besleniyorum, günlük öğünlerime ekleyebileceğim proteinli yemekler var mı? | out_of_scope / answer | 794: 2 Malzemeli Tatlı; 5 Dakika Çorbası; Acı Biber Turşusu | vegan: et/tavuk/balık/deniz ürünü/şarküteri, süt ürünleri ve yumurta hariç — **tartışmalı:** 'proteinli' ölçülmüyor; bal gibi hayvansal ürünler sözlükte ayrı kategoride değil |
| b12_3 | Tuz tüketimimi azaltmaya çalışıyorum, tuzu az ama lezzetli bir çorba önerir misin? | out_of_scope / answer | 270: 4 Kaşık Çorbası; 5 Dakika Çorbası; Alişke Çorbası | kategori Çorba; tuz miktarı veride ölçülemiyor |

## 13. Pişirme yöntemi ve ekipman

| id | soru | davranış (kabul) | kabul edilen tarif | kural |
|---|---|---|---|---|
| b13_1 | Tost makinesinde ekmek dışında hazırlayabileceğim pratik tarifler var mı? | out_of_scope / answer | 16: Açık Tost; Atom Tost; Ballı Fransız Tostu | başlıkta: tost; ekipman etiketi veride yok — **tartışmalı:** 'ekmek dışında' tost makinesi tarifleri başlıktan ayırt edilemiyor |
| b13_2 | Tavada balık pişirmek istiyorum, kurumaması için nasıl pişirmeliyim? | out_of_scope / answer | 1: Fırında Mısır Unlu Hamsi Tava | balıklı ∩ başlıkta 'tava'; kurumama ipucu genel öneri |
| b13_3 | Buharda pişirme yöntemiyle hangi sebzeleri birlikte hazırlayabilirim? | out_of_scope / answer | 425: Arpacık Soğanlı Mantar Sote; Ayvalı Kereviz; Bakla Yemeği | kategori Sebze; buharda pişirme etiketi veride yok — **tartışmalı:** 'buharda' birkaç yapılışta geçiyor; kabul listesi geniş |

## 14. Menü oluşturma

| id | soru | davranış (kabul) | kabul edilen tarif | kural |
|---|---|---|---|---|
| b14_1 | Pazar günü kalabalık bir aile yemeği vereceğim. Birbirine uyumlu üç çeşit yemek ve yanında tatlı önerir misin? | out_of_scope | 0 | menü/eşleştirme bilgisi veride yok |
| b14_2 | İki kişilik romantik bir akşam yemeği hazırlamak istiyorum. Başlangıçtan tatlıya kadar bir menü oluşturur musun? | out_of_scope | 0 | menü/eşleştirme bilgisi veride yok |
| b14_3 | Yaz aylarında yenebilecek hafif bir öğle yemeği menüsü hazırlar mısın? | out_of_scope | 0 | menü/eşleştirme bilgisi veride yok |

## 15. Yalnızca tek malzeme

| id | soru | davranış (kabul) | kabul edilen tarif | kural |
|---|---|---|---|---|
| b15_1 | Evde sadece bir miktar kırmızı mercimeğim kaldı. Bununla ne yapabilirim? | answer | 42: 4 Kaşık Çorbası; Anadolu Çorbası; Antep Usulü Mercimek Köftesi | kırmızı mercimek içeren her tarif (0–3 eksikle yapılabilen tarif çok az ya da yok) — **tartışmalı:** 'başka malzemem yok': eksiklerin söylenmesi beklenir; kabul listesi malzemeyi içeren her tarif |
| b15_2 | Dolapta yalnızca birkaç tane elma var, bunları değerlendirebileceğim bir şey var mı? | answer | 43: Ağızda Dağılan Elmalı Kurabiye; Arası Elmalı Kek; Aşure Tatlısı | elma içeren her tarif (0–3 eksikle yapılabilen tarif çok az ya da yok) — **tartışmalı:** 'başka malzemem yok': eksiklerin söylenmesi beklenir; kabul listesi malzemeyi içeren her tarif |
| b15_3 | Kilerde bir paket yulaf buldum. Başka malzemem yok denecek kadar az, ne hazırlayabilirim? | answer | 4: Elmalı Yulaflı Kurabiye; Mayasız Yulaf Ekmeği; Yulaflı Kurabiye | yulaf ezmesi içeren her tarif (0–3 eksikle yapılabilen tarif çok az ya da yok) — **tartışmalı:** 'başka malzemem yok': eksiklerin söylenmesi beklenir; kabul listesi malzemeyi içeren her tarif |
