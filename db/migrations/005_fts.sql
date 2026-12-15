-- Anahtar kelime araması: başlık (A ağırlığı) + yapılış (C) için 'turkish' tsvector ve GIN indeks. Idempotent.
-- Türkçe İ/I küçültmesi veritabanı yerel ayarına bırakılmaz: lower() öncesi İ->i, I->ı (Python tr_lower ile aynı).
ALTER TABLE recipes ADD COLUMN IF NOT EXISTS search_tsv tsvector GENERATED ALWAYS AS (
    setweight(to_tsvector('turkish', replace(replace(title, 'İ', 'i'), 'I', 'ı')), 'A') ||
    setweight(to_tsvector('turkish', replace(replace(steps_text, 'İ', 'i'), 'I', 'ı')), 'C')
) STORED;
CREATE INDEX IF NOT EXISTS recipes_search_tsv_idx ON recipes USING gin (search_tsv);
