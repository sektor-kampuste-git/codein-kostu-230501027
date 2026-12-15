"""Kural tabanlı (regex) malzeme satırı ayrıştırıcı. LLM kullanılmaz."""
from __future__ import annotations

import re

from recipe_assistant.schema import IngredientLine

# Yazılış biçimi -> normalize birim
UNIT_MAP = {
    "su bardağı": "su bardağı", "bardak": "su bardağı",
    "çay bardağı": "çay bardağı",
    "yemek kaşığı": "yemek kaşığı", "tatlı kaşığı": "tatlı kaşığı",
    "çay kaşığı": "çay kaşığı", "kahve kaşığı": "kahve kaşığı",
    "kahve fincanı": "kahve fincanı", "fincan": "kahve fincanı",
    "gr": "gr", "gram": "gr", "g": "gr",
    "kg": "kg", "kilo": "kg", "kilogram": "kg",
    "ml": "ml", "lt": "lt", "litre": "lt", "l": "lt",
    "adet": "adet", "tane": "adet",
    "paket": "paket", "diş": "diş", "demet": "demet", "dilim": "dilim",
    "tutam": "tutam", "çimdik": "tutam", "avuç": "avuç", "kase": "kase",
    "kutu": "kutu", "kavanoz": "kavanoz", "şişe": "şişe", "sap": "sap",
    "yaprak": "yaprak", "dal": "dal", "bağ": "demet", "kangal": "kangal",
    "parça": "parça", "baş": "baş", "damla": "damla", "kepçe": "kepçe", "kaşık": "yemek kaşığı",
}
_UNITS = "|".join(sorted(map(re.escape, UNIT_MAP), key=len, reverse=True))
_WORDS = {"yarım": 0.5, "çeyrek": 0.25, "bir": 1, "iki": 2, "üç": 3, "dört": 4, "beş": 5,
          "altı": 6, "yedi": 7, "sekiz": 8, "dokuz": 9, "on": 10}
_NUM = r"(?:\d+\s+\d+/\d+|\d+(?:[.,]\d+)?(?:/\d+)?(?:\s+buçuk)?|(?:" + "|".join(_WORDS) + r")(?:\s+buçuk)?)"
# "orta" tek başına boy değildir ("orta dövülmüş ceviz"); yalnızca "orta boy"/"orta büyüklükte".
_SIZE = r"(?:(?:büyük|küçük)(?:\s+boy)?|orta\s+(?:boy|büyüklükte)|iri)"
_MOD = r"(?:tepeleme|silme|dolusu|kadar)"

QTY_RE = re.compile(
    rf"^(?P<q1>{_NUM})(?:\s*(?:-|–|ila|veya)\s*(?P<q2>{_NUM}))?"
    rf"(?:\s+(?P<size>{_SIZE}))?"
    rf"(?:\s+(?P<unit>{_UNITS}))?(?![\wçğıöşü])"
    rf"(?:\s+(?P<mod>{_MOD}))?(?:\s+(?P<size2>{_SIZE}(?:\s+boy)?))?(?:\s+(?P<mod2>{_MOD}))?\s*",
    re.I,
)
OPTIONAL_RE = re.compile(r"\(?\s*(?:isteğe|arzuya|tercihe)\s+(?:göre|bağlı)\s*\)?|\(?\s*opsiyonel\s*\)?", re.I)
VAGUE_RE = re.compile(r"^(az miktar|bir miktar|biraz|yeteri kadar|alabildiği kadar|göz kararı)\s+", re.I)
PURPOSE_RE = re.compile(r"^(.+?\s+için)\s+(.+)$", re.I)
PAREN_RE = re.compile(r"\(([^)]*)\)")
# "1 su bardağından 1 parmak az süt", "Yarım demetten biraz fazla dereotu" -> miktar ≈ X birim
APPROX_RE = re.compile(
    rf"^(?:(?P<q>{_NUM})\s+)?(?P<unit>{_UNITS})n?(?:dan|den|tan|ten)\s+"
    r"(?:(?:\d+|bir|iki|üç)\s+parmak|biraz)\s+(?:az|fazla|eksik)\s+",
    re.I,
)


# Birim adı bitişik yazılmış: "1 tatlı kaşığıdomates". "bardağından" gibi ekli halleri ayırma.
GLUED_UNIT_RE = re.compile(r"^(\S+\s+(?:\S+\s+)?(?:\S+\s+)?(?:kaşığı|bardağı|fincanı))(?!n|\s|$)(?=\w)")


def fix_glued_unit(text: str) -> tuple[str, bool]:
    """Birime bitişik yazılmış adı ayırır ('1 tatlı kaşığıdomates'); (yeni metin, değişti mi) döner."""
    new = GLUED_UNIT_RE.sub(r"\1 ", text, count=1)
    return new, new != text


def tr_lower(s: str) -> str:
    """Türkçe kurallarıyla küçük harfe çevirir (I→ı, İ→i)."""
    return s.replace("I", "ı").replace("İ", "i").lower()


def _num(s: str) -> float:
    s = tr_lower(s.strip())
    half = 0.5 if s.endswith("buçuk") else 0.0
    s = s.removesuffix("buçuk").strip()
    words = {k.replace("ı", "i"): v for k, v in _WORDS.items()}  # re.I eşleştirmesi i/ı ayırmıyor
    if s.replace("ı", "i") in words:
        return words[s.replace("ı", "i")] + half
    if " " in s:  # "1 1/2"
        whole, frac = s.split()
        return float(whole) + _num(frac)
    if "/" in s:
        a, b = s.split("/")
        return float(a.replace(",", ".")) / float(b) + half
    return float(s.replace(",", ".")) + half


def _unit(s: str) -> str:
    key = tr_lower(s)
    return UNIT_MAP.get(key) or {k.replace("ı", "i"): v for k, v in UNIT_MAP.items()}[key.replace("ı", "i")]


def parse_line(raw: str, group: str | None = None) -> IngredientLine:
    """Malzeme satırını miktar, birim, ad, not ve isteğe bağlılık alanlarına ayırır.

    Yaklaşık ifadeler ('1 su bardağından 1 parmak az') nominal miktarla ayrıştırılır ve nota
    'yaklaşık' yazılır. Ayrıştırılamayan satırda yalnızca `raw` (ve `group`) dolu döner.
    """
    text = fix_glued_unit(raw.strip())[0]
    notes: list[str] = []

    optional = bool(OPTIONAL_RE.search(text))
    text = OPTIONAL_RE.sub(" ", text).strip(" ,")
    notes += [n.strip() for n in PAREN_RE.findall(text) if n.strip()]
    text = re.sub(r"\s+", " ", PAREN_RE.sub(" ", text)).strip(" ,")

    if m := APPROX_RE.match(text):
        notes.append("yaklaşık")
        text = f"{m.group('q') or '1'} {m.group('unit')} {text[m.end():]}"

    if m := VAGUE_RE.match(text):
        notes.insert(0, tr_lower(m.group(1)))
        text = text[m.end():]

    qmin = qmax = unit = None
    m = QTY_RE.match(text)
    # "Bir"/"on" gibi sözcükler ancak ardından birim ya da boşluk+ad geliyorsa miktardır
    if m and (m.group("unit") or m.group("q1")[0].isdigit() or tr_lower(m.group("q1")).replace("ı", "i") in ("yarim", "çeyrek")
              or m.group("q2")):
        qmin = _num(m.group("q1"))
        qmax = _num(m.group("q2")) if m.group("q2") else qmin
        unit = _unit(m.group("unit")) if m.group("unit") else None
        mods = [m.group(k) for k in ("size", "mod", "size2", "mod2") if m.group(k)]
        notes[:0] = [tr_lower(x) for x in mods if tr_lower(x) != "kadar"]
        text = text[m.end():]
        if "," in text:
            text, tail = (p.strip() for p in text.split(",", 1))
            notes.append(tail)
    elif m := PURPOSE_RE.match(text):
        notes.insert(0, m.group(1))
        text = m.group(2)

    name = tr_lower(text.strip(" ,.")) or None
    if name is None or re.search(r"\d", name):
        # ayrıştırılamadı: yalnızca raw korunur
        return IngredientLine(raw=raw, group=group, optional=optional)
    return IngredientLine(raw=raw, group=group, quantity_min=qmin, quantity_max=qmax, unit=unit,
                          name=name, note="; ".join(notes) or None, optional=optional)
