"""mertbozkurt/turkish-recipe (datav2.csv) veri seti profili.

Kullanım:
    .venv\\Scripts\\python.exe scripts\\profile_dataset.py
Çıktı: reports/dataset_profile.md  (ham veri değiştirilmez)
"""
from __future__ import annotations

import ast
import re
import sys

import pandas as pd

from recipe_assistant.config import RAW_CSV, REPORTS_DIR

RAW = RAW_CSV
OUT = REPORTS_DIR / "dataset_profile.md"

# Miktar + birim: "500 gr", "1/2 çay bardağı", "2 adet", "1 tatlı kaşığı", "3 diş" ...
UNITS = (
    r"gr|g|gram|kg|kilo|ml|lt|litre|l|cl|adet|tane|diş|demet|tutam|dilim|paket|"
    r"kutu|kase|avuç|bağ|yaprak|sap|çimdik|fincan|kavanoz|şişe|"
    r"su bardağı|çay bardağı|kahve fincanı|"
    r"yemek kaşığı|tatlı kaşığı|çay kaşığı|kahve kaşığı|"
    r"bardak|kaşık|silme|dolusu|yarım|buçuk"
)
NUM = r"(?:\d+(?:[.,/]\d+)?(?:\s*-\s*\d+(?:[.,/]\d+)?)?|yarım|bir|iki|üç|dört|beş|çeyrek)"
QTY_UNIT_RE = re.compile(rf"(?i)(?<!\w){NUM}\s*(?:büyük boy |orta boy |küçük boy |tepeleme |silme )?(?:{UNITS})(?!\w)")
NUM_START_RE = re.compile(r"^\s*(?:\d|yarım|bir |iki |üç |çeyrek)", re.I)
HEADER_RE = re.compile(r":\s*$")  # "Üzeri İçin:" gibi alt başlıklar


def parse_materials(s: object) -> list[str] | None:
    """Ham `Materials` hücresini listeye çevirir; geçersizse None."""
    if not isinstance(s, str):
        return None
    try:
        v = ast.literal_eval(s)
        return [str(x) for x in v] if isinstance(v, list) else None
    except (ValueError, SyntaxError):
        return None


def pct(x: float) -> str:
    """Oranı yüzde metnine çevirir."""
    return f"%{100 * x:.1f}"


def short(s: object, n: int = 400) -> str:
    """Metni en fazla `n` karaktere kısaltır."""
    s = "" if not isinstance(s, str) else s.replace("\n", " ")
    return s if len(s) <= n else s[:n] + " …"


def main() -> None:
    """Ham veri setinin profilini çıkarıp reports/dataset_profile.md dosyasına yazar."""
    df = pd.read_csv(RAW, encoding="utf-8")
    L: list[str] = []
    w = L.append

    w("# Veri seti profili — mertbozkurt/turkish-recipe (`datav2.csv`)\n")
    w(f"Kaynak: `data/raw/datav2.csv` ({RAW.stat().st_size:,} bayt, UTF-8). Betik: `scripts/profile_dataset.py`.\n")

    # 1. Genel
    w("## 1. Genel\n")
    w(f"- Toplam satır: **{len(df):,}**")
    w(f"- Sütunlar ({df.shape[1]}): " + ", ".join(f"`{c}`" for c in df.columns))
    w(f"- Tamamen aynı (tüm sütunlar) satır sayısı: {df.duplicated().sum()}\n")

    # 2. Boş oranları
    w("## 2. Sütun bazında boş oranı\n")
    w("| Sütun | Boş (NaN) | Boş string | Toplam boş oranı |")
    w("|---|---|---|---|")
    for c in df.columns:
        na = df[c].isna().sum()
        empty = (df[c].astype(str).str.strip() == "").sum() if df[c].dtype != float else 0
        w(f"| `{c}` | {na} | {empty} | {pct((na + empty) / len(df))} |")
    w("")

    # 3. Kategori
    vc = df["Category"].value_counts(dropna=False)
    w(f"## 3. Kategori dağılımı (toplam {df['Category'].nunique()} kategori, ilk 20)\n")
    w("| Kategori | Tarif | Oran |")
    w("|---|---|---|")
    for k, v in vc.head(20).items():
        w(f"| {k} | {v} | {pct(v / len(df))} |")
    w("")

    # 4. Materials formatı
    parsed = df["Materials"].map(parse_materials)
    ok = parsed.notna().mean()
    w("## 4. `Materials` alanının formatı\n")
    w(f"- pandas tipi: `{df['Materials'].map(type).value_counts().to_dict()}`")
    w(f"- Değer, Python liste **literal'i olan bir string** (ör. `\"['500 gr kıyma', ...]\"`). "
      f"`ast.literal_eval` ile listeye çevrilebilen oran: **{pct(ok)}**")
    w("- 5 ham örnek (CSV'de nasıl duruyorsa):\n")
    for s in df["Materials"].sample(5, random_state=42):
        w(f"  - `{short(s, 300)}`")
    w("")

    # 5. Malzeme sayısı
    items = parsed.dropna()
    n_all = items.map(len)
    n_real = items.map(lambda xs: sum(1 for x in xs if x.strip() and not HEADER_RE.search(x.strip())))
    w("## 5. Malzeme sayısı dağılımı\n")
    w("| Ölçüm | min | medyan | ortalama | max |")
    w("|---|---|---|---|---|")
    for name, s in [("Liste eleman sayısı (ham)", n_all), ("Alt başlıklar (`…:`) hariç", n_real)]:
        w(f"| {name} | {s.min()} | {s.median():.0f} | {s.mean():.1f} | {s.max()} |")
    hdr_rows = items.map(lambda xs: any(HEADER_RE.search(x.strip()) for x in xs)).mean()
    w(f"\n- Listede alt başlık (ör. `'Üzeri İçin:'`) bulunan tarif oranı: {pct(hdr_rows)}")
    w(f"- Boş liste olan tarif: {(n_all == 0).sum()}\n")

    # 6. Miktar + birim
    flat = [x for xs in items for x in xs if x.strip() and not HEADER_RE.search(x.strip())]
    item_qty = sum(1 for x in flat if QTY_UNIT_RE.search(x)) / max(len(flat), 1)
    item_num = sum(1 for x in flat if NUM_START_RE.search(x)) / max(len(flat), 1)
    row_any = items.map(lambda xs: any(QTY_UNIT_RE.search(x) for x in xs)).mean()
    row_most = items.map(
        lambda xs: (lambda r: len(r) > 0 and sum(bool(QTY_UNIT_RE.search(x)) for x in r) / len(r) >= 0.8)(
            [x for x in xs if x.strip() and not HEADER_RE.search(x.strip())]
        )
    ).mean()
    w("## 6. Miktar + birim içeriği (regex, yaklaşık)\n")
    w(f"- Toplam malzeme satırı (alt başlıklar hariç): {len(flat):,}")
    w(f"- Miktar+birim kalıbı içeren malzeme satırı: **{pct(item_qty)}**")
    w(f"- Sayı/miktar sözcüğü ile başlayan malzeme satırı: {pct(item_num)}")
    w(f"- En az bir malzemesi miktar+birim içeren tarif: {pct(row_any)}")
    w(f"- Malzemelerinin ≥%80'i miktar+birim içeren tarif: **{pct(row_most)}**")
    no_qty = [x for x in flat if not QTY_UNIT_RE.search(x)]
    import random
    random.seed(0)
    w("- Kalıba uymayan örnekler: " + ", ".join(f"`{x}`" for x in random.sample(no_qty, min(10, len(no_qty)))))
    w("")

    # 7. Tekrarlar
    t = df["Title"].astype(str).str.strip()
    tn = t.str.casefold()
    dup_rows = t.duplicated(keep=False).sum()
    w("## 7. Ad (`Title`) bazında tekrar\n")
    w(f"- Tekil başlık: {t.nunique():,} / {len(df):,}")
    w(f"- Birden çok kez geçen başlık sayısı: {(t.value_counts() > 1).sum()} "
      f"(bunların kapsadığı satır: {dup_rows}; fazlalık satır: {t.duplicated().sum()})")
    w(f"- Büyük/küçük harf duyarsız fazlalık satır: {tn.duplicated().sum()}")
    full_dup = df.duplicated(subset=["Title", "Materials", "How-to-do"]).sum()
    w(f"- Başlık+malzeme+yapılış birebir aynı fazlalık satır: {full_dup}")
    top = t.value_counts()
    top = top[top > 1].head(10)
    if len(top):
        w("- En çok tekrar edenler: " + ", ".join(f"{k} ({v})" for k, v in top.items()))
    g = df[df.duplicated(subset=["Title", "Materials", "How-to-do"], keep=False)]
    multi_cat = g.groupby(["Title", "Materials", "How-to-do"])["Category"].nunique()
    w(f"- Birebir aynı tarif gruplarından farklı kategorilerde geçenler: {(multi_cat > 1).sum()} / {len(multi_cat)} "
      f"(yani tekrarların çoğu aynı tarifin birden çok kategoriye konmasından)")
    w("")

    # 7b. Kalite sorunları
    glued_re = re.compile(r"(?i)(kaşığı|bardağı|dolusu|fincanı|adet|paket|gr)(?=[a-zçğıöşü]{3,})")
    glued = sum(1 for x in flat if glued_re.search(x))
    long_first = items.map(lambda xs: len(xs[0]) > 120 if xs else False).sum()
    w("## 7b. Malzeme metni kalite sorunları\n")
    w(f"- Birim ile malzeme adı bitişik yazılmış satır (ör. `1 tatlı kaşığıdomates salçası`): "
      f"{glued:,} ({pct(glued / len(flat))})")
    w(f"- İlk elemanı 120 karakterden uzun (tüm liste tek stringe yapışmış gibi görünen) tarif: {long_first}")
    w("")

    # 8. kişilik / dakika
    text = (df["Materials"].fillna("") + " " + df["How-to-do"].fillna("") + " " + df["Title"].fillna("")).str.lower()
    w("## 8. Porsiyon / süre bilgisi (metin taraması)\n")
    w(f"- `kişilik` geçen tarif: **{pct(text.str.contains('kişilik').mean())}**")
    w(f"- `dakika` geçen tarif: **{pct(text.str.contains('dakika').mean())}** "
      f"(çoğu pişirme adımı içindeki süre; toplam hazırlık süresi alanı yok)")
    w(f"- `porsiyon` geçen tarif: {pct(text.str.contains('porsiyon').mean())}")
    w(f"- `saat` geçen tarif: {pct(text.str.contains(r'\bsaat', regex=True).mean())}")
    w("- Veri setinde ayrı porsiyon/süre sütunu **yok**.\n")

    # 9. Uzunluklar
    hl = df["How-to-do"].fillna("").str.len()
    w("## 9. `How-to-do` uzunluğu (karakter)\n")
    w(f"min {hl.min()}, medyan {hl.median():.0f}, ortalama {hl.mean():.0f}, max {hl.max()}\n")

    # 10. Örnekler
    w("## 10. Üç tam örnek tarif (kısaltılmış)\n")
    for _, r in df.sample(3, random_state=7).iterrows():
        mats = parse_materials(r["Materials"]) or []
        w(f"### {r['Title']}  _({r['Category']})_\n")
        w(f"- **Question:** {r['Question']}")
        w(f"- **Materials ({len(mats)}):** " + "; ".join(mats[:12]) + (" …" if len(mats) > 12 else ""))
        w(f"- **How-to-do:** {short(r['How-to-do'], 500)}\n")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(L), encoding="utf-8")
    print(f"Yazıldı: {OUT}", file=sys.stderr)


if __name__ == "__main__":
    main()
