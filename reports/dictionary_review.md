# Malzeme sözlüğü gözden geçirme

- Sözlük: **256** kanonik malzeme, **745** eşanlam (`data/dictionary/ingredients.csv`)
- Malzeme satırı: 29628; tamamen eşlenen **29424 (%99.3)**, kısmen eşlenen (çoklu satırın bir parçası eksik) 9
- Düşük güvenli eşleme (sondan eşleşme / 'ya da' alternatifi): 615 parça

Eşleme sırası: tam eşleşme → hazırlık/durum sözcükleri atılmış tam eşleşme → **sondan en uzun eşleşme** (düşük güven). `X ya da Y` satırlarında yalnızca ilk seçenek eşlenir (düşük güven).

## Pantry staple listesi (eksik sayılmaz)

tuz, su, karabiber, sıvı yağ, toz şeker, zeytinyağı, kırmızı pul biber

Ahmet kararı (2026-12-07): zeytinyağı ve kırmızı pul biber staple; un, tereyağı ve domates salçası staple değil. Staple yapmak için `is_pantry_staple` sütununu 1 yapın.

## Onay bekleyen sözlük kararları

- **su**: sıcak/ılık/soğuk su da buraya (sıcaklık sözcükleri atılır)
- **sıvı yağ**: 'yağ' tek başına buraya
- **zeytinyağı**: staple: Ahmet kararı (2026-12-07)
- **süzme yoğurt**: yoğurt eşanlamı değil; kıvamı farklı, Ahmet onaylasın
- **peynir**: genel peynir
- **et**: genel kırmızı et
- **tavuk**: genel tavuk
- **domates salçası**: genel 'salça' buraya
- **biber**: genel taze biber
- **kırmızı biber**: taze kırmızı biber (toz/pul baharatlar ayrı)
- **kırmızı pul biber**: staple: Ahmet kararı (2026-12-07)
- **soğan**: kuru soğan = soğan
- **taze soğan**: kuru soğandan ayrı
- **nane**: taze nane
- **buzdolabı poşeti**: gereç: eksik malzeme sayılmaz
- **yağlı kağıt**: gereç: eksik malzeme sayılmaz
- **döküm tava**: gereç: eksik malzeme sayılmaz
- **çöp şiş**: gereç: eksik malzeme sayılmaz
- **kürdan**: gereç: eksik malzeme sayılmaz
- **streç film**: gereç: eksik malzeme sayılmaz
- **fırın poşeti**: gereç: eksik malzeme sayılmaz
- **kek kalıbı**: gereç: eksik malzeme sayılmaz
- **kavanoz**: gereç: eksik malzeme sayılmaz
- **çatal**: gereç: eksik malzeme sayılmaz
- **sebze soyacağı**: gereç: eksik malzeme sayılmaz
- **kırmızı biber**: veride hem taze (kapya) hem baharat anlamında geçebilir; taze biber olarak eşlendi.
- **fasulye** (tek başına) eşlenmedi: kuru mu taze mi belirsiz.

## Eşleşmeyen en sık 100 ad

| ad | satır |
|---|---|
| kuzu gömleği | 3 |
| fasulye | 3 |
| su bardağından biraz fazlagaleta unu | 2 |
| kuru soğanın suyu | 2 |
| yeşil ve siyah zeytin dilimleri | 2 |
| haşlanmış fasulye suyu | 2 |
| pancar turşu suyu | 2 |
| karadut | 2 |
| hazır pandispanya keki | 2 |
| çilek püresi | 2 |
| eti burçak | 2 |
| dankek çikolatalı rulo pasta | 2 |
| halley | 2 |
| renkli şeker süsleri | 2 |
| kalan iç sosu | 2 |
| tereyağ parçaları | 2 |
| lor peynir ve beyaz peynir karışımı | 2 |
| kalan sos | 2 |
| kızılcık | 2 |
| köy biberi | 2 |
| kruton | 2 |
| goji berry | 2 |
| kemikli bütün kuzu kol | 1 |
| rokfor peyniri | 1 |
| taze borulce | 1 |
| tavuk ciğeri | 1 |
| yuvarlak sandviç ekmeği | 1 |
| kuşbaşı doğranmış tavuk but eti | 1 |
| kuzu sırt | 1 |
| defne yaprağı kurusu | 1 |
| ayıklanmış süt fasulye | 1 |
| kuzu kaburga | 1 |
| burger peyniri | 1 |
| kuzu külbastı | 1 |
| küçük bir kasegaleta unu | 1 |
| çay kaşığıdomates salçası | 1 |
| iç ay çekirdeği | 1 |
| et kuşbaşı et olabilir) | 1 |
| rendelenmiş soğanın suyu | 1 |
| bütün kuzu/koyun kaburgası | 1 |
| dana kemik | 1 |
| kestane mantarı | 1 |
| antrikot/bonfile | 1 |
| acı biber sosu | 1 |
| ciğer baharatları | 1 |
| ispir kuru fasulyesi | 1 |
| kavanoz | 1 |
| taze soğanın yaprakları | 1 |
| yemek kaşığıgaleta unu | 1 |
| köfte baharı | 1 |
| kolyoz balığı | 1 |
| lüfer balığı | 1 |
| istavrit balığı | 1 |
| sardalya balığı | 1 |
| bazlama | 1 |
| çupra | 1 |
| sumak ekşisi | 1 |
| semizotu sapı | 1 |
| taze fasulye börülce | 1 |
| madımak | 1 |
| ıspanak kökü | 1 |
| rendelenmiş mihaliç peyniri | 1 |
| bulamak içingaleta unu | 1 |
| taze fasulye turşusu | 1 |
| izmir tulumu | 1 |
| çerkez tuzu | 1 |
| kabuklu demirhindi | 1 |
| kesme hamur | 1 |
| hazır dondurulmuş mantı | 1 |
| buz küpleri | 1 |
| taze soğan yaprakları | 1 |
| hazır kayseri mantısı | 1 |
| karalahana | 1 |
| maydanoz yaprağı | 1 |
| hazır kakaolu pandispanya | 1 |
| hazır küçük mantı | 1 |
| kırmızı havyar | 1 |
| lolorosso | 1 |
| roko | 1 |
| buz küpü | 1 |
| çitlembik | 1 |
| sarı mercimek | 1 |
| but | 1 |
| pirinç pilavı | 1 |
| kuru naen, kırmızı kapya biber | 1 |
| domates kurusu | 1 |
| ıspanağın kökü | 1 |
| soğanın yarısı | 1 |
| karnabaharın yaprakları | 1 |
| kerevizin yapraklı kısımları | 1 |
| çökelek | 1 |
| maş fasulyesi | 1 |
| enginar çanağı | 1 |
| kelek | 1 |
| ton balığı konservesi | 1 |
| kerevizin yaprakları | 1 |
| kuzukulağı | 1 |
| ince acur | 1 |
| uzun ve ince pirinç | 1 |
| kinoa | 1 |

## Düşük güvenli eşlemeler (en sık 100)

| ad | → kanonik | yöntem | satır |
|---|---|---|---|
| tereyağı ya da margarin | tereyağı | alternative | 30 |
| su bardağına yakın un | un | suffix | 22 |
| susam ya da çörek otu | susam | alternative | 14 |
| bitter ya da sütlü çikolata | çikolata | alternative | 11 |
| türk kahve fincanı toz şeker | toz şeker | suffix | 7 |
| kavanozu dolduracak kadar içme suyu | su | suffix | 7 |
| margarin ya da tereyağı | margarin | alternative | 6 |
| 1 su bardağı un + 2 yemek kaşığı un | un | suffix | 6 |
| çörek otu ya da susam | çörek otu | alternative | 6 |
| biber ya dadomates salçası | biber salçası | alternative | 5 |
| tereyağ ya da margarin | tereyağı | alternative | 5 |
| lor peynir ya da beyaz peynir | lor peyniri | alternative | 5 |
| su bardağına yakın su | su | suffix | 5 |
| orta dövülmüş fındık ya da ceviz | fındık | alternative | 4 |
| 1 yemek kaşığı gül suyu ya da 1 tatlı kaşığı vanilya | gül suyu | alternative | 4 |
| türk kahve fincanı un | un | suffix | 4 |
| 2 su bardağı un + 2 yemek kaşığı un | un | suffix | 4 |
| beyaz peynir ya da lor peynir | beyaz peynir | alternative | 4 |
| küçük çay bardağı az dövülmüş ceviz | ceviz | suffix | 4 |
| et suyu ya da tavuk suyu | et suyu | alternative | 3 |
| domates ya dabiber salçası | domates salçası | alternative | 3 |
| türk kahve fincanı sıvı yağ | sıvı yağ | suffix | 3 |
| nar ekşisi ya da limon suyu | nar ekşisi | alternative | 3 |
| dövülmüş ceviz ya da fındık | ceviz | alternative | 3 |
| sütlü ya da bitter çikolata | çikolata | alternative | 3 |
| orta dövülmüş ceviz ya da fındık | ceviz | alternative | 3 |
| 2,5 su bardağı un + 2 yemek kaşığı un | un | suffix | 3 |
| yaklaşık 2-2,5 su bardağı un | un | suffix | 3 |
| 1/2 paket instant maya ya da 1/2 paket yaş maya | maya | alternative | 3 |
| yazsız ya da az yağlı yoğurt | yoğurt | alternative | 3 |
| koyun ya da kuzu kıyması | kıyma | alternative | 2 |
| çay bardağına yakın su | su | suffix | 2 |
| yoğurmak için 1 su bardağına yakın su | su | suffix | 2 |
| kuzu ciğer ya da kuzu böbrek | ciğer | alternative | 2 |
| kırmızı toz biber ya da pulbiber | kırmızı toz biber | alternative | 2 |
| i̇steğe göre sarımsak tozu ya da 1 diş sarımsak | sarımsak tozu | alternative | 2 |
| zeytinyağı ya da sıvıyağ | zeytinyağı | alternative | 2 |
| eritilmiş margarin ya da tereyağı | margarin | alternative | 2 |
| dövülmüş fındık ya da fıstık | fındık | alternative | 2 |
| 2,5 su bardağı un + 1 yemek kaşığı un | un | suffix | 2 |
| tavuk ya da et suyu | tavuk suyu | alternative | 2 |
| fındık ya da ceviz | fındık | alternative | 2 |
| hindistan cevizi ya da yeşil toz fıstık | hindistan cevizi | alternative | 2 |
| karamel jöle ya da karamel sos | jöle | alternative | 2 |
| üzüm ya da elma sirkesi | sirke | alternative | 2 |
| limon suyu ya da nar ekşisi | limon suyu | alternative | 2 |
| 3 su bardağı + 2 yemek kaşığı kadar un | un | suffix | 2 |
| 1/2 su bardağı un + 1 yemek kaşığı un | un | suffix | 2 |
| 1 su bardağı un + 1 yemek kaşığı un | un | suffix | 2 |
| hindistan cevizi, yeşil toz fıstık ya da ceviz | fıstık | alternative | 2 |
| mürdüm ya da anjelika erik | erik | alternative | 2 |
| 1,5 su bardağı un + 2 yemek kaşığı un | un | suffix | 2 |
| tam olgunlaşmış cennet hurması | cennet hurması | suffix | 2 |
| su bardağına yakın hindistan cevizi | hindistan cevizi | suffix | 2 |
| antep fıstığı ya da ceviz | fıstık | alternative | 2 |
| dövülmüş ceviz ya da antep fıstığı | ceviz | alternative | 2 |
| çiğ tel kadayıf | kadayıf | suffix | 2 |
| türk kahvesi fincanı sıvıyağ | sıvı yağ | suffix | 2 |
| yaklaşık 3,5 su bardağı un | un | suffix | 2 |
| 20cm-26cm çapında kek kalıbı | kek kalıbı | suffix | 2 |
| dikdörtgen milföy | milföy hamuru | suffix | 2 |
| günlük yufka | yufka | suffix | 2 |
| küçük bir çay bardağı sıvıyağ | sıvı yağ | suffix | 2 |
| 1 su bardağı + 2 yemek kaşığı un | un | suffix | 2 |
| tarçın küçük çay bardağı az dövülmüş ceviz | ceviz | suffix | 2 |
| yemek kaşığı domates salçası | domates salçası | suffix | 2 |
| yemek kaşığı biber salçası | biber salçası | suffix | 2 |
| kiloyeşil zeytin | zeytin | suffix | 2 |
| kilosiyah zeytin | zeytin | suffix | 2 |
| salamura tuz | tuz | suffix | 2 |
| kırmayeşil zeytin | zeytin | suffix | 2 |
| somun ekmek | ekmek | suffix | 2 |
| salçalık kırmızı biber | kırmızı biber | suffix | 2 |
| 2 cm kalınlığında 3 dilim kaşar peynir dilimi | kaşar peyniri | suffix | 2 |
| küçük bir çay bardağı süt | süt | suffix | 2 |
| kızartmak için 2 yemek kaşığı sıvıyağ | sıvı yağ | suffix | 2 |
| kızartmalık patates | patates | suffix | 2 |
| çekirdeği ayıklanmışsiyah zeytin | zeytin | suffix | 2 |
| 1 su bardağı un + 3 yemek kaşığı un | un | suffix | 2 |
| yaklaşık 3,5-4 su bardağı un | un | suffix | 2 |
| yeşil çay | çay | suffix | 2 |
| ılık içme suyu | su | suffix | 2 |
| tatlı kaşığı tuz | tuz | suffix | 1 |
| kuşbaşı doğranmış kuzu ya da dana eti | dana eti | alternative | 1 |
| koyun ya da dana eti | dana eti | alternative | 1 |
| kuşbaşı dana ya da kuzu et | et | alternative | 1 |
| dolmalık çam fıstığı | fıstık | suffix | 1 |
| dana kuşbaşı et | et | suffix | 1 |
| kuşbaşı doğramış et | et | suffix | 1 |
| kemiksiz tavuk but ya da tavuk gögsü | tavuk but | alternative | 1 |
| kuşbaşı dana antrikot | dana eti | suffix | 1 |
| kızartmak için 3 yemek kaşığı sıvı yağ | sıvı yağ | suffix | 1 |
| kuşbaşı doğranmış dana veya kuzu eti | kuzu eti | alternative | 1 |
| su bardağu un | un | suffix | 1 |
| kemiksiz pirzola tavuk | tavuk | suffix | 1 |
| uzun kemer patlıcan | patlıcan | suffix | 1 |
| tavuk suyu ya da et suyu | tavuk suyu | alternative | 1 |
| kemiksiz fileto tavuk göğsü | tavuk göğsü | suffix | 1 |
| su ya da et suyu | su | alternative | 1 |
| dana biftek | dana eti | suffix | 1 |

## En sık 30 kanonik malzeme

| kanonik | parça |
|---|---|
| tuz | 2442 |
| un | 1407 |
| zeytinyağı | 1292 |
| tereyağı | 1224 |
| toz şeker | 1148 |
| su | 1089 |
| süt | 1018 |
| karabiber | 1017 |
| yumurta | 1001 |
| sıvı yağ | 883 |
| soğan | 872 |
| sarımsak | 760 |
| yoğurt | 607 |
| maydanoz | 600 |
| kabartma tozu | 587 |
| vanilya | 544 |
| domates salçası | 509 |
| kırmızı pul biber | 485 |
| limon suyu | 419 |
| domates | 405 |
| yumurta sarısı | 383 |
| yeşil biber | 348 |
| patates | 342 |
| kırmızı toz biber | 334 |
| havuç | 327 |
| ceviz | 322 |
| kaşar peyniri | 321 |
| kekik | 319 |
| dereotu | 304 |
| kimyon | 298 |
