# Akademi kriterleri öz-denetimi (2026-12-08, Faz 3b sonrası)

Durum etiketleri: **uyuyor** / **kısmen** / **eksik**. Ölçümler bu tarihte depo üzerinde çalıştırılan betik ve
komutlarla yapıldı. Mimari değişiklik gerektiren maddeler düzeltilmedi, yalnızca listelendi.

## 1. Klasör yapısı — uyuyor

- `src/recipe_assistant/` alt paketleri sorumluluğa göre ayrık: `ingest/` (temizleme, ayrıştırma, sözlük eşleme),
  `db/` (bağlantı, yükleme, kapsama, tarif kartları), `embedding/` (Embedder + depolama), `retrieval/` (ayrıştırıcı,
  getiriciler, metrikler), `llm/` (istemci, analiz, yanıt), `assistant.py`, `cli.py`, tek ayar modülü `config.py`.
- `db/migrations/` (001–007, idempotent), `data/{dictionary,eval}`, `scripts/` (değerlendirme ve rapor betikleri),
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

## 3. Docstring ve tip ipucu — uyuyor

`src/` ve `scripts/` altında herkese açık (alt çizgiyle başlamayan) sınıf ve fonksiyonlar: docstring **189/189**,
tip ipucu (tüm parametreler + dönüş) **153/153** (AST taramasıyla ölçüldü). Bu denetimde tamamlananlar: v2/v3 set
üreticilerindeki iç `add`, `eval_retrieval` içindeki iç `search`/`bacc` docstring'leri; `eval_embeddings.run_model` ve
`eval_llm.make_bot` için `psycopg.Connection` tipi (commit f7ad25b). Testler kapsam dışı.

## 4. Ortam (env) yönetimi — uyuyor

- `.env` yalnızca `config.py` tarafından okunur; `src/` ve `scripts/` içinde başka `os.environ`/`load_dotenv`/`getenv`
  yok (grep ile doğrulandı). Yollar `config.py`'den gelir; kodda sabit yol/adres yok.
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
- Not 2: LLM'e giden içerik kullanıcı sorusu + tarif özetleri. Groq sözleşmesi 4.2: girdi/çıktılar eğitimde ya da ince
  ayarda kullanılamaz; varsayılan saklama yok, inceleme logları en fazla 30 gün (2026-12-08'de kaynaktan okundu, README).

## 6. Repo yönetimi — uyuyor

- Yerel git, 13 commit, her biri tek konulu ve açıklamalı (Türkçe), commit kimliği noreply e-posta. Uzak bağlantı yok,
  push yapılmadı.
- `.gitattributes`: dondurulmuş değerlendirme setleri LF (SHA-256 kararlı). Dondurulmuş setlerin üreticileri değişse
  de çıktının aynı kaldığı her değişiklikte doğrulanıyor.
- Eksik: okul reposu henüz yok; gönderilecek dosyalar için öneri `docs/okul_repo_listesi.md`.

## 7. README — uyuyor

Amaç, mimari, kurulum, ortam değişkenleri tablosu, çalıştırma (hat, DB, CLI `--no-llm`), yapay zekâ kullanımı ve veri
gizliliği, ölçüm özeti (v1'in iyimserliği ve v2/v3 sonuçlarıyla), bilinen sınırlamalar, veri kaynağı ve lisans.

## 8. Test

262 test (birim + veritabanı varsa entegrasyon); ağa çıkmaz (sahte LLM), GPU gerektirmez (sahte embedder).
