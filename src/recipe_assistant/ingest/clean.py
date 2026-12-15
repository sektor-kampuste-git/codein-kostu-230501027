"""Ham `Materials` listesinin temizlenmesi: literal_eval, NFC, alt başlıklar, yapışık listeler, bitişik birimler."""
from __future__ import annotations

import ast
import re
import unicodedata
from collections import Counter

from recipe_assistant.ingest.ingredients import fix_glued_unit, parse_line
from recipe_assistant.schema import IngredientLine

__all__ = ["normalize_text", "parse_materials", "is_header", "fix_glued_unit", "split_glued",
           "clean_materials", "build_ingredients"]

HEADER_RE = re.compile(r"(?::|[İi]çin\s*[:;]?)\s*$")
# Yapışık liste sınırları: "İçin:1", "su1", ")1", "TuzKarabiber"
GLUE_SPLIT_RE = re.compile(r"(?<=:)(?=\S)|(?<=[İi]çin;)|(?<=[^\W\d_)]|\))(?=\d)|(?<=[a-zçğıöşü])(?=[A-ZÇĞİÖŞÜ])")


def normalize_text(s: str) -> str:
    """Metni NFC'ye çevirir ve ardışık boşlukları teke indirir."""
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", s)).strip()


def parse_materials(s: object) -> list[str] | None:
    """Ham `Materials` hücresini (Python liste metni) satır listesine çevirir; geçersizse None döner."""
    if not isinstance(s, str):
        return None
    try:
        v = ast.literal_eval(s)
    except (ValueError, SyntaxError):
        return None
    return [str(x) for x in v] if isinstance(v, list) else None


def is_header(s: str) -> bool:
    """Satırın bir alt başlık ('Şerbeti İçin:', 'Üzeri için;') olup olmadığını söyler."""
    return bool(HEADER_RE.search(s.strip()))


def split_glued(s: str) -> list[str]:
    """Yapışık yazılmış liste öğelerini ('İçin:1', 'su1', 'TuzKarabiber') parçalarına ayırır."""
    return [p.strip() for p in GLUE_SPLIT_RE.split(s) if p.strip()]


def clean_materials(raw: list[str]) -> tuple[list[str], dict]:
    """Temizlenmiş satırlar + sayaçlar. Yapışık bir öğeden sonra tekrar edilen öğeler atılır."""
    out: list[str] = []
    stats = {"unit_fixed": 0, "glued_split": 0}
    covered: Counter = Counter()  # son yapışık öğenin parçaları
    for item in raw:
        pieces = []
        for p in split_glued(normalize_text(item)):
            p, fixed = fix_glued_unit(p)
            stats["unit_fixed"] += fixed
            pieces.append(p)
        if covered and pieces and not Counter(pieces) - covered:
            if len(pieces) == 1:  # iç içe özet atlanır; tekil öğeleri ardından gelip tüketir
                covered -= Counter(pieces)
            continue
        covered = Counter(pieces) if len(pieces) > 1 else Counter()
        stats["glued_split"] += len(pieces) > 1
        out += pieces
    return out, stats


def build_ingredients(items: list[str]) -> list[IngredientLine]:
    """Temiz satırları IngredientLine listesine çevirir; alt başlık sonraki satırların grubu olur."""
    group = None
    lines = []
    for it in items:
        if is_header(it):
            group = it.rstrip(" :") or None
        else:
            lines.append(parse_line(it, group=group))
    return lines
