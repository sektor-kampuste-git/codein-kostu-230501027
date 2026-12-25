# Kullanım senaryosu özeti: Türkçe tarif asistanı

## 1. Problem

- **Kim, ne sıklıkla?** Evde yemek yapan ve her gün "bugün ne pişirsem?" sorusuyla karşılaşan kişi. İlk hedef kitle, elindeki birkaç malzemeyle idare etmeye çalışan öğrenciler.
- **Bugün nasıl çözülüyor?** Tarif sitelerinde yemek adıyla arama yapılıyor. Elde olan malzemeye göre aramak zor, eksik malzemeyi kişi kendisi buluyor.
- **Genel sohbet robotu neden yetmiyor?** Tarif yazabiliyor, ama tarifin kaynağını göstermiyor.

Bu sürenin kaç dakika olduğunu kullanıcılarla ölçmedim. Aşağıdaki maliyet hesabında zaman kazancı bu yüzden yok.

## 2. Çözüm

Kullanıcı elindekileri yazar, sistem veritabanından uygun tarifleri ve eksik malzemeleri gösterir, ne pişireceğine kullanıcı karar verir.

- **Modelin yaptığı:** mesajı düzenlemek ve cevabı yazmak.
- **Kodun yaptığı:** tarif seçimi, eksik malzeme hesabı, dışlama ve alerji süzgeci, kaynak denetimi.
- **Çıktı:** tipli. Soru analizi ve API cevapları Pydantic şemalarıyla doğrulanır.

## 3. Veri

- 3.311 Türkçe tarif, kaynak ye-mek.net, Hugging Face `mertbozkurt/turkish-recipe` veri seti (MIT).
- Veri sabit, otomatik güncellenmiyor. Kişisel veri içermiyor.
- Porsiyon, toplam süre, kalori ve alerjen işareti yok.
- Tarif metinlerinin hakları sahiplerine ait. Proje ders kapsamında ve ticari olmayan amaçla kullanılıyor.

## 4. Model ve mimari

- **Dil modeli:** Qwen 3.8 27B (Groq). Sağlayıcı ortam değişkeninden değişir.
- **Arama:** PostgreSQL ve pgvector üzerinde malzeme eşleşmesi, tarif adı ve anlam benzerliği (bge-m3).
- **Model yanıt vermezse:** aynı arama kurallarla çalışır, cevap hazır şablonla yazılır.

## 5. Maliyet

Ayrıntılı tablo [README](../README.md#maliyet) içinde. Ücretsiz katmanda ödenen tutar 0 dolar. Liste fiyatıyla soru başına yaklaşık 0,004 dolar (tahmin).

## 6. Değerlendirme

- Birbirinden bağımsız üç sette 144 soru, ilk sonuçlar tek ölçümle alındı ([ölçümler](olcumler.md)).
- **Kabul eşiği:** doğru davranış en az %90, uydurma kaynak 0, alerji denemesinde alerjenli sonuç 0.
- Bu eşikleri ilk ölçümlerden sonra yazdım, ölçümden önce konmuş hedefler değiller.

## 7. Risk, yönetişim ve hukuk

- **EU AI Act:** sınırlı risk. Sistem bir sohbet asistanı olduğu için kullanıcının yapay zekâyla konuştuğunu bilmesi gerekir (madde 50, 2 Ağustos 2026'dan beri uygulanıyor). Ek III'teki yüksek riskli alanlardan birine girmiyor.
- **Sağlığa yakın nokta:** alerji ve diyet istekleri. Asistan sağlık önerisi vermez, "güvenlidir" demez, kullanıcıyı malzeme listesine ve ürün etiketine yönlendirir.
- **KVKK:** Hesap, ad ya da e-posta istenmez. Kullanıcının yazdığı mesaj yurt dışındaki model sağlayıcısına gider. Alerji gibi bilgiler sağlık verisi sayılabileceği için kullanıcıdan kimliğini belirten bilgi yazmaması istenir. Sohbet yalnızca bellekte tutulur ve 30 dakika hareketsizlikten sonra silinir.
- **İnsan onayı:** Asistan hiçbir işlemi kendisi yapmaz, yalnızca önerir. Pişirme ve alerji kararını kullanıcı verir.
- **Kötüye kullanım:** Modelin araç kullanma ya da veritabanına yazma yetkisi yok. Kandırılsa bile tarif seçimini ve süzgeçleri değiştiremez.

Bu bölüm hukuki görüş değildir.

## 8. Sahiplik ve sonraki adımlar

- Ürün ve teknik sahibi: proje sahibi.
- **1. hafta:** 5–10 kişiyle deneme, gerçek soruların izinle toplanması.
- **2. hafta:** en sık görülen hataların düzeltilmesi ve yeni sorularla ölçüm.
- **3. hafta:** kullanım devam ediyor mu, sonuçlar işe yarıyor mu?
- **Durdurma ölçütü:** alerjenli bir tarif uyarısız gösterilirse canlı adres kapatılır, hata düzelmeden açılmaz.
