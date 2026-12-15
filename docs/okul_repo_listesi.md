# Okul reposu (`codein-kostu-230501027`) dosya listesi

Durum: **gönderildi** (ilk gönderim 541b92d, güncellemeler 2d2c35c ve 2026-12-15 tarihli "Tarif ayrıntısı (Nasıl yapılır)…"
commit'i). Her gönderim Ahmet'in açık onayıyla yapıldı. Okul reposu yerel geliştirme geçmişini taşımaz; dosyalar kopyalanır.
Kural (Ahmet, 2026-12-07): testler ve değerlendirme setleri okul reposuna girmez.

## Gönderilenler

| yol | neden |
|---|---|
| `README.md` | kurulum, mimari, kullanım, yapay zekâ kullanımı, sınırlamalar, lisans (okul başlığı ve açıklamasıyla) |
| `src/recipe_assistant/**` | uygulama kodu: ingest, db, embedding, retrieval, llm, assistant, recipe_text, cli, config, api |
| `src/recipe_assistant/api/static/index.html` | web demosunun tek sayfalık sohbet ekranı |
| `db/migrations/*.sql` | şema; uygulama ilk çalıştırmada uygular |
| `data/dictionary/ingredients.csv` | kanonik malzeme sözlüğü; çalışma zamanında okunur (`config.DICTIONARY_CSV`) |
| `scripts/` | veri profili, sözlük raporu ve değerlendirme betikleri (değerlendirme betikleri `data/eval/` setlerini ister) |
| `reports/*.md` | ölçüm ve veri raporları (değerlendirme kanıtı) |
| `reports/ui/*_v3.jpg` | güncel arayüz ekran görüntüleri (eski tasarımlarınki kaldırıldı, git geçmişinde duruyor) |
| `docs/` | proje raporu taslağı, akademi denetimi, faz planları, SOLID önerisi, teslim kriterleri, Ahmet seti şablonu, bu liste |
| `requirements.txt`, `pyproject.toml` | bağımlılıklar ve pytest/paket ayarı |
| `docker-compose.yml` | PostgreSQL + pgvector (yalnızca 127.0.0.1) |
| `.env.example` | ortam değişkenleri şablonu (değersiz) |
| `.gitignore`, `.gitattributes` | gizli dosya ve veri dışlama; satır sonu kuralları |

## Hariç

| yol | neden |
|---|---|
| `.env` | gizli bilgiler (DB şifresi, API anahtarları); zaten git dışı |
| `data/raw/`, `data/processed/` | ham/işlenmiş tarif verisi: boyut ve lisans; README indirme ve yeniden üretimi anlatıyor |
| `models/` | indirilen embedding modelleri (~4,3 GB bge-m3), Hugging Face'ten yeniden indirilir |
| `tests/` | Ahmet'in kararı: hariç |
| `data/eval/` | değerlendirme setleri; hariç |
| `reports/llm_runs/` | ham değerlendirme çıktıları |
| `docs/kaldigimiz_yer.md` | iç çalışma notu |
| `.claude/` | geliştirme aracı ayarı, proje koduyla ilgisiz |
| `.venv/`, `__pycache__/`, `.pytest_cache/` | yerel ortam |

## Gönderimden önce kontrol

1. Dosyaları "Gönderilenler" listesine göre yerel depodan kopyalayın (geçmiş taşınmaz).
2. Gizli bilgi taraması: API anahtarı kalıpları (`gsk_`, `sk-`), `.env`'deki değerlerin hiçbiri, kişisel e-posta.
3. Boyut: 10 MB'ı aşan dosya gönderilmez.
4. Temiz kurulum: README adımları ayrı bir klasörde denenir (2026-12-15'te yapıldı; bulgular README'ye işlendi).
