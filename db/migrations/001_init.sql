-- Tarif çekirdek şeması. Embedding tabloları ayrı bir dosyada (model seçimine bağlı).
-- Idempotent: tekrar çalıştırılabilir.
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS recipes (
    recipe_id      text PRIMARY KEY,
    title          text NOT NULL,
    steps_text     text NOT NULL,
    servings       integer,
    prep_min       integer,
    cook_min       integer,
    source_name    text NOT NULL,
    source_dataset text NOT NULL,
    license_note   text NOT NULL,
    content_hash   text NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS recipe_categories (
    recipe_id text NOT NULL REFERENCES recipes (recipe_id) ON DELETE CASCADE,
    category  text NOT NULL,
    PRIMARY KEY (recipe_id, category)
);
CREATE INDEX IF NOT EXISTS recipe_categories_category_idx ON recipe_categories (category);

CREATE TABLE IF NOT EXISTS ingredients (
    canonical_ingredient_id serial PRIMARY KEY,
    canonical_name          text NOT NULL UNIQUE,
    is_pantry_staple        boolean NOT NULL DEFAULT false
);

CREATE TABLE IF NOT EXISTS ingredient_synonyms (
    synonym                 text PRIMARY KEY,
    canonical_ingredient_id integer NOT NULL REFERENCES ingredients (canonical_ingredient_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS recipe_ingredients (
    id                      bigserial PRIMARY KEY,
    recipe_id               text NOT NULL REFERENCES recipes (recipe_id) ON DELETE CASCADE,
    position                integer NOT NULL,
    raw                     text NOT NULL,
    grp                     text,
    quantity_min            double precision,
    quantity_max            double precision,
    unit                    text,
    name                    text,
    note                    text,
    optional                boolean NOT NULL DEFAULT false,
    canonical_ingredient_id integer REFERENCES ingredients (canonical_ingredient_id),
    UNIQUE (recipe_id, position)
);
CREATE INDEX IF NOT EXISTS recipe_ingredients_canonical_idx ON recipe_ingredients (canonical_ingredient_id);
-- recipe_id sorguları UNIQUE (recipe_id, position) indeksini kullanır.
