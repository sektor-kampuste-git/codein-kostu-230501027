# Sunum özeti — Türkçe Yemek Tarifi Asistanı

Kaynak: `docs/proje_raporu.md`. Sayılar rapor dosyalarından alındı. Ana sonuç havuz test yarısının bağımsız, tek seferlik ölçümü (8. slayt).

## Slaytlar (13; 11. slayt isteğe bağlı birleştirilebilir)

### 1. Türkçe Yemek Tarifi Asistanı
- Evdeki malzemelerden, yemek adından ya da türünden Türkçe tarif öneren sohbet asistanı
- Temel ilke: yanıt yalnızca veri setindeki tariflere dayanır, tarif uydurulmaz
- Her öneride kaynak tarif kimliği; eksik malzemeler kodla hesaplanır
- Yerel CLI + tek sayfalık web demosu

### 2. Problem ve hedef
- Genel sohbet modelleri tarif uydurabiliyor; kaynak göstermiyor
- Hedef: "veride ne varsa onu söyleyen" güvenilir asistan
- Veride olmayan bilgi (porsiyon, süre, kalori, diyet) "veride yok" diye belirtilir
- Belirsiz istekte tahmin yerine soru sorulur

### 3. Veri seti
- Hugging Face `mertbozkurt/turkish-recipe` (MIT), metinler ye-mek.net kaynaklı
- 5.252 ham satır → temizleme ve tekilleştirme sonrası **3.311 tarif**, 14 kategori
- 29.628 malzeme satırı ayrıştırıldı (ad %99,7, miktar %83, birim %81,4 dolu)
- Porsiyon, süre ve diyet etiketi veride yok

### 4. Mimari
- Veri hattı: CSV → malzeme ayrıştırma → kanonik malzeme sözlüğü → PostgreSQL 17 + pgvector
- Hibrit arama: yapısal malzeme eşleşmesi + tam metin + anlamsal (bge-m3) + başlık benzerliği
- LLM (Groq, qwen3.8-27b) yalnızca soruyu normalize eder ve yanıtı yazar; tarif seçimi ve atıf denetimi kodda
- LLM yoksa ya da kota dolarsa aynı hat kural tabanlı çalışır (LLM'siz mod)

### 5. Güvenilirlik kuralları (kodla)
- Sonuç kümesinde olmayan atıf metinden silinir → üç bağımsız ölçümde (Ahmet 2, havuz testi, DeepSeek) **0 uydurma atıf**
  (yalnızca tarif kimliği ölçüldü, anlatılan adımların doğruluğu değil)
- Sonuç yoksa LLM çağrılmaz: "bulunamadı" ya da netleştirme şablonu
- Hariç tutma ("soğan olmasın", "vegan", "laktoz") arama aşamasında uygulanır
- İkame ve kapsam dışı bilgiler "genel öneri, kaynak veride yok" etiketi alır

### 6. Önemli kararlar
- Embedding: bge-m3 (v1 test MRR@10 0,884; e5-large 0,764)
- Ağırlıklı hibrit skor, RRF değil (v1 test nDCG@5 0,850'ye karşı 0,666)
- LLM: qwen3.8-27b (10 soruluk kıyasta analiz yedeğine düşme %0, hariç tutma ihlali %0)
- Değerlendirmede LLM hakem yok; tüm ölçütleri kod hesaplar

### 7. Değerlendirme yöntemi
- Geliştirici setleri (v1, v2, v3), Ahmet'in yazdığı iki set, yapay zekâ araçlarından toplanan 120 + 39 soru
- **Havuz test yarısı (60 soru, ana sonuç):** kilitli tutuldu, kod sabitlendikten sonra etiketlendi, **tek seferlik ölçüm**
- Ahmet 2 (45 soru) ve DeepSeek (39 soru) da sistem görmeden donduruldu, birer kez ölçüldü
- Ölçütler: nDCG@5, MRR, beklenen davranış, yanlış ret, uydurma atıf (yalnızca tarif kimliği), veride olmayan yemekte ret
- Görülerek ayarlanan setler "kirli / iyimser" diye ayrı raporlandı

### 8. Ana sonuç — havuz test yarısı (bağımsız, tek ölçüm; 60 soru, 3 yapay zekâ aracından)
| ölçüt | LLM'siz | LLM'li |
|---|---|---|
| nDCG@5 | 0,578 | 0,544 |
| MRR | 0,621 | 0,690 |
| beklenen davranış | %98,3 | **%100** |
| yanlış ret | %11,1 | **%3,7** |
| uydurma atıf (yalnızca kimlik) | — | **0** |
| veride olmayan yemekte ret | %100 | %100 |

İkinci bağımsız sonuç (DeepSeek, 39 soru; ölçüm Ahmet incelemesinden önce; sonradan 13 tartışmalı etiketi inceledi, yalnızca ds03 değişti, sonuç aynı): nDCG@5 0,541 / 0,620, davranış %97,4 / %100,
uydurma atıf (kimlik) 0. Önceki bağımsız sonuç (Ahmet 2, 45 soru): nDCG@5 0,461 / 0,635, davranış %86,7 / %93,3.

### 8b. Bilinen ölçüm boşluğu: yapılış adımları (2026-12-24)
- 24 Aralık'a kadar öneri yanıtında LLM yapılışın yalnızca ilk 500 karakterini görüyordu (3.311 tarifin 3.238'i kesikti)
- Elle okunan 30 kayıtlı yanıtın **15'inde modele verilmeyen bir adım** vardı; en az 3'ü tarifle çelişiyordu
- "Uydurma 0" bunu yakalamadı: yalnızca atıf kimliğini ölçüyordu
- Düzeltildi: ilk tarif tam gidiyor. Küçük ölçüm (23 yanıt, değerlendirici yapay zekâ): çelişen adım 0,
  kaynakta olmayan ayrıntı 1 (`reports/step_accuracy.md`)
- Ölçümden sonra ikinci ve üçüncü tarifin sınırı 500'den 1.500 karaktere çıktı: tariflerin %78'i tam gidiyor

### 9. Ana bulgu: görülen setler iyimser
- v1 (geliştirici): nDCG@5 0,850 → bağımsız v2: 0,494
- Havuz: geliştirme yarısı düzeltme öncesi 0,500 → düzeltme sonrası (kirli) 0,729 → kilitli test yarısı 0,578
- Davranış güçlü ve tutarlı: test yarısında LLM'li %100, uydurma atıf (kimlik) yok, veride olmayan yemeklerin hepsi reddedildi
- LLM'in getirmeye katkısı setten sete değişiyor (Ahmet 2'de +0,17, test yarısında −0,03); tutarlı katkısı davranışta

### 10. Ölçüm sonrası iyileştirmeler (kirli)
- Diyet → malzeme grubu dışlama; brunch/atıştırmalık eşanlamlıları; kısa yazım hataları için düzenleme mesafesi
- LLM'siz takipte yöntem soruları; belirsizde zorunlu netleştirme; "tavada balık" → ana malzemeyle arama
- Ahmet 2 LLM'siz: nDCG@5 0,461 → 0,701, yanlış ret %38,1 → %4,8 (**kirli / iyimser**)
- v1 (0,850) ve Ahmet 1 değişmedi

### 10b. Son kontrol sonrası (kirli)
- Hariç tutma ihlali (DeepSeek, LLM'li 5 soru): 8/51 → 0/50 (sözlüğe göre; ham metin denetimi 2026-12-23'te eklendi); diyabet sorularına kodla sağlık notu
- LLM'siz gereksiz netleştirme azaldı: DeepSeek nDCG@5 0,541 → 0,629, yanlış ret 3/17 → 0/17
- Kural + LLM sonuç birleştirme: denendi, kontrol setinde kazanç yok, uygulanmadı
- Sıfırdan Docker kurulumu temiz kopyada doğrulandı

### 10c. Kullanım sırasında bulunan hatalar (2026-12-24, kirli)
- Alerji: 12 yaygın alerjen tek tek denendi; alerjenli sonuç 18/680 → 0/720 (72 deneme sorusu)
- "Başka öner", "tahin yok", "4 kişiye göre yaz" gibi takip mesajları artık önceki isteği koruyor
- "Salata" salatalık turşusu, "içecek öner" ilgisiz tarif getirmiyor
- 30 sn arayla sorulunca LLM'siz kalan tur 4/12 → 0/12 (kayıtlı turlarla benzetim; canlı 5 sorudan 1'i LLM'siz kaldı)

### 11. Ölçeklenebilirlik ve kurulum
- Veritabanı bağlantı havuzu (psycopg_pool): 6 eşzamanlı istek 0,48 sn (sırayla 1,02 sn)
- `docker compose up -d --build`: veritabanı + uygulama, GPU gerekmez, portlar yalnızca 127.0.0.1
- Sırlar yalnızca `.env`'den; model dosyaları imaja gömülmez
- Oturumlar bellek içi (süre/sayı sınırı); çok sunucu için Redis sonraki adım

### 12. Güvenlik ve akademi kriterleri
- `.env` dışında sır yok; SQL parametreli; sunucu ve DB yalnızca 127.0.0.1
- Arayüz `textContent` kullanır, dış istek yok; `pip-audit`: proje bağımlılıklarında bulgu yok
- SOLID: asistan ve getirici protokollere bağlı; docstring 363/363; TDD, 1.048 test
- Groq: girdi ve çıktılar eğitimde kullanılmaz (sözleşme 4.2)

### 13. Sınırlamalar ve gelecek
- Veride porsiyon, süre ve diyet etiketi yok
- Groq ücretsiz plan: dakikada ~2 LLM turu, günde ~50 tur; aşılınca LLM'siz moda düşer
- Gerçek kullanıcı verisiyle ölçülmedi; kategori başına 3–5 soru (gürültülü)
- Groq ücretsiz kota sınırı; model "preview"

## Canlı demo senaryosu (LLM'li mod, 6 adım)

Ahmet 2 sorusu kullanılmadı. Adımlar 2026-12-16'da LLM'li modda tek tek denendi ve beklenen davranışı verdi.
Web arayüzünde prova (2026-12-16): LLM'li modda 1. ve 2. adım LLM ile yanıtlandı; 3. adımdan sonra Groq'un dakikalık
token sınırı yüzünden LLM'siz moda düştü, ardından günlük istek sınırı (100) doldu. LLM'siz akışın tamamı çalıştı
(ekran görüntüleri `reports/ui/demo_llmsiz_1..6.png`).
İkinci LLM'li prova (2026-12-21, sorular arası 35 sn): 6 adımın hepsi LLM ile yanıtlandı (`reports/ui/demo_llm_1..6.png`; görüntüler
23 Aralık'taki yeni tasarımdan önceye ait).
6. adımda görülen kusur (metin doğru, altında ilgisiz tarif kartları) düzeltildi: tarif dışı soruda arama yapılmıyor,
kart gösterilmiyor (2026-12-21, LLM ile canlı doğrulandı).

1. **"Elimde kıyma, patlıcan ve domates var"** → Fırında Kıymalı Karnıyarık, musakkalar; her tarifte eksik
   malzemeler (sarımsak, soğan, yeşil biber) ve kaynak kimlikleri.
2. **"Bunu fırında yapabilir miyim?"** → takip sorusu, aktif tarife bağlanır: "180 derecede ~15 dakika" bilgisi
   tariften atıfla verilir.
3. **"Kaç kişilik?"** → veride porsiyon yok notu (sayı uydurulmaz).
4. **"İçinde soğan olmayan bir çorba önerir misin?"** → soğansız çorbalar (Salçalı Çorba, Sebze Çorbası…); hariç tutma.
5. **"Sushi tarifi verir misin?"** → "veri setimde bulamadım, uydurma tarif vermem" (ret).
6. **"Yarın hava nasıl olacak?"** → tarif uydurulmaz; netleştirme yanıtı (kapsam dışı).

Yedek adım (gerekirse): **"Karnıyarık tarifi verir misin?"** → tarifin malzemeleri ve yapılışı, kaynak `karniyarik-e5a406a4`.

Notlar:
- **Sorular arasında ~30 sn bekleyin** (dakikada 8K token; bir tur ~4K). Demo günü başka LLM ölçümü yapmayın (günde 100
  istek, tur başına 2). Gerekirse `.env`'de `API_LLM_MAX_WAIT_S=45` ile LLM beklenir (yanıt gecikir ama düşmez).
- Sıra atıflı takip ("İkincisinin malzemeleri neler?") düzeltildi (81c5b41), birim testleri geçiyor; LLM ile canlı
  denenmedi (kota).
- Groq kotası dolarsa arayüz LLM'siz moda düşer. Aynı sorular yanıt verir, ama metin kodla üretilmiş kaynak listesi olur.
