# Okul reposu (`codein-kostu-230501027`) dosya listesi

Durum: **gönderildi** (ilk gönderim 541b92d, güncellemeler 2d2c35c ve 2026-12-15 tarihli "Tarif ayrıntısı (Nasıl yapılır)…"
commit'i). Her gönderim Ahmet'in açık onayıyla yapıldı. Okul reposu yerel geliştirme geçmişini taşımaz; dosyalar kopyalanır.
Kural (Ahmet, 2026-12-07): testler ve değerlendirme setleri okul reposuna girmez.

## Gönderilenler

| yol | neden |
|---|---|
| `README.md` | kurulum, mimari, kullanım, yapay zekâ kullanımı, sınırlamalar, lisans (okul başlığı ve açıklamasıyla) |
| `src/recipe_assistant/**` | uygulama kodu: ingest, db, embedding, retrieval, llm, assistant, recipe_text, cli, config, api |
| `src/recipe_assistant/api/static/**` | web demosunun sohbet ekranı: sayfa, stil, betikler, 3B sahne (`scene/`) ve modelleri (`assets3d/`, kaynaklar `KAYNAK.txt`'te), three.js (MIT) ve Figtree (OFL) lisanslarıyla |
| `db/migrations/*.sql` | şema; uygulama ilk çalıştırmada uygular |
| `data/dictionary/ingredients.csv` | kanonik malzeme sözlüğü; çalışma zamanında okunur (`config.DICTIONARY_CSV`) |
| `scripts/` | veri profili, sözlük raporu ve değerlendirme betikleri (değerlendirme betikleri `data/eval/` setlerini ister) |
| `reports/*.md` | ölçüm ve veri raporları (değerlendirme kanıtı) |
| `reports/ui/beyaz_*.png` | güncel arayüz ekran görüntüleri |
| `reports/ui/*_v3.jpg` | önceki tasarımın ekran görüntüleri (eski tasarımlarınki kaldırıldı, git geçmişinde duruyor) |
| `reports/ui/demo_llmsiz_*.png`, `reports/ui/demo_llm_*.png` | demo provası ekran görüntüleri (LLM'siz ve LLM'li akış) |
| `docs/` | proje raporu taslağı, akademi denetimi, faz planları, SOLID önerisi, teslim kriterleri, Ahmet seti şablonu, bu liste |
| `requirements.txt`, `pyproject.toml` | bağımlılıklar ve pytest/paket ayarı |
| `docker-compose.yml` | PostgreSQL + pgvector ve uygulama servisi (yalnızca 127.0.0.1) |
| `Dockerfile`, `.dockerignore` | uygulama imajı (Python 3.14, torch CPU; model ve `.env` imaja girmez) |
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
4. Temiz kurulum: README adımları ayrı bir klasörde denenir (son deneme 2026-12-24; bulgular README'ye işlendi).

## Son gönderim (2026-12-25, Ahmet'in açık onayıyla)

Gönderimden önceki hâli: 8756a5c, 99 dosya (uzak depo HEAD'i 2026-12-25'te `git ls-remote` ile doğrulandı; yerel kopya
`%TEMP%\codein-okul-export`, tek commit). Yerel `master` "Hariç" kurallarına göre süzülüp içerikçe karşılaştırıldı (satır sonu
farkı sayılmadı).

Toplam 273 dosya, 12,7 MB; bunun yeni ve değişen 210 dosyası 11,9 MB.

Eklenen (174 dosya):
- kök (2): `.dockerignore`, `Dockerfile`
- db/ (1): `db/migrations/008_exclusion_tags.sql`
- docs/ (2): `docs/havuz_bolme.md`, `docs/sunum_ozeti.md`
- reports/ (21): `reports/ahmet2_set_eval.md`, `reports/ahmet2_set_review.md`, `reports/exclusion_check_guvenli_qwen_qwen3.8-27b.md`, `reports/exclusion_check_guvenli_rules.md`, `reports/exclusion_check_kapsam_qwen_qwen3.8-27b.md`, `reports/exclusion_check_kapsam_rules.md`, `reports/exclusion_check_qwen_qwen3.8-27b.md`, `reports/exclusion_check_rules.md`, `reports/exclusion_check_stok_qwen_qwen3.8-27b.md`, `reports/exclusion_check_stok_rules.md`, `reports/fusion_eval.md`, `reports/iyilestirme_taramasi.md`, `reports/pool_deepseek_eval.md`, `reports/pool_deepseek_review.md`, `reports/pool_dev_eval.md`, `reports/pool_dev_review.md`, `reports/pool_test_eval.md`, `reports/pool_test_review.md`, `reports/robustness_eval.md`, `reports/step_accuracy.md`, `reports/step_accuracy_claims.jsonl`
- reports/ (ölçüm tabloları) (67): `reports/ahmet2_eval_table.md`, `reports/ahmet2_eval_table_fix1.md`, `reports/ahmet2_eval_table_fix10.md`, `reports/ahmet2_eval_table_fix11.md`, `reports/ahmet2_eval_table_fix12.md`, `reports/ahmet2_eval_table_fix13.md`, `reports/ahmet2_eval_table_fix14.md`, `reports/ahmet2_eval_table_fix2.md`, `reports/ahmet2_eval_table_fix3.md`, `reports/ahmet2_eval_table_fix4.md`, `reports/ahmet2_eval_table_fix5.md`, `reports/ahmet2_eval_table_fix6.md`, `reports/ahmet2_eval_table_fix7.md`, `reports/ahmet2_eval_table_fix8.md`, `reports/ahmet2_eval_table_fix9.md`, `reports/ahmet_eval_table_fix10.md`, `reports/ahmet_eval_table_fix11.md`, `reports/ahmet_eval_table_fix12.md`, `reports/ahmet_eval_table_fix13.md`, `reports/ahmet_eval_table_fix14.md`, `reports/ahmet_eval_table_fix15.md`, `reports/ahmet_eval_table_fix16.md`, `reports/ahmet_eval_table_fix17.md`, `reports/ahmet_eval_table_fix18.md`, `reports/ahmet_eval_table_fix3.md`, `reports/ahmet_eval_table_fix4.md`, `reports/ahmet_eval_table_fix5.md`, `reports/ahmet_eval_table_fix6.md`, `reports/ahmet_eval_table_fix7.md`, `reports/ahmet_eval_table_fix8.md`, `reports/ahmet_eval_table_fix9.md`, `reports/ahmet_eval_table_kartfix.md`, `reports/pool_deepseek_eval_table.md`, `reports/pool_deepseek_eval_table_excl.md`, `reports/pool_deepseek_eval_table_fix1.md`, `reports/pool_deepseek_eval_table_fix2.md`, `reports/pool_deepseek_eval_table_fix3.md`, `reports/pool_deepseek_eval_table_fix4.md`, `reports/pool_deepseek_eval_table_fix5.md`, `reports/pool_deepseek_eval_table_fix6.md`, `reports/pool_deepseek_eval_table_fix7.md`, `reports/pool_deepseek_eval_table_reviewed.md`, `reports/pool_dev_eval_table.md`, `reports/pool_dev_eval_table_fix1.md`, `reports/pool_dev_eval_table_fix10.md`, `reports/pool_dev_eval_table_fix11.md`, `reports/pool_dev_eval_table_fix12.md`, `reports/pool_dev_eval_table_fix13.md`, `reports/pool_dev_eval_table_fix2.md`, `reports/pool_dev_eval_table_fix3.md`, `reports/pool_dev_eval_table_fix4.md`, `reports/pool_dev_eval_table_fix5.md`, `reports/pool_dev_eval_table_fix6.md`, `reports/pool_dev_eval_table_fix7.md`, `reports/pool_dev_eval_table_fix8.md`, `reports/pool_dev_eval_table_fix9.md`, `reports/pool_test_eval_table.md`, `reports/pool_test_eval_table_fix1.md`, `reports/pool_test_eval_table_fix10.md`, `reports/pool_test_eval_table_fix2.md`, `reports/pool_test_eval_table_fix3.md`, `reports/pool_test_eval_table_fix4.md`, `reports/pool_test_eval_table_fix5.md`, `reports/pool_test_eval_table_fix6.md`, `reports/pool_test_eval_table_fix7.md`, `reports/pool_test_eval_table_fix8.md`, `reports/pool_test_eval_table_fix9.md`
- reports/ui/ (42): `reports/ui/asama1_alt_sayfa_klavye_390_koyu.png`, `reports/ui/asama1_hata_tekrar_gonder_1440.png`, `reports/ui/asama1_sayac_1440.png`, `reports/ui/asama2_alt_sayfa_390.png`, `reports/ui/asama2_kopyala_1440_koyu.png`, `reports/ui/asama2_oturum_notu_1440.png`, `reports/ui/asama2_yazdir_onizleme.png`, `reports/ui/asama3_serit_1440_light.png`, `reports/ui/asama3_serit_390_dark.png`, `reports/ui/asama3_serit_kaldirildi_1440_light.png`, `reports/ui/beyaz_bos_1440.png`, `reports/ui/beyaz_bos_390.png`, `reports/ui/beyaz_koyu_1440.png`, `reports/ui/beyaz_panel_1440.png`, `reports/ui/beyaz_panel_390.png`, `reports/ui/beyaz_sohbet_1440.png`, `reports/ui/beyaz_sohbet_390.png`, `reports/ui/demo_llm_1.png`, `reports/ui/demo_llm_2.png`, `reports/ui/demo_llm_3.png`, `reports/ui/demo_llm_4.png`, `reports/ui/demo_llm_5.png`, `reports/ui/demo_llm_6.png`, `reports/ui/demo_llmsiz_1.png`, `reports/ui/demo_llmsiz_2.png`, `reports/ui/demo_llmsiz_3.png`, `reports/ui/demo_llmsiz_4.png`, `reports/ui/demo_llmsiz_5.png`, `reports/ui/demo_llmsiz_6.png`, `reports/ui/guvenli_alerji_notu_1440.png`, `reports/ui/guvenli_alerji_notu_390.png`, `reports/ui/guvenli_sogan_cipi_1440.png`, `reports/ui/guvenli_sogan_cipi_390.png`, `reports/ui/guvenli_sogan_kaldirildi_1440.png`, `reports/ui/guvenli_sogan_kaldirildi_390.png`, `reports/ui/llm_dusus_390.png`, `reports/ui/llm_seker_hastasi_1440.png`, `reports/ui/llm_serit_1440.png`, `reports/ui/markdown_1440_dark.png`, `reports/ui/markdown_1440_light.png`, `reports/ui/markdown_390_dark.png`, `reports/ui/markdown_390_light.png`
- scripts/ (10): `scripts/build_ahmet2_labels.py`, `scripts/build_pool.py`, `scripts/build_pool_deepseek_labels.py`, `scripts/build_pool_dev_labels.py`, `scripts/build_pool_test_labels.py`, `scripts/eval_deepseek_reviewed.py`, `scripts/eval_exclusions.py`, `scripts/eval_fusion.py`, `scripts/eval_robustness.py`, `scripts/step_accuracy.py`
- src/ (29): `src/recipe_assistant/api/static/assets3d/KAYNAK.txt`, `src/recipe_assistant/api/static/assets3d/cezve.glb`, `src/recipe_assistant/api/static/assets3d/pan.glb`, `src/recipe_assistant/api/static/assets3d/pot.glb`, `src/recipe_assistant/api/static/assets3d/spoon.glb`, `src/recipe_assistant/api/static/assets3d/studio.hdr`, `src/recipe_assistant/api/static/assets3d/whisk.glb`, `src/recipe_assistant/api/static/chat.js`, `src/recipe_assistant/api/static/fonts/OFL.txt`, `src/recipe_assistant/api/static/fonts/figtree-latin-ext-wght-normal.woff2`, `src/recipe_assistant/api/static/fonts/figtree-latin-wght-normal.woff2`, `src/recipe_assistant/api/static/img/cezve.webp`, `src/recipe_assistant/api/static/img/pan.webp`, `src/recipe_assistant/api/static/img/pot.webp`, `src/recipe_assistant/api/static/img/spoon.webp`, `src/recipe_assistant/api/static/img/whisk.webp`, `src/recipe_assistant/api/static/scene/assets.js`, `src/recipe_assistant/api/static/scene/config.js`, `src/recipe_assistant/api/static/scene/index.js`, `src/recipe_assistant/api/static/scene/lighting.js`, `src/recipe_assistant/api/static/scene/materials.js`, `src/recipe_assistant/api/static/scene/motion.js`, `src/recipe_assistant/api/static/style.css`, `src/recipe_assistant/api/static/vendor/three.LICENSE.txt`, `src/recipe_assistant/api/static/vendor/three.min.js`, `src/recipe_assistant/api/static/vendor/three.subset.js`, `src/recipe_assistant/db/pool.py`, `src/recipe_assistant/retrieval/lexicon.py`, `src/recipe_assistant/retrieval/traits.py`

Değişen (36 dosya):
- kök (5): `.env.example`, `.gitattributes`, `README.md`, `docker-compose.yml`, `requirements.txt`
- data/ (1): `data/dictionary/ingredients.csv`
- docs/ (4): `docs/akademi_denetim.md`, `docs/okul_repo_listesi.md`, `docs/proje_raporu.md`, `docs/teslim_kriterleri.md`
- reports/ (1): `reports/ahmet_set_eval.md`
- scripts/ (3): `scripts/build_ahmet_labels.py`, `scripts/eval_llm.py`, `scripts/eval_retrieval.py`
- src/ (22): `src/recipe_assistant/api/app.py`, `src/recipe_assistant/api/main.py`, `src/recipe_assistant/api/schemas.py`, `src/recipe_assistant/api/service.py`, `src/recipe_assistant/api/sessions.py`, `src/recipe_assistant/api/static/index.html`, `src/recipe_assistant/assistant.py`, `src/recipe_assistant/config.py`, `src/recipe_assistant/db/coverage.py`, `src/recipe_assistant/db/load_dictionary.py`, `src/recipe_assistant/embedding/__init__.py`, `src/recipe_assistant/ingest/canonical.py`, `src/recipe_assistant/llm/__init__.py`, `src/recipe_assistant/llm/analysis.py`, `src/recipe_assistant/llm/answer.py`, `src/recipe_assistant/retrieval/base.py`, `src/recipe_assistant/retrieval/hybrid.py`, `src/recipe_assistant/retrieval/keyword.py`, `src/recipe_assistant/retrieval/query_parser.py`, `src/recipe_assistant/retrieval/semantic.py`, `src/recipe_assistant/retrieval/structured.py`, `src/recipe_assistant/retrieval/title.py`

Silinen: yok. Okul reposunda olup geliştirme deposunda bulunmayan dosya yok. Eski arayüz görüntüleri (`_v3` olmayan
`reports/ui/*.jpg`, 13 dosya) okul reposundan 8756a5c'de kaldırılmıştı; yeniden gönderilmez.

`README.md` kopyalanırken okul reposundaki ilk iki satır (`# codein-kostu-230501027` ve açıklaması) korunur, proje adı kalın
satır olarak altına gelir; yalnızca gerisi güncellenir.

Hariç (kural gereği): `tests/`, `data/eval/` (havuz setleri dahil), `data/raw/`, `data/processed/`, `.env`, `models/`,
`.claude/`, `reports/llm_runs/`, `docs/kaldigimiz_yer.md`, `Yeni Metin Belgesi.txt` (şu an çalışma ağacında yok).

Tarama (2026-12-25, 273 dosya): `.env`'deki gizli değerler (iki API anahtarı ve veritabanı şifresi) hiçbir dosyada geçmiyor; API
anahtarı kalıbı, özel anahtar, kişisel e-posta ve yerel kullanıcı yolu yok (yalnızca bu listedeki `noreply@anthropic.com`); 10 MB'ı aşan
dosya yok.

Teslim deposunda bulunmayan dosyalara dayanan komutlar: "Testler" satırı (`tests/`) ve "Değerlendirme" bölümündeki betikler
(`data/eval/`); README bunu söylüyor. `docs/havuz_bolme.md` ve `docs/v3_ahmet_sablon.md` de o setlere yol verir (bağlantı değil).
