-- Tarif embedding'leri: tüm modeller tek tabloda, boyutsuz `vector` sütunu. Idempotent.
-- Modellerin boyutu farklı (e5-base 768, e5-large/bge-m3 1024). Model başına tablo yerine tek tablo + model başına
-- kısmi ifade indeksi seçildi: şema ve yükleme kodu model sayısından bağımsız kalır, yeni model yalnızca yeni bir
-- indeks ister. HNSW indeksi sabit boyut istediğinden indeks `(embedding::vector(dim))` ifadesi üzerine ve
-- `WHERE model_id = ... AND representation = ...` koşuluyla kurulur (bkz. embedding/store.py: ensure_index).
-- load_hash = temsil metninin SHA-1 özeti: metin değişmedikçe yeniden kodlanmaz.
CREATE TABLE IF NOT EXISTS recipe_embeddings (
    recipe_id      text   NOT NULL REFERENCES recipes (recipe_id) ON DELETE CASCADE,
    representation text   NOT NULL,  -- title | ingredients | steps
    model_id       text   NOT NULL,
    load_hash      text   NOT NULL,
    embedding      vector NOT NULL,
    PRIMARY KEY (model_id, representation, recipe_id)
);
