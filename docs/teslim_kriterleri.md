# Teslim kriterleri (akademi)

Kaynak: akademinin teslim notu (2026-12-07). Okul reposu `codein-kostu-230501027` yalnızca gerekli kod + README'leri içerir; testler, değerlendirme setleri ve raporlar yerel repoda kalır.

| Kriter | Durum (Faz 1 sonu) | Yapılacak |
|---|---|---|
| Uygun klasör yapısı | `src/recipe_assistant/{ingest,db}`, `db/migrations`, `data/{dictionary,eval}`, `scripts`, `tests`, `reports` | Okul reposu için dışa aktarma listesi |
| Uygun AI kullanımı | Faz 1'de LLM yok (kural tabanlı ayrıştırma, elle etiketli altın küme) | Faz 2+: ücretsiz/yerel model, kaynak atıflı yanıt, uydurmama (S6/S8 testleri) |
| Ölçeklenebilirlik | Tek transaction'lı idempotent yükleme, indeksler, COPY ile toplu yazma | Retrieval için pgvector indeksleri (Faz 2) |
| Güvenlik | Şifre `.env`'de (git dışı), port yalnızca 127.0.0.1, parametreli SQL | Bağımlılık taraması; okul reposuna `.env` girmemesi |
| SOLID | Modüller tek sorumluluklu (ayrıştırma / eşleme / yükleme ayrı); ayarlar tek modülde (`config.py`) | DB erişimini arayüz arkasına alma (Faz 2 retrieval katmanında) |
| Doğru repo yönetimi | `.gitignore` hazır; yerel git henüz kurulmadı (Ahmet onayı bekleniyor) | Yerel git + anlamlı commit mesajları; okul reposu için dışa aktarma listesi |
| Docstring ve env yönetimi | ✓ `src/` ve `scripts/` altında tüm modül/sınıf/genel fonksiyonlarda Türkçe docstring ve tip ipucu. ✓ `.env` yalnızca `config.py`'de okunuyor; yollar ve DB adresi kodda sabit değil; şifrenin varsayılanı yok ve `repr`'de görünmüyor | Yeni kodda aynı kurala uyulması |
| README içeriği | Kurulum, hat, veritabanı, değerlendirme komutları, lisans | Mimari diyagram, Faz 2 kullanım örnekleri |
