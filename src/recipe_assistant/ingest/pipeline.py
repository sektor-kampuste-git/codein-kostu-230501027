r"""Ham CSV -> data/processed/recipes.jsonl + reports/cleaning_report.md

Kullanım:  .venv\Scripts\python.exe -m recipe_assistant.ingest.pipeline   (PYTHONPATH=src)
"""
from __future__ import annotations

import hashlib
import re
import sys
from collections import Counter

import pandas as pd

from recipe_assistant.config import PROCESSED_JSONL, RAW_CSV, REPORTS_DIR
from recipe_assistant.ingest.clean import (build_ingredients, clean_materials, is_header, normalize_text,
                                           parse_materials)
from recipe_assistant.ingest.ingredients import tr_lower
from recipe_assistant.schema import Recipe

RAW = RAW_CSV
OUT = PROCESSED_JSONL
REPORT = REPORTS_DIR / "cleaning_report.md"
_TR = str.maketrans("çğıöşüâîû", "cgiosuaiu")


def slugify(s: str) -> str:
    """Türkçe başlığı URL/ID'ye uygun ASCII kısa ada çevirir."""
    return re.sub(r"[^a-z0-9]+", "-", tr_lower(s).translate(_TR)).strip("-")


def build_recipes(df: pd.DataFrame) -> tuple[list[Recipe], dict]:
    """Ham DataFrame'i tekilleştirip Recipe listesine çevirir; (tarifler, istatistikler) döner."""
    groups: dict[tuple, list[str]] = {}  # (title, materials, steps) -> kategoriler
    for t, m, st, c in zip(df["Title"], df["Materials"], df["How-to-do"], df["Category"]):
        key = tuple(normalize_text(str(v)) for v in (t, m, st))
        cats = groups.setdefault(key, [])
        cat = normalize_text(str(c))
        if cat not in cats:
            cats.append(cat)

    recipes, unparsed_lists = [], []
    stats = Counter(input_rows=len(df))
    for (title, materials, steps), cats in groups.items():
        raw_items = parse_materials(materials)
        if raw_items is None:
            unparsed_lists.append(title)
            raw_items = []
        glued_first = bool(raw_items) and len(raw_items[0]) > 120
        items, s = clean_materials(raw_items)
        stats["unit_fixed"] += s["unit_fixed"]
        stats["glued_items_split"] += s["glued_split"]
        if glued_first:
            stats["glued_list_split" if s["glued_split"] else "glued_list_unsplit"] += 1
        stats["with_subheaders"] += any(is_header(i) for i in items)
        h = hashlib.sha256("\n".join((title, materials, steps)).encode("utf-8")).hexdigest()
        recipes.append(Recipe(recipe_id=f"{slugify(title)}-{h[:8]}", title=title, categories=cats,
                              ingredients=build_ingredients(items), steps_text=steps, content_hash=h))

    by_title = Counter(tr_lower(r.title) for r in recipes)
    first_title = {}
    for r in recipes:
        first_title.setdefault(tr_lower(r.title), r.title)
    stats = dict(stats)
    stats["merged_duplicates"] = len(df) - len(recipes)
    stats["near_duplicates"] = [(first_title[t], n) for t, n in by_title.most_common() if n > 1]
    stats["unparsed_lists"] = unparsed_lists
    assert len({r.recipe_id for r in recipes}) == len(recipes), "recipe_id çakışması"
    return recipes, stats


def _pct(a: int, b: int) -> str:
    return f"%{100 * a / max(b, 1):.1f}"


def write_report(recipes: list[Recipe], stats: dict) -> str:
    """Temizleme istatistiklerinden Markdown rapor metni üretir."""
    lines = [l for r in recipes for l in r.ingredients]
    n = len(lines)
    L = ["# Temizleme raporu — mertbozkurt/turkish-recipe\n",
         "Betik: `src/recipe_assistant/ingest/pipeline.py`. Çıktı: `data/processed/recipes.jsonl`.\n",
         "## Özet\n",
         f"- Girdi satırı: **{stats['input_rows']:,}**",
         f"- Çıktı tarif: **{len(recipes):,}**",
         f"- Birleştirilen birebir tekrar (başlık+malzeme+yapılış): {stats['merged_duplicates']:,}",
         f"- Birden çok kategoriye sahip tarif: {sum(len(r.categories) > 1 for r in recipes):,}",
         f"- Aynı başlıklı ama içeriği farklı (olası yakın tekrar) başlık: {len(stats['near_duplicates'])} "
         f"(kapsadığı tarif: {sum(c for _, c in stats['near_duplicates'])})",
         f"- Alt başlıklı (`…İçin:`) tarif: {stats.get('with_subheaders', 0):,} ({_pct(stats.get('with_subheaders', 0), len(recipes))})",
         f"- `Materials` listeye çevrilemeyen tarif: {len(stats['unparsed_lists'])}",
         f"- Düzeltilen bitişik birim+ad (`kaşığıdomates`): {stats.get('unit_fixed', 0):,}",
         f"- İlk elemanı yapışık liste (>120 karakter) olan tarif: bölünen {stats.get('glued_list_split', 0)}, "
         f"bölünemeyen {stats.get('glued_list_unsplit', 0)}",
         f"- Bölünen yapışık öğe (tüm konumlar, `Üzeri İçin:Pudra şekeri` dahil): {stats.get('glued_items_split', 0):,}",
         "- Porsiyon/süre: veri setinde alan yok; `servings`, `prep_min`, `cook_min` tümü boş.\n",
         f"## Malzeme satırı doluluk oranları ({n:,} satır)\n",
         "| Alan | Dolu | Oran |", "|---|---|---|"]
    for f in ("name", "quantity_min", "unit", "note", "group"):
        k = sum(getattr(l, f) is not None for l in lines)
        L.append(f"| `{f}` | {k:,} | {_pct(k, n)} |")
    k = sum(l.optional for l in lines)
    L.append(f"| `optional=True` | {k:,} | {_pct(k, n)} |\n")

    L += ["## Olası yakın tekrarlar (ilk 30)\n", "| Başlık | Farklı içerik sayısı |", "|---|---|"]
    L += [f"| {t} | {c} |" for t, c in stats["near_duplicates"][:30]]
    L += ["", "## En sık 50 birim\n", "| Birim | Satır |", "|---|---|"]
    L += [f"| {u} | {c:,} |" for u, c in Counter(l.unit for l in lines if l.unit).most_common(50)]
    L += ["", "## En sık 100 malzeme adı\n", "| # | Ad | Satır |", "|---|---|---|"]
    L += [f"| {i} | {a} | {c:,} |" for i, (a, c) in
          enumerate(Counter(l.name for l in lines if l.name).most_common(100), 1)]
    bad = list(dict.fromkeys(l.raw for l in lines if l.name is None))
    L += ["", f"## Ayrıştırılamayan satırlar (toplam {sum(l.name is None for l in lines):,}, "
              f"tekil {len(bad):,}; ilk 30 tekil)\n"]
    L += [f"- `{b}`" for b in bad[:30]]
    REPORT.write_text("\n".join(L) + "\n", encoding="utf-8")
    return "\n".join(L)


def main() -> None:
    """Ham CSV'den recipes.jsonl ve temizleme raporunu üretir."""
    df = pd.read_csv(RAW, encoding="utf-8")
    recipes, stats = build_recipes(df)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8") as f:
        for r in recipes:
            f.write(r.model_dump_json() + "\n")
    write_report(recipes, stats)
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"{stats['input_rows']} satır -> {len(recipes)} tarif. {OUT} ve {REPORT} yazıldı.")


if __name__ == "__main__":
    main()
