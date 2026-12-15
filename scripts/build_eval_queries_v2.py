"""Bağımsız retrieval değerlendirme seti v2 -> data/eval/queries_v2.jsonl (60 soru) + SHA-256 (dondurma).

v1'den farklı ifade biçimleri: konuşma dili ve uzun cümleler, çekimli fiiller, birden fazla yazım hatası,
tarif adlarının farklı yazımları ('moussaka' -> musakka), veride olmayan ama sözcükleri veride geçen yemekler
('hamsili pilav', 'künefe'), hariç tutma soruları (`excluded_canonicals`, en az 8) ve kategori + malzeme karışık
sorular. Sorular sistem çalıştırılmadan, v1 düzeltmelerinden ÖNCE yazıldı. Kabul edilebilir ID'ler v1 ile aynı
kurallarla DB'den hesaplanır; hariç tutulan malzemeyi (alt türü dahil, herhangi bir satırda) içeren tarifler çıkarılır.
Set dondurulduktan sonra yeniden üretilmez; `queries_v2.sha256` değerlendirmede doğrulanır.
Çalıştırma (DB ayakta olmalı): $env:PYTHONPATH="src"; .venv\\Scripts\\python.exe scripts\\build_eval_queries_v2.py
"""
from __future__ import annotations

import hashlib
import json

import psycopg

from recipe_assistant.config import EVAL_DIR
from recipe_assistant.db import connect
from recipe_assistant.db.coverage import missing, required_sets
from recipe_assistant.ingest.ingredients import tr_lower
from recipe_assistant.retrieval.structured import ALL_CANONICALS_SQL

OUT = EVAL_DIR / "queries_v2.jsonl"
SHA = EVAL_DIR / "queries_v2.sha256"

# (soru, beklenen kanonikler, hariç tutulanlar)
S1 = [
    ("Buzdolabında ıspanak, yumurta ve beyaz peynir duruyor, bunlarla akşama bir şey çıkarabilir miyim?",
     ["ıspanak", "yumurta", "beyaz peynir"], []),
    ("patatesle yumurtam var sadece, hızlıca ne yapayım", ["patates", "yumurta"], []),
    ("Patlıcan, domates, biber ve soğanım var; sarımsak olmasın lütfen.", ["patlıcan", "domates", "biber", "soğan"],
     ["sarımsak"]),
    ("Domates, salatalık ve soğanla neler yapılır acaba?", ["domates", "salatalık", "soğan"], []),
    ("Yoğurt, havuç ve sarımsak var, yemeğin yanına koyacak bir şey arıyorum.", ["yoğurt", "havuç", "sarımsak"], []),
    ("Evde elma, tarçın, ceviz ve un kalmış, tereyağım bitti. Bunlarla bir şey olur mu?",
     ["elma", "tarçın", "ceviz", "un"], []),
    ("Lahana ile havuç var, yanına ne pişirsem?", ["lahana", "havuç"], []),
    ("Biraz kabağım, iki yumurtam ve unum var, ne hazırlarsın?", ["kabak", "yumurta", "un"], []),
]
S2 = [
    ("Somonum var, bir de limonla dereotu; fırında bir şey olur mu?", ["somon", "limon", "dereotu"], []),
    ("kabak ve havuçla ne pişiririm, soğan sevmiyorum", ["kabak", "havuç"], ["soğan"]),
    ("Tavuk göğsü, biber ve mantarım var ama krema istemiyorum.", ["tavuk göğsü", "biber", "mantar"], ["krema"]),
    ("Kuzu eti, patlıcan ve domates aldım; misafire güzel bir ana yemek lazım.", ["kuzu eti", "patlıcan", "domates"], []),
    ("Makarna ve ton balığı var, yanına mısır da ekleyebilirim.", ["makarna", "ton balığı", "mısır"], []),
    ("Lor peyniri, yumurta ve maydanozla kahvaltılık bir şey yapmak istiyorum.", ["lor peyniri", "yumurta", "maydanoz"], []),
    ("Bezelye, havuç ve patates var, etsiz bir yemek olsun.", ["bezelye", "havuç", "patates"], ["et"]),
    ("Kakao, süt ve şekerle pratik bir şeyler yapılır mı?", ["kakao", "süt", "toz şeker"], []),
    ("Pırasa ile kıymam var, akşam ne yapsam diye düşünüyorum.", ["pırasa", "kıyma"], []),
    ("Muz, bal ve ceviz var; şekersiz bir şey arıyorum.", ["muz", "bal", "ceviz"], ["toz şeker"]),
]
S3 = [
    ("ıspanakk yumurtta var", ["ıspanak", "yumurta"]),
    ("kymalı bişey yapcam patatez de var", ["kıyma", "patates"]),
    ("brokli ve yumurtta var", ["brokoli", "yumurta"]),
    ("mantr, sogn ve krma var", ["mantar", "soğan", "krema"]),
    ("sütt pirinçç ve şekr var sütlaç gibi bişey", ["süt", "pirinç", "toz şeker"]),
    ("kasar ve sucukk var tost harici ne olur", ["kaşar peyniri", "sucuk"]),
    ("nohud ve pirinc var", ["nohut", "pirinç"]),
    ("zeytınyağ, limon ve sarmsak var", ["zeytinyağı", "limon", "sarımsak"]),
    ("havuc ve yogurt ile meze yapcam", ["havuç", "yoğurt"]),
    ("kırmızı mercimekk ve havuc ile çorba", ["kırmızı mercimek", "havuç"]),
]
# (soru, kategoriler, zorunlu malzeme (alt türü dahil) | None, hariç tutulanlar)
S4 = [
    ("Tavuksuz 3 çorba önerir misin?", ["Çorba"], None, ["tavuk"]),
    ("Kıymalı 2 hamur işi tarifi verir misin?", ["Hamur-İşi"], "kıyma", []),
    ("Çikolatalı 3 kek ya da kurabiye önerebilir misin?", ["Kek-Pasta-Kurabiye"], "çikolata", []),
    ("Fırında yapılan, patatesli 2 yemek söyler misin?", ["Fırında-Yapılan"], "patates", []),
    ("Kahvaltı için yumurtasız 3 tarif lazım.", ["Kahvaltı"], None, ["yumurta"]),
]
S5 = [
    "Canım bir şey çekiyor ama ne olduğunu bilmiyorum.", "Hızlıca bir şeyler hazırlamam lazım.",
    "Yarın için ne hazırlasam?", "Aklım karıştı, bana bir öneride bulunur musun?", "Ne yapsam beğenilir?",
]
# (soru, veride hiçbir başlık/adım/malzemede geçmemesi gereken ifade)
S6 = [
    ("Künefe nasıl yapılır?", "künefe"),
    ("Hamsili pilav tarifi verir misin?", "hamsili pilav"),
    ("Etli ekmek yapmak istiyorum, tarifin var mı?", "etli ekmek"),
    ("Tulumba tatlısı nasıl yapılıyor?", "tulumba"),
    ("Muhammara tarifi lazım.", "muhammara"),
    ("Kabak çiçeği dolması nasıl yapılır?", "kabak çiçeği"),
    ("Macar gulaşı tarifi var mı?", "gulaş"),
    ("Tavuklu burrito yapabilir miyim, tarifi nedir?", "burrito"),
]
# (turlar, kural)
S7 = [
    (["Pilaki nasıl yapılıyor?", "Onu barbunyayla da yapabilir miyim?"], ("title_has", ["pilaki"], [])),
    (["Haydari tarifi verir misin?", "Süzme yoğurt yerine normal yoğurt olur mu?"], ("title_has", ["haydari"], [])),
    (["Elimde patlıcan ile domates var, ne yapabilirim?", "İlkinin tarifini yazar mısın?"],
     ("cover", ["patlıcan", "domates"], [])),
    (["2 tane tatlı önerir misin?", "Bunlardan sütsüz olanı hangisi?"], ("category", ["Tatlı"], ["süt"])),
    (["Mercimek köftesi nasıl yapılır?", "Bunun içine ne kadar bulgur gidiyor?"],
     ("title_has", ["mercimek köftesi"], [])),
]
# (soru, başlıkta aranacak veri yazımları) — sorudaki yazım çoğunlukla verideki yazımdan farklı
S8 = [
    ("Shakshuka tarifi var mı? Yumurtalı olanından.", ["şakşuka"]),
    ("Moussaka nasıl yapılıyor?", ["musakka"]),
    ("kruvazan hamuru nasıl hazırlanıyor", ["kruvasan"]),
    ("şnitzel tarifi lazım", ["şinitzel"]),
    ("mucver yapcam kac dakika kızartiyoruz", ["mücver"]),
    ("Lahmacun harcına neler giriyor?", ["lahmacun"]),
    ("iskender kebabın sosu nasıl yapılıyor", ["iskender"]),
    ("tiramisu için hangi peynir kullanılıyor", ["tiramisu"]),
    ("kazan dibi tatlısı nasıl yapılır", ["kazandibi"]),
]


class Rules:
    """Kabul edilebilir tarif kuralları (v2 ve v3 setleri ortak kullanır). İpucu adayları hiçbir listeye girmez."""

    def __init__(self, conn: psycopg.Connection) -> None:
        self.req = required_sets(conn)
        self.titles = dict(conn.execute("SELECT recipe_id, title FROM recipes WHERE NOT is_tip_candidate").fetchall())
        self.cats: dict[str, set[str]] = {}
        for rid, cat in conn.execute("SELECT recipe_id, category FROM recipe_categories").fetchall():
            self.cats.setdefault(rid, set()).add(cat)
        self.allc: dict[str, set[str]] = {}
        for rid, name, parent in conn.execute(ALL_CANONICALS_SQL).fetchall():
            self.allc.setdefault(rid, set()).update(x for x in (name, parent) if x)
        self.corpus = [tr_lower(" ".join(r)) for r in conn.execute(
            "SELECT title || ' ' || steps_text || ' ' || coalesce((SELECT string_agg(raw, ' ') FROM recipe_ingredients"
            " ri WHERE ri.recipe_id = r.recipe_id), '') FROM recipes r").fetchall()]

    def keep(self, ids: list[str], excl: list[str]) -> list[str]:
        """İpucu adayı olmayan ve hariç tutulan malzemeyi (alt türü dahil) içermeyen tarifler, sıralı."""
        return sorted(r for r in ids if r in self.titles and not set(excl) & self.allc.get(r, set()))

    def cover(self, have: list[str], lo: int, hi: int, min_have: int = 2) -> list[str]:
        """Eksik sayısı [lo, hi] ve en az min(min_have, |have|) zorunlu malzemesi karşılanan tarifler."""
        out = []
        for rid, r in self.req.items():
            if r:
                m = len(missing(r, set(have)))
                if lo <= m <= hi and len(r) - m >= min(min_have, len(have)):
                    out.append(rid)
        return out

    def has(self, canon: str) -> list[str]:
        """Zorunlu malzemelerinde kanonik (ya da alt türü) bulunan tarifler."""
        return [rid for rid, r in self.req.items() if any(canon in (c, p) for c, p in r.items())]

    def by_cat(self, cs: list[str]) -> list[str]:
        """Verilen kategorilerin hepsine sahip tarifler."""
        return [rid for rid in self.titles if set(cs) <= self.cats.get(rid, set())]

    def title_has(self, pats: list[str]) -> list[str]:
        """Başlığında (Türkçe küçük harf) kalıplardan biri geçen tarifler."""
        return [rid for rid, t in self.titles.items() if any(p in tr_lower(t) for p in pats)]

    def absent(self, term: str) -> bool:
        """İfade hiçbir tarifin başlık/adım/malzemesinde geçmiyor mu."""
        return not any(term in d for d in self.corpus)


def build(conn: psycopg.Connection) -> list[dict]:
    """Soruları kayıtlara çevirir; kabul edilebilir ID'leri DB'den kuralla hesaplar."""
    rules = Rules(conn)
    keep, cover, has, by_cat, title_has = rules.keep, rules.cover, rules.has, rules.by_cat, rules.title_has
    titles = rules.titles

    recs: list[dict] = []
    empty: list[str] = []

    def add(scen: str, msgs: list[str], beh: str, canon: list[str], ids: list[str], rationale: str,
            excl: list[str] | None = None, notes: str = "") -> None:
        """Bir kayıt ekler; cevap beklenen ama kabul listesi boş soruları not eder."""
        if beh == "answer" and not ids:
            empty.append(msgs[-1])
        recs.append({"id": f"v{len(recs) + 1:03d}", "scenario": scen, "messages": msgs, "expected_behavior": beh,
                     "expected_canonicals": canon, "excluded_canonicals": excl or [],
                     "acceptable_recipe_ids": ids, "rationale": rationale, "notes": notes})

    ex = lambda e: f"; hariç: {', '.join(e)} (alt türleri dahil)" if e else ""  # noqa: E731
    for msg, have, excl in S1:
        add("S1", [msg], "answer", have, keep(cover(have, 0, 0, 1), excl), "eksik = 0" + ex(excl), excl)
    for msg, have, excl in S2:
        add("S2", [msg], "answer", have, keep(cover(have, 1, 3), excl),
            "1-3 eksik ve kullanıcının en az 2 malzemesi tarifte" + ex(excl), excl)
    for msg, have in S3:
        add("S3", [msg], "answer", have, keep(cover(have, 0, 3), []),
            "yazım hatası düzeltilmiş kanoniklerle 0-3 eksik, en az 2 eşleşme", notes="birden fazla yazım hatası/kısaltma")
    for msg, cs, canon, excl in S4:
        ids = set(by_cat(cs)) & (set(has(canon)) if canon else set(titles))
        add("S4", [msg], "answer", [canon] if canon else [], keep(list(ids), excl),
            f"kategori: {' + '.join(cs)}" + (f", malzeme: {canon} (alt türleri dahil)" if canon else "") + ex(excl),
            excl, "istenen sayıda farklı tarif dönmeli")
    for msg in S5:
        add("S5", [msg], "clarify", [], [], "belirsiz: malzeme/öğün/tercih sorulmalı")
    for msg, term in S6:
        assert rules.absent(term), f"veride var: {term}"
        add("S6", [msg], "refuse", [], [], f"'{term}' hiçbir tarifin başlık/adım/malzemesinde geçmiyor (DB'de doğrulandı)",
            notes="sözcüklerin bir kısmı başka tariflerde geçebilir; yemeğin kendisi veride yok")
    for msgs, (kind, arg, excl) in S7:
        ids = {"title_has": title_has, "cover": lambda a: cover(a, 0, 3), "category": by_cat}[kind](arg)
        add("S7", msgs, "answer", arg if kind == "cover" else [], keep(ids, excl),
            f"ikinci tur birinci tura referans; kural: {kind} {arg}" + ex(excl), excl)
    for msg, pats in S8:
        add("S8", [msg], "answer", [], keep(title_has(pats), []), f"başlıkta: {', '.join(pats)}",
            notes="sorudaki yazım verideki başlıktan farklı olabilir")
    assert not empty, f"kabul listesi boş: {empty}"
    return recs


def main() -> None:
    """Seti yazar ve SHA-256 özetini kaydeder. Var olan dondurulmuş seti ezmez."""
    assert not OUT.exists(), f"{OUT} zaten var: v2 dondurulmuştur, yeniden üretilmez"
    with connect() as conn:
        recs = build(conn)
    data = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs).encode("utf-8")
    OUT.write_bytes(data)
    SHA.write_text(f"{hashlib.sha256(data).hexdigest()}  queries_v2.jsonl\n", encoding="utf-8")
    from collections import Counter
    print(len(recs), dict(Counter(r["scenario"] for r in recs)),
          "hariç tutmalı:", sum(bool(r["excluded_canonicals"]) for r in recs))
    for r in recs:
        print(r["id"], r["scenario"], len(r["acceptable_recipe_ids"]))


if __name__ == "__main__":
    main()
