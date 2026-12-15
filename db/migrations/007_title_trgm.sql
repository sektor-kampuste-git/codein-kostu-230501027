-- Tarif adı araması: Türkçe karakterleri katlanmış, boşluk/noktalamasız başlık anahtarı + pg_trgm GIN indeks.
-- 'Karnı Yarık' / 'karniyarik' / 'Karnıyarık' aynı anahtara iner; yazım hataları trigram benzerliğiyle yakalanır.
-- Katlama Python `query_parser.fold` ile aynıdır (İ->i, I->ı, sonra ı->i, ş->s ...). Idempotent.
CREATE EXTENSION IF NOT EXISTS pg_trgm;
ALTER TABLE recipes ADD COLUMN IF NOT EXISTS title_key text GENERATED ALWAYS AS (
    translate(lower(replace(replace(title, 'İ', 'i'), 'I', 'ı')), 'çğıöşüâîû -''’.,()', 'cgiosuaiu')
) STORED;
CREATE INDEX IF NOT EXISTS recipes_title_key_trgm_idx ON recipes USING gin (title_key gin_trgm_ops);
