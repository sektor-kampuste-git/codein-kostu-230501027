# Sağlayıcı denemesi: openrouter, nvidia/nemotron-3.5-super-vl:free (2026-12-25 11:06)

Uygulamanın gerçek hattı, anlam araması kapalı. Gönderilen istek: 10 (yeniden deneme 0). 'llm': soru analizi şemadan geçti; 'rules-fallback': LLM analizi alınamadı, kurallar kullanıldı.

| girdi | analiz | yanıt türü | kaynak tarifler | süre (sn) | başarılı çağrı | token (girdi + çıktı) |
|---|---|---|---|---|---|---|
| Elimde kıyma, patlıcan ve domates var | llm | answer | Fırında Kıymalı Karnıyarık, Fırında Patlıcan Musakka, Etli Taze Patlıcan Dolması | 12.6 | 2 | 3103 + 902 |
| Bunu fırında yapabilir miyim? | llm | answer | Fırında Kıymalı Karnıyarık | 5.3 | 2 | 2080 + 267 |
| İçinde soğan olmayan bir çorba önerir misin? | llm | answer | Salçalı Çorba, Artan Pilavdan Çorba, Çerkez Çorbası | 4.4 | 2 | 2925 + 322 |
| Karnıyarık nasıl yapılır? | llm | answer | Karnıyarık, Kabak Karnıyarık, Karnıyarık Poğaça | 8.7 | 2 | 3247 + 517 |
| Sushi tarifi verir misin? | llm | not_found | — | 2.5 | 2 | 2833 + 88 |

## Yanıtlar

### Elimde kıyma, patlıcan ve domates var

[firinda-kiymali-karniyarik-99075b84] Fırında Kıymalı Karnıyarık

Patlıcanların saplarını kesip alacalı şekilde soyun, ortadan ikiye bölüp yıkayın. Kızgın yağda kızartın. Geniş bir tavaya ince ince doğranmış soğan ve yeşil biber koyun, zeytinyağı ekleyip 2 dakika kavurun. Kıyma ekleyip sürekli karıştırarak pişirin. Küp domates, tuz ve karabiberi ekleyip domatesler yumuşayana kadar pişirin. Kızaran patlıcanları fırın kabına dizin, çizik atıp açın ve kıymalı harcı doldurun. Üzerine domates ve biber dilimleri dizin. Önceden ısıtılmış 180 dereceli fırına yaklaşık 15 dakika pişirin. Pirinç pilavı ile servis edebilirsiniz.

[firinda-patlican-musakka-ea7a65ba] Fırında Patlıcan Musakka

3 adet patlıcanı alacalı soyup yıkayın, küpler halinde doğrayın ve kızgın yağda kızartın. Geniş bir tavaya zeytinyağ koyun, ince ince doğranmış soğan ve sarımsak ekleyip 1 dakika kavurun. 250 gr kıyma ekleyip rengi değişene kadar karıştırarak kavurun. Sivri biber ve küp domates ekleyin, 6-7 dakika pişirin. Tuz ve karabiber serpiştirin. Fırın kabının tabanına kızaran patlıcanları koyup yayın, kıymalı karışımı ekleyin. Üzerine domates ve biber dilimleri yerleştirin. Önceden ısıtılmış 180 dereceli fırına 15 dakika kadar pişirin. Sıcak olarak yoğurt eşliğinde pirinç veya bulgur pilavı ile servis edebilirsiniz.

[etli-taze-patlican-dolmasi-cfe0c280] Etli Taze Patlıcan Dolması

Derin bir kaba 150 gr kıyma koyun. Üzerine ince ince doğranmış soğan, 1 çay bardağı yıkanmış pirinç, 1 yemek kaşığı domates salçası, tuz ve baharatları ekleyip elinizle iyice yoğurun. Yaklaşık 3 adet patlıcanın üst kısımlarını kesip ortadan ikiye bölün, alacalı soyun. İçlerini kaşıkla çıkartıp parmağınızla hafifçe tuzlayın. Kıyma harcını dolmalık biberlerin içlerine doldurun, üst kısımlardan 1 parmak boşluk bırakın. Üzerlerini domates dilimleri ile kapatın. Küçük bir kaba 1 yemek kaşığı salça koyun, 1 su bardağı su döküp karıştırın. Tencerenin yarısına sıcak su ve 2 yemek kaşığı zeytinyağ ekleyin. Kapağını kapatın, orta ateşte 35-40 dakika pişirin. Biberlere çatalla dokunduğunuzda rahat deliniyorsa dolma pişmiştir. Ocaktan alın, sıcak olarak servis edebilirsiniz.

Kaynak tarifler (veriden):
- Fırında Kıymalı Karnıyarık [firinda-kiymali-karniyarik-99075b84] — eksik: sarımsak, soğan, yeşil biber
- Fırında Patlıcan Musakka [firinda-patlican-musakka-ea7a65ba] — eksik: sarımsak, soğan, yeşil biber
- Etli Taze Patlıcan Dolması [etli-taze-patlican-dolmasi-cfe0c280] — eksik: biber salçası, kuru nane, pirinç, soğan

### Bunu fırında yapabilir miyim?

Evet, bu tarif zaten fırında yapılır. [firinda-kiymali-karniyarik-99075b84]

Patlıcanları kızgın yağda kızartın. Soğan ve yeşil biberi kavurun, kıyma ekleyip pişirin. Domates, tuz ve karabiberi ekleyip yumuşayana kadar pişirin. Kızarmış patlıcanları fırın kabına dizin, çizik atıp açın ve kıymalı harcı doldurun. Üzerine domates ve biber dilimleri dizin. Önceden ısıtılmış 180 dereceli fırına verin ve yaklaşık 15 dakika pişirin. Pirinç pilavı ile servis edebilirsiniz.

Kaynak tarifler (veriden):
- Fırında Kıymalı Karnıyarık [firinda-kiymali-karniyarik-99075b84] — eksik: sarımsak, soğan, yeşil biber

### İçinde soğan olmayan bir çorba önerir misin?

[salcali-corba-f5dbaf77] Salçalı Çorba

Malzemeler: domates salçası, karabiber, sıvı yağ, su, süt, tereyağı, tuz, un

Yapılış: Derin bir tencereye 2 yemek kaşığı tereyağı koyup eritin. Üzerine 1 yemek kaşığı sıvı yağ ve 3 yemek kaşığı domates salçası ekleyin. Salçanın kokusu çıkana kadar 2 dakika kavurun. Ardından 2 yemek kaşığı un ekleyip çırpıcıyla 1 dakika daha kavurun. 4,5 su bardağı suyu azar azar döküp çırpıcıyla karıştırın. Tuz ve karabiber ekleyip kaynamaya bırakın. Kaynadıktan sonra yarım su bardağı süt döküp karıştırın, tekrar kaynadığında ocaktan alın. Üzerini kuru nane ile süsleyerek servis edin.

Miktarlar Nasıl yapılır bölümünde.

Kaynak tarifler (veriden):
- Salçalı Çorba [salcali-corba-f5dbaf77]
- Artan Pilavdan Çorba [artan-pilavdan-corba-42209df7]
- Çerkez Çorbası [cerkez-corbasi-1756dcd9]

### Karnıyarık nasıl yapılır?

[karniyarik-e5a406a4] Karnıyarık yapımı:

Önce 7 adet küçük boy patlıcanı alacalı soyun, yıkayın ve kurutayın. Derin bir tavada sıvı yağ ısıtın ve patlıcanları 2–3 erli olarak arkalı önlü kızartın. Kızaran patlıcanları kağıt havlu üzerine alın.

Ayrıca geniş bir tavada yarım çay bardağı zeytinyağı ısıtın. 1 adet ince ince doğranmış soğan ve 2 diş sarımsak ekleyip yaklaşık 2 dakika kavurun. 350 gr kıyma ekleyip 5 dakika sürekli karıştırarak pişirin. Ardından 1 adet küp domates ve 1 adet ince ince doğranmış yeşil biber ekleyip yaklaşık 5 dakika ara ara karıştırarak pişirin. Son olarak 1 tatlı kaşığı domates salçası, tuz ve karabiber ekleyip 2 dakika daha pişirin.

Kızaran patlıcanları bir fırın kabına koyun, boylamına çizik atın ve ortalarını açın. İçlerini kıymalı harçla doldurun.

Sosu için bir kapta 1 tatlı kaşığı domates salçası, 1 yemek kaşığı zeytinyağı ve 1 su bardağı su karıştırın. Karnıyarıkların üzerine domates ve biber dilimleri yerleştirip salçalı sosu dökün. Önceden ısıtılmış 180 derecelik fırında yaklaşık 25 dakika pişirin. Fırından çıkarıp sıcak servis edin.

Porsiyon, kişi sayısı ve pişirme süresi hakkında veride bilgi yok. Malzeme miktarları Nasıl yapılır bölümünde yer alıyor.

Kaynak tarifler (veriden):
- Karnıyarık [karniyarik-e5a406a4]
- Kabak Karnıyarık [kabak-karniyarik-9988ebd9]
- Karnıyarık Poğaça [karniyarik-pogaca-cd274849]

### Sushi tarifi verir misin?

Aradığınız tarifi veri setimde bulamadım (sushi). Uydurma bir tarif vermek istemem; elinizdeki malzemeleri yazarsanız veriden uygun tarifleri önerebilirim.
