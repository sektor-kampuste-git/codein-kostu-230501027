"""Anahtar kelime getiricisi: PostgreSQL tam metin araması ('turkish', başlık ağırlıklı; migration 005)."""
from __future__ import annotations

import re
import threading

import psycopg

from recipe_assistant.retrieval.base import FILTER_SQL, Hit
from recipe_assistant.retrieval.query_parser import ParsedQuery, edit_distance, fold

# Sorgu sözcükleri VEYA ile bağlanır (doğal dil sorusunda tüm sözcükler başlıkta geçmez); ts_rank_cd başlığı
# (A) yapılıştan (C) çok ağırlıklandırır. Filtreler: base.FILTER_SQL.
SEARCH_SQL = """
WITH q AS (
    SELECT to_tsquery('turkish', coalesce(
        (SELECT string_agg(quote_literal(lexeme), ' | ') FROM unnest(to_tsvector('turkish', %(text)s))), '')) AS tsq
)
SELECT r.recipe_id, ts_rank_cd(r.search_tsv, q.tsq) AS score
FROM recipes r, q
WHERE r.search_tsv @@ q.tsq
  AND {filters}
ORDER BY score DESC, r.recipe_id
LIMIT %(k)s
""".format(filters=FILTER_SQL)


PREFIX = 5  # bilinmeyen sözcük kontrolünde önek uzunluğu (ayar bölümündeki çekimli fiillere göre seçildi)


class KeywordRetriever:
    """Sorunun anahtar sözcüklerini (`ParsedQuery.keywords`) tam metin aramasıyla eşleyen getirici."""

    def __init__(self, conn: psycopg.Connection) -> None:
        self._conn = conn
        self._vocab: set[str] | None = None  # katlanmış başlık/yapılış sözcükleri (yazım toleransı için)
        self._lock = threading.Lock()

    def search(self, query: ParsedQuery, k: int) -> list[Hit]:
        """Tam metin skoruna göre en iyi `k` tarif; anahtar sözcük yoksa boş liste."""
        text = " ".join(query.keywords)
        if not text.strip():
            return []
        rows = self._conn.execute(SEARCH_SQL, {"text": text, "cats": query.categories,
                                               "excl": query.excluded, "k": k}).fetchall()
        return [Hit(rid, float(score)) for rid, score in rows]

    def unknown_terms(self, words: list[str]) -> list[str]:
        """Hiçbir tarifin başlık/yapılışında geçmeyen sözcükler: veride olmayan yemek adı sinyali.
        Türkçe kök bulucu çekimli fiil/iyelik biçimlerini ('hazırlanıyor', 'revaninin') kaçırdığından ilk
        `PREFIX` harfle önek araması yapılır. Durak sözcüğe indirgenen sözcükler sayılmaz."""
        if not words:
            return []
        rows = self._conn.execute(
            "SELECT w FROM unnest(%s::text[]) AS w WHERE numnode(plainto_tsquery('turkish', w)) > 0 "
            "AND NOT EXISTS (SELECT 1 FROM recipes r WHERE r.search_tsv @@ plainto_tsquery('turkish', w) "
            "OR r.search_tsv @@ to_tsquery('simple', quote_literal(left(w, %s)) || ':*'))",
            (words, PREFIX)).fetchall()
        return [w for w, in rows if not self._near_known(w)]

    def warm_up(self) -> None:
        """Sözcük dağarcığını yükler; web uygulaması bunu açılışta yapar, ilk bilinmeyen sözcüklü soru beklemesin."""
        with self._lock:
            if self._vocab is None:
                rows = self._conn.execute("SELECT title || ' ' || steps_text FROM recipes").fetchall()
                words = {w for (t,) in rows for w in re.findall(r"[^\W\d_]+", t) if len(w) >= 3}
                self._vocab = {fold(w) for w in words}  # önce tekilleştir: 523 bin yerine yalnızca ayrı sözcükler katlanır

    def _near_known(self, word: str) -> bool:
        """Türkçe karaktersiz ('corbasi') ya da tek harf hatalı ('menmen') yazım veride geçen bir başlık/yapılış
        sözcüğüne denk mi (katlanmış; 6+ harfte ve ilk harf aynıyken düzenleme mesafesi ≤1, sözcük önekleriyle). Sözcük dağarcığı bir
        kez yüklenir. Kısa sözcükte (< 6) yalnızca katlanmış tam ya da önek eşleşmesi: 'ramen' gibi adların reddi korunur."""
        self.warm_up()
        f = fold(word)
        if f in self._vocab or (len(f) >= PREFIX and any(v[:PREFIX] == f[:PREFIX] for v in self._vocab)):
            return True
        if len(f) < 6:
            return False  # kısa sözcükte tek harf başka sözcük olur ('ramen' ~ 'ragmen')
        return any(v[0] == f[0] and abs(len(v) - len(f)) <= 1 and edit_distance(f, v, 1) <= 1 for v in self._vocab)
