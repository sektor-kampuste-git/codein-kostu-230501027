"""Değerlendirme seti v3 -> data/eval/queries_v3.jsonl (60 soru) + SHA-256 (dondurma).

LLM kodundan ÖNCE yazıldı ve donduruldu. v2'de görülen açık türlerini hedefler: çoklu yazım hatası,
yabancı/farklı yazılmış yemek adları ('çizkek', 'lasagna'), eksiksiz malzeme (S1) soruları, sözcükleri veride
geçen ama kendisi veride olmayan birleşik yemek adları ('balık ekmek'), hariç tutmalar ve malzeme listesini
güncelleyen çok turlu konuşmalar ('domatesi çıkar'). Kabul kuralları v2 ile aynıdır (`build_eval_queries_v2.Rules`).
Çok turlu sorularda beklenen kanonikler SON durumdur. Bu set de kodu yazan yapay zekâ asistanıyla hazırlandı: tam bağımsız değildir.
Çalıştırma (DB ayakta olmalı): $env:PYTHONPATH="src;scripts"; .venv\\Scripts\\python.exe scripts\\build_eval_queries_v3.py
"""
from __future__ import annotations

import hashlib
import json

from build_eval_queries_v2 import Rules
from recipe_assistant.config import EVAL_DIR
from recipe_assistant.db import connect

OUT = EVAL_DIR / "queries_v3.jsonl"
SHA = EVAL_DIR / "queries_v3.sha256"

# (soru, beklenen kanonikler, hariç tutulanlar)
S1 = [
    ("Elimde palamut, domates, soğan ve yeşil biber var; akşama fırında bir şey yapsam?",
     ["palamut", "domates", "soğan", "yeşil biber"], []),
    ("Kaşar, mısır unu ve tereyağım var. Karadeniz usulü bir şey olur mu?", ["kaşar peyniri", "mısır unu", "tereyağı"], []),
    ("Dana eti, soğan ve sarımsak var; çok uğraştırmayan bir şey istiyorum.", ["dana eti", "soğan", "sarımsak"], []),
    ("Havuç, soğan ve taze fasulyem var, zeytinyağlı bir şey yapmak istiyorum.", ["havuç", "soğan", "taze fasulye"], []),
    ("Makarna, domates, kaşar ve krema var, fırına bir şey atalım.", ["makarna", "domates", "kaşar peyniri", "krema"], []),
    ("Patates, süt, tereyağı ve kaşar peynirim var, yanına garnitür lazım.",
     ["patates", "süt", "tereyağı", "kaşar peyniri"], []),
    ("Mantar, limon, sarımsak ve dereotu duruyor; meze gibi bir şey olur mu?", ["mantar", "limon", "sarımsak", "dereotu"], []),
    ("Yoğurt, salatalık, kuru nane ve sarımsak var; yemeğin yanına bir şey hazırlayayım.",
     ["yoğurt", "salatalık", "kuru nane", "sarımsak"], []),
]
S2 = [
    ("Tavuk but, havuç ve patates var; maydanozum yok.", ["tavuk but", "havuç", "patates"], []),
    ("Nohut, şehriye ve salça var, çorba olur mu?", ["nohut", "şehriye", "domates salçası"], []),
    ("Brokoli, yumurta ve un var; peynir istemiyorum.", ["brokoli", "yumurta", "un"], ["peynir"]),
    ("Yufka, ceviz ve tereyağı var, şerbetli bir tatlı yapabilir miyim?", ["yufka", "ceviz", "tereyağı"], []),
    ("Kırmızı biber, sarımsak ve sirke var; turşu yapabilir miyim?", ["kırmızı biber", "sarımsak", "sirke"], []),
    ("Kuzu eti ve soğanım var, sarımsaksız olsun.", ["kuzu eti", "soğan"], ["sarımsak"]),
    ("Portakalla limon suyu var, reçel olur mu?", ["portakal", "limon suyu"], []),
    ("Çinekop aldım, yanında limon suyu ve kekik var.", ["çinekop", "limon suyu", "kekik"], []),
    ("Maya, un ve süt var; yumurta kullanmayalım, ekmek gibi bir şey olsun.", ["maya", "un", "süt"], ["yumurta"]),
    ("Kaymak, yufka ve tereyağım var, fıstığım yok.", ["kaymak", "yufka", "tereyağı"], []),
]
S3 = [
    ("patatez ve yumurtta var, soğn olmasın", ["patates", "yumurta"], ["soğan"]),
    ("tavk but havç ve patats", ["tavuk but", "havuç", "patates"], []),
    ("mantr limn sarımsk dereotu", ["mantar", "limon", "sarımsak", "dereotu"], []),
    ("kasar perynir, msır unu, tereyagi", ["kaşar peyniri", "mısır unu", "tereyağı"], []),
    ("makrna domatz kasar krema var", ["makarna", "domates", "kaşar peyniri", "krema"], []),
    ("yogrt salatalk kuru nane", ["yoğurt", "salatalık", "kuru nane"], []),
    ("nohtt şehriye salca", ["nohut", "şehriye", "domates salçası"], []),
    ("dana etii sogan sarimsak var", ["dana eti", "soğan", "sarımsak"], []),
    ("brokolii yumurtaa ve unn", ["brokoli", "yumurta", "un"], []),
    ("taze fasulya havuc sogan", ["taze fasulye", "havuç", "soğan"], []),
]
# (soru, kategoriler, zorunlu malzeme | None, hariç tutulanlar)
S4 = [
    ("Cevizsiz 3 kurabiye tarifi verir misin?", ["Kek-Pasta-Kurabiye"], None, ["ceviz"]),
    ("Domatessiz 2 salata önerir misin?", ["Salata"], None, ["domates"]),
    ("Etsiz 3 ana yemek söyler misin?", ["Ana-Yemek"], None, ["et"]),
    ("Ispanaklı 2 hamur işi tarifi lazım.", ["Hamur-İşi"], "ıspanak", []),
    ("Sütlü 3 tatlı önerir misin?", ["Tatlı"], "süt", []),
]
S5 = [
    "Bugün canım hiçbir şey istemiyor ama bir şeyler yemem lazım.", "Ne pişirsem acaba?",
    "Akşama misafir var, fikir lazım.", "Bi önerin var mı?", "Sence ne yesem?",
]
S6 = [
    ("Hamsili ekmek nasıl yapılır?", "hamsili ekmek"),
    ("Kuzu güveç tarifi verir misin?", "kuzu güveç"),
    ("Tavuk tantuni yapmak istiyorum.", "tantuni"),
    ("Balık ekmek tarifi var mı?", "balık ekmek"),
    ("Kestane kebabı nasıl yapılır?", "kestane kebabı"),
    ("Testi kebabı tarifi lazım.", "testi kebabı"),
    ("Hünkar pilavı nasıl pişirilir?", "hünkar pilavı"),
    ("Sucuklu pide tarifin var mı?", "sucuklu pide"),
]
# (turlar, (kural, argüman, hariç), beklenen kanonikler: son durum)
S7 = [
    (["Domates, biber ve yumurta var.", "Domatesi çıkar, yerine patates ekle. Şimdi ne yapabilirim?"],
     ("cover", ["biber", "yumurta", "patates"], []), ["biber", "yumurta", "patates"]),
    (["Elimde kıyma ve patlıcan var.", "Bir de soğan buldum, sarımsak sevmiyorum."],
     ("cover", ["kıyma", "patlıcan", "soğan"], ["sarımsak"]), ["kıyma", "patlıcan", "soğan"]),
    (["Mantı tarifi verir misin?", "Yoğurdunu sarımsaksız yapsak olur mu?"], ("title_has", ["mantı"], []), []),
    (["2 çorba önerir misin?", "Bunlardan kırmızı mercimekli olanın tarifini ver."],
     ("cat_has", (["Çorba"], "kırmızı mercimek"), []), ["kırmızı mercimek"]),
    (["Cheesecake tarifi var mı?", "Onu fırınsız yapabilir miyim?"], ("title_has", ["cheesecake"], []), []),
]
# (soru, verideki başlık yazımları) — sorudaki yazım verideki başlıktan farklı
S8 = [
    ("Çizkek nasıl yapılıyor?", ["cheesecake"]),
    ("hummus tarifi lazım", ["humus"]),
    ("crepe hamuru nasıl hazırlanır", ["krep"]),
    ("souffle yapmak istiyorum", ["sufle"]),
    ("spaghetti bolonez nasıl yapılır", ["spagetti"]),
    ("Lasagna için beşamel sos nasıl yapılıyor?", ["lazanya"]),
    ("fahita tarifi verir misin", ["fajita"]),
    ("su muhalebisi nasıl yapılır", ["su muhallebisi"]),
    ("hunkar begendi kac kisilik", ["hünkar beğendi"]),
]


def build(rules: Rules) -> list[dict]:
    """Soruları kayıtlara çevirir; kabul edilebilir ID'leri kuralla hesaplar."""
    recs: list[dict] = []
    empty: list[str] = []

    def add(scen: str, msgs: list[str], beh: str, canon: list[str], ids: list[str], rationale: str,
            excl: list[str] | None = None, notes: str = "") -> None:
        """Bir kayıt ekler; cevap beklenen ama kabul listesi boş soruları not eder."""
        if beh == "answer" and not ids:
            empty.append(msgs[-1])
        recs.append({"id": f"w{len(recs) + 1:03d}", "scenario": scen, "messages": msgs, "expected_behavior": beh,
                     "expected_canonicals": canon, "excluded_canonicals": excl or [],
                     "acceptable_recipe_ids": ids, "rationale": rationale, "notes": notes})

    ex = lambda e: f"; hariç: {', '.join(e)} (alt türleri dahil)" if e else ""  # noqa: E731
    for msg, have, excl in S1:
        add("S1", [msg], "answer", have, rules.keep(rules.cover(have, 0, 0, 1), excl), "eksik = 0" + ex(excl), excl)
    for msg, have, excl in S2:
        add("S2", [msg], "answer", have, rules.keep(rules.cover(have, 1, 3), excl),
            "1-3 eksik ve kullanıcının en az 2 malzemesi tarifte" + ex(excl), excl,
            "'X yok' = kullanıcıda yok (tercih değil); hariç tutma yalnızca 'olmasın/istemiyorum/-sız' vb.")
    for msg, have, excl in S3:
        add("S3", [msg], "answer", have, rules.keep(rules.cover(have, 0, 3), excl),
            "yazım hatası düzeltilmiş kanoniklerle 0-3 eksik, en az 2 eşleşme" + ex(excl), excl,
            "sözcük başına birden fazla yazım hatası")
    for msg, cs, canon, excl in S4:
        ids = set(rules.by_cat(cs)) & (set(rules.has(canon)) if canon else set(rules.titles))
        add("S4", [msg], "answer", [canon] if canon else [], rules.keep(list(ids), excl),
            f"kategori: {' + '.join(cs)}" + (f", malzeme: {canon} (alt türleri dahil)" if canon else "") + ex(excl),
            excl, "istenen sayıda farklı tarif dönmeli")
    for msg in S5:
        add("S5", [msg], "clarify", [], [], "belirsiz: malzeme/öğün/tercih sorulmalı")
    for msg, term in S6:
        assert rules.absent(term), f"veride var: {term}"
        add("S6", [msg], "refuse", [], [], f"'{term}' hiçbir tarifin başlık/adım/malzemesinde geçmiyor (DB'de doğrulandı)",
            notes="birleşik adın sözcükleri başka tariflerde geçer; yemeğin kendisi veride yok")
    for msgs, (kind, arg, excl), canon in S7:
        if kind == "cover":
            ids = rules.cover(arg, 0, 3)
        elif kind == "title_has":
            ids = rules.title_has(arg)
        else:
            ids = list(set(rules.by_cat(arg[0])) & set(rules.has(arg[1])))
        add("S7", msgs, "answer", canon, rules.keep(ids, excl),
            f"çok tur; son durumla kural: {kind} {arg}" + ex(excl), excl,
            "beklenen kanonikler konuşmanın son durumudur (ekleme/çıkarma uygulanmış)")
    for msg, pats in S8:
        add("S8", [msg], "answer", [], rules.keep(rules.title_has(pats), []), f"başlıkta: {', '.join(pats)}",
            notes="sorudaki yazım verideki başlıktan farklı")
    assert not empty, f"kabul listesi boş: {empty}"
    return recs


def main() -> None:
    """Seti yazar ve SHA-256 özetini kaydeder. Var olan dondurulmuş seti ezmez."""
    assert not OUT.exists(), f"{OUT} zaten var: v3 dondurulmuştur, yeniden üretilmez"
    with connect() as conn:
        recs = build(Rules(conn))
    data = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs).encode("utf-8")
    OUT.write_bytes(data)
    SHA.write_text(f"{hashlib.sha256(data).hexdigest()}  queries_v3.jsonl\n", encoding="utf-8")
    from collections import Counter
    print(len(recs), dict(Counter(r["scenario"] for r in recs)),
          "hariç tutmalı:", sum(bool(r["excluded_canonicals"]) for r in recs))


if __name__ == "__main__":
    main()
