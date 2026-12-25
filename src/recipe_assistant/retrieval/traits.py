"""Malzeme sözlüğünde olmayan, tarif metninden hesaplanan dışlamalar ('acı malzeme', 'fırın kullanımı').

Her özellik, dışlama listesinde bir kanonik ad gibi taşınır; hangi tariflerde olduğu veritabanındaki metinden aynı SQL
koşuluyla bulunur (`r` = recipes): sütun, göç ya da yeniden yükleme gerekmez. Koşullarda '%' ve süslü
parantez kullanılmaz (psycopg parametre ve biçim işaretleri).
"""
from __future__ import annotations

import re

from recipe_assistant.ingest.ingredients import tr_lower

SPICY = "acı malzeme"
OVEN = "fırın kullanımı"

# Güvenli taraf: acı olabilen satır elenir, tatlı olduğu belli olan (kapya, dolmalık, çarliston, köz, 'tatlı toz biber')
# elenmez. Sucuk da elenir: acılı mı acısız mı olduğu veride yazmıyor (proje kararı, 2026-12-24).
# Önce acı olmayanlar metinden silinir: karabiber, beyaz biber, biberiye, acı badem, 'acısız şalgam suyu'.
_LOW = "lower(translate({}, 'İI', 'iı'))"
_NOT_HOT = (r"kara ?biber|beyaz biber|biberiye|acı badem\w*|acısız( \w+)?( \w+)?( \w+)?"
            r"|tatlı (kırmızı |toz |pul )*biber( salçası)?")
_HOT = (r"\macı+(lı|sı)?\M|isot|jalape|tabasco|sriracha|cayenne|chil[il]|\mköri|pul ?biber|toz (kırmızı )?biber"
        r"|kırmızı toz|kurutulmuş|şalgam suyu|sucu[kğ](?!suz)|biber\w* (ya da ?\w* )?salça")
# Yapılışta yalnızca açıkça acı olanlar: yazıda geçen düz 'kırmızı biber' taze biber sayılır, tarif elenmez, uyarı çıkar.
_HOT_STEP = re.compile(r"pul ?biber|\bisot|jalape\w*|\bacı (?:kırmızı |toz |pul )*biber|(?:kırmızı )?toz (?:kırmızı )?biber|\bacı sos"
                       r"|tabasco|\bköri|\bsucuk(?!suz)")
_SWEET = "kapya|dolmalık|[çc][ae]rl[iı]ston|köz|paprika|sarı biber"
_LINE = "regexp_replace(" + _LOW.format("s.raw") + f", '{_NOT_HOT}', ' ', 'g')"
SPICY_SQL = (f"(regexp_replace({_LOW.format('r.title')}, 'acı badem', ' ', 'g') ~ '\\macı+(lı)?\\M' OR EXISTS ("
             f"SELECT 1 FROM recipe_ingredients s WHERE s.recipe_id = r.recipe_id AND ({_LINE} ~ '{_HOT}' OR "
             f"({_LINE} ~ 'biber' AND {_LINE} !~ '{_SWEET}'))))")

# Adında ya da yapılışında fırın geçen tarif ('isterseniz fırında', 'fırın poşeti' dahil); mikrodalga fırın sayılmaz
OVEN_SQL = ("(regexp_replace(" + _LOW.format("r.title || ' ' || coalesce(r.steps_text, '')")
            + ", 'mikrodalga fırın', ' ', 'g') ~ 'fırın')")

TRAITS = {SPICY: SPICY_SQL, OVEN: OVEN_SQL}  # ad -> koşul
TRAIT_ROWS_SQL = "\nUNION ALL ".join(f"SELECT r.recipe_id, '{name}', NULL FROM recipes r WHERE {cond}"
                                     for name, cond in TRAITS.items())
TRAIT_FILTER_SQL = "".join(f"\n  AND NOT ('{name}' = ANY(%(excl)s) AND {cond})" for name, cond in TRAITS.items())


def hot_in_steps(steps: str) -> list[str]:
    """Yapılış metninde geçen acı (olabilen) baharatlar, geçiş sırasıyla: ['kırmızı toz biber']."""
    text = re.sub(_NOT_HOT, " ", tr_lower(steps))
    return list(dict.fromkeys(_HOT_STEP.findall(text)))


# Dışlanan malzeme -> yapılış metnindeki yazımı. Süzgeç malzeme satırına bakar; bazı tariflerde alerjen yalnızca yapılışta geçer.
_STEP_WORDS = {name: re.compile(rf"\b(?:{rx})") for name, rx in {
    "ceviz": r"ceviz\w*", "fındık": r"fındı[kğ]\w*|nutella\w*", "fıstık": r"(?:yer|çam)?fıstı[kğ]\w*", "badem": r"badem\w*",
    "susam": r"susam\w*", "tahin": r"tahin\w*", "simit": r"simi[td]\w*", "hardal": r"hardal\w*", "kereviz": r"kereviz\w*",
    "soya sosu": r"soya(?:lı)?\b", "karides": r"(?:karides|midye|kalamar|ahtapot|havyar)\w*", "yumurta": r"yumurta\w*",
    "mayonez": r"mayonez\w*",
    "balık": r"balı[kğ]\w*|(?:hamsi|somon|levrek|palamut|uskumru|çipura|mezgit)\w*",
    "süt": r"süt\w*", "yoğurt": r"yoğurt\w*|yoğurd(?:u|un|a|unu|una)\b", "peynir": r"peynir\w*|kaşar\w*", "krema": r"krema\w*|krem ?şanti\w*",
    "tereyağı": r"tereya[ğg]\w*", "kaymak": r"kayma[kğ]\w*",
    "un": r"(?<!mısır )(?<!pirinç )(?<!nohut )(?<!badem )(?<!fındık )un(?:u|a|dan|la\w*|lu\w*)?\b", "ekmek": r"ekme[kğ]\w*",
    "galeta unu": r"galeta\w*", "bulgur": r"bulgur\w*", "irmik": r"irmi[kğ]\w*", "makarna": r"makarna\w*",
    "yufka": r"yufka\w*", "bisküvi": r"bisküvi\w*", "nişasta": r"(?<!mısır )(?<!patates )nişasta(?!s[ıi])\w*"}.items()}
_STEP_WORDS_ALSO = {"beyaz peynir": "peynir"}  # sözlükte genel 'peynir' yok
# Malzeme bildirmeyen sözler: boy tarifi ('ceviz büyüklüğünde', 'cevizden biraz küçük'), başka malzemeler ('hindistan cevizi')
_NOT_IN_STEPS = re.compile(
    r"\b(?:hindistan ?ceviz\w*(?: süt\w*)?|muskat ceviz\w*|(?:badem|soya|yulaf) sütü\w*|fındık (?:mantar|lahmacun)\w*"
    r"|badem salatalı\w*|süt (?:mısır|fasulye|danası|kuzu)\w*|balık (?:sırtı|pulu|yumurta)\w*|(?:kabak|patlıcan) balı[kğ]\w*|balıkkesir\w*|yumurta fırça\w*|soya filiz\w*"
    r"|(?:tavuk|kabak) (?:kalamar|midye)\w*|midye börek\w*|\w+ (?:büyüklü|irili|şeklin|şekil|haline)\w*"
    r"|ekmek (?:kıvam|makine|bıça|tahta|fırın|kızartma)\w*"
    r"|(?:ceviz|fındık|fıstık|badem|yumurta|susam)(?:(?:tan|ten|den|dan) (?:biraz |az |daha )*(?:büyük|küçük|iri|ufak)\w*"
    r"|(?: içi)? (?:kadar|büyüklü|irili|boyu|boyda|ebat|şekl|ölçüsü)\w*))")


def excluded_in_steps(steps: str, excluded: list[str]) -> list[str]:
    """Dışlananlardan yapılış metninde adı geçenler, dışlama sırasıyla."""
    text = _NOT_IN_STEPS.sub(" ", tr_lower(steps))
    names = dict.fromkeys(_STEP_WORDS_ALSO.get(c, c) for c in excluded)
    return [n for n in names if n in _STEP_WORDS
            and any(not re.search(r"s[ıiuü]z(?:ca)?$", w) for w in _STEP_WORDS[n].findall(text))]
