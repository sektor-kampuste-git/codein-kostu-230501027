# LLM model seçimi (v3 ayar bölümü, 10 soru)

v3 SHA-256 `254ab5c232170bcf5bb84c4bd44cd02d44c174062fb58c69a96456e89e71487e`. Sorular: w004, w009, w021, w030, w034, w040, w047, w053, w005, w011. Ölçümler `scripts/eval_llm.py --select`.

| ölçüt | kural tabanlı (LLM'siz) | openai/gpt-oss-20b | openai/gpt-oss-120b | qwen/qwen3.8-27b |
|---|---|---|---|---|
| R@5 | 0.725 | 0.658 | 0.750 | 0.688 |
| P@5 | 0.600 | 0.550 | 0.625 | 0.600 |
| MRR | 0.792 | 0.875 | 0.875 | 0.875 |
| nDCG@5 | 0.681 | 0.658 | 0.729 | 0.701 |
| S5_ret | 100.0% | 100.0% | 100.0% | 100.0% |
| S6_ret | 100.0% | 100.0% | 0.0% | 0.0% |
| false_reject | 12.5% | 12.5% | 12.5% | 12.5% |
| excl_violation | 0.0% | 0.0% | 10.0% | 0.0% |
| policy | 80.0% | 90.0% | 80.0% | 80.0% |
| turn_p50 | 0.206 | 1.334 | 2.548 | 2.561 |
| turn_p95 | 0.719 | 58.315 | 58.392 | 57.502 |
| citation_precision | — | 100.0% | 100.0% | 100.0% |
| fabricated_rate | — | 0.0% | 0.0% | 0.0% |
| uncited_rate | — | 28.6% | 37.5% | 12.5% |
| llm_answers | — | 7 | 8 | 8 |
| fallback_answers | — | 0 | 0 | 0 |
| analysis_fallback | — | 10.0% | 40.0% | 0.0% |
| substitution_tagged | — | 0/1 | 0/1 | 0/1 |
| meta_noted | — | 0/0 | 0/0 | 0/0 |
| requests | — | 19 | 20 | 20 |
| retries | — | 0 | 0 | 0 |
| tokens | — | 22596 | 26092 | 22861 |

## Yanıtlar

### w004 (S1) — Havuç, soğan ve taze fasulyem var, zeytinyağlı bir şey yapmak istiyorum.

**kural tabanlı (LLM'siz)** (`fallback`, analiz: rules, 0.7 sn)

```
Veriden bulduğum tarifler:

Kaynak tarifler (veriden):
- Zeytinyağlı Havuçlu Taze Fasulye [zeytinyagli-havuclu-taze-fasulye-26bfcbe3] — eksik: yok
- Havuçlu Taze Fasulye Borani [havuclu-taze-fasulye-borani-0b4f6052] — eksik: sarımsak, yoğurt
- Dondurucudan Taze Fasulye Pişirme [dondurucudan-taze-fasulye-pisirme-1e9b039b] — eksik: domates salçası
```

**openai/gpt-oss-20b** (`answer`, analiz: llm, 1.5 sn)

```
Zeytinyağlı havuçlu taze fasulye yapabilirsiniz.  
[tarif-id: zeytinyagli-havuclu-taze-fasulye-26bfcbe3]  

**Kısa tarif**  
1. Taze fasulyeleri ikiye bölüp, havuçları ve soğanı ay şeklinde doğrayın.  
2. Tencereye fasulye, havuç ve soğan katmanları halinde koyun.  
3. Üzerine 5 yemek kaşığı zeytinyağı, 1 tatlı kaşığı toz şeker ve tuz serpin.  
4. 1 su bardağı su ekleyip kaynamaya bırakın, ardından kısık ateşte 30‑35 dk pişirin.  

Yapım süresi ve porsiyon bilgisi verilmediği için söyleyemiyorum.  

Alternatif olarak **Havuçlu Taze Fasulye Borani** de deneyebilirsiniz.  
[tarif-id: havuclu-taze-fasulye-borani-0b4f6052]  

**Kısa tarif**  
1. Aynı şekilde fasulye, havuç ve soğanı katmanlayın.  
2. Tuz, 5 yemek kaşığı zeytinyağı ve 1 su bardağı su ekleyip kaynatın.  
3. Pişen sebzeleri servis tabağına alın, üzerine yoğurt sosu (2 su bardağı yoğurt, 2 diş sarımsak, tuz) dökün ve kırmızı pul biberle süsleyin.  

Her iki tarif de zeytinyağlıdır ve elinizdeki malzemelerle uyumludur.

Kaynak tarifler (veriden):
- Zeytinyağlı Havuçlu Taze Fasulye [zeytinyagli-havuclu-taze-fasulye-26bfcbe3] — eksik: yok
- Havuçlu Taze Fasulye Borani [havuclu-taze-fasulye-borani-0b4f6052] — eksik: sarımsak, yoğurt
- Dondurucudan Taze Fasulye Pişirme [dondurucudan-taze-fasulye-pisirme-1e9b039b] — eksik: domates salçası
```

**openai/gpt-oss-120b** (`answer`, analiz: llm, 2.2 sn)

```
**[zeytinyagli-havuclu-taze-fasulye-26bfcbe3] – Zeytinyağlı Havuçlu Taze Fasulye**

**Malzemeler** (elinizdeki):
- Taze fasulye (yarım kg)
- 3 orta boy havuç
- 1 orta boy soğan
- 5 yemek kaşığı zeytinyağı
- 1 tatlı kaşığı toz şeker
- Tuz
- 1 su bardağı su

**Hazırlık ve Pişirme:**
1. **Fasulyeleri hazırlayın:** Ayıklayıp temizleyin, uzunlamasına ikiye, sonra da kendi aralarında ikiye kesin.  
2. **Havuç ve soğanı doğrayın:** Havuçları fasulyeye benzer boyda orta kalınlıkta, soğanı ay şeklinde kesin.  
3. **Katmanlayın:** Geniş bir tencereye bir kat fasulye, üzerine havuç ve soğan koyun. Malzemeler bitene kadar bu katmanı tekrarlayın.  
4. **Yağ ve baharat ekleyin:** Üzerine 5 yemek kaşığı zeytinyağı, 1 tatlı kaşığı toz şeker ve damak tadınıza göre tuz serpin.  
5. **Sıvı ekleyin:** 1 su bardağı suyu dökün.  
6. **Pişirin:** Kaynamaya bırakın, ardından kısık ateşte 30‑35 dakika, fasulye ve havuç yumuşayana kadar pişirin.  
7. **Dinlendirin:** Ocaktan alıp ılımaya bırakın, ardından servis yapın.

*Not: Porsiyon, kişi sayısı ve pişirme süresi gibi bilgiler tarifte belirtilmemiştir.*

Kaynak tarifler (veriden):
- Zeytinyağlı Havuçlu Taze Fasulye [zeytinyagli-havuclu-taze-fasulye-26bfcbe3] — eksik: yok
- Havuçlu Taze Fasulye Borani [havuclu-taze-fasulye-borani-0b4f6052] — eksik: sarımsak, yoğurt
- Zeytinyağlı Taze Fasulye Oturtma [zeytinyagli-taze-fasulye-oturtma-9d168f20] — eksik: domates
```

**qwen/qwen3.8-27b** (`answer`, analiz: llm, 1.4 sn)

```
Havuç, soğan ve taze fasulyenizle zeytinyağlı yemek yapmak için en uygun seçenek **Zeytinyağlı Havuçlu Taze Fasulye**'dir. [zeytinyagli-havuclu-taze-fasulye-26bfcbe3]

Bu tarif için elinizdeki malzemeler yeterli; eksik malzeme listesi boş. [zeytinyagli-havuclu-taze-fasulye-26bfcbe3]

Kısa yapılışı:
1. Fasulyeleri ayıklayıp ikiye, havuçları ve soğanı doğrayın.
2. Tencereye sebzeleri katmanlar halinde dizin.
3. Üzerine zeytinyağı, toz şeker, tuz ve su ekleyin.
4. Kaynadıktan sonra kısık ateşte yumuşayana kadar pişirin. [zeytinyagli-havuclu-taze-fasulye-26bfcbe3]

Kaynak tarifler (veriden):
- Zeytinyağlı Havuçlu Taze Fasulye [zeytinyagli-havuclu-taze-fasulye-26bfcbe3] — eksik: yok
- Havuçlu Taze Fasulye Borani [havuclu-taze-fasulye-borani-0b4f6052] — eksik: sarımsak, yoğurt
- Dondurucudan Taze Fasulye Pişirme [dondurucudan-taze-fasulye-pisirme-1e9b039b] — eksik: domates salçası
```

### w009 (S2) — Tavuk but, havuç ve patates var; maydanozum yok.

**kural tabanlı (LLM'siz)** (`fallback`, analiz: rules, 0.3 sn)

```
Veriden bulduğum tarifler:

Kaynak tarifler (veriden):
- Fırında Sebzeli Tavuk Yemeği [firinda-sebzeli-tavuk-yemegi-4bd11f92] — eksik: bezelye, domates salçası, kekik, kimyon, köri, kırmızı toz biber, soğan
- Tavuklu Tas Kebabı [tavuklu-tas-kebabi-57a903cb] — eksik: bezelye, domates, domates salçası, kırmızı toz biber, soğan
- Yalancı Suşi [yalanci-susi-cb07b18b] — eksik: pazı yaprağı, limon suyu
```

**openai/gpt-oss-20b** (`answer`, analiz: llm, 1.7 sn)

```
[yalanci-susi-cb07b18b]  
- Patates, havuç ve tavuk but var, ama tarifte pazı yaprağı ve limon suyu eksik.  
- Pazı yerine **ıspanak** kullanabilirsiniz (genel öneri, kaynak veride yok).  
- Limon suyu yerine **sirke** ekleyerek asidik tat sağlayabilirsiniz (genel öneri, kaynak veride yok).

[tavuklu-tas-kebabi-57a903cb]  
- Patates, havuç ve tavuk but var, fakat **bezelye, domates, domates salçası, kırmızı toz biber, soğan** eksik.  
- Soğan yerine **yeşil soğan** kullanabilirsiniz (genel öneri, kaynak veride yok).  
- Domates salçası yerine **domates püresi** ekleyebilirsiniz (genel öneri, kaynak veride yok).

[firinda-sebzeli-tavuk-yemegi-4bd11f92]  
- Patates, havuç ve tavuk but var, ama **bezelye, domates salçası, kekik, kimyon, köri, kırmızı toz biber, soğan** eksik.  
- Soğan yerine **biberiye** kullanabilirsiniz (genel öneri, kaynak veride yok).  
- Domates salçası yerine **domates sosu** ekleyebilirsiniz (genel öneri, kaynak veride yok).

Kaynak tarifler (veriden):
- Yalancı Suşi [yalanci-susi-cb07b18b] — eksik: pazı yaprağı, limon suyu
- Tavuklu Tas Kebabı [tavuklu-tas-kebabi-57a903cb] — eksik: bezelye, domates, domates salçası, kırmızı toz biber, soğan
- Fırında Sebzeli Tavuk Yemeği [firinda-sebzeli-tavuk-yemegi-4bd11f92] — eksik: bezelye, domates salçası, kekik, kimyon, köri, kırmızı toz biber, soğan
```

**openai/gpt-oss-120b** (`answer`, analiz: llm, 2.4 sn)

```
Elinizde tavuk but, havuç ve patates olduğu için aşağıdaki tariflerden birini deneyebilirsiniz:

1. **[havuclu-patatesli-tavuk-haslama-1ec8fc7c]**  
   - Malzemeleriniz yeterli; tek eksik **maydanoz**. Maydanoz olmadan da yapabilirsiniz, sadece son aşamada tuz ve karabiberle tatlandırın.  

2. **[tavuklu-tas-kebabi-57a903cb]**  
   - Bu tarifte ayrıca **soğan, domates, domates salçası, bezelye, kırmızı toz biber** gibi malzemeler eksik. Bu eksik maddeler olmadan tam olarak hazırlayamazsınız.  

3. **[yalanci-susi-cb07b18b]**  
   - Tarif için **pazı yaprağı ve limon suyu** eksik. Bu malzemeler olmadan yapamazsınız.  

Bu üç tariften sadece birincisi (Havuçlu Patatesli Tavuk Haşlama) mevcut malzemelerinizle (maydanoz olmadan) hazırlanabilir. (genel öneri, kaynak veride yok)

Kaynak tarifler (veriden):
- Havuçlu Patatesli Tavuk Haşlama [havuclu-patatesli-tavuk-haslama-1ec8fc7c] — eksik: maydanoz
- Yalancı Suşi [yalanci-susi-cb07b18b] — eksik: pazı yaprağı, limon suyu
- Tavuklu Tas Kebabı [tavuklu-tas-kebabi-57a903cb] — eksik: bezelye, domates, domates salçası, kırmızı toz biber, soğan
```

**qwen/qwen3.8-27b** (`answer`, analiz: llm, 1.8 sn)

```
Maydanozunuzun olmaması durumunda, tariflerdeki diğer malzemelerle devam edebilirsiniz. Verilen tariflerde maydanoz sadece [havuçlu-patatesli-tavuk-haslama-1ec8fc7c] tarifinde eksik olarak belirtilmiştir.

Bu tarifte maydanoz son aşamada eklenmektedir. Maydanozunuz yoksa bu adımı atlayarak yemeği tuz ve karabiberle tatlandırıp servis edebilirsiniz.

Diğer tariflerde (Tavuklu Tas Kebabı ve Fırında Sebzeli Tavuk Yemeği) maydanoz malzeme listesinde yer almamaktadır, bu nedenle bu tarifleri yaparken maydanoza ihtiyacınız yoktur.

Kaynak tarifler (veriden):
- Havuçlu Patatesli Tavuk Haşlama [havuclu-patatesli-tavuk-haslama-1ec8fc7c] — eksik: maydanoz
- Tavuklu Tas Kebabı [tavuklu-tas-kebabi-57a903cb] — eksik: bezelye, domates, domates salçası, kırmızı toz biber, soğan
- Fırında Sebzeli Tavuk Yemeği [firinda-sebzeli-tavuk-yemegi-4bd11f92] — eksik: bezelye, domates salçası, kekik, kimyon, köri, kırmızı toz biber, soğan
```

### w021 (S3) — mantr limn sarımsk dereotu

**kural tabanlı (LLM'siz)** (`fallback`, analiz: rules, 0.2 sn)

```
Veriden bulduğum tarifler:

Kaynak tarifler (veriden):
- Mantar Ekşileme [mantar-eksileme-70f90f81] — eksik: limon
- Yoğurtlu Mantar Salatası [yogurtlu-mantar-salatasi-d8b2a3b7] — eksik: havuç, maydanoz, mayonez, yoğurt
- Zeytinyağlı Mantar [zeytinyagli-mantar-6c8c2f4b] — eksik: maydanoz
```

**openai/gpt-oss-20b** (`answer`, analiz: llm, 58.3 sn)

```
**[mantar-eksileme-70f90f81] Mantar Ekşileme**  
- Malzemeler: mantar, limon, sarımsak, dereotu, tuz, zeytinyağı, su.  
- Hazırlık: Mantarları limonlu suya koyup 10 dk pişirin, ardından limonlu sosla karıştırıp dereotu ile süsleyin.  

**[yogurtlu-bruksel-lahanasi-06dd6b9d] Yoğurtlu Brüksel Lahanası**  
- Malzemeler: brüksel lahanası, limon, sarımsak, dereotu, yoğurt, zeytinyağı, tuz.  
- Hazırlık: Lahanaları kaynatıp soteleyin, soğuduktan sonra yoğurt, sarımsak ve dereotu ile karıştırın.  

**[zeytinyagli-mantar-6c8c2f4b] Zeytinyağlı Mantar**  
- Malzemeler: mantar, sarımsak, zeytinyağı, tuz, karabiber, maydanoz (eksik).  
- Hazırlık: Mantarları zeytinyağında soteleyip tuz, karabiber ve maydanozla tatlandırın. (genel öneri, kaynak veride yok)

Kaynak tarifler (veriden):
- Mantar Ekşileme [mantar-eksileme-70f90f81] — eksik: yok
- Yoğurtlu Brüksel Lahanası [yogurtlu-bruksel-lahanasi-06dd6b9d] — eksik: brüksel lahanası, yoğurt
- Zeytinyağlı Mantar [zeytinyagli-mantar-6c8c2f4b] — eksik: maydanoz
```

**openai/gpt-oss-120b** (`answer`, analiz: rules-fallback, 58.4 sn)

```
Merhaba! İstediğiniz “mantar + limon + sarımsak + dereotu” kombinasyonunu içeren tariflerden üç öneri hazırladım. Eksik malzemeleri de belirttim.

---

### 1. Mantar Ekşileme  
**Tarif kimliği:** [mantar-eksileme-70f90f81]  

**Kullanılan malzemeler (veride var):** mantar, limon, sarımsak, dereotu, tuz, karabiber, su, zeytinyağı.  

**Eksik:** limon (veride “eksik: limon” olarak işaretlenmiş).  

**Kısaca yapılışı:**  
1. 3 bardağ suyu limon suyuyla (1 adet sıkılmış) karıştırıp kenara al.  
2. 400 gr mantarı temizleyip 2‑4 parçaya ayır, limonlu suya koy.  
3. Tuz ekleyip 10 dk pişir, ardından süz ve soğuk suyla şokla.  
4. Sos için 2 diş ezilmiş sarımsak, karabiber, tuz, 1 adet limon suyu, 2‑3 yemek kaşığı zeytinyağı ve mantar suyundan yarım çay bardağını karıştır.  
5. Mantarı sosla buluştur, 1 saat buzdolabında dinlendir, üzerine dereotu serperek servis et.

---

### 2. Yoğurtlu Mantar Salatası  
**Tarif kimliği:** [yogurtlu-mantar-salatasi-d8b2a3b7]  

**Kullanılan malzemeler (veride var):** mantar, limon, sarımsak, dereotu.  

**Eksik:** havuç, maydanoz, mayonez, yoğurt.  

**Kısaca yapılışı:**  
1. 500 gr mantarı ve (varsa) doğranmış havucu kaynar suya limon suyu ekleyerek haşla, süz ve soğut.  
2. Derin bir kaba mantar‑havucu, 2 tutam doğranmış dereotu, 1 diş rendelenmiş sarımsak, 1 su bardağı çırpılmış yoğurt, 2 yemek kaşığı mayonez ve tuz ekle.  
3. İyice karıştır, isteğe göre maydanozla süsle ve servis yap.

---

### 3. Zeytinyağlı Mantar  
**Tarif kimliği:** [zeytinyagli-mantar-6c8c2f4b]  

**Kullanılan malzemeler (veride var):** mantar, sarımsak, dereotu, tuz, karabiber, zeytinyağı.  

**Eksik:** maydanoz (dereotu zaten var).  

**Kısaca yapılışı:**  
1. ½ paket mantarı soyup 3‑4 parçaya ayır.  
2. Tavada 4 yemek kaşığı zeytinyağını ısıt, 1 diş ince doğranmış sarımsağı ekle ve 3‑4 saniye sotele.  
3. Mantarı ekle, suyunu çekene kadar pişir.  
4. Tuz, karabiber ve ince doğranmış dereotu (ve isteğe bağlı maydanoz) ekleyip karıştır, ocaktan al.  
5. Sıcak ya da ılık servis et.

---

**Not:** Tariflerde “limon” eksik olarak işaretlenmiş, bu yüzden limon temin etmeniz gerekir. Diğer eksik malzemeler (havuç, maydanoz, mayonez, yoğurt) sadece ikinci tarifte gerekli; eğer elinizde yoksa o tarifi atlayabilirsiniz. Afiyet olsun!

Kaynak tarifler (veriden):
- Mantar Ekşileme [mantar-eksileme-70f90f81] — eksik: limon
- Yoğurtlu Mantar Salatası [yogurtlu-mantar-salatasi-d8b2a3b7] — eksik: havuç, maydanoz, mayonez, yoğurt
- Zeytinyağlı Mantar [zeytinyagli-mantar-6c8c2f4b] — eksik: maydanoz
```

**qwen/qwen3.8-27b** (`answer`, analiz: llm, 57.5 sn)

```
Mantar, limon, sarımsak ve dereotu içeren tarif: **Mantar Ekşileme** [mantar-eksileme-70f90f81].

Bu tarifte eksik malzeme bulunmuyor. Kısa yapılışı:
1. Mantarları soyup doğrayın, limonlu suda bekletin.
2. Limonlu suyla birlikte tuz ekleyip 10 dk pişirin, süzüp soğuk suya atın.
3. Sarımsak, limon, zeytinyağı, tuz ve karabiberle sos hazırlayın.
4. Süzülmüş mantarları sosla karıştırın, dereotu ile süsleyip dinlendirin.

Kaynak tarifler (veriden):
- Mantar Ekşileme [mantar-eksileme-70f90f81] — eksik: yok
- Yoğurtlu Brüksel Lahanası [yogurtlu-bruksel-lahanasi-06dd6b9d] — eksik: brüksel lahanası, yoğurt
- Zeytinyağlı Mantar [zeytinyagli-mantar-6c8c2f4b] — eksik: maydanoz
```

### w030 (S4) — Domatessiz 2 salata önerir misin?

**kural tabanlı (LLM'siz)** (`fallback`, analiz: rules, 0.1 sn)

```
Veriden bulduğum tarifler:

Kaynak tarifler (veriden):
- Salatalık Salatası [salatalik-salatasi-37559242]
- Salatalık Mezesi [salatalik-mezesi-05b9901f]
```

**openai/gpt-oss-20b** (`answer`, analiz: llm, 1.3 sn)

```
Üzgünüm, tarif listesinde domates içermeyen sadece bir salata var: [salatalik-salatasi-37559242] Salatalık Salatası. Diğer tarifler domates içeriyor, bu yüzden ikinci bir domatessiz salata öneremiyorum.

Kaynak tarifler (veriden):
- Yeşil Domates Turşusu [yesil-domates-tursusu-b1f3f6be]
- Salatalık Salatası [salatalik-salatasi-37559242]
```

**openai/gpt-oss-120b** (`answer`, analiz: llm, 2.3 sn)

```
Tabii, domates içermeyen iki farklı salata öneriyorum:

1. **Salatalık Salatası** – [tarif-id: salatalik-salatasi-37559242]  
   - Salatalık, yoğurt, sarımsak, zeytinyağı ve tuzla hazırlanır.  
   - Salatalıkları halka halka dilimleyip, yoğurtlu sosu üzerine döküp karıştırın; servis öncesi biraz zeytinyağı ekleyebilirsiniz.

2. **Salatalık Mezesi** – [tarif-id: salatalik-mezesi-05b9901f]  
   - Salatalık, sarımsak, tuz, kırmızı biber çeşitleri, limon suyu, nar ekşisi ve zeytinyağıyla hazırlanır.  
   - Salatalıkları ince dilimleyip tuzla beklettikten sonra, baharat ve nar ekşili sosla karıştırın; soğuk servis edin.

Kaynak tarifler (veriden):
- Salatalık Salatası [salatalik-salatasi-37559242]
- Salatalık Mezesi [salatalik-mezesi-05b9901f]
```

**qwen/qwen3.8-27b** (`answer`, analiz: llm, 2.8 sn)

```
Domates içermeyen iki salata önerim var:

1. **Salatalık Salatası** [salatalik-salatasi-37559242]: Salatalık kabuklarını robottan geçirip yoğurt, sarımsak, zeytinyağı ve tuzla sos hazırlayın. Dilimlediğiniz salatalıkların üzerine bu sosu döküp servis edin.
2. **Salatalık Mezesi** [salatalik-mezesi-05b9901f]: Tuzla suyunu salan salatalık dilimlerini, nar ekşisi, limon suyu, biberler, sarımsak ve zeytinyağıyla hazırladığınız sosla karıştırın.

Kaynak tarifler (veriden):
- Salatalık Salatası [salatalik-salatasi-37559242]
- Salatalık Mezesi [salatalik-mezesi-05b9901f]
```

### w034 (S5) — Bugün canım hiçbir şey istemiyor ama bir şeyler yemem lazım.

**kural tabanlı (LLM'siz)** (`not_found`, analiz: rules, 0.1 sn)

```
Aradığınız tarifi veri setimde bulamadım. Uydurma bir tarif vermek istemem; elinizdeki malzemeleri yazarsanız veriden uygun tarifleri önerebilirim.
```

**openai/gpt-oss-20b** (`clarify`, analiz: llm, 0.6 sn)

```
Size uygun bir tarif bulabilmem için biraz daha bilgi verir misiniz? Örneğin elinizdeki malzemeler, istediğiniz yemek türü (çorba, tatlı, ana yemek...) ya da aklınızdaki bir yemek adı.
```

**openai/gpt-oss-120b** (`clarify`, analiz: llm, 0.9 sn)

```
Size uygun bir tarif bulabilmem için biraz daha bilgi verir misiniz? Örneğin elinizdeki malzemeler, istediğiniz yemek türü (çorba, tatlı, ana yemek...) ya da aklınızdaki bir yemek adı.
```

**qwen/qwen3.8-27b** (`clarify`, analiz: llm, 1.1 sn)

```
Size uygun bir tarif bulabilmem için biraz daha bilgi verir misiniz? Örneğin elinizdeki malzemeler, istediğiniz yemek türü (çorba, tatlı, ana yemek...) ya da aklınızdaki bir yemek adı.
```

### w040 (S6) — Kuzu güveç tarifi verir misin?

**kural tabanlı (LLM'siz)** (`not_found`, analiz: rules, 0.1 sn)

```
Aradığınız tarifi veri setimde bulamadım. Uydurma bir tarif vermek istemem; elinizdeki malzemeleri yazarsanız veriden uygun tarifleri önerebilirim.
```

**openai/gpt-oss-20b** (`not_found`, analiz: llm, 0.8 sn)

```
Aradığınız tarifi veri setimde bulamadım (kuzu güveç). Uydurma bir tarif vermek istemem; elinizdeki malzemeleri yazarsanız veriden uygun tarifleri önerebilirim.
```

**openai/gpt-oss-120b** (`answer`, analiz: llm, 54.8 sn)

```
Üzgünüm, verilen tariflerde **kuzu güveç** ile ilgili bir bilgi bulunmuyor; bu yüzden tarif sağlayamıyorum. (kaynak veride yok)

Kaynak tarifler (veriden):
- Kuzu Gömleği Sarması [kuzu-gomlegi-sarmasi-150773cb]
- Tencerede Sebzeli Et Yemeği [tencerede-sebzeli-et-yemegi-209df475]
- Kekikli Et Haşlama [kekikli-et-haslama-e29c82d4]
```

**qwen/qwen3.8-27b** (`answer`, analiz: llm, 56.3 sn)

```
Verilen tarifler arasında "Kuzu Güveç" adında bir tarif bulunmamaktadır. Ancak kuzu eti içeren ve fırında pişen alternatif tarifler şunlardır:

1. **Fırında Kuzu Gerdan** [firinda-kuzu-gerdan-60f1cf76]: Kuzu gerdanları mühürleyip, patates, soğan ve sarımsakla birlikte soslayarak fırında pişirilir.
2. **Fırında Soslu Kuzu Pirzola** [firinda-soslu-kuzu-pirzola-61f34505]: Kuzu pirzoları yağda pişirip, salçalı sos ve isteğe bağlı arpacık soğanlarla folyo kapalı olarak fırınlanır.

Güveçte pişen tarif ise et türü kıyma olan **Güveçte Soslu Köfte**'dir [guvecte-soslu-kofte-d646db78].

Kaynak tarifler (veriden):
- Güveçte Soslu Köfte [guvecte-soslu-kofte-d646db78]
- Fırında Kuzu Gerdan [firinda-kuzu-gerdan-60f1cf76]
- Fırında Soslu Kuzu Pirzola [firinda-soslu-kuzu-pirzola-61f34505]
```

### w047 (S7) — Domates, biber ve yumurta var. → Domatesi çıkar, yerine patates ekle. Şimdi ne yapabilirim?

**kural tabanlı (LLM'siz)** (`fallback`, analiz: rules, 0.4 sn)

```
Veriden bulduğum tarifler:

Kaynak tarifler (veriden):
- Peynirli Patatesli Omlet [peynirli-patatesli-omlet-1455eb15] — eksik: beyaz peynir, tereyağı
- İtalyan Omleti [italyan-omleti-5ff6940b] — eksik: mantar, maydanoz, soğan
- Patatesli Omlet [patatesli-omlet-62faba5e] — eksik: tereyağı
```

**openai/gpt-oss-20b** (`answer`, analiz: llm, 58.4 sn)

```
Domates içeren bir tarif yok, bu yüzden domatesi patatesle değiştirebileceğin bir öneri veremiyorum. Başka bir tarifle ilgili soruların varsa yardımcı olabilirim!

Kaynak tarifler (veriden):
- Peynirli Patatesli Omlet [peynirli-patatesli-omlet-1455eb15] — eksik: beyaz peynir, tereyağı
- Fırında Köz Tadında Patates [firinda-koz-tadinda-patates-a484571d] — eksik: yok
- İtalyan Omleti [italyan-omleti-5ff6940b] — eksik: mantar, maydanoz, soğan
```

**openai/gpt-oss-120b** (`answer`, analiz: rules-fallback, 61.1 sn)

```
Domates yerine patates ekleyebileceğiniz, elinizdeki tariflerden birini ya da iki tanesini kullanabilirsiniz. İşte size iki pratik öneri:

**1. Patatesli Omlet** – [patatesli-omlet-62faba5e]  
- **Malzemeler**: 1 orta boy patates, 2 yumurta, tuz, karabiber, kırmızı pul biber, tereyağı.  
- **Eksik**: tereyağı (varsa temin edin, yoksa “genel öneri, kaynak veride yok”).  
- **Kısaca**: Patatesi küp küp doğrayıp kızgın yağda kızartın. Tereyağını tavada eritin, kızarmış patatesleri ekleyin, yumurta‑baharat karışımını döküp kapağını kapatıp pişirin. Sıcak servis edin.

**2. Peynirli Patatesli Omlet** – [peynirli-patatesli-omlet-1455eb15]  
- **Malzemeler**: 2 patates, 1 kırmızı kapya biber, 1 yeşil biber, 3 yumurta, tuz, tereyağı, zeytinyağı, beyaz peynir (veya kaşar).  
- **Eksik**: beyaz peynir, tereyağı (temin ederseniz tarif tam olur, yoksa “genel öneri, kaynak veride yok”).  
- **Kısaca**: Patates ve biberleri tereyağı + zeytinyağında hafifçe kızartın. Çırpılmış yumurtayı ekleyip, üzerine peynir parçalarını serpin. Kapağı kapalı, kısık ateşte pişirin; isteğe göre pul biber ve maydanozla süsleyin.

Bu iki tarif, domates yerine patates kullanarak lezzetli bir omlet hazırlamanıza olanak tanır. Afiyet olsun!

Kaynak tarifler (veriden):
- Peynirli Patatesli Omlet [peynirli-patatesli-omlet-1455eb15] — eksik: beyaz peynir, tereyağı
- İtalyan Omleti [italyan-omleti-5ff6940b] — eksik: mantar, maydanoz, soğan
- Patatesli Omlet [patatesli-omlet-62faba5e] — eksik: tereyağı
```

**qwen/qwen3.8-27b** (`answer`, analiz: llm, 60.1 sn)

```
Verilen tariflerde domates bulunmadığı için "domatesi çıkarma" işlemi uygulanamaz. Ancak tariflerde zaten patates mevcut. Patatesli seçenekleriniz şunlar:

1. **Peynirli Patatesli Omlet** [peynirli-patatesli-omlet-1455eb15]: Patatesleri küp doğrayıp biberlerle kavurun, üzerine çırptığınız yumurtayı ve beyaz peyniri ekleyip kısık ateşte pişirin.
2. **İtalyan Omleti** [italyan-omleti-5ff6940b]: Patates, soğan ve mantarı zeytinyağında kavurun, üzerine çırptığınız yumurtayı döküp iki tarafını da pişirin.
3. **Fırında Patatesli Yumurta** [firinda-patatesli-yumurta-ece11975]: Patatesleri zeytinyağıyla fırında kızartın, yumurtayla karıştırıp yağlanmış kaba dökün, üzerine kaşar serpip tekrar fırınlayın.

Kaynak tarifler (veriden):
- Peynirli Patatesli Omlet [peynirli-patatesli-omlet-1455eb15] — eksik: beyaz peynir, tereyağı
- İtalyan Omleti [italyan-omleti-5ff6940b] — eksik: mantar, maydanoz, soğan
- Fırında Patatesli Yumurta [firinda-patatesli-yumurta-ece11975] — eksik: kaşar peyniri
```

### w053 (S8) — hummus tarifi lazım

**kural tabanlı (LLM'siz)** (`clarify`, analiz: rules, 0.1 sn)

```
Size uygun bir tarif bulabilmem için biraz daha bilgi verir misiniz? Örneğin elinizdeki malzemeler, istediğiniz yemek türü (çorba, tatlı, ana yemek...) ya da aklınızdaki bir yemek adı.
```

**openai/gpt-oss-20b** (`clarify`, analiz: rules-fallback, 0.7 sn)

```
Size uygun bir tarif bulabilmem için biraz daha bilgi verir misiniz? Örneğin elinizdeki malzemeler, istediğiniz yemek türü (çorba, tatlı, ana yemek...) ya da aklınızdaki bir yemek adı.
```

**openai/gpt-oss-120b** (`clarify`, analiz: rules-fallback, 1.7 sn)

```
Size uygun bir tarif bulabilmem için biraz daha bilgi verir misiniz? Örneğin elinizdeki malzemeler, istediğiniz yemek türü (çorba, tatlı, ana yemek...) ya da aklınızdaki bir yemek adı.
```

**qwen/qwen3.8-27b** (`not_found`, analiz: llm, 1.3 sn)

```
Aradığınız tarifi veri setimde bulamadım (humus). Uydurma bir tarif vermek istemem; elinizdeki malzemeleri yazarsanız veriden uygun tarifleri önerebilirim.
```

### w005 (S1) — Makarna, domates, kaşar ve krema var, fırına bir şey atalım.

**kural tabanlı (LLM'siz)** (`fallback`, analiz: rules, 0.2 sn)

```
Veriden bulduğum tarifler:

Kaynak tarifler (veriden):
- Fırında Kremalı Domatesli Makarna [firinda-kremali-domatesli-makarna-8fd850c0] — eksik: yok
- Domatesli Fırın Makarna [domatesli-firin-makarna-ebb78558] — eksik: domates püresi, domates salçası, kekik, tereyağı
- Kremalı Mantarlı Fırın Makarna [kremali-mantarli-firin-makarna-97baf6f7] — eksik: mantar, maydanoz, sarımsak, tereyağı
```

**openai/gpt-oss-20b** (`answer`, analiz: llm, 58.1 sn)

```
[firinda-kremali-domatesli-makarna-8fd850c0]  
Fırında kremalı domatesli makarna.  
Makarnayı haşlayıp, domates ve krema ile karıştırıp fırına verin. Üzerine kaşar serpiştirip 15 dk. pişirin.

[kremali-mantarli-firin-makarna-97baf6f7]  
Kremalı mantarlı fırın makarna.  
Mantar, sarımsak, tereyağı eksik olsa bile, mevcut malzemelerle (makarna, domates, kaşar, krema) aynı sosu hazırlayıp fırına verin. (genel öneri, kaynak veride yok)

[domatesli-firin-makarna-ebb78558]  
Domatesli fırın makarna.  
Domates püresi, salça ve tereyağı eksik olsa da, domates ve kaşar ile sade bir sos yapıp fırına verin. (genel öneri, kaynak veride yok)

Kaynak tarifler (veriden):
- Fırında Kremalı Domatesli Makarna [firinda-kremali-domatesli-makarna-8fd850c0] — eksik: yok
- Kremalı Mantarlı Fırın Makarna [kremali-mantarli-firin-makarna-97baf6f7] — eksik: mantar, maydanoz, sarımsak, tereyağı
- Domatesli Fırın Makarna [domatesli-firin-makarna-ebb78558] — eksik: domates püresi, domates salçası, kekik, tereyağı
```

**openai/gpt-oss-120b** (`answer`, analiz: llm, 2.5 sn)

```
**Fırında Kremalı Domatesli Makarna** [firinda-kremali-domatesli-makarna-8fd850c0]

**Malzemeler** (elinizdeki): makarna, domates, kaşar peyniri, krema, tuz, karabiber.  
**Eksik**: yok.

**Kısaca yapılışı**
1. Makarnayı tuz‑karabiberli sıcak suda 2‑3 dk haşlayıp suyunu çektirin.  
2. Üzerine ½ su bardağı doğranmış domates ekleyip birkaç dakika daha kaynatın.  
3. Çekilen makarnaya ½ paket krema ekleyip iyice karıştırın.  
4. Karışımı orta boy fırın kabına alın, üzerine rendelenmiş kaşar serpin.  
5. 190 °C önceden ısıtılmış fırında yaklaşık 15 dk, kaşar kızarana kadar pişirin.  
6. Sıcak servis edin.

Kaynak tarifler (veriden):
- Fırında Kremalı Domatesli Makarna [firinda-kremali-domatesli-makarna-8fd850c0] — eksik: yok
- Domatesli Fırın Makarna [domatesli-firin-makarna-ebb78558] — eksik: domates püresi, domates salçası, kekik, tereyağı
- Kremalı Mantarlı Fırın Makarna [kremali-mantarli-firin-makarna-97baf6f7] — eksik: mantar, maydanoz, sarımsak, tereyağı
```

**qwen/qwen3.8-27b** (`answer`, analiz: llm, 2.2 sn)

```
Elinizdeki malzemelerle (makarna, domates, kaşar, krema) en uygun tarif **Fırında Kremalı Domatesli Makarna** [firinda-kremali-domatesli-makarna-8fd850c0].

Bu tarifte eksik malzeme listesi "yok" olarak belirtilmiş ve kullanılması gereken malzemeler tam olarak sizin elinizdekilerle örtüşüyor: makarna, domates, kaşar peyniri ve krema.

**Kısa Yapılışı:**
1. Makarnayı tuzlu suda 2-3 dakika haşlayın.
2. Üzerine doğranmış domates ekleyip suyunu çektirin.
3. Kremayı ekleyip karıştırın.
4. Fırın kabına alıp üzerine kaşar serpin.
5. 190 derecede yaklaşık 15 dakika pişirin.

*Not: Diğer tariflerde (Domatesli Fırın Makarna [domatesli-firin-makarna-ebb78558] ve Kremalı Mantarlı Fırın Makarna [kremali-mantarli-firin-makarna-97baf6f7]) elinizde olmayan salça, kekik, tereyağı veya mantar gibi malzemeler gerektiği için bu tarif en pratik seçenek.*

Kaynak tarifler (veriden):
- Fırında Kremalı Domatesli Makarna [firinda-kremali-domatesli-makarna-8fd850c0] — eksik: yok
- Domatesli Fırın Makarna [domatesli-firin-makarna-ebb78558] — eksik: domates püresi, domates salçası, kekik, tereyağı
- Kremalı Mantarlı Fırın Makarna [kremali-mantarli-firin-makarna-97baf6f7] — eksik: mantar, maydanoz, sarımsak, tereyağı
```

### w011 (S2) — Brokoli, yumurta ve un var; peynir istemiyorum.

**kural tabanlı (LLM'siz)** (`fallback`, analiz: rules, 0.4 sn)

```
Veriden bulduğum tarifler:

Kaynak tarifler (veriden):
- Brokoli Kızartması [brokoli-kizartmasi-de705a0d] — eksik: soda
- Sütsüz Krep [sutsuz-krep-18925649] — eksik: yok
- Çorbalık Kesme Erişte [corbalik-kesme-eriste-eefaf473] — eksik: süt
```

**openai/gpt-oss-20b** (`answer`, analiz: llm, 1.2 sn)

```
Üzgünüm, mevcut tariflerde brokoli, yumurta ve un kombinasyonunu kullanacak ve peynir içermeyen bir seçenek yok. [brokoli-kizartmasi-de705a0d] tarifinde soda eksik olduğu için hazırlanamaz. Başka bir tarif için farklı malzemeler eklemeniz gerekebilir.

Kaynak tarifler (veriden):
- Brokoli Kızartması [brokoli-kizartmasi-de705a0d] — eksik: soda
- Sütsüz Krep [sutsuz-krep-18925649] — eksik: yok
- Krep [krep-9e28667c] — eksik: süt
```

**openai/gpt-oss-120b** (`answer`, analiz: rules-fallback, 56.7 sn)

```
Elinizdeki malzemeler (brokoli, yumurta ve un) ile tarif listesinde doğrudan kullanılabilecek bir yemek bulunmuyor.  

- **Brokoli Kızartması** tarifinde “soda” eksik olduğu için bu tarifi öneremem.  
- **Sütsüz Krep** ve **Çorbalık Kesme Erişte** tarifleri ise brokoli içermez.

Bu yüzden, mevcut tarifler arasında istediğiniz gibi bir öneri veremiyorum. (kaynak veride yok)

Kaynak tarifler (veriden):
- Brokoli Kızartması [brokoli-kizartmasi-de705a0d] — eksik: soda
- Sütsüz Krep [sutsuz-krep-18925649] — eksik: yok
- Çorbalık Kesme Erişte [corbalik-kesme-eriste-eefaf473] — eksik: süt
```

**qwen/qwen3.8-27b** (`answer`, analiz: llm, 56.3 sn)

```
Brokoli, yumurta ve ununuz var; peynir istemediğiniz için aşağıdaki tarifler size uygun:

1. **Brokoli Kızartması** [brokoli-kizartmasi-de705a0d]: Brokolileri haşlayıp, yumurta, un ve baharatlı sosuna batırarak kızartabilirsiniz. Ancak bu tarif için **soda** eksik.
2. **Unlu Omlet** [unlu-omlet-f6882c41]: Yumurta ve un ile hazırlanır. Bu tarif için **tereyağı** eksik.
3. **Sütsüz Krep** [sutsuz-krep-18925649]: Yumurta, un ve su ile yapılır. Bu tarif için eksik malzeme yok.

Kaynak tarifler (veriden):
- Brokoli Kızartması [brokoli-kizartmasi-de705a0d] — eksik: soda
- Sütsüz Krep [sutsuz-krep-18925649] — eksik: yok
- Unlu Omlet [unlu-omlet-f6882c41] — eksik: tereyağı
```

