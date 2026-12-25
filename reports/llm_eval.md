# Faz 3 değerlendirmesi: LLM'li soru analizi ve kaynağa dayalı yanıt (v3)

Üretim: `scripts/eval_llm.py`. Set: `data/eval/queries_v3.jsonl` (60 soru, Faz 3 kodundan önce dondurulmuş;
SHA-256 `254ab5c2…87e` her çalıştırmada doğrulanır). Tohum 42 ile senaryo bazında katmanlı bölme: ayar 28 / test 32.
Model seçimi yalnızca ayar bölümünden 10 soruda yapıldı (`reports/llm_model_selection.md`); test bölümü seçilen
modelle **bir kez** ölçüldü. Her iki hat da aynı hibrit getiriciyi (bge-m3, v1 ayar bölümünde seçilmiş ağırlık/eşik)
kullanır; fark yalnızca soru analizidir (LLM normalizasyonu ↔ kural tabanlı ayrıştırıcı) ve yanıt metnidir.

**Bağımsızlık uyarısı:** v3 sorularını, kodu da yazan yapay zekâ kodlama asistanı hazırladı. Set, dil modeli kodundan önce donduruldu, ama yazarı aynı:
tam bağımsız sayılmaz. Bağımsız ölçüm için `data/eval/queries_v3_kullanici_template.jsonl` + `docs/v3_kullanici_sablon.md`.

## Sonuçlar (v3 test, 32 soru)

| ölçüt | LLM'siz (kural tabanlı analiz) | LLM'li (qwen/qwen3.8-27b) |
|---|---|---|
| R@5 | 0.608 | 0.736 |
| P@5 | 0.512 | 0.624 |
| MRR | 0.740 | 0.834 |
| nDCG@5 | 0.630 | 0.749 |
| S5_ret | 100.0% | 100.0% |
| S6_ret | 75.0% | 25.0% |
| false_reject | 20.0% | 8.0% |
| excl_violation | 47.5% | 0.0% |
| policy | 71.9% | 84.4% |
| turn_p50 | 0.112 | 3.272 |
| turn_p95 | 0.331 | 59.541 |
| citation_precision | — | 100.0% |
| fabricated_rate | — | 0.0% |
| uncited_rate | — | 3.8% |
| llm_answers | — | 26 |
| fallback_answers | — | 0 |
| analysis_fallback | — | 0.0% |
| substitution_tagged | — | 0/0 |
| meta_noted | — | 0/0 |
| requests | — | 66 |
| retries | — | 2 |
| tokens | — | 80808 |


Ölçüt notları:
- R@5 kırpılmış recall, P@5, MRR@10, nDCG@5: cevaplanması gereken 25 soruda, son turun getirme sonucu üzerinden.
- `S5_ret` / `S6_ret`: getiricinin boş dönmesi (ret). `false_reject`: cevaplanması gereken sorunun boş dönmesi.
- `excl_violation`: `excluded_canonicals` alanlı sorularda ilk 10 sonuçta hariç malzemeyi içeren tarif oranı.
- `policy`: S5 → soru sorma şablonu, S6 → "veride bulunamadı" şablonu, diğerleri → yanıt. Kesin şablon eşleşmesi
  ister; S6'da LLM'in "bu yemek veride yok" diye yazdığı yanıtlar da ihlal sayılır (aşağıya bakın).
- `citation_precision`: LLM'in verdiği `[id]` atıflarından dönen sette olanların oranı (kontrolden önce).
  `fabricated_rate`: sette olmayan bir ID'ye atıf yapan yanıt oranı. `uncited_rate`: hiç geçerli atıf vermeyen yanıt.
- `turn_p50/p95`: tur başına süre (sn). p95, ücretsiz plandaki 8K token/dk sınırı için **istemci tarafı sınırlayıcının
  bekleme süresini** içerir (~58 sn); modelin kendi yanıt süresi 1–3 sn.
- `requests` / `tokens`: 32 soru için toplam API çağrısı (analiz + yanıt; S7'de her tur) ve token. Soru başına
  ortalama ~2.500 token; günlük 200K sınırının ~%40'ı. 2 yeniden deneme (429) oldu.

## Yorum

- **Getirme:** LLM normalizasyonu nDCG@5'i 0,630 → 0,749, MRR'yi 0,740 → 0,834 yükseltti; yanlış ret %20 → %8.
  En büyük kazanç çoklu yazım hatalı (S3) ve hariç tutmalı sorularda: kural tabanlı ayrıştırıcı "soğn", "brokolii"
  gibi sözcükleri ve "kullanmayalım" gibi olumsuzlamaları kaçırıyordu; hariç tutma ihlali %47,5 → %0.
- **Ret (S6):** LLM'li hatta getirici S6 sorularının yalnızca %25'ini reddetti (kural tabanlıda %75). LLM yemek adını
  düzgün yazınca ("Hünkar pilavı") sözcükler veride bulunuyor ve "bilinmeyen sözcük" reddi devreye girmiyor. Ancak yanıt
  katmanı uydurmadı: reddedilmeyen 3 S6 sorusunun 3'ünde de yanıt "bu tarif veride bulunmuyor" dedi ve yalnızca veride
  olan benzer tarifleri gösterdi (ör. "Balık ekmek" → "listede balık ekmek tarifi bulunmuyor", Köfte Ekmek önerisi).
  Kesin politika ölçütü bunları ihlal sayıyor.
- **Atıf:** 26 LLM yanıtında 0 uydurma atıf (dönen sette olmayan ID yok), 1 yanıtta atıf eksik. Eksikler ve kaynak
  listesi kodla eklendiği için atıfsız yanıtta da kaynak görünür.
- **Analiz yedeği:** test bölümünde LLM analizi hiç kural tabanlıya düşmedi (geçersiz JSON'da bir kez yeniden deneme var).
- **Porsiyon/süre ve ikame:** test bölümünde porsiyon/süre ya da "yerine" soran soru düşmedi (0/0), bu kurallar bu
  ölçümde sınanmadı; birim testleri ve ayar örnekleri dışında doğrulanmadı. (Ayar bölümünde bir ikame sorusunda üç
  model de etiketi yazmadı: 0/1. Bu, istem kuralının yetmediğini gösteriyor; kodla etiketleme gerekebilir.)

## Model seçimi (ayar bölümü, 10 soru)

`openai/gpt-oss-20b`, `openai/gpt-oss-120b`, `qwen/qwen3.8-27b` karşılaştırıldı (ayrıntı ve tüm yanıtlar:
`reports/llm_model_selection.md`). JSON geçerliliği (analizin kural tabanlıya düşmeme oranı): qwen %100, gpt-oss-20b
%90, gpt-oss-120b %60. Medyan tur süresi: gpt-oss-20b 1,3 sn, diğerleri ~2,5 sn. Türkçe kaliteyi yapay zekâ
kodlama asistanı yanıtları okuyarak değerlendirdi: gpt-oss-20b maddeli ve yer yer tuhaf ikameler öneriyor ("soğan yerine biberiye"); gpt-oss-120b ve
qwen akıcı. Seçim **qwen/qwen3.8-27b**. Risk: Groq'ta "preview" model; kaldırılırsa `LLM_MODEL=openai/gpt-oss-120b`.

**Öz-değerlendirme yanlılığı:** Değerlendirmede LLM hakem kullanılmadı. Atıf, uydurma, ret ve getirme ölçütlerini kod
hesaplıyor. Türkçe kaliteyi yapay zekâ kodlama asistanı okuyarak değerlendirdi; bu öznel ve geliştirici yanlılığı taşıyor.
Ragas kurulmadı: `pip install --dry-run ragas` 56 yeni paket getiriyor, aralarında 7 LangChain paketi ve `openai` var;
ana bağımlılıklara eklememe kararı gereği kurulmadı ve yerine yukarıdaki kod tabanlı denetimler kullanıldı.

## Bağlam ve token bütçesi

Yanıt üretimine k = 3 tarif gider; tarif başına başlık, kanonik malzemeler, kodla hesaplanmış eksikler ve yapılışın
ilk 500 karakteri. Analiz çağrısı ~600 girdi token'ı, yanıt çağrısı ~1.500–2.000 girdi token'ı. max_tokens: analiz 1.000,
yanıt 1.500 (akıl yürüten modeller için pay). Değerlendirme soru başına diske yazılıyor ve kesilirse kaldığı yerden sürüyor.

## Örnek sohbetler (v3 test, qwen/qwen3.8-27b, yanıtlar kısaltılmadan alıntı)

**1. Çoklu yazım hatası + hariç tutma** — "patatez ve yumurtta var, soğn olmasın"
> Patates ve yumurta var, soğan istemiyorsunuz. Verilen tariflerde soğan kullanılmıyor, bu yüzden aşağıdaki seçenekler
> size uygun: 1. **Fırında Patatesli Yumurta** [firinda-patatesli-yumurta-ece11975] … (Eksik malzeme: kaşar peyniri)
> 2. **Patatesli Omlet** [patatesli-omlet-62faba5e] … (Eksik malzeme: tereyağı) 3. **Patatesli Kavurmalı Yumurta** …
> Kaynak tarifler (veriden): … — eksik: kaşar peyniri / et / tereyağı

**2. Çok turlu** — "2 çorba önerir misin?" → "Bunlardan kırmızı mercimekli olanın tarifini ver."
> Verilen tariflerin üçü de kırmızı mercimek içerir. İşte bunlardan birinin tarifi: **Mercimekli Tarhana Çorbası**
> [mercimekli-tarhana-corbasi-2f39444b] 1. Yarım su bardağı toz tarhanayı 1 su bardağı suda eritin. …

**3. Veride olmayan yemek** — "Balık ekmek tarifi var mı?"
> Hayır, verdiğim tarif listesinde balık ekmek tarifi bulunmuyor. Sadece köfte ekmek [kofte-ekmek-30df4855], tavuklu
> ekmek kebabı [tavuklu-ekmek-kebabi-4b3e9cf3] ve fırında ekmekli tavuk kebabı [firinda-ekmekli-tavuk-kebabi-81107887]
> tariflerine sahibim.

## Kalan hatalar (test)

- S6 ret oranı LLM'li hatta düştü (%25); güvenlik yanıt katmanına kalıyor. Öneri: LLM'in `dish_name`'i varken başlık
  benzerliği zayıfsa (ör. < 0,8) getiriciyi reddettirmek — yeni bir ayar turu ister.
- "souffle" ve "spaghetti bolonez" (S8) reddedildi: LLM Türkçe yazımı ("sufle", "spagetti") vermedi ya da başlık
  eşleşmesi zayıf kaldı.
- Çok turda bağlam kaybı: "Mantı tarifi verir misin?" → "Yoğurdunu sarımsaksız yapsak olur mu?" ikinci turda mantı
  yerine yoğurtlu krep/poğaça getirildi (tek başına sorgu yemeği taşımadı).
- İkame etiketi istemle sağlanamadı (ayarda 0/1); porsiyon/süre ve ikame kuralları test bölümünde sınanmadı.
- Gecikme: ücretsiz planın 8K token/dk sınırı yüzünden yoğun kullanımda tur başına ~1 dk beklenebiliyor.

## Faz 3b: kalan hataların düzeltilmesi (2026-12-08)

Düzeltmeler yalnızca birim testleri, v1 ve v3 **ayar** bölümüyle doğrulandı. v3 test bölümündeki örnekler (souffle,
mantı takip sorusu, hünkar pilavı…) bu düzeltmeleri yönlendirdiği için o bölüm artık **kirli** sayılır ve yeniden
ölçülmedi (Groq günlük kotası da sınırdaydı). Bağımsız son ölçüm kullanıcının `docs/v3_kullanici_sablon.md`'ye göre yazacağı
sorularla yapılacak; bu rapor yazılırken o sorular henüz yoktu.

Düzeltmeler:
1. **Çok turlu bağlam:** konuşma durumu aktif tarifi (`active_recipe_id`) ve son öneri listesini tutar. Yeni niyet
   `followup`: LLM takip sorusunu işaretler (ve isterse listedeki sırasını verir); kural tabanlı hatta atıf/sıra
   sözcükleriyle ("onu", "bunun", "ikincisinin", "sonuncusu") tespit edilir. Takip sorusunda getirici çağrılmaz; yanıt
   yalnızca o tarifin kaynağına dayanır, öneri listesi korunur.
2. **İkame ve porsiyon/süre notları kodla:** soru ikame/değişiklik içeriyorsa ("yerine", "olmadan", "-sız yapsak") ya da
   yanıtta "yerine" geçiyorsa "genel öneri, kaynak veride yok" notunu kod ekler; porsiyon/süre sorusunda not koşulsuz eklenir.
3. **Veride olmayan yemek reddi:** LLM analizinde niyet `recipe` ve `dish_name` varsa getirici, adın (katlanmış ve
   Türkçe yazıma yaklaştırılmış biçimleriyle) bir başlıkta geçip geçmediğine bakar: geçiyorsa güven 1 ("humus" →
   "Pancarlı Humus"), geçmiyorsa 0 — sözcükler ayrı ayrı veride olsa bile ("Hünkar pilavı", "Kuzu güveç").
4. **Yabancı yazım:** başlık eşlemesi her öbeği Türkçe yazıma yaklaştırılmış ve çift ünsüzü tekleştirilmiş biçimleriyle
   de dener ("souffle" → "sufle", "spaghetti" → "spagetti", "hummus" → "humus"); LLM istemine genel yazım kuralı eklendi.
5. **Atıf düzeltme:** LLM bir kimliği harf hatasıyla yazarsa (sette çok benzeri varsa) kod düzeltir; benzeri yoksa çıkarır.

### Ayar bölümü önce / sonra

| ölçüt | LLM'li, ayar alt kümesi (10) önce (f631a90) | sonra | kural tabanlı, ayar (28) önce | sonra |
|---|---|---|---|---|
| R@5 | 0.688 | 0.787 | 0.721 | 0.721 |
| P@5 | 0.600 | 0.650 | 0.582 | 0.582 |
| MRR | 0.875 | 0.906 | 0.720 | 0.720 |
| nDCG@5 | 0.701 | 0.783 | 0.682 | 0.682 |
| S6 ret (getirici) | 0% (0/1) | 100% (1/1) | 50% | 50% |
| yanlış ret | 12.5% | 0.0% | 18.2% | 18.2% |
| ret politikası uyumu | 80% | 100% | 71.4% | 71.4% |
| atıfsız yanıt | 12.5% | 0.0% | — | — |
| ikame notu | 0/1 | 1/1 | — | — |
| atıf hassasiyeti | 100% | 94.4% | — | — |
| token (10 soru) | 22.861 | 24.881 | — | — |

- Alt küme yalnızca 10 soru (1 S6, 1 S8); farklar küçük örneklemde gürültülüdür. Aynı kodla iki çalıştırma arasında
  LLM'in "maydanozum yok"u bir kez hariç tutma, bir kez değil diye yorumlaması gibi değişkenlik görüldü.
- Atıf hassasiyetindeki düşüş: LLM gerçek bir kimliği harf hatasıyla yazdı ("havucu-…" / "havuclu-…") ve denetim onu
  çıkardı. Bunun üzerine 5. düzeltme (benzer kimliği düzeltme) eklendi; birim testiyle doğrulandı, kota nedeniyle
  LLM'le yeniden ölçülmedi.
- Kural tabanlı hat değişmedi: yemek adı sinyali yalnızca LLM analizinden gelir (`dish_name`), kural tabanlı ayrıştırıcı
  yemek adı çıkarmaz; bu yüzden onun S6 reddi %50'de kaldı.
- v1 test (eval_retrieval, kural tabanlı hibrit) değişmedi: nDCG@5 0,850, MRR 0,921 — gerileme yok.

### Kalan hatalar

- Kural tabanlı (LLM'siz) hatta veride olmayan yemek reddi zayıf (%50, ayar).
- Kısa adlardaki harf hatası ("menemn") başlık benzerliğiyle yakalanmıyor; LLM düzeltmezse yemek adı sinyali reddeder.
- Çok sayıda LLM çağrısında ücretsiz planın 8K token/dk sınırı tur başına ~1 dk beklemeye yol açabiliyor.
- Bağımsız (kullanıcının) soru setiyle ölçüm yapılmadı; v3 test bölümü kirli.
