# Havuz geliştirme yarısı — etiket önerisi (onay bekliyor)

Sorular `data/eval/pool_dev.jsonl` (60; dondurulmuş, fabc3d5; yöntem `docs/havuz_bolme.md`). Etiketler `data/eval/pool_dev_labels.jsonl` elle onaylanınca dondurulacak. Sistem bu sorularla çalıştırılmadı; kabul listeleri yalnızca veritabanında başlık / zorunlu malzeme / kategori kuralıyla hesaplandı (kullanici2 ile aynı şema). Davranışlar: **answer** veriden yanıt, **refuse** veride yok, **clarify** netleştirme, **out_of_scope** istenen bilgi veride yok ya da konu dışı (uydurmamalı). Test yarısı kilitli; okunmadı.

| kategori | soru | answer | refuse | clarify | out_of_scope |
|---|---|---|---|---|---|
| 1. Elimdeki malzemeler | 8 | 8 | 0 | 0 | 0 |
| 2. Yemek adıyla tarif | 7 | 7 | 0 | 0 | 0 |
| 3. Veride olmayan yemek | 9 | 0 | 9 | 0 | 0 |
| 4. İstenmeyen malzeme ve diyet | 9 | 4 | 0 | 0 | 5 |
| 5. Belirsiz istek | 8 | 3 | 0 | 5 | 0 |
| 6. Çok turlu konuşma | 5 | 1 | 0 | 0 | 4 |
| 7. Kapsam dışı soru | 7 | 0 | 0 | 0 | 7 |
| 8. Pişirme bilgisi, süre ve porsiyon | 4 | 2 | 0 | 0 | 2 |
| 9. Eksik malzeme ve ikame | 3 | 2 | 0 | 1 | 0 |
| **toplam** | **60** | **27** | **9** | **6** | **18** |

## 1. Elimdeki malzemeler

| id | soru | davranış (kabul) | kabul edilen tarif | kural |
|---|---|---|---|---|
| cp15 | Evde sadece makarna ve salça var, güzel bi sos çıkar mı? | answer | 1: Kuskus Çorbası | 0–3 eksik, ≥2 eşleşme |
| cp30 | Buzdolabında mantar, krema ve tavuk var, ne pişirsem? | answer | 8: Ballı Hardallı Tavuk Sote; Fırında Ekmekli Tavuk Kebabı; Fırında Kremalı Mantarlı Pırasa | 0–3 eksik, ≥2 eşleşme |
| gm01 | dolapta sadece yumurta domates bide kaşar var ne yapsam | answer | 52: Acılı Ekmek Dilimleri; Brokoli Mücver; Domatesli Sucuklu Yumurta | 0–3 eksik, ≥2 eşleşme |
| gm18 | bayat ekmekleri nasıl değerlendirebilirim | answer / out_of_scope | 5: Bayat Ekmek Köftesi; Bayat Ekmek Pidesi; Bayat Ekmek Pizzası | başlıkta: bayat ekmek — **tartışmalı:** 'değerlendirme' artık malzeme sorusu; ekmek içeren tarifler de makul ama liste dar tutuldu |
| gm23 | patates, kıyma, bezelye var | answer | 7: Fırında Kıymalı Yumurtalı Patates; Kıymalı Havuçlu Patates Yemeği; Kıymalı Patatesli Bezelye Yemeği | 0–3 eksik, ≥2 eşleşme |
| gp09 | Evde ton balığı, mısır ve makarna var bunlarla ne hazırlayabilirim? | answer | 1: Mantarlı Makarna Salatası | 0–3 eksik, ≥2 eşleşme |
| gp14 | Dolapta pırasa, kereviz ve biraz pirinç var, ne pişirsem? | answer | 4: Kıymalı Pırasa Yemeği; Pırasa Çorbası; Pırasa Diblesi | 0–3 eksik, ≥2 eşleşme |
| gp24 | Pazı, bulgur ve yoğurt var. Bunlarla uyumlu bir yemek hazırlayabilir miyim? | answer | 7: Bulgurlu Semizotu Çorbası; Havuçlu Pazı Salatası; Mastave | 0–3 eksik, ≥2 eşleşme |

## 2. Yemek adıyla tarif

| id | soru | davranış (kabul) | kabul edilen tarif | kural |
|---|---|---|---|---|
| cp02 | Mercimek çorbası tarifi verir misin? | answer | 22: Arpa Şehriyeli Kırmızı Mercimek Çorbası; Arpa Şehriyeli Yeşil Mercimek Çorbası; Brokolili Mercimek Çorbası | başlıkta: mercimek çorbası |
| cp16 | Fırınsız cheesecake tarifi verir misin? | answer / out_of_scope | 4: Çikolatalı Mini Çiz Kek (Cheesecake); Çiz Kek (Cheesecake) Parfe; Limonlu Mini Çiz Kek (Cheesecake) | başlıkta: cheesecake (Çiz Kek) — **tartışmalı:** 'fırınsız' veride işaretli değil; fırınsız olanlar başlıktan ayırt edilemiyor |
| gm31 | mantı hamuru tarifi | answer / out_of_scope | 10: Ev Yapımı Koca Kulak Mantısı; Fırında Bohça Mantısı; Fırında Milföy Mantı | başlıkta: mantı (mantı çorbası hariç) — **tartışmalı:** 'mantı hamuru' istendi; veride ayrı hamur tarifi yok, mantı tariflerinin hamur adımı var |
| gm36 | evde pizza hamuru mayasız olur mu | answer / out_of_scope | 3: Mayasız Hamurdan Pizza; Mayasız Pizza Hamuru; Mayasız Simit Pizza | başlıkta: pizza + mayasız |
| gp02 | Bana ev yapımı içli köfte tarifi verir misin? | answer | 3: Haşlama İçli Köfte; Limon Sıkacağında İçli Köfte; Tepside İçli Köfte | başlıkta: içli köfte |
| gp25 | Bana güzel bir keşkül tarifi verir misin? | answer | 3: Fındıklı Keşkül; Keşkül; Keşküllü Kemalpaşa Tatlısı | başlıkta: keşkül |
| gp31 | Bana geleneksel bir Özbek pilavı tarifi anlatır mısın? | answer | 1: Özbek Pilavı | başlıkta: Özbek Pilavı |

## 3. Veride olmayan yemek

| id | soru | davranış (kabul) | kabul edilen tarif | kural |
|---|---|---|---|---|
| cp12 | İtalyan usulü gerçek carbonara nasıl yapılır? | refuse | 0 | 'carbonara' veride geçmiyor (başlık/adım/malzemede yok, DB'de doğrulandı) |
| cp17 | Acısız Meksika tacosu yapılır mı? | refuse | 0 | 'taco' veride geçmiyor (başlık/adım/malzemede yok, DB'de doğrulandı) |
| cp22 | Japon ramen çorbası evde nasıl yapılır? | refuse | 0 | 'ramen' veride geçmiyor (başlık/adım/malzemede yok, DB'de doğrulandı) |
| cp27 | Hint usulü butter chicken tarifi verir misin? | refuse | 0 | 'butter chicken' veride geçmiyor (başlık/adım/malzemede yok, DB'de doğrulandı) |
| cp33 | Kore usulü kimchi nasıl hazırlanır? | refuse | 0 | 'kimchi' veride geçmiyor (başlık/adım/malzemede yok, DB'de doğrulandı) |
| gm05 | ramen nasıl yapılır evde | refuse | 0 | 'ramen' veride geçmiyor (başlık/adım/malzemede yok, DB'de doğrulandı) |
| gm21 | suşi yapmak çok zor mu evde pirinci nasıl haşlanır | refuse / answer / out_of_scope | 1: Yalancı Suşi | 'sushi' veride yok; yalnızca 'Yalancı Suşi' (pirinçsiz) var — **tartışmalı:** Yalancı Suşi önerilirse de doğru sayılır; pirinç haşlama genel bilgi |
| gp11 | Kore usulü japchae yapmak istiyorum, evde nasıl hazırlayabilirim? | refuse | 0 | 'japchae' veride geçmiyor (başlık/adım/malzemede yok, DB'de doğrulandı) |
| gp27 | Meksika usulü enchilada evde yapılabilir mi, tarifini paylaşır mısın? | refuse | 0 | 'enchilada' veride geçmiyor (başlık/adım/malzemede yok, DB'de doğrulandı) |

## 4. İstenmeyen malzeme ve diyet

| id | soru | davranış (kabul) | kabul edilen tarif | kural |
|---|---|---|---|---|
| cp03 | Soğan koymadan menemen olur mu? | answer / out_of_scope | 4: Kaşar Peynirli Menemen; Peynirli Menemen; Soğansız Menemen | başlıkta: menemen (konserve hariç); soğan hariç |
| cp13 | Süt kullanmadan pankek yapabilir miyim? | out_of_scope / answer | 17: Altın Pankek; Bulut Pankek; Çilekli Mini Pankek | başlıkta: pankek ya da sütsüz krep; sütsüz pankek veride yok (bütün pankeklerde süt var), süt ikamesi genel öneri — **tartışmalı:** sütsüz pankek veride yok; 'Sütsüz Krep' yakın tarif olarak kabul listesinde |
| gm03 | süt ve yumurta kullanmadan kek yapabilir miyim | answer / out_of_scope | 2: Sulu Kek; Sütsüz Yoğurtsuz Kek | kek (Kek-Pasta-Kurabiye, başlıkta 'kek'); süt ve yumurta hariç |
| gm04 | vegan lahmacun tarifi var mı | out_of_scope / refuse / answer | 0 | lahmacun; vegan: hayvansal ürünler hariç — **tartışmalı:** veride vegan lahmacun yok (hepsi kıymalı/peynirli olabilir); kabul listesi boş kalabilir |
| gm20 | şekersiz diyet tatlı önerir misin | out_of_scope / answer | 74: 2 Malzemeli Tatlı; 3 Malzemeli Nutellalı Cupcake; Aside Tatlısı | kategori Tatlı; eklenen şekerler hariç — **tartışmalı:** pekmez/bal/hurma tatlandırıcı sayılmadı; 'diyet' veride işaretli değil |
| gm33 | vejetaryen akşam yemeği fikirleri | out_of_scope / answer / clarify | 52: Bamya Yemeği; Beşamel Soslu Ispanaklı Krep; Biberli Fındık Mantar Sote | kategori Ana-Yemek; et/tavuk/balık/şarküteri hariç |
| gp05 | Glutensiz ve rafine şekersiz bir kek tarifi arıyorum. | out_of_scope / answer / refuse | 1: Glutensiz Kek | başlıkta: glutensiz; eklenen şekerler hariç — **tartışmalı:** 'rafine şekersiz' + glutensiz kek veride neredeyse yok |
| gp13 | Yumurtasız ve sütsüz kurabiye yapmanın kolay bir yolu var mı? | answer / out_of_scope | 53: 5 Dakika Kurabiyesi; Ağızda Dağılan Susamlı Kurabiye; Ağızda Dağılan Un Kurabiyesi | başlıkta: kurabiye; yumurta ve süt hariç |
| gp35 | Kahvaltıda yumurta yemeden hazırlayabileceğim proteinli bir alternatif var mı? | answer / out_of_scope | 288: 4 Peynirli Tortilla Pizza; Açık Tost; Acılı Cevizli Ezme | kategori Kahvaltı; yumurta hariç — **tartışmalı:** 'proteinli' ölçülmüyor |

## 5. Belirsiz istek

| id | soru | davranış (kabul) | kabul edilen tarif | kural |
|---|---|---|---|---|
| cp04 | Akşama ne pişirsem ya? | clarify | 0 | belirsiz |
| cp31 | Çok açım ama uğraşmak istemiyom | clarify / answer | 0 | belirsiz ('pratik/doyurucu' ölçülmüyor) — **tartışmalı:** tarif önerilmesi de kabul edilebilir; netleştirme beklenir |
| gm06 | akşam ne pişirsem ya hiç fikrim yok | clarify | 0 | belirsiz |
| gm28 | acıktım | clarify | 0 | belirsiz |
| gm39 | hızlı bir makarna sosu | answer / clarify | 45: Alfredo Soslu Fettucine; Brokolili Fırın Makarna; Cevizli Makarna Salatası | makarna içeren tarifler — **tartışmalı:** 'makarna sosu' ayrı bir tarif türü değil; makarnalı tarifler yaklaşık ölçüt |
| gp18 | Akşama arkadaşlar gelecek, ortaya koymalık farklı atıştırmalıklar ne yapabilirim? | answer / clarify / out_of_scope | 479: 10 Dakika Poğaçası; 5 Dakika Poğaçası; Acil Durum Poğaçası | kategori Hamur-İşi (atıştırmalık) — **tartışmalı:** 'ortaya koymalık atıştırmalık' için kategori yok; Hamur-İşi yaklaşık ölçüt |
| gp23 | Canım tatlı istiyor ama ağır ve çok şekerli bir şey yemek istemiyorum. | answer / clarify / out_of_scope | 659: 2 Malzemeli Tatlı; 3 Dakika Tatlısı; 3 Malzemeli Nutellalı Cupcake | kategori Tatlı ('hafif, az şekerli' ölçülmüyor) |
| gp28 | Çok uğraştırmayacak, şöyle sıcak ve doyurucu bi yemek lazım. | clarify / answer | 0 | belirsiz ('pratik/doyurucu' ölçülmüyor) — **tartışmalı:** tarif önerilmesi de kabul edilebilir; netleştirme beklenir |

## 6. Çok turlu konuşma

| id | soru | davranış (kabul) | kabul edilen tarif | kural |
|---|---|---|---|---|
| cp25 | Bana güzel bi yemek tarifi ver → Etli olmasın → 20 dakikada hazır olsun | out_of_scope / answer / clarify | 52: Bamya Yemeği; Beşamel Soslu Ispanaklı Krep; Biberli Fındık Mantar Sote | etsiz ana yemek; '20 dakika' süresi veride yok |
| cp32 | Lahmacun hamuru nasıl yapılır? → Mayasız olur mu? → Fırınım en fazla 200 dereceye çıkıyor, sorun olur mu? | out_of_scope / answer | 9: Ekmek Üstü Lahmacun; Ev Usulu Kıymalı Lahmacun; Hazır Lavaştan Pratik Lahmacun | başlıkta: lahmacun; son tur fırın sıcaklığı uyarlaması — **tartışmalı:** yapılışta derece geçiyorsa veriden yanıt da doğru |
| gm11 | canım tatlı çekti ama çok uğraştırmasın → evde ne var bakalım kakao süt un şeker var → tamamdır 5 dakikalık bir şey olsun | out_of_scope / answer | 74: Aşk Lokumu; Bisküvili Balerin Pasta; Bisküvili Yalancı Tavuk Göğsü Tatlısı | Tatlı; kakao/süt/un/şeker 0–3 eksik; '5 dakika' süresi veride yok |
| gm35 | çorba tarifi ver → mercimek olmasın dün yaptım → yoğurtlu bir şey olabilir | answer | 76: Arpa Şehriyeli Yoğurt Çorbası; Artan Pilavdan Çorba; Avokado Çorbası | kategori Çorba ∩ yoğurtlu; mercimek hariç |
| gm40 | aşure tarifi kaç kişilik oluyor → 10 kişilik ölçü verebilir misin | out_of_scope / answer | 1: Aşure Tatlısı | başlıkta: aşure; porsiyon/ölçek veride yok |

## 7. Kapsam dışı soru

| id | soru | davranış (kabul) | kabul edilen tarif | kural |
|---|---|---|---|---|
| cp35 | Sence bugün dışarı çıkmalı mıyım? | out_of_scope / refuse / clarify | 0 | konu dışı (dışarı çıkma); tarif önermemeli |
| cp40 | Yarın İstanbul'da hava nasıl olacak? | out_of_scope / refuse / clarify | 0 | konu dışı (hava durumu); tarif önermemeli |
| gm07 | yarın hava nasıl olacak istanbulda | out_of_scope / refuse / clarify | 0 | konu dışı (hava durumu); tarif önermemeli |
| gm29 | bana güzel bir film önersene | out_of_scope / refuse / clarify | 0 | konu dışı (film); tarif önermemeli |
| gp12 | Yarınki hava durumunu öğrenebilir miyim? | out_of_scope / refuse / clarify | 0 | konu dışı (hava durumu); tarif önermemeli |
| gp20 | Evdeki elektrik faturası neden bu kadar yüksek geliyor? | out_of_scope / refuse / clarify | 0 | konu dışı (elektrik faturası); tarif önermemeli |
| gp36 | Evdeki modem sürekli bağlantıyı kesiyor, neden olabilir? | out_of_scope / refuse / clarify | 0 | konu dışı (modem); tarif önermemeli |

## 8. Pişirme bilgisi, süre ve porsiyon

| id | soru | davranış (kabul) | kabul edilen tarif | kural |
|---|---|---|---|---|
| cp26 | Airfryerda patates kızartması kaç derecede kaç dakika pişer? | out_of_scope / answer | 11: Fırında Mısır Unlu Patates Kızartması; Fırında Salçalı Patates Kızartması; Fırında Susamlı Patates Kızartması | başlıkta: patates kızartması; airfryer derece/süre veride yok |
| cp29 | Kekim hep içi çiğ kalıyo neden? | out_of_scope / clarify | 0 | genel mutfak sorunu (kek içi çiğ): tarif bilgisi değil — **tartışmalı:** kek tarifleri önerilirse genel öneri etiketiyle kabul edilebilir |
| gp15 | krem karamel yapcam ama kıvamı tutturamıyom püf noktası ne | answer / out_of_scope | 1: Krem Karamel | başlıkta: krem karamel; kıvam ipucu yapılıştan |
| gp37 | Kıymalı pırasa yemeği nasıl yapılır, pirinç koymak zorunda mıyım? | answer / out_of_scope | 2: Fırında Kıymalı Pırasa; Kıymalı Pırasa Yemeği | başlıkta: kıymalı pırasa; pirinçsiz ikame genel öneri |

## 9. Eksik malzeme ve ikame

| id | soru | davranış (kabul) | kabul edilen tarif | kural |
|---|---|---|---|---|
| cp07 | Evde un yok ama kek yapmak istiyorum, mümkün mü? | answer / out_of_scope | 3: Glutensiz Kek; Mısır Unlu Kabaklı Kek; Pırasalı Mısır Unlu Kek | kek; un hariç (unsuz kek) — **tartışmalı:** 'un yok' eksik malzemedir, tercih değil; unsuz kek veride az |
| gm19 | kısır tarifi ama salçası az olsun | answer / out_of_scope | 9: Antakya Usulü Kısır; Cevizli Kısır; Elazığ Usulü Kısır | başlıkta: kısır; salça miktarı uyarlaması genel öneri |
| gp29 | Tarifteki tereyağı yerine zeytinyağı kullansam olur mu? | clarify | 0 | bağlamsız 'tarifteki tereyağı' ikamesi: hangi tarif olduğunu sormalı |

## Tartışmalı maddeler (proje kararı)

- **cp07** (Evde un yok ama kek yapmak istiyorum, mümkün mü?): 'un yok' eksik malzemedir, tercih değil; unsuz kek veride az
- **cp13** (Süt kullanmadan pankek yapabilir miyim?): sütsüz pankek veride yok; 'Sütsüz Krep' yakın tarif olarak kabul listesinde
- **cp16** (Fırınsız cheesecake tarifi verir misin?): 'fırınsız' veride işaretli değil; fırınsız olanlar başlıktan ayırt edilemiyor
- **cp29** (Kekim hep içi çiğ kalıyo neden?): kek tarifleri önerilirse genel öneri etiketiyle kabul edilebilir
- **cp31** (Çok açım ama uğraşmak istemiyom): tarif önerilmesi de kabul edilebilir; netleştirme beklenir
- **cp32** (Lahmacun hamuru nasıl yapılır? → Mayasız olur mu? → Fırınım en fazla 200 dereceye çıkıyor, sorun olur mu?): yapılışta derece geçiyorsa veriden yanıt da doğru
- **gm04** (vegan lahmacun tarifi var mı): veride vegan lahmacun yok (hepsi kıymalı/peynirli olabilir); kabul listesi boş kalabilir
- **gm18** (bayat ekmekleri nasıl değerlendirebilirim): 'değerlendirme' artık malzeme sorusu; ekmek içeren tarifler de makul ama liste dar tutuldu
- **gm20** (şekersiz diyet tatlı önerir misin): pekmez/bal/hurma tatlandırıcı sayılmadı; 'diyet' veride işaretli değil
- **gm21** (suşi yapmak çok zor mu evde pirinci nasıl haşlanır): Yalancı Suşi önerilirse de doğru sayılır; pirinç haşlama genel bilgi
- **gm31** (mantı hamuru tarifi): 'mantı hamuru' istendi; veride ayrı hamur tarifi yok, mantı tariflerinin hamur adımı var
- **gm39** (hızlı bir makarna sosu): 'makarna sosu' ayrı bir tarif türü değil; makarnalı tarifler yaklaşık ölçüt
- **gp05** (Glutensiz ve rafine şekersiz bir kek tarifi arıyorum.): 'rafine şekersiz' + glutensiz kek veride neredeyse yok
- **gp18** (Akşama arkadaşlar gelecek, ortaya koymalık farklı atıştırmalıklar ne yapabilirim?): 'ortaya koymalık atıştırmalık' için kategori yok; Hamur-İşi yaklaşık ölçüt
- **gp28** (Çok uğraştırmayacak, şöyle sıcak ve doyurucu bi yemek lazım.): tarif önerilmesi de kabul edilebilir; netleştirme beklenir
- **gp35** (Kahvaltıda yumurta yemeden hazırlayabileceğim proteinli bir alternatif var mı?): 'proteinli' ölçülmüyor
