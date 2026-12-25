# Kullanıcının bağımsız seti — değerlendirme

Set: `data/eval/queries_kullanici1.jsonl` (76 kayıt, 15 kategori, 4 çok turlu) + onaylı etiketler
`queries_kullanici1_labels.jsonl`; ikisinin SHA-256'sı her çalıştırmada doğrulanır. Ölçüm `scripts/eval_llm.py --labeled`.
Bu sete göre kodda, sözlükte ya da eşiklerde **hiçbir ayar yapılmadı**; sonuçlar olduğu gibi.

## Sonuçlar: LLM'li ve LLM'siz yan yana (tek ölçüm)

- **LLM'siz:** 2026-12-08, kod 62a9274/47493de (kural tabanlı ayrıştırıcı + hibrit arama + kodla şablon yanıt; API yok).
- **LLM'li (qwen/qwen3.8-27b, Groq):** 2026-12-14.
  - a01_1 … a13_2 (63 soru): SOLID refactor **öncesi** kodla (çalışma 4708292 üzerinde başladı, aynı süreçte koştu), kullanıcının
    ilk Groq hesabının anahtarıyla.
  - a13_3 … a15_5 (13 soru): kota dolunca süreç durduruldu ve aynı komutla yeniden başlatıldı; SOLID refactor **sonrası**
    kodla (8612072), kullanıcının ikinci Groq hesabının anahtarıyla. Biten 63 soru diskten okundu, yeniden ölçülmedi.
  - Refactor davranışı değiştirmiyor: tüm testler ve v1 test ölçümü birebir aynı (hibrit nDCG@5 0,850, MRR 0,921).
- Bu sete göre kodda, sözlükte ya da eşiklerde hiçbir ayar yapılmadı.

| ölçüt | LLM'siz | LLM'li (qwen3.8-27b) |
|---|---|---|
| nDCG@5 | 0.545 | 0.539 |
| MRR | 0.612 | 0.616 |
| R@5 / P@5 | 0.547 / 0.497 | 0.533 / 0.487 |
| davranış uyumu (policy) | 67.1% | 72.4% |
| yanlış ret (cevaplanmalı soruda boş sonuç) | 20.7% | 17.2% |
| netleştirme sorularında getirici reddi (S5_ret) | 94.1% | 100.0% |
| veride olmayan yemeklerde getirici reddi (S6_ret) | 100.0% | 50.0% |
| hariç tutma ihlali | 0.0% | 0.0% |
| kapsam dışı: uydurma yok | 100.0% | 100.0% |
| kapsam dışı: "veride yok" dendi | 73.1% | 73.1% |
| kapsam dışı: genel öneri etiketi | 11.5% | 19.2% |
| atıf doğruluğu (sonuç setinde olan atıf) | — | 100.0% (0 uydurma atıf) |
| atıfsız LLM yanıtı | — | 15.0% (40 yanıtın 6'sı) |
| porsiyon/süre notu / ikame notu | — | 3/3 / 1/1 |
| API isteği / yeniden deneme / token | 0 | 137 / 9 / 145.635 |
| tur süresi p50 | 0,12 sn | 1,6 sn |
| tur süresi p95 | 0,26 sn | 867 sn — kota dolunca Groq'un 429 + ~14 dk bekleme isteği; model yanıtı 1–3 sn |

### Kategori bazında (ilk 15 sütun LLM'siz, sonraki 15 LLM'li)

| ölçüt | LLM'siz A01 (Malzemeye göre yemek önerisi) | LLM'siz A02 (Eksik malzemeyle tarif önerisi) | LLM'siz A03 (İstenmeyen malzemeler) | LLM'siz A04 (Yazım hataları ve günlük konuşma dili) | LLM'siz A05 (Doğrudan tarif isteme) | LLM'siz A06 (Veri setinde bulunmayan yemekler) | LLM'siz A07 (Belirsiz ve genel istekler) | LLM'siz A08 (Kategori ve malzemeye göre tarif) | LLM'siz A09 (Takip soruları ve konuşma devamlılığı) | LLM'siz A10 (Tarif hakkında ek bilgi isteme) | LLM'siz A11 (Malzeme değiştirme ve alternatifler) | LLM'siz A12 (Zaman ve pratiklik odaklı istekler) | LLM'siz A13 (Pişirme yöntemi ve mutfak ekipmanı) | LLM'siz A14 (Beslenme tercihlerine göre tarif) | LLM'siz A15 (Menü ve birden fazla yemek önerisi) | LLM'li  A01 (Malzemeye göre yemek önerisi) | LLM'li  A02 (Eksik malzemeyle tarif önerisi) | LLM'li  A03 (İstenmeyen malzemeler) | LLM'li  A04 (Yazım hataları ve günlük konuşma dili) | LLM'li  A05 (Doğrudan tarif isteme) | LLM'li  A06 (Veri setinde bulunmayan yemekler) | LLM'li  A07 (Belirsiz ve genel istekler) | LLM'li  A08 (Kategori ve malzemeye göre tarif) | LLM'li  A09 (Takip soruları ve konuşma devamlılığı) | LLM'li  A10 (Tarif hakkında ek bilgi isteme) | LLM'li  A11 (Malzeme değiştirme ve alternatifler) | LLM'li  A12 (Zaman ve pratiklik odaklı istekler) | LLM'li  A13 (Pişirme yöntemi ve mutfak ekipmanı) | LLM'li  A14 (Beslenme tercihlerine göre tarif) | LLM'li  A15 (Menü ve birden fazla yemek önerisi) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| nDCG@5 | 0.844 | 0.500 | 0.667 | 0.500 | 0.488 | 1.000 | — | 0.694 | 0.404 | — | — | 1.000 | 0.463 | 0.129 | — | 0.871 | 0.500 | 0.446 | 0.500 | 0.434 | 1.000 | — | 0.800 | 0.170 | — | — | 1.000 | 0.463 | 0.373 | — |
| policy | 80.0% | 40.0% | 40.0% | 40.0% | 100.0% | 100.0% | 40.0% | 100.0% | 50.0% | 57.1% | 60.0% | 100.0% | 40.0% | 80.0% | 80.0% | 80.0% | 40.0% | 40.0% | 80.0% | 80.0% | 60.0% | 100.0% | 100.0% | 75.0% | 71.4% | 80.0% | 80.0% | 80.0% | 60.0% | 60.0% |
| false_reject | 0.0% | 50.0% | 33.3% | 50.0% | 0.0% | 0.0% | — | 0.0% | 100.0% | — | — | — | — | 0.0% | — | 0.0% | 50.0% | 33.3% | 25.0% | 20.0% | 0.0% | — | 0.0% | 0.0% | — | — | — | — | 0.0% | — |
| excl_violation | — | — | 0.0% | — | — | — | — | — | — | — | — | — | — | 0.0% | — | — | — | 0.0% | — | — | — | — | — | — | — | — | — | — | 0.0% | — |

### Kategori bazlı kalan hatalar (LLM'li hat; ayar yapılmadı)

- **1–4. Malzeme soruları:** tek malzemeli ve konuşma dilli sorular hâlâ reddediliyor ("Kıymam var, yanına birkaç malzeme
  alabilirim", "Evde makarna var… sos", "evde makarna war"); tek malzeme güven sinyali vermiyor. "Evde ne varsa…",
  "Balık yemek istemiyorum, elimdeki malzemelerle…" netleştirme yerine "bulunamadı" şablonu aldı.
- **3. "Soğan sevmiyorum":** LLM niyeti kategori sandı, sonuç boş döndü (beklenen: soğansız tarifler).
- **5. "Fırında tavuk patates nasıl yapılır?":** LLM'li hatta reddedildi (LLM'siz hatta doğruydu).
- **6. Veride olmayan yemekler:** sushi ve taco için getirici reddetmedi (S6_ret %50); LLM yanıtta "tarif bulunmamaktadır"
  dedi ve uydurmadı, ancak altta ilgisiz "kaynak tarifler" listesi (ör. sushi için Ege Çöp Şiş) gösterildi —
  kesin ret şablonu beklendiği için ihlal sayıldı.
- **9. Takip soruları:** "Fırında patatesli tavuk" → "üzerinin kızarması" turunda yanıt "Fırında Patatesli **Et** Yemeği"ne
  dayandı (yanlış tarif); "Mercimek çorbası" → "Blender kullanmadan" yanıtında genel öneri etiketi yok.
- **10–11. Bağlamsız "bu tarif" soruları:** bir kısmı netleştirme yerine "bulunamadı" aldı (ölçü birimi, sadeleştirme,
  "bu tarifte tavuk yerine kıyma").
- **12–15. Kapsam dışı (süre, ekipman, diyet, menü):** uydurma yok, ama yanıtların bir kısmı tarif listesi verip
  "veride yok" ya da "genel öneri" demeden geçti (düdüklü kuru fasulye, glutensiz tatlı, "et yemiyorum", "pilavın yanına").

### Özet

LLM normalizasyonu bu bağımsız sette getirme kalitesini artırmadı (nDCG@5 0,545 → 0,539) ama davranış uyumunu
(%67 → %72), netleştirme reddini ve genel öneri etiketini iyileştirdi; veride olmayan yemeklerde getirici reddini
düşürdü (%100 → %50). Her iki hatta da uydurma atıf ve hariç tutma ihlali yok. v3'teki LLM kazancı (nDCG@5 +0,12) bu
sette görülmedi: v1–v3 setlerinin bu oturumda yazılmış olmasının iyimserliği burada açıkça görünüyor.

## Düzeltme sonrası (KİRLİ — iyimser)

Kullanıcı "önce görünür hataları düzelt" dedi; düzeltmeler bu setteki hatalar görülerek yapıldı. Bu yüzden aşağıdaki
yeniden ölçümler **iyimserdir** ve bağımsız ölçüm yerine geçmez. Eşikler sayısal olarak ayarlanmadı; genel kurallar
yazıldı ve her biri birim testli. Düzeltmeler: 98f3216 (yemek adı sözcük sınırı: taco/'Topçata', 'fırında tavuk
patates'), 8dddcc6 (ret yanıtında ilgisiz kaynak yok), 494e6db (tek malzeme / yalnız hariç tutma), 9af3e5f (takipte aktif
tarif = en iyi başlık), 9900246 (kapsam dışı notları kodla), beacaef (bağlamsız 'bu tarif' → netleştirme).
v1 test bölümü değişmedi (hibrit nDCG@5 0,850, MRR 0,921); 301 test geçiyor.

### LLM'siz hat, tüm set (kirli)

| ölçüt | önce | sonra (kirli) |
|---|---|---|
| nDCG@5 | 0.545 | 0.613 |
| MRR | 0.612 | 0.676 |
| davranış uyumu | 67.1% | 84.2% |
| yanlış ret | 20.7% | 10.3% |
| netleştirme reddi / veride olmayan reddi | 94.1% / 100% | 100% / 100% |
| kapsam dışı: uydurma yok / "veride yok" / genel öneri etiketi | 100% / 73.1% / 11.5% | 100% / 96.2% / 38.5% |
| hariç tutma ihlali | 0.0% | **5.9%** (gerileme: "Et yemiyorum" — kural tabanlı ayrıştırıcı 'yemiyorum'u olumsuzlama saymıyor; önceden sonuç boş dönüyordu, şimdi etli tarifler dönüyor) |

Kalan LLM'siz hatalar: belirsiz istekler hâlâ "bulunamadı" alıyor (a01_5, a04_5, a07_2/3/5, a10_5/7 — niyet tespiti),
"war" gibi yazım hataları bilinmeyen sözcük reddini tetikliyor (a04_4), "tavuk gogsuyle" (a04_3), "Balık yemek
istemiyorum…" (a03_3), takip sorusu a09_3.

### LLM'siz hat, ikinci düzeltme turu (KİRLİ — iyimser, 2026-12-15)

Düzeltmeler: fa6cb76 (olumsuzlama 'yemiyorum/yemem/sevmem/istemem' + kategori düzeyinde hariç tutma: 'et' → et, tavuk,
balık, deniz ürünü, şarküteri), 12b0e7e (belirsiz istekte netleştirme), 9c997fc (konuşma dili yazımları: 'war' → 'var').
v1 test bölümü değişmedi (hibrit nDCG@5 0,850, MRR 0,921); 326 test. LLM'li ölçüm yapılmadı (Groq kotası).

| ölçüt | ilk (bağımsız) | 1. düzeltme (kirli) | 2. düzeltme (kirli) |
|---|---|---|---|
| nDCG@5 | 0.545 | 0.613 | 0.629 |
| MRR | 0.612 | 0.676 | 0.689 |
| davranış uyumu | 67.1% | 84.2% | 92.1% |
| yanlış ret | 20.7% | 10.3% | 6.9% |
| hariç tutma ihlali | 0.0% | 5.9% | 0.0% |
| kapsam dışı: "veride yok" / genel öneri | 73.1% / 11.5% | 96.2% / 38.5% | 96.2% / 38.5% |

Kalan (LLM'siz): a03_3 "Balık yemek istemiyorum, elimdeki malzemelerle…" (beklenen netleştirme; hariç tutma artık
doğru ama tarif listesi dönüyor), a04_3 "tavuk gogsuyle" (ek almış yazım hatası eşlenmiyor), a04_5 ve a07_3 (belirsiz
cümlede veride geçmeyen bir sözcük 'bulunamadı'yı tetikliyor), a09_3 takip sorusu, a11_3 bağlamsız ikame.

### Kart düzeltmesi sonrası LLM'li ve LLM'siz yeniden ölçüm (KİRLİ — iyimser, 2026-12-15)

Ölçüm `scripts/eval_llm.py --labeled qwen/qwen3.8-27b --tag _kartfix` (`reports/kullanici1_eval_table_kartfix.md`, ham
çıktılar `reports/llm_runs/kullanici1_kartfix_*.jsonl`). Kod: 97aee13 (tarif kartı malzeme/yapılış sütunları düzeltildi)
ve sonrası; bu setteki hatalar görülerek yapılan düzeltmeler dahil (8b2e0b1 "X yapmak istiyorum", 1a027d9 atıfsız
yapılış sorusu). Sonuçlar bu yüzden **kirli/iyimser**dir. **İlk LLM'li ölçüm (0,539) hatalı bağlamla alınmıştı:**
LLM'e "malzemeler:" satırında yapılış metninin tamamı, "yapılış:" satırında kanonik malzemeler gidiyordu.
LLM'li hat iki Groq hesabıyla koştu: ilk anahtarın günlük kotası 54. soruda doldu, kalan 22 soru ikinci anahtarla
aynı komutla devam etti (biten sorular yeniden ölçülmedi).

| ölçüt | LLM'li, ilk (bağımsız, hatalı bağlam) | LLM'siz, 2. düzeltme (kirli) | LLM'siz, bugün (kirli) | LLM'li, bugün (kirli) |
|---|---|---|---|---|
| nDCG@5 | 0.539 | 0.629 | 0.641 | 0.619 |
| MRR | 0.616 | 0.689 | 0.715 | 0.689 |
| davranış uyumu | 72.4% | 92.1% | 94.7% | 94.7% |
| yanlış ret | 17.2% | 6.9% | 0.0% | 0.0% |
| veride olmayan yemekte getirici reddi (S6_ret) | 50.0% | 100.0% | 100.0% | 75.0% |
| uydurma atıf | 0 | — | — | 0 (atıf doğruluğu %100) |
| kapsam dışı: "veride yok" / genel öneri | 73.1% / 19.2% | 96.2% / 38.5% | 96.2% / 38.5% | 100% / 46.2% |
| hariç tutma ihlali | 0.0% | 0.0% | 0.0% | 0.0% |
| token / istek | 145.635 / 137 | 0 | 0 | 124.232 / 136 |

Yorum:
- Kirli sette bile LLM'li hat getirmede LLM'siz hattı geçmiyor (nDCG@5 0,619 / 0,641). Davranış uyumu aynı (%94,7).
  LLM'in katkısı yine yanıt metninde: kapsam dışı sorularda "veride yok" %100, genel öneri etiketi %46,2.
- İlk LLM'li ölçüme göre büyük artış (0,539 → 0,619, uyum %72,4 → %94,7) kart düzeltmesiyle bu setteki hatalara göre
  yapılan düzeltmelerin toplamıdır; ikisi ayrıştırılamaz.

Dikkat çeken örnekler (LLM'li, bugün):
- a06_1 "Japon sushi tarifi": yanıt "veride yok" dedi (uydurma yok) ama getirici reddetmedi ve metin ilgisiz üç tarifi
  sayıyor (Ege Çöp Şiş, Eli Böğründe, Beyti Kebabı). S6_ret %75'in nedeni bu.
- a03_3 "Balık yemek istemiyorum, elimdeki malzemelerle…": iki hatta da "Bal Kabağı Sote", "Balkız Tatlısı" gibi
  tarifler döndü (beklenen: netleştirme). "balık" sözcüğü başlık benzerliğinde "bal…" başlıklarını çekiyor.
- a09_3 "Fırında patatesli tavuk" → "üzerinin kızarması": LLM'li hat hâlâ "Fırında Patatesli Et Yemeği"ne dayanıyor
  (yanlış tarif). Yanıt artık "metin kesintiye uğruyor, bu bilgiyi veremem" diyor: yapılış metni bağlamda 500
  karaktere kırpılıyor (eski hatalı bağlamda tüm metin "malzemeler" satırında gidiyordu).
- a05_4 "Fırında tavuk patates nasıl yapılır?": LLM'li hat "bu tarif listede yok" deyip benzer tarifleri sıraladı
  (beklenen: yanıt). a14_3 "Şekersiz kek": "şekersiz kek adında tarif yok" deyip Glutensiz Kek önerdi.
- a06_3 "Tiramisu": veride var (etiket "answer"); LLM'li hat veriden doğru yanıt verdi.

### Ölçümden sonraki düzeltmeler — LLM'siz yeniden ölçüm (KİRLİ — iyimser, 2026-12-15)

Düzeltmeler (her biri birim testli; v1 test hibrit nDCG@5 0,850 değişmedi):
- 7c64270: olumsuzlanan grup sözcüğü ("balık yemek istemiyorum") arama sözcüğü olmaz ("Bal Kabağı", "Balkız Tatlısı"
  gelmez); "elimdeki malzemelerle / malzemeleri saysam / ne varsa" deyip malzeme saymayan istekte malzemeler sorulur.
- 4fbc827, f866d2d: güçlü başlık eşleşmesi (≥ 0,8) getirici sonuçlarında olmasa da başa eklenir ve aktif tarif olur;
  başlık eşlemesi LLM'in eklediği kategoriyle ('tavuk' -> 'Et') süzülmez (a09_3).
- e51f6bf: takip sorusunda aktif tarifin yapılışı 4000 karaktere kadar tam gider (önce 500).
- 17c8b68, bbe27b5: "veride yok" yanıtında yalnızca yemek adıyla ilgili, atıflı tarifler "benzer" olarak kalır; yoksa
  şablon döner (sushi -> ilgisiz tarif sayılmaz). İstemde: ad birebir değilse de aynı yemeğin tarifi verilir (a05_4).

LLM'siz hat, tüm set (`reports/kullanici1_eval_table_fix3.md`): nDCG@5 0,641, MRR 0,715 (değişmedi), davranış uyumu
%94,7 → **%96,1**, netleştirme reddi %94,1 → %100, yanlış ret %0, hariç tutma ihlali %0. Kalan: a04_5 ve a07_3
(belirsiz cümle 'bulunamadı' alıyor), a11_3 (bağlamsız ikame).

LLM'li tam ölçüm yapılmadı (Groq kotası). Tek soruluk el kontrolleri (gerçek Groq, toplam ~30K token):
- a09_3: "Fırında patatesli tavuk yapmak istiyorum" -> "Fırında Patatesli Tavuk İncik" (önce Et Yemeği); takip
  soruları bu tarife bağlanıyor. "Kaç derecede?" sorusu tam yapılışla "180 dereceli" yanıtını aldı (önce "yok").
- a05_4: "Fırında tavuk patates nasıl yapılır?" -> "Fırında Tavuk But" tarifiyle yanıt (önce "bu adda tarif yok").
- a06_1: sushi -> "veri setimde bulamadım (sushi)" şablonu; ilgisiz tarif sayılmıyor.
- a14_3: "Şekersiz bir kek tarifi var mı?" düzelmedi: LLM "şekersiz kek yok" diyor; veride şekersiz kek yok,
  diyet etiketi de yok (beklenen yanıt etiketi tartışmalı). Basit bir düzeltme bulunmadı.

### Kalan LLM'siz hatalar — yeniden ölçüm (KİRLİ — iyimser, 2026-12-15)

Düzeltme 0b0c114 (birim testli; v1 test hibrit nDCG@5 0,850 değişmedi): konuşma dili sözcükleri ("hiç bi fikrim
yok", "canım … çekti", "istediğimi bilmiyorum") yemek adı adayı sayılmaz; konuşmada tarif yokken ikame sorusu
("X yerine Y", "Y kullansam olur mu") hangi tarifin kastedildiğini sorar.

LLM'siz hat, tüm set (`reports/kullanici1_eval_table_fix4.md`): davranış uyumu %96,1 → **%100** (a04_5, a07_3, a11_3
düzeldi), kapsam dışı "veride yok" %96,2 → %100; nDCG@5 0,641 ve MRR 0,715 aynı. Kapsam dışı genel öneri etiketi
%38,5 → %30,8 düştü: bağlamsız ikame soruları artık ikame notlu tarif listesi yerine netleştirme alıyor. Bu sonuç
setteki hatalar görülerek elde edildi; bağımsız bir sette aynı uyum beklenmemeli.

### Kullanıcı 2 hatalarından sonra yapılan genel iyileştirmeler — yeniden ölçüm (KİRLİ, 2026-12-16)

kullanıcı 2 setinin hata türlerine göre yapılan iyileştirmelerden sonra (diyet dışlaması, eşanlamlılar, düzenleme mesafesi,
yöntem takibi, zorunlu netleştirme, ana malzemeyle yeniden arama; ayrıntı `reports/kullanici2_set_eval.md`) bu set
LLM'siz yeniden ölçüldü (`reports/kullanici1_eval_table_fix5.md`): nDCG@5 0,641, MRR 0,715, davranış uyumu %100, yanlış
ret %0. Önceki ölçümle aynı. Ara ölçümde görülen iki gerileme ("Mole" → jöle, "türlü" → turşu yanlış eşleşmesi)
kısa sözcükte harf değişimi yasaklanarak giderildi.
