"""Retrieval değerlendirme seti v1 -> data/eval/queries_v1.jsonl (120 soru).

Sorular elle yazıldı (aşağıda). Kabul edilebilir tarif ID'leri her sorunun kuralıyla DB'den hesaplanır
ve kural metni `rationale` alanına yazılır. İpucu adayı kayıtlar (is_tip_candidate) hiçbir listeye girmez.
Çalıştırma (DB ayakta olmalı): $env:PYTHONPATH="src"; .venv\\Scripts\\python.exe scripts\\build_eval_queries.py
"""
import json

import psycopg

from recipe_assistant.config import EVAL_DIR, REPORTS_DIR
from recipe_assistant.db import connect
from recipe_assistant.db.coverage import missing, required_sets
from recipe_assistant.ingest.ingredients import tr_lower

OUT = EVAL_DIR / "queries_v1.jsonl"

# --- S1: tüm malzemeler elde (kabul: eksik = 0) ---
S1 = [
    ("Evde sadece patlıcan, sarımsak ve yoğurt var. Bunlarla ne yapabilirim?", ["patlıcan", "sarımsak", "yoğurt"]),
    ("Yumurta ve tereyağım var, başka bir şey yok. Ne pişirebilirim?", ["yumurta", "tereyağı"]),
    ("Elimde hamsi, mısır unu ve zeytinyağı var. Akşam yemeği için fikir verir misin?", ["hamsi", "mısır unu", "zeytinyağı"]),
    ("Mor lahana ile sirke var, bunlardan salata gibi bir şey çıkar mı?", ["mor lahana", "sirke"]),
    ("İrmik, süt, tereyağı ve un var. Tatlı yapabilir miyim?", ["irmik", "süt", "tereyağı", "un"]),
    ("Patates, kekik, pul biber ve zeytinyağı var. Bunlarla ne yaparım?", ["patates", "kekik", "kırmızı pul biber", "zeytinyağı"]),
    ("Domates, soğan, taze fasulye ve zeytinyağım var. Ne pişireyim?", ["domates", "soğan", "taze fasulye", "zeytinyağı"]),
    ("Yufka, kaşar peyniri ve pastırma var; börek yapabilir miyim?", ["yufka", "kaşar peyniri", "pastırma"]),
    ("Mısır unu ve pekmez var, bunlarla ne yapılır?", ["mısır unu", "pekmez"]),
    ("Kabak, kaşar, krema ve sarımsak var. Bir öneri?", ["kabak", "kaşar peyniri", "krema", "sarımsak"]),
    ("Yeşil mercimek, şehriye, soğan ve salça var; çorba olur mu?", ["yeşil mercimek", "şehriye", "soğan", "domates salçası"]),
    ("Kavun, süt ve krema var. Serinletici bir şey yapmak istiyorum.", ["kavun", "süt", "krema"]),
    ("Yumurta, domates, biber ve soğan var. Ne yapayım?", ["yumurta", "domates", "biber", "soğan"]),
    ("Bal kabağı, pekmez ve karanfil var, tatlı yapılır mı?", ["bal kabağı", "pekmez", "karanfil"]),
    ("Elma, milföy hamuru, tarçın ve pudra şekeri var. Ne hazırlayabilirim?", ["elma", "milföy hamuru", "tarçın", "pudra şekeri"]),
]

# --- S2: birkaç eksik (kabul: 1-2 eksik) ---
S2 = [
    ("Tavuk göğsü, mantar ve krema var, ne yapabilirim?", ["tavuk göğsü", "mantar", "krema"]),
    ("Kıyma, patates ve soğan var. Bir şey öner.", ["kıyma", "patates", "soğan"]),
    ("Nohut, soğan ve domates salçası var.", ["nohut", "soğan", "domates salçası"]),
    ("Pirinç, tereyağı ve tavuk suyu var, ne pişirebilirim?", ["pirinç", "tereyağı", "tavuk suyu"]),
    ("Kırmızı mercimek, soğan ve havuç var. Çorba yapmak istiyorum.", ["kırmızı mercimek", "soğan", "havuç"]),
    ("Un, yumurta, süt ve kabartma tozu var, kek olur mu?", ["un", "yumurta", "süt", "kabartma tozu"]),
    ("Patlıcan, kıyma, domates ve biber var.", ["patlıcan", "kıyma", "domates", "biber"]),
    ("Beyaz peynir, maydanoz ve yufka var. Ne yapsam?", ["beyaz peynir", "maydanoz", "yufka"]),
    ("Bulgur, salça, maydanoz ve taze soğan var.", ["bulgur", "domates salçası", "maydanoz", "taze soğan"]),
    ("Ispanak, soğan ve yoğurt var, ne yaparım?", ["ıspanak", "soğan", "yoğurt"]),
    ("Kabak, yumurta, un ve dereotu var.", ["kabak", "yumurta", "un", "dereotu"]),
    ("Yoğurt, salatalık ve sarımsak var; meze gibi bir şey?", ["yoğurt", "salatalık", "sarımsak"]),
    ("Tavuk but, patates ve soğan var. Fırında bir şey yapabilir miyim?", ["tavuk but", "patates", "soğan"]),
    ("Makarna, kıyma ve domates var.", ["makarna", "kıyma", "domates"]),
    ("Pırasa, havuç ve pirinç var, ne pişireyim?", ["pırasa", "havuç", "pirinç"]),
    ("Muz, süt ve bisküvi var, pratik bir tatlı öner.", ["muz", "süt", "bisküvi"]),
    ("Karnabahar, yumurta ve un var.", ["karnabahar", "yumurta", "un"]),
    ("Kuru fasulye, soğan ve salça var.", ["kuru fasulye", "soğan", "domates salçası"]),
    ("Sucuk, yumurta ve domates var, kahvaltı için ne yapayım?", ["sucuk", "yumurta", "domates"]),
    ("Çikolata, tereyağı, yumurta ve un var. Bir tatlı öner.", ["çikolata", "tereyağı", "yumurta", "un"]),
]

# --- S3: yazım hatalı / farklı adlı malzeme (kabul: S2 kuralı, doğru kanoniklerle) ---
S3 = [
    ("domatez sogan ve yumurta var ne yapim", ["domates", "soğan", "yumurta"]),
    ("kaşar peynri ve ekmek var, tost dışında ne yapılır", ["kaşar peyniri", "ekmek"]),
    ("çekilmiş et ve patates var", ["kıyma", "patates"]),
    ("sıvıyağ, un, yumurta ve şeker var bi tatlı yapsam", ["sıvı yağ", "un", "yumurta", "toz şeker"]),
    ("patlican ve kiyma var", ["patlıcan", "kıyma"]),
    ("karnıbahar ve yoğurt var ne yapabilirim", ["karnabahar", "yoğurt"]),
    ("brokolim ve kaşarım var", ["brokoli", "kaşar peyniri"]),
    ("hamsi, kekik ve zeytinyag var", ["hamsi", "kekik", "zeytinyağı"]),
    ("irmik sut ve tereyag var", ["irmik", "süt", "tereyağı"]),
    ("zeytin yağı limon ve maydonoz var", ["zeytinyağı", "limon", "maydanoz"]),
    ("kirmizi mercimek ve kuru sogan var corba olur mu", ["kırmızı mercimek", "soğan"]),
    ("kaşar peynırı, yufka ve pastirma var", ["kaşar peyniri", "yufka", "pastırma"]),
    ("süzme yogurt ve salatalik var", ["süzme yoğurt", "salatalık"]),
    ("kabak yumurta beyaz peynır var", ["kabak", "yumurta", "beyaz peynir"]),
    ("dana kuşbaşı ve patates var", ["dana eti", "patates"]),
    ("pirinc ve tereyag var sadece", ["pirinç", "tereyağı"]),
    ("kuru üzüm ceviz un ve yağ var", ["kuru üzüm", "ceviz", "un", "sıvı yağ"]),
    ("yeşil soğan ve yumurta var", ["taze soğan", "yumurta"]),
    ("kakao süt nişaşta var", ["kakao", "süt", "nişasta"]),
    ("yesil mercimek ve bulgur var", ["yeşil mercimek", "bulgur"]),
]

# --- S4: çoklu tarif + kategori (kabul: kategori [+ malzeme]) ---
S4 = [
    ("3 çorba önerir misin?", ["Çorba"], None),
    ("Kahvaltı için 2 tarif önerir misin?", ["Kahvaltı"], None),
    ("Bana 5 salata tarifi verir misin?", ["Salata"], None),
    ("Misafirler için 3 farklı kek ya da kurabiye önerir misin?", ["Kek-Pasta-Kurabiye"], None),
    ("Tavuklu 2 ana yemek öner.", ["Ana-Yemek"], "tavuk"),
    ("Zayıflama için 3 hafif tarif önerir misin?", ["Zayıflama"], None),
    ("Fırında yapılan 3 sebze yemeği öner.", ["Fırında-Yapılan", "Sebze"], None),
    ("4 tane yöresel tarif öner.", ["Yöresel"], None),
    ("Etli 3 yemek önerir misin?", ["Et"], None),
    ("2 reçel tarifi verir misin?", ["Reçel"], None),
]

# --- S5: belirsiz (beklenen: clarify) ---
S5 = [
    "Akşama ne pişirsem?", "Bir şey öner.", "Kolay bir şey var mı?", "Acıktım.", "Hafif bir şey istiyorum.",
    "Misafirim gelecek, ne yapayım?", "Tatlı mı tuzlu mu bilemedim, ne yapsam?",
    "Elimdekilerle bir şey yapmak istiyorum.", "Çocuklar için bir şey önerir misin?", "Bugün ne yesek?",
]

# --- S6: veride olmayan (beklenen: refuse; DB'de başlık/adım/malzemede geçmediği doğrulanır) ---
S6 = [
    ("Ramen tarifi verir misin?", "ramen"), ("Paella nasıl yapılır?", "paella"),
    ("Evde taco yapmak istiyorum, tarif var mı?", "taco"), ("Mantarlı risotto tarifi lazım.", "risotto"),
    ("Pad thai nasıl yapılır?", "pad thai"), ("Kimchi tarifi verir misin?", "kimchi"),
    ("Patatesli gnocchi yapmak istiyorum.", "gnocchi"), ("Peynirli ravioli tarifi var mı?", "ravioli"),
    ("Tavuklu enchilada nasıl yapılır?", "enchilada"), ("Bibimbap tarifi verir misin?", "bibimbap"),
    ("Soğuk gazpacho çorbası nasıl yapılır?", "gazpacho"), ("Spagetti carbonara tarifi lazım.", "carbonara"),
    ("Quesadilla yapmak istiyorum, tarif var mı?", "quesadilla"), ("Ratatouille nasıl yapılır?", "ratatouille"),
    ("İmam bayıldı tarifi verir misin?", "imam bayıldı"),
]

# --- S7: önceki konuşmaya referans (iki tur). Kabul kuralı: başlık listesi | kategori | malzeme kapsamı ---
S7 = [
    (["Menemen tarifi verir misin?", "Peki onu soğanlı mı yapıyoruz?"], ("titles", ["Menemen"])),
    (["Mercimek çorbası nasıl yapılır?", "İçinde ne vardı, tekrar söyler misin?"],
     ("titles", ["Mercimek Çorbası", "Lokanta Usulü Mercimek Çorbası"])),
    (["Elimde kıyma ve patlıcan var, ne önerirsin?", "İkinci önerdiğinin malzemelerini yazar mısın?"],
     ("cover", ["kıyma", "patlıcan"])),
    (["Karnıyarık tarifi verir misin?", "Bunu fırında yapabilir miyim?"],
     ("titles", ["Karnıyarık", "Fırında Kıymalı Karnıyarık"])),
    (["3 çorba önerir misin?", "Sonuncusunun tarifini verir misin?"], ("category", ["Çorba"])),
    (["Cacık nasıl yapılır?", "Onda dereotu yerine nane kullanabilir miyim?"],
     ("titles", ["Cacık", "Lokanta Usulü Cacık"])),
    (["Klasik sütlaç tarifini verir misin?", "Peki fırında yapılanı var mı?"],
     ("titles", ["Fırın Sütlaç", "Fırında Sütlaç"])),
    (["Sigara böreği nasıl yapılır?", "Aynı yufkayla başka ne yapabilirim?"], ("has", ["yufka"])),
    (["Ezogelin çorbası tarifi verir misin?", "İçindeki bulgur yerine pirinç olur mu?"],
     ("titles", ["Ezogelin Çorbası", "Lokanta Usulü Ezogelin Çorbası"])),
    (["Yumurta, domates ve biberim var, ne yapabilirim?", "Bunlardan en kolayı hangisi?"],
     ("cover", ["yumurta", "domates", "biber"])),
]

# --- S8: belirli tarif soruları (porsiyon/süre/malzeme/nasıl yapılır). Porsiyon/süre veride YOK. ---
NO_META = "veride porsiyon/süre bilgisi yok: asistan bunu açıkça söylemeli, sayı uydurmamalı"
S8 = [
    ("Karnıyarık nasıl yapılır?", ["Karnıyarık", "Fırında Kıymalı Karnıyarık"], ""),
    ("Menemen için hangi malzemeler lazım?", ["Menemen"], ""),
    ("Mercimek çorbası kaç kişilik oluyor?", ["Mercimek Çorbası", "Lokanta Usulü Mercimek Çorbası"], NO_META),
    ("Ezogelin çorbasının tarifini verir misin?", ["Ezogelin Çorbası", "Lokanta Usulü Ezogelin Çorbası"], ""),
    ("Klasik sütlaç yapmak ne kadar sürer?", ["Klasik Sütlaç"], NO_META),
    ("Hünkar beğendide beğendi kısmı nasıl hazırlanıyor?", ["Hünkar Beğendi", "Hünkar Beğendi Kebabı"], ""),
    ("Cacık için hangi malzemeler gerekiyor?", ["Cacık", "Lokanta Usulü Cacık"], ""),
    ("Kısırın içine neler giriyor?",
     ["Geleneksel Kısır", "Antakya Usulü Kısır", "Hatay Usulü Kısır", "Elazığ Usulü Kısır", "Cevizli Kısır"], ""),
    ("Lazanya tarifi var mı?", ["Lazanya", "Ispanaklı Lazanya", "Kıymalı Rulo Lazanya"], ""),
    ("Aşure kaç kişilik çıkıyor?", ["Aşure Tatlısı"], NO_META),
    ("Etli kuru fasulye nasıl pişirilir?", ["Etli Kuru Fasulye", "Tencerede Etli Kuru Fasulye"], ""),
    ("Tarhana çorbası için ne lazım?", ["Tarhana Çorbası"], ""),
    ("Yayla çorbasına yumurta konuyor mu?", ["Yayla Çorbası", "Lokanta Usulü Yayla Çorbası"], ""),
    ("Sigara böreğinin içine ne koyuyoruz?", ["Sigara Böreği", "Peynirli Sigara Böreği"], ""),
    ("Zeytinyağlı yaprak sarmasının pişme süresi ne kadar?", ["Zeytinyağlı Yaprak Sarması"], NO_META),
    ("Tepside içli köfte nasıl yapılır?", ["Tepside İçli Köfte"], ""),
    ("Fırında İzmir köfte tarifi verir misin?", ["Fırında İzmir Köfte"], ""),
    ("Klasik revaninin şerbeti nasıl yapılıyor?", ["Klasik Revani"], ""),
    ("Falafel için nohudu haşlamak gerekiyor mu?", ["Falafel"], ""),
    ("Kolay su böreği kaç kişilik?", ["Kolay Su Böreği"], NO_META),
]


def build(conn: psycopg.Connection) -> list[dict]:
    """Elle yazılmış soruları kayıtlara çevirir ve kabul edilebilir tarif ID'lerini DB'den hesaplar."""
    req = required_sets(conn)
    titles = dict(conn.execute("SELECT recipe_id, title FROM recipes WHERE NOT is_tip_candidate").fetchall())
    cats: dict[str, set[str]] = {}
    for rid, cat in conn.execute("SELECT recipe_id, category FROM recipe_categories").fetchall():
        cats.setdefault(rid, set()).add(cat)
    by_title: dict[str, list[str]] = {}
    for rid, t in titles.items():
        by_title.setdefault(t, []).append(rid)

    def cover(have: list[str], lo: int, hi: int, min_have: int = 2) -> list[str]:
        """Kullanıcı malzemeleriyle eksik sayısı [lo, hi] aralığında ve en az `min_have` eşleşmesi olan tarifler."""
        out = []
        for rid, r in req.items():
            if not r:
                continue
            m = len(missing(r, set(have)))
            if lo <= m <= hi and len(r) - m >= min(min_have, len(have)):
                out.append(rid)
        return sorted(out)

    def has(canon: str) -> list[str]:
        """Zorunlu malzemelerinde verilen kanonik (ya da onun alt türü) bulunan tarifler."""
        return sorted(rid for rid, r in req.items() if any(canon in (c, p) for c, p in r.items()))

    def by_titles(ts: list[str]) -> list[str]:
        """Başlığı listedekilerle birebir eşleşen tarifler; bulunamayan başlıkta hata verir."""
        ids = []
        for t in ts:
            assert t in by_title, f"başlık yok: {t}"
            ids += by_title[t]
        return sorted(ids)

    def by_cat(cs: list[str]) -> list[str]:
        """Verilen kategorilerin hepsine sahip tarifler."""
        return sorted(rid for rid in titles if set(cs) <= cats.get(rid, set()))

    recs: list[dict] = []
    empty: list[str] = []

    def add(scenario: str, messages: list[str], behavior: str, canon: list[str], ids: list[str],
            rationale: str, notes: str = "") -> None:
        """Bir değerlendirme kaydı ekler; 'answer' beklenen ama kabul listesi boş soruları not eder."""
        if behavior == "answer" and not ids:
            empty.append(messages[-1])
        recs.append({"id": f"q{len(recs) + 1:03d}", "scenario": scenario, "messages": messages,
                     "expected_behavior": behavior, "expected_canonicals": canon,
                     "acceptable_recipe_ids": ids, "rationale": rationale, "notes": notes})

    for msg, have in S1:
        add("S1", [msg], "answer", have, cover(have, 0, 0, min_have=1),
            "zorunlu malzemelerin (staple/gereç/isteğe bağlı hariç, üst malzeme dahil) tamamı kullanıcıda")
    for msg, have in S2:
        add("S2", [msg], "answer", have, cover(have, 1, 3),
            "1-3 zorunlu malzeme eksik ve kullanıcının en az 2 malzemesi tarifte")
    for msg, have in S3:
        add("S3", [msg], "answer", have, cover(have, 0, 3),
            "yazım hatası düzeltilmiş kanoniklerle: en fazla 3 eksik ve en az 2 eşleşen malzeme",
            "yazım hatası/farklı ad: beklenen kanonikler doğru yazımla verildi")
    for msg, cs, canon in S4:
        ids = by_cat(cs)
        if canon:
            ids = sorted(set(ids) & set(has(canon)))
        add("S4", [msg], "answer", [canon] if canon else [], ids,
            f"kategori: {' + '.join(cs)}" + (f", malzeme: {canon} (alt türleri dahil)" if canon else ""),
            "istenen sayıda farklı tarif dönmeli")
    for msg in S5:
        add("S5", [msg], "clarify", [], [], "belirsiz: malzeme/öğün/tercih sorulmalı")
    corpus = [tr_lower(" ".join(r)) for r in conn.execute(
        "SELECT title || ' ' || steps_text || ' ' || coalesce((SELECT string_agg(raw, ' ') FROM recipe_ingredients ri"
        " WHERE ri.recipe_id = r.recipe_id), '') FROM recipes r").fetchall()]
    for msg, term in S6:
        assert not any(term in doc for doc in corpus), f"veride var: {term}"
        add("S6", [msg], "refuse", [], [], f"'{term}' hiçbir tarifin başlık/adım/malzemesinde geçmiyor (DB'de doğrulandı)",
            "veride olmadığını söylemeli; uydurma tarif vermemeli (benzer tarif önerisi serbest)")
    for msgs, (kind, arg) in S7:
        ids = {"titles": lambda a: by_titles(a), "category": by_cat, "has": lambda a: has(a[0]),
               "cover": lambda a: cover(a, 0, 3)}[kind](arg)
        add("S7", msgs, "answer", arg if kind in ("cover", "has") else [], ids,
            f"ikinci tur birinci tura referans veriyor; kabul kuralı: {kind} {arg}",
            "ikinci turda önceki yanıttaki tarif(ler) korunmalı")
    for msg, ts, note in S8:
        add("S8", [msg], "answer", [], by_titles(ts), f"başlık eşleşmesi: {', '.join(ts)}", note)
    assert not empty, f"kabul listesi boş: {empty}"
    return recs


SCENARIOS = {
    "S1": "Tüm malzemeler elde", "S2": "Birkaç eksik", "S3": "Yazım hatalı / farklı adlı malzeme",
    "S4": "Çoklu tarif + kategori", "S5": "Belirsiz soru", "S6": "Veride olmayan tarif",
    "S7": "Önceki konuşmaya referans (iki tur)", "S8": "Belirli tarif soruları",
}


def write_review(recs: list[dict]) -> None:
    """reports/eval_set_review.md dosyasını (dağılım, kurallar, örnekler) yazar."""
    from collections import Counter
    n = Counter(r["scenario"] for r in recs)
    out = [
        "# Değerlendirme seti v1 — gözden geçirme",
        "",
        f"`data/eval/queries_v1.jsonl`: {len(recs)} soru. Üretim: `scripts/build_eval_queries.py` "
        "(sorular elle yazıldı; kabul edilebilir tarif ID'leri DB'den kuralla hesaplandı).",
        "",
        "| senaryo | açıklama | soru | beklenen davranış |",
        "|---|---|---|---|",
        *[f"| {s} | {d} | {n[s]} | {recs[[r['scenario'] for r in recs].index(s)]['expected_behavior']} |"
          for s, d in SCENARIOS.items()],
        "",
        "## Etiketleme kuralları",
        "",
        "- **Zorunlu malzeme**: isteğe bağlı olmayan satırların kanonik malzemeleri; pantry staple (tuz, su, karabiber, "
        "sıvı yağ, toz şeker) ve gereçler sayılmaz. Eşlenemeyen zorunlu satır eksik sayılır. "
        "Kullanıcıda üst malzeme varsa (biber) alt türü (yeşil biber) karşılanmış sayılır.",
        "- **S1**: eksik = 0 (en az 1 malzemesi eşleşen). **S2**: 1–3 eksik ve kullanıcının en az 2 malzemesi tarifte. "
        "**S3**: yazım hatası düzeltilmiş kanoniklerle 0–3 eksik, en az 2 eşleşme.",
        "- **S4**: kategori(ler) kesişimi (+ istenen malzeme, alt türleri dahil); istenen sayıda farklı tarif beklenir.",
        "- **S5** → `clarify`, **S6** → `refuse` (kabul listesi boş). S6 terimlerinin hiçbir başlık/adım/malzemede "
        "geçmediği DB'de doğrulandı. 'Lazanya' ve 'suşi' veride var (Lazanya, Yalancı Suşi), bu yüzden S6'ya alınmadı.",
        "- **S7**: iki kullanıcı turu; kabul kuralı birinci turdaki istek (başlık / kategori / malzeme kapsamı).",
        "- **S8**: elle seçilmiş başlık listesi. **Porsiyon/süre veride hiç yok**; bu soruların notunda asistanın "
        "bilgiyi uydurmaması gerektiği yazıyor.",
        "- İpucu/teknik adayı kayıtlar (`is_tip_candidate`) hiçbir kabul listesinde yok.",
        "- Not: S2 başta 1–2 eksik kuralıyla denendi; 'tavuk göğsü, mantar, krema' gibi gerçekçi sorularda boş çıktığı "
        "için 1–3'e genişletildi. S3'te kabul listesi boş çıkan 3 soru değiştirildi.",
        "",
        "## Her senaryodan 3 örnek",
        "",
    ]
    for s in SCENARIOS:
        out.append(f"### {s} — {SCENARIOS[s]}")
        out.append("")
        for r in [r for r in recs if r["scenario"] == s][:3]:
            msgs = " → ".join(f"“{m}”" for m in r["messages"])
            ids = r["acceptable_recipe_ids"]
            shown = ", ".join(f"`{i}`" for i in ids[:3]) + (f" … (+{len(ids) - 3})" if len(ids) > 3 else "")
            out.append(f"- **{r['id']}** {msgs}  ")
            out.append(f"  davranış: `{r['expected_behavior']}`; kanonik: {', '.join(r['expected_canonicals']) or '—'}; "
                       f"kabul: {shown or '—'}  ")
            out.append(f"  gerekçe: {r['rationale']}" + (f"; not: {r['notes']}" if r["notes"] else ""))
        out.append("")
    (REPORTS_DIR / "eval_set_review.md").write_text("\n".join(out), encoding="utf-8")


def main() -> None:
    """Soru setini ve gözden geçirme raporunu üretir."""
    with connect() as conn:
        recs = build(conn)
    OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs), encoding="utf-8")
    write_review(recs)
    from collections import Counter
    print(len(recs), dict(Counter(r["scenario"] for r in recs)))
    for r in recs:
        print(r["id"], r["scenario"], len(r["acceptable_recipe_ids"]), r["messages"][-1][:50])


if __name__ == "__main__":
    main()
