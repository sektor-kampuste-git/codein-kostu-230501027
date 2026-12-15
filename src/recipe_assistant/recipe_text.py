"""Yapılış metninden adımlar ve pişirme bilgisi (derece, süre). Yalnızca kaynak metin işlenir; LLM kullanılmaz."""
from __future__ import annotations

import re
from dataclasses import dataclass

# Cümle sonu: harften (ya da kapanan parantezden) sonra gelen . ! ? ve ardından büyük harf/rakam. Veride cümleler
# çoğu zaman boşluksuz yapışık ('karıştırın.Daha sonra'). '2.5' (rakamdan sonra nokta) ve 'dk. kadar' bölünmez.
SENTENCE_END = re.compile(r"(?<=[a-zçğıöşüâîû)][.!?])\s*(?=[A-ZÇĞİÖŞÜ0-9])")

_NUM = r"(?:\d+(?:[.,]\d+)?(?:\s*[-–]\s*\d+(?:[.,]\d+)?)?|[Yy]arım|[Bb]ir|[İi]ki|[Üü]ç|[Dd]ört|[Bb]eş|[Oo]n|[Yy]irmi|[Oo]tuz|[Kk]ırk)"
TEMPERATURE = re.compile(r"\b\d{2,3}(?:\s*[-–]\s*\d{2,3})?\s*(?:°\s*C|°|º\s*C?|derece\w*)")
DURATION = re.compile(rf"\b{_NUM}\s*(?:dakika\w*|dk\b\.?|saat\w*|saniye\w*|sn\b)")


@dataclass(frozen=True)
class CookingDetail:
    """Kaynak metinde geçen bir derece ya da süre ifadesi ve geçtiği adım (1'den başlar)."""

    text: str
    kind: str  # 'sicaklik' | 'sure'
    step: int


def split_steps(text: str) -> list[str]:
    """Yapılış metnini cümle sonlarından adımlara böler; bölünemiyorsa tek paragraf döner."""
    return [s.strip() for s in SENTENCE_END.split(text.strip()) if s.strip()]


def cooking_details(steps: list[str]) -> list[CookingDetail]:
    """Adımlardaki derece ve süre ifadeleri, metindeki sırasıyla (aynı adımda önce geçen önce)."""
    out: list[CookingDetail] = []
    for i, step in enumerate(steps, start=1):
        found = [(m.start(), m.group().rstrip(" ."), "sicaklik") for m in TEMPERATURE.finditer(step)]
        found += [(m.start(), m.group().rstrip(" ."), "sure") for m in DURATION.finditer(step)]
        out += [CookingDetail(text, kind, i) for _, text, kind in sorted(found)]
    return out
