"""Soru ayrıştırıcının sözcük ve kural tabloları (katlanmış Türkçe biçimlerle): ekler, durak sözcükler, olumsuzlama
işaretleri, kategori sözcükleri, grup ve diyet dışlamaları, konuşma dili yazımları. Mantık `query_parser`'dadır; bu modül
yalnızca veri tutar (tek sorumluluk).
"""
from __future__ import annotations

import re

from recipe_assistant.retrieval.traits import OVEN, SPICY

_FOLD = str.maketrans("çğıöşüâîû", "cgiosuaiu")

# Katlanmış (Türkçe karaktersiz) ekler; uzundan kısaya denenir.
_SUFFIXES = sorted("""
larim lerim lari leri lar ler siz suz li lu yla yle la le im um m yi yu si su ni nu i u da de ta te dan den tan ten
na ne ya ye a e
""".split(), key=len, reverse=True)
# Çekimli fiil ekleri (katlanmış): bilinmeyen sözcük ret sinyali yalnızca isim benzeri sözcüklere bakar.
_VERB_SUFFIXES = tuple("""
yor yoruz yorum yorsun yorlar mak mek abilir ebilir abiliriz ebiliriz acak ecek acagim ecegim mis mus dik duk
tik tuk dim dum tim tum sam sem sak sek alim elim malim melim mali meli iniz yiniz
miyim misin miyiz misiniz muyum musun muyuz musunuz
digim tigim dugum tugum digimi tigimi dugumu tugumu
cam cem caz cez
""".split())  # son satır: konuşma dili gelecek zaman ('sorcam', 'gelcem')
_NON_NOUN_PREFIXES = ("sonunc", "ilkin", "ikinci", "ucuncu", "birinci", "bunun", "bunla", "onun", "onla",
                      "kiler", "dolap", "buzdolab", "mutfag", "mutfak",  # yer sözcükleri: 'kilerde', 'dolapta'
                      # sağlık ve diyet sözcükleri yemek adı değildir ('laktoz intoleransım', 'omega-3 açısından zengin')
                      "intolerans", "omega", "keto", "kalori", "protein", "diyabet", "colyak", "colyag", "alerj", "hasta",
                      "beslen", "dusuk", "yuksek", "zengin", "uygun", "acisindan")

_NEG_SUFFIXES = {"siz", "suz"}
_SOFTEN = {"b": "p", "c": "ç", "d": "t", "g": "k"}  # nohudu -> nohut, sucuğu -> sucuk (katlanmış)

# katlanmış sözcük kökü -> DB kategorisi
_CATEGORY_WORDS = {
    "corba": "Çorba", "tatli": "Tatlı", "kahvalti": "Kahvaltı", "kahvaltilik": "Kahvaltı", "salata": "Salata",
    "kek": "Kek-Pasta-Kurabiye", "kurabiye": "Kek-Pasta-Kurabiye", "pasta": "Kek-Pasta-Kurabiye",
    "firinda": "Fırında-Yapılan", "sebze": "Sebze", "yoresel": "Yöresel", "etli": "Et", "zayiflama": "Zayıflama",
    "diyet": "Zayıflama", "recel": "Reçel", "kofte": "Köfte", "borek": "Hamur-İşi", "pogaca": "Hamur-İşi",
    "brunch": "Kahvaltı", "atistirmalik": "Hamur-İşi",  # eşanlam: veride brunch/atıştırmalık kategorisi yok
}
_CATEGORY_BIGRAMS = {("ana", "yemek"): "Ana-Yemek", ("hamur", "isi"): "Hamur-İşi"}
KNOWN_CATEGORIES = frozenset(_CATEGORY_WORDS.values()) | frozenset(_CATEGORY_BIGRAMS.values()) | {"Kahvaltı"}

# Veride kategorisi olmayan türler -> tarif adının sonu (küçük harfli addaki SQL kalıbı). 'Kemik Suyu', 'Kahveli Kek' uymaz.
_HOT_DRINK, _COLD_DRINK = "kahve|çayı?|süt", "ayranı?|şerbeti?|frappe|(detoks|sapı) suyu"
TITLE_TYPES = {"İçecek": f"(^| )({_HOT_DRINK}|{_COLD_DRINK})$", "Sıcak-İçecek": f"(^| )({_HOT_DRINK})$",
               "Soğuk-İçecek": f"(^| )({_COLD_DRINK})$", "Kahve": "(^| )(kahve|frappe)$",
               "Çay": "(^| )çayı?$", "Turşu": "turşusu?$", "Sos": "(^| )sosu?$"}
_TYPE_WORDS = {"icecek": "İçecek", "icecekler": "İçecek", "icecegi": "İçecek", "mesrubat": "İçecek"}
_DRINK_VERBS = {"icmek", "icsem", "icsek", "icelim", "iceyim", "icilir", "icilecek", "icebilirim", "icebiliriz"}
# Ardından istek sözcüğü gelince tür adı sayılanlar: 'turşu öner', 'kahve tarifi' ('evde turşu var' malzemedir)
_TYPE_NAMES = {"tursu": "Turşu", "sos": "Sos", "soslar": "Sos", "tursular": "Turşu", "kahve": "Kahve", "cay": "Çay",
               "ayran": "İçecek", "serbet": "İçecek"}
_ASK_PREFIXES = ("oner", "tarif", "cesit", "yapmak", "kurmak", "icmek", "icsem")
_NOT_LOOKED_UP = {"limonata"}  # eki atılınca başka malzemeye dönen yemek adı ('limon')

_NEG_CUES = {"olmasin", "haric", "sevmiyorum", "istemiyorum", "yok", "olmadan", "kullanmadan", "koyma", "katma",
             "yemiyorum", "yemem", "yemeyiz", "sevmem", "istemem", "kullanmayalim", "koymayalim",
             "olmayan", "icermeyen", "icermesin", "icermeden", "kullanilmayan", "bulunmasin", "bulunmayan",
             "yemiyoruz", "yiyemem", "yiyemiyorum", "yiyemeyiz", "yiyemiyoruz", "tuketmem", "tuketmiyorum", "tuketemem",
             "tuketemiyorum", "dokunuyor", "yiyemiyor", "yiyemez", "tuketemiyor", "tuketemez", "uzak"}
# 'süt, yumurta ve fıstık yiyemem': virgülle sayılanların hepsi dışlanır; 'olmasın'da öndeki eldeki malzeme olabilir
_LIST_CUES = {c for c in _NEG_CUES if c.startswith(("yiye", "yem", "tuket", "dokun"))}
_CONJUNCTIONS = {"ve", "veya", "yada", "ile"}
_HEALTH_CUES = ("alerj", "intolerans", "hassasiyet")  # önek: 'fıstığa alerjim var'da önündeki malzeme dışlanır
# Malzeme dışladığı kesin olan işaretler: kapsamındaki tanınmayan sözcük kullanıcıya söylenir ('vaktim yok' değil)
_EXCLUDE_CUES = _NEG_CUES - {"yok", "olmadan", "kullanmadan", "koyma", "katma"}
# Kapsamda olup malzeme olmayan sözcükler: kime ait olduğu ve alerjinin derecesi ('çocuğumun çok ciddi fıstık alerjisi var')
_NOT_INGREDIENT = ("cocug", "cocuk", "bebe", "esim", "kocam", "karim", "anne", "babam", "kizim", "oglum", "kardes", "arkadas", "misafir", "benim",
                   "bizim", "kendi", "ciddi", "siddetli", "agir", "hafif", "gida", "besin", "biri", "aile", "sevgilim", "doktor", "malesef",
                   "maalesef", "ayrica", "yuzden", "dolayi", "artik", "asla", "kesinlikle", "turlu", "iceren", "urun", "malzeme", "karsi", "bende", "mevcut")
# Olumsuzlanan grup sözcükleri -> sözlük kategorileri: 'et yemiyorum' vejetaryen (proje kararı, 2026-12-08)
_GROUP_EXCLUDES = {("et",): ("et", "tavuk", "balık", "deniz ürünü", "şarküteri"),
                   ("balik", "balig"): ("balık", "deniz ürünü")}  # anahtar: sözcük ya da (2+ harf) önekleri
# Yalnızca olumsuzlamada grup olan sözcükler (yeniden aramada malzemeye açılmaz): sözlükte genel 'mercimek' yok
# Sözlükte yalnızca türleri olan genel adlar: türü yazılmazsa ('mercimek var') türlerinin üst malzemesi sayılır
GENERIC = {"mercimek": ("kırmızı mercimek", "yeşil mercimek"), "fasulye": ("kuru fasulye", "taze fasulye"),
           "börülce": ("kuru börülce", "taze börülce"),
           "balık": ("ton balığı", "hamsi", "levrek", "çipura", "somon", "palamut", "uskumru", "mezgit", "çinekop", "lüfer",
                     "istavrit", "sardalya", "kolyoz")}
GENERIC_OF = {kind: name for name, kinds in GENERIC.items() for kind in kinds}
_SUGARS = ("toz şeker", "pudra şekeri", "esmer şeker", "kesme şeker", "şeker süsü")
# Kuruyemiş alerjisi: sözlükteki 'kuruyemiş' kategorisi kullanılmaz (kuru üzüm, kestane, hindistan cevizi de orada; bunlar AB'nin
# sert kabuklu yemiş listesinde yok). 'fıstık' Antep, yer ve çam fıstığını, 'çikolata sosu' Nutella ve fındık kremasını kapsar.
_NUTS = ("ceviz", "fındık", "fıstık", "badem", "çikolata sosu")
_DAIRY = ("süt ürünü", "tereyağı", "çikolata sosu")  # tereyağı sözlükte 'yağ' kategorisinde; Nutella'da süt tozu var
# 'şeker olmasın' / 'şekersiz': eklenen şekerlerin tümü (yalnız toz şeker değil). Olumsuzlanan 'et' et/tavuk suyunu da
# dışlar (proje kararı, 2026-12-23); yeniden aramada (relax) 'et' suya açılmasın diye yalnızca burada.
_NEG_GROUPS = _GROUP_EXCLUDES | {("et",): _GROUP_EXCLUDES[("et",)] + ("çorba suyu", "iç yağ"),  # iç/kuyruk yağı
                                 ("mercimek",): ("mercimek", "kırmızı mercimek", "yeşil mercimek"), ("seker",): _SUGARS,
                                 ("sut",): _DAIRY,  # 'sütsüz': süt ürünlerinin tümü (güvenli taraf)
                                 ("kuruyemis", "kabuklular"): _NUTS, ("soya", "soyayi"): ("soya sosu",),
                                 ("kabuklular", "yumusakca", "midye", "kalamar", "ahtapot", "yengec", "istakoz"): ("deniz ürünü",)}
_WHOLE_GROUP_WORDS = {"soya"}  # yalnızca tam sözcük: 'soyacağım yok' soya değildir
# Olumsuzlanan iki sözcüklü öbekler -> sözlük kategorileri ya da kanonik adlar ('süt ürünü içermeyen', 'acı biber
# olmasın'). shortcut: 'acı sivri biber' sözlükte 'yeşil biber'e eşli, ayrılamıyor; veri sözlüğü ayrılınca eklenir.
_PHRASE_EXCLUDES = {("sut", "urun"): _DAIRY, ("deniz", "urun"): ("deniz ürünü",), ("deniz", "mahsul"): ("deniz ürünü",),
                    ("kabuklu", "deniz"): ("deniz ürünü",),
                    ("kuru", "yemis"): _NUTS, ("sert", "kabuklu"): _NUTS, ("kabuklu", "yemis"): _NUTS,
                    ("aci", "biber"): ("kırmızı pul biber", "kurutulmuş biber", "acı sos", "biber")}
# Olumsuzlama gerektirmeyen diyet sözcükleri (katlanmış önek) -> hariç tutulan kategoriler/kanonikler. Veride diyet
# etiketi yok: uygunluk yalnızca malzeme listesinden çıkarılır (yanıt bunu not eder).
_ANIMAL = _NEG_GROUPS[("et",)]  # vejetaryen = olumsuzlanan 'et' grubu (çorba suyu: et ve tavuk suyu)
_GLUTEN = ("un", "tam buğday unu", "galeta unu", "irmik", "bulgur", "buğday", "şehriye", "makarna", "erişte",
           "tarhana", "yufka", "milföy hamuru", "kadayıf", "güllaç", "ekmek hamuru", "ekmek", "lavaş", "pide", "simit",
           "etimek", "bisküvi", "baton kek", "çavdar unu", "hazır mantı", "hazır pandispanya",
           "nişasta", "yulaf ezmesi")  # türü yazılmamış/buğday nişastası ve yulaf: güvenli taraf (mısır nişastası değil)
_DIETS = {"vegan": _ANIMAL + _DAIRY + ("yumurta", "bal", "peynir mayası"), "vejetaryen": _ANIMAL, "vejeteryan": _ANIMAL,
          "laktoz": _DAIRY, "gluten": _GLUTEN, "colyak": _GLUTEN, "colyag": _GLUTEN,  # çölyağım
          "diyabet": _SUGARS}
# Sağlık gerekçesi yazılınca birlikte dışlanan ürünler (güvenli taraf); 'susam sevmiyorum' tahini dışlamaz
_ALLERGY_ALSO = {"susam": ("tahin", "tahin helvası", "simit"), "fındık": ("çikolata sosu",),
                 "yumurta": ("mayonez", "hazır pandispanya", "baton kek"), "un": ("soya sosu",)}
# Olumsuzlama gerektirmeyen iki sözcüklü diyet öbekleri: 'şeker hastasıyım' -> eklenen şekerler hariç
_DIET_PHRASES = {("seker", "hasta"): _SUGARS}
# Arayüz şeridinde tek çip gösterilen dışlama grupları (yukarıdaki tablolar; kapsayan önce): (etiket, adlar/kategoriler)
EXCLUSION_GROUPS = [("Gluten içerenler", _GLUTEN), ("Hayvansal ürünler (vegan)", _DIETS["vegan"]),
                    ("Et, tavuk, balık ve et/tavuk suyu", _ANIMAL),
                    ("Süt ürünleri", _DAIRY), ("Balık ve deniz ürünü", _GROUP_EXCLUDES[("balik", "balig")]),
                    ("Deniz ürünleri", ("deniz ürünü",)), ("Kuruyemişler", _NUTS),
                    ("Acı biber", _PHRASE_EXCLUDES[("aci", "biber")]), ("Eklenen şeker", _SUGARS),
                    ("Mercimek", _NEG_GROUPS[("mercimek",)]), ("Acı malzemeler", (SPICY,)),
                    ("Fırın", (OVEN,))]
# Metinden hesaplanan dışlamalar (`traits.py`): katlanmış, boşluklu metinde aranır. 'acı biber olmasın' yukarıdaki öbek
# kuralında kalır; 'acı badem' ve 'acıktım' bu kalıba uymaz.
_TRAIT_PATTERNS = [(re.compile(r"\b(?:aci(?:li|yi|ya|dan|si)?(?: (?:hic|cok|pek|fazla|bir|sey\w*|yemek\w*|seven))*"
                               r" (?:yemi\w+|yiyem\w+|yeme[mz]\w*|sevm\w+|istem\w+|olmasin|olmayan|tuketm\w+|hoslanm\w+"
                               r"|dokun\w+|koyma\w*|katma\w*|alerj\w+|dayanam\w+)|acisiz)\b"), SPICY),
                   # 'fırınım yok / bozuk', 'fırınsız', 'fırın kullanmadan'; 'fırın poşetim yok', 'mikrodalga fırınım yok' değil
                   (re.compile(r"(?<!mikrodalga )\bfirin(?:siz|(?:im|imiz|i|da)?(?: (?:da|su|an|hic|artik))*"
                               r" (?:yok|bozu\w+|calismi\w+|olmadan|olmasin|olmayan|kullanma\w*|kullanami\w+|kullanmi\w+"
                               r"|gerekme\w+|gerektirme\w+|istemi\w+))\b"), OVEN)]
# Pişirme yöntemi sözcükleri (katlanmış önek): sonuç yoksa ana malzemeyle yeniden aramada atılır ('tavada balık')
_METHOD_PREFIXES = ("tavada", "firinda", "buharda", "izgarada", "ocakta", "tencerede", "haslama", "kizartma",
                    "airfryer", "mikrodalga", "dudukluda")
# 'Başka öner' / 'bunları beğenmedim' / 'daha hafif bir şey yok mu' (katlanmış): mesajın bütün sözcükleri bu listede (ya da
# önceki isteğin malzemesi/türü) ise aynı istek, gösterilenler atlanarak yeniden aranır
_LIGHTER_WORDS = {"hafif", "agir", "yagli", "yagsiz", "kalorili", "kalorisi"}
_OTHER_CUES = {"baska", "baskasi", "baskalari", "baskalarini", "farkli", "diger", "digerleri", "begenmedim", "begenmedik", "sevmedim",
               "alternatif", "hosuma", "hicbiri", "hicbirini"}
_OTHER_WORDS = _OTHER_CUES | _LIGHTER_WORDS | set("""
bir sey seyler tarif tarifi tarifler tarifin yemek yemekler oneri oneriler oner onerir onerin onerebilir onerebilirsin secenek secenekler
ver verir misin misiniz goster gosterir bul var yok mu mi ne neler bana bunu bunlari bunlar bunlardan hic gitmedi istemiyorum istiyorum
daha biraz az cok fazla lutfen peki ya da de olsun olan yapabilirim yapabiliriz aslinda ama pek
""".split())
_REMOVE_CUES = {"cikar", "cikart", "kaldir", "bitti"}  # çok turda listeden çıkarma: 'domatesi çıkar'
_POS_MARKERS = {"var", "varken", "elimde", "evde", "ama", "ancak", "fakat"}
_STOP = set("""
ve ile ya da veya var yok tuzlu bir ne neler nasil icin gibi mi mu misin musun miyim sadece evde elimde baska sey
tarif tarifi tarifini yemek yemegi yapabilir yapabilirim yapilir yapim yapsam yapayim pisirebilirim pisireyim
oner onerir onerisi olur fikir verir istiyorum lazim kolay hafif aksam aksama bugun cok az biraz tane adet farkli
tamam selam yaparim yapacagim yapacagiz ama ancak fakat onerirsin onerirmisin onerebilir
guzel guzelce lezzetli harika nefis agir
hic fikrim canim cekti
dun yarin sabah ogle ogleden gece
soyle boyle oneri arkadas misafir konuk aile cocuk
bana bize sana onu bunu bunlar bunlardan peki icinde icindeki vardi tekrar soyler hangi kac kadar ayni yesek
elimdekilerle elimdekiler elimdeki malzeme malzemeler malzemelerle malzemeleri yerine yapmak icine icin peki miyiz misiniz musunuz muyuz ekle ekleyin ekledim
""".split())
# Sık konuşma dili yazımları (katlanmış) -> standart yazım; LLM'siz hatta 'war' gibi sözcüklerin bilinmeyen sözcük
# reddini tetiklememesi için. Yalnızca malzeme/yemek adı olmayan işlev sözcükleri.
_COLLOQUIAL = {"war": "var", "vaar": "var", "bi": "bir", "bisey": "sey", "biseyler": "sey", "bisi": "sey",
               "bisiler": "sey", "napsam": "yapsam", "napim": "yapim", "napayim": "yapayim", "naparim": "yaparim",
               "yapcam": "yapacagim", "yapcaz": "yapacagiz", "nolur": "olur", "tmm": "tamam", "slm": "selam"}
_INTERJECTION_RE = re.compile(r"^(?:ya+|a+|e+|hm+|of+|ay+)$")  # 'yaa', 'eee', 'offf' -> 'ya' (durak)
_NUMBER_WORDS = {"iki": 2, "uc": 3, "dort": 4, "bes": 5, "alti": 6, "yedi": 7, "sekiz": 8, "dokuz": 9, "on": 10}
_TOKEN_RE = re.compile(r"[a-zçğıöşüâîû0-9]+|[,.;!?]")
_FUZZY_CUTOFF = 0.85
_FUZZY_MIN_LEN = 5


# Yabancı yazımın Türkçe okunuşa yaklaştırılması (katlanmış metinde): 'souffle' -> 'sufle', 'spaghetti' -> 'spagetti'.
_TURKIFY = (("sh", "s"), ("ch", "c"), ("ph", "f"), ("gh", "g"), ("ou", "u"), ("oo", "u"), ("ee", "i"), ("ff", "f"),
            ("w", "v"), ("x", "ks"), ("q", "k"))
_STOP_SUFFIXES = sorted(set(_SUFFIXES) | {"in", "un", "nin", "nun"}, key=len, reverse=True)
_ADD_VERBS = ("ekle", "koy", "kat", "kullan", "ye", "ic", "sur", "serp")  # katlanmış: eklemek, koymak, yemek, içmek…


# Tek malzeme dışlamasının türevleri (güvenli taraf, 2026-12-23): 'soğan' -> taze/kırmızı soğan, 'sarımsak' ->
# sarımsaklı yoğurt, 'tavuk' -> tavuk suyu. Yalnızca dışlamada; adı başka bir şeyi anlatanlar hariç.
_NOT_DERIVED = {"bal kabağı", "limon tuzu", "peynir mayası"}


def derived_of(base: str, name: str) -> bool:
    """`name`, tek sözcüklü `base` dışlanınca onunla birlikte dışlanan çok sözcüklü kanonik mi."""
    words = name.split()
    return (" " not in base and len(words) > 1 and name not in _NOT_DERIVED
            and (words[-1] == base or words[0] in {base + s for s in ("", "li", "lı", "lu", "lü")}))
