# Havuz test yarısı (pool_test) — bağımsız, tek ölçüm

**Durum: temiz, bağımsız, tek ölçüm.** Bu sorular sistemle hiç çalıştırılmadan etiketlendi. Etiketlemeden önce kod
`pool-test-code` (7cfaaca) git etiketiyle sabitlendi; ölçüm bu kodla yapıldı (`src/` farkı yok). Sonuçlara göre kodda,
sözlükte, istemde ya da eşiklerde hiçbir ayar yapılmadı.

- Sorular `data/eval/pool_test.jsonl` (60; Gemini, Copilot ve ChatGPT'den 20'şer; bölme `docs/havuz_bolme.md`).
- Etiketler `data/eval/pool_test_labels.jsonl`: veritabanı kurallarıyla önerildi, 2026-12-21'de elle onaylandı
  ("Test etiketleri tamam"), donduruldu (7b6452c, `daead7e5…`). Gözden geçirme: `reports/pool_test_review.md`.
- Komut: `scripts/eval_llm.py --labeled qwen/qwen3.8-27b --set pool_test`. Tablo: `reports/pool_test_eval_table.md`.
  Ham sonuçlar: `reports/llm_runs/pool_test_rules.jsonl`, `reports/llm_runs/pool_test_qwen_qwen3.8-27b.jsonl`.
- **LLM'siz:** 2026-12-21, 60/60 tek seferde.
- **LLM'li (Groq qwen/qwen3.8-27b):** 2026-12-21. 51 soru ilk anahtarla; günlük istek sınırı dolunca durduruldu,
  kalan 9 soru ikinci anahtarıyla aynı kod ve komutla ölçüldü. Biten sorular yeniden ölçülmedi.

## Özet

| ölçüt | LLM'siz | LLM'li |
|---|---|---|
| nDCG@5 (44/60 soru) | **0,578** | **0,544** |
| MRR | 0,621 | 0,690 |
| R@5 / P@5 | 0,593 / 0,505 | 0,523 / 0,436 |
| beklenen davranış | %98,3 (59/60) | **%100** |
| yanlış ret (27 yanıtlanacak soru) | %11,1 | %3,7 |
| netleştirme sorularında getirici reddi (4) | %100 | %100 |
| veride olmayan yemekte ret (6) | %100 | %100 |
| kapsam dışı: uydurma yok / "veride yok" dendi (23) | %100 / %78,3 | %100 / %87,0 |
| hariç tutma ihlali (ilk 10 sonuç; tarif) | 18/146 sonuç, 3/17 soru (ölçüt %1,0 = 19/1982 çift) | 17/111 sonuç, 3/17 soru (ölçüt %1,6 = 17/1082 çift) |
| uydurma / geçersiz atıf | — | **0** (atıf doğruluğu %100; 33 LLM yanıtında atıfsız %6,1) |
| tur süresi p50 / p95 | 0,15 / 0,46 sn | 2,9 / 58 sn (Groq dakikalık sınırı) |
| API isteği / yeniden deneme / token | 0 | 121 / 5 / 112.835 |

## Geliştirme yarısı ve kullanıcı 2 ile karşılaştırma

| set | durum | LLM'siz nDCG@5 / MRR / davranış | LLM'li nDCG@5 / MRR / davranış |
|---|---|---|---|
| kullanıcı 2 (45) | bağımsız, tek ölçüm (c89ca89) | 0,461 / 0,481 / %86,7 | 0,635 / 0,734 / %93,3 |
| Havuz geliştirme (60), düzeltme öncesi | bağımsız ilk ölçüm (5e8cbd2) | 0,500 / 0,575 / %96,7 | ölçülmedi |
| Havuz geliştirme (60), düzeltme sonrası | **kirli / iyimser** | 0,729 / 0,878 / %98,3 | 0,691 / 0,775 / %98,3 (ölçüm düzeltmesinden önce) |
| **Havuz test (60)** | **bağımsız, tek ölçüm** | **0,578 / 0,621 / %98,3** | **0,544 / 0,690 / %100** |

- Geliştirme yarısında görülen düzeltme sonrası sonuçlar test yarısında **tekrar etmedi**: LLM'siz nDCG@5 0,729 →
  0,578. Düzeltme öncesi geliştirme ölçümüne (0,500) göre ise test sonucu daha iyi. Düzeltmelerin bir kısmı genellendi,
  bir kısmı geliştirme setine özgü kaldı.
- Davranış (doğru tepki: yanıt / ret / netleştirme / "veride yok") güçlü ve tutarlı: test yarısında LLM'li %100,
  LLM'siz %98,3; veride olmayan yemeklerin hepsi reddedildi, kapsam dışı sorularda uydurma yok.
- LLM'li hat getirmede LLM'siz hattan **iyi değil**: nDCG@5 0,544 / 0,578. MRR daha yüksek (0,690 / 0,621) ve yanlış
  ret daha düşük (%3,7 / %11,1); yani LLM doğru tarifi daha sık ilk sıraya koyuyor ama ilk 5'in geri kalanı daha
  zayıf. kullanıcı 2'deki LLM üstünlüğü (0,635 / 0,461) bu sette görülmedi.

## Kategori ve kaynak kırılımı

| kategori | soru | nDCG@5 LLM'siz | nDCG@5 LLM'li | davranış LLM'siz | davranış LLM'li | yanlış ret LLM'siz / LLM'li |
|---|---|---|---|---|---|---|
| 1. Elimdeki malzemeler | 10 | 0,635 | 0,686 | %90 | %100 | %20 / %10 |
| 2. Yemek adıyla tarif | 6 | 0,833 | 0,683 | %100 | %100 | %0 / %0 |
| 3. Veride olmayan yemek | 6 | — | — | %100 | %100 | — |
| 4. İstenmeyen malzeme ve diyet | 20 | 0,464 | 0,459 | %100 | %100 | %0 / %0 |
| 5. Belirsiz istek | 6 | 1,000 | 1,000 | %100 | %100 | %0 / %0 |
| 6. Çok turlu konuşma | 5 | 0,463 | 0,403 | %100 | %100 | %0 / %0 |
| 7. Kapsam dışı soru | 3 | — | — | %100 | %100 | — |
| 8. Pişirme bilgisi, süre ve porsiyon | 4 | 0,467 | 0,281 | %100 | %100 | %50 / %0 |

| kaynak | nDCG@5 LLM'siz / LLM'li | MRR LLM'siz / LLM'li | yanlış ret LLM'siz / LLM'li |
|---|---|---|---|
| Gemini (gm, 20) | 0,737 / 0,619 | 0,785 / 0,712 | %0 / %0 |
| Copilot (cp, 20) | 0,499 / 0,344 | 0,562 / 0,531 | %28,6 / %14,3 |
| ChatGPT (gp, 20) | 0,524 / 0,691 | 0,541 / 0,842 | %9,1 / %0 |

## Dikkat çeken örnekler

1. **gp03 "ya bişey sorcam evde ıspanak var ama hiç bi fikrim yok ne yapsam":** LLM'siz hat "bulunamadı" dedi
   (tek davranış hatası; konuşma dili dolgusu yemek adı sanıldı), LLM'li hat ıspanaklı tarifleri getirdi (nDCG 0,85).
2. **cp06 "Tavuk sote tarifi lazım acil":** LLM'siz hat tavuk sote tariflerini ilk sıraya koydu (nDCG 1,0); LLM'li
   hatta ilk sırada "Tencerede Sebzeli Tavuk Yemeği" (nDCG 0). LLM'in yeniden yazdığı sorgu yemek adını zayıflatıyor.
3. **gm09 "karnıyarık tarifi verirmisin ama patlıcanları kızartmadan":** LLM'siz hat karnıyarıkları getirdi
   (0,87); LLM'li hat "bulunamadı" dedi, sonuç listesinde "Kabak Kızartması", "Karnabahar Kızartması".
4. **gp04 "Et kullanmadan doyurucu bir akşam yemeği":** LLM'siz hattın ilk sonucu "Doyuran Pasta" (0,17); LLM'li hat
   Etsiz Kuru Fasulye ve Nohut Yemeği'ni getirdi (0,87).
5. **gm37 "kalori hesabı yapıyorum 300 kalorilik öğle yemeği":** LLM'li hat Zayıflama kategorisinden "Yeşil Kahve",
   "Göbek Yağlarını Eriten Salatalık Çayı"nı önerdi; kalori bilgisinin veride olmadığını söyledi, uydurmadı. Etiket
   kategoriyi kabul ettiği için nDCG 1,0, ama öneri öğle yemeği değil.
6. **Diyet soruları** (laktozsuz tatlı, omega-3, ketojenik): iki hatta da "bulunamadı"; uydurma yok, ama kabul
   listesindeki uygun tarifler de önerilmedi.

## Sınırlamalar

- 60 soru, kategori başına 3–20 soru; kategori sonuçları gürültülü.
- Etiketler veritabanı kurallarıyla yaklaşık hesaplandı; tartışmalı 18 madde `reports/pool_test_review.md`'de.
- Sorular üç yapay zekâ aracından toplandı, gerçek kullanıcı soruları değil.

## Zayıf alan düzeltmeleri sonrası (LLM'siz) — **kirli / iyimser**

Yukarıdaki bağımsız sonuçlar (3402c42) projenin ana sonucu olarak kalır. Ölçümden sonra (2026-12-21) geliştirme ve
test yarısının hata türlerine göre genel düzeltmeler yapıldı; her biri önce testle, havuz sorularından farklı
örneklerle. Bu yüzden aşağıdaki test yarısı sayıları **kirlidir**.

1. **Sağlık ve diyet sözcükleri yemek adı değil:** "intoleransım", "omega-3 açısından zengin", "ketojenik",
   "kalori", "çölyak", "alerji" bilinmeyen yemek adı sayılıp "bulunamadı" tetiklemez; diyet notu (diyet uygunluğu
   veride işaretli değil) keto, omega, alerji, intolerans, çölyak ve diyabeti de kapsar.
2. **"X alerjim var" dışlamadır:** önündeki malzeme hariç tutulur ("fıstığa alerjim var").
3. **LLM'li hatta yemek adı korunur:** LLM adı veride olmayan bir ada çevirirse ("kızartmasız karnıyarık"), mesajdaki
   ve başlıkta doğrulanan ad kullanılır. Doğrulanmış ad sonuçların hiçbirinde yoksa, adın geçtiği başlıklardan ada en
   benzeyeni öne alınır (`TitleMatcher.dish_recipe`; "tavuk sote" → "Taze Soğanlı Tavuk Sote", trigram benzerliği tek
   başına "Tavuk Pane"yi seçiyordu).
4. **Önceki düzeltmenin yan etkisi giderildi:** "-madan/-meden" yalnızca ekleme/kullanma/yeme fiillerinde olumsuzlama
   ("eklemeden", "yemeden"); pişirme fiilleri ("patlıcanları kızartmadan") malzemeyi yanlışlıkla dışlıyordu, artık dışlamıyor.
5. **Tek sözcük yedeği sırası:** sondaki öbek, sonra sağdan sola (Türkçede baş sözcük sonda: "ev yapımı lahmacun" →
   lahmacun); son sözcük iyelikliyse ("mantı hamuru") en sona; öbekte kategori sözcüğü varsa ("nohutla farklı bir
   çorba") tek sözcüğe düşülmez. Ara ölçümde "ev **yapımı** lahmacun" → "Ev Yapımı Ekmek" ve "mercimekle farklı bir
   çorba" → "Mercimek Fava" yan etkileri görüldü ve giderildi.

| set | ölçüt | önce | sonra | veride olmayan yemekte ret | davranış |
|---|---|---|---|---|---|
| v1 test (61) | nDCG@5 / MRR | 0,850 / 0,921 | 0,850 / 0,921 | %100 → %100 | — |
| kullanıcı 1 (76) | nDCG@5 / MRR | 0,624 / 0,689 | 0,624 / 0,689 | %100 → %100 | %100 → %100 |
| kullanıcı 2 (45) | nDCG@5 / MRR | 0,703 / 0,796 | 0,735 / 0,827 | %100 → %100 | %97,8 → %97,8 |
| Havuz geliştirme (60) | nDCG@5 / MRR | 0,729 / 0,878 | 0,729 / 0,878 | %88,9 → %88,9 | %98,3 → %98,3 |
| **Havuz test (60)** | nDCG@5 / MRR | 0,578 / 0,621 (bağımsız) | **0,638 / 0,689 (kirli)** | %100 → %100 | %98,3 → %98,3 |

Test yarısında değişen sorular: laktozsuz tatlı, omega-3 ve ketojenik kahvaltı artık "bulunamadı" yerine uygun
tariflerle ve diyet notuyla yanıtlanıyor (her biri nDCG 0 → 1); cevizsiz baklava 0,88 → 0,92; "karnıyarık … kızartmadan"
0,87 → 0,47 (Karnıyarık yine ilk sırada; patlıcan artık yanlışlıkla dışlanmadığı için 2. sırada patlıcanlı başka bir
tarif). kullanıcı 2'de ratatouille sorusu Ratatuy'u buluyor (0 → 1).

LLM el kontrolleri (tek soru): "Tavuk sote tarifi lazım acil" → Taze Soğanlı Tavuk Sote ilk sırada (önce Tencerede
Sebzeli Tavuk Yemeği); "karnıyarık … kızartmadan" → Karnıyarık (önce "bulunamadı"); laktozsuz tatlı → süt ürünsüz
tatlılar ve diyet notu; yumurtasız brownie → "bulunamadı" (veride yok, etiket kabul ediyor). LLM'li tam ölçüm yapılmadı.
Testler: 491. Tablolar: `kullanici1_eval_table_fix9.md`, `kullanici2_eval_table_fix5.md`, `pool_dev_eval_table_fix4.md`,
`pool_test_eval_table_fix1.md`.

## Hariç tutma denetimi, düzeltme sonrası (kirli / iyimser; 2026-12-23)

Temiz sonuç yukarıda (18/146 ve 17/111 sonuç). Bugünkü kodla, hariç tutma etiketli bütün sorularda yeniden denetlendi
(`scripts/eval_exclusions.py`, `reports/exclusion_check_*.md`). LLM'siz ilk denetimde 7 sette 25 ihlal vardı, hepsi
"dışlama algılanmamış": "-sız" ekli grup sözcüğü (etsiz, şekersiz), olumsuzlanan şekerin yalnız toz şekere gitmesi,
"çölyak"ın tanınmaması. Genel kurallarla düzeltildi (4f5fe03).

| set (LLM'siz) | sözlüğe göre ihlalli sonuç / sonuç | ihlalli soru / soru |
|---|---|---|
| kullanıcı 1 | 0/50 | 0/7 |
| kullanıcı 2 | 0/50 | 0/5 |
| pool_dev | 0/110 | 0/11 |
| pool_test | 0/166 | 0/17 |
| DeepSeek | 0/40 | 0/5 |
| v2 | 0/71 | 0/8 |
| v3 | 0/80 | 0/8 |

LLM'li (yalnızca pool_test'in 17 hariç tutma sorusu, ~34 Groq isteği): sözlüğe göre **1/140 sonuç, 1/17 soru**. Kalan ihlal gp04
("Et kullanmadan doyurucu bir akşam yemeği"): Lepe Yemeği'nde tavuk suyu. Neden: "et" grubu (proje kararı,
2026-12-08: et, tavuk, balık, deniz ürünü, şarküteri) et/tavuk suyunu içermiyor, etiket ise içeriyor; grup kararı
değiştirilmedi. Bu 17 soruda LLM'li davranış: 9 yanıt, 8 "veride yok"; temiz koşuya göre cp28 yanıttan "veride yok"a,
cp34/cp37/gm10/gp30 "veride yok"tan yanıta geçti (hepsi kabul edilen davranışlar içinde).

**Et/tavuk suyu kararı sonrası (kullanıcı, 2026-12-23; kirli):** olumsuzlanan "et" grubu (et yemiyorum, etsiz, et
kullanmadan) ve vejetaryen/vegan artık et ve tavuk suyunu da dışlıyor; "tavuk olmasın" gibi tek malzeme dışlaması
yalnızca o malzemeyi (ve alt türlerini) dışlar, suyu dışlamaz. LLM'siz 7 sette sözlüğe göre ihlal 0 kaldı; gp04 LLM'li yeniden
çalıştırıldı: sözlüğe göre **0/10 sonuç**. Ölçütün göremediği açık: gp04'ün ilk 10'unda Lokum Et, Fırında Kuzu Sırt, Kuzu Külbastı,
Fırında Kuzu Kol var; bu satırlar ('antrikot/bonfile', 'kuzu sırt', 'kuzu külbastı', 'kemikli bütün kuzu kol')
sözlükte eşlenmediği için ne süzgeç ne ölçüt onları et sayıyor (veride ~13 benzer et satırı eşlenmemiş).

**Sözlük kapsamı ve ikinci denetim (2026-12-23; kirli):** "0 ihlal" yukarıda yalnızca *sözlüğe göre*dir: süzgeç ve
ölçüt aynı sözlüğü kullandığı için eşlenmemiş satır ikisinde de görünmez. Verideki bütün eşlenmemiş satırlar tarandı
(195/29.628, %0,66); dışlama gruplarına girenler sözlüğe genel eş anlam/kanonik olarak eklendi (66 satır eşlendi, var
olan hiçbir eşleme değişmedi; et grubuna kemik, kuzu gömleği, iç/kuyruk yağı da girdi). Veritabanı yeniden yüklendi
(yedek: `%TEMP%\codein_db_yedek_20261223_once_sozluk.dump`). `eval_exclusions.py` artık sözlükten bağımsız ikinci
bir denetim de yapıyor: ham malzeme satırı ve tarif adında dışlanan sözcük (`reports/exclusion_check_kapsam_rules.md`).

| set (LLM'siz) | sözlüğe göre | ham metne göre |
|---|---|---|
| kullanıcı 1 | 0/50 sonuç | 1/50 sonuç, 1/7 soru |
| kullanıcı 2 | 0/50 | 0/50 |
| pool_dev | 0/110 | 7/110, 4/11 soru |
| pool_test | 0/166 | 5/166, 4/17 soru |
| DeepSeek | 0/40 | 1/40, 1/5 soru |
| v2 | 0/71 | 5/71, 2/8 soru |
| v3 | 0/80 | 1/80, 1/8 soru |

Farkın nedenleri (karar gerektirenler sözlüğe eklenmedi): "soğansız" sorusunda taze soğan (8 sonuç; taze soğan ayrı
kanonik), "sütsüz" sorusunda süt kreması ve sütlü çikolata (5; tek malzeme dışlaması süt ürünlerini kapsamıyor),
"sarımsaksız"da sarımsaklı yoğurt (1), glutensizde yulaf unu (1), "Sebzeli Yumurta" tarifinin malzeme listesinde
yumurta satırı yok (2; veri hatası), "tavuksuz"da tavuk suyu (1; proje kararına göre ihlal değil), bozuk ayrışmış
"3 dilim et (isteğe göre kuşbaşı et olabilir)" satırı (1). gp04 LLM'li: sözlüğe göre 0/10, ham metne göre 1/10 (bu
bozuk satır); Lokum Et ve kuzu tarifleri artık elendi. Sözlük değişikliğiyle nDCG@5 (LLM'siz): v1 0,850 → 0,853,
havuz testi 0,697 → 0,700, DeepSeek 0,629 → 0,607 (ds31 "Balık pişirmenin en kolay yolu": yeni eşlenen sardalya ve
istavrit tarifleri ilk sıralara geldi; dondurulmuş etiket bu tarifleri kabul listesine almamıştı), diğerleri aynı;
ret ve yanlış ret değişmedi.

**Güvenli taraf (proje kararı, 2026-12-23; kirli):** şüpheli malzeme dışlama sorusunda elenir. Eşleme değişmedi;
yalnızca süzgece giren `recipe_exclusion_tags` tablosu eklendi (833 etiket: 'X ya da Y'nin öbür seçeneği, "sütlü
çikolata/dondurma/muhallebi" -> süt, "fındık kreması", "tahin helvası", "lotus kreması", "pasta kreması", yulaf;
eşlenemeyen satırda ve tarif adında geçen malzeme, yanlış alarm öbekleri elenerek). "Sütsüz" artık süt ürünlerinin
tümünü, glutensiz nişasta (mısır nişastası değil) ve yulafı, vegan peynir mayasını dışlıyor; tek malzeme dışlaması
türevlerini de alıyor (soğan -> taze/kırmızı/arpacık soğan, sarımsak -> sarımsaklı yoğurt, tavuk -> tavuk suyu,
domates -> salça). Embedding değişmedi. Yedek: `%TEMP%\codein_db_yedek_20261223_once_dislama_etiketi.dump`.

| set (LLM'siz) | sözlük + etiket | ham metne göre |
|---|---|---|
| kullanıcı 1 | 0/50 | 0/50 |
| kullanıcı 2 | 0/50 | 0/50 |
| pool_dev | 0/108 | 0/108 |
| pool_test | 0/166 | 0/166 |
| DeepSeek | 0/40 | 0/40 |
| v2 | 0/71 | 0/71 |
| v3 | 0/80 | 0/80 |

LLM'li (pool_test'in 10 hariç tutma sorusu, ~20 istek): sözlük + etiket 0/90, ham metne göre 1/90 ("glutensiz
ekmek"te Kaşar Peynirli Mısır Ekmeği; malzeme listesinde glutenli satır yok, adındaki "ekmeği" sözcüğü). Süzgeçten
geçemeyen tarif sayısı (3.311 tariften; önce -> sonra): gluten 1.971 -> 2.003, süt ürünleri 2.210 -> 2.220, et grubu
793 -> 798, vegan 2.702 -> 2.711, "sütsüz" 871 -> 2.220 (artık bütün süt ürünleri), soğan 884 -> 960, tavuk 204 -> 224,
domates 429 -> 790 ve biber 514 -> 1.148 (sıçramanın nedeni türevler: domates salçası/püresi, biber salçası, pul ve
toz biber). nDCG@5 (LLM'siz): v1 0,853 (aynı), kullanıcı 1 0,627, kullanıcı 2 0,795, pool_dev 0,727 (etiketin kabul ettiği
"Sebzeli Yumurta" ve sütlü çikolatalı kurabiye artık eleniyor), havuz testi 0,704, DeepSeek 0,616; ret ve yanlış ret
değişmedi. Alerji/çölyak/intolerans sorularında yanıta kodla "sağlık önerisi değildir" notu eklenir.
