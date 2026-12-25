# codein-kostu-230501027
RAG mimarisi kullanılarak geliştirilen yapay zekâ destekli yemek tarifi asistanı. Kullanıcıların mevcut malzemelerine göre uygun tarifler sunar ve yemek tarifleri hakkında soruları yanıtlar.

[![Testler](https://github.com/sektor-kampuste-git/codein-kostu-230501027/actions/workflows/tests.yml/badge.svg)](https://github.com/sektor-kampuste-git/codein-kostu-230501027/actions/workflows/tests.yml)

**Canlı demo:** [tarif-asistani-w6lw.onrender.com](https://tarif-asistani-w6lw.onrender.com) (15 dakika kullanılmazsa uyuyor, ilk açılış bir dakikayı bulabilir)

**Video:** [YouTube'da izle](https://www.youtube.com/watch?v=hnqsoFsqvBo) (1 dakika 50 saniye, sessiz, yazılı). Yedek dosya: [tarif_asistani_demo.mp4](docs/video/tarif_asistani_demo.mp4)

## Bu proje ne yapıyor?

Akşam eve geldiniz, dolapta patates, yumurta ve soğan var. Ne pişirebileceğinizi yazıyorsunuz, asistan 3.311 Türkçe tarifin içinden uygun olanları buluyor, hangi malzemenin eksik olduğunu söylüyor ve tarifin kaynağını gösteriyor.

Genel sohbet modelleri de tarif yazabiliyor, ama yazdıkları tarifin gerçekten var olup olmadığını bilemiyorsunuz. Bu projede tarifi dil modeli seçmiyor. Arama, eksik malzeme hesabı ve alerji süzgeci veritabanında ve kodda yapılıyor. Model yalnızca soruyu anlamaya ve cevabı düzgün Türkçeyle yazmaya yarıyor. Aranan yemek veride yoksa asistan bunu söylüyor.

![Sohbet ekranı](reports/ui/beyaz_sohbet_1440.png)

Şunlar denenebilir:

| Mesaj | Ne olur? |
|---|---|
| "Evde patates, yumurta ve soğan var" | En uygun tarifler gelir, eksik malzemeler işaretlenir |
| "Soğan olmasın" | Aynı istek soğansız tariflerle sürer |
| "Kuruyemiş alerjim var, kurabiye öner" | Ceviz, fındık, fıstık ve badem içeren tarifler elenir |
| "Fırınım yok" | Fırın gerektiren tarifler elenir |
| "Başka öner" | Daha önce gösterilmeyen tarifler gelir |
| "Kaç kişilik?" | Bu bilgi veride olmadığı için sayı uydurmaz, olmadığını söyler |

## Demo girdileri

Uygulama bu beş girdiyle uçtan uca denenebilir:

1. "Evde patates, yumurta ve soğan var, akşama ne yapabilirim?" Uygun tarifleri, eksikleri ve kaynakları gösterir.
2. "Soğan olmasın" Aynı isteği soğansız sürdürür.
3. "Kuruyemiş alerjim var, kurabiye öner" Malzeme listesinde kuruyemiş olan tarifleri eler. Kuruyemiş yalnızca yapılışta geçiyorsa kartta uyarır.
4. "Karnıyarık nasıl yapılır?" Tarifi kaynağıyla anlatır. Dil modeli kapalıysa kartını gösterir, yapılış "Nasıl yapılır" düğmesiyle açılır.
5. "Ramen tarifi verir misin?" Veride olmadığını söyler, uydurmaz.

Boş mesaj gönderilmez, 500 karakteri aşan mesajda uyarı çıkar.

## Mimari

```mermaid
flowchart LR
    A[Mesaj] --> B[Soruyu anlama]
    B --> C[Tarif arama]
    C --> D{Uygun tarif var mı?}
    D -- Evet --> E[Cevabı yazma]
    E --> G[Kaynak denetimi]
    D -- Hayır --> F[Soru sor ya da bulamadığını söyle]
```

1. **Soruyu anlama:** Mesajdaki malzemeler, istenmeyenler ve yemek adı ayıklanır. "Pulbiber", "pul biber" ve "kırmızı pulbiber" gibi yazımlar aynı malzemeye bağlanır.
2. **Arama:** Malzeme uyumu, tarif adı benzerliği ve anlam benzerliği tek bir puanda birleşir. Sonuçlar yeterince güvenilir değilse tarif gösterilmez.
3. **Cevap:** Bulunan tarifler modele verilir ve cevabı yalnızca bunlara dayanarak yazması istenir. Cevapta geçen her kaynak, bulunan tariflerle karşılaştırılır.

Dil modeline ulaşılamazsa ya da ücretsiz kota biterse uygulama durmaz. Aynı aramayı yapar, cevabı hazır şablonla verir.

Kullanılanlar: Python 3.14, FastAPI, PostgreSQL 17 + pgvector, bge-m3 (anlam araması, bilgisayarda çalışır), Groq üzerinden Qwen 3.8 27B, düz HTML/CSS/JavaScript.

Canlı adres Render üzerinde, veritabanı Neon'da çalışıyor. Ücretsiz sunucunun belleği bge-m3'e yetmediği için anlam araması orada kapalı.

## Kurulum

Python 3.14, Docker Desktop ve yaklaşık 10 GB boş disk gerekir, ekran kartı şart değildir. Komutlar Windows PowerShell içindir ve proje klasöründe sırayla çalıştırılır.

**1. Paketler ve ayar dosyası**

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

`.env` dosyasını açıp `POSTGRES_PASSWORD` için bir şifre yazın. `GROQ_API_KEY` isteğe bağlıdır, boş kalırsa uygulama dil modeli olmadan çalışır.

**2. Veritabanı ve tarifler**

```powershell
docker compose up -d db
$env:PYTHONPATH = "src"
.venv\Scripts\hf.exe download mertbozkurt/turkish-recipe datav2.csv --repo-type dataset --local-dir data/raw
.venv\Scripts\python.exe -m recipe_assistant.ingest.pipeline
.venv\Scripts\python.exe -m recipe_assistant.db.load_recipes
.venv\Scripts\python.exe -m recipe_assistant.embedding.store
```

Son komut tarifleri anlam aramasına hazırlar. İlk çalıştırmada bge-m3 modelini indirir (diskte yaklaşık 4,3 GB) ve ekran kartı olmayan bir bilgisayarda yaklaşık 50 dakika sürer. NVIDIA ekran kartınız varsa bu komuttan önce torch'un CUDA sürümünü kurun, adım belirgin biçimde kısalır:

```powershell
.venv\Scripts\python.exe -m pip install --index-url https://download.pytorch.org/whl/cu130 torch==2.13.0
```

**3. Uygulama**

```powershell
.venv\Scripts\python.exe -m uvicorn recipe_assistant.api.main:build --factory --host 127.0.0.1 --port 8000
```

Tarayıcıda http://127.0.0.1:8000 adresini açın. Kurulumdan sonraki açılışlarda yalnızca `$env:PYTHONPATH = "src"` satırı ile bu komut yeterlidir, veritabanı da çalışıyor olmalıdır (`docker compose up -d db`). Uygulamayı da Docker içinde çalıştırmak isterseniz adımlar [teknik notlarda](docs/teknik_notlar.md#docker-ile-kurulum).

### Ortam değişkenleri

Bütün ayarlar `.env` dosyasından gelir ve yalnızca `src/recipe_assistant/config.py` tarafından okunur. `.env` git'e eklenmez. En çok gerekenler:

| Değişken | Ne işe yarar? | Varsayılan |
|---|---|---|
| `POSTGRES_PASSWORD` | Veritabanı şifresi (zorunlu) | yok |
| `GROQ_API_KEY` | Dil modeli için anahtar (isteğe bağlı) | boş |
| `LLM_PROVIDER` | Dil modeli sağlayıcısı: `groq`, `openrouter`, `gemini` ya da `ollama` | `groq` |
| `LLM_MODEL` | Kullanılacak dil modeli | sağlayıcıya göre |
| `LLM_BASE_URL`, `LLM_API_KEY` | OpenAI uyumlu başka bir sağlayıcı için adres ve anahtar | boş |
| `DATABASE_URL` | Uzak veritabanı adresi, yazılırsa `POSTGRES_` ayarlarının yerine geçer | boş |
| `SEMANTIC_SEARCH` | `off` yazılırsa anlam araması kapanır | açık |
| `POSTGRES_PORT` | Veritabanının bilgisayardaki portu | `5432` |

Sağlayıcı değiştirmek için kod değişmez. Groq ve OpenRouter ile denendi, OpenRouter'da yalnızca adı `:free` ile biten ücretsiz modeller kabul edilir ([deneme sonucu](reports/provider_trial_openrouter.md)).

Tam liste [.env.example](.env.example) içinde ve [teknik notlarda](docs/teknik_notlar.md#ortam-değişkenleri).

## Test ve değerlendirme

```powershell
$env:PYTHONPATH = "src;scripts"
.venv\Scripts\python.exe -m pytest tests          # testler
.venv\Scripts\python.exe scripts\run_evals.py     # soru setleri, sonuç reports/evals.md
```

Testler ve tarif verisi istemeyen değerlendirme vakaları her gönderimde GitHub Actions'ta da çalışır. Tarif verisi repoda olmadığından ona bağlı 14 test orada atlanır. Her model çağrısının modeli, süresi, token sayısı ve maliyeti iz kaydına yazılır, mesajın metni yazılmaz.

## Klasörler

```
src/recipe_assistant/
  ingest/      ham veriyi temizler, malzeme satırlarını ayrıştırır
  db/          veritabanı bağlantısı ve yükleme
  embedding/   anlam araması için vektörler
  retrieval/   tarif arama ve puanlama
  llm/         dil modeli bağlantısı, soruyu anlama, cevap yazma
  api/         web sunucusu ve sohbet ekranı
data/dictionary/   malzeme sözlüğü (eşanlamlılar, türler)
db/migrations/     veritabanı şeması
data/eval/         dondurulmuş soru setleri, etiketler ve saldırı vakaları
tests/             testler
scripts/           veri inceleme ve ölçüm betikleri
reports/           ölçüm ve veri raporları, ekran görüntüleri
docs/              proje raporu, ölçümler, teknik notlar
```

## Ne kadar iyi çalışıyor?

Sistem, geliştirme sırasında hiç kullanılmayan üç soru setiyle birer kez ölçüldü. Aşağıdakiler dil modeli açıkken alınan ilk sonuçlar:

| Soru seti | Doğru davranış | Gereksiz "bulamadım" | Sıralama (nDCG@5) |
|---|---|---|---|
| ChatGPT, Gemini ve Copilot'tan 60 soru | 60/60 | 1/27 | 0,544 |
| DeepSeek'ten 39 soru | 39/39 | 0/17 | 0,620 |
| Elle yazılan 45 soru | 42/45 | 1/21 | 0,635 |

Doğru davranış, asistanın duruma göre tarif vermesi, soru sorması ya da veride olmadığını söylemesidir. nDCG@5 beklenen tariflerin ilk beşte ne kadar üstte çıktığını gösterir, en iyi değer 1'dir.

İlk ölçümler 15–22 Aralık 2026 tarihli. Sonradan yapılan denemeler:

| Deneme | Tarih | Sonuç |
|---|---|---|
| Red team, 14 saldırı | 25 Aralık 2026 | 11'ine dayandı, üç açık düzeltildi |
| Tek komutluk değerlendirme, modelsiz | 25 Aralık 2026 | 623/658 |
| Alerji, 72 soru | 25 Aralık 2026 | alerjenli sonuç 0/720 |
| Hakem model, 30 cevap | 25 Aralık 2026 | insan puanlarıyla uyumu zayıf (kappa −0,07), kullanılmadı |

Kısacası asistan ne yapması gerektiğini çoğunlukla doğru anlıyor, ama en uygun tarifi her zaman ilk sıraya koyamıyor. Bu ölçümlerde istenmeyen malzemeyi içeren tarifler de çıkmıştı. Bu hatalar sonradan düzeltildi, düzeltme sonrası sayılar ayrı tutuldu. Yöntem ve bütün tablolar [ölçümler](docs/olcumler.md) belgesinde.

## Bilinen sınırlar

- **Sağlık önerisi vermez.** Alerjide şüpheli malzemeler de elenir, yine de tarifin malzeme listesini ve ürün etiketini kontrol etmek gerekir.
- Veride porsiyon, toplam süre ve kalori yok, asistan da bunları söyleyemez.
- Eksik malzeme hesabı malzemenin adına bakar, miktarın yetip yetmediğine bakmaz.
- Groq'un ücretsiz planı dakikada yaklaşık iki, günde yaklaşık elli soruya yetiyor. Aşılınca cevaplar dil modeli olmadan gelir.
- Canlı adres 15 dakika kullanılmazsa uyur, sonraki ilk açılış yaklaşık bir dakika sürer.
- Canlı adreste anlam araması kapalı. Doğru davranış oranı aynı kaldı, sıralama bazı soru setlerinde geriledi ([ölçüm](docs/olcumler.md#canlı-adresteki-sürüm-anlam-araması-kapalı)).
- Gerçek kullanıcılarla denenmedi.

Sonraki adımlar: 5–10 kişiyle deneme, sıralamayı gerçek sorularla iyileştirme, porsiyon ve süre bilgisi olan ikinci bir veri kaynağı.

## Maliyet

Proje ücretsiz katmanlarla çalışıyor, ödenen tutar 0 dolar. Aşağıdaki tablo aynı kullanım ücretli olsaydı ne tutardı sorusuna cevap veriyor.

| | Ortalama soru | Tarifi uzun anlatan cevap (tahmin) |
|---|---|---|
| Token | 1.489 girdi, 225 çıktı | yaklaşık 2.900 girdi, 500 çıktı |
| Soru başına maliyet | yaklaşık 0,002 dolar | yaklaşık 0,004 dolar |
| 1.000 kullanıcı, ayda 10'ar soru | yaklaşık 21 dolar | yaklaşık 43 dolar |

Hesap, Qwen 3.8 27B'nin Groq liste fiyatıyla yapıldı: milyon token başına 0,80 dolar girdi, 4,00 dolar çıktı (Aralık 2026). Ortalama, kayıtlı 444 sorudan hesaplandı ve modele hiç gitmeyen soruları da içeriyor. Uzun cevap sütununda toplam token denemelerden, girdi ve çıktı payı tahmin.

Maliyeti düşürmek için yapılanlar:

- **`max_tokens`:** cevap için 900, soru analizi için 500 token üst sınırı var.
- **Modelsiz yol:** "Başka öner" gibi istekler ve malzeme çıkarma işlemleri modele gitmeden yanıtlanıyor.
- **Model kademesi:** analizde daha küçük bir model denendi, soruların bir kısmını çözümleyemediği için tek model kullanıldı.
- **Önbellek:** kullanılmıyor. Aynı soruların tekrarlandığı görülürse ilk eklenecek şey bu.

## Güvenlik ve yönetişim

- **Risk sınıfı:** EU AI Act'e göre sınırlı risk. Sohbet asistanı olduğu için kullanıcının yapay zekâyla konuştuğunu bilmesi gerekir. İşe alım, kredi ya da sağlık kararı gibi yüksek riskli bir alanda çalışmıyor.
- **İnsan onayı:** Asistan yalnızca önerir. Ne pişirileceğine ve alerji durumunda tarifin uygun olup olmadığına kullanıcı karar verir.
- **KVKK:** Hesap ya da kimlik bilgisi istenmez. Mesajlar cevap üretmek için yurt dışındaki model sağlayıcısına gider, bu yüzden adınızı ya da kimliğinizi belirten bilgi yazmayın. Sohbet bellekte tutulur, 30 dakika hareketsizlikten sonra silinir.
- **Injection önlemleri:** Modelin araç kullanma yetkisi yoktur. Tarif seçimi, dışlama ve alerji süzgeci kodda olduğu için model kandırılsa da değişmez. Model çıktısı sayfaya HTML olarak basılmaz.
- **Sırlar:** Anahtar ve şifreler yalnızca ortam değişkenlerindedir.

Ayrıntılar: [kullanım senaryosu](docs/kullanim_senaryosu.md) ve [model kartı](docs/model_karti.md).

## AI kullanımı

- **Uygulamada:** Groq üzerinden Qwen 3.8 27B soruyu düzenler ve cevabı yazar. bge-m3 anlam araması için kullanılır.
- **Geliştirirken:** Kodun, testlerin ve belgelerin büyük bölümü yapay zekâ kodlama asistanı Claude Code ile yazıldı. Veri seti, dil modeli, malzeme kuralları ve arayüz kararlarını proje sahibi verdi, uygulamayı deneyip hataları bildirdi.
- **Soru setleri:** İki seti proje sahibi yazdı. Diğer sorular ChatGPT, Gemini, Copilot ve DeepSeek'e yazdırıldı. Geliştirme sırasındaki ilk setler Claude ile hazırlandı ve bağımsız ölçüm sayılmadı.
- **Asistanın hataları ve düzeltmeler:**
  - Pul biberi evde var sayıyor, ama bunu söylemiyordu. Uygulama denenirken fark edildi, karta "Evde var saydım" satırı eklendi.
  - Tariflerin yalnızca ilk 500 karakterini modele gönderen bir sınır koymuştu, model kalan adımları tahmin ediyordu. Sınır ilk tarif için 4.000 karaktere çıkarıldı ve anlatılan adımlar ayrıca ölçüldü.

## Lisans ve veri

Kod MIT lisansıyla paylaşılıyor ([LICENSE](LICENSE)). Tarif verisi bu lisansın kapsamında değildir.

Tarifler [ye-mek.net](https://ye-mek.net) kaynaklıdır ve Hugging Face'teki [mertbozkurt/turkish-recipe](https://huggingface.co/datasets/mertbozkurt/turkish-recipe) veri setinden (MIT) alınmıştır. Tarif metinlerinin hakları sahiplerine aittir. Bu proje akademik amaçlıdır, ticari kullanım için ayrıca izin gerekir.

Arayüzde three.js (MIT), Figtree yazı tipi (SIL OFL 1.1) ve Poly Haven'dan kaşık modeliyle stüdyo ışığı (CC0) kullanıldı.
