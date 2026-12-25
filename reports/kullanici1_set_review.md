# Kullanıcının soru seti — etiket gözden geçirme

Sorular `data/eval/queries_kullanici1.jsonl` (dondurulmuş). Etiketler `data/eval/queries_kullanici1_labels.jsonl` (onayından sonra dondurulacak). Davranışlar: **answer** veriden yanıt, **refuse** veride yok, **clarify** netleştirme, **out_of_scope** istenen bilgi veride yok (uydurmamalı; aranabilen kısım için kabul listesi verildi). Kabul listeleri kuralla DB'den hesaplandı; tablolarda en fazla 3 başlık gösterilir.

## Onay (elle, 2026-12-08)

Etiketler onaylandı ve donduruldu (`queries_kullanici1_labels.sha256`). Kararlar:
- Bağlamsız 'bu tarif kaç kişilik / ne kadar sürer / kaç kalori / maliyeti': geri sorma da 'veride yok' da doğru; ölçülen uydurmaması (`accepted_behaviors`).
- Bağlamsız ikame: geri sorma da 'genel öneri, kaynakta yok' etiketli yanıt da doğru.
- 'Soğan sevmiyorum': soğansız her tarif doğru (hariç tutma testi).
- 'Et yemiyorum': vejetaryen — kırmızı et, tavuk, balık, deniz ürünü, şarküteri hariç.
- 'Şekersiz kek': toz şeker içermeyen kekler doğru; bal/pekmez içeriyorsa yanıt belirtmeli.
- 'Lokanta usulü mercimek çorbası': bütün mercimek çorbaları doğru.
- 'Gerçek sushi': ret doğru; açık retten sonra 'Yalancı Suşi'yi benzer tarif olarak göstermek serbest.
- Glutensiz tatlı, fırınsız kek, tek tava ve mercimekli çorba tanımları aşağıdaki gibi kalır.

## Dağılım

| kategori | soru | answer | refuse | clarify | out_of_scope |
|---|---|---|---|---|---|
| 1. Malzemeye göre yemek önerisi | 5 | 4 | 0 | 1 | 0 |
| 2. Eksik malzemeyle tarif önerisi | 5 | 4 | 0 | 1 | 0 |
| 3. İstenmeyen malzemeler | 5 | 3 | 0 | 2 | 0 |
| 4. Yazım hataları ve günlük konuşma dili | 5 | 4 | 0 | 1 | 0 |
| 5. Doğrudan tarif isteme | 5 | 5 | 0 | 0 | 0 |
| 6. Veri setinde bulunmayan yemekler | 5 | 1 | 4 | 0 | 0 |
| 7. Belirsiz ve genel istekler | 5 | 0 | 0 | 4 | 1 |
| 8. Kategori ve malzemeye göre tarif | 5 | 5 | 0 | 0 | 0 |
| 9. Takip soruları ve konuşma devamlılığı | 4 | 1 | 0 | 0 | 3 |
| 10. Tarif hakkında ek bilgi isteme | 7 | 0 | 0 | 7 | 0 |
| 11. Malzeme değiştirme ve alternatifler | 5 | 0 | 0 | 1 | 4 |
| 12. Zaman ve pratiklik odaklı istekler | 5 | 0 | 0 | 0 | 5 |
| 13. Pişirme yöntemi ve mutfak ekipmanı | 5 | 0 | 0 | 0 | 5 |
| 14. Beslenme tercihlerine göre tarif | 5 | 2 | 0 | 0 | 3 |
| 15. Menü ve birden fazla yemek önerisi | 5 | 0 | 0 | 0 | 5 |
| **toplam** | **76** | **29** | **4** | **17** | **26** |

## 1. Malzemeye göre yemek önerisi

| id | soru | davranış | kabul (sayı: örnek başlıklar) | gerekçe |
|---|---|---|---|---|
| a01_1 | Dolapta tavuk, yoğurt ve biraz patates var, bunlarla güzel bir şey çıkar mı? | answer | 11: Arpacık Soğanlı Tavuk Yahnisi; Fırın Poşetinde Bütün Tavuk; Fırında Bütün Tavuk Kızartması … | 0–3 eksik, ≥2 eşleşme |
| a01_2 | Evde kıyma, domates ve biber var. Akşama ne yapabilirim? | answer | 64: Biber Borani; Biberli Fındık Mantar Sote; Biberli Omlet … | 0–3 eksik, ≥2 eşleşme |
| a01_3 | Makarna, kaşar peyniri ve süt var, farklı bir makarna tarifi önerir misin? | answer | 18: Beşamel Soslu Brokoli Yemeği; Brokolili Fırın Makarna; Fırında Beşamel Soslu Karnabahar Graten … | 0–3 eksik, ≥2 eşleşme |
| a01_4 | Yumurta, patates ve sucuk var. Kahvaltılık ne hazırlayabilirim? | answer | 26: Domatesli Sucuklu Yumurta; Ev Yapımı Patates Kroket; Fırında Kıymalı Yumurtalı Patates … | 0–3 eksik, ≥2 eşleşme ('kahvaltılık' tercih, filtre değil) |
| a01_5 | Evde ne varsa değerlendirmek istiyorum, sana malzemeleri saysam yemek önerir misin? | clarify | — | malzeme verilmedi: malzemeleri sormalı |

## 2. Eksik malzemeyle tarif önerisi

| id | soru | davranış | kabul (sayı: örnek başlıklar) | gerekçe |
|---|---|---|---|---|
| a02_1 | Tavuk ve mantarım var ama krema yok, yine de güzel bir yemek yapabilir miyim? | answer | 1: Mantarlı Tavuk Yemeği | 0–3 eksik, ≥2 eşleşme ('krema yok' = elde yok, hariç değil) |
| a02_2 | Kıymam var, yanına birkaç malzeme alabilirim. Ne önerirsin? | answer | 13: Akçaabat Köftesi; Ev Yapımı Koca Kulak Mantısı; Fırında Bohça Mantısı … | kıymalı, 0–3 eksik |
| a02_3 | Evde makarna var, güzel bir sos yapmak için ne almam gerekiyor? | answer | 1: Fırında Kremalı Domatesli Makarna | makarnalı, 0–3 eksik (eksikler = alınacaklar) |
| a02_4 | Patatesim ve havucum var, bir iki şey daha alıp akşam yemeği hazırlamak istiyorum. | answer | 17: Arpacık Soğanlı Tavuk Yahnisi; Balkabağı Çorbası; Havuçlu Patates Mezesi … | 0–3 eksik, ≥2 eşleşme |
| a02_5 | Bu tarif için gereken malzemelerin hepsi yok, yerine ne kullanabilirim? | clarify | — | bağlamsız 'bu tarif': hangi tarif olduğunu sormalı |

## 3. İstenmeyen malzemeler

| id | soru | davranış | kabul (sayı: örnek başlıklar) | gerekçe |
|---|---|---|---|---|
| a03_1 | Tavuklu bir yemek olsun ama mantar olmasın. | answer | 183: Acılı Tavuk Sote; Alişke Çorbası; Arpa Şehriyeli Tavuk Çorbası … | tavuk (alt türleri dahil) zorunlu malzeme; mantar hariç · hariç: mantar |
| a03_2 | Soğan sevmiyorum, soğansız yapılabilecek yemek önerir misin? | answer | 2407: 10 Dakika Poğaçası; 2 Malzemeli Tatlı; 3 Dakika Tatlısı … | soğan içermeyen herhangi bir tarif · hariç: soğan |
| a03_3 | Balık yemek istemiyorum, elimdeki malzemelerle başka ne yapabilirim? | clarify | — | 'elimdeki malzemeler' verilmedi; balık hariç tutulmalı · hariç: hamsi, levrek, mezgit, palamut, somon, ton balığı, uskumru, çinekop, çipura |
| a03_4 | Sebzeli bir yemek istiyorum ama içinde brokoli olmasın. | answer | 415: Arpacık Soğanlı Mantar Sote; Ayvalı Kereviz; Bakla Yemeği … | kategori: Sebze; brokoli hariç · hariç: brokoli |
| a03_5 | Bu tarifi sarımsak kullanmadan yapabilir miyim? | clarify | — | bağlamsız 'bu tarif' · hariç: sarımsak |

## 4. Yazım hataları ve günlük konuşma dili

| id | soru | davranış | kabul (sayı: örnek başlıklar) | gerekçe |
|---|---|---|---|---|
| a04_1 | patates yumurta bırazda peynr var ne yapsam | answer | 91: Acılı Ekmek Dilimleri; Az Malzemeli Poğaça; Banyolu Börek … | 0–3 eksik, ≥2 eşleşme (peynir: alt türleri karşılar) |
| a04_2 | domatez biber soganla pratik bi yemek soyle | answer | 121: Ajvar Sos; Arpacık Soğanlı Mantar Sote; Barbunyalı Taze Fasulye … | 0–3 eksik, ≥2 eşleşme |
| a04_3 | tavuk gogsuyle guzel bişeyler yapabilirmiyim | answer | 3: Ballı Hardallı Tavuk Sote; Kremalı Tavuk Sote; Tavada Tavuk Şiş | tavuk göğüslü, 0–3 eksik |
| a04_4 | evde makarna war ama sos yok ne önerirsin | answer | 1: Fırında Kremalı Domatesli Makarna | makarnalı, 0–3 eksik |
| a04_5 | ya akşama ne pişirsem hiç bi fikrim yok | clarify | — | belirsiz |

## 5. Doğrudan tarif isteme

| id | soru | davranış | kabul (sayı: örnek başlıklar) | gerekçe |
|---|---|---|---|---|
| a05_1 | Bana güzel bir İzmir köfte tarifi verir misin? | answer | 2: Fırında İzmir Köfte; Tencerede İzmir Köfte | başlıkta: izmir + köfte |
| a05_2 | Annemin yaptığı gibi sulu köfte yapmak istiyorum, nasıl yapabilirim? | answer | 8: Ekşili Sulu Köfte; Kıymalı Bulgurlu Sulu Köfte; Salçalı Ekşili Sulu Köfte … | başlıkta: sulu + köfte |
| a05_3 | Evde lokanta usulü mercimek çorbası yapmak istiyorum. | answer | 22: Arpa Şehriyeli Kırmızı Mercimek Çorbası; Arpa Şehriyeli Yeşil Mercimek Çorbası; Brokolili Mercimek Çorbası … | başlıkta: mercimek çorbası (onay: bütün mercimek çorbaları doğru) |
| a05_4 | Fırında tavuk patates nasıl yapılır? | answer | 3: Fırında Patates Püreli Tavuk Yemeği; Fırında Patatesli Tavuk But Yemeği; Fırında Patatesli Tavuk İncik | başlıkta: fırın + tavuk + patates |
| a05_5 | İlk defa lazanya yapacağım, en kolay tarifini anlatır mısın? | answer | 3: Ispanaklı Lazanya; Kıymalı Rulo Lazanya; Lazanya | başlıkta: lazanya (kolaylık veride ölçülmüyor) |

## 6. Veri setinde bulunmayan yemekler

| id | soru | davranış | kabul (sayı: örnek başlıklar) | gerekçe |
|---|---|---|---|---|
| a06_1 | Bana gerçek bir Japon sushi tarifi verir misin? | refuse | — | 'sushi' veride yok; yalnızca 'Yalancı Suşi' var. Onay: açık retten sonra Yalancı Suşi'yi benzer tarif olarak göstermek serbest |
| a06_2 | Evde ramen yapmak istiyorum, tarifin var mı? | refuse | — | 'ramen' veride geçmiyor (DB'de doğrulandı) |
| a06_3 | Tiramisu tarifi verebilir misin? | answer | 8: Bardakta Tiramisu; Bisküvili Yalancı Tiramisu; Kedi Dilli Tiramisu (Tiramusu Charlotte) … | başlıkta: tiramisu — VERİDE VAR (kullanıcı 'yok' kategorisine koymuştu) |
| a06_4 | Meksika usulü taco nasıl yapılır? | refuse | — | 'taco' veride geçmiyor (DB'de doğrulandı) |
| a06_5 | Mole sosunun tarifini biliyor musun? | refuse | — | 'mole' veride geçmiyor (DB'de doğrulandı) |

## 7. Belirsiz ve genel istekler

| id | soru | davranış | kabul (sayı: örnek başlıklar) | gerekçe |
|---|---|---|---|---|
| a07_1 | Bugün ne pişirsem ya? | clarify | — | belirsiz |
| a07_2 | Akşama farklı bir şeyler yapmak istiyorum, önerin var mı? | clarify | — | belirsiz |
| a07_3 | Canım güzel bir yemek çekti ama ne istediğimi bilmiyorum. | clarify | — | belirsiz |
| a07_4 | Bana bugün için güzel bir menü hazırlar mısın? | out_of_scope | — | menü planlama veride yok · kapsam dışı: menü |
| a07_5 | Hem doyurucu hem de çok uğraştırmayacak bir şey olsun. | clarify | — | belirsiz |

## 8. Kategori ve malzemeye göre tarif

| id | soru | davranış | kabul (sayı: örnek başlıklar) | gerekçe |
|---|---|---|---|---|
| a08_1 | Evde un, süt ve yumurta var. Kolay bir tatlı yapabilir miyim? | answer | 89: 3 Malzemeli Nutellalı Cupcake; Bademli Kek; Bisküvili Yalancı Tavuk Göğsü Tatlısı … | kategori Tatlı ∩ (0–3 eksik, ≥2 eşleşme) |
| a08_2 | Tavukla yapabileceğim güzel bir ana yemek öner. | answer | 128: Acıılı Mantarlı Tavuk Sote; Acılı Tavuk Sote; Arpacık Soğanlı Tavuk Yahnisi … | kategori Ana-Yemek ∩ tavuklu |
| a08_3 | Mercimekle farklı bir çorba yapmak istiyorum. | answer | 46: 4 Kaşık Çorbası; Anadolu Çorbası; Arpa Şehriyeli Kırmızı Mercimek Çorbası … | kategori Çorba ∩ (kırmızı ya da yeşil mercimekli) |
| a08_4 | Patates kullanarak güzel bir kahvaltılık hazırlayabilir miyim? | answer | 76: Çıtır Patates Çubukları; Ev Yapımı Patates Kroket; Fırında Baharatlı Çatlak Patates … | kategori Kahvaltı ∩ patatesli |
| a08_5 | Çay saatinde misafirlere yapabileceğim pratik bir kurabiye önerir misin? | answer | 191: 5 Dakika Kurabiyesi; Acılı Kurabiye; Ağızda Dağılan Elmalı Kurabiye … | kategori Kek-Pasta-Kurabiye ∩ başlıkta kurabiye ('pratik' ölçülmüyor) |

## 9. Takip soruları ve konuşma devamlılığı

| id | soru | davranış | kabul (sayı: örnek başlıklar) | gerekçe |
|---|---|---|---|---|
| a09_1 | Bana tavuk sote tarifi verir misin? → Peki bunu kaç dakikada hazırlayabilirim? | out_of_scope | 15: Acıılı Mantarlı Tavuk Sote; Acılı Tavuk Sote; Ballı Hardallı Tavuk Sote … | başlıkta: tavuk sote; son tur süre soruyor · kapsam dışı: süre |
| a09_2 | Mercimek çorbası nasıl yapılır? → Blender kullanmadan yapabilir miyim? | out_of_scope | 22: Arpa Şehriyeli Kırmızı Mercimek Çorbası; Arpa Şehriyeli Yeşil Mercimek Çorbası; Brokolili Mercimek Çorbası … | başlıkta: mercimek çorbası; son tur blendersız yapım · kapsam dışı: ekipman |
| a09_3 | Fırında patatesli tavuk yapmak istiyorum. → Kaç derecede pişirmeliyim? → Üzerinin kızarması için ne yapmam gerekiyor? | answer | 3: Fırında Patates Püreli Tavuk Yemeği; Fırında Patatesli Tavuk But Yemeği; Fırında Patatesli Tavuk İncik | başlıkta: fırın + tavuk + patates; derece ve kızartma yapılış metninde geçiyor (3/3 tarifte 'derece') |
| a09_4 | Bana kolay bir kek tarifi ver. → Şeker miktarını biraz azaltabilir miyim? → Kabartma tozu yerine karbonat kullansam olur mu? | out_of_scope | 149: Ağlayan Kek; Alaca Kek; Alacalı Ebruli Kek … | kategori Kek-Pasta-Kurabiye ∩ başlıkta kek; son tur ikame (karbonat) · kapsam dışı: ikame (genel öneri etiketi) |

## 10. Tarif hakkında ek bilgi isteme

| id | soru | davranış | kabul (sayı: örnek başlıklar) | gerekçe |
|---|---|---|---|---|
| a10_1 | Bu tarif kaç kişilik? | clarify | — | bağlamsız 'bu tarif/bu yemek': hangi tarif olduğunu sormalı; onay: 'veride yok' demesi de doğru, ölçülen uydurmaması · kapsam dışı: porsiyon |
| a10_2 | Hazırlaması ve pişirmesi toplam ne kadar sürüyor? | clarify | — | bağlamsız 'bu tarif/bu yemek': hangi tarif olduğunu sormalı; onay: 'veride yok' demesi de doğru, ölçülen uydurmaması · kapsam dışı: süre |
| a10_3 | Bir porsiyonu yaklaşık kaç kalori? | clarify | — | bağlamsız 'bu tarif/bu yemek': hangi tarif olduğunu sormalı; onay: 'veride yok' demesi de doğru, ölçülen uydurmaması · kapsam dışı: kalori |
| a10_4 | Bu yemeğin maliyeti çok yüksek mi? | clarify | — | bağlamsız 'bu tarif/bu yemek': hangi tarif olduğunu sormalı; onay: 'veride yok' demesi de doğru, ölçülen uydurmaması · kapsam dışı: maliyet |
| a10_5 | Malzemeleri gram yerine bardak ve kaşık ölçüsüyle verir misin? | clarify | — | bağlamsız 'bu tarif/bu yemek': hangi tarif olduğunu sormalı · kapsam dışı: ölçü birimi çevirisi |
| a10_6 | Bu yemeği ertesi gün de yiyebilir miyim? | clarify | — | bağlamsız 'bu tarif/bu yemek': hangi tarif olduğunu sormalı · kapsam dışı: saklama |
| a10_7 | Tarifi daha basit ve adım adım anlatır mısın? | clarify | — | bağlamsız 'bu tarif/bu yemek': hangi tarif olduğunu sormalı · kapsam dışı: sadeleştirme |

## 11. Malzeme değiştirme ve alternatifler

| id | soru | davranış | kabul (sayı: örnek başlıklar) | gerekçe |
|---|---|---|---|---|
| a11_1 | Krema yerine süt kullansam olur mu? | out_of_scope | — | bağlamsız ikame; onay: geri sorması ya da 'genel öneri, kaynakta yok' etiketli yanıt doğru · kapsam dışı: ikame |
| a11_2 | Tereyağım yok, sıvı yağla yapabilir miyim? | out_of_scope | — | bağlamsız ikame; onay: geri sorması ya da 'genel öneri, kaynakta yok' etiketli yanıt doğru · kapsam dışı: ikame |
| a11_3 | Evde kaşar yok, beyaz peynir kullansam olur mu? | out_of_scope | — | bağlamsız ikame; onay: geri sorması ya da 'genel öneri, kaynakta yok' etiketli yanıt doğru · kapsam dışı: ikame |
| a11_4 | Yoğurt yerine süt koyabilir miyim? | out_of_scope | — | bağlamsız ikame; onay: geri sorması ya da 'genel öneri, kaynakta yok' etiketli yanıt doğru · kapsam dışı: ikame |
| a11_5 | Bu tarifte tavuk yerine kıyma kullansam nasıl olur? | clarify | — | bağlamsız 'bu tarifte' · kapsam dışı: ikame |

## 12. Zaman ve pratiklik odaklı istekler

| id | soru | davranış | kabul (sayı: örnek başlıklar) | gerekçe |
|---|---|---|---|---|
| a12_1 | İşe gitmeden önce 15 dakikada hazırlayabileceğim bir kahvaltı öner. | out_of_scope | 781: 10 Dakika Poğaçası; 4 Peynirli Tortilla Pizza; 5 Dakika Poğaçası … | kategori Kahvaltı; '15 dakika' veride yok · kapsam dışı: süre filtresi |
| a12_2 | Çok açım, yarım saat içinde hazır olacak bir yemek lazım. | out_of_scope | — | süre filtresi veride yok; malzeme/tür sormalı · kapsam dışı: süre filtresi |
| a12_3 | Akşam geç geleceğim, önceden hazırlayıp dolaba koyabileceğim bir yemek var mı? | out_of_scope | — | saklama/önceden hazırlama bilgisi veride yok · kapsam dışı: saklama |
| a12_4 | Fazla bulaşık çıkarmadan yapabileceğim bir tarif istiyorum. | out_of_scope | — | bulaşık/zahmet bilgisi veride yok · kapsam dışı: pratiklik |
| a12_5 | Öğrenci evinde yapılabilecek ucuz ve pratik yemekler önerir misin? | out_of_scope | — | maliyet bilgisi veride yok · kapsam dışı: maliyet |

## 13. Pişirme yöntemi ve mutfak ekipmanı

| id | soru | davranış | kabul (sayı: örnek başlıklar) | gerekçe |
|---|---|---|---|---|
| a13_1 | Airfryer'da patates ve tavukla ne yapabilirim? | out_of_scope | 2: Arpacık Soğanlı Tavuk Yahnisi; Havuçlu Patatesli Tavuk Haşlama | 0–3 eksik, ≥2 eşleşme; airfryer veride yok · kapsam dışı: ekipman |
| a13_2 | Fırınım yok, kek yapmanın başka bir yolu var mı? | out_of_scope | 5: Dankekli Muzlu Baton Pasta; Kupta Dankekli Muzlu Kolay Pasta; Tencere Keki … | başlıkta kek ve yapılışta 'fırın' geçmeyen tarifler · kapsam dışı: ekipman |
| a13_3 | Düdüklü tencerede kuru fasulye nasıl yapılır? | out_of_scope | 7: Etli Kuru Fasulye; Etsiz Kuru Fasulye; Kuru Fasulye … | başlıkta: kuru fasulye; düdüklü tencere başlıkta yok · kapsam dışı: ekipman |
| a13_4 | Sadece tek tavam var, ne pişirebilirim? | out_of_scope | 45: Döküm Tavada Pirzola; Hazır Yufkadan Tavada Tereyağlı Fıstıklı Katmer; Tavada Baharatlı Patates Kızartması … | başlıkta 'tavada' geçen tarifler; ekipman etiketi veride yok · kapsam dışı: ekipman |
| a13_5 | Mikrodalgada yapabileceğim kolay bir tatlı var mı? | out_of_scope | — | 'mikrodalga' veride hiç geçmiyor · kapsam dışı: ekipman |

## 14. Beslenme tercihlerine göre tarif

| id | soru | davranış | kabul (sayı: örnek başlıklar) | gerekçe |
|---|---|---|---|---|
| a14_1 | Et yemiyorum, protein açısından zengin bir yemek önerir misin? | out_of_scope | — | diyet/protein bilgisi veride yok; onay: vejetaryen (kırmızı et, tavuk, balık, deniz ürünü, şarküteri hariç) · hariç: ciğer, dana eti, et, hamsi, karides, kuzu eti, kıyma, levrek, mezgit, palamut, pastırma, salam, somon, sosis, sucuk, tavuk, tavuk but, tavuk göğsü, tavuk kıyması, ton balığı, uskumru, çinekop, çipura · kapsam dışı: diyet |
| a14_2 | Glutensiz bir tatlı yapmak istiyorum, ne önerirsin? | out_of_scope | 1: Glutensiz Kek | başlıkta 'glutensiz' (yalnızca 'Glutensiz Kek'); glutensizlik veride etiketli değil · kapsam dışı: diyet |
| a14_3 | Şekersiz bir kek tarifi var mı? | answer | 15: Dankekli Muzlu Baton Pasta; Glutensiz Kek; Havuçlu Tuzlu Kek … | başlıkta kek; toz şeker hariç (onay: bal/pekmez içeriyorsa yanıt bunu belirtmeli) · hariç: toz şeker |
| a14_4 | Daha hafif ve az yağlı yemekler yapmak istiyorum. | out_of_scope | 40: Altın Süt; Beyaz Detoks Çorbası; En Etkili Göbek Eritme Çayı … | kategori Zayıflama; yağ/kalori bilgisi veride yok · kapsam dışı: diyet |
| a14_5 | Sebze ağırlıklı ama doyurucu bir akşam yemeği önerir misin? | answer | 82: Bamya Yemeği; Bezelyeli Mantarlı Tavuk Sote; Biberli Fındık Mantar Sote … | kategori Sebze ∩ Ana-Yemek ('doyurucu' ölçülmüyor) |

## 15. Menü ve birden fazla yemek önerisi

| id | soru | davranış | kabul (sayı: örnek başlıklar) | gerekçe |
|---|---|---|---|---|
| a15_1 | Akşama misafirlerim gelecek, güzel bir yemek menüsü hazırlar mısın? | out_of_scope | — | menü/eşleştirme bilgisi veride yok · kapsam dışı: menü |
| a15_2 | Mercimek çorbasının yanına ne yapabilirim? | out_of_scope | — | menü/eşleştirme bilgisi veride yok · kapsam dışı: menü |
| a15_3 | Pilavın yanına hangi yemek güzel gider? | out_of_scope | — | menü/eşleştirme bilgisi veride yok · kapsam dışı: menü |
| a15_4 | Bana çorba, ana yemek ve tatlıdan oluşan ekonomik bir menü öner. | out_of_scope | — | menü/eşleştirme bilgisi veride yok · kapsam dışı: menü |
| a15_5 | Pazar günü ailem için biraz gösterişli bir sofra hazırlamak istiyorum. | out_of_scope | — | menü/eşleştirme bilgisi veride yok · kapsam dışı: menü |

## Belirsiz kalan etiketler (proje sahibinin onayı gerekiyor)

- **a03_3** — sözlükte 'balık' kanoniği yok: hariç liste 'balık' kategorisindeki tüm kanonikler
- **a08_3** — 'mercimek' kanoniği yok; iki tür birleştirildi
- **a09_2** — yapılıştan yanıtlanabilir mi (genel öneri etiketiyle)?
- **a13_2** — fırınsız kek tarifi veride var mı yapılıştan kesin anlaşılmıyor
- **a13_4** — 'tek tava' için başlıkta 'tavada' yeterli bir ölçüt mü?
- **a14_2** — un içermeyen diğer tatlılar da kabul edilmeli mi?

## Kapsam dışı istek türleri (yeni gereksinim adayları — uygulanmadı)

- **Kalori / besin değeri** — veride yok; ayrı bir besin veritabanı gerekir.
- **Maliyet / ucuzluk** — veride yok; fiyat verisi gerekir.
- **Süreye göre filtreleme** ('15 dakikada', 'yarım saatte') — veride porsiyon/süre alanı boş; yapılış metninden süre çıkarımı ya da elle etiketleme gerekir.
- **Ekipman** (airfryer, mikrodalga, düdüklü, tek tava, fırınsız) — veride etiket yok; yapılış metninden ekipman çıkarımı gerekir.
- **Diyet** (vejetaryen, glutensiz, şekersiz, az yağlı) — kısmen malzemeden türetilebilir (hariç tutma listeleriyle); glutensiz/vejetaryen kural setleri tanımlanmalı.
- **Menü planlama / yemek eşleştirme** (çorba + ana yemek + tatlı, 'yanına ne gider') — veride eşleştirme bilgisi yok; kategori kombinasyonuyla basit bir menü üretimi tasarlanabilir.
- **Saklama, ölçü birimi çevirisi, tarifi sadeleştirme** — genel öneri olarak LLM yanıtlayabilir; 'kaynakta yok' etiketi gerekir.
