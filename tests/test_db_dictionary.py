"""Sözlük yükleme ve kanonik eşleme entegrasyon testleri. Veritabanı yoksa atlanır."""
from recipe_assistant.db.load_dictionary import apply_dictionary
from recipe_assistant.db.load_recipes import load
from recipe_assistant.ingest.canonical import Dictionary
from recipe_assistant.ingest.tips import is_tip_candidate


def snapshot(conn):
    return conn.execute(
        "SELECT (SELECT count(*) FROM ingredients), (SELECT count(*) FROM ingredient_synonyms),"
        " (SELECT count(*) FROM recipe_ingredient_canonicals),"
        " (SELECT count(*) FROM recipe_ingredients WHERE canonical_ingredient_id IS NOT NULL)"
    ).fetchone()


def test_dictionary_loaded(conn, sample):
    load(conn, sample[0])
    apply_dictionary(conn)
    d = Dictionary.load()
    n_ing, n_syn, n_links, n_mapped = snapshot(conn)
    assert n_ing == len(d.parent)
    assert n_syn == len(d.lookup)
    assert n_links >= n_mapped > 0
    parent = conn.execute(
        "SELECT p.canonical_name FROM ingredients c JOIN ingredients p ON p.canonical_ingredient_id = c.parent_id"
        " WHERE c.canonical_name = 'yeşil biber'"
    ).fetchone()[0]
    assert parent == "biber"


def test_apply_is_idempotent(conn, sample):
    load(conn, sample[0])
    apply_dictionary(conn)
    first = snapshot(conn)
    apply_dictionary(conn)
    assert snapshot(conn) == first


def test_multi_ingredient_line_gets_multiple_links(conn, sample):
    load(conn, sample[0])
    conn.execute(
        "INSERT INTO recipe_ingredients (recipe_id, position, raw, name)"
        " SELECT recipe_id, 999, 'Tuz, karabiber', 'Tuz, karabiber' FROM recipes LIMIT 1"
    )
    conn.commit()
    apply_dictionary(conn)
    linked = conn.execute(
        "SELECT array_agg(i.canonical_name ORDER BY i.canonical_name) FROM recipe_ingredients ri"
        " JOIN recipe_ingredient_canonicals l ON l.recipe_ingredient_id = ri.id"
        " JOIN ingredients i ON i.canonical_ingredient_id = l.canonical_ingredient_id WHERE ri.position = 999"
    ).fetchone()[0]
    assert linked == ["karabiber", "tuz"]


def test_reloading_recipes_then_applying_keeps_links(conn, sample):
    load(conn, sample[0])
    apply_dictionary(conn)
    first = snapshot(conn)
    load(conn, sample[0])
    apply_dictionary(conn)
    assert snapshot(conn) == first


def test_equipment_and_tip_flags(conn, sample):
    load(conn, sample[0])
    apply_dictionary(conn)
    assert conn.execute("SELECT is_equipment FROM ingredients WHERE canonical_name = 'yağlı kağıt'").fetchone()[0]
    assert not conn.execute("SELECT is_equipment FROM ingredients WHERE canonical_name = 'domates'").fetchone()[0]
    conn.execute("UPDATE recipes SET title = 'Biber Nasıl Közlenir', load_hash = NULL WHERE recipe_id ="
                 " (SELECT min(recipe_id) FROM recipes)")
    conn.commit()
    load(conn, sample[0])  # başlık jsonl'den geri gelir -> bayrak yeniden hesaplanır
    flagged = conn.execute("SELECT count(*) FROM recipes WHERE is_tip_candidate").fetchone()[0]
    expected = sum(is_tip_candidate(t) for t, in conn.execute("SELECT title FROM recipes").fetchall())
    assert flagged == expected
