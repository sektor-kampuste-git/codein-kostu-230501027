# Okul reposu (`codein-kostu-230501027`) için dosya listesi önerisi

Durum: **öneri**. Hiçbir şey gönderilmedi, uzak bağlantı eklenmedi. Gönderim kararı ve zamanı Ahmet'in.
Kural (Ahmet, 2026-12-07): okul reposu yalnızca gerekli kod + README içerir; testler şimdilik hariç.

## Dahil

| yol | neden |
|---|---|
| `README.md` | kurulum, mimari, kullanım, yapay zekâ kullanımı, sınırlamalar, lisans |
| `src/recipe_assistant/**` (tüm `.py`) | uygulama kodu: ingest, db, embedding, retrieval, llm, assistant, cli, config, api |
| `src/recipe_assistant/api/static/index.html` | web demosunun tek sayfalık sohbet ekranı (Faz 4; Ahmet kararı: arayüz okul reposuna girer) |
| `db/migrations/001–007*.sql` | şema; uygulama ilk çalıştırmada uygular |
| `data/dictionary/ingredients.csv` | kanonik malzeme sözlüğü; çalışma zamanında okunur (`config.DICTIONARY_CSV`) |
| `requirements.txt`, `pyproject.toml` | bağımlılıklar ve pytest/paket ayarı |
| `docker-compose.yml` | PostgreSQL + pgvector (yalnızca 127.0.0.1) |
| `.env.example` | ortam değişkenleri şablonu (değersiz) |
| `.gitignore`, `.gitattributes` | gizli dosya ve veri dışlama; satır sonu kuralları |

İsteğe bağlı (Ahmet karar verir):
- `scripts/` — değerlendirme ve rapor betikleri. Değerlendirme setleri ve testler gönderilmeyecekse çoğu çalışmaz;
  yalnızca veri hattı için gerekmez (`python -m recipe_assistant.ingest.pipeline` ve `...db.load_recipes` `src/` içinde).
- `reports/*.md` (ölçüm raporları) ve `docs/akademi_denetim.md` — değerlendirme kanıtı olarak faydalı olabilir.
  Raporlar `data/eval` setlerine ve test sonuçlarına atıf yapıyor; setler gönderilmezse README'deki özet yeterli olabilir.

## Hariç

| yol | neden |
|---|---|
| `.env` | gizli bilgiler (DB şifresi, API anahtarları); zaten git dışı |
| `data/raw/`, `data/processed/` | ham/işlenmiş tarif verisi: boyut ve lisans (ye-mek.net içeriği, akademik kullanım, danışman onayı bekleniyor); README veri kaynağını ve yeniden üretimi anlatıyor |
| `models/` | indirilen embedding modelleri (~6 GB), Hugging Face'ten yeniden indirilir |
| `tests/` | Ahmet'in kararı: şimdilik hariç |
| `data/eval/` | değerlendirme setleri (v1–v3, şablon); test/değerlendirme kapsamında, şimdilik hariç |
| `reports/llm_runs/`, `reports/llm_tune_*.md`, `reports/llm_eval_table.md` | ham değerlendirme çıktıları ve ara tablolar |
| `docs/faz2_plan.md`, `docs/v3_ahmet_sablon.md`, `docs/teslim_kriterleri.md`, `docs/okul_repo_listesi.md` | iç çalışma notları |
| `.claude/` | geliştirme aracı ayarı (`.claude/settings.json`), proje koduyla ilgisiz |
| `.venv/`, `__pycache__/`, `.pytest_cache/` | yerel ortam |

## Gönderimden önce kontrol (öneri)

1. Okul reposunu ayrı bir klasöre, yalnızca "Dahil" listesindeki dosyalarla kopyalayın (yerel repodaki geçmişi
   taşımadan); `git grep -E "gsk_|sk-|POSTGRES_PASSWORD=[^c]"` ile gizli bilgi taraması yapın.
2. Temiz bir `.venv` ile README'deki kurulum adımlarını baştan çalıştırın (`--no-llm` ile CLI açılmalı).
3. README'deki ölçüm özeti `reports/`'a bağlantı veriyor: raporlar gönderilmeyecekse bağlantıları metinle değiştirin.
