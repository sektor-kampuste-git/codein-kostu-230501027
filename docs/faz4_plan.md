# Faz 4 planı (taslak) — web arayüzü / API

Durum: **taslak, kod yazılmadı.** Karar Ahmet'in. Amaç: CLI'deki asistanı (`RecipeAssistant`) tarayıcıdan kullanılabilir
yapmak; mevcut katmanlar (analiz → hibrit getirme → kaynağa dayalı yanıt) değişmeden yeniden kullanılır.

## Seçenekler

| seçenek | artı | eksi |
|---|---|---|
| **A. FastAPI (JSON API) + tek sayfa statik HTML/JS sohbet** | API ve arayüz ayrık (SOLID); `TestClient` ile sahte LLM'li uçtan uca test; ileride mobil/başka istemci aynı API'yi kullanır; az bağımlılık (`fastapi`, `uvicorn`) | arayüzü elle yazmak gerekir (küçük: bir HTML + ~100 satır JS) |
| B. Streamlit / Gradio | en hızlı arayüz, yalnızca Python | ağır bağımlılık ağacı; oturum/durum ve yeniden çalıştırma modeli asistan durumuyla zor uyuşur; API yok; görünüm üzerinde az kontrol |
| C. Flask + Jinja şablonları | basit, yaygın | senkron; API ile arayüz iç içe; doğrulama/şema için ek iş |

**Öneri: A.** Gerekçe: akademi kriterlerindeki SOLID ve test edilebilirlik; mevcut Pydantic kullanımıyla istek/yanıt
şemaları doğal; bağımlılık sayısı küçük; arayüz yalnızca API'nin bir istemcisi olur.

## Tasarım (A)

- Uç noktalar: `POST /api/chat` (`session_id`, `message` → yanıt metni, kaynak tarifler `[{id, başlık, eksikler}]`,
  yanıt türü `answer|not_found|clarify|fallback`), `POST /api/session` (yeni oturum), `GET /api/health`
  (DB, embedding modeli, LLM yapılandırması; anahtar göstermeden).
- Başlangıçta bir kez: veritabanı, bge-m3 (GPU, ~2,9 GB VRAM), sözlük, hibrit getirici, LLM istemcisi
  (`lifespan`). İstek başına yükleme yok.
- Oturum durumu: `ConversationState` sunucu belleğinde `session_id → durum` (TTL, ör. 30 dk; en fazla N oturum).
  shortcut: bellek içi; çok süreçli dağıtımda Redis/DB'ye taşınmalı.
- Eşzamanlılık: psycopg bağlantısı iş parçacığı güvenli değil → tek işçi + kilit (ilk sürüm) ya da `psycopg_pool`
  (yeni bağımlılık; gerekirse). Groq dakikalık sınırı tüm kullanıcılar için ortak: istemci tarafı sınırlayıcı zaten var;
  kuyruk dolarsa kullanıcıya "yoğunluk" yanıtı.
- Arayüz: tek `index.html` — mesaj listesi, kaynak tarif kartları (başlık + eksik malzeme), "LLM'siz mod" anahtarı,
  bekleme göstergesi. Tarif kimlikleri tıklanınca tarif kartı (başlık, malzemeler, yapılış) `GET /api/recipes/{id}`.

## Güvenlik

- API anahtarı yalnızca sunucuda (`config.py`); tarayıcıya hiçbir zaman gitmez.
- Girdi doğrulama: mesaj uzunluğu sınırı (ör. 500 karakter), Pydantic şeması; yanıt metni arayüzde `textContent` ile
  basılır (HTML enjeksiyonu yok).
- Sunucu yalnızca `127.0.0.1`'de dinler (yerel demo); CORS kapalı/yalnızca aynı köken.
- Oturum başına basit hız sınırı (Groq kotasını tek kullanıcının tüketmesini önlemek için).

## Adımlar ve kabul ölçütleri

1. API şemaları + `/api/chat` (sahte LLM ile `TestClient` testleri: yanıt türleri, atıf denetimi, takip sorusu durumu).
2. Oturum yönetimi (TTL, sınır) + testler.
3. `index.html` sohbet sayfası; elle deneme senaryoları: v3 örnek sohbetleri (yazım hatası, takip, veride yok).
4. `/api/health` ve README "Web arayüzü" bölümü.
5. Ölçüm: tarayıcıdan değil, aynı `RecipeAssistant` üzerinden; Ahmet'in bağımsız soru seti hazırsa tek seferlik ölçüm
   (`scripts/eval_llm.py` yeni bir `--set` seçeneğiyle).

Kabul: CLI ile aynı yanıtlar (aynı oturum akışı), anahtar istemciye sızmıyor, LLM kapalıyken (`--no-llm` eşdeğeri) çalışıyor,
tüm yeni kod docstring + tip ipuçlu, testler ağsız.

## Açık sorular (Ahmet)

- Yalnızca yerel demo mu, yoksa bir sunucuda yayın mı? (Yayın: kimlik doğrulama, HTTPS, kalıcı oturum deposu gerekir.)
- Arayüz dili yalnızca Türkçe mi?
- Okul reposuna web arayüzü de girecek mi?
