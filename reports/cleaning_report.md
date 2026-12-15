# Temizleme raporu — mertbozkurt/turkish-recipe

Betik: `src/recipe_assistant/ingest/pipeline.py`. Çıktı: `data/processed/recipes.jsonl`.

## Özet

- Girdi satırı: **5,252**
- Çıktı tarif: **3,311**
- Birleştirilen birebir tekrar (başlık+malzeme+yapılış): 1,941
- Birden çok kategoriye sahip tarif: 1,432
- Aynı başlıklı ama içeriği farklı (olası yakın tekrar) başlık: 9 (kapsadığı tarif: 18)
- Alt başlıklı (`…İçin:`) tarif: 1,585 (%47.9)
- `Materials` listeye çevrilemeyen tarif: 0
- Düzeltilen bitişik birim+ad (`kaşığıdomates`): 1,023
- İlk elemanı yapışık liste (>120 karakter) olan tarif: bölünen 23, bölünemeyen 0
- Bölünen yapışık öğe (tüm konumlar, `Üzeri İçin:Pudra şekeri` dahil): 141
- Porsiyon/süre: veri setinde alan yok; `servings`, `prep_min`, `cook_min` tümü boş.

## Malzeme satırı doluluk oranları (29,628 satır)

| Alan | Dolu | Oran |
|---|---|---|
| `name` | 29,527 | %99.7 |
| `quantity_min` | 24,601 | %83.0 |
| `unit` | 24,110 | %81.4 |
| `note` | 4,387 | %14.8 |
| `group` | 7,238 | %24.4 |
| `optional=True` | 74 | %0.2 |

## Olası yakın tekrarlar (ilk 30)

| Başlık | Farklı içerik sayısı |
|---|---|
| Et Şinitzel | 2 |
| Kereviz Yemeği | 2 |
| Muhallebili Kemalpaşa Tatlısı | 2 |
| Terbiyeli Şehriye Çorbası | 2 |
| Islak Kek | 2 |
| Portakallı Kek | 2 |
| Havuçlu Kek | 2 |
| Çilekli Muhallebi | 2 |
| Peynirli Kek | 2 |

## En sık 50 birim

| Birim | Satır |
|---|---|
| adet | 5,144 |
| yemek kaşığı | 4,982 |
| su bardağı | 4,460 |
| paket | 1,575 |
| gr | 1,470 |
| çay bardağı | 1,466 |
| çay kaşığı | 1,191 |
| tatlı kaşığı | 1,100 |
| tutam | 775 |
| diş | 747 |
| demet | 247 |
| lt | 161 |
| dilim | 131 |
| damla | 108 |
| kg | 98 |
| sap | 93 |
| dal | 59 |
| kase | 53 |
| ml | 52 |
| şişe | 40 |
| kutu | 38 |
| parça | 38 |
| yaprak | 29 |
| kavanoz | 25 |
| kangal | 10 |
| kahve fincanı | 10 |
| baş | 8 |

## En sık 100 malzeme adı

| # | Ad | Satır |
|---|---|---|
| 1 | tuz | 2,125 |
| 2 | un | 1,311 |
| 3 | zeytinyağı | 1,273 |
| 4 | toz şeker | 1,127 |
| 5 | tereyağı | 1,124 |
| 6 | yumurta | 999 |
| 7 | süt | 828 |
| 8 | karabiber | 716 |
| 9 | soğan | 706 |
| 10 | sarımsak | 615 |
| 11 | su | 614 |
| 12 | maydanoz | 597 |
| 13 | kabartma tozu | 587 |
| 14 | yoğurt | 579 |
| 15 | sıvı yağ | 579 |
| 16 | vanilya | 544 |
| 17 | domates salçası | 502 |
| 18 | limon suyu | 391 |
| 19 | yumurta sarısı | 381 |
| 20 | domates | 378 |
| 21 | kırmızı pul biber | 354 |
| 22 | patates | 331 |
| 23 | havuç | 313 |
| 24 | dereotu | 299 |
| 25 | kırmızı toz biber | 285 |
| 26 | sıvıyağ | 285 |
| 27 | kekik | 223 |
| 28 | sıcak su | 219 |
| 29 | pudra şekeri | 218 |
| 30 | rendelenmiş kaşar peynir | 217 |
| 31 | yeşil biber | 214 |
| 32 | nişasta | 210 |
| 33 | kimyon | 207 |
| 34 | kıyma | 203 |
| 35 | kakao | 180 |
| 36 | tuz, karabiber | 177 |
| 37 | ılık su | 169 |
| 38 | kuru soğan | 163 |
| 39 | galeta unu | 143 |
| 40 | kuru nane | 143 |
| 41 | beyaz peynir | 140 |
| 42 | biber salçası | 130 |
| 43 | rendelenmiş sarımsak | 130 |
| 44 | irmik | 120 |
| 45 | kabak | 119 |
| 46 | pirinç | 109 |
| 47 | kırmızı kapya biber | 108 |
| 48 | ılık süt | 108 |
| 49 | konserve mısır | 106 |
| 50 | instant kuru maya | 101 |
| 51 | mayonez | 100 |
| 52 | patlıcan | 99 |
| 53 | yufka | 98 |
| 54 | hindistan cevizi | 97 |
| 55 | susam | 95 |
| 56 | taze soğan | 87 |
| 57 | dövülmüş ceviz | 86 |
| 58 | sirke | 85 |
| 59 | sivri biber | 83 |
| 60 | bitter çikolata | 79 |
| 61 | yumurta akı | 75 |
| 62 | sıvı krema | 73 |
| 63 | kırmızı biber | 72 |
| 64 | soğuk süt | 71 |
| 65 | salatalık | 71 |
| 66 | çörek otu | 69 |
| 67 | kültür mantarı | 68 |
| 68 | mısır unu | 68 |
| 69 | tarçın | 66 |
| 70 | karbonat | 65 |
| 71 | elma sirkesi | 65 |
| 72 | limon | 64 |
| 73 | haşlanmış nohut | 61 |
| 74 | tavuk göğsü | 59 |
| 75 | ıspanak | 55 |
| 76 | kırık ceviz | 53 |
| 77 | karnabahar | 52 |
| 78 | nar ekşisi | 52 |
| 79 | kaşar peynir | 52 |
| 80 | süt kreması | 49 |
| 81 | tahin | 48 |
| 82 | sucuk | 47 |
| 83 | limon kabuğu rendesi | 47 |
| 84 | adetközlenmiş kırmızı biber | 44 |
| 85 | adetkornişon turşu | 44 |
| 86 | arpa şehriye | 44 |
| 87 | süzme yoğurt | 43 |
| 88 | yeşil mercimek | 43 |
| 89 | damla çikolata | 43 |
| 90 | köri | 42 |
| 91 | mantar | 42 |
| 92 | kırmızı mercimek | 41 |
| 93 | buğday nişastası | 41 |
| 94 | kuşbaşı doğranmış et | 39 |
| 95 | pekmez | 39 |
| 96 | kornişon turşu | 39 |
| 97 | semizotu | 37 |
| 98 | taze nane | 37 |
| 99 | ceviz içi | 36 |
| 100 | krem şanti tozu | 36 |

## Ayrıştırılamayan satırlar (toplam 101, tekil 68; ilk 30 tekil)

- `Kızartmak için 3 yemek kaşığı sıvı yağ`
- `Yoğurmak için 1 su bardağına yakın su`
- `1 kilo patlıcan veya 1 konserveközlenmiş patlıcan`
- `İsteğe göre sarımsak tozu ya da 1 diş sarımsak`
- `250gr kuşbaşı doğranmış ciğer`
- `1/2 ya da 1 su bardağı arası sıcak su`
- `500 gr patlıcan veya 1/2 konserveközlenmiş patlıcan`
- `Küçük 1 çay bardağı zeytinyağı`
- `Büyük 1 çay bardağı zeytinyağı`
- `1 adet küçük boy havuç/li>1 adet orta boy domates`
- `3 adet orta boy domates ya da 1 yemek kaşığıdomates salçası`
- `1,5 su bardağı + 2 yemek kaşığı dolusu un`
- `1 yemek kaşığı gül suyu ya da 1 tatlı kaşığı vanilya`
- `2,5 su bardağı un + 1 yemek kaşığı un`
- `3 yemek kaşığı zeytinyağı/li>1 çay kaşığı tuz`
- `1 adet çerliston biber ya da 2 adet sivri biber`
- `1 su bardağı un + 2 yemek kaşığı un`
- `Dövülmüş 2 diş sarımsak`
- `Kızartmak için 1 çay bardağı sıvıyağ`
- `Küçük 1 diş sarımsak`
- `4 yemek kaşığı dolusu`
- `3 su bardağı + 2 yemek kaşığı kadar un`
- `1 su bardağı un + 1 yemek kaşığı dolusu un`
- `1/2 su bardağı un + 1 yemek kaşığı un`
- `2 su bardağı un + 2 yemek kaşığı un`
- `1 su bardağı un + 1 yemek kaşığı un`
- `1,5 su bardağı + 1 yemek kaşığı tepeleme un`
- `1,5 su bardağı un + 2 yemek kaşığı un`
- `2,5 su bardağı un + 4 yemek kaşığı un`
- `2,5 su bardağı un + 2 yemek kaşığı un`
