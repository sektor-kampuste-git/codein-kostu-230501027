# Havuz geliştirme yarısı (pool_dev) — LLM'siz ölçüm

**Durum: GELİŞTİRME seti — iyimser olabilir.** Bu yarıya bakılarak düzeltme yapılacak; sonraki ölçümleri kirli
sayılır. Projenin bağımsız sonucu kilitli test yarısıdır (`pool_test.jsonl`; okunmadı, ölçülmedi).

- Sorular `data/eval/pool_dev.jsonl` (60; Gemini, Copilot ve ChatGPT'den 20'şer; bölme `docs/havuz_bolme.md`).
- Etiketler `data/eval/pool_dev_labels.jsonl`: 2026-12-21'de elle onaylandı ("Etiketler tamam"), donduruldu (b6f8bbc,
  `55dafbc1…`). Gözden geçirme: `reports/pool_dev_review.md`.
- Ölçüm: 2026-12-21, kod 5a76ed5, LLM'siz (kural tabanlı analiz). Komut:
  `scripts/eval_llm.py --labeled none --set pool_dev`. Tablo: `reports/pool_dev_eval_table.md`. Ham sonuçlar:
  `reports/llm_runs/pool_dev_rules.jsonl`.
- LLM'li ölçüm henüz yapılmadı (Groq kotası; devam komutu `docs/kaldigimiz_yer.md`).

## Özet

| ölçüt | LLM'siz |
|---|---|
| nDCG@5 | 0,500 |
| MRR | 0,575 |
| R@5 / P@5 | 0,521 / 0,361 |
| beklenen davranış | %96,7 (58/60) |
| yanlış ret (27 yanıtlanacak soru) | %11,1 (3) |
| netleştirme sorularında getirici reddi (6) | %100 |
| veride olmayan yemekte ret (9) | %88,9 (suşi sorusu "Pirinçli Pazı Yemeği" ile yanıtlandı; etiket yanıtı da kabul ediyor) |
| kapsam dışı: uydurma yok / "veride yok" dendi (18) | %100 / %83,3 |
| hariç tutma ihlali (ilk 10 sonuç) | %3,8 |
| tur süresi p50 / p95 | 0,12 sn / 0,21 sn |

Davranış uyumu yüksek ama kabul listeleri geniş (çoğu soruda "yanıt" ya da "kapsam dışı" ikisi de kabul).
Getirme kalitesi (nDCG@5 0,500) asıl zayıf nokta: kabul listesi olan 36 sorunun 13'ünde ilk 5'te hiç doğru tarif yok.

## Kategori ve kaynak kırılımı

| kategori | soru | nDCG@5 | davranış | yanlış ret | hariç tutma ihlali |
|---|---|---|---|---|---|
| 1. Elimdeki malzemeler | 8 | 0,783 | %100 | %0 | — |
| 2. Yemek adıyla tarif | 7 | 0,634 | %100 | %28,6 | — |
| 3. Veride olmayan yemek | 9 | — | %100 | — | — |
| 4. İstenmeyen malzeme ve diyet | 9 | 0,361 | %100 | %0 | %3,9 |
| 5. Belirsiz istek | 8 | 0,667 | %87,5 | %33,3 | — |
| 6. Çok turlu konuşma | 5 | 0,000 | %100 | %0 | %3,7 |
| 7. Kapsam dışı soru | 7 | — | %100 | — | — |
| 8. Pişirme bilgisi, süre ve porsiyon | 4 | 0,466 | %75 | %0 | — |
| 9. Eksik malzeme ve ikame | 3 | 0,508 | %100 | %0 | %0 |

| kaynak | nDCG@5 | MRR | davranış | yanlış ret | hariç tutma ihlali |
|---|---|---|---|---|---|
| Gemini (gm, 20) | 0,395 | 0,477 | %100 | %11,1 | %0 |
| Copilot (cp, 20) | 0,463 | 0,600 | %95 | %16,7 | %7,4 |
| ChatGPT (gp, 20) | 0,634 | 0,654 | %95 | %8,3 | %17,1 |

Gemini soruları en kısa ve en konuşma dilli olanlar ("mantı hamuru tarifi", "hızlı bir makarna sosu"); getirme en
zayıf orada. Kapsam dışı ve veride olmayan yemek soruları üç kaynakta da doğru reddedildi.

## Hatalı ya da zayıf sorular ve olası kök nedenler

Davranış hatası (2):

| id | soru | sonuç | olası kök neden |
|---|---|---|---|
| cp29 | Kekim hep içi çiğ kalıyo neden? | kek tarifleri listelendi (beklenen: kapsam dışı / netleştirme) | "neden" ile sorulan genel mutfak sorunu tanınmıyor; "kek" kategori sözcüğü kategori araması başlatıyor |
| gp28 | Çok uğraştırmayacak, şöyle sıcak ve doyurucu bi yemek lazım. | "bulunamadı" (beklenen: netleştirme) | "doyurucu", "sıcak", "şöyle" yemek adı adayı sayılıyor; bilinmeyen sözcük reddi devreye giriyor |

Getirme hatası (ilk 5'te doğru tarif yok ya da hariç tutulan malzeme var):

| id | soru | sonuç | olası kök neden |
|---|---|---|---|
| cp03 | Soğan koymadan menemen olur mu? | Menemen, **Soğan Kavurması**, Soğanlama | "koymadan" olumsuzlama işareti değil: soğan malzeme sayıldı, hariç tutulmadı |
| gp35 | Kahvaltıda yumurta yemeden … proteinli bir alternatif | Yumurta Katlama, Sahanda Yumurta | aynı: "yemeden" olumsuzlama değil, yumurta malzeme oldu |
| cp25 | Bana güzel bi yemek tarifi ver → Etli olmasın → 20 dakikada hazır olsun | **Etli** Arap Tava, Etli Patates Yemeği | "etli olmasın": "etli" kategori sözcüğü (Et) olarak alındı; olumsuzlanan kategori sözcüğü hariç tutmaya çevrilmiyor |
| cp16 | Fırınsız cheesecake tarifi verir misin? | netleştirme | yemek adı ("cheesecake") bir niteleyiciyle ("fırınsız") gelince başlık eşleşmesi zayıflıyor, sonuç boş |
| gm31 | mantı hamuru tarifi | netleştirme | aynı: "mantı" + "hamuru"; başlıkta "mantı" var ama iki sözcüklü ad eşleşmiyor |
| gp15 | krem karamel yapcam ama kıvamı tutturamıyom… | Karadutlu Dondurma, Kremalı Tavuk Sote | "krem" sözlükte krema'ya eşlendi; "krem karamel" yemek adı öbeği malzemeye bölündü (Krem Karamel 4. sırada) |
| gm19 | kısır tarifi ama salçası az olsun | Salçalı Yumurta, Salçalı Çorba | "X tarifi" kalıbındaki yemek adı, cümledeki malzemenin (salça) gerisinde kalıyor |
| gm33 | vejetaryen akşam yemeği fikirleri | "bulunamadı" | hariç tutma doğru (25 kanonik), ama "fikirleri" bilinmeyen yemek adı sayılıp ret tetikleniyor (durak sözcük "fikir" ekli biçimde tanınmıyor) |
| gp18 | Akşama arkadaşlar gelecek, ortaya koymalık … atıştırmalıklar | "bulunamadı" | kategori doğru (Hamur-İşi), ama "koymalık", "arkadaşlar" bilinmeyen sözcük reddini tetikliyor; ret, kategori sinyalinden önce geliyor |
| gm20 | şekersiz diyet tatlı önerir misin | "bulunamadı" | "diyet" → Zayıflama kategorisi; Tatlı ∩ Zayıflama kesişimi boş |
| gm35 | çorba tarifi ver → mercimek olmasın … → yoğurtlu bir şey olabilir | Yoğurtlu Biber Mezesi, Yoğurtlu Krep | çok turda kategori (Çorba) taşınmıyor; son tur yalnızca "yoğurtlu" ile aranıyor |
| gm40 | aşure tarifi kaç kişilik oluyor → 10 kişilik ölçü verebilir misin | netleştirme | takip sorusu ("kişilik") "ölçü" sözcüğü yüzünden takip sayılmıyor; aktif tarife bağlanmıyor |
| cp32 | Lahmacun hamuru … → Mayasız olur mu? → Fırınım en fazla 200 dereceye çıkıyor… | Fırın Hamsi, Fırın Sütlaç | aynı: "derece" ayrıntı sorusu, ama ek sözcükler ("fırınım", "sorun") yüzünden takip sayılmıyor |
| gm21 | suşi yapmak çok zor mu evde pirinci nasıl haşlanır | Pirinçli Pazı Yemeği | "suşi" yalnızca "Yalancı Suşi" başlığında; malzeme (pirinç) aramaya baskın geliyor. Etiket yanıtı da kabul ediyor |
| gm11 | canım tatlı çekti … → kakao süt un şeker var → 5 dakikalık bir şey olsun | Kakaolu Pankek, Şekerpare, Kakaolu Kek | yanıt makul; kabul listesi "Tatlı" kategorisiyle sınırlı, Kakaolu Kek "Kek-Pasta" kategorisinde. **Etiket darlığı**, sistem hatası değil |
| gp05 | Glutensiz ve rafine şekersiz bir kek tarifi | Glutensiz Kek 2. sırada; ilk 10'da şekerli kurabiyeler | "rafine şekersiz" yalnızca toz şekeri dışlıyor; etiket tüm eklenen şekerleri dışlıyor |

## Düzeltme önerileri (genellenebilirliğe göre)

1. **Zarf-fiil olumsuzlaması:** "-madan/-meden" ekli fiiller ("koymadan", "yemeden", "eklemeden", "katmadan") olumsuzlama
   işareti olsun (şu an yalnızca "olmadan", "kullanmadan" listede). cp03, gp35. Her olumsuz istekte geçerli; düşük risk.
2. **Olumsuzlanan kategori sıfatı → grup dışlama:** "etli/tavuklu/balıklı olmasın" kategori isteği değil, hariç
   tutma olsun ("et yemiyorum" ile aynı mekanizma). cp25.
3. **Bilinmeyen sözcük reddinin daraltılması:** (a) durak ve dolgu sözcükleri ekli biçimleriyle tanınsın ("fikirleri",
   "doyurucu", "koymalık" gibi niteleyiciler); (b) kategori ya da hariç tutma sinyali varken tek bir bilinmeyen
   niteleyici sözcük reddi tetiklemesin. gm33, gp18, gp28. **Risk:** veride olmayan yemeklerin reddi (S6)
   zayıflayabilir; v1 ve iki kullanıcı setinde S6 ayrıca kontrol edilmeli.
4. **Yemek adı öbeği önceliği:** "X tarifi" ya da bir başlıktaki iki sözcüklü öbek ("krem karamel", "mantı",
   "cheesecake") malzeme eşlemesinden önce yemek adı olarak denensin; niteleyiciler ("fırınsız", "hamuru",
   "salçası az") başlık eşleşmesini düşürmesin. cp16, gm31, gp15, gm19.
5. **Çok tur:** (a) önceki turun kategorisi yeni tur yalnızca niteleyici/malzeme ekliyorsa taşınsın (gm35);
   (b) aktif tarif varken ayrıntı işaretli sorular ("kişilik", "derece", "ölçü") ek sözcüklerle de takip sayılsın
   (gm40, cp32).
6. **"Diyet" sözcüğü:** başka bir kategoriyle birlikteyse Zayıflama sert süzgeç olmasın, tercih olsun (gm20).
7. **Genel mutfak sorunu:** "neden … kalıyor / oluyor" biçimli sorun sorularında kapsam dışı notu (cp29). Dar
   kapsamlı; en sona bırakılabilir.

Etiket notları (etiketler dondu, değiştirilmedi): gm11 (Kek-Pasta kategorisindeki kakaolu kekler kabul listesinde
yok) ve gp05 (eklenen şeker tanımı) ölçümü sistemin aleyhine çeviriyor; düzeltmeler bunlara göre yapılmamalı.

Öneri: LLM'li ölçümün bu kodla (düzeltmelerden önce) bir kez alınması, düzeltmelerin LLM'li hatta etkisini ayırmak
için yararlı olur.

## Düzeltme sonrası (LLM'siz) — **geliştirme seti, kirli / iyimser**

2026-12-21. Düzeltmeler yukarıdaki önerilere göre ve havuz sorularından farklı örneklerle yazılan testlerle yapıldı;
havuzdaki belirli sorulara özel kural yok. Başlangıç kodu `pool-dev-baseline` etiketinde (5e8cbd2). Öneri 7 (genel
mutfak sorunu) kapsamı dar olduğu için yapılmadı; gm11 ve gp05'e göre ayar yapılmadı.

Yapılanlar:
1. **"-madan/-meden" olumsuzlama** ("koymadan", "eklemeden"); "pişirmeden önce" zaman bildirdiği için hariç (a69da42).
2. **Olumsuzlanan kategori sözcüğü dışlama**: "etli olmasın" → et grubu dışlanır, "çorba olmasın" → kategori
   isteği düşer; genel "mercimek" iki mercimek kanoniğini dışlar (a69da42).
3. **Bilinmeyen sözcük reddi (dar yol):** durak sözcükler ekli biçimleriyle tanınır ("fikirlerin" → fikir,
   "misafirlerim" → misafir); konuşma dolgusu ve kişi sözcükleri ("şöyle", "arkadaş", "çocuk") yemek adı adayı
   sayılmaz. Ret mantığının kendisi değiştirilmedi (kategori varken reddi kaldırmak gibi geniş değişiklik yapılmadı).
4. **Yemek adı öncelikli:** "X tarifi / yapmak istiyorum / yapacağım" kalıbındaki ad her niyette başlıkla
   eşlenir; "-sız" niteleyici ve kategori sözcüğü ad sayılmaz; tek sözcüğe düşmek için öbeğin diğer sözcükleri
   veride geçmeli (5c29061, 1096cc2). Ara ölçümde bu kural yokken "Japon sushi", "Meksika taco", "İtalyan
   carbonara" tek sözcüğe düşüp ret kaybediyordu; kural eklenince ret geri geldi.
5. **Çok tur:** niteleyici turlarda önceki kategori korunur; "kişilik/derece/ölçü" sorusu mutfak dolgu
   sözcükleriyle de takip sayılır; zaman sözcükleri ("dün", "yarın") yemek adı adayı değil (28060ba).
6. **"diyet"** başka bir kategoriyle birlikteyse Zayıflama sert süzgeç değil (a69da42).

| ölçüt | önce (5e8cbd2) | 1, 2, 4–6 sonrası | 3 dahil, son |
|---|---|---|---|
| nDCG@5 | 0,500 | 0,647 | **0,675** |
| MRR | 0,575 | 0,745 | **0,773** |
| beklenen davranış | %96,7 | %96,7 | **%98,3** |
| yanlış ret | %11,1 | %11,1 | **%7,4** |
| veride olmayan yemekte ret | %88,9 | %88,9 | %88,9 |
| kapsam dışı: uydurma yok / "veride yok" | %100 / %83,3 | %100 / %83,3 | %100 / %83,3 |
| hariç tutma ihlali | %3,8 | %0,2 | %0,2 |
| ilk 5'te doğru tarif olmayan soru (36 içinde) | 13 | — | 6 |

Kaynak kırılımı (son): Gemini nDCG@5 0,395 → 0,626; Copilot 0,463 → 0,592; ChatGPT 0,634 → 0,787. Kategori
(son): elimdeki malzemeler 0,783; yemek adı 0,634; istenmeyen malzeme ve diyet 0,361 → 0,731; belirsiz istek
0,667 → 1,000; çok turlu 0,000 → 0,468. Davranış hatası kalan tek soru cp29 ("Kekim hep içi çiğ kalıyo neden?";
öneri 7, yapılmadı). Tablolar: `reports/pool_dev_eval_table_fix1.md` (1, 2, 4–6), `pool_dev_eval_table_fix2.md` (son).

### Öteki setlerde kontrol (LLM'siz, kirli setler)

| set | ölçüt | önce | son | veride olmayan yemekte ret |
|---|---|---|---|---|
| v1 test (61) | nDCG@5 / MRR | 0,850 / 0,921 | 0,850 / 0,921 | S6 %100 → %100 |
| kullanıcı 1 (76) | nDCG@5 / davranış | 0,641 / %100 | 0,641 / %100 | S6 %100 → %100; kategori 5/5 → 5/5 |
| kullanıcı 2 (45) | nDCG@5 / davranış | 0,701 / %95,6 | 0,712 / %97,8 | S6 %100 → %100; kategori 2/3 → 3/3 (ratatouille) |

Önceki ölçümler: kullanıcı 1 `kullanici1_eval_table_fix5.md`, kullanıcı 2 `kullanici2_eval_table_fix1.md`; son: `kullanici1_eval_table_fix7.md`,
`kullanici2_eval_table_fix3.md`. Testler: 465.

## LLM'li, geliştirme seti (düzeltme sonrası kod) — **kirli / iyimser**

2026-12-21, kod 83e5b82 (düzeltmelerin hepsi dahil), Groq `qwen/qwen3.8-27b`. 51 soru sabah, kalan 9 soru öğleden sonra
aynı kod ve komutla (`eval_llm.py --labeled qwen/qwen3.8-27b --set pool_dev --tag _fix2`); biten sorular yeniden
ölçülmedi. Tablo: `reports/pool_dev_eval_table_fix2.md`; ham: `reports/llm_runs/pool_dev_fix2_qwen_qwen3.8-27b.jsonl`.
Düzeltme öncesi kodla LLM'li ölçüm yapılmadı.

| ölçüt | LLM'siz (düzeltme sonrası) | LLM'li (düzeltme sonrası) |
|---|---|---|
| nDCG@5 | 0,675 | **0,691** |
| MRR | 0,773 | 0,775 |
| beklenen davranış | %98,3 | %98,3 |
| yanlış ret | %7,4 | %14,8 (4/27; 2'si ölçüm yapaylığı, aşağıda) |
| veride olmayan yemekte ret | %88,9 | %88,9 |
| kapsam dışı: uydurma yok / "veride yok" | %100 / %83,3 | %100 / **%100** |
| hariç tutma ihlali | %0,2 | %0,5 |
| uydurma / geçersiz atıf | — | **0** (atıf doğruluğu %100, 29 LLM yanıtı) |
| ilk 5'te doğru tarif olmayan soru (36) | 6 | 5 |
| tur süresi p50 / p95 | 0,13 / 0,31 sn | 6,9 / 53 sn (Groq dakikalık sınırı) |
| API isteği / token | — | 114 / 110.857 |

Kaynak (LLM'li): Gemini nDCG@5 0,613, Copilot 0,603, ChatGPT 0,835. LLM'in en belirgin katkısı kapsam dışı
sorularda ("veride yok" %83 → %100) ve çok turlu konuşmada (nDCG@5 0,468 → 0,668); belirsiz istek kategorisinde
geriledi (1,000 → 0,333).

### LLM'li hatta kalan hatalar ve kök nedenler (düzeltme yapılmadı)

| id | soru | sonuç | olası kök neden | öneri |
|---|---|---|---|---|
| cp16, gm31 | Fırınsız cheesecake tarifi / mantı hamuru tarifi | yanıt doğru tarifi atıfla veriyor, ölçümde nDCG 0 ve "yanlış ret" | **ölçüm yapaylığı:** değerlendirme getiricinin sonuç listesini (`Turn.hits`) puanlar; başlıkla bulunan yemek yalnızca yanıt listesine eklenir | yemek adıyla eklenen tarif `Turn.hits`'e de eklensin (ya da ölçüm yanıt listesini kullansın); LLM'siz hatta da aynı etki var |
| gm19 | kısır tarifi ama salçası az olsun | yanıt Yumurtalı Kısır'ı veriyor; sonuç listesinde salçalı tarifler | aynı yapaylık + LLM normalizasyonu salçayı malzeme olarak taşıyor | yukarıdaki ile aynı |
| gm39 | hızlı bir makarna sosu | "bulunamadı (makarna sosu)" | LLM `dish_name`="makarna sosu" veriyor; başlıkta yok, yemek adı veto ediyor | yemek adı başlıkta yoksa ve içinde bilinen malzeme varsa (makarna) malzemeyle yeniden arama (mevcut `relax` gibi) |
| gm20 | şekersiz diyet tatlı önerir misin | "bulunamadı" | "diyet" yumuşatma kuralı yalnız ayrıştırıcıda; LLM'in verdiği kategoriler (Zayıflama + Tatlı) doğrudan kullanılıyor | aynı kural LLM kategorilerine de uygulansın (`_finish`) |
| gp18 | arkadaşlar gelecek, ortaya koymalık atıştırmalıklar | "bulunamadı" | LLM soruyu yeniden yazınca "atıştırmalık" eşanlamı (Hamur-İşi) kayboluyor; kategori yalnız LLM'in yazdığı cümleden çıkarılıyor | kategori, kullanıcının özgün mesajından da ayrıştırılsın |
| gp05 | Glutensiz ve rafine şekersiz kek | doğru tarif 1. sırada; hariç tutma ihlali | etiket tüm eklenen şekerleri dışlıyor (etiket notu; ayar yapılmamalı) | — |
| cp29 | Kekim hep içi çiğ kalıyo neden? | LLM'li hatta doğru (kapsam dışı) | — | — |

Davranış hatası LLM'li hatta tek: gm39 (beklenen yanıt ya da netleştirme, "bulunamadı" verildi).

## LLM'li hat düzeltmeleri ve ölçüm düzeltmesi (2026-12-21) — **geliştirme seti, kirli**

Her biri önce testle (`tests/test_llm_path_fixes.py`, havuz sorularından farklı örnekler):
1. **Ölçüm düzeltmesi:** yemek adıyla başa eklenen ya da öne alınan tarif artık `Turn.hits` listesinde de aynı
   sırada. Değerlendirme bu listeyi puanladığı için kullanıcının gördüğü sıra ölçülür.
2. **Veride olmayan yemek adında bilinen malzeme:** LLM `dish_name`'i başlıkta yoksa ve adın bütün sözcükleri veride
   geçiyorsa, adın içindeki malzemeyle yeniden aranır ("tavuk sosu" → tavuk); bir sözcük veride yoksa
   ("tavuklu ramen") yeniden arama yapılmaz, ret korunur.
3. **"diyet" yumuşatması LLM kategorilerinde de** (Zayıflama başka kategoriyle sert süzgeç değil).
4. **Kategori özgün mesajdan da:** LLM soruyu yeniden yazınca kaybolan eşanlamlı kategori ("atıştırmalık" →
   Hamur-İşi) kullanıcının mesajından eklenir.
5. **Kural ayrıştırıcı belirsiz derse netleştirme:** bağlamsız turda LLM bir kategori uydursa da kural ayrıştırıcı
   soruyu belirsiz buluyorsa ("Bugün ne yesek?") netleştirme sorulur.
6. **Ölçüm düzeltmesinin ortaya çıkardığı hata (düzeltildi):** "Bana **geleneksel** bir Özbek pilavı tarifi" sorusunda
   yemek adı yedeği baştaki "geleneksel" sıfatına düşüp "Geleneksel Kısır"ı başa alıyordu. Artık önce sondaki öbekler
   ("özbek pilavı"), sonra tek sözcükler denenir.

### Ölçüm düzeltmesinin etkisi (LLM'siz)

Davranış ve ret oranları değişmedi; değişen, puanlanan sıranın yanıtta görülen sıra olması. kullanıcı setlerinde bazı
yanıtlar zaten başlık eşleşmesiyle öne alınmış bir tarifle başlıyordu; bu artık ölçülüyor:

| set | ölçüt | önce (eski ölçüm) | sonra (yanıt sırası) | değişen sorular |
|---|---|---|---|---|
| v1 test (61) | nDCG@5 / MRR | 0,850 / 0,921 | 0,850 / 0,921 | v1 ölçümü getiriciyi doğrudan çağırır, asistan katmanını kullanmaz: değişmez |
| kullanıcı 1 (76) | nDCG@5 / MRR | 0,641 / 0,715 | **0,624 / 0,689** | a02_2 ("Kıymam var…" → Kıyma Paçası öne), a02_3 ve a04_4 (makarna sosu → Makarna Pizza öne), a05_4 |
| kullanıcı 2 (45) | nDCG@5 / MRR | 0,712 / 0,799 | **0,703 / 0,796** | b08_1 (revani → İrmikli Kek öne), b13_1 (tost → Ekmek öne) |
| Geliştirme yarısı (60) | nDCG@5 / MRR | 0,675 / 0,773 | **0,729 / 0,878** | cp16 cheesecake, gm31 mantı, gm19 kısır, gp15 krem karamel: doğru tarif artık ölçülüyor |

Ret kontrolü: veride olmayan yemekte ret kullanıcı 1 %100 → %100, kullanıcı 2 %100 → %100, geliştirme yarısı %88,9 → %88,9;
davranış uyumu kullanıcı 1 %100, kullanıcı 2 %97,8, geliştirme yarısı %98,3 (hepsi değişmedi). Geliştirme yarısında yanlış ret
%7,4 → %0. Testler: 473. Tablolar: `kullanici1_eval_table_fix8.md`, `kullanici2_eval_table_fix4.md`, `pool_dev_eval_table_fix3.md`.

kullanıcı setlerinde görünen düşüş, başlık eşleşmesiyle öne alınan tarifin kabul listesinde olmadığı yanıtlardır
(ör. "makarna sosu" → Makarna Pizza). Bu davranış eskiden de vardı, ölçülmüyordu; düzeltilmedi.

### LLM el kontrolleri (tek soru, 2026-12-21)

- "Akşama ne pişirsem ya?" → netleştirme (5 çalışıyor).
- "şekersiz diyet tatlı önerir misin" → Şekersiz Pekmezli Tatlı… (3 çalışıyor).
- "…ortaya koymalık atıştırmalıklar" → Patatesli Simit Böreği, Karışık Pizza (4 çalışıyor).
- "hızlı bir makarna sosu" → artık "bulunamadı" değil, ama sonuçlar makarnalı değil (Fırında Karnabahar, Soslu
  Tavuk). LLM bu kez `dish_name` vermedi; "sos" sözcüğü başlık eşleşmesine gidiyor. **Kısmen düzeldi.**
- LLM'li tam ölçüm yapılmadı.
