# Faz 2 planı — LLM'siz arama katmanı

Hazırlık tamam (bkz. commit geçmişi): `torch` (CUDA) + `sentence-transformers` `.venv`'de; `src/recipe_assistant/embedding/`
altında `Embedder` protokolü ve `SentenceTransformerEmbedder` (tembel yükleme, e5 önekleri, modeller `models/` klasörüne,
model adı `config.embedding_model()` / `EMBEDDING_MODEL`). Kurallar: yalnızca codein, paketler `.venv`'e, silme yok,
TDD, her adım sonunda anlamlı commit (push yok), docstring + tip ipucu, ayarlar `config.py`'de.

## Kalan adımlar (sırayla)

1. **Model kıyası** — adaylar `BAAI/bge-m3`, `intfloat/multilingual-e5-large`, `intfloat/multilingual-e5-base`
   (her biri ~1–2,3 GB indirme; indirmeden önce Ahmet'e boyutu söyle).
   Tarif başına 3 temsil: (a) başlık + kategoriler, (b) kanonik malzemeler (staple dahil, gereç hariç), (c) yapılış metni (~512 token).
   `scripts/eval_embeddings.py`: `queries_v1.jsonl` `answer` soruları için Recall@5/10, MRR@10 (senaryo × temsil, ayrıca 3 temsilin max'ı),
   indeksleme süresi, sorgu gecikmesi p50/p95, VRAM/RAM; S6 sorularında en iyi skor dağılımı (eşik için). → `reports/embedding_eval.md`
2. **Migration 005** — `recipe_embeddings` (recipe_id FK, representation, model_id, load_hash, `vector(dim)`), HNSW (cosine).
   Model başına boyut farklı → model başına ayrı tablo ya da sabit boyutlu sütun; kararı gerekçelendir. Yükleme idempotent (load_hash + model_id).
3. **Sorgu malzeme çıkarımı** (LLM'siz, geçici) — sözlük/eşanlam eşleşmesi (çok kelimeli önce), yazım hatası için bulanık eşleme
   (stdlib `difflib`, `rapidfuzz` ya da `pg_trgm`; gerekçelendir), olumsuzlama ('olmasın', 'hariç', 'sevmiyorum', '-sız/-siz'), kategori ipuçları.
   Mevcut `ingest/canonical.py` (`normalize`, `Dictionary.match`) yeniden kullanılmalı.
4. **Hibrit retrieval** — `src/recipe_assistant/retrieval/`: `StructuredMatcher` (mevcut `db/coverage.py` mantığı + hariç tutulanlar),
   `SemanticRetriever` (pgvector), `KeywordRetriever` (PostgreSQL FTS; Türkçe İ/ı için `ILIKE` yerine Python `tr_lower` dikkat),
   `HybridRetriever` (kapsama oranı, eksik cezası, cos, keyword ağırlıklı skor + RRF alternatifi) ve güven eşiği. Arayüz + bağımlılık enjeksiyonu.
5. **Değerlendirme** — `scripts/eval_retrieval.py`: yalnız embedding / yapısal+keyword / hibrit / RRF; Recall@5/10, P@5, MRR, nDCG@5,
   eksik liste doğruluğu, S5/S6 doğru cevaplama/ret oranı, filtre ihlali, gecikme. Sabit tohumla %50 ayar / %50 test; sonuçlar test bölümünde.
   → `reports/retrieval_eval.md`

## Bilinen notlar

- Porsiyon/süre verisi yok (S8 soruları bunu söylemeyi bekler).
- `X ya da Y` satırlarında yalnızca ilk seçenek eşleniyor; hibritte alternatifler gerekirse modellenmeli.
- Bazı kabul listeleri çok geniş (S4 kahvaltı 781): Recall bunlarda anlamsız, P@5 ve kategori doğruluğu daha bilgilendirici.

## Durum (2026-12-08)

Adım 1–5 tamamlandı. Model: `BAAI/bge-m3` (`reports/embedding_eval.md`). Karşılaştırma ve seçilen ağırlık/eşik:
`reports/retrieval_eval.md`. Açık noktalar (bir sonraki değerlendirme setiyle, test bölümüne bakmadan ele alınmalı):
- 'Bilinmeyen sözcük' sinyali çekimli fiilleri ('konuyor', 'koyuyoruz', 'sonuncusunun') bilinmeyen sayıp
  cevaplanabilir soruları reddediyor; başlık eşleşmesi bilinmeyen sözcükten önce değerlendirilebilir.
- 'Lazanya' gibi sözlükte malzeme eşanlamı olan yemek adları yemek adı sinyaline girmiyor.
- S6 seti 'terim veride hiç geçmiyor' kuralıyla kurulduğu için S6 doğru ret oranı iyimser.
- Ayrıştırıcı v1 sorularına bakılarak geliştirildi: bağımsız bir soru setiyle (v2) yeniden ölçülmeli.

## Durum (2026-12-08, düzeltmeler + v2)

Düzeltmeler: pg_trgm başlık eşleme (migration 007, `retrieval/title.py`), isim benzeri sözcük filtresi (çekimli fiil
ekleri), 'lazanya' eşanlamı kaldırıldı. v1 test: hibrit nDCG@5 0,750 -> 0,850, yanlış ret %8,3 -> %2,1 (S5 doğru ret
%80 -> %60). Bağımsız v2 (60 soru, tek değerlendirme): hibrit nDCG@5 0,494, MRR 0,541, yanlış ret %23,4, S5 %100 /
S6 %87,5 doğru ret, hariç tutma ihlali %6,2. Ayrıntı: `reports/retrieval_eval.md`. v2'de görülen açıklar (v2'ye göre
ayar yapılmadı; bir sonraki tur için yeni bir set gerekir):
- Çoklu yazım hatası ('mantr, sogn, krma', 'kymalı', 'şekr'): bulanık eşleme 5 harften kısa sözcükleri denemiyor,
  ek almış hatalı sözcükler eşlenmiyor -> malzeme eksik çıkıyor, güven düşüyor, yanlış ret.
- Farklı yazımlı yemek adları ('shakshuka', 'moussaka', 'kruvazan', 'şnitzel') ve 'X nasıl yapılıyor' tipi sorular
  bilinmeyen sözcük ya da düşük cosine yüzünden reddediliyor; başlık benzerliği eşiği (0,8) bu yazımlara yetmiyor.
- S1 (eksiksiz) sorularında hibrit sıralama zayıf: ağırlıklar 'kullanılan malzeme'yi kapsamadan çok öne alıyor.
- 'Etli ekmek' (veride yok) sözcükleri veride geçtiği için reddedilmedi.
