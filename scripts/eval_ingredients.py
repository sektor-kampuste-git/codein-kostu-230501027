"""Altın kümeye (data/eval/ingredient_gold.csv) karşı ayrıştırıcı + kanonik eşleme doğruluğu.

Yalnızca ölçer; hataları düzeltmez. Çıktı: reports/ingredient_eval.md
Çalıştırma: $env:PYTHONPATH="src"; .venv\\Scripts\\python.exe scripts\\eval_ingredients.py
"""
import collections
import csv
import re
from collections.abc import Callable
from pathlib import Path

from recipe_assistant.config import EVAL_DIR, REPORTS_DIR
from recipe_assistant.ingest.canonical import Dictionary, map_name
from recipe_assistant.ingest.ingredients import parse_line, tr_lower

GOLD = EVAL_DIR / "ingredient_gold.csv"
FIELDS = ["quantity_min", "quantity_max", "unit", "name", "canonicals", "optional"]


def _num(s: str) -> float | None:
    return float(s) if s.strip() else None


def load_gold(path: Path = GOLD) -> list[dict]:
    """Altın küme CSV'sini alan tipleri dönüştürülmüş kayıt listesine çevirir."""
    with open(path, encoding="utf-8-sig", newline="") as f:
        return [
            {
                "id": int(r["id"]), "raw": r["raw"], "note": r["label_note"],
                "quantity_min": _num(r["quantity_min"]), "quantity_max": _num(r["quantity_max"]),
                "unit": r["unit"] or None, "name": r["name"] or None,
                "canonicals": [c for c in r["canonicals"].split("|") if c], "optional": r["optional"] == "1",
            }
            for r in csv.DictReader(f)
        ]


def _norm(s: object) -> object:
    return re.sub(r"\s+", " ", tr_lower(s)).strip() if isinstance(s, str) else s


def _same(field: str, a: object, b: object) -> bool:
    if field in ("quantity_min", "quantity_max"):
        return (a is None and b is None) or (a is not None and b is not None and abs(a - b) < 1e-6)
    if field == "canonicals":
        return sorted(a) == sorted(b)
    return _norm(a) == _norm(b)


def evaluate(gold: list[dict], predict: Callable[[dict], dict]) -> dict:
    """Tahminleri altın kümeyle alan alan karşılaştırır; doğruluk oranları ve hatalı satırlar döner."""
    ok = collections.Counter()
    errors = []
    for g in gold:
        p = predict(g)
        bad = [f for f in FIELDS if not _same(f, g[f], p[f])]
        for f in FIELDS:
            ok[f] += f not in bad
        if bad:
            errors.append({"id": g["id"], "raw": g["raw"], "fields": bad,
                           "expected": {f: g[f] for f in bad}, "got": {f: p[f] for f in bad}})
    n = len(gold)
    return {"accuracy": {f: ok[f] / n for f in FIELDS}, "errors": errors,
            "all_correct": (n - len(errors)) / n}


def system_predict(d: Dictionary) -> Callable[[dict], dict]:
    """Mevcut ayrıştırıcı + kanonik eşleme ile tahmin üreten fonksiyonu döner."""
    def predict(g: dict) -> dict:
        """Tek altın küme satırı için sistemin tahmini."""
        line = parse_line(g["raw"])
        return {
            "quantity_min": line.quantity_min, "quantity_max": line.quantity_max, "unit": line.unit,
            "name": line.name, "optional": line.optional,
            "canonicals": [c for c, _ in map_name(line.name or g["raw"], d) if c],
        }
    return predict


def _fmt(v: object) -> str:
    return "|".join(v) if isinstance(v, list) else ("—" if v is None else str(v))


def main() -> None:
    """Değerlendirmeyi çalıştırır ve reports/ingredient_eval.md dosyasını yazar."""
    gold = load_gold()
    res = evaluate(gold, system_predict(Dictionary.load()))
    by_field = collections.Counter(f for e in res["errors"] for f in e["fields"])
    out = [
        "# Malzeme ayrıştırma + eşleme değerlendirmesi (altın küme v1)",
        "",
        f"Altın küme: `data/eval/ingredient_gold.csv`, {len(gold)} satır (seed=42; 90 rastgele + 10 zor satır, "
        "`scripts/sample_gold.py`). Etiketler satır okunarak elle girildi. Bu rapor yalnızca ölçer; düzeltme sonraki turda.",
        "",
        "## Alan bazında doğruluk",
        "",
        "| alan | doğruluk |",
        "|---|---|",
        *[f"| {f} | %{100 * v:.0f} |" for f, v in res["accuracy"].items()],
        f"| **tüm alanlar doğru** | **%{100 * res['all_correct']:.0f}** |",
        "",
        "## Hata sayısı (alan başına)",
        "",
        *[f"- {f}: {k}" for f, k in by_field.most_common()],
        "",
        "## Hatalı satırlar",
        "",
        "| id | ham satır | alan | beklenen | bulunan |",
        "|---|---|---|---|---|",
        *[f"| {e['id']} | {e['raw']} | {f} | {_fmt(e['expected'][f])} | {_fmt(e['got'][f])} |"
          for e in res["errors"] for f in e["fields"]],
        "",
        "## Etiketleme kuralları",
        "",
        "- Ad: miktar, birim, boy sözcükleri (büyük/orta/küçük boy) ve parantez içi not hariç; hazırlık sözcükleri "
        "(rendelenmiş, ılık) ada dahil. Karşılaştırma küçük harf ve boşluk normalize edilerek.",
        "- Yaklaşık miktarlar ('1 parmak az', 'biraz fazla') nominal değerle etiketlendi.",
        "- 'X ya da Y': kanonik olarak ilk seçenek (proje kararı). Çoklu satırlar ('Tuz, karabiber') tüm kanonikleri içerir.",
        "- Kanonik etiketi satırın anlamına göre girildi (sözlüğün o anki eşlemesine göre değil): "
        "ör. 'adet' ile sayılan 'acı kırmızı biber' taze biberdir.",
        "",
    ]
    (REPORTS_DIR / "ingredient_eval.md").write_text("\n".join(out), encoding="utf-8")
    for f, v in res["accuracy"].items():
        print(f"{f}: %{100 * v:.0f}")
    print(f"tüm alanlar: %{100 * res['all_correct']:.0f}")
    for e in res["errors"]:
        print(e["id"], e["raw"], {f: (_fmt(e["expected"][f]), _fmt(e["got"][f])) for f in e["fields"]})


if __name__ == "__main__":
    main()
