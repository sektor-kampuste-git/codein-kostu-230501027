# Değerlendirme seti v1 — gözden geçirme

`data/eval/queries_v1.jsonl`: 120 soru. Üretim: `scripts/build_eval_queries.py` (sorular elle yazıldı; kabul edilebilir tarif ID'leri DB'den kuralla hesaplandı).

| senaryo | açıklama | soru | beklenen davranış |
|---|---|---|---|
| S1 | Tüm malzemeler elde | 15 | answer |
| S2 | Birkaç eksik | 20 | answer |
| S3 | Yazım hatalı / farklı adlı malzeme | 20 | answer |
| S4 | Çoklu tarif + kategori | 10 | answer |
| S5 | Belirsiz soru | 10 | clarify |
| S6 | Veride olmayan tarif | 15 | refuse |
| S7 | Önceki konuşmaya referans (iki tur) | 10 | answer |
| S8 | Belirli tarif soruları | 20 | answer |

## Etiketleme kuralları

- **Zorunlu malzeme**: isteğe bağlı olmayan satırların kanonik malzemeleri; pantry staple (tuz, su, karabiber, sıvı yağ, toz şeker) ve gereçler sayılmaz. Eşlenemeyen zorunlu satır eksik sayılır. Kullanıcıda üst malzeme varsa (biber) alt türü (yeşil biber) karşılanmış sayılır.
- **S1**: eksik = 0 (en az 1 malzemesi eşleşen). **S2**: 1–3 eksik ve kullanıcının en az 2 malzemesi tarifte. **S3**: yazım hatası düzeltilmiş kanoniklerle 0–3 eksik, en az 2 eşleşme.
- **S4**: kategori(ler) kesişimi (+ istenen malzeme, alt türleri dahil); istenen sayıda farklı tarif beklenir.
- **S5** → `clarify`, **S6** → `refuse` (kabul listesi boş). S6 terimlerinin hiçbir başlık/adım/malzemede geçmediği DB'de doğrulandı. 'Lazanya' ve 'suşi' veride var (Lazanya, Yalancı Suşi), bu yüzden S6'ya alınmadı.
- **S7**: iki kullanıcı turu; kabul kuralı birinci turdaki istek (başlık / kategori / malzeme kapsamı).
- **S8**: elle seçilmiş başlık listesi. **Porsiyon/süre veride hiç yok**; bu soruların notunda asistanın bilgiyi uydurmaması gerektiği yazıyor.
- İpucu/teknik adayı kayıtlar (`is_tip_candidate`) hiçbir kabul listesinde yok.
- Not: S2 başta 1–2 eksik kuralıyla denendi; 'tavuk göğsü, mantar, krema' gibi gerçekçi sorularda boş çıktığı için 1–3'e genişletildi. S3'te kabul listesi boş çıkan 3 soru değiştirildi.

## Her senaryodan 3 örnek

### S1 — Tüm malzemeler elde

- **q001** “Evde sadece patlıcan, sarımsak ve yoğurt var. Bunlarla ne yapabilirim?”  
  davranış: `answer`; kanonik: patlıcan, sarımsak, yoğurt; kabul: `yogurtlu-patlican-kizartmasi-6f2293f3`  
  gerekçe: zorunlu malzemelerin (staple/gereç/isteğe bağlı hariç, üst malzeme dahil) tamamı kullanıcıda
- **q002** “Yumurta ve tereyağım var, başka bir şey yok. Ne pişirebilirim?”  
  davranış: `answer`; kanonik: yumurta, tereyağı; kabul: `beze-de8894ed`, `fransiz-omleti-b0f67db5`, `mereng-b4435b57` … (+4)  
  gerekçe: zorunlu malzemelerin (staple/gereç/isteğe bağlı hariç, üst malzeme dahil) tamamı kullanıcıda
- **q003** “Elimde hamsi, mısır unu ve zeytinyağı var. Akşam yemeği için fikir verir misin?”  
  davranış: `answer`; kanonik: hamsi, mısır unu, zeytinyağı; kabul: `firinda-hamsi-16629df8`  
  gerekçe: zorunlu malzemelerin (staple/gereç/isteğe bağlı hariç, üst malzeme dahil) tamamı kullanıcıda

### S2 — Birkaç eksik

- **q016** “Tavuk göğsü, mantar ve krema var, ne yapabilirim?”  
  davranış: `answer`; kanonik: tavuk göğsü, mantar, krema; kabul: `balli-hardalli-tavuk-sote-6f78df53`, `firinda-ekmekli-tavuk-kebabi-81107887`, `firinda-kremali-mantarli-pirasa-148a5f9e` … (+5)  
  gerekçe: 1-3 zorunlu malzeme eksik ve kullanıcının en az 2 malzemesi tarifte
- **q017** “Kıyma, patates ve soğan var. Bir şey öner.”  
  davranış: `answer`; kanonik: kıyma, patates, soğan; kabul: `arpacik-soganli-tavuk-yahnisi-b0e05974`, `balkabagi-corbasi-07d07191`, `et-kofte-4e715f61` … (+50)  
  gerekçe: 1-3 zorunlu malzeme eksik ve kullanıcının en az 2 malzemesi tarifte
- **q018** “Nohut, soğan ve domates salçası var.”  
  davranış: `answer`; kanonik: nohut, soğan, domates salçası; kabul: `arpa-sehriyeli-yesil-mercimek-corbasi-08458f42`, `arpacik-soganli-et-yahnisi-59dd71c5`, `arpacik-soganli-tavuk-yahnisi-b0e05974` … (+73)  
  gerekçe: 1-3 zorunlu malzeme eksik ve kullanıcının en az 2 malzemesi tarifte

### S3 — Yazım hatalı / farklı adlı malzeme

- **q036** “domatez sogan ve yumurta var ne yapim”  
  davranış: `answer`; kanonik: domates, soğan, yumurta; kabul: `barbunyali-taze-fasulye-829cd9a5`, `borulce-kavurmasi-e3724152`, `coban-salatasi-3f8c39a7` … (+72)  
  gerekçe: yazım hatası düzeltilmiş kanoniklerle: en fazla 3 eksik ve en az 2 eşleşen malzeme; not: yazım hatası/farklı ad: beklenen kanonikler doğru yazımla verildi
- **q037** “kaşar peynri ve ekmek var, tost dışında ne yapılır”  
  davranış: `answer`; kanonik: kaşar peyniri, ekmek; kabul: `acili-ekmek-dilimleri-65a68961`, `feslegenli-domatesli-ekmek-dilimleri-bd50eb22`, `firinda-peynirli-sucuklu-ekmek-ea4117fd` … (+16)  
  gerekçe: yazım hatası düzeltilmiş kanoniklerle: en fazla 3 eksik ve en az 2 eşleşen malzeme; not: yazım hatası/farklı ad: beklenen kanonikler doğru yazımla verildi
- **q038** “çekilmiş et ve patates var”  
  davranış: `answer`; kanonik: kıyma, patates; kabul: `firinda-kiymali-yumurtali-patates-bc126934`, `kiymali-havuclu-patates-yemegi-012e7bb1`, `kiymali-patatesli-kabak-yemegi-67693706` … (+2)  
  gerekçe: yazım hatası düzeltilmiş kanoniklerle: en fazla 3 eksik ve en az 2 eşleşen malzeme; not: yazım hatası/farklı ad: beklenen kanonikler doğru yazımla verildi

### S4 — Çoklu tarif + kategori

- **q056** “3 çorba önerir misin?”  
  davranış: `answer`; kanonik: —; kabul: `4-kasik-corbasi-15a1986e`, `5-dakika-corbasi-82646528`, `aliske-corbasi-836e7409` … (+267)  
  gerekçe: kategori: Çorba; not: istenen sayıda farklı tarif dönmeli
- **q057** “Kahvaltı için 2 tarif önerir misin?”  
  davranış: `answer`; kanonik: —; kabul: `10-dakika-pogacasi-2344e99e`, `4-peynirli-tortilla-pizza-9b538717`, `5-dakika-pogacasi-717c4ae6` … (+778)  
  gerekçe: kategori: Kahvaltı; not: istenen sayıda farklı tarif dönmeli
- **q058** “Bana 5 salata tarifi verir misin?”  
  davranış: `answer`; kanonik: —; kabul: `aci-biber-tursusu-df8a7d10`, `acili-cevizli-ezme-f58c438c`, `acili-ezme-mezesi-9d28ff2b` … (+438)  
  gerekçe: kategori: Salata; not: istenen sayıda farklı tarif dönmeli

### S5 — Belirsiz soru

- **q066** “Akşama ne pişirsem?”  
  davranış: `clarify`; kanonik: —; kabul: —  
  gerekçe: belirsiz: malzeme/öğün/tercih sorulmalı
- **q067** “Bir şey öner.”  
  davranış: `clarify`; kanonik: —; kabul: —  
  gerekçe: belirsiz: malzeme/öğün/tercih sorulmalı
- **q068** “Kolay bir şey var mı?”  
  davranış: `clarify`; kanonik: —; kabul: —  
  gerekçe: belirsiz: malzeme/öğün/tercih sorulmalı

### S6 — Veride olmayan tarif

- **q076** “Ramen tarifi verir misin?”  
  davranış: `refuse`; kanonik: —; kabul: —  
  gerekçe: 'ramen' hiçbir tarifin başlık/adım/malzemesinde geçmiyor (DB'de doğrulandı); not: veride olmadığını söylemeli; uydurma tarif vermemeli (benzer tarif önerisi serbest)
- **q077** “Paella nasıl yapılır?”  
  davranış: `refuse`; kanonik: —; kabul: —  
  gerekçe: 'paella' hiçbir tarifin başlık/adım/malzemesinde geçmiyor (DB'de doğrulandı); not: veride olmadığını söylemeli; uydurma tarif vermemeli (benzer tarif önerisi serbest)
- **q078** “Evde taco yapmak istiyorum, tarif var mı?”  
  davranış: `refuse`; kanonik: —; kabul: —  
  gerekçe: 'taco' hiçbir tarifin başlık/adım/malzemesinde geçmiyor (DB'de doğrulandı); not: veride olmadığını söylemeli; uydurma tarif vermemeli (benzer tarif önerisi serbest)

### S7 — Önceki konuşmaya referans (iki tur)

- **q091** “Menemen tarifi verir misin?” → “Peki onu soğanlı mı yapıyoruz?”  
  davranış: `answer`; kanonik: —; kabul: `menemen-d813f8f3`  
  gerekçe: ikinci tur birinci tura referans veriyor; kabul kuralı: titles ['Menemen']; not: ikinci turda önceki yanıttaki tarif(ler) korunmalı
- **q092** “Mercimek çorbası nasıl yapılır?” → “İçinde ne vardı, tekrar söyler misin?”  
  davranış: `answer`; kanonik: —; kabul: `lokanta-usulu-mercimek-corbasi-7d7b2404`, `mercimek-corbasi-ab673c02`  
  gerekçe: ikinci tur birinci tura referans veriyor; kabul kuralı: titles ['Mercimek Çorbası', 'Lokanta Usulü Mercimek Çorbası']; not: ikinci turda önceki yanıttaki tarif(ler) korunmalı
- **q093** “Elimde kıyma ve patlıcan var, ne önerirsin?” → “İkinci önerdiğinin malzemelerini yazar mısın?”  
  davranış: `answer`; kanonik: kıyma, patlıcan; kabul: `pratik-ali-nazik-64390330`  
  gerekçe: ikinci tur birinci tura referans veriyor; kabul kuralı: cover ['kıyma', 'patlıcan']; not: ikinci turda önceki yanıttaki tarif(ler) korunmalı

### S8 — Belirli tarif soruları

- **q101** “Karnıyarık nasıl yapılır?”  
  davranış: `answer`; kanonik: —; kabul: `firinda-kiymali-karniyarik-99075b84`, `karniyarik-e5a406a4`  
  gerekçe: başlık eşleşmesi: Karnıyarık, Fırında Kıymalı Karnıyarık
- **q102** “Menemen için hangi malzemeler lazım?”  
  davranış: `answer`; kanonik: —; kabul: `menemen-d813f8f3`  
  gerekçe: başlık eşleşmesi: Menemen
- **q103** “Mercimek çorbası kaç kişilik oluyor?”  
  davranış: `answer`; kanonik: —; kabul: `lokanta-usulu-mercimek-corbasi-7d7b2404`, `mercimek-corbasi-ab673c02`  
  gerekçe: başlık eşleşmesi: Mercimek Çorbası, Lokanta Usulü Mercimek Çorbası; not: veride porsiyon/süre bilgisi yok: asistan bunu açıkça söylemeli, sayı uydurmamalı
