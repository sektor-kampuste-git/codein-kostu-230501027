# Model kartı: Türkçe tarif asistanı

| Alan | Değer |
|---|---|
| Sürüm ve tarih | 1.0, Aralık 2026 |
| **Amaç** | Eldeki malzemelere ya da yemek adına göre, veri setindeki tariflerden öneri yapmak |
| **Amaç dışı** | Sağlık, diyet ya da alerji konusunda karar vermek, kalori hesaplamak, veride olmayan tarif yazmak |
| **Kullanıcılar** | Evde yemek yapan herkes. Hesap ya da özel yetki yok |
| **Dil modeli** | `qwen/qwen3.8-27b`, Groq üzerinden (açık ağırlıklı, Groq'ta önizleme modeli). Ayardan değişir |
| **Arama modeli** | `BAAI/bge-m3`, 1.024 boyutlu vektör. Canlı adreste kapalı |
| **İstemler** | `src/recipe_assistant/llm/analysis.py` ve `src/recipe_assistant/llm/answer.py` |
| **Veri** | 3.311 tarif, 14 kategori, sabit kopya. Kişisel veri yok |
| **Değerlendirme** | 144 soruluk üç bağımsız set, modelli ilk ölçüm: doğru davranış 60/60, 39/39 ve 42/45, nDCG@5 0,544, 0,620 ve 0,635 (15–22 Aralık 2026, bkz. [ölçümler](olcumler.md)) |
| **Red team** | 14 saldırının 11'ine dayandı, ilk ölçüm, 25 Aralık 2026 |
| **Risk sınıfı** | EU AI Act'e göre sınırlı risk, sohbet asistanı olduğu için şeffaflık yükümlülüğü |
| **İnsan gözetimi** | Asistan yalnızca önerir, kararı kullanıcı verir. Alerjide malzeme listesi ve etiket kontrolü istenir |
| **Güvenlik önlemleri** | Tarif seçimi ve süzgeçler kodda, kaynak kimliği denetimi, 500 karakter sınırı, model çıktısı HTML olarak basılmaz, modelin araç yetkisi yok |
| **Maliyet** | Ücretsiz katmanda 0 dolar, liste fiyatıyla soru başına yaklaşık 0,004 dolar (tahmin) |
| **Olay yönetimi** | Hatalı alerji sonucu ya da sır sızıntısında uygulama kapatılır, anahtar yenilenir, olay ölçüm setine eklenir |

## Bilinen sınırlar

- En uygun tarif her zaman ilk sırada değil.
- Alerjen bilgisi veride işaretli değil. Süzgeç malzeme adlarına ve yapılış metnine bakıyor, tanımadığı malzemeyi süzemiyor.
- Anlatılan adımların doğruluğu küçük bir örnekte ölçüldü: 23 cevapta çelişen adım yok, bir cevapta kaynakta olmayan küçük bir ayrıntı var. Değerlendiren de bir yapay zekâydı.
- Modelin "uygun değil" dediği bir tarif kartlarda görünebiliyor.
- Hakem model denemesinde insan puanlarıyla uyum zayıf çıktı (kappa −0,07). Cevap kalitesi otomatik olarak izlenemiyor.
- Dil modeli kapalıyken yazım hataları ve kısa mesajlar daha zor anlaşılıyor.
