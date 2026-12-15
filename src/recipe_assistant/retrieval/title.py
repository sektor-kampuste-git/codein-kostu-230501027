"""Tarif adı getiricisi: sorudaki sözcük öbekleri ile başlıklar arasında trigram benzerliği (pg_trgm, migration 007).

Öbekler sorunun içerik sözcüklerinden (1–3 sözcük) üretilir, Türkçe karakter + boşluk katlanır ('karnı yarık' ->
'karniyarik'). Skor = (word_similarity + similarity) / 2: ilki öbeğin başlıkta ne kadar geçtiğini, ikincisi
başlığın öbeğe ne kadar benzediğini ölçer; 'çorbası' gibi genel bir öbek her çorba başlığında geçer ama tam
başlığa benzemediği için düşük kalır.
"""
from __future__ import annotations

import psycopg

from recipe_assistant.retrieval.base import FILTER_SQL, Hit
from recipe_assistant.retrieval.query_parser import ParsedQuery, fold, spelling_variants

MIN_GRAM = 4  # katlanmış öbek en az bu kadar harf
MAX_N = 3
WORD_SIM_THRESHOLD = 0.5  # pg_trgm varsayılanı 0,6: kısa adlardaki tek harf hatasını ('menmen') kaçırıyor

SEARCH_SQL = """
SELECT r.recipe_id, max((word_similarity(g, r.title_key) + similarity(g, r.title_key)) / 2) AS score
FROM recipes r JOIN unnest(%(grams)s::text[]) AS g ON g <%% r.title_key
WHERE """ + FILTER_SQL + """
GROUP BY r.recipe_id
ORDER BY score DESC, r.recipe_id
LIMIT %(k)s
"""


def grams(words: list[str]) -> list[str]:
    """Ardışık 1–3 sözcüklük katlanmış öbekler ve Türkçe yazıma yaklaştırılmış biçimleri (kısa olanlar atlanır)."""
    out = {fold(" ".join(words[i:i + n])) for n in range(1, MAX_N + 1) for i in range(len(words) - n + 1)}
    out = {v for g in out for v in spelling_variants(g)}
    return sorted(g for g in out if len(g) >= MIN_GRAM)


# Başlık sözcükleri (boşluklar korunarak katlanmış): yemek adının her sözcüğü bir başlık sözcüğünün başında geçmeli.
# Boşluksuz anahtar üzerinde alt dize araması sözcük sınırını aşıyordu ('Topçata Çorbası' içinde 'taco').
TITLE_WORDS = """(' ' || translate(lower(replace(replace(r.title, 'İ', 'i'), 'I', 'ı')),
                             'çğıöşüâîû-''’.,()', 'cgiosuaiu       ') || ' ')"""
DISH_MATCH = 0.75  # yazım hatalı ad için tüm başlıkla trigram benzerliği (sözcük eşleşmesi yoksa)
STEM = 5  # sözcük başı karşılaştırması: 'patatesli' ~ 'patates', 'pilavı' ~ 'pilavı'


class TitleMatcher:
    """Başlık benzerliğiyle sıralayan getirici; filtreler: base.FILTER_SQL."""

    def __init__(self, conn: psycopg.Connection) -> None:
        self._conn = conn

    def search(self, query: ParsedQuery, k: int) -> list[Hit]:
        """En benzer başlıklı `k` tarif; öbek yoksa ya da hiçbiri eşleşmiyorsa boş."""
        gs = grams(query.keywords)
        if not gs:
            return []
        self._conn.execute(f"SET pg_trgm.word_similarity_threshold = {WORD_SIM_THRESHOLD}")
        rows = self._conn.execute(SEARCH_SQL, {"grams": gs, "cats": query.categories, "excl": query.excluded,
                                               "k": k}).fetchall()
        return [Hit(rid, float(score)) for rid, score in rows]

    def has_dish(self, dish_name: str) -> bool:
        """Yemek adı bir başlıkta geçiyor mu: adın her sözcüğü (Türkçe yazım biçimleriyle, ilk `STEM` harf) aynı
        başlıkta bir sözcüğün başında geçmeli ('fırında tavuk patates' ~ 'Fırında Patatesli Tavuk But Yemeği'), ya da
        ad bütün başlığa çok benzemeli (yazım hatası). 'Hünkar pilavı': sözcükler farklı başlıklarda -> False."""
        words = [fold(w) for w in dish_name.split()]
        words = [w for w in words if len(w) >= 3]
        key = "".join(words)
        if len(key) < MIN_GRAM:
            return True  # çok kısa ad: karar verilmez, ret sinyali üretilmez
        params: dict = {"t": DISH_MATCH, "keys": sorted(spelling_variants(key))}
        conds = []
        for i, w in enumerate(words):
            params[f"w{i}"] = sorted({"% " + v[:STEM] + "%" for v in spelling_variants(w)})
            conds.append(f"{TITLE_WORDS} LIKE ANY(%(w{i})s)")
        q = ("SELECT EXISTS (SELECT 1 FROM recipes r WHERE NOT r.is_tip_candidate AND ((" + " AND ".join(conds)
             + ") OR EXISTS (SELECT 1 FROM unnest(%(keys)s::text[]) k WHERE word_similarity(k, r.title_key) >= %(t)s)))")
        return bool(self._conn.execute(q, params).fetchone()[0])
