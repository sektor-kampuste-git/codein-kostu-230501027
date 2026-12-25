# Teknik notlar

README'de yer almayan ayrıntılar burada: Docker kurulumu, ayarlar, veritabanı, arama puanı, API ve arayüz.

## Docker ile kurulum

`docker compose up -d --build` iki servis açar: veritabanı (`db`) ve web uygulaması (`app`). İki port da yalnızca `127.0.0.1` üzerinden erişilebilir. Ekran kartı gerekmez.

Boş bir veritabanına ilk kurulum:

```powershell
docker compose up -d db
docker compose run --rm --no-deps app hf download mertbozkurt/turkish-recipe datav2.csv --repo-type dataset --local-dir data/raw
docker compose run --rm app python -m recipe_assistant.ingest.pipeline
docker compose run --rm app python -m recipe_assistant.db.load_recipes
docker compose run --rm app python -m recipe_assistant.embedding.store
docker compose up -d --build
```

- Embedding adımı ekran kartı olmadan yaklaşık 45 dakika sürer.
- bge-m3 modeli imaja eklenmez. `models/` klasöründe yoksa ilk çalıştırmada indirilir (yaklaşık 4,3 GB). İmajın kendisi yaklaşık 2,2 GB'tır.
- Bu adımlar temiz bir kopyada baştan sona denendi. Yalnızca model dosyası yeniden indirilmedi, bilgisayardaki kopya kullanıldı.

## Ortam değişkenleri

| Değişken | Açıklama | Varsayılan |
|---|---|---|
| `POSTGRES_HOST`, `POSTGRES_PORT` | Veritabanı adresi | `127.0.0.1`, `5432` |
| `POSTGRES_USER`, `POSTGRES_DB` | Kullanıcı ve veritabanı adı | `recipe`, `recipes` |
| `POSTGRES_PASSWORD` | Şifre, varsayılanı yoktur | zorunlu |
| `EMBEDDING_MODEL` | Anlam araması modeli | `BAAI/bge-m3` |
| `DATABASE_URL` | Uzak veritabanı adresi, yazılırsa `POSTGRES_` ayarlarının yerine geçer | boş |
| `DB_CONNECT_TIMEOUT` | Veritabanına bağlanırken en uzun bekleme (saniye) | `5` |
| `SEMANTIC_SEARCH` | `off` yazılırsa anlam araması kapanır, bge-m3 yüklenmez | `on` |
| `LLM_PROVIDER` | `groq`, `openrouter`, `gemini`, `mistral` ya da `ollama`. Denenenler: Groq ve OpenRouter | `groq` |
| `GROQ_API_KEY`, `OPENROUTER_API_KEY`, `GEMINI_API_KEY`, `MISTRAL_API_KEY` | Sağlayıcı anahtarı | boş |
| `LLM_BASE_URL`, `LLM_API_KEY` | OpenAI uyumlu başka bir sağlayıcının adresi ve anahtarı | boş |
| `LLM_MODEL` | Dil modeli, boşsa sağlayıcının varsayılanı | `qwen/qwen3.8-27b` |
| `LLM_ANSWER_MAX_TOKENS`, `LLM_ANALYSIS_MAX_TOKENS` | Modelin bir cevapta ve bir soru analizinde yazabileceği en çok token | `900`, `500` |
| `API_SESSION_TTL_S`, `API_MAX_SESSIONS` | Oturum süresi (saniye) ve en fazla oturum | `1800`, `100` |
| `API_LLM_MAX_WAIT_S` | Dil modeli için en uzun bekleme, aşılırsa cevap modelsiz verilir | `20` |
| `DB_POOL_MIN`, `DB_POOL_MAX` | Veritabanı bağlantı havuzu | `1`, `4` |
| `API_PORT` | Docker'da uygulamanın bilgisayardaki portu | `8000` |
| `API_RATE_PER_MIN`, `API_CLIENT_IP_HEADER` | IP başına dakikadaki mesaj sınırı (0 kapalı) ve vekil arkasında gerçek IP'yi taşıyan başlık | `0`, boş |
| `TRACE_LOG`, `TRACE_MESSAGES` | İz kaydı, mesaj metninin ize yazılması | `1`, `0` |

## Veri hattı

Ham dosya 5.252 satır. Temizleme adımı aynı tarifin farklı kategorilerde tekrarlanan kopyalarını birleştirince 3.311 tarif kaldı. Malzeme satırları kurallarla miktar, birim, ad ve not olarak ayrılıyor. Sonra her ad `data/dictionary/ingredients.csv` içindeki sözlüğe bağlanıyor.

Sözlükte her malzemenin eşanlamlıları ve türü var. İki sütun davranışı doğrudan değiştirir:

- `is_pantry_staple`: Evde olduğu varsayılan malzemeler (tuz, su, karabiber, sıvı yağ, zeytinyağı, toz şeker, kırmızı pul biber). Eksik sayılmaz, kartta "Evde var saydım" diye yazılır.
- `is_equipment`: Malzeme listesine karışmış mutfak gereçleri.

Sözlük değişince `python -m recipe_assistant.db.load_recipes` komutunu yeniden çalıştırmak yeterli. Komut kopya kayıt oluşturmaz.

İçinde ne olduğu tam anlaşılmayan malzemeler (örneğin "sütlü çikolata") ayrı bir tabloda tutulur ve yalnızca dışlama yapılırken kullanılır. Böylece "sütsüz olsun" denince elenir, ama normal aramada sonuçları etkilemez.

## Arama puanı

Her aday tarif için şu değerler hesaplanır ve ağırlıklarla toplanır (`config.py`, `HYBRID_WEIGHTS`):

| Değer | Ağırlık |
|---|---|
| Kullanıcının malzemelerinin ne kadarı kullanılıyor | 2 |
| Tarif adı benzerliği | 2 |
| Eksik malzeme sayısı (5'e kadar sayılır, 0–1 arasına ölçeklenir) | −1 |
| Tarifin malzemelerinin ne kadarı elde var | 0,5 |
| Anlam benzerliği | 0,5 |

Ağırlıklar tahminle değil, ayrı bir ayar bölümünde 3.072 birleşim denenerek seçildi. Tam metin araması denemede puana katkı vermediği için ağırlığı 0 çıktı. Hâlâ aday bulmakta ve veride hiç geçmeyen sözcükleri yakalamakta kullanılıyor.

## Dil modeli

- Bağlantı için ek SDK yok, OpenAI uyumlu uç noktaya HTTP ile istek gidiyor.
- İstemci dakikalık istek ve token sınırını kendisi takip ediyor. Bekleme 20 saniyeyi aşacaksa ya da sağlayıcı sınır hatası verirse o cevap modelsiz hazırlanıyor ve ekranda "LLM'siz mod" yazıyor.
- İlk tarifin yapılışı modele 4.000, diğer ikisininki 1.500 karaktere kadar gidiyor. Metin kesildiyse modele bu bildiriliyor ve kullanıcı "Nasıl yapılır" bölümüne yönlendiriliyor.
- Ücretsiz planda bu model için sınır günde 100 istek ve dakikada 8.000 token. Bir soru genelde iki istek harcıyor.
- Groq'un sözleşmesine göre gönderilen metinler izin verilmedikçe model eğitiminde kullanılmıyor ([madde 4.2](https://console.groq.com/docs/legal/services-agreement)). Hata ve kötüye kullanım incelemesi için en fazla 30 gün saklanabiliyor ([veri sayfası](https://console.groq.com/docs/your-data)). İki sayfaya en son 8 Aralık 2026'da bakıldı.

Komut satırından denemek için:

```powershell
$env:PYTHONPATH = "src"
.venv\Scripts\python.exe -m recipe_assistant.cli            # dil modeliyle
.venv\Scripts\python.exe -m recipe_assistant.cli --no-llm   # dil modeli olmadan
```

Web uygulamasını modelsiz açmak için başlatmadan önce `$env:API_NO_LLM = "1"` yazılır.

## API

| Uç nokta | Görevi |
|---|---|
| `GET /api/health` | Veritabanı ve model durumu (anahtar dönmez) |
| `POST /api/chat` | Mesajı alır, cevabı, tarif kartlarını ve etkin süzgeçleri döner |
| `GET /api/recipes/{id}` | Bir tarifin malzemeleri ve yapılışı, doğrudan veritabanından |
| `POST /api/session/filter/remove` | Bir malzemeyi ya da dışlamayı kaldırıp aramayı yineler |
| `POST /api/session/reset` | Yeni sohbet başlatır |

Mesaj en fazla 500 karakterdir. Yerel kurulumda sunucu yalnızca `127.0.0.1` adresini dinler.

## Sohbette nasıl davranıyor?

- **"Tahin yok":** Öneriler sürerken yazılırsa tahinli tarifler çıkar, kalanlar aynı sırayla durur. Hepsi elenirse aynı istek tahinsiz yeniden aranır.
- **"Biber yerine ne kullanabilirim?":** Biberi dışlamaz, bunu bir değişiklik sorusu sayar. Verdiği öneri "genel öneri, kaynak veride yok" notuyla gelir.
- **"Acı yemiyorum":** Acı olabilecek malzemeler elenir, sucuk da buna dahildir. Acı baharat yalnızca yapılışta geçiyorsa tarif kalır ve "koymayın" uyarısı çıkar.
- **Alerji:** Yakın ürünler de elenir, örneğin susamda tahin, yumurtada mayonez. Tek bir kuruyemişe alerji yazılırsa diğer kuruyemişli tariflerde uyarı çıkar. Tanımadığı bir malzemede süzemediğini söyler.
- **"Kuruyemiş":** Kestane, hindistan cevizi ve muskat dahil değildir, çünkü AB'nin alerjen listesindeki sert kabuklu yemişler arasında yoklar. Adıyla yazılırsa dışlanırlar.
- **"Fırınım yok":** Adında ya da yapılışında fırın geçen tarifler elenir. Başka gereçler için böyle bir süzgeç yok.
- **"Daha hafif bir şey":** Kalori bilgisi olmadığı için ölçüm yapmaz, başka tarifler gösterir ve bunu söyler.
- **"4 kişiye göre yaz":** Kaynakta kaç kişilik olduğu yazmadığı için miktarları çevirmez.
- **"İçecek öner":** Veride içecek kategorisi yok. Tür, tarif adının sonundan bulunur. Kahve, çay, turşu ve sos için de aynı kural geçerli.

## Arayüz

Tek sayfa, derleme adımı yok, dışarıya istek atmıyor. Dosyalar `src/recipe_assistant/api/static/` altında:

- `index.html`, `style.css`, `chat.js`: sayfa, görünüm ve sohbet
- `scene/`: arkadaki 3B mutfak (three.js)
- `assets3d/`: tencere, tava, cezve, kaşık ve çırpıcı modelleri, toplam 3,8 MB

Sahne yalnızca süs. Bilgisayar zorlanırsa kalitesini düşürür, WebGL yoksa yerine resimler gelir. İşletim sisteminde animasyonlar kapalıysa durağan açılır. Üstteki düğmeyle istendiği zaman durdurulabilir.

Kullanıcı metni ve model cevabı sayfaya HTML olarak eklenmez, yalnızca metin olarak yazılır.

## Kod yapısı

Arama, embedding, dil modeli ve oturum deposu küçük arayüzlerin (`Protocol`) arkasında duruyor. Parçalar `assistant.build_assistant` ve `api/main.py` içinde birleştiriliyor. Bu sayede testler ağ ve ekran kartı olmadan, sahte modelle çalışıyor ve dil modeli sağlayıcısı ayardan değişiyor.

Testler `tests/`, soru setleri ve etiketleri `data/eval/` klasöründe. Veritabanı istemeyen testler `python -m pytest tests` ile çalışır, veritabanı isteyenler için önce `docker compose up -d db` gerekir. `scripts/` altındaki ölçüm betikleri `data/eval/` dosyalarını kullanır.
