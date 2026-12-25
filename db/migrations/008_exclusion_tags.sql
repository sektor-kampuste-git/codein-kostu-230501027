-- Yalnızca dışlama süzgecinde sayılan tarif etiketleri ("güvenli taraf", 2026-12-23): 'X ya da Y'nin öbür seçeneği,
-- şüpheli öbekler (sütlü çikolata -> süt), eşlenemeyen satırdaki ve tarif adındaki malzeme sözcükleri.
-- Olumlu arama, eksik malzeme ve embedding metni bu tabloyu okumaz. Sözlük yüklenirken baştan kurulur. Idempotent.
CREATE TABLE IF NOT EXISTS recipe_exclusion_tags (
    recipe_id               text    NOT NULL REFERENCES recipes (recipe_id) ON DELETE CASCADE,
    canonical_ingredient_id integer NOT NULL REFERENCES ingredients (canonical_ingredient_id) ON DELETE CASCADE,
    source                  text    NOT NULL,  -- line | title
    PRIMARY KEY (recipe_id, canonical_ingredient_id)
);
CREATE INDEX IF NOT EXISTS ret_canonical_idx ON recipe_exclusion_tags (canonical_ingredient_id);
