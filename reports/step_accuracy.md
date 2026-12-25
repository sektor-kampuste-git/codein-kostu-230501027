# Yapılış adımlarının doğruluğu (2026-12-24)

> Bu ölçüm b8dcf72'den önceki sürümle yapıldı: o sürümde ikinci ve üçüncü tarifin yapılışı LLM'e 500 karakterle gidiyordu,
> şimdi 1.500 karakterle gidiyor. Sonuçlar yeni sürüm için yeniden ölçülmedi.

**Soru:** LLM'in anlattığı yapılış adımları kaynak tarifle uyuşuyor mu?

**Sonuç:** Okunan 23 yanıtın hiçbirinde kaynakla çelişen adım bulunmadı. Bir yanıtta kaynakta olmayan küçük bir ayrıntı,
bir yanıtta da karar verilemeyen bir ifade var. Örneklem küçük; aşağıdaki aralıklar bu yüzden geniş.

## Yöntem

- Set ve ölçüt çalıştırmadan önce donduruldu: `data/eval/step_accuracy.jsonl` (8ca43e4, SHA-256 yanında, tohum 20261224).
  Daha önce okunan yanıtlardaki ve 24 Aralık canlı denemelerindeki tarifler alınmadı.
- A: "TARİF nasıl yapılır?" (18 soru; yapılış uzunluğuna göre 6 kısa, 6 orta, 6 uzun). B: "Elimde X, Y ve Z var, ne
  yapabilirim?" (7 soru).
- Uygulamanın yanıt hattından (ChatService, Groq qwen/qwen3.8-27b) bir kez geçirildi. Ham yanıtlar:
  `reports/llm_runs/step_accuracy_qwen_qwen3.8-27b.jsonl`.
- **B'nin son iki sorusu (B06, B07) yanıtsız kaldı:** 60 istek sınırı, Groq'un dakika sınırına takılıp yinelenen (429)
  istekleri de saydı. Sonuçlar 25 değil 23 yanıta aittir.
- Her iddia bir sınıfa kondu ve dayandığı kaynak cümlesi yazıldı: `reports/step_accuracy_claims.jsonl` (342 iddia).
  Alıntıların kaynakta geçtiğini kod denetler (`scripts/step_accuracy.py --summary`).
- **Değerlendirmeyi yapay zekâ kodlama asistanı yaptı; ikinci bir insan değerlendirici yok.** Aynı asistan uygulamanın kodunu da
  yazdı. Alıntı denetimi alıntının var olduğunu gösterir, sınıfın doğru seçildiğini değil.

## Yanıt düzeyinde

| ölçüt | A (18 yanıt) | B (5 yanıt) |
|---|---|---|
| kaynakta olmayan adım ya da ayrıntı içeren | 1/18 (%95 aralık: %1–26) | 0/5 (%0–43) |
| kaynakla çelişen adım içeren | 0/18 (%0–18) | 0/5 (%0–43) |
| belirsiz ifade içeren | 0/18 (%0–18) | 1/5 (%4–62) |
| yapılışı hiç anlatmayan | 0 | 0 |

## İddia düzeyinde

| | tarif | iddia | kaynakta var | kaynakta yok | çelişiyor | belirsiz |
|---|---|---|---|---|---|---|
| A, birinci tarif | 18 | 275 | 274 | 1 | 0 | 0 |
| B, birinci tarif | 5 | 47 | 46 | 0 | 0 | 1 |
| B, ikinci ve üçüncü tarif | 6 (3 yanıtta) | 20 | 20 | 0 | 0 | 0 |

Aynı yanıttaki iddialar birbirinden bağımsız olmadığı için iddia düzeyinde güven aralığı verilmedi. Yanıtlardaki bütün
derece, süre ve miktar sayıları kaynakta geçiyor (kodla; sayının doğru adımda kullanıldığı okunarak denetlendi).

## Bulunan ifadeler

| soru | sınıf | yanıtta | kaynakta |
|---|---|---|---|
| A09 Bisküvili Etimek Tatlısı | kaynakta yok | "Bisküvileri mutfak robotundan geçirip un haline getirin" | "bisküvileri mutfak robotundan geçirin" |
| B01 Cevizli Tarator | belirsiz | salça ve baharatları "ekleyip iyice karıştırın" | "ekleyip, mutfak robotundan iyice geçirin" |

A13'te (Kayseri Yağlaması) tuz ve baharat yanıtta son 2-3 dakikalık pişirmeden önce, kaynakta sonra ekleniyor. Sonucu
değiştirmediği için ölçüte göre hata sayılmadı.

## Hata sayılmayan ama görülenler

- **Kesik giden tarifler:** B'de adımı anlatılan 6 ikinci/üçüncü tarifin 4'ünde yanıt "tarif metni burada kesildiği için
  kalan adımları veremiyorum" diyor, uydurmuyor. B01'deki Kahvaltılık Salça Kavurması ise baharat ve ceviz adımlarından
  önce, kesildiği söylenmeden bitiyor.
- **Atlanan adım:** A18 (Kedi Dilli Profiterol) vanilyayı anlatmıyor. Ölçüt atlanan adımları saymıyordu.
- **Yersiz not:** A06, A12 ve B03 yanıtlarının altında "Malzeme değişikliği/ikame" notu çıkıyor; tarifin kendi
  "yerine" sözcüğü kuralı tetikliyor (`SUBST_RE`).

## Sınırlar

- Sonuç, yapılışı tam gönderilen tarifler için geçerli: örneklemin en uzunu 1.922 karakter, sınır 4.000.
- İkinci ve üçüncü tarif için kanıt zayıf (3 yanıt, 6 tarif). Takip soruları ölçülmedi.
- Düzeltme öncesinde elle okunan 30 yanıtla (15'inde verilmeyen adım) doğrudan karşılaştırılamaz; örneklem ve soru türü farklı.
- Uygulama bu sonuca bakılarak değiştirilmedi.
