import pandas as pd

from recipe_assistant.ingest.pipeline import build_recipes


def _df(rows):
    return pd.DataFrame(rows, columns=["Title", "Question", "Category", "Materials", "How-to-do"])


def test_exact_duplicates_merge_categories():
    m = "['500 gr kıyma', 'Tuz']"
    recipes, stats = build_recipes(_df([
        ["Köfte", "q", "Et Yemekleri", m, "Yoğurun."],
        ["Köfte", "q", "Pratik", m, "Yoğurun."],
        ["Köfte", "q", "Et Yemekleri", m, "Yoğurun."],
    ]))
    assert len(recipes) == 1
    assert recipes[0].categories == ["Et Yemekleri", "Pratik"]
    assert stats["input_rows"] == 3 and stats["merged_duplicates"] == 2


def test_same_title_different_content_kept_and_reported():
    recipes, stats = build_recipes(_df([
        ["Köfte", "q", "A", "['500 gr kıyma']", "Yoğurun."],
        ["Köfte", "q", "A", "['400 gr kıyma']", "Yoğurun."],
    ]))
    assert len(recipes) == 2
    assert recipes[0].recipe_id != recipes[1].recipe_id
    assert stats["near_duplicates"] == [("Köfte", 2)]


def test_recipe_fields():
    r = build_recipes(_df([["Çılgın Kek", "q", "Tatlı", "['Üzeri İçin:', '1 paket vanilya']", " Karıştırın.  "]]))[0][0]
    assert r.recipe_id.startswith("cilgin-kek-") and len(r.recipe_id) == len("cilgin-kek-") + 8
    assert r.source_name == "ye-mek.net" and r.source_dataset == "mertbozkurt/turkish-recipe"
    assert r.steps_text == "Karıştırın."
    assert r.servings is None and r.prep_min is None and r.cook_min is None
    assert [(i.group, i.unit, i.name) for i in r.ingredients] == [("Üzeri İçin", "paket", "vanilya")]
    again = build_recipes(_df([["Çılgın Kek", "q", "Tatlı", "['Üzeri İçin:', '1 paket vanilya']", " Karıştırın.  "]]))[0][0]
    assert again.recipe_id == r.recipe_id and again.content_hash == r.content_hash
