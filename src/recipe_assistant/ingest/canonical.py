"""Malzeme adlarını kanonik sözlüğe eşler.

Sıra: tam eşleşme -> hazırlık/durum sözcükleri atılmış tam eşleşme -> sondan en uzun eşleşme
(Türkçede ad öbeğinin başı sondadır: "su bardağından 1 parmak az toz şeker" -> "toz şeker").
"""
from __future__ import annotations

import csv
import re
from dataclasses import dataclass, field
from pathlib import Path

from recipe_assistant.config import DICTIONARY_CSV
from recipe_assistant.ingest.ingredients import UNIT_MAP, tr_lower


# Önce çok sözcüklü ifadeler; tam eşleşme başarısız olursa atılır.
MODIFIER_PHRASES = [
    "oda sıcaklığında", "taze sıkılmış", "kuşbaşı doğranmış", "büyük boy", "orta boy", "küçük boy",
    "yarım yağlı", "az yağlı", "tam yağlı", "bir kase", "küçük bir kase", "iri iri",
]
MODIFIER_WORDS = set("""
rendelenmiş doğranmış kıyılmış haşlanmış eritilmiş erimiş dövülmüş çekilmiş öğütülmüş kırılmış
ufalanmış parçalanmış közlenmiş kavrulmuş kavrulmamış ılık soğuk sıcak kaynar taze olgun olgunlaşmış
büyük orta küçük iri ince dolusu bolca yumuşak sade hazır konserve ayıklanmış soyulmuş kemiksiz kemikli
yıkanmış süzülmüş elenmiş sızma içme çeşme kuşbaşı dondurulmuş tuzsuz minik bütün dilim dilimi
dilimleri dilimler rendesi adet yaklaşık kadar fiske demet kase bir tane sıkılmış ezilmiş
kurutulmuş yağlı az fazla eksik kalın yağsız büyüklükte kalınlıkta çırpılmış dilimlenmiş
""".split())
GLUED_PREFIX_RE = re.compile(r"\b(adet|hazır(?!lan)|konserve|küçük|doğranmış|haşlanmış)(?=[a-zçğıöşü])")
ALT_RE = re.compile(r"\s+(?:ya\s*da|veya)\s*")
SPLIT_RE = re.compile(r"\s*(?:,(?!\d)|\+|\bve\b)\s*")  # "2,5" ondalık virgülü bölünmez


def normalize(text: str) -> str:
    """Adı karşılaştırma biçimine getirir: Türkçe küçük harf, parantez/noktalama temizliği, bitişik önek ayırma."""
    s = tr_lower(text)
    s = re.sub(r"\([^)]*\)", " ", s)
    s = re.sub(r"^.*?\biçin\s+", "", s)  # "yoğurmak için 1 su bardağı su" -> "1 su bardağı su"
    s = re.sub(r"[^\w\s,+]", " ", s)
    s = GLUED_PREFIX_RE.sub(r"\1 ", s)
    return re.sub(r"\s+", " ", s).strip()


def split_parts(text: str) -> list[str]:
    """Çoklu malzeme satırını (virgül, 've', '+') parçalara böler; ondalık virgül bölünmez."""
    return [p for p in SPLIT_RE.split(normalize(text)) if p]


_UNIT_RE = re.compile(r"\b(?:" + "|".join(sorted(map(re.escape, UNIT_MAP), key=len, reverse=True)) + r")\b")


def is_quantity_only(part: str) -> bool:
    """"1,5 su bardağı" gibi '+' ile bölünmüş, malzemesiz parça."""
    return not strip_modifiers(_UNIT_RE.sub(" ", part)).strip(" ,")


def strip_modifiers(s: str) -> str:
    """Hazırlık/durum sözcüklerini ve sayıları atar ('ince doğranmış domates' -> 'domates')."""
    for p in MODIFIER_PHRASES:
        s = re.sub(rf"\b{p}\b", " ", s)
    return " ".join(w for w in s.split() if w not in MODIFIER_WORDS and not w[0].isdigit())


@dataclass
class Dictionary:
    """Kanonik malzeme sözlüğü: eşanlam -> kanonik ad, üst malzeme, staple, gereç ve kategori bilgisi."""
    lookup: dict[str, str] = field(default_factory=dict)  # normalize(eşanlam) -> canonical_name
    parent: dict[str, str | None] = field(default_factory=dict)
    staple: dict[str, bool] = field(default_factory=dict)
    category: dict[str, str] = field(default_factory=dict)
    note: dict[str, str] = field(default_factory=dict)
    equipment: dict[str, bool] = field(default_factory=dict)  # gereç: eksik malzeme sayılmaz

    @classmethod
    def load(cls, path: Path = DICTIONARY_CSV) -> Dictionary:
        """Sözlük CSV'sini yükler; yinelenen kanonik, çakışan eşanlam ve bilinmeyen üst malzemede hata verir."""
        d = cls()
        with open(path, encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                name = row["canonical_name"].strip()
                assert name not in d.parent, f"yinelenen kanonik: {name}"
                d.parent[name] = row["parent"].strip() or None
                d.staple[name] = row["is_pantry_staple"].strip() == "1"
                d.equipment[name] = row["is_equipment"].strip() == "1"
                d.category[name] = row["category"].strip()
                d.note[name] = (row.get("note") or "").strip()
                for syn in [name, *row["synonyms"].split("|")]:
                    key = normalize(syn)
                    if key:
                        assert d.lookup.get(key, name) == name, f"eşanlam iki kanoniğe gidiyor: {key}"
                        d.lookup[key] = name
        for name, par in d.parent.items():
            assert par is None or par in d.parent, f"bilinmeyen parent: {name} -> {par}"
        d._by_len = sorted(d.lookup, key=len, reverse=True)
        return d

    def match(self, part: str) -> tuple[str | None, str]:
        """Tek parçayı eşler: tam -> sözcükleri atılmış tam -> sondan en uzun eşleşme; (kanonik | None, yöntem)."""
        if part in self.lookup:
            return self.lookup[part], "exact"
        stripped = strip_modifiers(part)
        if stripped in self.lookup:
            return self.lookup[stripped], "stripped"
        for key in self._by_len:
            if part.endswith(" " + key) or stripped.endswith(" " + key):
                return self.lookup[key], "suffix"
        for key in self._by_len:  # boşluğu yutulmuş ölçü sözcüğü: 'kasegaleta unu' -> galeta unu (uzun, çok sözcüklü ad)
            if " " in key and len(key) >= 8 and part.endswith(key):
                return self.lookup[key], "suffix"
        return None, "none"


def map_name(name: str, d: Dictionary) -> list[tuple[str | None, str]]:
    """Bir malzeme adını (çoklu olabilir) [(canonical_name | None, yöntem)] listesine çevirir."""
    out: list[tuple[str | None, str]] = []
    for part in split_parts(name):
        if is_quantity_only(part):
            continue
        alts = ALT_RE.split(part)
        if len(alts) > 1 and " " not in alts[0] and " " in alts[-1]:
            # ortak baş: "biber ya da domates salçası" -> "biber salçası"
            shared = f"{alts[0]} {alts[-1].split()[-1]}"
            alts[0] = shared if shared in d.lookup else alts[0]
        # shortcut: "X ya da Y" için yalnızca ilk seçenek eşlenir; iki seçenek de sayılacaksa alternatif modeli gerekir.
        canon, how = d.match(alts[0])
        if canon is None and len(alts) > 1:
            canon, how = d.match(alts[-1])
        if canon is not None and len(alts) > 1:
            how = "alternative"
        if canon is None or canon not in [c for c, _ in out]:
            out.append((canon, how))
    return out or [(None, "none")]


# 'Güvenli taraf' (proje kararı, 2026-12-23): şüpheli malzeme dışlama sorusunda elenir. Bu etiketler eşlemeyi
# (olumlu arama, eksik malzeme, embedding) değiştirmez; yalnızca `recipe_exclusion_tags` üzerinden süzgece girer.
EXCLUSION_HINTS = [(re.compile(p), set(tags)) for p, tags in [
    (r"\bsütlü\b", ("süt",)), (r"\bdondurma", ("süt",)), (r"\bmuhallebi", ("süt",)),
    (r"\bfındık kreması", ("fındık", "süt")), (r"\btahin helvası", ("tahin",)), (r"\blotus kreması", ("bisküvi",)),
    (r"\bpasta kreması", ("un", "süt")), (r"\b(?:kakaolu kek|rulo pasta|pandispanya)\b", ("un",)),
    (r"\byulaf\b", ("yulaf ezmesi",))]]
# adda malzeme sözcüğü geçen başka şeyler ('Hindistan Cevizli', 'Mısır Unlu', 'Süt Mısır', 'Fındık Lahmacun')
_TAG_FALSE = re.compile(r"\b(?:ciğer baharat|hindistan ceviz|(?:mısır|pirinç|nohut|karabuğday) unl|süt mısır|"
                        r"süt fasulye|bal kabak|fındık (?:mantar|lahmacun)|mantar kurabiye|limon sıkaca|"
                        r"yalancı tavuk göğsü)\w*")
_TAG_SUFFIXES = ("", "li", "lı", "lu", "lü")  # 'Soğanlı', 'Etli'; 'Eti Cin', 'Sütlaç', 'Etsiz' sayılmaz


def word_canonicals(text: str, d: Dictionary) -> set[str]:
    """Metinde sözcük olarak geçen kanonik adlar (eş anlamlar değil): uzun ad önce ve sözcükleri tüketir ('Bal Kabağı'
    bal değildir), son sözcük '-li' alabilir. Tarif adı ve eşlenemeyen satırlar için dışlama etiketi kaynağı."""
    toks = re.findall(r"\w+", _TAG_FALSE.sub(" ", tr_lower(text)))
    used, out = [False] * len(toks), set()
    for name in sorted(d.parent, key=lambda n: -len(n.split())):
        nw = name.split()
        for i in range(len(toks) - len(nw) + 1):
            j = i + len(nw)
            if (not any(used[i:j]) and toks[i:j - 1] == nw[:-1]
                    and toks[j - 1] in {nw[-1] + s for s in _TAG_SUFFIXES}):
                used[i:j] = [True] * len(nw)
                out.add(name)
    return out


def exclusion_tags(name: str, d: Dictionary) -> set[str]:
    """Bir malzeme satırının dışlamada sayılacak kanonikleri: 'X ya da Y'de bütün seçenekler, şüpheli öbekler
    (`EXCLUSION_HINTS`) ve hiç eşlenemeyen satırda sözcük olarak geçen kanonik adlar ('3 dilim et (…)')."""
    out = {c for part in split_parts(name) for alt in ALT_RE.split(part) if (c := d.match(alt)[0])}
    low = normalize(name)
    for rx, tags in EXCLUSION_HINTS:
        if rx.search(low):
            out |= tags
    if not any(c for c, _ in map_name(name, d)):
        out |= word_canonicals(low, d)
    return out


def title_tags(title: str, d: Dictionary) -> set[str]:
    """Tarif adında geçen kanonikler ('Sebzeli Yumurta': listede yumurta satırı yoksa da yumurtalı sayılır)."""
    return word_canonicals(title, d)
