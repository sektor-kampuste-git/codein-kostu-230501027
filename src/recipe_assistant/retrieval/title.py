"""Tarif adı getiricisi: sorudaki sözcük öbekleri ile başlıklar arasında trigram benzerliği (pg_trgm, migration 007).

Öbekler sorunun içerik sözcüklerinden (1–3 sözcük) üretilir, Türkçe karakter + boşluk katlanır ('karnı yarık' ->
'karniyarik'). Skor = (word_similarity + similarity) / 2: ilki öbeğin başlıkta ne kadar geçtiğini, ikincisi
başlığın öbeğe ne kadar benzediğini ölçer; 'çorbası' gibi genel bir öbek her çorba başlığında geçer ama tam
başlığa benzemediği için düşük kalır.
"""
from __future__ import annotations

import re

import psycopg

from recipe_assistant.retrieval.base import FILTER_SQL, Hit
from recipe_assistant.retrieval.query_parser import ParsedQuery, fold, spelling_variants
from recipe_assistant.retrieval.lexicon import _CATEGORY_WORDS, _NOT_LOOKED_UP, _SUFFIXES

MIN_GRAM = 4  # katlanmış öbek en az bu kadar harf
MAX_N = 3
WORD_SIM_THRESHOLD = 0.5  # pg_trgm varsayılanı 0,6: kısa adlardaki tek harf hatasını ('menmen') kaçırıyor

SEARCH_SQL = """
SELECT r.recipe_id, (word_similarity(g, r.title_key) + similarity(g, r.title_key)) / 2 AS score, g, r.title
FROM recipes r JOIN unnest(%(grams)s::text[]) AS g ON g <%% r.title_key
WHERE """ + FILTER_SQL + """
ORDER BY score DESC, r.recipe_id
"""
_INFLECTION_RE = re.compile("(?:n|" + "|".join(_SUFFIXES) + ")*")


def is_other_word(gram: str, word: str) -> bool:
    """`gram` ile başlayan başlık sözcüğü (ikisi de katlanmış) onun çekimi değil, başka bir sözcük mü: 'salata' ~
    'salatalık', 'pasta' ~ 'pastane' (ünlü uyumu: 'pasta' -ne almaz). Aynı kategorinin adıysa ('kahvaltılık') değildir."""
    rest = word[len(gram):]
    if _CATEGORY_WORDS.get(word, "") == _CATEGORY_WORDS.get(gram):
        return False
    last, first = re.findall("[aeiou]", gram)[-1:], re.findall("[aeiou]", rest)[:1]
    return {*last, *first} == {"a", "e"} or not _INFLECTION_RE.fullmatch(rest)


def _names(gram: str, title: str) -> bool:
    """Öbek başlıkta kendisi olarak mı geçiyor; başlık anahtarı boşluksuz olduğundan trigram sözcük sınırını görmez."""
    starts = [w for w in map(fold, title.split()) if w.startswith(gram)]
    return not starts or not all(is_other_word(gram, w) for w in starts)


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


SESSION_SQL = (f"SET pg_trgm.word_similarity_threshold = {WORD_SIM_THRESHOLD}",)  # havuzda her bağlantıya da


class TitleMatcher:
    """Başlık benzerliğiyle sıralayan getirici; filtreler: base.FILTER_SQL."""

    def __init__(self, conn: psycopg.Connection) -> None:
        self._conn = conn

    def search(self, query: ParsedQuery, k: int) -> list[Hit]:
        """En benzer başlıklı `k` tarif; öbek yoksa ya da hiçbiri eşleşmiyorsa boş."""
        gs = grams(query.keywords)
        if not gs:
            return []
        for stmt in SESSION_SQL:
            self._conn.execute(stmt)
        rows = self._conn.execute(SEARCH_SQL, {"grams": gs, "cats": query.categories, "excl": query.excluded}).fetchall()
        best: dict[str, float] = {}  # satırlar skora göre sıralı: tarifin ilk satırı en iyi öbeği
        for rid, score, gram, title in rows:
            if rid not in best and _names(gram, title):
                best[rid] = float(score)
        return [Hit(rid, score) for rid, score in list(best.items())[:k]]

    def has_dish(self, dish_name: str) -> bool:
        """Yemek adı bir başlıkta geçiyor mu: adın her sözcüğü (Türkçe yazım biçimleriyle, ilk `STEM` harf) aynı
        başlıkta bir sözcüğün başında geçmeli ('fırında tavuk patates' ~ 'Fırında Patatesli Tavuk But Yemeği'), ya da
        ad bütün başlığa çok benzemeli (yazım hatası). 'Hünkar pilavı': sözcükler farklı başlıklarda -> False."""
        found = self._dish_query(dish_name)
        if found is None:
            return True  # çok kısa ad: karar verilmez, ret sinyali üretilmez
        where, params = found
        return bool(self._conn.execute(f"SELECT EXISTS (SELECT 1 FROM recipes r WHERE {where})", params).fetchone()[0])

    def dish_recipe(self, dish_name: str, excluded: list[str] | None = None) -> str | None:
        """Adın geçtiği (`has_dish` koşulu) başlıklardan ada en benzeyeni: 'tavuk sote' -> 'Tavuk Sote' içeren bir
        başlık ('Tavuk Pane' değil; yalnız trigram benzerliği onu seçebiliyordu). Yoksa ya da ad çok kısaysa None."""
        found = self._dish_query(dish_name)
        if found is None:
            return None
        where, params = found
        where += " AND " + FILTER_SQL  # hariç tutulan malzemeli tarif seçilmez ('glutensiz makarna')
        params |= {"cats": [], "excl": list(excluded or [])}
        sim = "(SELECT max(similarity(k, r.title_key)) FROM unnest(%(keys)s::text[]) k)"
        row = self._conn.execute(f"SELECT r.recipe_id FROM recipes r WHERE {where} "
                                 f"ORDER BY {sim} DESC, length(r.title), r.recipe_id LIMIT 1", params).fetchone()
        return row[0] if row else None

    @staticmethod
    def _dish_query(dish_name: str) -> tuple[str, dict] | None:
        """`has_dish` / `dish_recipe` ortak WHERE koşulu ve parametreleri; ad çok kısaysa None."""
        folded = [fold(w) for w in dish_name.split()]
        words = [w for w in folded if len(w) >= 3]
        short = [w for w in folded if len(w) == 2]  # 'su böreği': kısa sözcük atılmaz, tam sözcük olarak aranır
        if len("".join(words)) < MIN_GRAM:
            return None
        key = "".join(w for w in folded if len(w) >= 2)  # yazım hatası yolu da kısa sözcüğü içerir
        params: dict = {"t": DISH_MATCH, "keys": sorted(spelling_variants(key))}
        conds = []
        for i, w in enumerate(words):
            params[f"w{i}"] = sorted({"% " + (v if v in _NOT_LOOKED_UP else v[:STEM]) + "%" for v in spelling_variants(w)})
            conds.append(f"{TITLE_WORDS} LIKE ANY(%(w{i})s)")
        for i, w in enumerate(short):
            params[f"s{i}"] = f"% {w} %"
            conds.append(f"{TITLE_WORDS} LIKE %(s{i})s")
        where = ("NOT r.is_tip_candidate AND ((" + " AND ".join(conds)
                 + ") OR EXISTS (SELECT 1 FROM unnest(%(keys)s::text[]) k WHERE word_similarity(k, r.title_key) >= %(t)s))")
        return where, params
