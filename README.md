# codein-kostu-230501027
RAG mimarisi kullanılarak geliştirilen yapay zekâ destekli yemek tarifi asistanı. Kullanıcıların mevcut malzemelerine göre uygun tarifler sunar ve yemek tarifleri hakkında soruları yanıtlar.

**Türkçe Yemek Tarifi Asistanı (RAG)**
Kullanıcının elindeki malzemelere, istediği yemek türüne ya da sorduğu yemeğe göre **yalnızca veri setindeki
tariflerden** öneri yapan, eksik malzemeleri söyleyen ve her öneride kaynak tarifi gösteren Türkçe bir tarif asistanı
(retrieval-augmented generation). Veride olmayan bir yemek sorulduğunda tarif uydurmaz, "veride bulunamadı" der.

Durum: **Faz 4** — veri hattı (Faz 1), LLM'siz hibrit arama (Faz 2), LLM ile soru analizi + kaynağa dayalı yanıt
(Faz 3/3b), yerel web demosu (Faz 4).

## Mimari

```
data/raw/datav2.csv
   │  ingest/ (temizleme, kural tabanlı malzeme ayrıştırma, kanonik sözlük eşleme)
   ▼
tarayıcı (api/static/index.html) ─► FastAPI (api/: /api/chat, /api/health, /api/session/reset; SessionStore,
                                   LLM bekleme sınırı aşılırsa turu LLM'siz yanıtlar) ─► RecipeAssistant (aşağısı)

PostgreSQL 17 + pgvector  (tarifler, malzemeler, kategoriler, FTS, pg_trgm, bge-m3 embedding'leri + HNSW)
   ▲
   │  retrieval/hybrid.py: yapısal eşleştirici (kapsama, eksikler) + tam metin + anlamsal + başlık benzerliği
   │                       → ağırlıklı skor + güven eşiği (eşik altı: ret)
kullanıcı mesajı ─► llm/analysis.py: LLM yalnızca normalizasyon (yazım, yemek adı, niyet; JSON + Pydantic)
                    • malzemelerin kanonik karşılığı KODLA (sözlük) • LLM hatasında kural tabanlı ayrıştırıcı
                    • konuşma durumu: eldeki malzemeler, hariç tutulanlar, aktif tarif (takip soruları)
                  ─► llm/answer.py: atıflı yanıt [tarif-id]; eksik malzeme, kaynak listesi, porsiyon/süre ve
                    ikame notları KODLA eklenir; sonuç setinde olmayan atıf çıkarılır; boş sonuçta LLM çağrılmaz
```

Bileşenler protokollerle ayrılır ve dışarıdan verilir (bağımlılık enjeksiyonu): `Retriever`, `Embedder`, `LLMClient`,
`QueryAnalyzer`. Testler sahte LLM/embedder ile ağ ve GPU olmadan çalışır.

## Kurulum

Gereksinimler: Python 3.14, Docker Desktop, (isteğe bağlı) NVIDIA GPU.

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env   # sonra .env içinde şifre ve (LLM için) GROQ_API_KEY doldurun
docker compose up -d
```

- `pip install -r requirements.txt` torch'un **CPU** sürümünü kurar (`2.13.0+cpu`); her şey çalışır, embedding daha
  yavaştır. NVIDIA GPU için ardından:
  `.venv\Scripts\python.exe -m pip install --index-url https://download.pytorch.org/whl/cu130 torch==2.13.0`
- İlk tam kurulumda sırayla (komutlar aşağıdaki bölümlerde):
  1. Ham veri: `.venv\Scripts\hf.exe download mertbozkurt/turkish-recipe datav2.csv --repo-type dataset --local-dir data/raw`
  2. Veri hattı: `python -m recipe_assistant.ingest.pipeline` → `data/processed/recipes.jsonl`
  3. Veritabanı: `python -m recipe_assistant.db.load_recipes` (göçler + tarifler + malzeme sözlüğü)
  4. Embedding'ler: `python -m recipe_assistant.embedding.store` (bge-m3 ilk çalıştırmada `models/` klasörüne indirilir,
     diskte yaklaşık 4,3 GB; tekrar çalıştırmak yalnızca değişen tarifleri kodlar)
  5. Web demosu ya da CLI.

### Ortam değişkenleri (`.env`, yalnızca `src/recipe_assistant/config.py` okur)

| değişken | açıklama | varsayılan |
|---|---|---|
| `POSTGRES_HOST` / `POSTGRES_PORT` | veritabanı adresi (Docker yalnızca 127.0.0.1'e açar) | 127.0.0.1 / 5432 |
| `POSTGRES_USER` / `POSTGRES_DB` | kullanıcı / veritabanı | recipe / recipes |
| `POSTGRES_PASSWORD` | şifre (varsayılanı yok, zorunlu) | — |
| `EMBEDDING_MODEL` | embedding modeli | BAAI/bge-m3 |
| `LLM_PROVIDER` | `groq` \| `mistral` \| `ollama` (ollama uygulanmadı) | groq |
| `GROQ_API_KEY` / `MISTRAL_API_KEY` | sağlayıcı anahtarı (yazdırılmaz, loglanmaz) | — |
| `LLM_MODEL` | sohbet modeli (boşsa sağlayıcı varsayılanı) | qwen/qwen3.8-27b |

## Hattı çalıştırma

```powershell
$env:PYTHONPATH = "src"
.venv\Scripts\python.exe -m recipe_assistant.ingest.pipeline
```

Girdi: `data/raw/datav2.csv` (değiştirilmez). Çıktılar:

- `data/processed/recipes.jsonl` — her satır bir `Recipe` (şema: `src/recipe_assistant/schema.py`)
- `reports/cleaning_report.md` — temizleme istatistikleri

Birim testleri (359) yerel geliştirme deposunda tutulmaktadır. Değerlendirme setleri (`data/eval/`) ve ham çalıştırma çıktıları (`reports/llm_runs/`) da yerel depoda kalır; ölçüm sonuçları `reports/` altındaki raporlardadır.

## Veritabanı (PostgreSQL 17 + pgvector)

Gereksinim: Docker Desktop. İlk kurulumda `.env.example`'ı `.env` olarak kopyalayıp güçlü bir şifre girin (`.env` git'e girmez).

```powershell
docker compose up -d
docker compose ps
```

```powershell
$env:PYTHONPATH = "src"; .venv\Scripts\python.exe -m recipe_assistant.db.load_recipes
```

- Ayarlar: `.env` yalnızca `src/recipe_assistant/config.py` tarafından okunur (yollar + `POSTGRES_HOST/PORT/USER/DB/PASSWORD`). Şifrenin varsayılanı yoktur; tanımlı değilse açık bir hata verilir.
- İmaj `pgvector/pgvector:0.8.2-pg17`, port yalnızca `127.0.0.1:5432` (`.env` içindeki `POSTGRES_PORT` ile değişir), veri `codein_pgdata` volume'ünde.
- Yükleyici önce `db/migrations/*.sql` dosyalarını uygular (idempotent), sonra `data/processed/recipes.jsonl`'i tek transaction'da yükler. `content_hash` değişmeyen tarifler atlanır; tekrar çalıştırmak kopya oluşturmaz.
- Aynı komut ardından kanonik malzeme sözlüğünü (`data/dictionary/ingredients.csv`) `ingredients` / `ingredient_synonyms` tablolarına yükler ve her malzeme satırını eşler (`recipe_ingredient_canonicals`; çoklu satırlar — "Tuz, karabiber" — birden çok bağlantı alır). Sözlüğü düzenleyip komutu tekrar çalıştırmak yeterli.
- Sözlük gözden geçirme raporu: `$env:PYTHONPATH = "src"; .venv\Scripts\python.exe scripts\dictionary_review.py` → `reports/dictionary_review.md`
- Pantry staple ve gereç (`is_pantry_staple`, `is_equipment`) sözlük CSV'sinde 0/1 sütunlarıdır; değiştirip yükleme komutunu tekrar çalıştırın.
- İpucu/teknik adayları (`recipes.is_tip_candidate`, kural `ingest/tips.py`) silinmez; liste: `scripts\non_recipe_candidates.py` → `reports/non_recipe_candidates.md`
- Entegrasyon testleri geçici `recipes_test` veritabanını kullanır; veritabanı yoksa atlanır.

## Sohbet (CLI) ve LLM sağlayıcısı

```powershell
$env:PYTHONPATH = "src"
.venv\Scripts\python.exe -m recipe_assistant.cli            # LLM'li (LLM_PROVIDER, anahtar .env'de)
.venv\Scripts\python.exe -m recipe_assistant.cli --no-llm   # LLM'siz: kural tabanlı analiz, kodla kaynak listesi
```

`--debug` niyeti, analiz kaynağını, getirilen tarif ID'lerini ve konuşma durumunu gösterir. Ayarlar `.env`'de
(`.env.example`): `LLM_PROVIDER=groq|mistral|ollama`, `GROQ_API_KEY`, `MISTRAL_API_KEY`, `LLM_MODEL`. Anahtarlar yalnızca
`config.py` üzerinden okunur ve hiçbir yerde yazdırılmaz. İstemci standart kütüphane ile OpenAI uyumlu uç noktaya
bağlanır (ek SDK yok); 429'da `retry-after`'a uyar, istemci tarafında dakikalık istek/token sınırı uygular.

Sağlayıcı notları (2026-12-08'de doğrulandı):
- **Groq** (varsayılan): ücretsiz planda API açık; model başına yaklaşık 30 istek/dk, 8K token/dk, 200K token/gün
  (kendi hesabınızın limitleri: console.groq.com/settings/limits).
  - Eğitim: Groq Services Agreement madde 4.2'ye göre Groq girdi ve çıktıları müşteri açıkça izin vermedikçe eğitim ya
    da ince ayar için kullanamaz (https://console.groq.com/docs/legal/services-agreement, "Last Modified: June 22, 2026").
  - Saklama: çıkarım istekleri için müşteri verisi varsayılan olarak saklanmaz; yalnızca hata giderme ya da şüpheli
    kötüye kullanım incelemesi için girdi/çıktılar geçici olarak loglanabilir ve en fazla 30 gün tutulur (yasal zorunluluk
    hariç). Data Controls ayarlarından Zero Data Retention açılabilir (https://console.groq.com/docs/your-data;
    sözleşme bunu "uygun müşteriler" için diyor, sayfa "tüm müşteriler" diyor). Saklanan veri ABD'de (GCP) tutulur.
  - Her iki sayfa 2026-12-08'de yeniden okundu.
- **Mistral**: ücretsiz (Free) modda API kapalı; istekler HTTP 402 (kod 2314) döner, kullandıkça öde gerekir.
  help.mistral.ai'ye göre ücretsiz modda girdi/çıktılar model eğitiminde kullanılabilir; kullandıkça öde planında
  Admin > Privacy'den kapatılabilir. İstemci kodda duruyor (`LLM_PROVIDER=mistral`).
- **Ollama**: yalnızca arayüz düzeyinde; henüz uygulanmadı.

## Web demosu (yalnızca yerel)

```powershell
$env:PYTHONPATH = "src"
.venv\Scripts\python.exe -m uvicorn recipe_assistant.api.main:build --factory --host 127.0.0.1 --port 8000
```

Tarayıcıda `http://127.0.0.1:8000`. LLM'siz çalıştırmak için önce `$env:API_NO_LLM = "1"`. Uç noktalar:
`GET /api/health` (veritabanı, LLM sağlayıcısı/modeli; anahtar dönmez), `POST /api/chat` (`{session_id, message}` →
`{answer, recipes:[{id, title, matched, missing}], notes, kind, mode}`), `POST /api/session/reset`,
`GET /api/recipes/{id}` ("Nasıl yapılır": malzeme satırları, adımlar, derece/süre; içerik doğrudan veritabanından,
kimlik biçimi doğrulanır → 422, bulunamazsa 404).

Arayüz: tek sayfa, vanilla HTML/CSS/JS, dış istek yok. Masaüstünde (≥1024 px) solda sohbet, sağda tarif paneli;
"Nasıl yapılır" seçilen tarifin malzemelerini (elinde var / eksik işaretli), pişirme bilgilerini (derece/süre) ve
adımlarını panelde açar. Telefonda panel alttan açılan bir sayfadır (kapat düğmesi, Esc). Koyu tema sistem ayarına göre
otomatik açılır; iki temada da WCAG AA kontrast.

![Masaüstü, tarif paneli açık](reports/ui/panel_acik_1280x900_v3.jpg)

Diğer ekran görüntüleri (koyu tema, telefonda alt sayfa): `reports/ui/*_v3.jpg`.

- Sunucu yalnızca 127.0.0.1'e bağlanır; CORS yok; mesaj 1–500 karakter (Pydantic); beklenmeyen hatada genel mesaj döner.
  Arayüz metni yalnızca `textContent` ile basar.
- Groq kotası: bir turda LLM beklemesi `API_LLM_MAX_WAIT_S` (varsayılan 20 sn) sınırını aşarsa ya da 429 gelirse o tur
  LLM'siz hatla yanıtlanır; yanıtta `mode: "kural"` ve "LLM'siz mod" notu olur. CLI ve değerlendirme betikleri eskisi gibi bekler.
- Oturumlar `SessionStore` arayüzünün bellek içi uygulamasında (`API_SESSION_TTL_S`, `API_MAX_SESSIONS`). **Ölçeklenme
  notu:** çok kullanıcı/çok süreç için Redis gibi paylaşılan bir depo aynı arayüzle eklenebilir; veritabanı tek
  bağlantı + kilitle kullanılıyor, çok kullanıcıda bağlantı havuzu gerekir (şimdilik uygulanmadı).

## Yapay zekâ kullanımı

- **LLM (Groq, `qwen/qwen3.8-27b`):** yalnızca (1) soru normalizasyonu — yazım düzeltme, yemek adının Türkçe yazımı,
  niyet, tek başına anlaşılır arama cümlesi — ve (2) bulunan tariflerden yanıt metni yazmak için kullanılır.
  Tarif seçimini veritabanı ve kod yapar; eksik malzemeler, kapsama, kaynak listesi, ret kararı ve notlar koddan gelir.
  Model seçimi: `reports/llm_model_selection.md`.
- **Embedding (`BAAI/bge-m3`, yerel GPU):** anlamsal arama; seçim `reports/embedding_eval.md`.
- **Veri gizliliği:** gönderilen içerik kullanıcı sorusu ve bulunan tarif özetleridir. Groq için yukarıdaki sağlayıcı
  notlarına bakın (sözleşme 4.2: eğitimde/ince ayarda kullanılamaz; varsayılan saklama yok, en fazla 30 gün inceleme logu).
- Değerlendirmede LLM hakem kullanılmadı; ölçütleri kod hesaplar.

## Ölçüm özeti

Ayrıntılar raporlarda; sayılar raporlardan alınmıştır.

| ölçüm | sonuç | not |
|---|---|---|
| Embedding kıyası (v1 test, yalnız embedding) | bge-m3 MRR@10 0,884; e5-large 0,764; e5-base 0,693 | `reports/embedding_eval.md` |
| Hibrit arama, v1 test (LLM'siz) | nDCG@5 0,850, MRR 0,921 | **iyimser**: ayrıştırıcı v1 soruları görülerek geliştirildi |
| Hibrit arama, v2 (60 soru, tek ölçüm, LLM'siz) | nDCG@5 0,494, MRR 0,541, yanlış ret %23,4 | daha gerçekçi; geliştirme deposundaki `reports/retrieval_eval.md`'nin eski sürümü (rapor sonradan v2 bölümü olmadan yeniden üretildi); `docs/proje_raporu.md` |
| v3 test (32 soru, tek ölçüm) LLM'li / LLM'siz | nDCG@5 0,749 / 0,630; hariç tutma ihlali %0 / %47,5 | 26 LLM yanıtında uydurma atıf 0; `reports/llm_eval.md` |
| Faz 3b düzeltmeleri, v3 ayar alt kümesi (10 soru, LLM'li) | nDCG@5 0,701 → 0,783; ret politikası %80 → %100 | küçük örneklem; v3 test bölümü artık kirli |

Değerlendirme setlerini (v2, v3) de bu projeyi geliştiren oturum yazdı; tam bağımsız değiller. Bağımsız ölçüm için
`docs/v3_ahmet_sablon.md`.

## Bilinen sınırlamalar

- Veri setinde porsiyon ve pişirme süresi yok; asistan bunu söyler, sayı vermez.
- LLM'siz çalışmada veride olmayan yemekleri reddetme zayıf (v3 ayar %50).
- Kısa yemek adlarındaki harf hataları ("menemn") başlık benzerliğiyle yakalanmıyor.
- Groq ücretsiz planı: 8K token/dk sınırı yoğun kullanımda tur başına ~1 dk beklemeye yol açabilir; `qwen/qwen3.8-27b`
  Groq'ta "preview" modeldir (kaldırılırsa `LLM_MODEL=openai/gpt-oss-120b`).
- Ölçümler sentetik/oturum yazımı sorularla yapıldı; gerçek kullanıcı sorularıyla ölçülmedi.

## Değerlendirme

Komutlar `$env:PYTHONPATH = "src"` ile, `.venv\Scripts\python.exe` üzerinden çalıştırılır.

- Ayrıştırma + eşleme altın kümesi: `data/eval/ingredient_gold.csv` (100 satır, elle etiketli; örneklem `scripts\sample_gold.py`, seed=42). Ölçüm: `scripts\eval_ingredients.py` → `reports/ingredient_eval.md`
- Retrieval soru seti: `scripts\build_eval_queries.py` (DB gerekir) → `data/eval/queries_v1.jsonl` (120 soru) ve `reports/eval_set_review.md`
- Embedding modeli kıyası: `scripts\eval_embeddings.py` (DB + modeller `models/`, GPU önerilir; embedding'leri idempotent yükler) → `reports/embedding_eval.md`
- Getirme karşılaştırması (yalnız-embedding / yapısal+keyword / hibrit-ağırlıklı / hibrit-RRF; ağırlık ve eşik ayar bölümünde seçilir, sonuçlar test bölümünde): `scripts\eval_retrieval.py` → `reports/retrieval_eval.md` (`--v2`: dondurulmuş v2 seti, tek seferlik)
- Faz 3 (LLM): `$env:PYTHONPATH="src;scripts"; .venv\Scripts\python.exe scripts\eval_llm.py --select | --tune ETIKET | --final MODEL` → `reports/llm_model_selection.md`, `reports/llm_eval.md` (sonuçlar `reports/llm_runs/`'a soru soru yazılır; yarıda kalan çalıştırma kaldığı yerden sürer)

## Yapı

- `ingest/clean.py` — liste ayrıştırma, NFC, alt başlıklar (`Üzeri İçin:`), yapışık liste ve bitişik birim düzeltme
- `ingest/ingredients.py` — kural tabanlı (regex) malzeme satırı ayrıştırıcı: miktar, aralık, kesir, birim, ad, not, isteğe bağlı
- `ingest/pipeline.py` — tekilleştirme, `recipe_id`, JSONL ve rapor
- `ingest/canonical.py` — malzeme adı normalizasyonu ve kanonik sözlüğe eşleme
- `db/` — bağlantı, `load_recipes.py` (tarifler), `load_dictionary.py` (sözlük + eşleme)
- `embedding/` — `Embedder` protokolü, sentence-transformers uygulaması, `store.py` (3 temsil, idempotent yükleme, model başına kısmi HNSW indeksi)
- `llm/` — `LLMClient` protokolü, OpenAI uyumlu istemci (Groq/Mistral), hız sınırlayıcı, `FakeLLMClient`; `analysis.py` (LLM normalizasyonu + kural tabanlı yedek, konuşma durumu), `answer.py` (kaynağa dayalı yanıt, atıf denetimi)
- `assistant.py` (analiz → hibrit getirme → yanıt), `cli.py`
- `api/` — FastAPI uygulama fabrikası (`app.py`), şemalar, `SessionStore`, sohbet servisi (LLM'siz yedek), kompozisyon kökü (`main.py`), `static/index.html`
- `retrieval/` — `query_parser.py` (LLM'siz malzeme/hariç tutma/kategori/adet çıkarımı), `structured.py` (kapsama + eksik listesi), `keyword.py` (PostgreSQL FTS), `semantic.py` (pgvector), `hybrid.py` (ağırlıklı skor / RRF + güven eşiği), `metrics.py`

## Veri kaynağı ve lisans

Tarifler **ye-mek.net** kaynaklıdır ve Hugging Face'teki
[`mertbozkurt/turkish-recipe`](https://huggingface.co/datasets/mertbozkurt/turkish-recipe) veri seti (MIT) üzerinden alınmıştır.
Tarif metinlerinin telif hakları özgün sahiplerine aittir; bu proje yalnızca **akademik/araştırma amaçlıdır**,
her kayıtta kaynak atfı (`source_name`, `source_dataset`, `license_note`) tutulur. Ticari kullanım için ayrıca izin gerekir.
