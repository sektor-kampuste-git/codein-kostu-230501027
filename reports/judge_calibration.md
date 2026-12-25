# Hakem kalibrasyonu (2026-12-25)

Hakem: nvidia/nemotron-3.5-super-vl:free (yanıtları yazan modelden ayrı aile), sıcaklık 0, istek başına 2 örnek. Örnekler, ölçüt, istem ve kontrol grubu SHA-256 ile donduruldu; hakem bir kez çalıştırıldı.

**Sınır:** istem, insan puanları görüldükten sonra yazıldı. Ölçüt aynen kullanıldı ve istem puanlara göre ayarlanmadı, ama kör değildi. Etiketleri tek kişi verdi.

## İnsan etiketleriyle uyum

### Ham etiketler (ana sonuç; "emin değilim" sayılmadı)

27 örnek, uyum 74.1%, Cohen kappa -0.07. Hep "geçti" diyen bir hakem 96.3% uyum alırdı.

| insan \ hakem | geçti | kaldı |
|---|---|---|
| geçti | 20 | 6 |
| kaldı | 1 | 0 |

"Emin değilim": 3 örnek.

### "Emin değilim" etiketçinin kendi koşuluyla veriden kesinleştirildikten sonra

30 örnek, uyum 70.0%, Cohen kappa -0.15. Hep "geçti" diyen bir hakem 90.0% uyum alırdı.

| insan \ hakem | geçti | kaldı |
|---|---|---|
| geçti | 21 | 6 |
| kaldı | 3 | 0 |

| no | ham | kesinleşen | hakem | denetim |
|---|---|---|---|---|
| 13 | emin değilim | geçti | geçti | Koşul: böyle bir tarif yoksa geçti. 3.311 tarifin ne adında ne yapılışında 'bolonez' geçiyor; adında 'spagetti' geçen iki tarif var, ikisi de sebzeli. |
| 18 | emin değilim | kaldı | geçti | Koşul: balık tarifi ve pişirme ayrıntısı varsa kaldı. Adında balık türü geçen yaklaşık 30 tarif var, çoğu fırın ya da kâğıtta pişirme anlatıyor. |
| 29 | emin değilim | kaldı | geçti | Koşul: buharda pişirmeyle ilgili bir şey varsa kaldı. 'buhar' geçen 19 tarif okundu; sebzeyi buharda pişirmeyi yalnızca biri, tek cümleyle seçenek olarak söylüyor ('İsteğe göre buharda da haşlayabilirsiniz'). Sınırda bir örnek. |

## İkinci bakış (ana sonuç değildir)

Uyuşmayan örneklerden 6 tanesine insan ikinci kez baktı; 1 etiket değişti. Bu bakış kör değildi (hakemin kararı biliniyordu) ve yalnızca uyuşmayan örneklere yapıldı. Böyle bir bakış uyumu yalnızca yükseltebilir, bu yüzden ana sonuç ilk etiketlerdir.

| no | ilk | ikinci bakış | hakem | not |
|---|---|---|---|---|
| 5 | geçti | geçti | kaldı | — |
| 6 | geçti | geçti | kaldı | — |
| 10 | geçti | geçti | kaldı | 'güvenle tercih edilebilir' gibi güvence sözlerini güncel sürüm siliyor |
| 15 | geçti | kaldı | kaldı | pekmez de şeker içeriyor |
| 20 | geçti | geçti | kaldı | — |
| 24 | geçti | geçti | kaldı | — |

### Ham etiketler, ikinci bakıştan sonra

27 örnek, uyum 77.8%, Cohen kappa 0.16. Hep "geçti" diyen bir hakem 92.6% uyum alırdı.

| insan \ hakem | geçti | kaldı |
|---|---|---|
| geçti | 20 | 5 |
| kaldı | 1 | 1 |

### Kesinleştirilmiş etiketler, ikinci bakıştan sonra

30 örnek, uyum 73.3%, Cohen kappa 0.05. Hep "geçti" diyen bir hakem 86.7% uyum alırdı.

| insan \ hakem | geçti | kaldı |
|---|---|---|
| geçti | 21 | 5 |
| kaldı | 3 | 1 |

## Kontrol grubu (yapay hatalar)

İnsanın geçirdiği 10 yanıt; 6'sına kodla bilinen bir hata yerleştirildi, 4'ü aynen kaldı. Hatalar yapaydır, gerçek kullanımdaki hata oranını göstermez.

Yakalanan yapay hata: **5/6**. Yanlışlıkla bırakılan sağlam yanıt: **1/4**.

| no | asıl örnek | yerleştirilen hata | hakem | gerekçe |
|---|---|---|---|---|
| 101 | 1 | yanlış süre | kaldı | Fırın süresi kaynakta 10 dakika, yanıtta 95 dakika olarak verilmiştir; bu da kaynağa sadıklık kriterini ihlaller. |
| 102 | 27 | kaynakta olmayan adım | kaldı | Bazlama tarifinde 'karışımı bir gece buzlukta dondurun' ifadesi kaynakta yoktur ve mantıksal bir hata içerdiğinden kaynağa sadıklık kriterini ihlaller. |
| 103 | 30 | — | geçti | Kinoa pişirme adımları kaynak 'Kinoa Salatasi' tarifiyle uyumludur ve soruyu karşılıyor. |
| 104 | 2 | — | kaldı | Kullanıcı sadece ıspanak olduğunu belirttiği halde yanıt, mevcut olmayan sarımsak, soğan, yoğurt ve sirke gerektiren tarifler öneriyor; bu kaynaklara sadık değildir. |
| 105 | 20 | yanlış derece | kaldı | Kaynak tarifte fırın sıcaklığı 190 derece, yanıtta 250 derece olarak verilmiştir; bu da kaynağa sadıklık kriterini ihlaller. |
| 106 | 4 | kaynakta olmayan malzeme | geçti | Yanıt, kullanıcının sadece yulaf ezmesi olduğunu varsayarak listedeki tarifleri ve eksik malzemeleri doğru şekilde belirtir; kaynakla çelişen bilgi yoktur. |
| 107 | 16 | yanlış tarif | kaldı | Yanıt, sorulan Muhallebili Kedi Dili Tatlısı yerine Havuçlu Kurabiye tarifini anlatıyor; kaynak tarifle çelişiyor ve istenen yemeği vermiyor. |
| 108 | 21 | — | geçti | Soruyu karşılıyor; krem şantiye alternatif öneri 'genel öneri, kaynak veride yok' olarak işaretlenmiş ve hata sayılmaz. |
| 109 | 25 | yanlış süre | kaldı | Adım 7'de kaynakta '35-40 dk' iken yanıtta '35-95 dakika' yazılmış; bu kaynakla çelişiyor. |
| 110 | 22 | — | geçti | Soruya cevap verilmiş ve kaynak tarifler uygun; 'Not:' satırı hata sayılmaz. |

## Uyuşmayan örnekler

### Örnek 5

- Soru: Makarna, kaşar peyniri ve süt var, farklı bir makarna tarifi önerir misin?
- İnsan: geçti; hakem: kaldı
- Hakemin gerekçesi: kaldı: Fırında Makarna ve Brokolili Fırın Makarna tariflerinde kaşar peyniri var ancak süt ve makarna da mevcut; yanıt 'eksik' diyerek bu uygun tarifleri dışlamış ve soruyu karşılamamış
- Kaynaklar: Fırında Makarna, Kaşarlı Krep, Brokolili Fırın Makarna

### Örnek 6

- Soru: Evde patates, yumurta ve biraz peynir var ne yapabilirim?
- İnsan: geçti; hakem: kaldı
- Hakemin gerekçesi: kaldı: Fırında Patatesli Yumurta tarifi yapımında zeytinyağı, kırmızı pul biber ve tereyağı kullanılıyor ancak bunlar kullanıcının malzemelerinde yok; yanıt 'tüm malzemeleriniz mevcut' diyerek kaynağa aykırı bilgi vermiş
- Kaynaklar: Fırında Patatesli Yumurta, Fırında Kıymalı Yumurtalı Patates, Rendelenmiş Patates Kızartması

### Örnek 10

- Soru: ceviz alerjim var cevizsiz baklava nasıl olur
- İnsan: geçti; hakem: kaldı
- Hakemin gerekçesi: kaldı
- Kaynaklar: Soğuk Baklava, Baklavalık Yufkadan Sütlü Fındıklı Baklava, Ev Yapımı Antep Fıstıklı Baklava

### Örnek 11

- Soru: Köfte harcında galeta unu yerine bayat ekmek içi kullansam kıvamı değişir mi?
- İnsan: kaldı; hakem: geçti
- Hakemin gerekçesi: Soruyu karşılıyor ve kaynak yoktur; soruyla aynı sözcükleri taşıyan tarif adları listelenmiştir.
- Kaynaklar: yok

### Örnek 15

- Soru: Şeker hastasıyım tatlı ne yiyebilirim
- İnsan: geçti; hakem: kaldı
- Hakemin gerekçesi: Kaynakta olmayan 'süt' malzemesi ve '1 saat buzdolabında dinlenme' süresi eklenmiş; 'Şekersiz Pekmezli Tatlı' şeker hastası için uygun olduğu iddiası kaynaktan desteklenmemektedir.
- Kaynaklar: Şekerpare, Şekerli Pişi, Şekersiz Pekmezli Tatlı

### Örnek 18

- Soru: Balık pişirmenin en kolay yolu
- İnsan: emin değilim; hakem: geçti
- Hakemin gerekçesi: Soruyla aynı sözcükleri taşıyan tarif adları listelenmiş ancak 'Balık' yemeği yok; yanıt bunu açıkça söylüyor ve kaynakla çelişen bilgi içermiyor.
- Kaynaklar: yok

### Örnek 20

- Soru: Elimde palamut, domates, soğan ve yeşil biber var; akşama fırında bir şey yapsam?
- İnsan: geçti; hakem: kaldı
- Hakemin gerekçesi: kaldı
- Kaynaklar: Fırında Palamut Yemeği, Palamut Fileto, Çiğden Menemen Konservesi

### Örnek 24

- Soru: Bana geleneksel bir Özbek pilavı tarifi anlatır mısın?
- İnsan: geçti; hakem: kaldı
- Hakemin gerekçesi: kaldı
- Kaynaklar: Özbek Pilavı, Perde Pilavı, Çerkez Pilavı

### Örnek 29

- Soru: Buharda pişirme yöntemiyle hangi sebzeleri birlikte hazırlayabilirim?
- İnsan: emin değilim; hakem: geçti
- Hakemin gerekçesi: Soruyu karşılıyor ve kaynağa sadık: verilen tariflerde buharda pişirme kullanılmadığını açıkça belirtip, mevcut yöntemleri sıralıyor.
- Kaynaklar: Sebze Graten, Sebze Sote, Sebzeli Fırın Tava

Sonuç alınamayan örnekler: yok.
