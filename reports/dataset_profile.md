# Veri seti profili — mertbozkurt/turkish-recipe (`datav2.csv`)

Kaynak: `data/raw/datav2.csv` (9,228,594 bayt, UTF-8). Betik: `scripts/profile_dataset.py`.

## 1. Genel

- Toplam satır: **5,252**
- Sütunlar (5): `Title`, `Question`, `Category`, `Materials`, `How-to-do`
- Tamamen aynı (tüm sütunlar) satır sayısı: 96

## 2. Sütun bazında boş oranı

| Sütun | Boş (NaN) | Boş string | Toplam boş oranı |
|---|---|---|---|
| `Title` | 0 | 0 | %0.0 |
| `Question` | 0 | 0 | %0.0 |
| `Category` | 0 | 0 | %0.0 |
| `Materials` | 0 | 0 | %0.0 |
| `How-to-do` | 0 | 0 | %0.0 |

## 3. Kategori dağılımı (toplam 14 kategori, ilk 20)

| Kategori | Tarif | Oran |
|---|---|---|
| Kahvaltı | 782 | %14.9 |
| Tatlı | 660 | %12.6 |
| Hamur-İşi | 578 | %11.0 |
| Yöresel | 469 | %8.9 |
| Ana-Yemek | 453 | %8.6 |
| Salata | 442 | %8.4 |
| Sebze | 434 | %8.3 |
| Kek-Pasta-Kurabiye | 384 | %7.3 |
| Fırında-Yapılan | 379 | %7.2 |
| Çorba | 270 | %5.1 |
| Et | 270 | %5.1 |
| Köfte | 58 | %1.1 |
| Zayıflama | 41 | %0.8 |
| Reçel | 32 | %0.6 |

## 4. `Materials` alanının formatı

- pandas tipi: `{<class 'str'>: 5252}`
- Değer, Python liste **literal'i olan bir string** (ör. `"['500 gr kıyma', ...]"`). `ast.literal_eval` ile listeye çevrilebilen oran: **%100.0**
- 5 ham örnek (CSV'de nasıl duruyorsa):

  - `['125 gr tereyağı (Soğuk olacak)', '1 adet yumurta sarısı', '2 yemek kaşığı pudra şekeri', '3 yemek kaşığı soğuk su', '1 paket vanilya', '1,5-2 su bardağı arası kadar un', 'Limon Kreması İçin:', '1 su bardağı süt', '2 su bardağı su', '3 yemek kaşığı nişasta', '2 yemek kaşığı un', '2 adet yumurta sar …`
  - `['4 adet büyük boy domates', '200 gr kuzu kıyması', '1 adet küçük boy soğan', '1 adet küçük boy kırmızı kapya biber', '1 tatlı kaşığıdomates salçası', 'Kırmızı pul biber', 'Tuz, karabiber', '2 yemek kaşığı su', '2 yemek kaşığı zeytinyağı']`
  - `['2 yemek kaşığı dolusudomates salçası', '2 yemek kaşığı dolusubiber salçası', '1/2 su bardağından biraz fazla zeytinyağı', '1 su bardağı ceviz içi', '1/2 çay bardağıgaleta unu', '3 diş sarımsak', '1 tatlı kaşığı kırmızı pul biber', '1 tatlı kaşığı kekik', '1 tatlı kaşığı kimyon', '1/2 çay kaşığı ka …`
  - `['1 litre süt', '8 yemek kaşığı toz şeker', '3 yemek kaşığı nişasta', '2 yemek kaşığı un', '3 yemek kaşığı kakao', '1 paket vanilya', '1 yemek kaşığı tereyağı', 'Üzeri için:', 'Hindistan cevizi', 'Yeşil toz fıstık']`
  - `['1 adet yufka', '1/2 çay bardağı su', '1/2 çay bardağı zeytinyağı', 'İç Harcı İçin:', 'Lor peynir ya da yarım yağlı beyaz peynir', '1 tutam maydanoz', 'Üzeri İçin:', '1 adet yumurta sarısı', '1 yemek kaşığı zeytinyağı', '1 yemek kaşığı su', 'Çörek otu']`

## 5. Malzeme sayısı dağılımı

| Ölçüm | min | medyan | ortalama | max |
|---|---|---|---|---|
| Liste eleman sayısı (ham) | 1 | 10 | 10.0 | 28 |
| Alt başlıklar (`…:`) hariç | 1 | 9 | 9.3 | 25 |

- Listede alt başlık (ör. `'Üzeri İçin:'`) bulunan tarif oranı: %46.8
- Boş liste olan tarif: 0

## 6. Miktar + birim içeriği (regex, yaklaşık)

- Toplam malzeme satırı (alt başlıklar hariç): 48,877
- Miktar+birim kalıbı içeren malzeme satırı: **%75.8**
- Sayı/miktar sözcüğü ile başlayan malzeme satırı: %81.9
- En az bir malzemesi miktar+birim içeren tarif: %99.4
- Malzemelerinin ≥%80'i miktar+birim içeren tarif: **%45.9**
- Kalıba uymayan örnekler: `8 dal maydanoz`, `5 adetkornişon turşu`, `Karabiber`, `1 yemek kaşığıdomates salçası`, `Maydanoz`, `Az miktar kekik`, `Limon suyu`, `Kızartmak için sıvıyağ`, `Tuz`, `Tuz`

## 7. Ad (`Title`) bazında tekrar

- Tekil başlık: 3,302 / 5,252
- Birden çok kez geçen başlık sayısı: 1435 (bunların kapsadığı satır: 3385; fazlalık satır: 1950)
- Büyük/küçük harf duyarsız fazlalık satır: 1950
- Başlık+malzeme+yapılış birebir aynı fazlalık satır: 1941
- En çok tekrar edenler: Sodalı Köfte (5), Tire Şiş Köfte (5), Dalyan Köfte (5), Fırında Köfteli Patlıcan Yemeği (5), Söğürmeli Kebap (5), Kaşarlı Köfte (5), Yufkalı Şiş Köfte (5), Hatay Kağıt Kebabı (4), Eli Böğründe (4), Avcı Kebabı (4)
- Birebir aynı tarif gruplarından farklı kategorilerde geçenler: 1432 / 1432 (yani tekrarların çoğu aynı tarifin birden çok kategoriye konmasından)

## 7b. Malzeme metni kalite sorunları

- Birim ile malzeme adı bitişik yazılmış satır (ör. `1 tatlı kaşığıdomates salçası`): 2,326 (%4.8)
- İlk elemanı 120 karakterden uzun (tüm liste tek stringe yapışmış gibi görünen) tarif: 29

## 8. Porsiyon / süre bilgisi (metin taraması)

- `kişilik` geçen tarif: **%0.0**
- `dakika` geçen tarif: **%66.1** (çoğu pişirme adımı içindeki süre; toplam hazırlık süresi alanı yok)
- `porsiyon` geçen tarif: %0.7
- `saat` geçen tarif: %16.5
- Veri setinde ayrı porsiyon/süre sütunu **yok**.

## 9. `How-to-do` uzunluğu (karakter)

min 227, medyan 1197, ortalama 1261, max 15858

## 10. Üç tam örnek tarif (kısaltılmış)

### Prenses Tacı Tatlısı  _(Tatlı)_

- **Question:** Prenses Tacı Tatlısı nasıl yapılır?
- **Materials (15):** Vişne Sosu İçin:2 su bardağı vişne suyu1 paket vanilyalı pudingBeyaz Kat İçin:2,5 su bardağı süt6 yemek kaşığı irmik6 yemek kaşığı toz şeker1 paket vanilyaYarım ya da 1 çay bardağı hindistan ceviziKakaolu Kat İçin:2 su bardağı süt5 yemek kaşığı irmik5 yemek kaşığı toz şeker1 yemek kaşığı kakao3 parça bitter çikolata; 2 su bardağı vişne suyu; 1 paket vanilyalı puding; Beyaz Kat İçin:; 2,5 su bardağı süt; 6 yemek kaşığı irmik; 6 yemek kaşığı toz şeker; 1 paket vanilya; Yarım ya da 1 çay bardağı hindistan cevizi; Kakaolu Kat İçin:; 2 su bardağı süt; 5 yemek kaşığı irmik …
- **How-to-do:** Prenses Tacı Tatlısının Vişne Sosu İçin;derin bir tencere içine 2 su bardağı vişne suyu dökün. Üzerine 1 paket vanilyalı puding ekleyip, koyu bir kıvam alana kadar pişirin.Biz bu tatlı için tupperware ın kalıbını kullandık. Siz isterseniz silikon bir kek kalıbını da kullanabilirsiniz.Tupperware kalıbının içini ıslatıp, suyunu süzün. Pişen vişne sosunu kalıbın içine dökün. Oda ısısına geldiğinde buzdolabında kısa bir süre donmasını sağlayın.Prenses Tacı Tatlısının Sade İrmikli Kısmı İçin;derin bi …

### Çikolatalı Poğaça  _(Hamur-İşi)_

- **Question:** Çikolatalı Poğaça nasıl yapılır?
- **Materials (13):** 1 yemek kaşığı dolusu tereyağı (Oda ısısında); 1 su bardağı ılık süt; 1/2 çay bardağı toz şeker; 1 paket instant kuru maya; 1 adet yumurta akı (Sarısı üzerine); 1 çay kaşığı tuz; 1 paket vanilya; 3,5 su bardağı un; İçi İçin:; Kahvaltılık sürülebilir çikolata; Üzeri İçin:; 1 adet yumurta sarısı …
- **How-to-do:** Çikolatalı poğaça için; derin bir kap içine 1 su bardağı ılık süt, 1 paket instant kuru maya ve yarım çay bardağı toz şeker koyun. Maya eriyene kadar güzelce karıştırın. Tarifte kullandığım su bardağı ölçüsü 200 ml dir. Çay bardağı ölçüsü 110 ml dir.Daha sonra kaba 1 yemek kaşığı dolusu yumuşamış tereyağı, 1 adet yumurta akı (sarısı poğaçaların üzeri için kullanılacak), 1 çay kaşığı tuz ve 1 paket vanilya ekleyin. Malzemeleri eliniz ile güzelce karıştırın. Ardından karışımın üzerine 3 buçuk su b …

### Erik Sosu  _(Tatlı)_

- **Question:** Erik Sosu nasıl yapılır?
- **Materials (3):** 1 kilo kırmızı erik; 1 çay bardağı toz şeker; 2 yemek kaşığı nişasta
- **How-to-do:** Erik sosu yapımı için; 1 kiloya yakın kırmızı eriğin çekirdeğini çıkartıp, dilimleyin. İsteğe göre mürdüm eriği ya da anjelika eriği kullanabilirsiniz. Tarifte hem tatlı hem de hafif mayhoş olduğu için anjelika eriği kullandık. Dilimlemiş olduğunuz erikleri mutfak robotu içine koyun. Erikleri püre haline gelene kadar robottan iyice geçirin.Daha sonra robottan geçirdiğiniz erik püresini süzgeçten geçirin. Ardından küçük derin bir tencere içine erik püresini koyun. Erik püresinin üzerine 1 çay bar …
