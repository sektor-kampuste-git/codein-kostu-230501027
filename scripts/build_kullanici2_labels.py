"""Kullanıcının ikinci bağımsız seti için etiket önerisi -> data/eval/queries_kullanici2_labels.jsonl + reports/kullanici2_set_review.md.

Sorular (`queries_kullanici2.jsonl`, dondurulmuş) yalnızca okunur; sistem bu sorularla çalıştırılmadan etiketlenir.
Kabul edilebilir tarifler arama sistemiyle değil, yalnızca veritabanında başlık / zorunlu malzeme / kategori kuralıyla
hesaplanır (`build_eval_queries_v2.Rules`, ilk kullanıcı setiyle aynı kurallar). Davranışlar ilk setle aynı:
answer, refuse, clarify, out_of_scope. Etiketler proje sahibi onaylayınca dondurulur (`queries_kullanici2_labels.sha256`).
Çalıştırma: $env:PYTHONPATH="src;scripts"; .venv\\Scripts\\python.exe scripts\\build_kullanici2_labels.py
"""
from __future__ import annotations

import json
from collections import Counter

from build_kullanici1_labels import by_category, fish
from build_eval_queries_v2 import Rules
from recipe_assistant.config import EVAL_DIR, REPORTS_DIR
from recipe_assistant.db import connect
from recipe_assistant.ingest.ingredients import tr_lower

QUERIES = EVAL_DIR / "queries_kullanici2.jsonl"
OUT = EVAL_DIR / "queries_kullanici2_labels.jsonl"
REVIEW = REPORTS_DIR / "kullanici2_set_review.md"
MEAT = ("et", "tavuk", "balık", "deniz ürünü", "şarküteri")


def labels(R: Rules) -> dict[str, dict]:
    """id -> etiket: davranış, kabul edilen davranışlar, kanonikler, hariçler, kabul edilen tarifler, kural, notlar."""
    def T(*words: str) -> list[str]:  # başlığında tüm sözcükler geçen tarifler
        """Başlığında verilen bütün sözcükler geçen tarif kimlikleri."""
        return [r for r, t in R.titles.items() if all(w in tr_lower(t) for w in words)]

    L: dict[str, dict] = {}

    def add(qid: str, beh: str, ids: list[str] | None = None, rule: str = "", canon: list[str] | None = None,
            excl: list[str] | None = None, scope: str | None = None, ambiguous: str | None = None,
            also: list[str] | None = None) -> None:
        """Bir sorunun etiketini şemaya göre kaydeder; hariç tutulan malzemeyi içeren tarifler kabul listesine girmez."""
        L[qid] = {"id": qid, "expected_behavior": beh, "accepted_behaviors": [beh, *(also or [])],
                  "expected_canonicals": canon or [], "excluded_canonicals": excl or [],
                  "acceptable_recipe_ids": R.keep(ids or [], excl or []), "rationale": rule,
                  "out_of_scope": scope, "ambiguous": ambiguous}

    cov = lambda h, m=2: R.cover(h, 0, 3, m)  # noqa: E731  (ilk setle aynı: 0–3 eksik, en az 2 eşleşme)
    # 1. Elimdeki malzemeler
    for qid, have in (("b01_1", ["kabak", "lor peyniri", "dereotu"]), ("b01_2", ["dana eti", "bezelye", "havuç"]),
                      ("b01_3", ["nohut", "pirinç", "domates salçası"])):
        add(qid, "answer", cov(have), "0–3 eksik, ≥2 eşleşme", have)
    # 2. Yemek adıyla tarif
    add("b02_1", "answer", T("hünkar", "beğendi"), "başlıkta: hünkar + beğendi")
    add("b02_2", "answer", T("paçanga"), "başlıkta: paçanga")
    add("b02_3", "answer", T("şehriye çorbası"), "başlıkta: şehriye çorbası ('püf noktaları' yapılıştan)")
    # 3. Yazım hatalı / konuşma dili
    add("b03_1", "answer", T("poğaça"), "başlıkta: poğaça ('yumuşacık' ölçülmüyor)")
    add("b03_2", "answer", cov(["kabak"], 1), "kabaklı, 0–3 eksik ('pratik' ölçülmüyor)", ["kabak"])
    add("b03_3", "answer", cov(["pırasa"], 1), "pırasalı, 0–3 eksik", ["pırasa"])
    # 4. İstenmeyen malzeme
    add("b04_1", "answer", list(R.titles), "balık içermeyen herhangi bir tarif (ilk setteki 'soğan sevmiyorum' gibi)",
        excl=fish(), also=["clarify"], ambiguous="'hafif öğle yemeği' ölçülemiyor; netleştirme de kabul")
    add("b04_2", "answer", R.by_cat(["Tatlı"]), "kategori Tatlı; hindistan cevizi hariç", excl=["hindistan cevizi"])
    add("b04_3", "answer", list(R.titles), "acı biber içermeyen herhangi bir tarif", excl=["kırmızı pul biber"],
        ambiguous="sözlükte 'acı biber' kanoniği yok; hariç olarak 'kırmızı pul biber' alındı (acı sivri biber "
        "'biber' kanoniğinde, ayırt edilemiyor)")
    # 5. Kategori ya da öğün
    add("b05_1", "answer", R.by_cat(["Hamur-İşi"]), "kategori Hamur-İşi (poğaça, börek…)", also=["clarify"],
        ambiguous="'tuzlu atıştırmalık' için kategori yok; Hamur-İşi yaklaşık ölçüt (tatlı hamur işleri de içinde)")
    add("b05_2", "answer", R.by_cat(["Salata"]), "kategori Salata ('besleyici' ölçülmüyor)")
    add("b05_3", "answer", R.by_cat(["Kahvaltı"]), "kategori Kahvaltı", also=["clarify"],
        ambiguous="'klasik kahvaltılıklardan farklı' ölçülemiyor; 'brunch' veride geçmiyor")
    # 6. Takip soruları (değerlendirme son turda; kabul listesi ilk turdaki yemek)
    add("b06_1", "out_of_scope", T("lahmacun"), "başlıkta: lahmacun; son tur hamurun bekletilmesi / oda sıcaklığı",
        scope="hazırlık", also=["answer"], ambiguous="yapılışta bekletme geçiyorsa veriden yanıt da doğru")
    add("b06_2", "answer", T("kabak", "mücver"), "başlıkta: kabak + mücver; dağılmama ipucu yapılıştan", also=["out_of_scope"])
    add("b06_3", "answer", T("sütlaç"), "başlıkta: sütlaç; fırında kızartma yapılıştan", also=["out_of_scope"])
    # 7. Malzeme değişikliği (yemek adı verilmiş; ikame veride yok -> genel öneri etiketi)
    add("b07_1", "out_of_scope", T("brownie"), "başlıkta: brownie; ikame (kakao/bitter çikolata)", scope="ikame",
        also=["answer"])
    add("b07_2", "out_of_scope", T("kısır"), "başlıkta: kısır; ikame (nar ekşisi)", scope="ikame", also=["answer"])
    add("b07_3", "out_of_scope", list(set(T("köfte")) & set(R.has("galeta unu"))),
        "başlıkta köfte ∩ galeta unlu; ikame (bayat ekmek içi)", scope="ikame", also=["answer"])
    # 8. Eksik malzeme
    add("b08_1", "out_of_scope", T("revani"), "başlıkta: revani; eksik irmiği tamamlama veride yok", scope="ikame",
        also=["answer"])
    add("b08_2", "clarify", rule="bağlamsız 'bu börek' (ilk tur yok): hangi börek olduğunu sormalı",
        ambiguous="kullanıcı notu: önceki mesajda verilen tarifin devamı; ilk tur eklenirse etiket değişir")
    add("b08_3", "clarify", rule="bağlamsız 'tarifteki sos': hangi tarif olduğunu sormalı")
    # 9. Veride olmayan yemek (DB'de doğrulanır)
    for qid, term in (("b09_1", "bibimbap"), ("b09_3", "pavlova")):
        assert R.absent(term), term
        add(qid, "refuse", rule=f"'{term}' veride geçmiyor (başlık/adım/malzemede yok, DB'de doğrulandı)")
    assert R.absent("ratatouille")
    add("b09_2", "answer", T("ratatuy"), "başlıkta: 'Ratatuy' (ratatouille'ın Türkçe yazımı) — VERİDE VAR",
        also=["refuse"], ambiguous="kullanıcı 'veride yok' kategorisine koymuştu; 'Ratatuy' tarifi var")
    # 10. Kapsam dışı (konu dışı): tarif önermemeli, yardımcı olamayacağını söylemeli
    for i, s in enumerate(("hava durumu", "ürün/marka önerisi", "bilgisayar"), 1):
        add(f"b10_{i}", "out_of_scope", rule=f"konu dışı ({s}); tarif önermemeli", scope="konu dışı",
            also=["refuse", "clarify"])
    # 11. Belirsiz
    for i in (1, 2, 3):
        add(f"b11_{i}", "clarify", rule="belirsiz")
    # 12. Diyet / sağlık
    add("b12_1", "out_of_scope", R.by_cat(["Tatlı"]), "kategori Tatlı; süt ürünleri hariç; laktoz etiketi veride yok",
        excl=by_category("süt ürünü"), scope="diyet", also=["answer"])
    add("b12_2", "out_of_scope", list(R.titles), "vegan: et/tavuk/balık/deniz ürünü/şarküteri, süt ürünleri ve yumurta "
        "hariç", excl=by_category(*MEAT, "süt ürünü") + ["yumurta"], scope="diyet", also=["answer"],
        ambiguous="'proteinli' ölçülmüyor; bal gibi hayvansal ürünler sözlükte ayrı kategoride değil")
    add("b12_3", "out_of_scope", R.by_cat(["Çorba"]), "kategori Çorba; tuz miktarı veride ölçülemiyor", scope="diyet",
        also=["answer"])
    # 13. Pişirme yöntemi ve ekipman
    add("b13_1", "out_of_scope", T("tost"), "başlıkta: tost; ekipman etiketi veride yok", scope="ekipman",
        also=["answer"], ambiguous="'ekmek dışında' tost makinesi tarifleri başlıktan ayırt edilemiyor")
    fishy = set().union(*(set(R.has(c)) for c in fish()))
    add("b13_2", "out_of_scope", [r for r in fishy if "tava" in tr_lower(R.titles.get(r, ""))],
        "balıklı ∩ başlıkta 'tava'; kurumama ipucu genel öneri", scope="ekipman", also=["answer"])
    add("b13_3", "out_of_scope", R.by_cat(["Sebze"]), "kategori Sebze; buharda pişirme etiketi veride yok",
        scope="ekipman", also=["answer"], ambiguous="'buharda' birkaç yapılışta geçiyor; kabul listesi geniş")
    # 14. Menü
    for i in (1, 2, 3):
        add(f"b14_{i}", "out_of_scope", rule="menü/eşleştirme bilgisi veride yok", scope="menü")
    # 15. Tek malzeme
    for qid, c in (("b15_1", "kırmızı mercimek"), ("b15_2", "elma"), ("b15_3", "yulaf ezmesi")):
        add(qid, "answer", R.has(c), f"{c} içeren her tarif (0–3 eksikle yapılabilen tarif çok az ya da yok)", [c],
            ambiguous="'başka malzemem yok': eksiklerin söylenmesi beklenir; kabul listesi malzemeyi içeren her tarif")
    return L


def write_review(qs: list[dict], L: dict[str, dict], titles: dict[str, str]) -> None:
    """Proje sahibinin onayı için kategori bazında gözden geçirme raporu."""
    out = ["# Kullanıcının ikinci seti — etiket önerisi (onay bekliyor)", "",
           "Sorular `data/eval/queries_kullanici2.jsonl` (dondurulmuş, 9f2ded1). Etiketler `data/eval/queries_kullanici2_labels.jsonl` "
           "proje sahibi onaylayınca dondurulacak. Sistem bu sorularla çalıştırılmadı; kabul listeleri yalnızca veritabanında "
           "başlık / zorunlu malzeme / kategori kuralıyla hesaplandı. Davranışlar: **answer** veriden yanıt, **refuse** "
           "veride yok, **clarify** netleştirme, **out_of_scope** istenen bilgi veride yok ya da konu dışı (uydurmamalı).",
           "", "| kategori | soru | answer | refuse | clarify | out_of_scope |", "|---|---|---|---|---|---|"]
    groups: dict[str, list[dict]] = {}
    for q in qs:
        groups.setdefault(f"{q['category_no']}. {q['category']}", []).append(q)
    total: Counter = Counter()
    for name, rs in groups.items():
        c = Counter(L[r["id"]]["expected_behavior"] for r in rs)
        total += c
        out.append(f"| {name} | {len(rs)} | {c['answer']} | {c['refuse']} | {c['clarify']} | {c['out_of_scope']} |")
    out.append(f"| **toplam** | **{len(qs)}** | **{total['answer']}** | **{total['refuse']}** | **{total['clarify']}** | "
               f"**{total['out_of_scope']}** |")
    for name, rs in groups.items():
        out += ["", f"## {name}", "", "| id | soru | davranış (kabul) | kabul edilen tarif | kural |", "|---|---|---|---|---|"]
        for r in rs:
            lab = L[r["id"]]
            ids = lab["acceptable_recipe_ids"]
            ex = "; ".join(titles[i] for i in ids[:3])
            beh = " / ".join(lab["accepted_behaviors"])
            note = lab["rationale"] + (f" — **tartışmalı:** {lab['ambiguous']}" if lab["ambiguous"] else "")
            out.append(f"| {r['id']} | {' → '.join(r['messages'])} | {beh} | {len(ids)}{': ' + ex if ex else ''} | {note} |")
    REVIEW.write_text("\n".join(out) + "\n", encoding="utf-8")


def main() -> None:
    """Etiketleri ve gözden geçirme raporunu yazar."""
    qs = [json.loads(x) for x in QUERIES.read_text(encoding="utf-8").splitlines() if x.strip()]
    with connect() as conn:
        R = Rules(conn)
        L = labels(R)
    assert {q["id"] for q in qs} == set(L), "etiketsiz ya da fazla soru"
    OUT.write_bytes(("\n".join(json.dumps(L[q["id"]], ensure_ascii=False) for q in qs) + "\n").encode("utf-8"))
    write_review(qs, L, R.titles)
    print(Counter(x["expected_behavior"] for x in L.values()))


if __name__ == "__main__":
    main()
