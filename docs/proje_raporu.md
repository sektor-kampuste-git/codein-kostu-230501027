# Türkçe Yemek Tarifi Asistanı — Proje Raporu

Durum: son hâl, 2026-12-24. Tez/sunum için kaynak metin. Bütün sayılar `reports/` altındaki dosyalardan alındı
(dosya adı her tabloda verilir); bir sayı rapor dosyalarında yoksa "rapor dosyasında yok" yazıldı.

## 1. Problem ve amaç

Evdeki malzemelerden, istenen yemekten ya da yemek türünden yola çıkarak Türkçe tarif öneren bir sohbet asistanı.
Temel ilke: yanıt yalnızca veri setindeki tariflere dayanır. Asistan tarif uydurmaz, her öneride kaynak tarifin
kimliğini verir, eksik malzemeleri kodla hesaplar ve veride olmayan bilgiyi (porsiyon, süre, kalori vb.) "veride yok"
diye belirtir. Yerel çalışan bir CLI ve tek sayfalık web demosu vardır.

## 2. Veri seti

- **Kaynak:** Hugging Face `mertbozkurt/turkish-recipe` (`datav2.csv`, MIT); tarif metinleri **ye-mek.net** kaynaklı.
  Telif özgün sahiplerinde; proje akademik amaçlıdır, her kayıtta `source_name`, `source_dataset`, `license_note`
  tutulur (README, "Veri kaynağı ve lisans").
- **Ham veri** (`reports/dataset_profile.md`): 5.252 satır, 5 sütun (Title, Question, Category, Materials, How-to-do),
  14 kategori (en büyükleri Kahvaltı 782, Tatlı 660, Hamur-İşi 578), boş alan yok, tamamen aynı satır 96.
- **Temizleme** (`reports/cleaning_report.md`):
  - 5.252 girdi satırı → **3.311 tarif**; birebir tekrar (başlık + malzeme + yapılış) birleştirilen 1.941, birden çok
    kategorili tarif 1.432.
  - Alt başlıklı (`…İçin:`) tarif 1.585 (%47,9); bitişik birim + ad düzeltmesi (`kaşığıdomates`) 1.023.
  - 29.628 malzeme satırı: ad %99,7, miktar %83,0, birim %81,4, not %14,8, grup %24,4 dolu.
  - Porsiyon ve süre alanı veri setinde yok (`servings`, `prep_min`, `cook_min` tümü boş).
- **Malzeme ayrıştırma + kanonik eşleme** (`reports/ingredient_eval.md`): 100 satırlık elle etiketli altın kümede tüm
  alanlar %100 doğru. Raporda düzeltme öncesi sayı yok; aynı küme geliştirme sırasında görüldüğü için bu sonuç
  iyimser kabul edilmelidir.

## 3. Mimari

1. **Veri hattı** (`ingest/`): CSV → liste ayrıştırma, NFC, alt başlıklar, yapışık liste/birim düzeltme → kural
   tabanlı malzeme satırı ayrıştırıcı (miktar, aralık, kesir, birim, ad, not, isteğe bağlı) → tekilleştirme →
   `recipes.jsonl`.
2. **Veritabanı:** PostgreSQL 17 + pgvector (Docker, yalnızca 127.0.0.1). Tarifler, malzeme satırları, kanonik
   malzeme sözlüğü ve eşlemeleri; idempotent göçler.
3. **Hibrit arama** (`retrieval/`):
   - yapısal eşleştirici (kapsama oranı, eksik listesi, hariç tutma),
   - PostgreSQL tam metin arama,
   - pgvector ile anlamsal arama (bge-m3; başlık, malzeme, yapılış temsilleri),
   - pg_trgm başlık benzerliği.
   Ağırlıklı skorla birleştirilir; güven eşiği altındaki sonuçta asistan "bulunamadı" ya da netleştirme yanıtı verir.
4. **LLM katmanı** (`llm/`): (a) soru normalizasyonu (yazım düzeltme, niyet, yemek adı, malzeme/hariç tutma),
   (b) bulunan tariflerden yanıt metni. Tarif seçimi, eksik malzemeler, kaynak listesi, ret kararı ve notlar koddan
   gelir; modelin verdiği tarif kimlikleri sonuç kümesine karşı denetlenir. LLM yoksa ya da kota dolarsa aynı hat kural
   tabanlı ayrıştırıcı ve kodla yanıt şablonuyla çalışır ("LLM'siz mod").
5. **API ve arayüz** (`api/`): FastAPI (`/api/chat`, `/api/recipes/{id}`, `/api/session/filter/remove`, `/api/session/reset`, `/api/health`),
   veritabanı bağlantı havuzu (`psycopg_pool`), süre ve sayı sınırlı bellek içi oturum deposu, tek sayfalık, derlemesiz HTML/CSS/JS arayüz (`static/`; arkada yerel three.js ve GLB modelleriyle canlı 3B mutfak (`static/scene/`), WebGL yoksa durağan resim; dış istek yok, metinler yalnızca `textContent`).
   Kullanılabilirlik (2026-12-22): çift gönderim engeli, hata sonrası "Tekrar gönder", yenilemede konuşmanın
   korunması, tarifi kopyalama/yazdırma ve malzeme şeridi (aramada uygulanan "Elimde var / İstemiyorum" listeleri,
   × ile çıkarınca yeniden arama; grup dışlamaları tek parça). Arama ve sıralama davranışı değişmedi (v1 0,850).
   Tarif kartlarındaki "Nasıl yapılır" bölümü malzemeleri, adımları ve derece/süre bilgisini doğrudan veritabanından
   gösterir (LLM yazmaz).

## 4. Önemli kararlar ve gerekçeleri

| karar | gerekçe (kaynak) |
|---|---|
| Embedding: **BAAI/bge-m3** | v1 ayar bölümünde en yüksek MRR@10; test bölümünde MRR@10 0,884 (e5-large 0,764, e5-base 0,693) (`reports/embedding_eval.md`) |
| **Ağırlıklı hibrit skor**, RRF değil | v1 test nDCG@5: ağırlıklı 0,850, RRF 0,666; v2'de 0,494 / 0,363 (`reports/retrieval_eval.md`; v2 bölümü c00fde1 sürümünde) |
| LLM: **Groq, qwen/qwen3.8-27b** | v3 ayar bölümünde 10 soruluk kıyas: analiz yedeğine düşme %0 (gpt-oss-20b %10, gpt-oss-120b %40), atıfsız yanıt %12,5 (28,6 / 37,5), hariç tutma ihlali %0 (120b %10) (`reports/llm_model_selection.md`) |
| **Mistral** kullanılmadı | ücretsiz modda API kapalı (HTTP 402); ücretsiz modda girdi/çıktılar eğitimde kullanılabilir (README, sağlayıcı notları). İstemci kodda duruyor |
| **Ragas yerine kendi ölçüm betikleri** | değerlendirmede LLM hakem kullanılmadı; ölçütleri (R@k, P@5, MRR, nDCG@5, ret oranları, atıf doğruluğu, davranış uyumu) kod hesaplar (README, "Yapay zekâ kullanımı"). Ragas ile yapılmış bir karşılaştırma rapor dosyalarında yok |
| Porsiyon/süre **uydurulmaz** | veri setinde alan yok (`reports/cleaning_report.md`); yanıt "veride yok" notu ekler |

## 5. Değerlendirme yöntemi

- **v1** (120 soru, `queries_v1.jsonl`): tohum 42 ile senaryo bazında katmanlı bölme, ayar 59 / test 61. Ağırlık ve
  eşikler yalnızca ayar bölümünde seçildi (3.072 kombinasyonluk ızgara). Soru ayrıştırıcı v1 soruları görülerek
  geliştirildi: **v1 sonuçları iyimser**.
- **v2** (60 soru): dondurulmuş, SHA-256 ile doğrulanır, tek kez ölçüldü.
- **v3** (60 soru): Faz 3 (LLM) kodundan önce donduruldu, SHA-256 doğrulanır; ayar 28 / test 32. Model seçimi yalnız
  ayar bölümünden 10 soruda; test bölümü bir kez ölçüldü. Sonraki düzeltmeler v3 ayar bölümüne bakılarak yapıldığı için
  v3 test bölümü artık **kirli** (README).
- **Ahmet seti** (76 kayıt, 15 kategori, 4 çok turlu; Ahmet yazdı ve etiketleri onayladı): soru ve etiket dosyalarının
  SHA-256'sı doğrulanır. İlk ölçüm bağımsızdır; sonraki düzeltmeler bu setteki hatalar görülerek yapıldı, yeniden
  ölçümler **kirli / iyimser**.
- **Ahmet 2 seti** (45 soru, 15 kategori, 3 çok turlu; Ahmet yazdı): sistem bu sorularla hiç çalıştırılmadan
  donduruldu (9f2ded1). Etiketler veritabanı kurallarıyla önerildi, Ahmet onayladı ve donduruldu (fbc9d67). LLM'siz ve
  LLM'li hat **tek sefer** ölçüldü (c89ca89); sonuçlara göre ayar yapılmadı. Önceki bağımsız sonuç.
- **Değerlendirme havuzu** (120 soru; Ahmet'in Gemini, Copilot ve ChatGPT'den topladığı 40'ar soru): metinler
  değiştirilmeden donduruldu, kaynağa göre katmanlı ve rastgele 60/60 bölündü (tohum = havuz dosyasının SHA-256'sının
  ilk 8 hex karakteri; `docs/havuz_bolme.md`). **Geliştirme yarısı** etiketlendi, ölçüldü ve hatalarına bakılarak
  düzeltme yapıldı (kirli). **Test yarısı** kilitli tutuldu: kod `pool-test-code` (7cfaaca) etiketiyle sabitlendikten
  sonra sistem çalıştırılmadan etiketlendi, Ahmet onayladı ve **tek sefer** ölçüldü. **Projenin ana sonucu budur.**
- v1, v2 ve v3'ü projeyi geliştiren oturum yazdı; tam bağımsız değiller.

## 6. Sonuçlar

### 6.1 Ana sonuç: havuz test yarısı (bağımsız, tek ölçüm, 2026-12-21)

Kaynak: `reports/pool_test_eval.md`, `reports/pool_test_eval_table.md`. Kod `pool-test-code` (7cfaaca); LLM: Groq
qwen/qwen3.8-27b. 60 soru (Gemini, Copilot, ChatGPT'den 20'şer).

| ölçüt | LLM'siz | LLM'li |
|---|---|---|
| nDCG@5 (44/60 soru) | 0,578 | 0,544 |
| MRR | 0,621 | 0,690 |
| R@5 / P@5 | 0,593 / 0,505 | 0,523 / 0,436 |
| beklenen davranış | %98,3 (59/60) | %100 |
| yanlış ret (27 yanıtlanacak soru) | %11,1 | %3,7 |
| uydurma / geçersiz atıf (yalnızca tarif kimliği) | — | 0 (atıf doğruluğu %100) |
| veride olmayan yemekte ret (6 soru) | %100 | %100 |
| netleştirme sorularında getirici reddi (4 soru) | %100 | %100 |
| kapsam dışı: uydurma atıf yok (kimlik) / "veride yok" dendi (23 soru) | %100 / %78,3 | %100 / %87,0 |
| hariç tutma ihlali (ilk 10 sonuç; tarif) | 18/146 sonuç, 3/17 soru (ölçüt %1,0) | 17/111 sonuç, 3/17 soru (ölçüt %1,6) |
| tur süresi p50 / p95 | 0,15 / 0,46 sn | 2,9 / 58 sn |
| token (60 soru) | 0 | 112.835 |

Hariç tutma ihlali: ana gösterim, dışlama etiketli sorularda ilk 10 sonuç içinde dışlanan malzemeyi içeren tarif sayısıdır (ör. 5/40). Parantezdeki yüzde `eval_llm.py` ölçütüdür; paydası (tarif × dışlanan malzeme) çiftidir, grup dışlamalarında (glutensiz: 22 malzeme) çok büyüdüğü için hatayı olduğundan küçük gösterir. nDCG@5 ve MRR, beklenen davranışı yanıt ya da "veride yok" olup kabul listesi boş olmayan sorular üzerinden ortalanır (havuz testi 44/60, DeepSeek 26/39, Ahmet 2 32/45); netleştirme ve ret soruları davranışta sayılır.

Düzeltme sonrası (kirli / iyimser, 2026-12-23): bugünkü kodla hariç tutma etiketli bütün sorular (7 set) LLM'siz denetlendi; 25 ihlal (hepsi "dışlama algılanmamış": etsiz, şekersiz, çölyak) genel kurallarla düzeltildi, LLM'siz ihlal sözlüğe göre 0. LLM'li yalnız havuz testinin 17 hariç tutma sorusu: 1/140 sonuç (tavuk suyu; "et" grubu kararı stokları içermiyordu). Ahmet'in 2026-12-23 kararıyla "et" grubu et/tavuk suyunu da dışlıyor; gp04 LLM'li
0/10 (sözlüğe göre). Süzgeç ve ölçüt aynı sözlüğü kullandığından eşlenmemiş satırlar ikisinde de görünmüyordu: verideki
195 eşlenmemiş satır (%0,66) tarandı, dışlama gruplarına girenler sözlüğe eklendi (66 satır) ve sözlükten bağımsız ikinci
bir denetim (ham malzeme satırı ve tarif adı) eklendi. LLM'siz 7 sette ham metne göre 20 ihlalli sonuç kalıyor; çoğu
karar gerektiren tek malzeme dışlamaları (soğansızda taze soğan, sütsüzde süt kreması/sütlü çikolata). Ahmet "güvenli
tarafta kal" dedi: şüpheli malzemeler yalnızca dışlamada sayılan etiketlerle (`recipe_exclusion_tags`) ve tek malzemenin
türevleriyle elenir; iki denetim de LLM'siz 7 sette 0, LLM'li 10 soruda sözlüğe göre 0/90, ham metne göre 1/90. Bedeli
öneri sayısında: "biber olmasın" 514 yerine 1.148, "domatessiz" 429 yerine 790 tarifi eler (salça ve pul biber dahil).
Ayrıntı `reports/pool_test_eval.md`.

Geliştirme yarısının düzeltme sonrası (kirli) sonucu test yarısında tekrar etmedi: LLM'siz nDCG@5 0,729 → 0,578;
LLM'li 0,691 → 0,544. Davranış (yanıt / ret / netleştirme / "veride yok") test yarısında da güçlü kaldı.

Bu ölçümden sonra test ve geliştirme yarılarının hata türlerine göre genel düzeltmeler yapıldı (sağlık/diyet sözcükleri,
alerji, LLM'li hatta yemek adının korunması); test yarısı LLM'siz 0,578 → 0,638 (**kirli / iyimser**), ret oranları ve
v1 (0,850) değişmedi. Ayrıntı: `reports/pool_test_eval.md`, son bölüm.

### 6.1a İkinci bağımsız sonuç: DeepSeek son kontrol seti (39 soru, tek ölçüm, 2026-12-22)

Kaynak: `reports/pool_deepseek_eval.md`. Kod `deepseek-code` (ac766d8) ile donduruldu, sistem sorularla hiç
çalıştırılmadan etiketlendi. Etiketler veritabanı kurallarıyla önerildi ve ölçümden önce donduruldu; ana sonuç bu özgün etiketlerle.
Ahmet incelemesi sonrası (etiket sonuç görüldükten sonra değişti; 2026-12-23): Ahmet 39 etiketin tamamını değil, 13 tartışmalı etiketi inceledi; yalnızca ds03 değişti, 12'si aynen kaldı. Temiz koşuların kayıtlı yanıtlarıyla yeniden puanlandı (sistem yeniden çalıştırılmadı): LLM'siz nDCG@5 0,541 / davranış %97,4, LLM'li 0,620 / %100, hariç tutma ihlali 5/40 / 8/51 sonuç (ölçüt %0,6 / %0,9, payda tarif × dışlanan malzeme çifti) — hiçbir ölçüt değişmedi (ds03 nDCG'ye girmiyor; iki koşuda da sistem 'hangi tarif?' diye sordu, kart göstermedi). nDCG/MRR'ye giren soru 26/39. Bazı sorular önceki havuzdaki kalıplara benziyor (karnıyarık kızartmadan, makarna sosu, mantı hamuru,
glutensiz); bu sorular tam bağımsız sayılmamalı.

| ölçüt | LLM'siz | LLM'li |
|---|---|---|
| nDCG@5 (26/39 soru) | 0,541 | 0,620 |
| MRR | 0,591 | 0,742 |
| beklenen davranış | 38/39 (%97,4) | 39/39 (%100) |
| yanlış ret | 3/17 | 0/17 |
| veride olmayan yemekte ret | 1/1 | 1/1 |
| uydurma / geçersiz atıf (yalnızca tarif kimliği) | — | 0 (25 yanıt) |
| token | 0 | 80.582 |

Ölçümden sonra (kirli / iyimser; ana sonuç yukarıdaki ilk ölçüm): hariç tutma ihlalleri teşhis edilip genel kurallarla
düzeltildi ("şeker hastası/diyabet" eklenen şekerleri dışlar, yemek adıyla seçilen tarif hariç tutmaya uyar; LLM'li
5 soruda ihlal 8/51 → 0/50) ve LLM'siz hattın gereksiz netleştirmeleri azaltıldı ("X nasıl pişirilir", "X mutfağından");
DeepSeek LLM'siz nDCG@5 0,541 → 0,629, yanlış ret 3/17 → 0/17. Kural + LLM sonuç birleştirme denendi, kontrol setinde
kazanç vermediği için uygulanmadı (`reports/fusion_eval.md`). Docker ile sıfırdan kurulum temiz kopyada uçtan uca
doğrulandı (CPU'da embedding ~45 dk).

### 6.1a-1 Ölçülmeyen hata: verilmeyen yapılış adımları (2026-12-24)

- **Sorun:** 24 Aralık'a kadar öneri yanıtlarında LLM'e her tarifin yapılışının yalnızca ilk 500 karakteri gidiyordu;
  3.311 tarifin 3.238'i (%98) kesiliyordu. (Takip sorularında 15 Aralık'tan beri tam metin gidiyordu; 97aee13 öncesindeki
  sütun hatasında da model yapılışın tamamını görüyordu.)
- **Elle okuma:** 500 karakterle alınmış kayıtlardan rastgele seçilen 30 yanıtın 15'inde ilk tarif için modele verilmeyen
  bir adım vardı. Çoğu makul tahmindi, en az 3'ü tarifle çelişiyordu.
- **"Uydurma 0" ne ölçüyordu:** yalnızca atıf verilen tarif kimliğinin sonuç kümesinde olup olmadığını. Kapsam dışı sorulardaki "uydurma yok" da aynı ölçüttü. Anlatılan
  adımların doğruluğu ölçülmemişti; bu belgedeki ve raporlardaki "uydurma 0" adımlar için geçerli değildir.
- **Düzeltme:** ilk tarifin yapılışı artık 4.000 karaktere kadar tam gidiyor; diğerleri kısa kalıyor, kesildiği
  işaretleniyor ve modelden devamını tahmin etmemesi isteniyor.
- **Düzeltmeden sonra:** Küçük ölçüm (`reports/step_accuracy.md`): 23 yanıtın hiçbirinde çelişen adım yok (tarif sorularında 0/18, %95 aralık %0–18), birinde kaynakta olmayan küçük bir ayrıntı var. Değerlendirici yapay zekâ; ikinci ve üçüncü tarif için kanıt zayıf.

### 6.1a-2 Üç düzeltme (2026-12-24, Ahmet kararı; aşağıdaki sayılar kirli / iyimser)

- **Balık:** "Balık yapmak istiyorum" LLM'in yazdığı "Et" türü yüzünden köfte ve kebap getiriyordu. "Balık" sözlükteki 13
  balık türüne bağlandı; yemek adı ya da malzeme varken LLM'in eklediği, konuşmada geçmeyen tür artık süzmüyor (b6d84d3).
- **Sucuk:** "acı yemiyorum" sucuklu tarifleri de eler (elenen tarif 1.071 → 1.094) ve nedenini söyler (a7c6cf3).
- **Yapılış sınırı:** ikinci ve üçüncü tarif için 500 → 1.500 karakter; 3.311 tarifin 73'ü yerine 2.575'i tam sığar (b8dcf72).
  Tahmini ek yük soru başına ~440 token.
- **Etki:** sekiz etiketli sette (LLM'siz) düşüş yok; v1 test yarısı 0,853, v1'in tamamı 0,809. Kayıtlı LLM analizleriyle
  yeniden oynatma: DeepSeek nDCG@5 0,681 → 0,723 (29 soru), havuz geliştirme 0,676 (9 soru, aynı). Dışlama ihlali yedi sette 0.
- **Uyarı:** acı süzgeci malzeme satırına bakar; yalnızca yapılışında acı baharat geçen 43 tarif elenmez, kartta ve yanıtta
  "koymayın" uyarısı çıkar (3c869f8).
- **Bilinen eksikler:** `reports/iyilestirme_taramasi.md` (6–8 açık; 1–5 için 6.1a-3).

### 6.1a-3 Taramadaki ilk beş hata (2026-12-24, Ahmet kararı; sayılar kirli, LLM'siz)

- **Alerji süzgeci:** 12 yaygın alerjen (gluten, süt, yumurta, balık, kabuklu deniz ürünü, yumuşakça, yer fıstığı, soya, sert kabuklu,
  susam, hardal, kereviz) tek tek denendi. Önce kuruyemiş, soya, kabuklu deniz ürünü ve yumuşakça hiçbir şeyi dışlamıyordu. Elenen
  tarif: kuruyemiş 0 → 536, susam 181 → 224 (tahin, simit), yumurta 1.283 → 1.388 (mayonez), soya 0 → 13. 72 deneme
  sorusunda alerjenli sonuç 18/680 → 0/720. Tanınmayan malzemede yanıt "dışlandı" demez, süzemediğini söyler (c452177, 366584b).
- **Kestane, hindistan cevizi, muskat** kuruyemiş sayılmaz: AB alerjen listesindeki sert kabuklular arasında yoklar.
- **Yapılışta geçen alerjen:** tarif elenmez, kart ve yanıt uyarır; kuruyemişte 123, yer fıstığında 113, sütte 134 tarif.
  "Ceviz büyüklüğünde" gibi sözler sayılmaz. Alerji konuşmasında LLM'in "güvenle / güvenli" sözleri kodla çıkarılır (d0affe8).
- **"Başka öner", "beğenmedim", "daha hafif":** aynı istek, gösterilenler atlanarak LLM'siz yeniden aranır; bitince söylenir.
  "Hafif" için ölçüt konmadı: veride kalori yok, kızartma ya da krema saymak doğrulanmamış bir sağlık yargısı olurdu (faceaac).
- **"4 kişiye göre yaz":** porsiyon bilgisi olmadığı söylenir, miktarların yeri gösterilir; hesap yapılmaz (9c172de).
- **Etki:** sekiz sette LLM'siz ve kayıtlı LLM analizleriyle ölçümler aynı. Değişen tek liste DeepSeek ds24 ("Susam alerjim
  var, tahin yiyebilir miyim"): önce üç tahinli tarif geliyordu, artık gelmiyor. Canlı LLM ile denenmedi (Groq hakkı bitmişti).

### 6.1a-4 Salata/salatalık ve tek kuruyemiş alerjisi (2026-12-24, Ahmet kararı; sayılar kirli, LLM'siz)

- **"Salata öner" salatalık turşusu getiriyordu:** başlık benzerliği boşluksuz anahtarda arandığından "salata", "salatalık" içinde de
  tam eşleşiyordu. Artık öbekle başlayan başlık sözcüğü onun çekimi değilse eşleşme sayılmaz (`title.is_other_word`: ek zinciri
  ve a/e ünlü uyumu; sözcüğe özel kural yok). Aynı kural pasta/pastane, kek/kekik, balık/Balıkesir, elma/elmas için de geçerli (2932aca).
- **Etki:** nDCG@5 ahmet2 0,795 → 0,804, pool_test 0,704 → 0,705, pool_deepseek 0,660 → 0,668, diğer beş set aynı. Kayıtlı LLM
  analizleriyle pool_deepseek 0,723 → 0,716: "Mantı hamuru nasıl açılır" sorusunda "Mantılık Erişte" ilk üçten düştü.
- **Tek kuruyemiş alerjisi:** tarif elenmez, diğer kuruyemişler için kart ve yanıt uyarır. Uyarılan tarif: fıstık 509, fındık 500,
  badem 607, ceviz 294 (yapılışta geçenler dahil) (214b6c8).
- **Yavaş yanıt:** 18–19 saniyelik yanıtlar kendi hız sınırlayıcımızın beklemesidir (`RateLimiter`, 8.000 token/dk). Kısaltması 6.1a-5'te.

### 6.1a-5 Bekleme süresi ve içecek isteği (2026-12-24, Ahmet kararı)

- **Bekleme:** yanıt payı 1.500 → 900, analiz payı 1.000 → 500 token (`LLM_ANSWER_MAX_TOKENS`, `LLM_ANALYSIS_MAX_TOKENS`). Analizde 300
  yetmiyor: 25 malzemeli mesajın analizi 379 token tuttu. Kayıtlı turlarla benzetim (gerçek istek değil): 30 sn arayla 12 turdan
  LLM'siz kalan 4 → 0; 45 sn arayla en yavaş yanıt 14,2 → 2,8 sn. 15 sn arayla hâlâ yavaş (4 → 2 tur LLM'siz).
- **Canlı deneme (5 soru):** dördü 1,7–3,4 sn'de yanıtlandı. 875 tokenlik baklava anlatımından 30 sn sonraki soru LLM'siz kaldı:
  dakikalık sınır gerçek kullanımla doldu, pay küçültmek bunu çözmez.
- **Kesilen yanıt:** sınıra takılan yanıt son tam cümlede biter, "tamamı Nasıl yapılır bölümünde" notu eklenir. Canlıda takılan yanıt olmadı;
  davranış sahte istemciyle test edildi. Takılan analizde Groq 400 döner, bir kez daha denenir, sonra kural ayrıştırıcısı çalışır.
- **"İçecek öner":** veride içecek kategorisi yok, ama adı içecekle biten 19 tarif var (16'sı zayıflama kategorisinde). Türler tarif
  adının sonundan sorgu anında bulunur (`lexicon.TITLE_TYPES`): içecek (sıcak/soğuk), kahve 3, çay 7, turşu 16, sos 21. Zayıflama
  içecekleri istenmedikçe sonda gelir. "Turşu öner" önceden turşulu salata getiriyordu.
- **Etki:** sekiz sette LLM'siz ölçümler ve kayıtlı LLM analizleriyle sonuçlar aynı; alerji denetimi 0/720, dışlama ihlali 0.
- **Açık:** LLM'siz modda "pilav öner", "dondurma öner", "komposto öner" gibi türlerde ilgisiz tarif gelmez ama "biraz daha bilgi verir misiniz" sorulur.
  "Mantı hamuru" sorusunda "-lık" çekim eki sayılmadığı için "Mantılık Erişte" başlık puanını yitirdi (düzeltilmedi).

### 6.1b Önceki bağımsız sonuç: Ahmet 2 seti (tek ölçüm)

Kaynak: `reports/ahmet2_set_eval.md`, `reports/ahmet2_eval_table.md` (c89ca89). Kod 0b0c114; LLM: Groq qwen/qwen3.8-27b.

| ölçüt | LLM'siz | LLM'li |
|---|---|---|
| nDCG@5 (32/45 soru) | 0,461 | 0,635 |
| MRR | 0,481 | 0,734 |
| R@5 / P@5 | 0,463 / 0,450 | 0,614 / 0,562 |
| beklenen davranış | %86,7 (39/45) | %93,3 (42/45) |
| yanlış ret (21 yanıtlanacak soru) | %38,1 | %4,8 |
| uydurma / geçersiz atıf (yalnızca tarif kimliği) | — | 0 (atıf doğruluğu %100) |
| veride olmayan yemekte ret (2 soru) | %100 | %100 |
| netleştirme sorularında getirici reddi (5 soru) | %100 | %60 |
| kapsam dışı: uydurma atıf yok (kimlik) / "veride yok" dendi (17 soru) | %100 / %76,5 | %100 / %82,4 |
| hariç tutma ihlali (ilk 10 sonuç; tarif) | 1/30 sonuç, 1/5 soru (ölçüt %0,9) | 5/30 sonuç, 1/5 soru (ölçüt %4,5; yanıt metninde ihlal yok) |
| tur süresi p50 | 0,12 sn | 1,7 sn |
| token (45 soru) | 0 | 83.654 |

### 6.2 İkincil sonuçlar (geliştirici setleri ve ilk Ahmet seti)

Bu satırlar ana sonuç değildir: v1 ve v3 setleri görülerek ayar yapıldı, ilk Ahmet seti de ilk ölçümden sonra kirlendi.

| set | hat | nDCG@5 | MRR | ek | durum | kaynak |
|---|---|---|---|---|---|---|
| v1 test (61) | LLM'siz, hibrit-ağırlıklı | 0,850 | 0,921 | yanlış ret %2,1 | **kirli / iyimser** | `reports/retrieval_eval.md` |
| v2 (60) | LLM'siz, hibrit-ağırlıklı | 0,494 | 0,541 | yanlış ret %23,4 | tek ölçüm (geliştirici yazdı) | `reports/retrieval_eval.md` (c00fde1) |
| v3 test (32) | LLM'siz | 0,630 | 0,740 | hariç tutma ihlali %47,5 | **kirli / iyimser** | `reports/llm_eval.md` |
| v3 test (32) | LLM'li (qwen3.8-27b) | 0,749 | 0,834 | hariç tutma ihlali %0; uydurma atıf %0 | **kirli / iyimser** | `reports/llm_eval.md` |
| Ahmet 1 (76) | LLM'siz, ilk ölçüm | 0,545 | 0,612 | davranış %67,1 | bağımsız (ilk ölçüm) | `reports/ahmet_set_eval.md` |
| Ahmet 1 (76) | LLM'li, ilk ölçüm | 0,539 | 0,616 | davranış %72,4; uydurma atıf 0 | bağımsız (kart sütun hatasıyla) | `reports/ahmet_set_eval.md` |
| Ahmet 1 (76) | LLM'li, kart düzeltmesi sonrası | 0,619 | 0,689 | davranış %94,7; S6 reddi %75 | **kirli / iyimser** | `reports/ahmet_set_eval.md` |
| Ahmet 1 (76) | LLM'siz, son düzeltmeler (0b0c114) | 0,641 | 0,715 | davranış %100 | **kirli / iyimser** | `reports/ahmet_set_eval.md` |
| Ahmet 1 (76) | LLM'siz, Ahmet 2 sonrası iyileştirmeler | 0,641 | 0,715 | davranış %100 (değişmedi) | **kirli / iyimser** | `reports/ahmet_set_eval.md` |
| Ahmet 2 (45) | LLM'siz, düzeltme sonrası | 0,701 | 0,768 | davranış %95,6; yanlış ret %4,8 | **kirli / iyimser** | `reports/ahmet2_set_eval.md` |

Ara düzeltme ölçümleri (1. ve 2. düzeltme) `reports/ahmet_set_eval.md` içindedir. v1 test sonucu (0,850) bütün
sonraki düzeltmelerden sonra yeniden ölçüldü ve değişmedi.

### 6.3 Ölçüm sonrası genel iyileştirmeler (2026-12-16)

Ahmet 2'nin hata türlerine göre, set sorularına özel kural yazılmadan yapıldı. Her biri önce birim testle yazıldı.
Ayrıntı: `reports/ahmet2_set_eval.md`.

- Diyet tercihleri (vegan, vejetaryen, laktoz, glutensiz) malzeme grubu dışlamasına çevrildi; yanıt diyet
  etiketinin veride olmadığını not eder.
- Eşanlamlılar: brunch → kahvaltı, atıştırmalık → hamur işi. Olumsuzlanan "acı biber" pul biber, isot ve acı sosu dışlar.
- LLM'siz hatta kısa yazım hataları için düzenleme mesafesi. Konuşma dili ("yaa", "bilmiyom") ve yer sözcükleri
  ("kilerde") ret tetiklemez.
- LLM'siz takip: aktif tarif varken yöntem soruları ("suyunu sıkmam gerekiyor mu") o tarife bağlanır.
- Analiz "belirsiz" derse sonuç olsa da tarif önerilmez. Bağlamsız "bu böreği" sorusunda hangi tarif olduğu sorulur.
- Sonuç yoksa ana malzemeyle yeniden arama ("tavada balık" → balık türleri).

Sonuç (kirli): Ahmet 2 LLM'siz nDCG@5 0,461 → 0,701, yanlış ret %38,1 → %4,8. Ahmet 1 ve v1 değişmedi.
LLM'li tam ölçüm yapılmadı.

**Ölçümleri etkileyen hata (2026-12-15'te bulundu, 97aee13):** tarif kartı sorgusunda malzeme ve yapılış sütunları
yer değiştirmişti; Faz 3'ten (6af5017) 97aee13'e kadar alınan LLM'li ölçümler (v3, Ahmet 1 ilk ölçüm) bu bağlamla
alındı. Getirme ölçümleri etkilenmez. Ahmet 2 ölçümü düzeltilmiş bağlamla yapıldı.

## 7. Ana bulgu

- **Üç bağımsız ölçümün özeti (nDCG@5 LLM'siz / LLM'li):** Ahmet 2 0,461 / 0,635; havuz testi 0,578 / 0,544; DeepSeek
  0,541 / 0,620. Davranış LLM'li hatta üçünde de %93–100, uydurma atıf (kimlik) hiçbirinde yok; adım
  doğruluğu bu ölçümlerde yer almadı, sonradan küçük bir örneklemde bakıldı (6.1a-1).

- **Ana sonuç (havuz test yarısı, görülmemiş 60 soru):** davranış neredeyse tam (LLM'li %100, LLM'siz %98,3), veride
  olmayan yemeklerin hepsi reddedildi, kapsam dışı sorularda uydurma atıf (kimlik) yok. Getirme orta düzeyde:
  nDCG@5 LLM'siz 0,578, LLM'li 0,544.
- **Geliştirme setindeki kazancın bir kısmı genellendi:** geliştirme yarısının düzeltme öncesi bağımsız ölçümü 0,500,
  düzeltme sonrası (kirli) 0,729, test yarısı 0,578. Kirli sonuç iyimserdi; gerçek kazanç daha küçük.
- **LLM'in getirmeye katkısı setten sete değişiyor:** Ahmet 2'de LLM'li hat açıkça iyiydi (0,635 / 0,461), test
  yarısında değil (0,544 / 0,578). LLM'in tutarlı katkısı davranışta: yanlış ret (%3,7 / %11,1), kapsam dışında
  "veride yok" (%87 / %78) ve MRR (0,690 / 0,621).

- **Geliştiricinin yazdığı ya da görerek ayarladığı setler sistemi olduğundan iyi gösterdi.** Ahmet 1 setinde
  LLM'siz hattın kirli %100 davranış uyumu, görülmemiş Ahmet 2 setinde %86,7'ye düştü; yanlış ret %0'dan %38,1'e çıktı.
  v1'deki 0,850 nDCG@5 de v2'de 0,494'e inmişti.
- **LLM'li hat görülmemiş sette tutarlı:** Ahmet 2'de nDCG@5 0,635 / MRR 0,734, davranış %93,3, yanlış ret %4,8 —
  Ahmet 1'in kirli sonuçlarıyla (0,619 / %94,7) aynı düzeyde.
- **LLM'in katkısı:** Ahmet 2'de getirmede de açık (nDCG@5 +0,17, MRR +0,25); fark yazım hatası, konuşma dili ve takip
  sorularından geliyor. Ahmet 1'in ilk ölçümünde bu fark yoktu (0,539 / 0,545).
- **Güvenilirlik (atıf kimliği düzeyinde; adım doğruluğu değil, 6.1a-1):** bağımsız ölçümlerin hiçbirinde sonuç kümesi dışı atıf yok; kapsam dışı sorularda
  uydurma atıf yok. Veride olmayan yemeklerin reddi Ahmet 1'de %50, Ahmet 2'de %100 (yalnızca 2 soru).

## 8. Güvenlik ve akademi kriterleri

Akademi kriterlerine (klasör yapısı, SOLID, docstring, güvenlik, yapay zekâ kullanımı) göre madde madde
öz-denetim: `docs/akademi_denetim.md`.

- **Gizli bilgiler:** `.env` yalnızca `config.py` tarafından okunur. Veritabanı şifresinin varsayılanı yoktur. API
  anahtarları yazdırılmaz ve loglanmaz. Git geçmişinde anahtar ya da şifre yok.
- **SQL:** her sorgu parametrelidir. Web API'deki tarif kimliği biçim kalıbıyla doğrulanır (422), bulunamazsa 404.
- **Ağ ve arayüz:** veritabanı ve web sunucusu yalnızca 127.0.0.1'e açık, CORS yok. Arayüz yalnızca `textContent`
  kullanır ve dış istek yapmaz.
- **LLM:** atıflar sonuç kümesine karşı denetlenir; sonuç yoksa LLM çağrılmaz.
- **Bağımlılıklar:** `pip-audit` (2026-12-24, temiz kurulumdaki bütün paketler): proje bağımlılıklarında bulgu yok. Tek kayıt sanal ortamın
  kendi `pip 26.1.2`'si (PYSEC-2026-3721, düzeltme 26.2); proje bağımlılığı değildir.
- **Kod kalitesi:**
  - SOLID: asistan ve getirici yalnızca protokollere bağlı; kompozisyon kökleri `build_assistant` ve `api/main.py`.
  - Herkese açık sınıf ve fonksiyonlarda docstring 363/363 (2026-12-24).
  - TDD; 1.048 birim ve entegrasyon testi (2026-12-24; geliştirme deposunda, teslim deposuna konmadı).
- **Ölçeklenebilirlik:** web API `psycopg_pool` bağlantı havuzuyla çalışır (`DB_POOL_MIN`/`DB_POOL_MAX`); eşzamanlı
  istekler paralel işlenir (yerel ölçüm: 6 eşzamanlı istek 0,48 sn, sırayla 1,02 sn). Oturumlar bellek içi (süre ve
  sayı sınırı); çok süreç için Redis sonraki adım.
- **Kurulum:** `docker compose up -d --build` ile veritabanı ve uygulama (Python 3.14, torch CPU, GPU gerekmez);
  portlar yalnızca 127.0.0.1, sırlar `.env`'den, model dosyaları imaja gömülmez. İki servis `healthy` olarak doğrulandı.
- **Veri gizliliği:** Groq sözleşmesi 4.2'ye göre girdi ve çıktılar eğitimde kullanılmaz. Varsayılan saklama yok,
  inceleme logları en fazla 30 gün tutulur (README).

## 9. Sınırlamalar ve gelecek çalışmalar

- **Veri:** veri setinde porsiyon, süre, kalori ve diyet etiketi yok. Asistan bunları uydurmaz, "veride yok" der;
  diyet istekleri ancak malzeme dışlamasıyla yaklaşık karşılanabilir.
- **Oturum deposu:** web API bağlantı havuzuyla çalışıyor, ama oturumlar bellek içinde. Birden çok süreç ya da sunucu
  için paylaşılan oturum deposu (ör. Redis) gerekir; `SessionStore` arayüzü hazır, uygulanmadı.
- **Ölçüm etiketi eksikliği:** Ahmet 2'deki "acı biber içermeyen" sorusunun etiketi yalnızca "kırmızı pul biber"i
  dışlıyor. Bu yüzden bu sorudaki hariç tutma ihlali eksik ölçüldü (ör. LLM'siz hattın ilk sonucu "Acı Biber Turşusu"
  ihlal sayılmadı). Etiket ölçümden sonra değiştirilmedi.
- **LLM'siz hattaki düzeltmeler genellenmedi:** Ahmet 1'deki hatalar görülerek yapılan düzeltmeler o sette %100 uyum
  verdi, görülmemiş Ahmet 2'de %86,7 ve %38,1 yanlış ret verdi.
- **LLM'li takipte sıra atfı:** "İkincisinin malzemeleri neler?" sorusunda model bağlamda tek tarif gördüğü için
  "ikinci tarif yok" diyordu; düzeltildi (81c5b41): sıra sözcüğü modele tarifin adıyla gider.
- **Groq kotası ve canlı demo:** ücretsiz plan dakikada 8K token (bir LLM turu ~4K) ve günde 100 istek (tur başına 2).
  Demo provasında (2026-12-16) ardışık sorularda 3. adımdan sonra turlar LLM'siz moda düştü; aynı gün günlük istek
  sınırı da doldu. Canlı demoda sorular arasında ~30 sn beklenmeli ve demo günü başka LLM ölçümü yapılmamalı.
- **Kapsam dışı soruda ilgisiz kartlar (LLM'li):** 2026-12-21 provasında "Yarın hava nasıl olacak?" sorusunun altında
  ilgisiz tarif kartları gösterildi; düzeltildi: analiz soruyu tarif dışı bulursa arama yapılmaz, kart gösterilmez.
- **Gerçek kullanıcı yok:** ölçümler gerçek kullanıcı sorularıyla yapılmadı; Ahmet'in iki seti (121 kayıt) tek kişinin,
  havuz (120) ve DeepSeek (39) soruları yapay zekâ araçlarının yazdığı sorulardır. Kategori başına 3–5 soru olduğu için kategori sonuçları gürültülü.
- **LLM sağlayıcı:** Groq ücretsiz planının token sınırı yoğun kullanımda tur başına uzun beklemeye yol açıyor;
  `qwen/qwen3.8-27b` Groq'ta "preview" modelidir.
- **Gelecek çalışmalar:** gerçek kullanıcılarla ve ayar yapılmadan yeni bir bağımsız set; diyet etiketlerinin veriye
  eklenmesi; paylaşılan oturum deposu (Redis).
