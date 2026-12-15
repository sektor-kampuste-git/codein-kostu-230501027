"""reports/dictionary_review.md üretir: eşleme oranı, staple listesi, eşleşmeyen ve düşük güvenli adlar.

Çalıştırma: $env:PYTHONPATH="src"; .venv\\Scripts\\python.exe scripts\\dictionary_review.py
"""
import collections
import json

from recipe_assistant.config import PROCESSED_JSONL, REPORTS_DIR
from recipe_assistant.ingest.canonical import Dictionary, map_name



def main() -> None:
    """Sözlük eşleme istatistiklerini ve gözden geçirme listelerini rapora yazar."""
    d = Dictionary.load()
    miss, low, used = collections.Counter(), collections.Counter(), collections.Counter()
    total = full = partial = 0
    for line in open(PROCESSED_JSONL, encoding="utf-8"):
        for ing in json.loads(line)["ingredients"]:
            name = ing["name"] or ing["raw"]
            res = map_name(name, d)
            total += 1
            ok = [c for c, _ in res if c]
            full += len(ok) == len(res)
            partial += 0 < len(ok) < len(res)
            for c, how in res:
                if c is None:
                    miss[name.lower()] += 1
                else:
                    used[c] += 1
                    if how in ("suffix", "alternative"):
                        low[(name.lower(), c, how)] += 1

    staples = [n for n in d.parent if d.staple[n]]
    noted = [(n, r) for n, r in d.note.items() if r]
    out = [
        "# Malzeme sözlüğü gözden geçirme",
        "",
        f"- Sözlük: **{len(d.parent)}** kanonik malzeme, **{len(d.lookup)}** eşanlam (`data/dictionary/ingredients.csv`)",
        f"- Malzeme satırı: {total}; tamamen eşlenen **{full} (%{100 * full / total:.1f})**, "
        f"kısmen eşlenen (çoklu satırın bir parçası eksik) {partial}",
        f"- Düşük güvenli eşleme (sondan eşleşme / 'ya da' alternatifi): {sum(low.values())} parça",
        "",
        "Eşleme sırası: tam eşleşme → hazırlık/durum sözcükleri atılmış tam eşleşme → **sondan en uzun eşleşme** "
        "(düşük güven). `X ya da Y` satırlarında yalnızca ilk seçenek eşlenir (düşük güven).",
        "",
        "## Pantry staple listesi (eksik sayılmaz)",
        "",
        ", ".join(staples),
        "",
        "Ahmet kararı (2026-12-07): zeytinyağı ve kırmızı pul biber staple; "
        "un, tereyağı ve domates salçası staple değil. "
        "Staple yapmak için `is_pantry_staple` sütununu 1 yapın.",
        "",
        "## Onay bekleyen sözlük kararları",
        "",
        *[f"- **{n}**: {r}" for n, r in noted],
        "- **kırmızı biber**: veride hem taze (kapya) hem baharat anlamında geçebilir; taze biber olarak eşlendi.",
        "- **fasulye** (tek başına) eşlenmedi: kuru mu taze mi belirsiz.",
        "",
        "## Eşleşmeyen en sık 100 ad",
        "",
        "| ad | satır |",
        "|---|---|",
        *[f"| {n} | {c} |" for n, c in miss.most_common(100)],
        "",
        "## Düşük güvenli eşlemeler (en sık 100)",
        "",
        "| ad | → kanonik | yöntem | satır |",
        "|---|---|---|---|",
        *[f"| {n} | {c} | {h} | {k} |" for (n, c, h), k in low.most_common(100)],
        "",
        "## En sık 30 kanonik malzeme",
        "",
        "| kanonik | parça |",
        "|---|---|",
        *[f"| {c} | {k} |" for c, k in used.most_common(30)],
        "",
    ]
    (REPORTS_DIR / "dictionary_review.md").write_text("\n".join(out), encoding="utf-8")
    print(f"tamamen eşlenen {full}/{total} = %{100 * full / total:.2f}")


if __name__ == "__main__":
    main()
