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
from dataclasses import dataclass, field

from recipe_assistant.ingest.canonical import Dictionary
from recipe_assistant.ingest.ingredients import tr_lower

_FOLD = str.maketrans("çğıöşüâîû", "cgiosuaiu")

# Katlanmış (Türkçe karaktersiz) ekler; uzundan kısaya denenir.
_SUFFIXES = sorted("""
larim lerim lari leri lar ler siz suz li lu yla yle la le im um m yi yu si su ni nu i u da de ta te dan den tan ten
na ne ya ye a e
""".split(), key=len, reverse=True)
# Çekimli fiil ekleri (katlanmış): bilinmeyen sözcük ret sinyali yalnızca isim benzeri sözcüklere bakar.
_VERB_SUFFIXES = tuple("""
yor yoruz yorum yorsun yorlar mak mek abilir ebilir abiliriz ebiliriz acak ecek acagim ecegim mis mus dik duk
tik tuk dim dum tim tum sam sem sak sek alim elim malim melim mali meli iniz yiniz
miyim misin miyiz misiniz muyum musun muyuz musunuz
""".split())
_NON_NOUN_PREFIXES = ("sonunc", "ilkin", "ikinci", "ucuncu", "birinci", "bunun", "bunla", "onun", "onla")
_NEG_SUFFIXES = {"siz", "suz"}
_SOFTEN = {"b": "p", "c": "ç", "d": "t", "g": "k"}  # nohudu -> nohut, sucuğu -> sucuk (katlanmış)

# katlanmış sözcük kökü -> DB kategorisi
_CATEGORY_WORDS = {
    "corba": "Çorba", "tatli": "Tatlı", "kahvalti": "Kahvaltı", "kahvaltilik": "Kahvaltı", "salata": "Salata",
    "kek": "Kek-Pasta-Kurabiye", "kurabiye": "Kek-Pasta-Kurabiye", "pasta": "Kek-Pasta-Kurabiye",
    "firinda": "Fırında-Yapılan", "sebze": "Sebze", "yoresel": "Yöresel", "etli": "Et", "zayiflama": "Zayıflama",
    "diyet": "Zayıflama", "recel": "Reçel", "kofte": "Köfte", "borek": "Hamur-İşi", "pogaca": "Hamur-İşi",
}
_CATEGORY_BIGRAMS = {("ana", "yemek"): "Ana-Yemek", ("hamur", "isi"): "Hamur-İşi"}
KNOWN_CATEGORIES = frozenset(_CATEGORY_WORDS.values()) | frozenset(_CATEGORY_BIGRAMS.values()) | {"Kahvaltı"}

_NEG_CUES = {"olmasin", "haric", "sevmiyorum", "istemiyorum", "yok", "olmadan", "kullanmadan", "koyma", "katma",
             "yemiyorum", "yemem", "yemeyiz", "sevmem", "istemem", "kullanmayalim", "koymayalim"}
# Olumsuzlanan grup sözcükleri -> sözlük kategorileri: 'et yemiyorum' vejetaryen (Ahmet kararı, 2026-12-08)
_GROUP_EXCLUDES = {("et",): ("et", "tavuk", "balık", "deniz ürünü", "şarküteri"),
                   ("balik", "balig"): ("balık", "deniz ürünü")}  # anahtar: sözcük ya da (2+ harf) önekleri
_REMOVE_CUES = {"cikar", "cikart", "kaldir", "bitti"}  # çok turda listeden çıkarma: 'domatesi çıkar'
_POS_MARKERS = {"var", "varken", "elimde", "evde", "ama", "ancak", "fakat"}
_STOP = set("""
ve ile ya da veya var yok tuzlu bir ne neler nasil icin gibi mi mu misin musun miyim sadece evde elimde baska sey
tarif tarifi tarifini yemek yemegi yapabilir yapabilirim yapilir yapim yapsam yapayim pisirebilirim pisireyim
oner onerir onerisi olur fikir verir istiyorum lazim kolay hafif aksam aksama bugun cok az biraz tane adet farkli
tamam selam yaparim yapacagim yapacagiz ama ancak fakat onerirsin onerirmisin onerebilir
guzel guzelce lezzetli harika nefis
bana bize sana onu bunu bunlar bunlardan peki icinde icindeki vardi tekrar soyler hangi kac kadar ayni yesek
elimdekilerle elimdekiler yerine yapmak icine icin peki miyiz misiniz musunuz muyuz ekle ekleyin ekledim
""".split())
# Sık konuşma dili yazımları (katlanmış) -> standart yazım; LLM'siz hatta 'war' gibi sözcüklerin bilinmeyen sözcük
# reddini tetiklememesi için. Yalnızca malzeme/yemek adı olmayan işlev sözcükleri.
_COLLOQUIAL = {"war": "var", "vaar": "var", "bi": "bir", "bisey": "sey", "biseyler": "sey", "bisi": "sey",
               "bisiler": "sey", "napsam": "yapsam", "napim": "yapim", "napayim": "yapayim", "naparim": "yaparim",
               "yapcam": "yapacagim", "yapcaz": "yapacagiz", "nolur": "olur", "tmm": "tamam", "slm": "selam"}
_NUMBER_WORDS = {"iki": 2, "uc": 3, "dort": 4, "bes": 5, "alti": 6, "yedi": 7, "sekiz": 8, "dokuz": 9, "on": 10}
_TOKEN_RE = re.compile(r"[a-zçğıöşüâîû0-9]+|[,.;!?]")
_FUZZY_CUTOFF = 0.85
_FUZZY_MIN_LEN = 5


# Yabancı yazımın Türkçe okunuşa yaklaştırılması (katlanmış metinde): 'souffle' -> 'sufle', 'spaghetti' -> 'spagetti'.
_TURKIFY = (("sh", "s"), ("ch", "c"), ("ph", "f"), ("gh", "g"), ("ou", "u"), ("oo", "u"), ("ee", "i"), ("ff", "f"),
            ("w", "v"), ("x", "ks"), ("q", "k"))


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
    dish_name: str | None = None  # soru belirli bir yemeği soruyorsa normalize adı (LLM analizinden)


@dataclass
class _Mention:
    start: int
    end: int  # dahil değil
    canonical: str
    negated_suffix: bool = False


class QueryParser:
    """Sözlük tabanlı soru ayrıştırıcı. Sözlük dışarıdan verilir (bağımlılık enjeksiyonu)."""

    def __init__(self, dictionary: Dictionary) -> None:
        self._index: dict[str, str] = {}
        for key, canon in dictionary.lookup.items():
            self._index.setdefault(fold(key), canon)
        self._keys = list(self._index)
        self._max_n = max(len(k.split()) for k in dictionary.lookup)
        self._by_category: dict[str, list[str]] = {}
        for canon, cat in dictionary.category.items():
            self._by_category.setdefault(cat, []).append(canon)

    def parse(self, text: str) -> ParsedQuery:
        """Soruyu ayrıştırır; malzemeler soru içindeki sıralarıyla, yinelenmeden döner."""
        raw = _TOKEN_RE.findall(tr_lower(text).replace("'", "").replace("’", ""))
        raw = [_COLLOQUIAL.get(t.translate(_FOLD), t) for t in raw]
        toks = [t.translate(_FOLD) for t in raw]
        used = [t in ",.;!?" for t in toks]
        q = ParsedQuery(text=text)
        q.count = self._count(toks)
        q.categories = self._categories(toks, used)
        cat_used = list(used)
        mentions = self._exact(toks, used) + self._fuzzy(toks, used)
        starts = {m.start for m in mentions}
        # '-sız' ekli söz ardından malzeme geliyorsa sıfattır ('tuzsuz tereyağı'): ne malzeme ne hariç tutma
        mentions = sorted((m for m in mentions if not (m.negated_suffix and m.end in starts)), key=lambda m: m.start)
        excluded = self._negated(toks, mentions)
        removed = self._negated(toks, mentions, _REMOVE_CUES, suffix=False)
        for m in mentions:
            target = q.removed if id(m) in removed else q.excluded if id(m) in excluded else q.ingredients
            if m.canonical not in target:
                target.append(m.canonical)
        for i, j in self._scopes(toks):  # 'et yemiyorum', 'balık yemek istemiyorum' -> kategori düzeyinde hariç
            for t in toks[i + 1:j]:
                for words, cats in _GROUP_EXCLUDES.items():
                    if t in words or any(len(w) > 2 and t.startswith(w) for w in words):
                        q.excluded += [c for cat in cats for c in self._by_category.get(cat, ())
                                       if c not in q.excluded]
        q.ingredients = [c for c in q.ingredients if c not in q.excluded]
        drop = {i for m in mentions if id(m) in excluded for i in range(m.start, m.end)}
        content = [i for i, t in enumerate(toks) if i not in drop and t not in _STOP
                   and t not in _NEG_CUES and t not in _REMOVE_CUES and t not in _NUMBER_WORDS and t.isalpha()]
        q.keywords = [raw[i] for i in content]
        known = {i for m in mentions for i in range(m.start, m.end)} | {i for i, u in enumerate(cat_used) if u}
        q.free_words = [raw[i] for i in content if i not in known and _is_noun_like(toks[i])]
        return q

    # --- adımlar ---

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
        for i, t in enumerate(toks):
            cat = _CATEGORY_BIGRAMS.get((t, toks[i + 1] if i + 1 < len(toks) else ""))
            span = 2
            if cat is None:
                cat = next((c for w, c in _CATEGORY_WORDS.items() if t == w or (t.startswith(w) and _is_suffix(t[len(w):]))), None)
                span = 1
            if cat:
                used[i:i + span] = [True] * span
                if cat not in cats:
                    cats.append(cat)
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
                if any(used[i:i + n]) or (n == 1 and toks[i] in _STOP):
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
                if any(used[i:i + n]) or any(t in _STOP or t.isdigit() for t in span):
                    continue
                key = "".join(span)
                if len(key) < _FUZZY_MIN_LEN:
                    continue
                hit = difflib.get_close_matches(key, self._keys, n=1, cutoff=_FUZZY_CUTOFF)
                if hit:
                    used[i:i + n] = [True] * n
                    out.append(_Mention(i, i + n, self._index[hit[0]]))
        return out

    @staticmethod
    def _scopes(toks: list[str]) -> list[tuple[int, int]]:
        """Olumsuzlama kapsamları (başlangıçtan önceki indeks, işaret sözcüğü indeksi)."""
        out = []
        for j, t in enumerate(toks):
            if t in _NEG_CUES:
                i = j - 1
                while i >= 0 and toks[i] not in ",.;!?" and toks[i] not in _POS_MARKERS:
                    i -= 1
                out.append((i, j))
        return out

    @staticmethod
    def _negated(toks: list[str], mentions: list[_Mention], cues: set[str] = _NEG_CUES,
                 suffix: bool = True) -> set[int]:
        """İşaret sözcüğünden (varsayılan: olumsuzlama) geriye, cümle/olumlu işaretine kadar olan sözlerin id'leri;
        `suffix` ise '-sız' ekli sözler de eklenir."""
        out: set[int] = set()
        for j, t in enumerate(toks):
            if t not in cues:
                continue
            i = j - 1
            while i >= 0 and toks[i] not in ",.;!?" and toks[i] not in _POS_MARKERS:
                i -= 1
            out |= {id(m) for m in mentions if i < m.start < j}
        if suffix:
            out |= {id(m) for m in mentions if m.negated_suffix}
        return out


def _is_noun_like(t: str) -> bool:
    """Çekimli fiil ('konuyor', 'yapabilir') ya da sıra/zamir ('sonuncusunun') olmayan sözcük (katlanmış)."""
    return not (t.startswith(_NON_NOUN_PREFIXES)
                or any(t.endswith(s) and len(t) - len(s) >= 2 for s in _VERB_SUFFIXES))


def _is_suffix(rest: str) -> bool:
    """Kategori sözcüğünden sonra kalan kısım bilinen bir ek (zinciri) mi: 'corbasi' -> 'si'."""
    return rest == "" or any(rest == s or (rest.startswith(s) and rest[len(s):] in _SUFFIXES) for s in _SUFFIXES)
