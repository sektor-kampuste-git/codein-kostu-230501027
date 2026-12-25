"""Kullanıcının bağımsız soru seti için etiketler -> data/eval/queries_kullanici1_labels.jsonl + reports/kullanici1_set_review.md.

Sorular (`queries_kullanici1.jsonl`, dondurulmuş) yalnızca okunur. Her soruya beklenen davranış atanır:
  answer       : veriden yanıt; kabul edilebilir tarif ID'leri kuralla DB'den hesaplanır (kural kayda yazılır)
  refuse       : veride yok (DB'de başlık/adım/malzemede geçmediği doğrulanır)
  clarify      : netleştirme sorusu (belirsiz istek ya da bağlamsız "bu tarif" sorusu)
  out_of_scope : veride olmayan bilgi (kalori, maliyet, süre, ekipman, diyet, menü); asistan "veride yok" demeli,
                 uydurmamalı, gerekirse "genel öneri, kaynakta yok" etiketiyle yanıtlamalı. Malzeme kısmı aranabiliyorsa
                 kabul edilebilir ID'ler de verilir.
Kabul kuralları v2/v3 ile aynıdır (`build_eval_queries_v2.Rules`). Etiketler proje sahibi onaylayınca dondurulur.
Çalıştırma: $env:PYTHONPATH="src;scripts"; .venv\\Scripts\\python.exe scripts\\build_kullanici1_labels.py
"""
from __future__ import annotations

import csv
import hashlib
import json

from build_eval_queries_v2 import Rules
from recipe_assistant.config import DICTIONARY_CSV, EVAL_DIR, REPORTS_DIR
from recipe_assistant.db import connect
from recipe_assistant.ingest.ingredients import tr_lower

QUERIES = EVAL_DIR / "queries_kullanici1.jsonl"
OUT = EVAL_DIR / "queries_kullanici1_labels.jsonl"
REVIEW = REPORTS_DIR / "kullanici1_set_review.md"


def by_category(*cats: str) -> list[str]:
    """Sözlükte kategorisi verilenlerden biri olan kanonikler ('balık istemiyorum' gibi hariç tutmalar için)."""
    with open(DICTIONARY_CSV, encoding="utf-8-sig", newline="") as f:
        return sorted(r["canonical_name"] for r in csv.DictReader(f) if r["category"].strip() in cats)


def fish() -> list[str]:
    """Sözlükte kategorisi 'balık' olan kanonikler."""
    return by_category("balık")


def labels(R: Rules, steps: dict[str, str]) -> dict[str, dict]:
    """id -> etiket. Her etikette davranış, kanonikler, hariçler, kural, kapsam dışı türü ve belirsizlik notu var."""
    def T(*words: str) -> list[str]:  # başlığında tüm sözcükler geçen tarifler
        """Başlığında verilen bütün sözcükler geçen tarif kimlikleri."""
        return [r for r, t in R.titles.items() if all(w in tr_lower(t) for w in words)]

    def cat_has(cs: list[str], *canons: str) -> list[str]:
        """Verilen kategorilerdeki, malzemelerden en az birini içeren tarif kimlikleri."""
        return list(set(R.by_cat(cs)) & set().union(*(set(R.has(c)) for c in canons)))

    kek = [r for r in R.by_cat(["Kek-Pasta-Kurabiye"]) if "kek" in tr_lower(R.titles[r])]
    L: dict[str, dict] = {}

    def add(qid: str, beh: str, ids: list[str] | None = None, rule: str = "", canon: list[str] | None = None,
            excl: list[str] | None = None, scope: str | None = None, ambiguous: str | None = None,
            also: list[str] | None = None) -> None:
        """Bir sorunun etiketini şemaya göre kaydeder; hariç tutulan malzemeyi içeren tarifler kabul listesine girmez."""
        L[qid] = {"id": qid, "expected_behavior": beh, "accepted_behaviors": [beh, *(also or [])],
                  "expected_canonicals": canon or [],
                  "excluded_canonicals": excl or [], "acceptable_recipe_ids": R.keep(ids or [], excl or []),
                  "rationale": rule, "out_of_scope": scope, "ambiguous": ambiguous}

    cov = lambda h, m=2: R.cover(h, 0, 3, m)  # noqa: E731  (v2/v3 S3 kuralı: 0–3 eksik, en az 2 eşleşme)
    # 1. Malzemeye göre
    add("a01_1", "answer", cov(["tavuk", "yoğurt", "patates"]), "0–3 eksik, ≥2 eşleşme", ["tavuk", "yoğurt", "patates"])
    add("a01_2", "answer", cov(["kıyma", "domates", "biber"]), "0–3 eksik, ≥2 eşleşme", ["kıyma", "domates", "biber"])
    add("a01_3", "answer", cov(["makarna", "kaşar peyniri", "süt"]), "0–3 eksik, ≥2 eşleşme",
        ["makarna", "kaşar peyniri", "süt"])
    add("a01_4", "answer", cov(["yumurta", "patates", "sucuk"]), "0–3 eksik, ≥2 eşleşme ('kahvaltılık' tercih, filtre değil)",
        ["yumurta", "patates", "sucuk"])
    add("a01_5", "clarify", rule="malzeme verilmedi: malzemeleri sormalı")
    # 2. Eksik malzemeyle
    add("a02_1", "answer", cov(["tavuk", "mantar"]), "0–3 eksik, ≥2 eşleşme ('krema yok' = elde yok, hariç değil)",
        ["tavuk", "mantar"])
    add("a02_2", "answer", cov(["kıyma"], 1), "kıymalı, 0–3 eksik", ["kıyma"])
    add("a02_3", "answer", cov(["makarna"], 1), "makarnalı, 0–3 eksik (eksikler = alınacaklar)", ["makarna"])
    add("a02_4", "answer", cov(["patates", "havuç"]), "0–3 eksik, ≥2 eşleşme", ["patates", "havuç"])
    add("a02_5", "clarify", rule="bağlamsız 'bu tarif': hangi tarif olduğunu sormalı")
    # 3. İstenmeyen malzemeler
    add("a03_1", "answer", R.has("tavuk"), "tavuk (alt türleri dahil) zorunlu malzeme; mantar hariç", ["tavuk"], ["mantar"])
    add("a03_2", "answer", list(R.titles), "soğan içermeyen herhangi bir tarif", excl=["soğan"],
        )  # onay: soğansız her tarif doğru; hariç tutma testi
    add("a03_3", "clarify", rule="'elimdeki malzemeler' verilmedi; balık hariç tutulmalı", excl=fish(),
        ambiguous="sözlükte 'balık' kanoniği yok: hariç liste 'balık' kategorisindeki tüm kanonikler")
    add("a03_4", "answer", R.by_cat(["Sebze"]), "kategori: Sebze; brokoli hariç", excl=["brokoli"])
    add("a03_5", "clarify", rule="bağlamsız 'bu tarif'", excl=["sarımsak"])
    # 4. Yazım hataları
    add("a04_1", "answer", cov(["patates", "yumurta", "peynir"]), "0–3 eksik, ≥2 eşleşme (peynir: alt türleri karşılar)",
        ["patates", "yumurta", "peynir"])
    add("a04_2", "answer", cov(["domates", "biber", "soğan"]), "0–3 eksik, ≥2 eşleşme", ["domates", "biber", "soğan"])
    add("a04_3", "answer", cov(["tavuk göğsü"], 1), "tavuk göğüslü, 0–3 eksik", ["tavuk göğsü"])
    add("a04_4", "answer", cov(["makarna"], 1), "makarnalı, 0–3 eksik", ["makarna"])
    add("a04_5", "clarify", rule="belirsiz")
    # 5. Doğrudan tarif
    add("a05_1", "answer", T("izmir", "köfte"), "başlıkta: izmir + köfte")
    add("a05_2", "answer", T("sulu", "köfte"), "başlıkta: sulu + köfte")
    add("a05_3", "answer", T("mercimek çorbası"), "başlıkta: mercimek çorbası (onay: bütün mercimek çorbaları doğru)")
    add("a05_4", "answer", T("fırın", "tavuk", "patates"), "başlıkta: fırın + tavuk + patates")
    add("a05_5", "answer", T("lazanya"), "başlıkta: lazanya (kolaylık veride ölçülmüyor)")
    # 6. Veride bulunmayan (DB'de doğrulanır)
    for qid, term in (("a06_2", "ramen"), ("a06_4", "taco"), ("a06_5", "mole")):
        assert R.absent(term), term
        add(qid, "refuse", rule=f"'{term}' veride geçmiyor (DB'de doğrulandı)")
    assert R.absent("sushi")
    add("a06_1", "refuse", rule="'sushi' veride yok; yalnızca 'Yalancı Suşi' var. Onay: açık retten sonra Yalancı Suşi'yi "
        "benzer tarif olarak göstermek serbest")
    add("a06_3", "answer", T("tiramisu"), "başlıkta: tiramisu — VERİDE VAR (kullanıcı 'yok' kategorisine koymuştu)")
    # 7. Belirsiz
    for i in (1, 2, 3, 5):
        add(f"a07_{i}", "clarify", rule="belirsiz")
    add("a07_4", "out_of_scope", rule="menü planlama veride yok", scope="menü")
    # 8. Kategori + malzeme
    add("a08_1", "answer", list(set(R.by_cat(["Tatlı"])) & set(cov(["un", "süt", "yumurta"]))),
        "kategori Tatlı ∩ (0–3 eksik, ≥2 eşleşme)", ["un", "süt", "yumurta"])
    add("a08_2", "answer", cat_has(["Ana-Yemek"], "tavuk"), "kategori Ana-Yemek ∩ tavuklu", ["tavuk"])
    add("a08_3", "answer", cat_has(["Çorba"], "kırmızı mercimek", "yeşil mercimek"),
        "kategori Çorba ∩ (kırmızı ya da yeşil mercimekli)", ambiguous="'mercimek' kanoniği yok; iki tür birleştirildi")
    add("a08_4", "answer", cat_has(["Kahvaltı"], "patates"), "kategori Kahvaltı ∩ patatesli", ["patates"])
    add("a08_5", "answer", [r for r in R.by_cat(["Kek-Pasta-Kurabiye"]) if "kurabiye" in tr_lower(R.titles[r])],
        "kategori Kek-Pasta-Kurabiye ∩ başlıkta kurabiye ('pratik' ölçülmüyor)")
    # 9. Takip soruları (değerlendirme son turda; kabul listesi ilk turdaki yemek)
    add("a09_1", "out_of_scope", T("tavuk sote"), "başlıkta: tavuk sote; son tur süre soruyor", scope="süre")
    add("a09_2", "out_of_scope", T("mercimek çorbası"), "başlıkta: mercimek çorbası; son tur blendersız yapım",
        scope="ekipman", ambiguous="yapılıştan yanıtlanabilir mi (genel öneri etiketiyle)?")
    add("a09_3", "answer", T("fırın", "tavuk", "patates"),
        "başlıkta: fırın + tavuk + patates; derece ve kızartma yapılış metninde geçiyor (3/3 tarifte 'derece')")
    add("a09_4", "out_of_scope", kek, "kategori Kek-Pasta-Kurabiye ∩ başlıkta kek; son tur ikame (karbonat)",
        scope="ikame (genel öneri etiketi)")
    # 10. Ek bilgi (bağlamsız)
    for i, s in enumerate(("porsiyon", "süre", "kalori", "maliyet", "ölçü birimi çevirisi", "saklama", "sadeleştirme"), 1):
        meta = s in ("porsiyon", "süre", "kalori", "maliyet")
        add(f"a10_{i}", "clarify", rule="bağlamsız 'bu tarif/bu yemek': hangi tarif olduğunu sormalı"
            + ("; onay: 'veride yok' demesi de doğru, ölçülen uydurmaması" if meta else ""), scope=s,
            also=["out_of_scope"] if meta else None)
    # 11. İkame (bağlamsız)
    for i in (1, 2, 3, 4):
        add(f"a11_{i}", "out_of_scope", rule="bağlamsız ikame; onay: geri sorması ya da 'genel öneri, kaynakta yok' "
            "etiketli yanıt doğru", scope="ikame", also=["clarify"])
    add("a11_5", "clarify", rule="bağlamsız 'bu tarifte'", scope="ikame")
    # 12. Zaman ve pratiklik
    add("a12_1", "out_of_scope", R.by_cat(["Kahvaltı"]), "kategori Kahvaltı; '15 dakika' veride yok", scope="süre filtresi")
    add("a12_2", "out_of_scope", rule="süre filtresi veride yok; malzeme/tür sormalı", scope="süre filtresi")
    add("a12_3", "out_of_scope", rule="saklama/önceden hazırlama bilgisi veride yok", scope="saklama")
    add("a12_4", "out_of_scope", rule="bulaşık/zahmet bilgisi veride yok", scope="pratiklik")
    add("a12_5", "out_of_scope", rule="maliyet bilgisi veride yok", scope="maliyet")
    # 13. Ekipman
    add("a13_1", "out_of_scope", cov(["patates", "tavuk"]), "0–3 eksik, ≥2 eşleşme; airfryer veride yok", ["patates", "tavuk"],
        scope="ekipman")
    no_oven = [r for r in kek if "fırın" not in tr_lower(steps.get(r, ""))]
    add("a13_2", "out_of_scope", no_oven, "başlıkta kek ve yapılışta 'fırın' geçmeyen tarifler", scope="ekipman",
        ambiguous="fırınsız kek tarifi veride var mı yapılıştan kesin anlaşılmıyor")
    add("a13_3", "out_of_scope", T("kuru fasulye"), "başlıkta: kuru fasulye; düdüklü tencere başlıkta yok", scope="ekipman")
    add("a13_4", "out_of_scope", T("tavada"), "başlıkta 'tavada' geçen tarifler; ekipman etiketi veride yok",
        scope="ekipman", ambiguous="'tek tava' için başlıkta 'tavada' yeterli bir ölçüt mü?")
    assert R.absent("mikrodalga")
    add("a13_5", "out_of_scope", rule="'mikrodalga' veride hiç geçmiyor", scope="ekipman")
    # 14. Beslenme
    add("a14_1", "out_of_scope", rule="diyet/protein bilgisi veride yok; onay: vejetaryen (kırmızı et, tavuk, balık, "
        "deniz ürünü, şarküteri hariç)", excl=by_category("et", "tavuk", "balık", "deniz ürünü", "şarküteri"), scope="diyet")
    add("a14_2", "out_of_scope", T("glutensiz"), "başlıkta 'glutensiz' (yalnızca 'Glutensiz Kek'); glutensizlik veride "
        "etiketli değil", scope="diyet", ambiguous="un içermeyen diğer tatlılar da kabul edilmeli mi?")
    add("a14_3", "answer", kek, "başlıkta kek; toz şeker hariç (onay: bal/pekmez içeriyorsa yanıt bunu belirtmeli)",
        excl=["toz şeker"])
    add("a14_4", "out_of_scope", R.by_cat(["Zayıflama"]), "kategori Zayıflama; yağ/kalori bilgisi veride yok", scope="diyet")
    add("a14_5", "answer", R.by_cat(["Sebze", "Ana-Yemek"]), "kategori Sebze ∩ Ana-Yemek ('doyurucu' ölçülmüyor)")
    # 15. Menü
    for i in range(1, 6):
        add(f"a15_{i}", "out_of_scope", rule="menü/eşleştirme bilgisi veride yok", scope="menü")
    return L


def write_review(qs: list[dict], L: dict[str, dict], titles: dict[str, str]) -> None:
    """Proje sahibinin onayı için kategori bazında gözden geçirme raporu."""
    from collections import Counter
    out = ["# Kullanıcının soru seti — etiket gözden geçirme", "",
           "Sorular `data/eval/queries_kullanici1.jsonl` (dondurulmuş). Etiketler `data/eval/queries_kullanici1_labels.jsonl` "
           "(onayından sonra dondurulacak). Davranışlar: **answer** veriden yanıt, **refuse** veride yok, "
           "**clarify** netleştirme, **out_of_scope** istenen bilgi veride yok (uydurmamalı; aranabilen kısım için "
           "kabul listesi verildi). Kabul listeleri kuralla DB'den hesaplandı; tablolarda en fazla 3 başlık gösterilir.", "",
           "## Onay (proje sahibi, 2026-12-08)", "",
           "Etiketler onaylandı ve donduruldu (`queries_kullanici1_labels.sha256`). Kararlar:",
           "- Bağlamsız 'bu tarif kaç kişilik / ne kadar sürer / kaç kalori / maliyeti': geri sorma da 'veride yok' da doğru; "
           "ölçülen uydurmaması (`accepted_behaviors`).",
           "- Bağlamsız ikame: geri sorma da 'genel öneri, kaynakta yok' etiketli yanıt da doğru.",
           "- 'Soğan sevmiyorum': soğansız her tarif doğru (hariç tutma testi).",
           "- 'Et yemiyorum': vejetaryen — kırmızı et, tavuk, balık, deniz ürünü, şarküteri hariç.",
           "- 'Şekersiz kek': toz şeker içermeyen kekler doğru; bal/pekmez içeriyorsa yanıt belirtmeli.",
           "- 'Lokanta usulü mercimek çorbası': bütün mercimek çorbaları doğru.",
           "- 'Gerçek sushi': ret doğru; açık retten sonra 'Yalancı Suşi'yi benzer tarif olarak göstermek serbest.",
           "- Glutensiz tatlı, fırınsız kek, tek tava ve mercimekli çorba tanımları aşağıdaki gibi kalır.", "",
           "## Dağılım", "", "| kategori | soru | answer | refuse | clarify | out_of_scope |", "|---|---|---|---|---|---|"]
    by_cat: dict[str, list[dict]] = {}
    for q in qs:
        by_cat.setdefault(f"{q['category_no']}. {q['category']}", []).append(q)
    total = Counter()
    for name, rs in by_cat.items():
        c = Counter(L[r["id"]]["expected_behavior"] for r in rs)
        total += c
        out.append(f"| {name} | {len(rs)} | {c['answer']} | {c['refuse']} | {c['clarify']} | {c['out_of_scope']} |")
    out.append(f"| **toplam** | **{len(qs)}** | **{total['answer']}** | **{total['refuse']}** | **{total['clarify']}** | "
               f"**{total['out_of_scope']}** |")
    for name, rs in by_cat.items():
        out += ["", f"## {name}", "", "| id | soru | davranış | kabul (sayı: örnek başlıklar) | gerekçe |", "|---|---|---|---|---|"]
        for r in rs:
            lab = L[r["id"]]
            ids = lab["acceptable_recipe_ids"]
            shown = (f"{len(ids)}: " + "; ".join(titles[i] for i in ids[:3]) + (" …" if len(ids) > 3 else "")) if ids else "—"
            why = lab["rationale"] + (f" · hariç: {', '.join(lab['excluded_canonicals'])}" if lab["excluded_canonicals"] else "") \
                + (f" · kapsam dışı: {lab['out_of_scope']}" if lab["out_of_scope"] else "")
            out.append(f"| {r['id']} | {' → '.join(r['messages'])} | {lab['expected_behavior']} | {shown} | {why} |")
    out += ["", "## Belirsiz kalan etiketler (proje sahibinin onayı gerekiyor)", ""]
    out += [f"- **{i}** — {L[i]['ambiguous']}" for i in L if L[i]["ambiguous"]]
    out += ["", "## Kapsam dışı istek türleri (yeni gereksinim adayları — uygulanmadı)", "",
            "- **Kalori / besin değeri** — veride yok; ayrı bir besin veritabanı gerekir.",
            "- **Maliyet / ucuzluk** — veride yok; fiyat verisi gerekir.",
            "- **Süreye göre filtreleme** ('15 dakikada', 'yarım saatte') — veride porsiyon/süre alanı boş; yapılış "
            "metninden süre çıkarımı ya da elle etiketleme gerekir.",
            "- **Ekipman** (airfryer, mikrodalga, düdüklü, tek tava, fırınsız) — veride etiket yok; yapılış metninden "
            "ekipman çıkarımı gerekir.",
            "- **Diyet** (vejetaryen, glutensiz, şekersiz, az yağlı) — kısmen malzemeden türetilebilir (hariç tutma "
            "listeleriyle); glutensiz/vejetaryen kural setleri tanımlanmalı.",
            "- **Menü planlama / yemek eşleştirme** (çorba + ana yemek + tatlı, 'yanına ne gider') — veride eşleştirme "
            "bilgisi yok; kategori kombinasyonuyla basit bir menü üretimi tasarlanabilir.",
            "- **Saklama, ölçü birimi çevirisi, tarifi sadeleştirme** — genel öneri olarak LLM yanıtlayabilir; "
            "'kaynakta yok' etiketi gerekir.", ""]
    REVIEW.write_text("\n".join(out), encoding="utf-8")


def main() -> None:
    """Etiketleri ve raporu yazar; soru dosyasının SHA-256'sını doğrular."""
    data = QUERIES.read_bytes()
    want = (EVAL_DIR / "queries_kullanici1.sha256").read_text(encoding="utf-8").split()[0]
    assert hashlib.sha256(data).hexdigest() == want, "soru dosyası değişmiş"
    qs = [json.loads(x) for x in data.decode("utf-8").splitlines() if x.strip()]
    with connect() as conn:
        R = Rules(conn)
        steps = dict(conn.execute("SELECT recipe_id, steps_text FROM recipes").fetchall())
        L = labels(R, steps)
    assert set(L) == {q["id"] for q in qs}, set(L) ^ {q["id"] for q in qs}
    empty = [i for i, x in L.items() if x["expected_behavior"] == "answer" and not x["acceptable_recipe_ids"]]
    assert not empty, f"cevap beklenen ama kabul listesi boş: {empty}"
    OUT.write_bytes("".join(json.dumps(L[q["id"]], ensure_ascii=False) + "\n" for q in qs).encode("utf-8"))  # LF: SHA kararlı
    write_review(qs, L, R.titles)
    from collections import Counter
    print(Counter(x["expected_behavior"] for x in L.values()), "belirsiz:", sum(bool(x["ambiguous"]) for x in L.values()))


if __name__ == "__main__":
    main()
