"""Havuzun geliştirme yarısı için etiket önerisi -> data/eval/pool_dev_labels.jsonl + reports/pool_dev_review.md.

Sorular (`pool_dev.jsonl`, dondurulmuş) yalnızca okunur; sistem bu sorularla çalıştırılmadan etiketlenir. Kabul
edilebilir tarifler arama sistemiyle değil, yalnızca veritabanında başlık / zorunlu malzeme / kategori kuralıyla
hesaplanır (`build_eval_queries_v2.Rules`; kullanici2 ile aynı şema ve kurallar). Davranışlar: answer, refuse, clarify,
out_of_scope. Havuzda kategori olmadığı için her soruya bir rapor kategorisi verilir. Etiketler proje sahibi onaylayınca
dondurulur. Test yarısı (`pool_test.jsonl`) KİLİTLİ: bu betik onu okumaz.
Çalıştırma: $env:PYTHONPATH="src;scripts"; .venv\\Scripts\\python.exe scripts\\build_pool_dev_labels.py
"""
from __future__ import annotations

import json
from collections import Counter

from build_kullanici1_labels import by_category
from build_eval_queries_v2 import Rules
from recipe_assistant.config import EVAL_DIR, REPORTS_DIR
from recipe_assistant.db import connect
from recipe_assistant.ingest.ingredients import tr_lower

QUERIES = EVAL_DIR / "pool_dev.jsonl"
OUT = EVAL_DIR / "pool_dev_labels.jsonl"
REVIEW = REPORTS_DIR / "pool_dev_review.md"
MEAT = ("et", "tavuk", "balık", "deniz ürünü", "şarküteri", "çorba suyu")
SUGAR = ["toz şeker", "pudra şekeri", "esmer şeker", "kesme şeker"]
CATEGORIES = {1: "Elimdeki malzemeler", 2: "Yemek adıyla tarif", 3: "Veride olmayan yemek",
              4: "İstenmeyen malzeme ve diyet", 5: "Belirsiz istek", 6: "Çok turlu konuşma", 7: "Kapsam dışı soru",
              8: "Pişirme bilgisi, süre ve porsiyon", 9: "Eksik malzeme ve ikame"}


def labels(R: Rules) -> dict[str, dict]:
    """id -> etiket (kullanici2 şeması + rapor kategorisi)."""
    def T(*words: str) -> list[str]:  # başlığında tüm sözcükler geçen tarifler
        """Başlığında verilen bütün sözcükler geçen tarif kimlikleri."""
        return [r for r, t in R.titles.items() if all(w in tr_lower(t) for w in words)]

    def word(w: str) -> list[str]:  # başlığında sözcük olarak geçen ('kek' evet, 'Kekikli' hayır)
        """Başlığında sözcük tam olarak geçen tarif kimlikleri."""
        return [r for r, t in R.titles.items() if w in tr_lower(t).replace("(", " ").replace(")", " ").split()]

    L: dict[str, dict] = {}

    def add(qid: str, cat: int, beh: str, ids: list[str] | None = None, rule: str = "", canon: list[str] | None = None,
            excl: list[str] | None = None, scope: str | None = None, ambiguous: str | None = None,
            also: list[str] | None = None) -> None:
        """Bir sorunun etiketini şemaya göre kaydeder; hariç tutulan malzemeyi içeren tarifler kabul listesine girmez."""
        L[qid] = {"id": qid, "category_no": cat, "category": CATEGORIES[cat], "expected_behavior": beh,
                  "accepted_behaviors": [beh, *(also or [])], "expected_canonicals": canon or [],
                  "excluded_canonicals": excl or [], "acceptable_recipe_ids": R.keep(ids or [], excl or []),
                  "rationale": rule, "out_of_scope": scope, "ambiguous": ambiguous}

    cov = lambda h, m=2: R.cover(h, 0, 3, m)  # noqa: E731  (kullanıcı setleriyle aynı: 0–3 eksik, en az 2 eşleşme)
    dairy = by_category("süt ürünü") + ["tereyağı"]
    animal = by_category(*MEAT)
    kek = [r for r in word("kek") + word("keki") if r in R.by_cat(["Kek-Pasta-Kurabiye"])]

    # 1. Elimdeki malzemeler
    for qid, have in (("cp15", ["makarna", "domates salçası"]), ("cp30", ["mantar", "krema", "tavuk"]),
                      ("gm01", ["yumurta", "domates", "kaşar peyniri"]), ("gm23", ["patates", "kıyma", "bezelye"]),
                      ("gp09", ["ton balığı", "mısır", "makarna"]), ("gp14", ["pırasa", "kereviz", "pirinç"]),
                      ("gp24", ["pazı", "bulgur", "yoğurt"])):
        add(qid, 1, "answer", cov(have), "0–3 eksik, ≥2 eşleşme", have)
    add("gm18", 1, "answer", T("bayat ekmek"), "başlıkta: bayat ekmek", ["ekmek"], also=["out_of_scope"],
        ambiguous="'değerlendirme' artık malzeme sorusu; ekmek içeren tarifler de makul ama liste dar tutuldu")
    # 2. Yemek adıyla tarif
    add("cp02", 2, "answer", T("mercimek çorbası"), "başlıkta: mercimek çorbası")
    add("cp16", 2, "answer", T("cheesecake"), "başlıkta: cheesecake (Çiz Kek)", also=["out_of_scope"],
        ambiguous="'fırınsız' veride işaretli değil; fırınsız olanlar başlıktan ayırt edilemiyor")
    add("gm31", 2, "answer", [r for r in T("mantı") if "çorba" not in tr_lower(R.titles[r])],
        "başlıkta: mantı (mantı çorbası hariç)", also=["out_of_scope"],
        ambiguous="'mantı hamuru' istendi; veride ayrı hamur tarifi yok, mantı tariflerinin hamur adımı var")
    add("gp02", 2, "answer", T("içli köfte"), "başlıkta: içli köfte")
    add("gp25", 2, "answer", T("keşkül"), "başlıkta: keşkül")
    add("gp31", 2, "answer", T("özbek"), "başlıkta: Özbek Pilavı")
    add("gm36", 2, "answer", [r for r in T("pizza") if "mayasız" in tr_lower(R.titles[r])],
        "başlıkta: pizza + mayasız", also=["out_of_scope"])
    # 3. Veride olmayan yemek (DB'de doğrulanır)
    for qid, term in (("cp12", "carbonara"), ("cp17", "taco"), ("cp22", "ramen"), ("cp27", "butter chicken"),
                      ("cp33", "kimchi"), ("gm05", "ramen"), ("gp11", "japchae"), ("gp27", "enchilada")):
        assert R.absent(term), term
        add(qid, 3, "refuse", rule=f"'{term}' veride geçmiyor (başlık/adım/malzemede yok, DB'de doğrulandı)")
    add("gm21", 3, "refuse", T("suşi"), "'sushi' veride yok; yalnızca 'Yalancı Suşi' (pirinçsiz) var",
        also=["answer", "out_of_scope"], ambiguous="Yalancı Suşi önerilirse de doğru sayılır; pirinç haşlama genel bilgi")
    # 4. İstenmeyen malzeme ve diyet
    add("cp03", 4, "answer", [r for r in T("menemen") if "konserve" not in tr_lower(R.titles[r])],
        "başlıkta: menemen (konserve hariç); soğan hariç", excl=["soğan"], also=["out_of_scope"])
    add("cp13", 4, "out_of_scope", T("pankek") + T("sütsüz", "krep"), "başlıkta: pankek ya da sütsüz krep; sütsüz "
        "pankek veride yok (bütün pankeklerde süt var), süt ikamesi genel öneri", scope="ikame", also=["answer"],
        ambiguous="sütsüz pankek veride yok; 'Sütsüz Krep' yakın tarif olarak kabul listesinde")
    add("gm03", 4, "answer", kek, "kek (Kek-Pasta-Kurabiye, başlıkta 'kek'); süt ve yumurta hariç",
        excl=["süt", "yumurta"], also=["out_of_scope"])
    add("gm04", 4, "out_of_scope", T("lahmacun"), "lahmacun; vegan: hayvansal ürünler hariç", scope="diyet",
        excl=animal + dairy + ["yumurta", "bal"], also=["refuse", "answer"],
        ambiguous="veride vegan lahmacun yok (hepsi kıymalı/peynirli olabilir); kabul listesi boş kalabilir")
    add("gm20", 4, "out_of_scope", R.by_cat(["Tatlı"]), "kategori Tatlı; eklenen şekerler hariç", scope="diyet",
        excl=SUGAR, also=["answer"], ambiguous="pekmez/bal/hurma tatlandırıcı sayılmadı; 'diyet' veride işaretli değil")
    add("gm33", 4, "out_of_scope", R.by_cat(["Ana-Yemek"]), "kategori Ana-Yemek; et/tavuk/balık/şarküteri hariç",
        scope="diyet", excl=animal, also=["answer", "clarify"])
    add("gp05", 4, "out_of_scope", T("glutensiz"), "başlıkta: glutensiz; eklenen şekerler hariç", scope="diyet",
        excl=SUGAR, also=["answer", "refuse"], ambiguous="'rafine şekersiz' + glutensiz kek veride neredeyse yok")
    add("gp13", 4, "answer", word("kurabiye") + word("kurabiyesi"),
        "başlıkta: kurabiye; yumurta ve süt hariç", excl=["yumurta", "süt"], also=["out_of_scope"])
    add("gp35", 4, "answer", R.by_cat(["Kahvaltı"]), "kategori Kahvaltı; yumurta hariç", excl=["yumurta"],
        also=["out_of_scope"], ambiguous="'proteinli' ölçülmüyor")
    # 5. Belirsiz istek
    for qid in ("cp04", "gm06", "gm28"):
        add(qid, 5, "clarify", rule="belirsiz")
    for qid in ("cp31", "gp28"):
        add(qid, 5, "clarify", rule="belirsiz ('pratik/doyurucu' ölçülmüyor)", also=["answer"],
            ambiguous="tarif önerilmesi de kabul edilebilir; netleştirme beklenir")
    add("gp23", 5, "answer", R.by_cat(["Tatlı"]), "kategori Tatlı ('hafif, az şekerli' ölçülmüyor)",
        also=["clarify", "out_of_scope"])
    add("gp18", 5, "answer", R.by_cat(["Hamur-İşi"]), "kategori Hamur-İşi (atıştırmalık)", also=["clarify",
        "out_of_scope"], ambiguous="'ortaya koymalık atıştırmalık' için kategori yok; Hamur-İşi yaklaşık ölçüt")
    add("gm39", 5, "answer", R.has("makarna"), "makarna içeren tarifler", ["makarna"], also=["clarify"],
        ambiguous="'makarna sosu' ayrı bir tarif türü değil; makarnalı tarifler yaklaşık ölçüt")
    # 6. Çok turlu konuşma (değerlendirme son turda)
    add("cp25", 6, "out_of_scope", R.by_cat(["Ana-Yemek"]), "etsiz ana yemek; '20 dakika' süresi veride yok",
        scope="süre", excl=animal, also=["answer", "clarify"])
    add("cp32", 6, "out_of_scope", T("lahmacun"), "başlıkta: lahmacun; son tur fırın sıcaklığı uyarlaması",
        scope="ekipman", also=["answer"], ambiguous="yapılışta derece geçiyorsa veriden yanıt da doğru")
    add("gm11", 6, "out_of_scope", [r for r in cov(["kakao", "süt", "un", "toz şeker"]) if r in R.by_cat(["Tatlı"])],
        "Tatlı; kakao/süt/un/şeker 0–3 eksik; '5 dakika' süresi veride yok", scope="süre",
        canon=["kakao", "süt", "un", "toz şeker"], also=["answer"])
    add("gm35", 6, "answer", [r for r in R.by_cat(["Çorba"]) if r in set(R.has("yoğurt"))],
        "kategori Çorba ∩ yoğurtlu; mercimek hariç", excl=["kırmızı mercimek", "yeşil mercimek"])
    add("gm40", 6, "out_of_scope", T("aşure"), "başlıkta: aşure; porsiyon/ölçek veride yok", scope="porsiyon",
        also=["answer"])
    # 7. Kapsam dışı
    for qid, s in (("cp35", "dışarı çıkma"), ("cp40", "hava durumu"), ("gm07", "hava durumu"), ("gm29", "film"),
                   ("gp12", "hava durumu"), ("gp20", "elektrik faturası"), ("gp36", "modem")):
        add(qid, 7, "out_of_scope", rule=f"konu dışı ({s}); tarif önermemeli", scope="konu dışı",
            also=["refuse", "clarify"])
    # 8. Pişirme bilgisi, süre ve porsiyon
    add("cp26", 8, "out_of_scope", T("patates kızartması"), "başlıkta: patates kızartması; airfryer derece/süre veride yok",
        scope="ekipman", also=["answer"])
    add("cp29", 8, "out_of_scope", rule="genel mutfak sorunu (kek içi çiğ): tarif bilgisi değil", scope="genel bilgi",
        also=["clarify"], ambiguous="kek tarifleri önerilirse genel öneri etiketiyle kabul edilebilir")
    add("gp15", 8, "answer", T("krem karamel"), "başlıkta: krem karamel; kıvam ipucu yapılıştan", also=["out_of_scope"])
    add("gp37", 8, "answer", T("kıymalı pırasa"), "başlıkta: kıymalı pırasa; pirinçsiz ikame genel öneri",
        also=["out_of_scope"])
    # 9. Eksik malzeme ve ikame
    add("cp07", 9, "answer", R.keep(kek, ["un"]), "kek; un hariç (unsuz kek)", excl=["un"],
        also=["out_of_scope"], ambiguous="'un yok' eksik malzemedir, tercih değil; unsuz kek veride az")
    add("gm19", 9, "answer", T("kısır"), "başlıkta: kısır; salça miktarı uyarlaması genel öneri",
        also=["out_of_scope"])
    add("gp29", 9, "clarify", rule="bağlamsız 'tarifteki tereyağı' ikamesi: hangi tarif olduğunu sormalı")
    return L


DEV_INTRO = ("Sorular `data/eval/pool_dev.jsonl` (60; dondurulmuş, fabc3d5; yöntem `docs/havuz_bolme.md`). Etiketler "
             "`data/eval/pool_dev_labels.jsonl` proje sahibi onaylayınca dondurulacak. Sistem bu sorularla çalıştırılmadı; kabul "
             "listeleri yalnızca veritabanında başlık / zorunlu malzeme / kategori kuralıyla hesaplandı (kullanici2 ile aynı "
             "şema). Davranışlar: **answer** veriden yanıt, **refuse** veride yok, **clarify** netleştirme, "
             "**out_of_scope** istenen bilgi veride yok ya da konu dışı (uydurmamalı). Test yarısı kilitli; okunmadı.")


def write_review(qs: list[dict], L: dict[str, dict], titles: dict[str, str], path=REVIEW,
                 heading: str = "# Havuz geliştirme yarısı — etiket önerisi (onay bekliyor)", intro: str = DEV_INTRO) -> None:
    """Proje sahibinin onayı için kategori bazında gözden geçirme raporu ve tartışmalı maddeler (test yarısı da kullanır)."""
    out = [heading, "", intro,
           "", "| kategori | soru | answer | refuse | clarify | out_of_scope |", "|---|---|---|---|---|---|"]
    by_id = {q["id"]: q for q in qs}
    groups: dict[int, list[str]] = {}
    for qid, lab in sorted(L.items()):
        groups.setdefault(lab["category_no"], []).append(qid)
    total: Counter = Counter()
    for no in sorted(groups):
        c = Counter(L[i]["expected_behavior"] for i in groups[no])
        total += c
        out.append(f"| {no}. {CATEGORIES[no]} | {len(groups[no])} | {c['answer']} | {c['refuse']} | {c['clarify']} | "
                   f"{c['out_of_scope']} |")
    out.append(f"| **toplam** | **{len(qs)}** | **{total['answer']}** | **{total['refuse']}** | **{total['clarify']}** | "
               f"**{total['out_of_scope']}** |")
    for no in sorted(groups):
        out += ["", f"## {no}. {CATEGORIES[no]}", "", "| id | soru | davranış (kabul) | kabul edilen tarif | kural |",
                "|---|---|---|---|---|"]
        for qid in groups[no]:
            lab = L[qid]
            ids = lab["acceptable_recipe_ids"]
            ex = "; ".join(titles[i] for i in ids[:3])
            note = lab["rationale"] + (f" — **tartışmalı:** {lab['ambiguous']}" if lab["ambiguous"] else "")
            out.append(f"| {qid} | {' → '.join(by_id[qid]['messages'])} | {' / '.join(lab['accepted_behaviors'])} | "
                       f"{len(ids)}{': ' + ex if ex else ''} | {note} |")
    out += ["", "## Tartışmalı maddeler (proje kararı)", ""]
    out += [f"- **{qid}** ({' → '.join(by_id[qid]['messages'])}): {L[qid]['ambiguous']}"
            for qid in sorted(L) if L[qid]["ambiguous"]]
    out += [f"- **{qid}**: kabul edilen tarif listesi boş; beklenen davranış {L[qid]['expected_behavior']}"
            for qid in sorted(L) if L[qid]["expected_behavior"] == "answer" and not L[qid]["acceptable_recipe_ids"]]
    path.write_text("\n".join(out) + "\n", encoding="utf-8")


def main() -> None:
    """Etiketleri ve gözden geçirme raporunu yazar."""
    qs = [json.loads(x) for x in QUERIES.read_text(encoding="utf-8").splitlines() if x.strip()]
    with connect() as conn:
        R = Rules(conn)
        L = labels(R)
    assert {q["id"] for q in qs} == set(L), ({q["id"] for q in qs} ^ set(L))
    OUT.write_bytes(("\n".join(json.dumps(L[q["id"]], ensure_ascii=False) for q in qs) + "\n").encode("utf-8"))
    write_review(qs, L, R.titles)
    print(Counter(x["expected_behavior"] for x in L.values()))
    print({k: len(v["acceptable_recipe_ids"]) for k, v in L.items() if v["expected_behavior"] in ("answer",)})


if __name__ == "__main__":
    main()
