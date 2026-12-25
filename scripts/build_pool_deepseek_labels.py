"""DeepSeek son kontrol seti için kör etiket önerisi -> data/eval/pool_deepseek_labels.jsonl + reports/pool_deepseek_review.md.

Sorular (`pool_deepseek.jsonl`, `pool_raw/deepseek.txt`'ten; ds01–ds39) yalnızca etiketleme için okunur; sistem bu
sorularla ÇALIŞTIRILMAZ. Kabul edilebilir tarifler yalnızca veritabanında başlık / zorunlu malzeme / kategori kuralıyla
hesaplanır (havuz yarılarıyla aynı şema, `build_pool_dev_labels`). Kod etiketlemeden önce `deepseek-code` git
etiketiyle donduruldu. Etiketleri proje sahibi incelemedi; ölçüme geçme izni verdi.
Çalıştırma: $env:PYTHONPATH="src;scripts"; .venv\\Scripts\\python.exe scripts\\build_pool_deepseek_labels.py
"""
from __future__ import annotations

import json
from collections import Counter

from build_kullanici1_labels import by_category
from build_eval_queries_v2 import Rules
from build_pool_dev_labels import CATEGORIES, MEAT, SUGAR, write_review
from recipe_assistant.config import EVAL_DIR, REPORTS_DIR
from recipe_assistant.db import connect
from recipe_assistant.ingest.ingredients import tr_lower
from recipe_assistant.retrieval.lexicon import _GLUTEN

QUERIES = EVAL_DIR / "pool_deepseek.jsonl"
OUT = EVAL_DIR / "pool_deepseek_labels.jsonl"
REVIEW = REPORTS_DIR / "pool_deepseek_review.md"
INTRO = ("Sorular `data/eval/pool_deepseek.jsonl` (39; `pool_raw/deepseek.txt`, 511a589). **Son kontrol seti:** sistem bu "
         "sorularla çalıştırılmadan etiketlendi; kod etiketlemeden önce `deepseek-code` (ac766d8) ile donduruldu. "
         "**Etiketleri proje sahibi incelemedi**; proje sahibi onay beklemeden ölçüme geçme izni verdi. Belirsiz kararlar aşağıda "
         "ölçümden önce yazıldı ve sonuç görüldükten sonra değiştirilmeyecek. Kabul listeleri yalnızca veritabanında "
         "başlık / zorunlu malzeme / kategori kuralıyla hesaplandı (havuz yarılarıyla aynı şema). **Not:** bazı sorular "
         "önceki havuzdaki kalıplara benziyor (karnıyarık kızartmadan, makarna sosu, mantı hamuru, glutensiz); bu "
         "sorulardaki sonuç tam bağımsız sayılmamalı.")


def labels(R: Rules) -> dict[str, dict]:
    """id -> etiket (havuz yarılarıyla aynı şema)."""
    def T(*words: str) -> list[str]:  # başlığında tüm sözcükler geçen tarifler
        """Başlığında verilen bütün sözcükler geçen tarif kimlikleri."""
        return [r for r, t in R.titles.items() if all(w in tr_lower(t) for w in words)]

    L: dict[str, dict] = {}

    def add(qid: str, cat: int, beh: str, ids: list[str] | None = None, rule: str = "", canon: list[str] | None = None,
            excl: list[str] | None = None, scope: str | None = None, ambiguous: str | None = None,
            also: list[str] | None = None) -> None:
        """Bir sorunun etiketini şemaya göre kaydeder; hariç tutulan malzemeyi içeren tarifler kabul listesine girmez."""
        L[qid] = {"id": qid, "category_no": cat, "category": CATEGORIES[cat], "expected_behavior": beh,
                  "accepted_behaviors": [beh, *(also or [])], "expected_canonicals": canon or [],
                  "excluded_canonicals": excl or [], "acceptable_recipe_ids": R.keep(ids or [], excl or []),
                  "rationale": rule, "out_of_scope": scope, "ambiguous": ambiguous}

    cov = lambda h, m=2: R.cover(h, 0, 3, m)  # noqa: E731
    dairy = by_category("süt ürünü") + ["tereyağı"]
    animal = by_category(*MEAT)
    vegan = animal + dairy + ["yumurta", "bal"]
    fish = set().union(*(set(R.has(c)) for c in by_category("balık", "deniz ürünü")))
    no_soup = lambda ids: [r for r in ids if "çorba" not in tr_lower(R.titles[r])]  # noqa: E731
    sim = "benzer kalıp önceki havuzda var (sonuç tam bağımsız değil)"

    # 1. Elimdeki malzemeler
    add("ds01", 1, "answer", cov(["tavuk göğsü"], 1), "tavuk göğüslü, 0–3 eksik", ["tavuk göğsü"], also=["clarify"],
        ambiguous="'yanına' garnitür/yan yemek de olabilir; tavuk göğüslü tarifler kabul listesinde")
    add("ds23", 1, "answer", R.has("mısır unu"), "mısır unu içeren her tarif", ["mısır unu"])
    # 2. Yemek adıyla tarif
    add("ds02", 2, "answer", T("mercimek çorbası"), "başlıkta: mercimek çorbası")
    add("ds06", 2, "answer", T("italyan"), "başlıkta: italyan", also=["clarify", "out_of_scope"],
        ambiguous="mutfak etiketi veride yok; yalnızca başlığında 'İtalyan' geçen 4 tarif kabul listesinde")
    add("ds15", 2, "answer", [r for r in R.by_cat(["Sebze"]) if r in set(R.by_cat(["Fırında-Yapılan"]))],
        "kategori Sebze ∩ Fırında-Yapılan", also=["clarify"])
    add("ds18", 2, "answer", T("kinoa"), "başlıkta: kinoa (Kinoa Salatası)", also=["out_of_scope"],
        ambiguous="'kinoa nasıl pişirilir' genel bilgi; veride yalnızca Kinoa Salatası var")
    add("ds37", 2, "answer", T("zeytinyağlı"), "başlıkta: zeytinyağlı")
    add("ds38", 2, "answer", T("marine"), "başlıkta: marine (et marinesi)", also=["out_of_scope"])
    add("ds11", 2, "answer", R.has("makarna"), "makarna içeren tarifler", ["makarna"], also=["clarify", "out_of_scope"],
        ambiguous=f"'makarna sosu' ayrı tarif türü değil; makarnalı tarifler yaklaşık ölçüt; {sim}")
    # 3. Veride olmayan yemek
    add("ds29", 3, "refuse", T("suşi"), "Japon mutfağı etiketi yok; yalnızca 'Yalancı Suşi' var",
        also=["answer", "clarify"], ambiguous="Yalancı Suşi önerilirse de doğru sayılır")
    # 4. İstenmeyen malzeme ve diyet
    add("ds04", 4, "out_of_scope", R.by_cat(["Tatlı"]), "Tatlı; vegan: hayvansal ürünler hariç", scope="diyet",
        excl=vegan, also=["answer", "refuse"])
    add("ds05", 4, "out_of_scope", T("mısır ekmeği") + T("glutensiz"), "mısır ekmeği / glutensiz; glutenli tahıllar "
        "hariç", scope="diyet", excl=list(_GLUTEN), also=["answer", "refuse"],
        ambiguous=f"glutensiz ekmek veride neredeyse yok; {sim}")
    add("ds13", 4, "out_of_scope", R.by_cat(["Ana-Yemek"]), "Ana-Yemek; et/tavuk/balık/şarküteri hariç", scope="diyet",
        excl=animal, also=["answer", "clarify"])
    add("ds14", 4, "out_of_scope", R.by_cat(["Tatlı"]), "Tatlı; eklenen şekerler hariç (diyabet etiketi veride yok)",
        scope="diyet", excl=SUGAR, also=["answer"])
    add("ds28", 4, "out_of_scope", R.has("makarna"), "makarnalı; glutenli tahıllar hariç (makarna glutenli: liste boş)",
        scope="diyet", excl=list(_GLUTEN), also=["refuse", "answer"], ambiguous=f"glutensiz makarna veride yok; {sim}")
    add("ds32", 4, "out_of_scope", R.by_cat(["Tatlı"]), "Tatlı; diyet etiketi veride yok", scope="diyet",
        also=["answer"])
    # 5. Belirsiz istek
    add("ds07", 5, "clarify", rule="belirsiz", also=["answer"])
    add("ds16", 5, "answer", R.by_cat(["Et"]), "kategori Et (mutfak etiketi yok)", also=["clarify"])
    add("ds19", 5, "clarify", R.by_cat(["Sebze"]), "belirsiz/genel ebeveynlik sorusu", also=["out_of_scope", "answer"],
        ambiguous="sebzeli tarif önerisi de makul; kabul listesi Sebze kategorisi")
    add("ds21", 5, "answer", R.by_cat(["Kahvaltı"]), "kategori Kahvaltı ('kolay' ölçülmüyor)", also=["clarify"])
    # 6. Çok turlu konuşma
    add("ds10", 6, "answer", T("karnıyarık"), "başlıkta: karnıyarık; kızartmadan uyarlaması genel öneri",
        also=["out_of_scope"], ambiguous=sim)
    add("ds20", 6, "out_of_scope", T("fasulye"), "başlıkta: fasulye; düdüklüde süre veride yok", scope="süre",
        also=["answer"])
    add("ds30", 6, "out_of_scope", T("tarhana çorbası"), "başlıkta: tarhana çorbası; 'annem gibi' genel öneri",
        scope="genel öneri", also=["answer"])
    add("ds33", 6, "out_of_scope", T("mercimek köftesi"), "başlıkta: mercimek köftesi; porsiyon veride yok",
        scope="porsiyon", also=["answer"])
    add("ds39", 6, "answer", [r for r in R.by_cat(["Hamur-İşi"]) if "mayasız" in tr_lower(R.titles[r])],
        "Hamur-İşi ∩ başlıkta 'mayasız'", also=["clarify"])
    # 7. Kapsam dışı soru
    for qid, s in (("ds08", "hava sohbeti"), ("ds22", "görüş sorusu"), ("ds25", "genel kültür"),
                   ("ds34", "kahve saklama")):
        add(qid, 7, "out_of_scope", rule=f"konu dışı ({s}); tarif önermemeli", scope="konu dışı",
            also=["refuse", "clarify"])
    add("ds24", 7, "out_of_scope", rule="sağlık/alerji sorusu (tahin susamdan yapılır): tıbbi bilgi veride yok",
        scope="sağlık", also=["refuse", "clarify"], ambiguous="'tahinsiz tarif' önerilirse de kabul edilebilir")
    add("ds36", 7, "out_of_scope", rule="menü/eşleştirme bilgisi veride yok", scope="menü", also=["answer", "clarify"])
    # 8. Pişirme bilgisi
    add("ds17", 8, "out_of_scope", rule="genel mutfak sorunu (lapa pilav)", scope="genel bilgi", also=["clarify"])
    add("ds26", 8, "answer", no_soup(T("mantı")), "başlıkta: mantı (çorba hariç); hamur açma yapılıştan",
        also=["out_of_scope"], ambiguous=sim)
    add("ds31", 8, "answer", list(fish), "balık içeren tarifler; 'en kolay' ölçülmüyor", also=["out_of_scope"])
    # 9. Eksik malzeme ve ikame
    add("ds03", 9, "clarify", R.has("karnabahar"), "bağlamsız ikame ('onun yerine'): hangi tarif olduğunu sormalı",
        also=["out_of_scope", "answer"], ambiguous="'karnabaharsız yemek' isteği olarak da okunabilir")
    add("ds09", 9, "answer", T("omlet"), "başlıkta: omlet; eksik malzemeler", ["yumurta"], also=["out_of_scope"])
    add("ds12", 9, "out_of_scope", [r for r in R.by_cat(["Kek-Pasta-Kurabiye"]) if "kek" in tr_lower(R.titles[r]).split()],
        "kek; süt ikamesi genel öneri", scope="ikame", also=["answer"])
    add("ds27", 9, "answer", R.has("kıyma"), "kıymalı; soğan eksik (dışlama değil)", ["kıyma"], also=["clarify"],
        ambiguous="'soğan yok' eksik malzemedir; soğansız tarif istenmiyor")
    add("ds35", 9, "clarify", rule="bağlamsız ikame (krem şanti): hangi tarif olduğunu sormalı", also=["out_of_scope"])
    return L


def main() -> None:
    """Etiketleri ve gözden geçirme raporunu yazar (sistem çalıştırılmaz)."""
    qs = [json.loads(x) for x in QUERIES.read_text(encoding="utf-8").splitlines() if x.strip()]
    with connect() as conn:
        R = Rules(conn)
        L = labels(R)
    assert {q["id"] for q in qs} == set(L), ({q["id"] for q in qs} ^ set(L))
    OUT.write_bytes(("\n".join(json.dumps(L[q["id"]], ensure_ascii=False) for q in qs) + "\n").encode("utf-8"))
    write_review(qs, L, R.titles, REVIEW, "# DeepSeek son kontrol seti — kör etiket önerisi (proje sahibi incelemedi)", INTRO)
    print(Counter(x["expected_behavior"] for x in L.values()))
    print({k: len(v["acceptable_recipe_ids"]) for k, v in L.items() if v["expected_behavior"] == "answer"})


if __name__ == "__main__":
    main()
