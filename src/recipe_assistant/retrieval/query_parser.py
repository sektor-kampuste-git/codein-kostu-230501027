"""Kullanıcı sorusundan malzeme, hariç tutulan malzeme, kategori ipucu ve istenen tarif sayısını çıkarır (LLM'siz).

Sıra: kategori sözcükleri -> sözlükte tam eşleşme (çok sözcüklü adlar önce, Türkçe karaktersiz yazım ve ekler
tolere edilir) -> kalan sözcüklerde bulanık eşleşme (yazım hatası) -> olumsuzlama ('olmasın', 'hariç',
'sevmiyorum', 'X-sız') ile hariç tutma.

Bulanık eşleşme için stdlib `difflib` seçildi: sözlük küçük (~1.500 anahtar), soru başına birkaç sözcük
karşılaştırılıyor; yeni bağımlılık (rapidfuzz) ya da her soruda veritabanı gidiş-dönüşü (pg_trgm) gerekmiyor
ve ayrıştırıcı veritabanı olmadan test edilebiliyor. Türkçe karakter/boşluk katlaması (ş->s, 'zeytin yağı' ->
'zeytinyagi') yazım hatalarının çoğunu bulanık eşleşmeye gelmeden çözüyor.
"""
from __future__ import annotations

import difflib
import re
from dataclasses import dataclass, field, replace

from recipe_assistant.ingest.canonical import Dictionary
from recipe_assistant.ingest.ingredients import tr_lower
from recipe_assistant.retrieval.traits import OVEN, SPICY
from recipe_assistant.retrieval.lexicon import (  # noqa: F401  (bazı adlar dışarıdan buradan alınıyor)
    _FOLD, _SUFFIXES, _VERB_SUFFIXES, _NON_NOUN_PREFIXES, _NEG_SUFFIXES, _SOFTEN, _NOT_INGREDIENT, _HEALTH_CUES, _LIST_CUES, _CONJUNCTIONS,
    _CATEGORY_WORDS, _CATEGORY_BIGRAMS, KNOWN_CATEGORIES, TITLE_TYPES, _TYPE_WORDS, _TYPE_NAMES, _ASK_PREFIXES, _DRINK_VERBS,
    _NOT_LOOKED_UP, _NEG_CUES, _GROUP_EXCLUDES, _NEG_GROUPS,
    _DAIRY, _PHRASE_EXCLUDES, _ANIMAL, _GLUTEN, _DIETS, _METHOD_PREFIXES,
    _REMOVE_CUES, _POS_MARKERS, _STOP, _COLLOQUIAL, _INTERJECTION_RE, _NUMBER_WORDS,
    _TOKEN_RE, _FUZZY_CUTOFF, _FUZZY_MIN_LEN, _TURKIFY, _STOP_SUFFIXES, _ADD_VERBS, _DIET_PHRASES, EXCLUSION_GROUPS, _TRAIT_PATTERNS, GENERIC, derived_of,
    _ALLERGY_ALSO, _EXCLUDE_CUES, _LIGHTER_WORDS, _OTHER_CUES, _OTHER_WORDS, _WHOLE_GROUP_WORDS,
)

# 'Elimde yok' bildirimi ('yok mu?' sorusu değil) ve onu ikame/yapılabilirlik sorusuna çeviren sözler
_ABSENT_RE = re.compile(r"\b(?:yok(?:muş|mus)?|kalma(?:dı|di|mış|mis)|bit(?:ti|miş|mis)|tüken(?:di|miş))\b(?!\s+m[uı]\b)")
_ABSENT_ASK_RE = re.compile(r"\byerine\b|\bkullan|\bkoy(?!un)|\bolmadan\b|\bonsuz\b|\bolur\s+m[uı]\b")

# İkame sorusu: X'i gösteren söz ('X yerine', 'X olmadan', 'X yok / bulamadım') ve soruya çeviren söz
_SWAP_ASK = (r"\bne(?:yi|yle|ler)?\s+(?:kullan|koy|ekle|kat)|\bhangi\s+malzeme|\b(?:kullan|koy|ekle|kat)\w*\s+(?:olur|olmaz)\s+m[uı]"
             r"|\b(?:kullan|koy|ekle|kat)\w*\s+m[iıuü]y[iıuü][mz]\b")
_SWAP_ASK_RE = re.compile(_SWAP_ASK)
_SWAP_DO_RE = re.compile(_SWAP_ASK + r"|\b(?:olur|yapılır|yapabilir)\s+m[uıi]")  # 'yerine' ve 'olmadan' ile bunlar da sorudur
_INSTEAD_RE = re.compile(r"\b(?:(?:onun|bunun)\s+)?yerine\b")
_WITHOUT_RE = re.compile(r"\bolmadan\b")
_NOT_FOUND_RE = re.compile(r"\bbulam(?:ad|ıyor|iyor)\w*")
# Sağlık gerekçesi: neyi kastettiği ayrıştırılamasa da sorulan malzeme dışlanır (güvenli taraf)
_HEALTH_RE = re.compile(r"alerj|intolerans|hassasiyet|dokunuyor|hasta(?:sı|yım|lı)|yasak|çölya[kğ]|diyabet")


@dataclass
class Swap:
    """İkame sorusu: yerine başka malzeme sorulanlar ve (alerji, istememe, diyet nedeniyle) yine de dışlananlar."""

    names: list[str]
    excluded: list[str]


def turkify(folded: str) -> str:
    """Katlanmış bir sözcük öbeğini Türkçe yazıma yaklaştırır (yalnızca yaygın yabancı harf kalıpları)."""
    for a, b in _TURKIFY:
        folded = folded.replace(a, b)
    return folded


def spelling_variants(folded: str) -> set[str]:
    """Başlık eşlemesinde denenecek yazımlar: kendisi, Türkçe yazıma yaklaştırılmışı ve çift ünsüzleri tekleştirilmişi
    ('hummus' -> 'humus'). Çift harfli Türkçe adlar ('muhallebi') ilk iki biçimle eşleşmeye devam eder."""
    t = turkify(folded)
    return {folded, t, re.sub(r"([^aeiou])\1", r"\1", t)}


def fold(s: str) -> str:
    """Türkçe küçük harf + Türkçe karakter katlama + boşluk silme: 'Zeytin Yağı' -> 'zeytinyagi'."""
    return tr_lower(s).translate(_FOLD).replace(" ", "")


def asks_mild(text: str) -> bool:
    """Mesaj acı malzemeleri dışlıyor mu ('acı yemiyorum', 'acısız olsun'); ayrıştırıcının kullandığı kalıp."""
    joined = " ".join(_TOKEN_RE.findall(tr_lower(text).translate(_FOLD)))
    return any(p.search(joined) for p, trait in _TRAIT_PATTERNS if trait == SPICY)


@dataclass
class ParsedQuery:
    """Ayrıştırılmış soru. `ingredients`/`excluded` kanonik adlardır; `categories` DB kategori adlarıdır."""

    text: str
    ingredients: list[str] = field(default_factory=list)
    excluded: list[str] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)  # konuşma durumundan çıkarılacaklar ('domatesi çıkar')
    categories: list[str] = field(default_factory=list)
    count: int | None = None
    keywords: list[str] = field(default_factory=list)  # anahtar kelime araması için içerik sözcükleri
    free_words: list[str] = field(default_factory=list)  # malzeme/kategori olarak tanınmayan içerik sözcükleri
    unrecognized: list[str] = field(default_factory=list)  # dışlanmak istenen ama malzeme olarak tanınmayan sözcükler
    dish_name: str | None = None  # soru belirli bir yemeği soruyorsa normalize adı (LLM analizinden)


@dataclass
class _Mention:
    start: int
    end: int  # dahil değil
    canonical: str
    negated_suffix: bool = False
    edited: bool = False  # düzenleme mesafesi yedeğiyle bulundu


_PICK_RE = re.compile(r"\bhangi(?:si|leri)")
_PICK_FILL_RE = re.compile(r"\bhangi(?:si|leri)\w*|\b(?:bunlar|içler|aralar|öneriler)\w*|\bolan\w*|\b(?:yi|yapa)yebilirim\b"
                           r"|\byapabilirim\b|\?")


class QueryParser:
    """Sözlük tabanlı soru ayrıştırıcı. Sözlük dışarıdan verilir (bağımlılık enjeksiyonu)."""

    def __init__(self, dictionary: Dictionary) -> None:
        self._index: dict[str, str] = {}
        for key, canon in dictionary.lookup.items():
            self._index.setdefault(fold(key), canon)
        self._by_category: dict[str, list[str]] = {}
        for canon, cat in dictionary.category.items():
            self._by_category.setdefault(cat, []).append(canon)
        for name in GENERIC:
            self._index.setdefault(fold(name), name)
            if name in dictionary.category.values():  # 'balık yemiyorum': kategori dışlaması genel adı da kapsar
                self._by_category[name] = [name, *self._by_category[name]]
        self._index.setdefault("muskatcevizi", "muskat")  # ceviz değil
        self._keys = list(self._index)
        self._max_n = max(len(k.split()) for k in dictionary.lookup)
        self._equipment = {c for c, e in dictionary.equipment.items() if e}
        self.staples = {c for c, s in dictionary.staple.items() if s}
        self._by_category_names = list(dictionary.category)

    def _expand(self, names: tuple[str, ...]) -> list[str]:
        """Kategori adlarını kanoniklerine açar; kategori olmayan adlar kanonik sayılır."""
        return [c for n in names for c in self._by_category.get(n, [n])]

    def with_derived(self, excluded: list[str]) -> list[str]:
        """Dışlamalara tek malzemelerin türevlerini ekler (`derived_of`; olumlu eşleşme değişmez). Genel ad türleriyle
        birlikte dışlanır (LLM yalnızca 'balık' yazabilir)."""
        excluded = excluded + [k for c in excluded if c in GENERIC for k in self.parse(f"{c} yemiyorum").excluded]
        extra = [n for c in excluded for n in self._by_category_names if derived_of(c, n)]
        return list(dict.fromkeys(excluded + extra))

    def exclusion_groups(self) -> list[tuple[str, list[str]]]:
        """Şerit için dışlama grupları, kategorileri kanoniklere açılmış (ayrıştırıcının dışladığı biçimde)."""
        return [(label, list(dict.fromkeys(self._expand(names)))) for label, names in EXCLUSION_GROUPS]

    def parse(self, text: str) -> ParsedQuery:
        """Soruyu ayrıştırır; malzemeler soru içindeki sıralarıyla, yinelenmeden döner."""
        raw = _TOKEN_RE.findall(tr_lower(text).replace("'", "").replace("’", ""))
        raw = [_colloquial(t) for t in raw]
        toks = [t.translate(_FOLD) for t in raw]
        used = [t in ",.;!?" for t in toks]
        q = ParsedQuery(text=text)
        q.count = self._count(toks)
        q.categories = self._categories(toks, used)
        used_marks, cat_used = [t in ",.;!?" for t in toks], list(used)
        mentions = self._exact(toks, used) + self._fuzzy(toks, used)
        # düzenleme yedeği bitişik eşleşmenin parçasıysa atılır ('kaşar peynri' -> yalnız kaşar peyniri, 'peynir' değil)
        mentions = [m for m in mentions if not (m.edited and any(
            o is not m and (o.end == m.start or o.start == m.end) and m.canonical in o.canonical for o in mentions))]
        starts, ends = {m.start for m in mentions}, {m.end for m in mentions}
        mentions = [m for m in mentions if m.canonical not in GENERIC or not (
            self._names_dish(toks, m.end, starts) or (toks[m.start] == "baligi" and m.start in ends))]  # 'patlıcan balığı'
        # '-sız' ekli söz ardından malzeme geliyorsa sıfattır ('tuzsuz tereyağı'): ne malzeme ne hariç tutma
        mentions = sorted((m for m in mentions if not (m.negated_suffix and m.end in starts)), key=lambda m: m.start)
        excluded = self._negated(toks, mentions)
        removed = self._negated(toks, mentions, _REMOVE_CUES, suffix=False)
        for m in mentions:
            target = q.removed if id(m) in removed else q.excluded if id(m) in excluded else q.ingredients
            if m.canonical not in target:
                target.append(m.canonical)
        drop = {i for m in mentions if id(m) in excluded for i in range(m.start, m.end)}

        def exclude(names: tuple[str, ...]) -> None:
            """Kategori adlarını malzemelerine açıp hariç tutulanlara tekrarsız ekler."""
            q.excluded += [c for c in self._expand(names) if c not in q.excluded]

        for i, j in self._scopes(toks):  # 'et yemiyorum', 'balık yemek istemiyorum' -> kategori düzeyinde hariç
            for k in range(i + 1, j):
                for words, cats in _NEG_GROUPS.items():
                    if (toks[k] in words or toks[k] in {w + s for w in words for s in ("li", "lu")}  # 'etli olmasın'
                            or any(len(w) > 2 and w not in _WHOLE_GROUP_WORDS and toks[k].startswith(w) for w in words)):
                        exclude(cats)
                        drop.add(k)  # olumsuzlanan grup sözcüğü arama sözcüğü değildir ('balık' ~ 'Bal Kabağı')
                if self._categories([toks[k]], [False]):
                    drop.add(k)  # olumsuzlanan kategori sözcüğü kategori isteği değildir ('çorba olmasın')
                for (a, b), names in _PHRASE_EXCLUDES.items():
                    if toks[k] == a and k + 1 < j and toks[k + 1].startswith(b):
                        exclude(names)
                        drop |= {k, k + 1}
        for k, t in enumerate(toks):  # 'vegan besleniyorum', 'laktoz tüketemiyorum', 'glutensiz'
            for words, cats in _NEG_GROUPS.items():  # '-sız' ekli grup sözcüğü: 'etsiz', 'mercimeksiz', 'şekersiz'
                if t in {w + s for w in words for s in _NEG_SUFFIXES}:
                    exclude(cats)
                    drop.add(k)
            diet = next((names for w, names in _DIETS.items() if t.startswith(w)), None)
            if diet:
                exclude(diet)
                drop.add(k)
            for (a, b), names in _DIET_PHRASES.items():  # 'şeker hastasıyım': şeker de başlık arama sözcüğü olmaz
                if t == a and k + 1 < len(toks) and toks[k + 1].startswith(b):
                    exclude(names)
                    drop |= {k, k + 1}
        joined = " ".join(toks)
        for pattern, trait in _TRAIT_PATTERNS:  # 'acı yemiyorum', 'acısız olsun'
            for m in pattern.finditer(joined):
                exclude((trait,))
                first = joined[: m.start()].count(" ")
                drop |= set(range(first, first + m.group().count(" ") + 1))
        if _HEALTH_RE.search(tr_lower(text)):
            exclude(tuple(n for c in q.excluded for n in _ALLERGY_ALSO.get(c, ())))
        q.categories = self._categories([t if i not in drop else "" for i, t in enumerate(toks)], [False] * len(toks))
        if "Zayıflama" in q.categories and len(q.categories) > 1:
            q.categories.remove("Zayıflama")  # 'diyet bir çorba': veride diyet işareti yok, sert süzgeç olmaz
        q.ingredients = [c for c in q.ingredients if c not in q.excluded]
        if q.categories == ["Sos"] and q.ingredients:
            q.categories, cat_used = [], used_marks  # 'makarna var, sos yapmak istiyorum': sos o malzeme için, sos listesi değil
        content = [i for i, t in enumerate(toks) if i not in drop and t not in _STOP
                   and not _is_neg_cue(toks, i) and not _is_stop(t) and t not in _REMOVE_CUES and t not in _NUMBER_WORDS and t.isalpha()]
        known = {i for m in mentions for i in range(m.start, m.end)} | {i for i, u in enumerate(cat_used) if u}
        refused = {k for i, j in self._scopes(toks) for k in range(i + 1, j)
                   if toks[j] in _EXCLUDE_CUES or (toks[j].startswith(_HEALTH_CUES) and toks[j + 1:j + 2] not in (["yok"], ["degil"]))}
        objects = {next((k for k in range(j - 1, i, -1) if not _is_stop(toks[k]) and not toks[k].startswith(_NOT_INGREDIENT)), -1)
                   for i, j in self._scopes(toks)}  # dışlanan ad işaretin hemen önünde ('bu arada susam alerjim') ya da listede
        unknown = [i for i in content if i in refused and i not in known and _is_noun_like(toks[i])
                   and not toks[i].startswith(_NOT_INGREDIENT)]
        q.unrecognized = [raw[i] for i in unknown
                          if i in objects or {*toks[max(i - 1, 0):i], *toks[i + 1:i + 2]} & (_CONJUNCTIONS | {","})]
        content = [i for i in content if i not in unknown]  # istenmeyen sözcük aranmaz
        q.keywords = [raw[i] for i in content]
        q.free_words = [raw[i] for i in content if i not in known and _is_noun_like(toks[i])]
        return q

    # --- adımlar ---

    @staticmethod
    def _names_dish(toks: list[str], j: int, starts: set[int]) -> bool:
        """Genel addan sonra yemeğin adı geliyor mu ('mercimek çorbası', 'fasulye piyazı'): öyleyse malzeme bildirimi
        değildir."""
        return (j < len(toks) and toks[j].isalpha() and j not in starts and not _is_stop(toks[j])
                and toks[j] not in _POS_MARKERS | _REMOVE_CUES and not _is_neg_cue(toks, j))

    @staticmethod
    def _count(toks: list[str]) -> int | None:
        for t in toks:
            if t.isdigit() and 1 <= int(t) <= 20:
                return int(t)
            if t in _NUMBER_WORDS:
                return _NUMBER_WORDS[t]
        return None

    @staticmethod
    def _categories(toks: list[str], used: list[bool]) -> list[str]:
        cats: list[str] = []
        nxt = toks[1:] + [""]
        for i, t in enumerate(toks):
            cat = _CATEGORY_BIGRAMS.get((t, nxt[i]))
            span = 2
            if cat is None:
                cat = _TYPE_WORDS.get(t) or (_TYPE_NAMES.get(t) if nxt[i].startswith(_ASK_PREFIXES) else None) or next((c for w, c in _CATEGORY_WORDS.items() if t == w or (t.startswith(w) and _is_suffix(t[len(w):]))), None)
                span = 1
            if cat:
                used[i:i + span] = [True] * span
                if cat not in cats:
                    cats.append(cat)
        verbs = [i for i, t in enumerate(toks) if t in _DRINK_VERBS]
        if verbs and not cats:  # 'soğuk bir şey içmek istiyorum'; 'çorba içmek' değil
            cats = ["İçecek"]
            used[verbs[0]] = True
        if any(c in TITLE_TYPES for c in cats):  # istenen tür sonda: 'kahvaltı için içecek', 'içeceğin yanına kurabiye'
            cats = cats[-1:] if cats[-1] in TITLE_TYPES else [c for c in cats if c not in TITLE_TYPES]
        if cats == ["İçecek"]:
            for i, t in enumerate(toks):
                cold = t.startswith(("soguk", "serin", "buz"))
                if cold or t == "sicak":
                    used[i] = True
                    cold ^= nxt[i].startswith(("hava", "gun"))  # 'sıcak havada içecek' soğuk olandır
                    cats = ["Soğuk-İçecek" if cold else "Sıcak-İçecek"]
        return cats

    def _lookup(self, key: str) -> tuple[str | None, bool]:
        """Katlanmış anahtarı sözlükte arar; bulunamazsa en çok iki eki atıp (ünsüz yumuşaması dahil) dener.
        (kanonik | None, '-sız' eki atıldı mı)"""
        if key in self._index:
            return self._index[key], False
        frontier = [(key, False)]
        for _ in range(2):
            nxt = []
            for stem, neg in frontier:
                for suf in _SUFFIXES:
                    if stem.endswith(suf) and len(stem) - len(suf) >= 3:
                        s, n = stem[: -len(suf)], neg or suf in _NEG_SUFFIXES
                        for cand in (s, s[:-1] + _SOFTEN.get(s[-1], s[-1])):
                            if cand in self._index:
                                return self._index[cand], n
                        nxt.append((s, n))
            frontier = nxt
        return None, False

    def _exact(self, toks: list[str], used: list[bool]) -> list[_Mention]:
        out: list[_Mention] = []
        for n in range(self._max_n, 0, -1):
            for i in range(len(toks) - n + 1):
                if any(used[i:i + n]) or (n == 1 and toks[i] in _STOP | _NOT_LOOKED_UP):
                    continue
                canon, neg = self._lookup("".join(toks[i:i + n]))
                if canon:
                    used[i:i + n] = [True] * n
                    out.append(_Mention(i, i + n, canon, neg))
        return out

    def _fuzzy(self, toks: list[str], used: list[bool]) -> list[_Mention]:
        out: list[_Mention] = []
        for n in (2, 1):
            for i in range(len(toks) - n + 1):
                span = toks[i:i + n]
                if any(used[i:i + n]) or any(t in _STOP | _NOT_LOOKED_UP or t.isdigit() for t in span):
                    continue
                key = "".join(span)
                short = len(key) < _FUZZY_MIN_LEN
                hit = [] if short else difflib.get_close_matches(key, self._keys, n=1, cutoff=_FUZZY_CUTOFF)
                canon = self._index[hit[0]] if hit else self._edit_match(key) if n == 1 else None
                if canon:
                    used[i:i + n] = [True] * n
                    out.append(_Mention(i, i + n, canon, edited=not hit))
        return out

    def _edit_match(self, key: str) -> str | None:
        """Kısa/iki harf hatalı yazım için düzenleme mesafesi yedeği ('tavk' -> tavuk, 'nohud' -> nohut): ≥4 harfli
        isim benzeri sözcükte mesafe ≤1 (≥8 harfte ≤2); tek bir kanoniğe gidiyorsa eşlenir (belirsizse eşlenmez)."""
        if len(key) < 4 or key in _STOP or not _is_noun_like(key):
            return None
        hard = key[:-1] + _SOFTEN.get(key[-1], key[-1]).translate(_FOLD)  # 'nohud' -> 'nohut'
        if hard in self._index:
            return self._index[hard]
        limit = 1 if len(key) < 8 else 2
        # kısa sözcükte (< 6) yalnızca eksik harf: harf değişimi ya da yer değiştirme başka sözcük olur ('mole' ≠ jöle,
        # 'anne' ≠ nane)
        short = len(key) < 6
        found = {self._index[k] for k in self._keys
                 if len(k) >= 4 and self._index[k] not in self._equipment
                 and abs(len(k) - len(key)) <= limit and _edit_distance(key, k, limit) <= limit
                 and (not short or len(k) == len(key) + 1)}
        return found.pop() if len(found) == 1 else None

    def absent(self, text: str) -> tuple[str, list[str]] | None:
        """Yalnızca 'X yok / kalmadı / bitmiş' diyen mesajda (metinde söylenecek ad, dışlanacak kanonikler); mesaj başka
        bir şey de istiyorsa (ikame sorusu, eldeki malzeme, kategori) ya da gereçten söz ediyorsa None."""
        text = tr_lower(text)
        if not _ABSENT_RE.search(text) or _ABSENT_ASK_RE.search(text):
            return None
        q = self.parse(_ABSENT_RE.sub("yok", text))
        if not q.excluded or q.ingredients or q.removed or q.categories or set(q.excluded) & {*self._equipment, OVEN}:
            return None
        said = self.parse(_ABSENT_RE.sub(" ", text)).ingredients
        group = set(q.excluded) - set(said)  # 'süt yok' süt ürünlerini de dışlar (var olan dışlama kuralı)
        return ", ".join(said) + (" ya da aynı gruptan bir malzeme" if said and group else "" if said else "bu malzemeler"), \
            q.excluded

    def restriction(self, text: str) -> tuple[str, list[str]] | None:
        """Yalnızca süzgeç ekleyen mesajda ('acı yemiyorum', 'tuzsuz olsun', 'soğan olmasın') metinde söylenecek ad ve
        dışlananlar; soru, malzeme, tür ya da başka bir istek varsa None."""
        low = tr_lower(text)
        q = self.parse(text)
        if (not q.excluded or q.ingredients or q.removed or q.categories or set(q.free_words) - {"olsun"} or set(q.excluded) & self._equipment
                or "?" in text or _ABSENT_ASK_RE.search(low) or "malzeme" in low or "elimdeki" in low):
            return None
        label = next((name.lower() for name, items in self.exclusion_groups() if set(items) == set(q.excluded)), None)
        return label or ", ".join(q.excluded[:3]) + (" ve benzerleri" if len(q.excluded) > 3 else ""), q.excluded

    def picks(self, text: str) -> tuple[str, list[str]] | None:
        """Öneriler arasından süzerek seçtiren soru ('bunlardan sütsüz olanı hangisi?', 'fıstık alerjim var, hangisini
        yiyebilirim?'): `restriction` gibi ad ve dışlananlar. Başka bir şey de soruluyorsa None."""
        low = tr_lower(text)
        return self.restriction(_PICK_FILL_RE.sub(" ", low)) if _PICK_RE.search(low) else None

    def asks_other(self, text: str, last: ParsedQuery) -> str | None:
        """Son istek (`last`) için yeni öneri isteyen mesaj: 'other' ('başka öner', 'bunları beğenmedim') ya da 'lighter'
        ('daha hafif bir şey yok mu'). Yeni malzeme, tür, yemek adı ya da başka bir soru varsa None."""
        toks = [t for t in _TOKEN_RE.findall(tr_lower(text).translate(_FOLD)) if t not in ",.;!?"]
        q = self.parse(text)
        if set(q.ingredients) - set(last.ingredients) or set(q.categories) - set(last.categories):
            return None
        said = {fold(w)[:5] for w in f"{last.text} {last.dish_name or ''}".split() if len(w) >= 3}  # aynı yemeğin adı
        if any(t not in _OTHER_WORDS and not self._lookup(t)[0] and not self._categories([t], [False])
               and t[:5] not in said for t in toks) or q.excluded or q.removed:
            return None
        if set(toks) & _LIGHTER_WORDS and ("daha" in toks or "cok" in toks):
            return "lighter"
        return "other" if set(toks) & _OTHER_CUES else None

    def swap(self, text: str) -> Swap | None:
        """'X yerine ne kullanabilirim', 'X olmadan olur mu', 'X yok, ne koyabilirim': X istenmeyen değil, değiştirilecek
        malzemedir. Aynı mesajda alerji, istememe ya da diyet varsa onun dışladıkları kalır. İkame sorusu değilse None."""
        text = tr_lower(text)
        m = _INSTEAD_RE.search(text) or _WITHOUT_RE.search(text)
        if not (_SWAP_DO_RE.search(text, m.end()) if m else _SWAP_ASK_RE.search(text)):
            return None
        m = m or _ABSENT_RE.search(text) or _NOT_FOUND_RE.search(text)
        if m is None:
            return None
        rest = text  # yokluk bildiren sözler çıkınca geriye kalan olumsuzlama gerçek dışlamadır
        for pattern in (_ABSENT_RE, _WITHOUT_RE, _NOT_FOUND_RE):
            rest = pattern.sub(" , ", rest)
        names: list[str] = []
        for clause in reversed(re.split(r"[,.;!?]", _ABSENT_RE.sub(" ", _NOT_FOUND_RE.sub(" ", text[: m.start()])))):
            parts = re.split(r"\s+(?:ve|veya|ya da)\s+", clause.strip())
            for part in reversed(parts):  # 'süt ve yumurta yerine': bağlı malzemeler; 'menemende biber': sonuncusu
                q = self.parse(part)
                tails = (" ".join(part.split()[-n:]) for n in (3, 2, 1))  # 'vegan menemen için yumurta': diyet sözcüğü ayrılır
                found = q.ingredients[-1:] or next((t for t in (self.parse(x).ingredients[-1:] for x in tails) if t), q.excluded)
                names = found + names
                if not found or len(part.split()) > 2:
                    break
            if names:
                break
        if not names or set(names) & self._equipment:
            return None
        excluded = self.parse(rest).excluded
        if not excluded and (_HEALTH_RE.search(rest) or self._bare_refusal(rest)):
            excluded = [c for n in names for c in self.parse(f"{n} istemiyorum").excluded]
        return Swap(names, excluded)

    def _bare_refusal(self, text: str) -> bool:
        """Malzemesi yanında yazılmamış olumsuzlama ('yumurtam yok, sevmiyorum da')."""
        toks = [t.translate(_FOLD) for t in _TOKEN_RE.findall(text)]
        return any(i + 1 == j for i, j in self._scopes(toks))

    def relax(self, q: ParsedQuery) -> ParsedQuery | None:
        """Sonuçsuz soru için ana malzemeyle yeniden arama sorgusu ('tavada balık' -> balık türleri): yöntem sözcükleri
        ve gereçler atılır, olumsuzlanmamış grup sözcüğü ('balık', 'et') kanoniklerine açılır, yemek adı bırakılır.
        Yöntem ya da grup sözcüğü yoksa, ya da geriye malzeme kalmıyorsa None (veride olmayan yemek reddi korunur)."""
        words = [fold(w) for w in q.keywords]
        method = [w for w in words if w.startswith(_METHOD_PREFIXES)]
        group = [c for w in words for ws, cats in _GROUP_EXCLUDES.items() if w in ws or
                 any(len(x) > 2 and w.startswith(x) for x in ws) for c in self._expand(cats)]
        group += self.parse(q.dish_name).ingredients if q.dish_name else []  # 'makarna sosu' -> makarna
        ingredients = list(dict.fromkeys([c for c in q.ingredients if c not in self._equipment] + group))
        ingredients = [c for c in ingredients if c not in q.excluded]
        if not (method or group) or not ingredients:
            return None
        return replace(q, ingredients=ingredients, dish_name=None, free_words=[],
                       keywords=[k for k, w in zip(q.keywords, words) if w not in method])

    def _scope_start(self, toks: list[str], j: int) -> int:
        """`j`deki olumsuzlama işaretinin kapsamından önceki indeks: cümle başı, noktalama ya da olumlu işaret. Yiyememe
        bildiriminde virgülle sayılan malzemeler de kapsama girer ('süt, yumurta ve fıstık alerjim var')."""
        def back(k: int) -> int:
            """k'den geriye, noktalama ya da olumlu bildirim sözcüğüne kadar gider; durduğu konumu döner."""
            while k >= 0 and toks[k] not in ",.;!?" and toks[k] not in _POS_MARKERS:
                k -= 1
            return k

        i = back(j - 1)
        if not (toks[j] in _LIST_CUES or toks[j].startswith(_HEALTH_CUES)):
            return i
        listed = bool(_CONJUNCTIONS & set(toks[i + 1:j]))
        while i > 0 and toks[i] == ",":
            p = back(i - 1)
            words = toks[p + 1:i]
            known = self._lookup("".join(words))[0] or any(w.startswith(g) for w in words[:1] for ws in _NEG_GROUPS for g in ws if len(g) > 2) \
                or any(words[0] == a and words[1].startswith(b) for a, b in _PHRASE_EXCLUDES if len(words) == 2)
            if (p >= 0 and toks[p] in _POS_MARKERS) or not (known or (listed and len(words) == 1 and _is_noun_like(words[0]))):
                break
            i = p
        return i

    def _scopes(self, toks: list[str]) -> list[tuple[int, int]]:
        """Olumsuzlama kapsamları (başlangıçtan önceki indeks, işaret sözcüğü indeksi)."""
        out = []
        for j, t in enumerate(toks):
            if _is_neg_cue(toks, j):
                out.append((self._scope_start(toks, j), j))
        return out

    def _negated(self, toks: list[str], mentions: list[_Mention], cues: set[str] = _NEG_CUES,
                 suffix: bool = True) -> set[int]:
        """İşaret sözcüğünden (varsayılan: olumsuzlama) geriye, cümle/olumlu işaretine kadar olan sözlerin id'leri;
        `suffix` ise '-sız' ekli sözler de eklenir."""
        out: set[int] = set()
        for j, t in enumerate(toks):
            if not (t in cues or (cues is _NEG_CUES and _is_neg_cue(toks, j))):
                continue
            i = self._scope_start(toks, j)
            out |= {id(m) for m in mentions if i < m.start < j}
        if suffix:
            out |= {id(m) for m in mentions if m.negated_suffix}
        return out


def is_category_word(word: str) -> bool:
    """Sözcük (ekiyle) bir kategori sözcüğü mü: 'çorba', 'tatlısı', 'kahvaltılık'."""
    return bool(QueryParser._categories([fold(word)], [False]))


def is_stop(word: str) -> bool:
    """Sözcük (ekli biçimiyle) durak sözcük mü."""
    return _is_stop(fold(word))


def is_noun_like(word: str) -> bool:
    """Sözcük çekimli fiil ya da zamir değil mi."""
    return _is_noun_like(fold(word))


def _is_stop(t: str) -> bool:
    """Durak sözcük ya da ekli biçimi ('fikirlerin' -> fikir, 'misafirlerim' -> misafir); en çok üç ek atılır, kök
    en az 3 harf (iki harfli durak kökleri 'ne', 'az' başka sözcükleri yutmasın)."""
    frontier = {t}
    for _ in range(3):
        if any(w in _STOP and (w == t or len(w) >= 3) for w in frontier):
            return True
        frontier = {w[: -len(s)] for w in frontier for s in _STOP_SUFFIXES if w.endswith(s) and len(w) - len(s) >= 3}
    return any(w in _STOP and len(w) >= 3 for w in frontier)


def _is_neg_cue(toks: list[str], j: int) -> bool:
    """Olumsuzlama işareti mi: listedeki sözcük ya da ekleme/kullanma/yeme fiilinin '-madan/-meden' zarf-fiili
    ('koymadan', 'eklemeden', 'yemeden'); pişirme yöntemi fiili ('kızartmadan', 'haşlamadan') malzemeyi dışlamaz;
    ardından 'önce' geliyorsa zaman bildirir ('pişirmeden önce'), olumsuzlama değildir."""
    t = toks[j]
    if t in _NEG_CUES or t.startswith(_HEALTH_CUES):
        return True
    return (t.endswith(("madan", "meden")) and t.startswith(_ADD_VERBS) and len(t) > 6
            and (j + 1 >= len(toks) or toks[j + 1] != "once"))


def _colloquial(t: str) -> str:
    """Konuşma dili yazımı -> standart: sözlük ('war' -> 'var'), ünlem ('yaa' -> 'ya'), '-yom' -> '-yorum'."""
    f = t.translate(_FOLD)
    if f in _COLLOQUIAL:
        return _COLLOQUIAL[f]
    if _INTERJECTION_RE.match(f):
        return "ya"
    return t[:-3] + "yorum" if f.endswith("yom") and len(f) > 5 else t  # 'bilmiyom', 'yapıyom'


def edit_distance(a: str, b: str, limit: int) -> int:
    """Bitişik harf yer değiştirmeli düzenleme mesafesi (`limit`i aşınca limit + 1)."""
    return _edit_distance(a, b, limit)


def _edit_distance(a: str, b: str, limit: int) -> int:
    """Bitişik harf yer değiştirmeli (OSA) düzenleme mesafesi; `limit`i aşınca erken çıkar (limit + 1 döner)."""
    prev2, prev = None, list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i] + [0] * len(b)
        for j, cb in enumerate(b, 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb))
            if prev2 is not None and i > 1 and j > 1 and ca == b[j - 2] and a[i - 2] == cb:
                cur[j] = min(cur[j], prev2[j - 2] + 1)
        if min(cur) > limit:
            return limit + 1
        prev2, prev = prev, cur
    return prev[-1]


def _is_noun_like(t: str) -> bool:
    """Çekimli fiil ('konuyor', 'yapabilir') ya da sıra/zamir ('sonuncusunun') olmayan sözcük (katlanmış)."""
    return not (t.startswith(_NON_NOUN_PREFIXES)
                or any(t.endswith(s) and len(t) - len(s) >= 2 for s in _VERB_SUFFIXES))


def _is_suffix(rest: str) -> bool:
    """Kategori sözcüğünden sonra kalan kısım bilinen bir ek (zinciri) mi: 'corbasi' -> 'si'."""
    return rest == "" or any(rest == s or (rest.startswith(s) and rest[len(s):] in _SUFFIXES) for s in _SUFFIXES)
