"""Hibrit getirici: yapısal + anahtar kelime + anlamsal adayları birleştirir, ağırlıklı skor ya da RRF ile sıralar,
güven eşiğinin altında boş döner (asistan reddeder / soru sorar).

Aday havuzu = dört getiricinin (yapısal, anahtar kelime, anlamsal, başlık) ilk `pool` sonucunun birleşimi. Özellikler her aday için yeniden hesaplanır:
kapsama (karşılanan zorunlu oranı), kullanıcı malzemesi kullanım oranı, eksik sayısı (yapısal), cosine (anlamsal;
havuz dışında kalan aday için sorgudaki en düşük cosine) tam metin skoru (sorgudaki en yüksek skora bölünmüş) ve başlık benzerliği (pg_trgm).
Kategori: malzemeli (≥2) soruda tercih (yapısal bonus), diğerlerinde ve tarif adından bulunan türlerde sert filtre.
Güven (sırayla): ≥2 malzemeli soruda en az 2 kullanıcı malzemesini kullanan aday varsa 1; soru belirli bir yemek adı
taşıyorsa (`dish_name`, LLM analizinden) bu ad bir başlıkta geçiyorsa 1, geçmiyorsa 0; güçlü bir başlık
eşleşmesi yoksa (< STRONG_TITLE) ve isim benzeri, malzeme/kategori olmayan bir sözcük hiçbir tarifte geçmiyorsa 0
(veride olmayan yemek adı: 'ramen'); kategori istendiyse 1; en az bir bilinen malzemeyi kullanan aday varsa 1;
yalnızca hariç tutma bildiren soruda aday varsa 1; aksi halde en iyi başlık benzerliği ile en yüksek ham
cosine'in büyüğü.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from recipe_assistant.ingest.ingredients import tr_lower
from recipe_assistant.retrieval.base import CoverageIndex, Hit, Retriever, TitleIndex, Vocabulary
from recipe_assistant.retrieval.lexicon import TITLE_TYPES
from recipe_assistant.retrieval.query_parser import ParsedQuery

DRINKS = {"İçecek", "Sıcak-İçecek", "Soğuk-İçecek"}
_SLIMMING_RE = re.compile("zayıfla|diyet|detoks|kilo|ödem|yağ yak|göbek")
RRF_K = 60  # Cormack vd. (2009) önerilen sabit
STRONG_TITLE = 0.8  # bu benzerlikte başlık eşleşmesi varsa bilinmeyen sözcük reddi uygulanmaz (yazım hatalı ad)


@dataclass(frozen=True)
class Weights:
    """Ağırlıklı skor: cov·kapsama + used·kullanım + cos·cos_norm + kw·kw_norm + title·başlık − miss·eksik/5."""

    coverage: float = 1.0
    used: float = 1.0
    missing: float = 0.25
    cos: float = 1.0
    keyword: float = 0.5
    title: float = 1.0


@dataclass
class Candidate:
    """Bir adayın birleştirme özellikleri ve getirici sıraları (0 tabanlı)."""

    recipe_id: str
    coverage: float = 0.0
    used: float = 0.0
    missing: list[str] | None = None
    matched: list[str] = field(default_factory=list)  # kullanıcının bu tarifte kullanılan malzemeleri
    cos: float | None = None
    kw: float = 0.0
    title: float = 0.0
    ranks: dict[str, int] = field(default_factory=dict)


class HybridRetriever:
    """`Retriever` protokolünü uygular; alt getiriciler dışarıdan verilir (bağımlılık enjeksiyonu)."""

    def __init__(self, structured: CoverageIndex, keyword: Vocabulary, semantic: Retriever,
                 title: TitleIndex, weights: Weights = Weights(), mode: str = "weighted",
                 threshold: float | None = None, pool: int = 50) -> None:
        assert mode in ("weighted", "rrf"), mode
        self.structured, self.keyword, self.semantic, self.title = structured, keyword, semantic, title
        self.weights, self.mode, self.threshold, self.pool = weights, mode, threshold, pool

    def search(self, query: ParsedQuery, k: int) -> list[Hit]:
        """Güven eşiği geçilirse en iyi `k` tarif, geçilmezse boş liste."""
        cands, confidence = self.candidates(query)
        if self.threshold is not None and confidence < self.threshold:
            return []
        if set(query.categories) & DRINKS and not _SLIMMING_RE.search(tr_lower(query.text)):
            # içeceklerin çoğu zayıflama çayı/kürü: istenmediyse diğerlerinden sonra gelir
            hits = self.rank(cands, len(cands))
            return sorted(hits, key=lambda h: self.structured.in_categories(h.recipe_id, ["Zayıflama"]))[:k]
        return self.rank(cands, k)

    def candidates(self, query: ParsedQuery) -> tuple[list[Candidate], float]:
        """Aday havuzu ve güven değeri (skorlamadan bağımsız; ayar aramasında bir kez hesaplanıp yeniden kullanılır)."""
        lists = {"structured": self.structured.search(query, self.pool) if query.ingredients or query.categories
                 else [], "keyword": self.keyword.search(query, self.pool),
                 "semantic": self.semantic.search(query, self.pool)}
        ingredient_query = len(query.ingredients) >= 2
        soft_category = ingredient_query and not TITLE_TYPES.keys() & set(query.categories)
        # Malzeme listesi sorusunda başlıkta malzeme adı geçmesi yemek adı niyeti değildir: başlık kaynağı kullanılmaz.
        lists["title"] = [] if ingredient_query else self.title.search(query, self.pool)
        cands: dict[str, Candidate] = {}
        for name, hits in lists.items():
            for rank, h in enumerate(hits):
                if not soft_category and query.categories and not self.structured.in_categories(
                        h.recipe_id, query.categories):
                    continue
                cands.setdefault(h.recipe_id, Candidate(h.recipe_id)).ranks[name] = rank
        cos = {h.recipe_id: h.score for h in lists["semantic"]}
        floor = min(cos.values(), default=0.0)
        kw_max = max((h.score for h in lists["keyword"]), default=0.0) or 1.0
        kw = {h.recipe_id: h.score / kw_max for h in lists["keyword"]}
        title = {h.recipe_id: h.score for h in lists["title"]}
        have = len(query.ingredients)
        for c in cands.values():
            c.cos, c.kw, c.title = cos.get(c.recipe_id, floor), kw.get(c.recipe_id, 0.0), title.get(c.recipe_id, 0.0)
            if not have:
                continue
            cov = self.structured.coverage(query, c.recipe_id)
            if cov:
                c.coverage, _, c.missing = cov
            hit = self.structured.hit_for(query, c.recipe_id)
            c.used = len(hit.matched) / have if hit else 0.0
            c.matched = hit.matched if hit else []
        if ingredient_query and any(c.used * have >= 2 for c in cands.values()):
            confidence = 1.0
        elif query.dish_name:
            # belirli bir yemek soruldu: ad bir başlıkta geçiyorsa ('Pancarlı Humus' <- 'humus') cevaplanır,
            # geçmiyorsa sözcükleri ayrı ayrı bulunsa da reddedilir ('Hünkar pilavı')
            confidence = 1.0 if self.title.has_dish(query.dish_name) else 0.0
        elif max(title.values(), default=0.0) < STRONG_TITLE and self.keyword.unknown_terms(query.free_words):
            confidence = 0.0
        elif query.categories:
            confidence = 1.0
        elif query.ingredients and any(c.used > 0 for c in cands.values()):
            confidence = 1.0  # tek bilinen malzeme ('Kıymam var, yanına birkaç şey alabilirim'): onu kullanan tarifler
        elif query.excluded and not query.ingredients and cands:
            confidence = 1.0  # yalnızca tercih ('Soğan sevmiyorum'): hariç tutmaya uyan adaylar zaten filtreli
        else:
            confidence = max(max(cos.values(), default=0.0), max(title.values(), default=0.0))
        return list(cands.values()), confidence

    def rank(self, cands: list[Candidate], k: int) -> list[Hit]:
        """Adayları seçili moda göre skorlar ve en iyi `k`'yı döner."""
        if self.mode == "rrf":
            scored = [(sum(1 / (RRF_K + r + 1) for r in c.ranks.values()), c) for c in cands]
        else:
            w = self.weights
            lo = min((c.cos for c in cands), default=0.0)
            span = (max((c.cos for c in cands), default=0.0) - lo) or 1.0
            scored = [(w.coverage * c.coverage + w.used * c.used + w.cos * (c.cos - lo) / span + w.keyword * c.kw
                       + w.title * c.title - w.missing * min(len(c.missing or []), 5) / 5, c) for c in cands]
        scored.sort(key=lambda x: (-x[0], x[1].recipe_id))
        return [Hit(c.recipe_id, s, c.missing, c.matched) for s, c in scored[:k]]
