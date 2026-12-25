# Proje raporu

## Neden bu proje?

"Evde şunlar var, ne pişirsem?" sorusuna sohbet robotları kolayca cevap veriyor, ama verdikleri tarifin bir yerde gerçekten bulunup bulunmadığı belli olmuyor. Ben cevabın her zaman gerçek bir tarife dayandığı bir asistan yapmak istedim. Aranan yemek veride yoksa asistanın bunu söylemesi, bir şey uydurmasından daha değerli.

Bu yüzden RAG yaklaşımını kullandım: önce tarif veritabanında bulunuyor, sonra dil modeli yalnızca bulunan tarife bakarak cevap yazıyor.

## Veri

Hugging Face'teki [mertbozkurt/turkish-recipe](https://huggingface.co/datasets/mertbozkurt/turkish-recipe) veri setini kullandım. Tarifler ye-mek.net kaynaklı. Ham dosyada 5.252 satır var, ama aynı tarif birden fazla kategoride tekrar ediyor. Tekrarlar birleşince 14 kategoride 3.311 tarif ve 29.628 malzeme satırı kaldı.

Temizlik en çok malzeme satırlarında gerekti:

- "2 yemek kaşığıdomates salçası" gibi birimle adın yapıştığı satırlar vardı. 1.023 düzeltme yapıldı.
- Aynı malzeme farklı yazılıyordu: "sıvı yağ", "sıvıyağ", "ayçiçek yağı". Bunun için 268 malzemelik bir sözlük hazırladım.
- Porsiyon, toplam süre ve kalori alanları hiç yok. Bunları tahmin ettirmek yerine asistanın "bu bilgi kaynakta yok" demesini seçtim.

## Sistem

Bir mesaj geldiğinde sırayla şunlar oluyor:

1. **Soru anlaşılıyor.** Dil modeli mesajdan malzemeleri, istenmeyenleri ve yemek adını çıkarıyor. Model yoksa aynı işi kurallar yapıyor.
2. **Tarif aranıyor.** PostgreSQL'de malzeme eşleşmesi, tarif adı benzerliği ve pgvector ile anlam benzerliği birlikte kullanılıyor.
3. **Karar veriliyor.** Sonuç yeterince güvenilirse tarifler gösteriliyor, değilse asistan soru soruyor ya da veride bulamadığını söylüyor.
4. **Cevap yazılıyor.** Model bulunan tariflere bakarak yazıyor. Eksik malzemeleri, uyarıları ve kaynakları kod ekliyor.

Tarif kartındaki "Nasıl yapılır" bölümü doğrudan veritabanından geliyor, modelden geçmiyor. Emin olmak isteyen kullanıcı oradan asıl metni okuyabilir.

## Verdiğim kararlar

**Tarifi model değil kod seçiyor.** Model bazen istenmeyen malzemeyi gözden kaçırabiliyor. Alerji gibi bir konuda buna güvenmek istemedim, dışlama kuralları kodda.

**Tek başına anlam araması yetmedi.** Anlamca yakın tarifler geliyordu, ama kullanıcının malzemeleriyle her zaman örtüşmüyordu. Malzeme eşleşmesi ve tarif adı eklenince geliştirme sorularında nDCG@5 0,496'dan 0,750'ye çıktı, sonraki düzeltmelerle 0,850 oldu.

**Anlam araması için bge-m3.** Denediğim üç model içinde en iyi sonucu verdi ve bilgisayarda ücretsiz çalışıyor.

**Dil modeli için Groq.** Ücretli bir servis kullanmak istemedim. Önce Mistral'i düşündüm, ücretsiz planı API'ye izin vermiyordu. Groq'un ücretsiz planı çalıştı, ama günlük sınırı düşük. Bu yüzden uygulamanın modelsiz de çalışması gerekiyordu.

**Şüpheli malzemede güvenli taraf.** "Sütsüz olsun" denince içinde süt olup olmadığı belli olmayan malzemeler de eleniyor. Sonuç sayısı azalıyor, ama yanlış tarif gösterme riski düşüyor.

**Arayüzde büyük bir kütüphane yok.** Tek sayfalık bir sohbet ekranı için React gibi bir araca gerek görmedim. Yalnızca arkadaki 3B mutfak için three.js kullandım.

## Karşılaşılan sorunlar

**Ölçümler ilk başta fazla iyi çıktı.** Geliştirirken kullandığım sorularda 0,850 olan nDCG@5, yeni bir sette 0,494'e düştü. Aynı sorulara bakıp düzeltme yapınca sistem o soruları öğreniyormuş. Bundan sonra ana ölçümleri sistemin hiç görmediği sorularla ve bir kez yaptım.

**Model tarifin tamamını görmüyordu.** Kota yüzünden modele her tarifin ilk 500 karakterini gönderiyordum. Model de kalan adımları kendisi tamamlıyordu. Kaynak denetimi bunu yakalamadı, çünkü tarifin kimliği doğruydu. İlk tarifin yapılışı artık 4.000 karaktere kadar gidiyor, metin kesildiyse model bunu biliyor.

**İstenmeyen malzemeler geçiyordu.** İlk bağımsız ölçümde "etsiz", "şekersiz" gibi bazı isteklerde yanlış tarifler geldi. Ekleri ve malzeme gruplarını tanıyan kurallar eklendi, ardından 72 alerji sorusuyla ayrıca denendi.

**Türkçe ekler ve benzer sözcükler.** "Salata öner" yazınca salatalık turşusu geliyordu. Ad benzerliği artık sözcük sınırına ve ek uyumuna bakıyor.

**Groq'un sınırına çabuk ulaşılıyor.** Arka arkaya sorularda bekleme 18–19 saniyeyi buluyordu. Cevap için ayrılan payı küçültmek beklemeyi büyük ölçüde kısalttı. Çok uzun bir cevaptan hemen sonra gelen soru yine modelsiz cevaplanabiliyor.

## Sonuç

Üç yeni soru setinde dil modeli açıkken doğru davranış 60/60, 39/39 ve 42/45 oldu. nDCG@5 0,544 ile 0,635 arasında kaldı. Yani asistan ne zaman tarif vereceğini, ne zaman soracağını ve ne zaman "yok" diyeceğini büyük ölçüde biliyor. En uygun tarifi en üste koymakta ise geliştirilecek yer var.

Bu ölçümlerin ilk hâlinde istenmeyen malzeme içeren sonuçlar da vardı ve sonradan düzeltildi. Düzeltilmiş sürüm yeni bir bağımsız setle ölçülmedi. Bütün sayılar [ölçümler](olcumler.md) belgesinde.

## Güvenlik ve kod düzeni

- Şifre ve anahtarlar yalnızca `.env` dosyasında duruyor ve tek bir modülden okunuyor.
- Veritabanı sorguları parametreli. Veritabanı ve web sunucusu yalnızca kendi bilgisayarımdan erişilebilir.
- Kullanıcı metni sayfaya HTML olarak eklenmiyor.
- Bağımlılıklar `pip-audit` ile tarandı, projenin paketlerinde bilinen açık bulunmadı (24 Aralık 2026).
- Arama, dil modeli ve oturum deposu arayüzlerin arkasında, ayrı ayrı değiştirilebiliyor.
- Dışarıya açık bütün sınıf ve fonksiyonlarda docstring var. 1.105 test geçiyor. 25 Aralık 2026'daki GitHub Actions çalışmasında (gizli kopya) 1.090 test geçti, tarif verisi isteyen 14 test atlandı.

## Eksikler ve sonraki adımlar

- **Gerçek kullanıcı denemesi yok.** Soruların bir kısmını ben yazdım, kalanını yapay zekâ araçlarına yazdırdım. İlk yapılması gereken, birkaç kişinin uygulamayı gerçekten kullanması.
- **Metin ile kart bazen uyuşmuyor.** Modelin "uygun değil" dediği bir tarif kartlarda görünebiliyor.
- **Miktar kontrol edilmiyor.** Bir yumurtanız varsa ve tarif dört istiyorsa asistan bunu fark etmiyor.
- **Modelsiz modda anlayış daha zayıf.** "Merhaba" ya da tek başına "Pizza" gibi mesajlar anlaşılmayabiliyor.
- **Oturumlar bellekte tutuluyor.** Birden fazla sunucuda çalışması için Redis gibi ortak bir depo gerekir. Arayüzü hazır, kendisi yazılmadı.
- **Veri tek kaynaktan geliyor.** Porsiyon ve süre bilgisi olan ikinci bir kaynak asistanı epey geliştirir.

## Yapay zekâ kullanımı

Projeyi geliştirirken kod, test ve belge yazımında yapay zekâ kodlama asistanı (Claude Code) kullandım. Kullanılacak veri, dil modeli, malzeme kuralları ve arayüz gibi kararları ben verdim. Kendi soru setlerimi ben yazdım, etiketleri onayladım ve uygulamayı kendim deneyerek hataları bildirdim. Geliştirme sırasındaki ilk soru setleri asistanla hazırlandı, bu yüzden onların sonuçlarını başarı ölçüsü olarak kullanmadım.
