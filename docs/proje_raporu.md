# Türkçe Yemek Tarifi Asistanı — Proje Raporu (taslak)

Durum: taslak, 2026-12-15. Tez/sunum için kaynak metin. Bütün sayılar `reports/` altındaki dosyalardan alındı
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
5. **API ve arayüz** (`api/`): FastAPI (`/api/chat`, `/api/recipes/{id}`, `/api/session/reset`, `/api/health`),
   bellek içi oturum deposu, tek sayfalık vanilla HTML/JS arayüz (dış istek yok, metinler yalnızca `textContent`).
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
- v1, v2 ve v3'ü projeyi geliştiren oturum yazdı; tam bağımsız değiller.

## 6. Sonuçlar

| set | hat | nDCG@5 | MRR | ek | durum | kaynak |
|---|---|---|---|---|---|---|
| v1 test (61) | LLM'siz, hibrit-ağırlıklı | 0,850 | 0,921 | yanlış ret %2,1 | **iyimser** | `retrieval_eval.md` |
| v2 (60) | LLM'siz, hibrit-ağırlıklı | 0,494 | 0,541 | yanlış ret %23,4 | tek ölçüm | `retrieval_eval.md` (c00fde1) |
| v3 test (32) | LLM'siz | 0,630 | 0,740 | hariç tutma ihlali %47,5 | tek ölçüm | `llm_eval.md` |
| v3 test (32) | LLM'li (qwen3.8-27b) | 0,749 | 0,834 | hariç tutma ihlali %0; uydurma atıf %0 | tek ölçüm | `llm_eval.md` |
| v3 ayar alt kümesi (10) | LLM'li, Faz 3b öncesi → sonrası | 0,701 → 0,783 | rapor dosyasında yok | ret politikası %80 → %100 | **kirli** | README ölçüm özeti |
| Ahmet (76) | LLM'siz | 0,545 | 0,612 | davranış uyumu %67,1 | bağımsız | `ahmet_set_eval.md` |
| Ahmet (76) | LLM'li (qwen3.8-27b) | 0,539 | 0,616 | davranış uyumu %72,4; uydurma atıf 0 | bağımsız | `ahmet_set_eval.md` |
| Ahmet (76) | LLM'siz, 1. düzeltme | 0,613 | 0,676 | davranış uyumu %84,2 | **kirli / iyimser** | `ahmet_set_eval.md` |
| Ahmet (76) | LLM'siz, 2. düzeltme | 0,629 | 0,689 | davranış uyumu %92,1; yanlış ret %6,9 | **kirli / iyimser** | `ahmet_set_eval.md` |
| Ahmet (76) | LLM'li, düzeltmeler sonrası | rapor dosyasında yok | rapor dosyasında yok | | | |

**Ölçümleri etkileyen hata (2026-12-15'te bulundu, 97aee13):** tarif kartı sorgusunda malzeme ve yapılış sütunları
yer değiştirmişti; Faz 3'ten (6af5017) bu yana LLM bağlamında "malzemeler:" satırında yapılış metni, "yapılış:"
satırında kanonik malzemeler vardı. Yukarıdaki LLM'li sonuçlar bu bağlamla alındı. Getirme ölçümleri (nDCG@5, MRR)
etkilenmez; LLM yanıt metni ve "veride yok" sıcaklık notu etkilenmiş olabilir. Düzeltilmiş bağlamla LLM'li yeniden
ölçüm yapılmadı.

## 7. Ana bulgu

Kendi yazılan setlerde görülen kazançlar bağımsız sette tekrar etmedi:

- v1'de hibrit nDCG@5 0,850 iken v2'de 0,494'e düştü.
- v3'te LLM normalizasyonu nDCG@5'i 0,630'dan 0,749'a çıkardı. Ahmet'in bağımsız setinde ise LLM'li ve LLM'siz hat
  pratikte aynı (0,539 / 0,545).
- LLM'in bağımsız setteki katkısı getirme kalitesinde değil, davranışta: davranış uyumu %67,1 → %72,4. Her iki hatta
  da uydurma atıf ve hariç tutma ihlali yok.
- Sonuç: geliştiricinin yazdığı sorular sistemi olduğundan iyi gösteriyor. Gerçek kullanıcı sorularıyla, ayar
  yapılmadan ölçmek gerekir.

## 8. Güvenlik ve akademi kriterleri

Ayrıntı: `docs/akademi_denetim.md`.

- **Gizli bilgiler:** `.env` yalnızca `config.py` tarafından okunur. Veritabanı şifresinin varsayılanı yoktur. API
  anahtarları yazdırılmaz ve loglanmaz. Git geçmişinde anahtar ya da şifre yok.
- **SQL:** her sorgu parametrelidir. Web API'deki tarif kimliği biçim kalıbıyla doğrulanır (422), bulunamazsa 404.
- **Ağ ve arayüz:** veritabanı ve web sunucusu yalnızca 127.0.0.1'e açık, CORS yok. Arayüz yalnızca `textContent`
  kullanır ve dış istek yapmaz.
- **LLM:** atıflar sonuç kümesine karşı denetlenir; sonuç yoksa LLM çağrılmaz.
- **Bağımlılıklar:** `pip-audit -r requirements.txt` → bulgu yok (torch 2.13.0, setuptools ≥ 84.1.0 sonrası).
- **Kod kalitesi:**
  - SOLID: asistan ve getirici yalnızca protokollere bağlı; kompozisyon kökleri `build_assistant` ve `api/main.py`.
  - Herkese açık fonksiyonlarda docstring 189/189 (denetim tarihinde).
  - TDD; 359 birim ve entegrasyon testi (2026-12-15).
- **Veri gizliliği:** Groq sözleşmesi 4.2'ye göre girdi ve çıktılar eğitimde kullanılmaz. Varsayılan saklama yok,
  inceleme logları en fazla 30 gün tutulur (README).

## 9. Sınırlamalar ve gelecek çalışmalar

- Veri setinde porsiyon, süre, kalori ve diyet etiketi yok.
- Ölçümler gerçek kullanıcı sorularıyla yapılmadı. Ahmet seti dışındaki setleri geliştirici yazdı; Ahmet seti de artık
  kirli.
- LLM'siz modda kalan hatalar:
  - ek almış yazım hataları ("tavuk gogsuyle"),
  - bazı belirsiz cümleler,
  - bağlamsız ikame soruları.
- LLM'li modda veride olmayan yemeklerin reddi zayıf (Ahmet setinde S6 reddi %50).
- Groq ücretsiz planının token sınırı, yoğun kullanımda tur başına uzun beklemeye yol açıyor.
  `qwen/qwen3.8-27b` Groq'ta "preview" modelidir.
- Web demosu tek veritabanı bağlantısı ve bellek içi oturumla çalışıyor. Çok kullanıcı için bağlantı havuzu ve paylaşılan
  oturum deposu (ör. Redis) gerekir.
- Gelecek çalışmalar:
  - yeni ve bağımsız bir soru setiyle ölçüm (gerçek kullanıcılar, ayar yapılmadan),
  - düzeltilmiş tarif kartı bağlamıyla LLM'li yeniden ölçüm,
  - tek malzemeli ve konuşma dilli soruların güven sinyali,
  - diyet etiketlerinin veriye eklenmesi.
