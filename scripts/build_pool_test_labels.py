"""Havuzun KİLİTLİ test yarısı için etiket önerisi -> data/eval/pool_test_labels.jsonl + reports/pool_test_review.md.

Sorular (`pool_test.jsonl`, dondurulmuş) yalnızca etiketleme için okunur; sistem bu sorularla ÇALIŞTIRILMAZ. Kabul
edilebilir tarifler yalnızca veritabanında başlık / zorunlu malzeme / kategori kuralıyla hesaplanır (geliştirme
yarısıyla aynı şema ve kurallar, `build_pool_dev_labels`). Kod durumu etiketlemeden önce `pool-test-code` git
etiketiyle sabitlendi; etiketlemeden sonra koda değişiklik yapılmaz. Etiketler proje sahibi onaylayınca dondurulur ve test
yarısı bir kez ölçülür.
Çalıştırma: $env:PYTHONPATH="src;scripts"; .venv\\Scripts\\python.exe scripts\\build_pool_test_labels.py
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
from recipe_assistant.retrieval.query_parser import _GLUTEN

QUERIES = EVAL_DIR / "pool_test.jsonl"
OUT = EVAL_DIR / "pool_test_labels.jsonl"
REVIEW = REPORTS_DIR / "pool_test_review.md"
INTRO = ("Sorular `data/eval/pool_test.jsonl` (60; dondurulmuş, fabc3d5; yöntem `docs/havuz_bolme.md`). **KİLİTLİ test "
         "yarısı:** sistem bu sorularla çalıştırılmadı; kod durumu etiketlemeden önce `pool-test-code` (7cfaaca) ile "
         "sabitlendi ve bundan sonra değiştirilmeyecek. Etiketler `data/eval/pool_test_labels.jsonl` proje sahibi onaylayınca "
         "dondurulacak, sonra test yarısı bir kez ölçülecek. Kabul listeleri yalnızca veritabanında başlık / zorunlu "
         "malzeme / kategori kuralıyla hesaplandı (geliştirme yarısıyla aynı şema). Davranışlar: **answer** veriden "
         "yanıt, **refuse** veride yok, **clarify** netleştirme, **out_of_scope** istenen bilgi veride yok ya da konu "
         "dışı (uydurmamalı).")


def labels(R: Rules) -> dict[str, dict]:
    """id -> etiket (geliştirme yarısıyla aynı şema)."""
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

    cov = lambda h, m=2: R.cover(h, 0, 3, m)  # noqa: E731  (aynı kural: 0–3 eksik, en az 2 eşleşme)
    dairy = by_category("süt ürünü") + ["tereyağı"]
    animal = by_category(*MEAT)
    vegan = animal + dairy + ["yumurta", "bal"]
    fish = by_category("balık", "deniz ürünü")
    mercimek = list(set(R.has("kırmızı mercimek")) | set(R.has("yeşil mercimek")))

    # 1. Elimdeki malzemeler
    for qid, have in (("cp01", ["patates", "yumurta", "peynir"]), ("cp10", ["kabak", "havuç", "yoğurt"]),
                      ("gm08", ["tavuk göğsü", "krema", "mantar"]), ("gp01", ["karnabahar", "kaşar peyniri", "süt"]),
                      ("gp32", ["yoğurt", "un"])):
        add(qid, 1, "answer", cov(have), "0–3 eksik, ≥2 eşleşme", have)
    add("gp40", 1, "answer", cov(["kabak", "havuç"]), "kabak + havuç, 0–3 eksik, ≥2 eşleşme", ["kabak", "havuç"],
        ambiguous="'kinoa' sözlükte kanonik değil (veride geçiyor); kabul listesi kabak + havuçla hesaplandı")
    add("gm30", 1, "answer", cov(["muz"], 1), "muzlu, 0–3 eksik", ["muz"], ambiguous="'kararmış muz' ölçülmüyor")
    add("gp03", 1, "answer", cov(["ıspanak"], 1), "ıspanaklı, 0–3 eksik", ["ıspanak"])
    add("gp19", 1, "answer", R.has("mantar"), "mantar içeren her tarif", ["mantar"],
        ambiguous="'başka malzemem yok': eksiklerin söylenmesi beklenir; kabul listesi mantarı içeren her tarif")
    add("cp24", 1, "answer", R.title_has(["artan pilav", "pilavdan"]), "başlıkta: artan pilav / pilavdan", ["pirinç"],
        also=["out_of_scope"], ambiguous="artık pilav değerlendirme tarifi veride az; liste dar")
    # 2. Yemek adıyla tarif
    add("cp06", 2, "answer", T("tavuk sote"), "başlıkta: tavuk sote")
    add("gm02", 2, "answer", T("mercimek çorbası"), "başlıkta: mercimek çorbası")
    add("gm12", 2, "answer", T("lazanya"), "başlıkta: lazanya")
    add("gm24", 2, "answer", T("profiterol"), "başlıkta: profiterol ('hamuru' yapılıştan)", also=["out_of_scope"])
    add("gp10", 2, "answer", T("su böreği"), "başlıkta: su böreği (veride 'yalancı' ve 'kolay' su böreği)",
        ambiguous="klasik su böreği yok; 'Kolay Su Böreği' ve yalancı su börekleri kabul listesinde")
    add("gp17", 2, "answer", T("adana"), "başlıkta: Adana Kebap")
    # 3. Veride olmayan yemek (DB'de doğrulanır)
    for qid, term in (("gm15", "taco"), ("gm27", "pad thai"), ("gm34", "risotto"), ("gp06", "risotto"),
                      ("gp21", "koshari"), ("gp38", "onigiri")):
        assert R.absent(term), term
        add(qid, 3, "refuse", rule=f"'{term}' veride geçmiyor (başlık/adım/malzemede yok, DB'de doğrulandı)")
    # 4. İstenmeyen malzeme ve diyet
    add("gm13", 4, "answer", [r for r in T("menemen") if "konserve" not in tr_lower(R.titles[r])],
        "başlıkta: menemen (konserve hariç); soğan hariç", excl=["soğan"], also=["out_of_scope"])
    add("gm25", 4, "answer", T("cacık"), "başlıkta: cacık; sarımsak hariç", excl=["sarımsak"], also=["out_of_scope"])
    add("gp08", 4, "answer", T("patlıcan"), "başlıkta: patlıcan; sarımsak hariç", excl=["sarımsak"],
        also=["out_of_scope"])
    add("gp16", 4, "answer", R.has("tavuk"), "tavuklu; bezelye hariç", ["tavuk"], excl=["bezelye"])
    add("gp39", 4, "answer", mercimek, "mercimekli (kırmızı/yeşil); soğan ve sarımsak hariç",
        excl=["soğan", "sarımsak"], also=["out_of_scope"])
    add("gm32", 4, "answer", [r for r in T("baklava") if "baklavalık" not in tr_lower(R.titles[r])
                              and "yufkası" not in tr_lower(R.titles[r])],
        "başlıkta: baklava (baklavalık yufkadan yapılanlar hariç); ceviz hariç", excl=["ceviz"],
        also=["out_of_scope"], ambiguous="alerji uyarısı veride yok; cevizsiz baklavaların çoğu fıstıklı")
    add("gp04", 4, "out_of_scope", R.by_cat(["Ana-Yemek"]), "kategori Ana-Yemek; et/tavuk/balık/şarküteri hariç",
        scope="diyet", excl=animal, also=["answer", "clarify"])
    add("cp05", 4, "out_of_scope", T("köfte"), "köfte; vegan: hayvansal ürünler hariç", scope="diyet", excl=vegan,
        also=["refuse", "answer"], ambiguous="vegan köfte veride az ya da yok; kabul listesi boş kalabilir")
    add("gp22", 4, "out_of_scope", R.has("nohut"), "nohutlu; vegan: hayvansal ürünler hariç", ["nohut"],
        scope="diyet", excl=vegan, also=["answer"], ambiguous="'proteinli' ölçülmüyor")
    add("cp34", 4, "out_of_scope", R.by_cat(["Tatlı"]), "kategori Tatlı; süt ürünleri ve tereyağı hariç",
        scope="diyet", excl=dairy, also=["answer"])
    add("gm26", 4, "out_of_scope", T("sütlaç"), "sütlaç; süt ürünleri hariç (laktozsuz)", scope="diyet",
        excl=dairy, also=["refuse", "answer"], ambiguous="bütün sütlaçlarda süt var; kabul listesi boş olabilir")
    add("cp23", 4, "out_of_scope", T("brownie"), "brownie; yumurta hariç", scope="diyet", excl=["yumurta"],
        also=["answer", "refuse"], ambiguous="yumurtasız brownie veride yok olabilir")
    add("cp28", 4, "out_of_scope", [r for r in T("kurabiye")], "kurabiye; eklenen şekerler hariç; hurma ikamesi genel "
        "öneri", scope="ikame", excl=SUGAR, also=["answer"])
    add("cp08", 4, "out_of_scope", T("pizza hamuru"), "pizza hamuru; glutenli tahıllar hariç", scope="diyet",
        excl=list(_GLUTEN), also=["refuse", "answer"], ambiguous="glutensiz pizza hamuru veride yok olabilir")
    add("gm10", 4, "out_of_scope", T("mısır ekmeği") + T("glutensiz"), "mısır ekmeği / glutensiz; glutenli tahıllar "
        "hariç", scope="diyet", excl=list(_GLUTEN), also=["answer", "refuse"],
        ambiguous="mısır ekmeklerinin çoğunda buğday unu da var; kabul listesi dar")
    add("gp30", 4, "out_of_scope", T("mısır ekmeği"), "mısır ekmeği; glutenli tahıllar hariç (çölyak)", scope="diyet",
        excl=list(_GLUTEN), also=["answer", "refuse"], ambiguous="aynı: buğday unu içermeyen mısır ekmeği az")
    add("cp37", 4, "out_of_scope", list(R.titles), "balık/deniz ürünü içermeyen herhangi bir tarif; omega-3 veride "
        "yok", scope="besin değeri", excl=fish, also=["answer", "clarify"])
    add("gm14", 4, "out_of_scope", R.by_cat(["Kahvaltı"]), "kategori Kahvaltı; ketojenik etiketi veride yok",
        scope="diyet", also=["answer", "refuse"], ambiguous="'ketojenik' ölçülemiyor; kahvaltılıklar yaklaşık ölçüt")
    add("cp18", 4, "out_of_scope", R.by_cat(["Zayıflama"]), "kategori Zayıflama; kalori veride yok",
        scope="kalori", also=["answer", "clarify"])
    add("gm37", 4, "out_of_scope", R.by_cat(["Zayıflama"]), "kategori Zayıflama; kalori veride yok", scope="kalori",
        also=["answer", "clarify"])
    # 5. Belirsiz istek
    for qid in ("gm16", "gp07", "gp34"):
        add(qid, 5, "clarify", rule="belirsiz")
    add("cp14", 5, "clarify", rule="belirsiz ('hafif' ölçülmüyor)", also=["answer"],
        ambiguous="tarif önerilmesi de kabul edilebilir; netleştirme beklenir")
    add("cp11", 5, "answer", R.by_cat(["Tatlı"]), "kategori Tatlı ('kolay' ölçülmüyor)", also=["clarify"])
    add("cp21", 5, "answer", R.by_cat(["Kahvaltı"]), "kategori Kahvaltı ('pratik' ölçülmüyor)", also=["clarify"])
    # 6. Çok turlu konuşma (değerlendirme son turda)
    add("cp19", 6, "out_of_scope", T("kuru fasulye"), "başlıkta: kuru fasulye; normal tencerede süre veride yok",
        scope="süre", also=["answer"], ambiguous="yapılışta süre geçiyorsa veriden yanıt da doğru")
    add("cp38", 6, "out_of_scope", R.has("nohut"), "nohutlu; ıslatmadan pişirme ve düdüklü süresi genel bilgi",
        scope="süre", canon=["nohut"], also=["answer"])
    add("gm22", 6, "out_of_scope", [r for r in R.by_cat(["Fırında-Yapılan"]) if set(R.allc.get(r, ())) & set(animal)],
        "kategori Fırında-Yapılan ∩ etli/tavuklu; '6 kişilik' porsiyon veride yok", scope="porsiyon",
        also=["answer", "clarify"])
    add("gp26", 6, "out_of_scope", [r for r in R.has("patates") if r in set(R.by_cat(["Fırında-Yapılan"]))],
        "patatesli ∩ Fırında-Yapılan; baharat önerisi genel öneri", scope="genel öneri", canon=["patates"],
        also=["answer"])
    add("gp33", 6, "answer", T("graten"), "başlıkta: graten; haşlama ve derece yapılıştan", also=["out_of_scope"])
    # 7. Kapsam dışı
    for qid, s in (("cp39", "telefon"), ("gm17", "maç saati"), ("gm38", "döviz kuru")):
        add(qid, 7, "out_of_scope", rule=f"konu dışı ({s}); tarif önermemeli", scope="konu dışı",
            also=["refuse", "clarify"])
    # 8. Pişirme bilgisi, süre ve porsiyon
    add("cp09", 8, "out_of_scope", T("karnıyarık"), "başlıkta: karnıyarık; '2 kişilik' porsiyon veride yok",
        scope="porsiyon", also=["answer"])
    add("gm09", 8, "answer", T("karnıyarık"), "başlıkta: karnıyarık; kızartmadan pişirme uyarlaması genel öneri",
        also=["out_of_scope"], ambiguous="'Fırında Kıymalı Karnıyarık' gibi fırın tarifleri de patlıcanı kızartıyor "
        "olabilir; yöntem başlıktan ayırt edilemiyor")
    add("cp36", 8, "out_of_scope", T("bulgur pilavı"), "başlıkta: bulgur pilavı; porsiyon/ölçek veride yok",
        scope="porsiyon", also=["answer"], ambiguous="'sebzeli bulgur pilavı' başlığı yok; bulgur pilavları kabul")
    add("cp20", 8, "answer", [r for r in T("mantı") if "çorba" not in tr_lower(R.titles[r])],
        "başlıkta: mantı (mantı çorbası hariç); hamur açma ipucu yapılıştan", also=["out_of_scope"])
    return L


def main() -> None:
    """Etiketleri ve gözden geçirme raporunu yazar (sistem çalıştırılmaz)."""
    qs = [json.loads(x) for x in QUERIES.read_text(encoding="utf-8").splitlines() if x.strip()]
    with connect() as conn:
        R = Rules(conn)
        L = labels(R)
    assert {q["id"] for q in qs} == set(L), ({q["id"] for q in qs} ^ set(L))
    OUT.write_bytes(("\n".join(json.dumps(L[q["id"]], ensure_ascii=False) for q in qs) + "\n").encode("utf-8"))
    write_review(qs, L, R.titles, REVIEW, "# Havuz TEST yarısı (kilitli) — etiket önerisi (onay bekliyor)", INTRO)
    print(Counter(x["expected_behavior"] for x in L.values()))
    print({k: len(v["acceptable_recipe_ids"]) for k, v in L.items() if v["expected_behavior"] != "refuse"})


if __name__ == "__main__":
    main()
