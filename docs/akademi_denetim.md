# Akademi kriterleri öz-denetimi (ilk denetim 2026-12-08; bütün bölümler 2026-12-24'te teslim öncesi güncellendi)

Durum etiketleri: **uyuyor** / **kısmen** / **eksik**. Ölçümler bu tarihte depo üzerinde çalıştırılan betik ve
komutlarla yapıldı. Mimari değişiklik gerektiren maddeler düzeltilmedi, yalnızca listelendi.

## 1. Klasör yapısı — uyuyor

- `src/recipe_assistant/` alt paketleri sorumluluğa göre ayrık: `ingest/` (temizleme, ayrıştırma, sözlük eşleme),
  `db/` (bağlantı, yükleme, kapsama, tarif kartları), `embedding/` (Embedder + depolama), `retrieval/` (ayrıştırıcı,
  getiriciler, metrikler), `llm/` (istemci, analiz, yanıt), `assistant.py`, `cli.py`, tek ayar modülü `config.py`.
- `db/migrations/` (001–008, idempotent), `data/{dictionary,eval}`, `scripts/` (değerlendirme ve rapor betikleri),
  `tests/`, `reports/`, `docs/`.
- `data/raw`, `data/processed`, `models/`, `.env` git dışında (`.gitignore`).

## 2. SOLID

| ilke | durum | not |
|---|---|---|
| Tek sorumluluk | uyuyor | ayrıştırma / eşleme / yükleme / getirme / yanıt ayrı modüllerde |
| Açık-kapalı | kısmen | yeni getirici/oturum deposu protokolle eklenir (`Retriever`, `SessionStore`); hibrit güven sinyalleri ise `HybridRetriever.candidates` içinde sabit sırayla kodlu (strateji nesnelerine bölünmedi) |
| Liskov | uyuyor | `FakeLLMClient`/`ChatAPIClient`, sahte/gerçek `Embedder` aynı protokolle yer değiştirir (testler bunu kullanıyor) |
| Arayüz ayrımı | uyuyor | protokoller küçük: `Retriever.search`, `Embedder.encode_*`, `LLMClient.complete`, `QueryAnalyzer.analyze` |
| Bağımlılığın tersine çevrilmesi | uyuyor (2026-12-14; web API 2026-12-15) | `HybridRetriever`, `RecipeAssistant`, `GroundedAnswerer` yalnızca protokollere bağlı (`CoverageIndex`, `Vocabulary`, `TitleIndex`, `Retriever`, `RecipeSource`); kompozisyon kökü `assistant.build_assistant` |

Somut sınıf bağımlılıkları 2026-12-14'te giderildi (`docs/solid_refactor_onerisi.md`, davranış aynı: testler ve
v1 test ölçümü birebir). Kalan:
- Değerlendirme betiklerinde kabul kuralları iki yerde: v1 üreticisinde iç fonksiyonlar, v2/v3'te `Rules` sınıfı.
  v1 seti dondurulmuş sayılmadığı için birleştirilebilir, ama v1 dosyasının birebir aynı üretildiği doğrulanmalı.

## 3. Docstring ve tip ipucu — uyuyor (8 tip ipucu eksik)

`src/` ve `scripts/` altında adı alt çizgiyle başlamayan sınıf ve fonksiyonlar (AST taraması, 2026-12-24): docstring
**363/363**, tip ipucu (tüm parametreler + dönüş) **295/303**. Tip ipucu eksik 8 fonksiyonun biri `src/` içinde (`api/main.py`'de iç
yardımcı), 7'si değerlendirme betiklerinde. Testler kapsam dışı.

## 4. Ortam (env) yönetimi — uyuyor

- `.env` yalnızca `config.py` tarafından okunur; `src/` ve `scripts/` içinde başka `load_dotenv`/`getenv` yok;
  tek istisna `api/main.py`'deki `API_NO_LLM` bayrağı (gizli bilgi değil, `.env`'de durmaz). Yollar `config.py`'den gelir; kodda sabit yol/adres yok.
- Veritabanı şifresinin varsayılanı yok, `DbSettings.__repr__` şifreyi göstermez; API anahtarları `config.llm_api_key`
  ile okunur, `ChatAPIClient.__repr__` ve hata mesajları anahtarı içermez (birim testleri bunu doğruluyor).
- `.env.example` tüm değişkenleri boş/örnek değerle belgeliyor; README'de tablo var.

## 5. Güvenlik — uyuyor (iki not)

- Gizli bilgi taraması: tüm git geçmişinde (`git grep` tüm commit'ler) API anahtarı kalıbı (`gsk_…`, `sk-…`) ve gerçek
  şifre yok; `.env` hiç izlenmemiş.
- SQL: kullanıcı girdisi her yerde parametreyle (`%s` / `%(ad)s`) gider. Dinamik SQL yalnızca sabitlerle kuruluyor:
  `psycopg.sql.Literal/Identifier` (model kimliği, indeks adı), `FILTER_SQL` sabit metni ve `title.py`'de modül
  sabiti `WORD_SIM_THRESHOLD` ile `SET` (kullanıcı girdisi değil). Testlerdeki `DROP DATABASE` adı sabit.
- Veritabanı yalnızca `127.0.0.1`'e açık (`docker-compose.yml`), entegrasyon testleri ayrı geçici `recipes_test` veritabanını kullanıyor.
- LLM tarafı: modelin yazdığı tarif kimlikleri sonuç kümesine karşı denetlenir; sonuç yoksa LLM çağrılmaz (uydurma tarif yok).
- Not 1 — bağımlılık taraması (2026-12-15): `pip-audit 2.10.1` (yalnızca .venv'e geçici geliştirme aracı, requirements'a
  eklenmedi) ile `pip-audit -r requirements.txt`: 63 paket tarandı, 2 pakette bulgu:
  - `torch 2.11.0` — PYSEC-2025-194 / CVE-2025-3000 (`torch.jit.script` bellek bozulması, yerel saldırı). Düzeltme
    `2.13.0`: yama değil, ara sürüm atlaması + CUDA 12.8 yapısı gerekiyor → **güncellenmedi, Ahmet'e raporlandı**.
    Projede `torch.jit.script` kullanılmıyor; risk düşük.
  - `setuptools` (torch üzerinden geçişli; çözümde 81.0.0, .venv'de 78.1.0) — CVE-2026-59890 (sdist MANIFEST.in
    hariç tutması), GHSA-xmj3-9gf7-h52w (Windows'ta eski wheel kurulum yolu). Düzeltmeler `83.0.0` / `84.1.0`: büyük sürüm
    → **güncellenmedi, raporlandı**. Proje paket yapmıyor/sdist üretmiyor; risk düşük.
  Yama sürümüyle çözülen bulgu yok; hiçbir paket güncellenmedi.
  **Kapatıldı (2026-12-15, Ahmet onayı):** torch `2.11.0+cu128` → `2.13.0+cu130` (resmi cu130 Windows wheel; sm_120 listede),
  setuptools `78.1.0` → `84.2.1` (requirements'ta `setuptools>=84.1.0`). Doğrulama: `torch.cuda.is_available()` True
  (RTX 5060 Laptop), 327 test, 20 tarif + 10 sorgu bge-m3 vektörleri eskileriyle kosinüs 1,000, v1 test hibrit nDCG@5
  0,850 / MRR 0,921 (aynı). `pip-audit -r requirements.txt`: 62 paket, **bulgu yok**. Ortamdaki `pip 26.1.2` için
  PYSEC-2026-3721 (düzeltme 26.2) var; pip proje bağımlılığı değil, raporlandı.
  **Yeniden tarama (2026-12-24):** temiz kurulumdaki bütün paketler tarandı, proje bağımlılıklarında bulgu yok; aynı
  `pip 26.1.2` kaydı duruyor.
- Not 2: LLM'e giden içerik kullanıcı sorusu + tarif özetleri. Groq sözleşmesi 4.2: girdi/çıktılar eğitimde ya da ince
  ayarda kullanılamaz; varsayılan saklama yok, inceleme logları en fazla 30 gün (2026-12-08'de kaynaktan okundu, README).

## 6. Repo yönetimi — uyuyor

- Yerel git, 230'dan fazla commit, her biri tek konulu ve açıklamalı (Türkçe), commit kimliği noreply e-posta. Geliştirme deposunun uzak bağlantısı yok.
- `.gitattributes`: dondurulmuş değerlendirme setleri LF (SHA-256 kararlı). Dondurulmuş setlerin üreticileri değişse
  de çıktının aynı kaldığı her değişiklikte doğrulanıyor.
- Okul reposuna yalnızca Ahmet'in açık onayıyla, `docs/okul_repo_listesi.md`'deki listeye göre dosya kopyalanır.

## 7. README — uyuyor

Amaç, mimari, kurulum, ortam değişkenleri tablosu, çalıştırma (hat, DB, CLI `--no-llm`), yapay zekâ kullanımı ve veri
gizliliği, ölçüm özeti (ana sonuç: bağımsız havuz test yarısı; kirli sonuçlar ayrı etiketli), bilinen sınırlamalar, veri kaynağı ve lisans.

## 8. Test

1.048 test (2026-12-24; birim + veritabanı varsa entegrasyon); ağa çıkmaz (sahte LLM), GPU gerektirmez (sahte
embedder). Eşzamanlılık: dört paralel `/api/chat` isteği (LLM'siz) ve gerçek havuzla paralel sorgu testi. Testler
geliştirme deposundadır, teslim deposuna konmadı.

## 9. Ölçeklenebilirlik — kısmen (2026-12-16)

- Web API veritabanına `psycopg_pool` bağlantı havuzuyla erişir (`src/recipe_assistant/db/pool.py`; boyut
  `DB_POOL_MIN`/`DB_POOL_MAX`). Önceki tek bağlantı + kilit düzeni kaldırıldı. Yerel ölçümde 6 eşzamanlı istek 0,48 sn,
  aynı istekler sırayla 1,02 sn sürdü.
- Paylaşılan bileşenler iş parçacığı güvenli: hız sınırlayıcı ve embedding modeli kilitli; getiriciler durumsuz.
- Oturumlar bellek içi (`SessionStore` arayüzü; süre sınırı ve en fazla oturum sınırı var). **Eksik:** birden çok süreç
  ya da sunucu için paylaşılan depo (Redis) yok; arayüz buna hazır, sonraki adım olarak bırakıldı.
- Dış sınır: Groq ücretsiz planı (8K token/dk, 100 istek/gün); sınır aşılınca tur LLM'siz yanıtlanır.

## 10. Kurulum — uyuyor (2026-12-16)

- `docker compose up -d --build`: `db` (pgvector, kalıcı volume, sağlık kontrolü) + `app` (`Dockerfile`, Python 3.14,
  torch CPU, sağlık kontrolü). Portlar yalnızca 127.0.0.1; sırlar yalnızca `.env`'den; model dosyaları imaja gömülmez
  (`./models` bağlanır). GPU gerekmez.
- Doğrulandı: imaj derlendi (2,2 GB), iki servis `healthy`, kapsayıcıdaki API yüklü veritabanından yanıt verdi. Boş
  veritabanına ilk kurulum Docker ile 2026-12-22'de uçtan uca çalıştırıldı.
- Yerel kurulum 2026-12-24'te, yalnızca gönderilecek dosyaların olduğu temiz bir klasörde, ayrı ve boş bir veritabanıyla README
  komutlarıyla denendi: sanal ortam 9 sn, paketler 233 sn (çoğu önbellekten), veri indirme, hat ve yükleme 16 sn, CPU'da embedding 51 dk, açılış
  21 sn. Tarif, eşleme, dışlama etiketi ve embedding sayıları geliştirme veritabanıyla aynı; LLM'siz üç soru yanıtlandı. Model
  indirilmedi, var olan kopya kullanıldı. Düzeltilen README hataları: embedding komutu yazıldığı gibi çalışmıyordu
  (`PYTHONPATH` ve sanal ortam eksikti), "Veritabanı" bölümündeki `docker compose up -d` uygulama imajını da derliyordu.
