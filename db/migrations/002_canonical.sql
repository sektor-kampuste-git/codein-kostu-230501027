-- Kanonik malzeme sözlüğü: kategori, tek seviyeli üst malzeme (yeşil biber -> biber),
-- ve çoklu malzeme satırları ("Tuz, karabiber") için bağlantı tablosu. Idempotent.
ALTER TABLE ingredients ADD COLUMN IF NOT EXISTS category text;
ALTER TABLE ingredients ADD COLUMN IF NOT EXISTS parent_id integer REFERENCES ingredients (canonical_ingredient_id);

CREATE TABLE IF NOT EXISTS recipe_ingredient_canonicals (
    recipe_ingredient_id    bigint  NOT NULL REFERENCES recipe_ingredients (id) ON DELETE CASCADE,
    canonical_ingredient_id integer NOT NULL REFERENCES ingredients (canonical_ingredient_id) ON DELETE CASCADE,
    match_method            text    NOT NULL,  -- exact | stripped | suffix | alternative
    PRIMARY KEY (recipe_ingredient_id, canonical_ingredient_id)
);
CREATE INDEX IF NOT EXISTS ric_canonical_idx ON recipe_ingredient_canonicals (canonical_ingredient_id);
