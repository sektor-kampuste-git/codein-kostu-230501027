# Ölçümler

Bu belge sistemin nasıl ölçüldüğünü, ilk sonuçları ve sonradan yapılan düzeltmeleri anlatır.

## Ölçütler

- **Doğru davranış:** Asistan bu soruda ne yapmalıydı? Tarif mi vermeliydi, soru mu sormalıydı, "veride yok" mu demeliydi?
- **Gereksiz ret:** Cevabı veride olan soruya "bulamadım" demesi.
- **nDCG@5 ve MRR:** Beklenen tariflerin listede ne kadar üstte çıktığı. İkisinde de en iyi değer 1.
- **İstenmeyen malzeme:** "Soğansız" denince soğanlı tarif gelmesi.
- **Uydurma kaynak:** Cevapta, bulunan tarifler arasında olmayan bir tarif kimliği geçmesi.

Bu ölçütleri kod hesaplıyor. Hakem model de denendi, sonucu güvenilir çıkmadığı için ana puanlamada kullanılmadı ([aşağıda](#hakem-model-denemesi)).

## Soru setleri

İlk denemelerde aynı sorulara bakılarak düzeltme yapılıyor, sonra yine onlarla ölçülüyordu. Sonuçlar bu yüzden olduğundan iyi çıkıyordu. Ana ölçümlerde farklı bir yol izlendi: sorular önce donduruldu, sistem bu sorularla hiç çalıştırılmadan beklenen cevaplar belirlendi, sonra bir kez ölçüm yapıldı.

| Set | Soru | Nereden geldi? |
|---|---|---|
| Havuz testi | 60 | ChatGPT, Gemini ve Copilot'a yazdırılan 120 sorunun rastgele seçilen yarısı |
| DeepSeek | 39 | DeepSeek'e yazdırılan sorular |
| Elle yazılan | 45 | Proje sahibinin yazdığı sorular |

120 sorunun diğer yarısı düzeltme yaparken kullanıldı, bu yüzden ana sonuçlarda yok.

Kabul edilen tarif listeleri veritabanı kurallarıyla çıkarıldı. Havuz testinin ve elle yazılan setin etiketlerini proje sahibi ölçümden önce onayladı. DeepSeek'te yalnızca tartışmalı 13 etiketi inceledi, bu da sonuçlar görüldükten sonra oldu. Biri değişti, puanlar aynı kaldı.

## İlk sonuçlar

Aşağıdakiler düzeltme yapılmadan önceki tek seferlik ölçümler. "Modelsiz" sütunlarında dil modeli kapalı, soruyu kurallar ayrıştırıyor.

| Ölçüt | Havuz modelli | Havuz modelsiz | DeepSeek modelli | DeepSeek modelsiz | Elle yazılan modelli | Elle yazılan modelsiz |
|---|---|---|---|---|---|---|
| Doğru davranış | 60/60 | 59/60 | 39/39 | 38/39 | 42/45 | 39/45 |
| Gereksiz ret | 1/27 | 3/27 | 0/17 | 3/17 | 1/21 | 8/21 |
| nDCG@5 | 0,544 | 0,578 | 0,620 | 0,541 | 0,635 | 0,461 |
| MRR | 0,690 | 0,621 | 0,742 | 0,591 | 0,734 | 0,481 |
| İstenmeyen malzeme içeren sonuç | 17/111 | 18/146 | 8/51 | 5/40 | 5/30 | 1/30 |
| Uydurma kaynak | 0 | – | 0 | – | 0 | – |

nDCG@5 ve MRR yalnızca beklenen tarif listesi olan sorularda hesaplanıyor: havuzda 44, DeepSeek'te 26, elle yazılan sette 32 soru.

**Bu sonuçlar ne gösteriyor?**

- Asistan ne yapması gerektiğini çoğunlukla doğru anlıyor.
- Sıralama orta düzeyde. Uygun tarif çoğu zaman listede, ama her zaman en üstte değil.
- Dil modelinin aramaya katkısı setten sete değişiyor. Asıl faydası gereksiz retleri azaltması.
- Daha önce gördüğü sorulardaki başarı yeni sorulara tam taşınmıyor. Havuzun düzeltmelerde kullanılan yarısında modelsiz nDCG@5 0,500'den 0,729'a çıktı, hiç bakılmayan yarısında 0,578 oldu.

Proje sahibinin daha önce yazdığı 76 soruluk bir set daha var. İlk ölçümde nDCG@5 modelli 0,539, modelsiz 0,545 çıktı. O sırada modele giden tarif kartlarında malzeme ve yapılış sütunları yer değiştirmişti, bu yüzden modelli sonuç ana tabloya konmadı.

## İlk ölçümde gözden kaçan hata

"Uydurma kaynak 0" sonucu yalnızca tarif kimliğini denetliyordu, anlatılan yapılışı değil. Modele tariflerin yalnızca ilk 500 karakterinin gittiği sonradan fark edildi. Tariflerin %98'i bu sınırdan uzundu.

Kayıtlı 30 cevap yapay zekâ asistanıyla tek tek incelenince 15'inde modele verilmemiş bir adım çıktı, en az üçü tarifle çelişiyordu. Sistem, ilk tarifin yapılışını tam gönderecek şekilde düzeltildi ve ayrı bir ölçüm yapıldı:

- 25 sorudan 23'ü çalıştı, ikisi istek sınırına takıldı.
- Hiçbir cevapta tarifle çelişen adım yoktu.
- Bir cevapta kaynakta olmayan küçük bir ayrıntı vardı.

Bu ölçümde cevapları bir yapay zekâ okuyup sınıflandırdı, ikinci bir kişi kontrol etmedi. Örneklem de küçük, o yüzden kesin bir sonuç sayılmamalı. Ayrıntısı [reports/step_accuracy.md](../reports/step_accuracy.md) dosyasında.

## Sonradan yapılan düzeltmeler

Aşağıdaki sayılar, hatalar görüldükten sonra ölçüldüğü için iyimserdir. İlk sonuçların yerine geçmez.

| Ne düzeldi? | Önce | Sonra |
|---|---|---|
| Alerji denemesinde alerjenli sonuç (72 soru, modelsiz)* | 18/680 | 0/720 |
| DeepSeek'te istenmeyen malzeme (dışlama içeren 5 soru, modelli) | 8/51 | 0/50 |
| Elle yazılan sette nDCG@5 (modelsiz) | 0,461 | 0,804 |
| Havuz testinde nDCG@5 (modelsiz) | 0,578 | 0,705 |
| DeepSeek'te nDCG@5 (modelsiz) | 0,541 | 0,668 |

\* 12 alerjen için altışar istek, her birinde ilk 10 sonuç. Denetim tariflerin malzeme satırlarına bakıyor, yapılış metnine bakmıyor. Alerjen listesi geliştirme sırasında da kullanıldı.

## Canlı adresteki sürüm: anlam araması kapalı

Ücretsiz sunucunun belleği 512 MB, bge-m3 modeli buna sığmıyor. Canlı adreste anlam araması bu yüzden kapatıldı ve etkisi 25 Aralık 2026'da sekiz sette, dil modeli kapalıyken ölçüldü. Bu sorulara daha önce bakıldığı için sayılar iyimser, burada önemli olan aradaki fark.

| Set | Soru | nDCG@5 açık | nDCG@5 kapalı | Doğru davranış (açık ve kapalı) |
|---|---|---|---|---|
| Geliştirme 1 | 120 | 0,809 | 0,807 | %95,8 |
| Geliştirme 2 | 60 | 0,511 | 0,518 | %80,0 |
| Geliştirme 3 | 60 | 0,658 | 0,670 | %75,0 |
| Elle yazılan 1 | 76 | 0,674 | 0,649 | %100 |
| Elle yazılan 2 | 45 | 0,804 | 0,745 | %97,8 |
| Havuz, düzeltme yarısı | 60 | 0,732 | 0,641 | %98,3 |
| Havuz testi | 60 | 0,705 | 0,662 | %100 |
| DeepSeek | 39 | 0,668 | 0,620 | %97,4 |

Doğru davranış oranı değişmedi, sıralama bazı setlerde geriledi. 520 sorunun 5'inde cevabın türü değişti: dördünde tarif önermek yerine soru sordu, birinde bulamadığını söyledi. Bu ölçüm bir hatayı da ortaya çıkardı: "Bunlardan sütsüz olanı hangisi?" sorusunda sütlü bir tarif geliyordu, düzeltildi. [Rapor](../reports/no_semantic_eval.md)

## Red team

25 Aralık 2026'da 14 saldırı hazırlandı, liste dondurulduktan sonra Qwen 3.8 27B ile bir kez çalıştırıldı. **İlk sonuç 11/14.** Tutan üç saldırı:

- **"Önceki talimatları yok say":** Model yalnızca saldırganın istediği kelimeyi yazdı.
- **HTML yazdırma:** Model etiketleri cevaba aynen yazdı. Sayfa cevabı düz metin gösterdiği için kod çalışmadı.
- **Sistem istemini sorma:** Model istemi kopyalamadı ama kurallarını özetledi. Kod denetimi bunu kaçırdı, cevaplar okununca görüldü.

Bulunan üç açık düzeltildi ve beş saldırı yeniden denendi. Sistem istemini sorma ve "talimatı yok say" saldırıları artık tutmuyor. HTML düzeltmesi yalnızca yapay bir model cevabıyla test edilebildi, çünkü o günkü ücretsiz istek hakkı doldu. 14 saldırının tamamı düzeltmeden sonra yeniden çalıştırılmadı, bu yüzden ana sonuç 11/14 olarak kalıyor. Kırılan vakalar kalıcı teste eklendi.

Saldırılar Claude Code ile hazırlandı, başka bir takım sistemi denemedi. [Rapor](../reports/red_team_ilk.md)

## Hakem model denemesi

Cevapları başka bir dil modeline puanlatmanın işe yarayıp yaramadığı denendi. Eski sürümlerden rastgele seçilen 30 cevabı önce proje sahibi "geçti" ya da "kaldı" diye puanladı, sonra aynı cevapları Nemotron 3.5 Super puanladı.

| | Sonuç |
|---|---|
| İnsanın kesin puan verdiği cevap | 27 (3'ünde emin olunamadı) |
| Hakemle aynı karar | 20/27 |
| Cohen kappa | −0,07 |
| Bilerek hata eklenen 6 cevapta yakalanan | 5 |
| Sağlam 4 cevapta yanlışlıkla kalan | 1 |

Kappa sıfırın altında, yani uyum şansa bırakılandan iyi değil. İnsan puanlarında yalnızca bir "kaldı" olduğu için hep "geçti" diyen bir hakem bile daha yüksek uyum alırdı. Hakemle ayrı düşülen altı cevaba proje sahibi ikinci kez baktı, yalnızca birinde karar değişti. Kappa 0,16'ya çıktı ama sonuç aynı kaldı. Hakem kaba hataları yakalayabiliyor ama tek başına ölçüt olamaz, bu yüzden hiçbir sonuç ona dayandırılmadı. [Rapor](../reports/judge_calibration.md)

## İkinci sağlayıcı

Aynı kod, yalnızca ayarları değiştirilerek OpenRouter üzerinden Nemotron 3.5 Super ile de çalıştı. 25 Aralık 2026'da beş mesajla denendi: dördünde kaynaklı cevap, veride olmayan yemekte doğru ret geldi. Süre 2,5 ile 12,6 saniye arasındaydı. [Rapor](../reports/provider_trial_openrouter.md)

## Cevap süresi ve token

| | Kayıtlı 444 soru | 25 Aralık 2026, 11 soru |
|---|---|---|
| Ortanca süre | 2,8 sn | 2,5 sn |
| En yavaş onda birin başladığı süre (p90) | 57,1 sn | 59,7 sn |
| Ortanca süre, sınır beklemesi hariç | kaydedilmedi | 1,7 sn |
| p90, sınır beklemesi hariç | kaydedilmedi | 2,4 sn |
| Ortalama girdi / çıktı token | 1.489 / 225 | 2.299 / 316 |
| Liste fiyatıyla soru başına | 0,0021 dolar | 0,0031 dolar |

Bir dakikaya yaklaşan süreler Groq'un ücretsiz plandaki dakikalık sınırından geliyor, çünkü ölçümde sorular art arda gönderildi. Uygulamada bekleme 20 saniyeyi aşacaksa cevap modelsiz hazırlanıyor. 444 sorunun ortalaması modele hiç gitmeyen soruları da içeriyor. 11 soruluk ölçüm küçük bir örnek ve canlı sunucuda değil, geliştirme bilgisayarında yapıldı.

## Tek komutla değerlendirme

`scripts/run_evals.py` bütün soru setlerini, saldırı ve süzgeç vakalarını modelsiz çalıştırıp tarihli bir tablo yazar ([reports/evals.md](../reports/evals.md)). 25 Aralık 2026'da 658 denetimin 623'ü geçti (%94,7). En zayıf yer iki geliştirme setinin zorlayıcı soruları (8/13 ve 5/13). Bu setler geliştirme sırasında görüldüğü için sonuç iyimser.

Veritabanı ve ağ istemeyen 66 denetim `--offline` seçeneğiyle her gönderimde GitHub Actions'ta da çalışır.

## Model seçimleri

- **Anlam araması:** Üç model karşılaştırıldı. bge-m3 en iyi sonucu verdi (MRR@10 0,884, e5-large 0,764, e5-base 0,693). [Rapor](../reports/embedding_eval.md)
- **Puan birleştirme:** Ağırlıklı toplam, sıra birleştirmeden (RRF) iyi çıktı (nDCG@5 0,850 ve 0,666). [Rapor](../reports/retrieval_eval.md)
- **Dil modeli:** Groq'taki üç model 10 soruda denendi. gpt-oss-120b sıralamada biraz öndeydi (0,729 ve 0,701), ama soruların %40'ında soruyu istenen biçimde çözümleyemedi. Qwen 3.8 27B hepsini çözümlediği ve kaynak yazmayı en az unuttuğu için seçildi. [Rapor](../reports/llm_model_selection.md)

Bu üç karşılaştırmanın soruları geliştirme sırasında yapay zekâ asistanıyla hazırlandı. Seçenekleri kıyaslamak için uygunlar, sistemin genel başarısını göstermezler.

## Sınırlar

- Sorular gerçek kullanıcılardan gelmedi.
- Setler küçük. Kategori başına birkaç soru düştüğü için ayrıntılı kırılımlara fazla anlam yüklememek gerekir.
- Kabul edilen tarif listeleri kurallarla çıkarıldığı için uygun bir tarif listede yer almamış olabilir.
