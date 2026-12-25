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
tarayıcı (api/static/: index.html, chat.js, style.css, scene/) ─► FastAPI (api/: /api/chat, /api/health, /api/session/*; SessionStore,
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
docker compose up -d db
```

Uygulamayı da Docker'da çalıştırmak için aşağıdaki "Docker ile kurulum" bölümüne bakın.

- `pip install -r requirements.txt` torch'un **CPU** sürümünü kurar (`2.13.0+cpu`); her şey çalışır, embedding daha
  yavaştır. NVIDIA GPU için ardından:
  `.venv\Scripts\python.exe -m pip install --index-url https://download.pytorch.org/whl/cu130 torch==2.13.0`
- İlk tam kurulumda ardından, aynı pencerede sırayla (açıklamalar aşağıdaki bölümlerde):

```powershell
$env:PYTHONPATH = "src"
.venv\Scripts\hf.exe download mertbozkurt/turkish-recipe datav2.csv --repo-type dataset --local-dir data/raw   # ham veri
.venv\Scripts\python.exe -m recipe_assistant.ingest.pipeline      # veri hattı → data/processed/recipes.jsonl
.venv\Scripts\python.exe -m recipe_assistant.db.load_recipes      # göçler + tarifler + malzeme sözlüğü
.venv\Scripts\python.exe -m recipe_assistant.embedding.store      # embedding'ler
.venv\Scripts\python.exe -m uvicorn recipe_assistant.api.main:build --factory --host 127.0.0.1 --port 8000
```

  bge-m3 ilk kullanımda `models/` klasörüne indirilir (diskte yaklaşık 4,3 GB). Embedding adımı CPU'da yaklaşık 50 dakika
  sürer (2026-12-24 ölçümü; diğer adımlar indirme dışında birkaç dakika); tekrar çalıştırmak yalnızca değişen tarifleri kodlar. `GROQ_API_KEY` boşsa uygulama LLM'siz modda çalışır.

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
| `LLM_ANSWER_MAX_TOKENS` / `LLM_ANALYSIS_MAX_TOKENS` | modelin bir yanıtta / soru analizinde yazabileceği en çok token | 900 / 500 |
| `API_SESSION_TTL_S` / `API_MAX_SESSIONS` | web oturumu ömrü (sn) / en fazla oturum | 1800 / 100 |
| `API_LLM_MAX_WAIT_S` | web'de bir turda LLM için en fazla bekleme (sn); aşılırsa tur LLM'siz yanıtlanır | 20 |
| `DB_POOL_MIN` / `DB_POOL_MAX` | web API veritabanı bağlantı havuzu (1 ≤ min ≤ max) | 1 / 4 |
| `API_PORT` | yalnızca Docker: uygulamanın ana makinedeki portu (127.0.0.1) | 8000 |

## Docker ile kurulum

`docker compose up -d --build` iki servisi ayağa kaldırır: `db` (pgvector/pgvector:0.8.2-pg17, kalıcı `pgdata`
volume'u, sağlık kontrolü) ve `app` (web API, `Dockerfile`, Python 3.14, sağlık kontrolü `/api/health`). İki port da
yalnızca `127.0.0.1`'e açılır (`5432`, `API_PORT` → `http://127.0.0.1:8000`). Sırlar yalnızca `.env`'den gelir;
compose dosyasında gizli bilgi yoktur. Uygulama kapsayıcısında `POSTGRES_HOST=db` olarak ayarlanır.

- **GPU gerekmez:** imaj torch'un CPU sürümüyle kurulur (`2.13.0+cpu`). Soru başına embedding CPU'da birkaç yüz ms sürer.
- **Model imaja gömülmez:** `./models` klasörü kapsayıcıya bağlanır (`/app/models`). bge-m3 orada yoksa ilk
  çalıştırmada indirilir (~4,3 GB, ilk açılış birkaç dakika sürebilir). İmaj ~2,2 GB.
- `./data/raw` ve `./data/processed` da bağlanır; boş bir veritabanına ilk kurulum kapsayıcı içinden yapılabilir:

```powershell
docker compose up -d db
docker compose run --rm --no-deps app hf download mertbozkurt/turkish-recipe datav2.csv --repo-type dataset --local-dir data/raw
docker compose run --rm app python -m recipe_assistant.ingest.pipeline
docker compose run --rm app python -m recipe_assistant.db.load_recipes
docker compose run --rm app python -m recipe_assistant.embedding.store   # CPU'da ~45 dk (3.311 tarif × 3 temsil; 2026-12-22 ölçümü)
docker compose up -d --build
```

Doğrulama (2026-12-22): projenin temiz bir kopyasında, ayrı bir compose projesi ve boş bir volume ile yukarıdaki
komutlar sırayla uçtan uca çalıştırıldı (veri indirme, hat, yükleme, CPU'da embedding ~45 dk, uygulama; LLM'siz modda
iki soru yanıtlandı). Bulunan tek hata (imajda `reports/` klasörü yoktu) Dockerfile'da düzeltildi. Model, testte
indirilmek yerine var olan `models/` klasöründen salt okunur bağlandı.

## Hattı çalıştırma

```powershell
$env:PYTHONPATH = "src"
.venv\Scripts\python.exe -m recipe_assistant.ingest.pipeline
```

Girdi: `data/raw/datav2.csv` (değiştirilmez). Çıktılar:

- `data/processed/recipes.jsonl` — her satır bir `Recipe` (şema: `src/recipe_assistant/schema.py`)
- `reports/cleaning_report.md` — temizleme istatistikleri

Testler: `.venv\Scripts\python.exe -m pytest -q`. Not: birim testleri (`tests/`) ve değerlendirme setleri (`data/eval/`)
geliştirme deposunda tutulur, bu teslim deposuna konmadı; aşağıdaki test ve değerlendirme komutları o dosyaları ister.

## Veritabanı (PostgreSQL 17 + pgvector)

Gereksinim: Docker Desktop. İlk kurulumda `.env.example`'ı `.env` olarak kopyalayıp güçlü bir şifre girin (`.env` git'e girmez).

```powershell
docker compose up -d db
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
- Aynı adım `recipe_exclusion_tags` tablosunu da kurar: yalnızca dışlama süzgecinde sayılan etiketler ("güvenli taraf":
  "X ya da Y" satırında öbür seçenek, "sütlü çikolata" gibi şüpheli öbekler, eşlenemeyen satırda ve tarif adında geçen
  malzeme). Olumlu arama, eksik malzeme ve embedding metni bu tabloyu okumaz.
- Pantry staple ve gereç (`is_pantry_staple`, `is_equipment`) sözlük CSV'sinde 0/1 sütunlarıdır; değiştirip yükleme komutunu tekrar çalıştırın.
  Pantry staple'lar (tuz, su, karabiber, sıvı yağ, zeytinyağı, toz şeker, kırmızı pul biber) eksik sayılmaz; kartta "Evde var saydım" diye yazılır.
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
- **Groq** (varsayılan): ücretsiz planda API açık; model başına yaklaşık 30 istek/dk, 8K token/dk, 200K token/gün; `qwen/qwen3.8-27b` için günde 100 istek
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
`{answer, recipes:[{id, title, matched, missing}], notes, kind, mode, have, excluded:[{label, items}]}`),
`POST /api/session/filter/remove` (`{session_id, kind: have|excluded, label}`: şeritten malzeme ya da dışlama çipini
çıkarır, son aramayı LLM'siz yineler; oturum yoksa 404, çip oturumda yoksa 422), `POST /api/session/reset`,
`GET /api/recipes/{id}` ("Nasıl yapılır": malzeme satırları, adımlar, derece/süre; içerik doğrudan veritabanından,
kimlik biçimi doğrulanır → 422, bulunamazsa 404).

Arayüz: tek sayfa, derleme adımı olmayan HTML/CSS/JS, dış istek yok (font, resim ve three.js depodan sunulur).
`api/static/` altında: `index.html` (iskelet), `style.css` (görünüm), `chat.js` (sohbet, kartlar, tarif paneli), `scene/`
(arkadaki 3B mutfak), `assets3d/` (3B modeller ve stüdyo ışığı), `vendor/` (three.js), `fonts/`, `img/`. LLM yanıtındaki sınırlı Markdown (kalın, italik, numaralı/maddeli liste)
DOM düğümleriyle biçimlenir (`innerHTML` yok; yanıttaki HTML ve bağlantılar metin kalır); `[tarif-id]` atıfı, yanıtın
kaynak kümesindeyse tarif panelini açan "Kaynak" düğmesi olur. Masaüstünde (≥1024 px) solda sohbet, sağda tarif paneli;
"Nasıl yapılır" seçilen tarifin malzemelerini (elinde var / eksik işaretli), pişirme bilgilerini (derece/süre) ve
adımlarını panelde açar. Telefonda panel alttan açılan bir sayfadır (kapat düğmesi, Esc). Sayfa her zaman beyaz
açılır; koyu görünüm sağ üstteki ay düğmesiyle seçilir ve o tarayıcıda hatırlanır. İki görünümde de metin kontrastı WCAG AA.
Kartlardaki halka (ör. 3/4), temel malzemeler dışında tarifin kaç malzemesinin elde olduğunu gösterir. Kullanıcının
yazmadığı temel malzemeler "Evde var saydım: tuz, …" satırında durur; "tuzsuz" ya da "tuz yok" denirse o satıra girmez.
Karttaki "elinde var / eksik" bilgisi her turda şeritteki birikmiş listeden hesaplanır. Öneriler varken "tahin yok" denirse
tahin geçen tarifler çıkar, kalanlar aynı sırayla sürer; şeritten kaldırınca geri gelir. Hepsi
elenirse aynı istek tahinsiz yeniden aranır; o da boşsa ya da bir tarif seçilmişse yanıt o tarif için ikame yanıtıdır.
Eksiği olmayan tarifi yanıtın başında kod söyler (yalnızca malzeme adına bakar, miktarı denetlemez).
LLM'e ilk tarifin yapılışı tam (4.000 karaktere kadar), diğer ikisininki 1.500 karaktere kadar (`config.py`) gider; metin cümle sonunda kesilir, işaretlenir ve
modelden devamını tahmin etmemesi istenir. İlk tarif ya da yapılışı
anlatılan başka bir tarif kesildiyse yanıta "Nasıl yapılır" bölümüne yönlendiren not eklenir.

Sohbette tanınan süzgeç ve istek biçimleri:
- "Acı yemiyorum", "acısız olsun": acı olabilen malzemeli (pul biber, isot, kırmızı toz biber, biber salçası, köri, türü
  yazılmamış biber…) ve adında "acı" geçen tarifler elenir; tatlı toz biber, dolmalık ve kapya biber kalır.
  Sucuk acı olabileceği için sucuklu tarifler de elenir ve yanıt bunu söyler. Eleme malzeme
  satırlarına bakar; yalnızca yapılışında acı baharat geçen tarif kalır, kartta ve yanıtta "koymayın" uyarısı çıkar.
- "Kuruyemiş alerjim var": ceviz, fındık, fıstık (Antep, yer, çam), badem ve fındık kremalı çikolata sosu dışlanır; hindistan
  cevizi, muskat ve kestane dışlanmaz (AB'nin sert kabuklu yemiş listesinde yoklar, ayrıca yazılabilir). Alerji ya da çölyak
  belirtilirse yakın ürünler de çıkar: susamda tahin ve simit, yumurtada mayonez, glutende soya sosu. Dışlanan malzeme
  yalnızca yapılışta geçiyorsa tarif kalır, kart ve yanıt uyarır ("ceviz büyüklüğünde" gibi sözler sayılmaz). Tanınmayan
  malzemede ("kaju") yanıt süzemediğini söyler.
- "Fıstık alerjim var" gibi tek kuruyemişe alerjide yalnızca o dışlanır; ceviz, fındık, badem içeren tarif kalır, kart ve yanıt
  diğer kuruyemişlere de tepki olabileceğini söyler. Hepsini elemek için "kuruyemiş alerjim var" yazılır.
- "Başka öner", "bunları beğenmedim", "daha hafif bir şey yok mu?": aynı istek, gösterilen tarifler atlanarak yeniden aranır;
  kalmadıysa söylenir. Kalori bilgisi olmadığı için "hafif" ölçülmez, yanıt bunu belirtir.
- "4 kişiye göre yaz": porsiyon bilgisi olmadığı için miktar çevrilmez; yanıt kaynaktaki miktarların yerini gösterir.
- "Fırınım yok", "fırınsız": adında ya da yapılışında "fırın" geçen tarifler elenir (mikrodalga fırın sayılmaz). Yalnızca
  metne bakılır; başka gereçler için böyle bir süzgeç yoktur. İkisi de şeritte kaldırılabilir çiptir ve yükleme gerektirmez
  (`retrieval/traits.py`, sorgu anında hesaplanır).
- "İçecek öner", "soğuk bir şey içmek istiyorum", "kahve / çay / turşu / sos öner": veride bu kategoriler olmadığı için tür, tarif
  adının sonundan bulunur (`retrieval/lexicon.py`, `TITLE_TYPES`); yalnızca o türdeki tarifler gelir.
- "Tuzsuz olsun" gibi yalnızca süzgeç ekleyen mesaj önceki isteği korur.
- "Balık", "mercimek", "fasulye", "börülce" türü yazılmadan söylenirse her türüyle eşleşir; kartta tarifin kendi malzemesi yazar.
- "Biber yerine ne kullanabilirim?" biberi dışlamaz; alerji de belirtilmişse dışlama kalır ve yanıt uyarır.
- Birden çok sözcüklü yemek adında, adı istekteki bütün sözcükleri taşıyan tarif öne gelir.

Arkadaki tencere, tava, cezve, kaşık ve çırpıcı WebGL ile çizilen, hareketli 3B modellerdir; yalnızca süstür (tıklama
almaz, ekran okuyucu atlar). Sahne altı küçük modüldür: `config.js` (yer, hız, genlik, ışık ayarları), `assets.js` (yükleme),
`materials.js`, `lighting.js`, `motion.js` ve bunları birleştiren `index.js`; model ve ışık dosyaları toplam 3,8 MB'tır. Sohbet başlayınca kenara çekilip soluklaşır ve saniyede yaklaşık 30 kareye iner; bilgisayar
zorlanırsa çözünürlük, sonra gölge düşer. Sahne açılamazsa (ör. WebGL yok) yerine durağan resimler (`img/`) gelir; işletim sisteminde "hareketi
azalt" açıksa (Windows'ta "Animasyon efektleri" kapalıyken) sahne duruk başlar. Üst çubuktaki
oynat/duraklat düğmesi hareketi her durumda açıp kapatır; seçim o tarayıcıda hatırlanır. Sahne bilerek soluk ve yavaştır: odak sohbette kalır. Üçüncü taraf dosyalar: three.js 0.187.0 (MIT, `vendor/three.LICENSE.txt`), Figtree
fontu (SIL OFL 1.1, `fonts/OFL.txt`), tahta kaşık modeli ve stüdyo ışığı (Poly Haven, CC0, `assets3d/KAYNAK.txt`). Diğer dört model bu
proje için Blender'da hazırlandı. `vendor/three.min.js` yalnızca kullanılan parçaları içerir; `vendor/three.subset.js`
onu üreten esbuild girdisidir, sayfada yüklenmez.

Kullanım kolaylıkları (2026-12-22; tarayıcıda 1440/390 genişlik, açık/koyu tema ve klavyeyle denendi):
- Yanıt beklenirken ikinci istek gitmez; istek başarısızsa soru kutuya geri gelir ve "Tekrar gönder" çıkar. "Yeni
  sohbet" sunucu kapalıyken de ekranı temizler. Örnek sorular tıklanınca gönderilir; 400 karakterden sonra sayaç,
  500'ü aşınca uyarı (sessiz kesme yok). Telefondaki alt sayfa klavyeyle kaydırılır.
- Yenilemede konuşma geri gelir (sessionStorage, yalnızca o sekme); sunucudaki oturum düşmüşse bunu söyleyen bir not
  çıkar. Tarif panelinde "Kopyala" (ad, malzemeler, adımlar, kaynak) ve "Yazdır" (yalnızca tarif basılır).
- Malzeme şeridi: aramada uygulanan "Elimde var" ve "İstemiyorum" listeleri mesaj kutusunun üstünde görünür, × ile
  çıkarılınca öneriler yeniden aranır. Grup dışlamaları (glutensiz, vegan, et, şeker hastası…) tek çip olarak
  gösterilir ve birlikte çıkar; kaldırıldığı not olarak yazılır. Şerit her zaman aramadaki süzgeçle aynıdır (test).

![Açılış ekranı](reports/ui/beyaz_bos_1440.png)

![Yanıt, tarif kartları ve malzeme şeridi](reports/ui/beyaz_sohbet_1440.png)

![Masaüstü, tarif paneli açık](reports/ui/beyaz_panel_1440.png)

Koyu görünüm: `reports/ui/beyaz_koyu_1440.png`; telefon: `reports/ui/beyaz_*_390.png`. Diğer dosyalar önceki tasarımlardandır.

- Sunucu yalnızca 127.0.0.1'e bağlanır; CORS yok; mesaj 1–500 karakter (Pydantic); beklenmeyen hatada genel mesaj döner.
  Arayüz metni yalnızca `textContent` ile basar.
- Groq kotası: bir turda LLM beklemesi `API_LLM_MAX_WAIT_S` (varsayılan 20 sn) sınırını aşarsa ya da 429 gelirse o tur
  LLM'siz hatla yanıtlanır; yanıtta `mode: "kural"` ve "LLM'siz mod" notu olur. CLI ve değerlendirme betikleri eskisi gibi bekler.
- **Ölçeklenebilirlik:** veritabanı erişimi `psycopg_pool` bağlantı havuzundan (`DB_POOL_MIN`/`DB_POOL_MAX`);
  eşzamanlı istekler paralel işlenir (yerel ölçüm: 6 eşzamanlı istek 0,48 sn, sırayla 1,02 sn). Hız sınırlayıcı ve
  embedding modeli kendi kilitlerini tutar. Oturumlar `SessionStore` arayüzünün bellek içi uygulamasında: hareketsiz
  oturum `API_SESSION_TTL_S` sonra düşer, `API_MAX_SESSIONS` aşılınca en eskisi düşer. Sonraki adım: birden çok süreç
  ya da sunucu için Redis gibi paylaşılan bir oturum deposu (aynı arayüzle; uygulanmadı).

## Yapay zekâ kullanımı

- **LLM (Groq, `qwen/qwen3.8-27b`):** yalnızca (1) soru normalizasyonu — yazım düzeltme, yemek adının Türkçe yazımı,
  niyet, tek başına anlaşılır arama cümlesi — ve (2) bulunan tariflerden yanıt metni yazmak için kullanılır.
  Tarif seçimini veritabanı ve kod yapar; eksik malzemeler, kapsama, kaynak listesi, ret kararı ve notlar koddan gelir.
  Model seçimi: `reports/llm_model_selection.md`.
- **Embedding (`BAAI/bge-m3`, yerel; GPU varsa GPU, yoksa CPU):** anlamsal arama; seçim `reports/embedding_eval.md`.
- **Veri gizliliği:** gönderilen içerik kullanıcı sorusu ve bulunan tarif özetleridir. Groq için yukarıdaki sağlayıcı
  notlarına bakın (sözleşme 4.2: eğitimde/ince ayarda kullanılamaz; varsayılan saklama yok, en fazla 30 gün inceleme logu).
- Değerlendirmede LLM hakem kullanılmadı; ölçütleri kod hesaplar.

## Ölçüm özeti

Ayrıntılar raporlarda; sayılar raporlardan alınmıştır.

| ölçüm | sonuç | not |
|---|---|---|
| Embedding kıyası (v1 test, yalnız embedding) | bge-m3 MRR@10 0,884; e5-large 0,764; e5-base 0,693 | `reports/embedding_eval.md` |
| Hibrit arama, v1 test (LLM'siz) | nDCG@5 0,850, MRR 0,921 | **iyimser**: ayrıştırıcı v1 soruları görülerek geliştirildi |
| Hibrit arama, v2 (60 soru, tek ölçüm, LLM'siz) | nDCG@5 0,494, MRR 0,541, yanlış ret %23,4 | daha gerçekçi; `reports/retrieval_eval.md`'nin c00fde1 sürümü (rapor sonradan v2 bölümü olmadan yeniden üretildi) |
| v3 test (32 soru, tek ölçüm) LLM'li / LLM'siz | nDCG@5 0,749 / 0,630; hariç tutma ihlali %0 / %47,5 | 26 LLM yanıtında uydurma atıf (yalnızca kimlik) 0; `reports/llm_eval.md` |
| Faz 3b düzeltmeleri, v3 ayar alt kümesi (10 soru, LLM'li) | nDCG@5 0,701 → 0,783; ret politikası %80 → %100 | küçük örneklem; v3 test bölümü artık kirli |
| **Havuz test yarısı (60 soru, bağımsız, tek ölçüm) LLM'li / LLM'siz** | nDCG@5 0,544 / 0,578; MRR 0,690 / 0,621; beklenen davranış %100 / %98,3; uydurma atıf (yalnızca kimlik) 0 | **ana sonuç**; `reports/pool_test_eval.md` |
| Ahmet 2 (45 soru, bağımsız, tek ölçüm) LLM'li / LLM'siz | nDCG@5 0,635 / 0,461; MRR 0,734 / 0,481; beklenen davranış %93,3 / %86,7; uydurma atıf (yalnızca kimlik) 0 | önceki bağımsız sonuç; `reports/ahmet2_set_eval.md` |
| Ahmet 2, düzeltme sonrası (LLM'siz) | nDCG@5 0,701, yanlış ret %4,8 | **kirli / iyimser** |

Değerlendirme setlerini (v2, v3) de bu projeyi geliştiren oturum yazdı; tam bağımsız değiller. Bağımsız ölçüm için
`docs/v3_ahmet_sablon.md`.

## Bilinen sınırlamalar

- **Sağlık önerisi değildir.** Alerji, çölyak ve diyet sorularında şüpheli malzemeler de dışlanır, ama veride alerji
  ya da diyet işareti yoktur; ciddi alerjide tarifin malzeme listesini ve ürün etiketini kontrol edin (arayüz bu
  sorularda aynı notu gösterir).

- Veri setinde porsiyon ve pişirme süresi yok; asistan bunu söyler, sayı vermez.
- LLM'siz çalışmada veride olmayan yemekleri reddetme zayıf (v3 ayar %50).
- Kısa yemek adlarındaki harf hataları ("menemn") başlık benzerliğiyle yakalanmıyor.
- Groq ücretsiz planı: 8K token/dk (bir LLM turu ~4K token, dakikada ~2 tur) ve günde 100 istek (bir tur 2 istek,
  günde ~50 tur). Web'de sınır aşılınca tur LLM'siz yanıtlanır. `qwen/qwen3.8-27b` Groq'ta "preview" modeldir
  (kaldırılırsa `LLM_MODEL=openai/gpt-oss-120b`).
- Ölçümler sentetik/oturum yazımı sorularla yapıldı; gerçek kullanıcı sorularıyla ölçülmedi.

## Değerlendirme

Bu bölümdeki betikler `data/eval/` altındaki soru setlerini ister; setler teslim deposunda bulunmaz (sonuçlar
`reports/` altındadır). Komutlar `$env:PYTHONPATH = "src"` ile, `.venv\Scripts\python.exe` üzerinden çalıştırılır.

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
- `api/` — FastAPI uygulama fabrikası (`app.py`), şemalar, `SessionStore`, sohbet servisi (LLM'siz yedek), kompozisyon kökü (`main.py`), `static/` (sohbet sayfası ve 3B sahne)
- `retrieval/` — `query_parser.py` (LLM'siz malzeme/hariç tutma/kategori/adet çıkarımı), `structured.py` (kapsama + eksik listesi), `keyword.py` (PostgreSQL FTS), `semantic.py` (pgvector), `hybrid.py` (ağırlıklı skor / RRF + güven eşiği), `metrics.py`

## Veri kaynağı ve lisans

Tarifler **ye-mek.net** kaynaklıdır ve Hugging Face'teki
[`mertbozkurt/turkish-recipe`](https://huggingface.co/datasets/mertbozkurt/turkish-recipe) veri seti (MIT) üzerinden alınmıştır.
Tarif metinlerinin telif hakları özgün sahiplerine aittir; bu proje yalnızca **akademik/araştırma amaçlıdır**,
her kayıtta kaynak atfı (`source_name`, `source_dataset`, `license_note`) tutulur. Ticari kullanım için ayrıca izin gerekir.
