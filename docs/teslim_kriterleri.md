# Teslim kriterleri (akademi)

Kaynak: akademinin teslim notu (2026-12-07). Durum: 2026-12-24. Ayrıntılı öz-denetim: `docs/akademi_denetim.md`.
Okul reposu `codein-kostu-230501027` kodu, belgeleri ve ölçüm raporlarını içerir; testler, değerlendirme setleri ve veri
geliştirme deposunda kalır (`docs/okul_repo_listesi.md`).

| kriter | durum | kalan |
|---|---|---|
| Klasör yapısı | `src/recipe_assistant/{ingest,db,embedding,retrieval,llm,api}`, `db/migrations`, `data/dictionary`, `scripts`, `reports`, `docs` | — |
| Yapay zekâ kullanımı | LLM yalnızca soruyu normalize eder ve yanıtı yazar; tarif seçimi, eksikler, kaynak ve ret kodda. LLM'siz de çalışır | anlatılan adımların doğruluğu yalnızca küçük örneklemde ölçüldü |
| Ölçeklenebilirlik | bağlantı havuzu, pgvector HNSW ve tam metin indeksleri, idempotent yükleme, süre/sayı sınırlı oturumlar | birden çok sunucu için paylaşılan oturum deposu (Redis) |
| Güvenlik | sırlar yalnızca `.env`'de, SQL parametreli, portlar yalnızca 127.0.0.1, gönderilecek dosyalarda gizli bilgi taraması temiz; bağımlılık taraması: proje bağımlılıklarında bulgu yok | — |
| SOLID | asistan ve getirici yalnızca protokollere bağlı, kompozisyon kökleri ayrı | hibrit güven sinyalleri tek sınıfta |
| Repo yönetimi | yerel git, tek konulu ve açıklamalı commit'ler; okul reposuna yalnızca Ahmet'in açık onayıyla kopya | — |
| Docstring ve env yönetimi | docstring 363/363; `.env` yalnızca `config.py`'de okunur, `.env.example` bütün değişkenleri açıklar | — |
| README | mimari, kurulum (yerel ve Docker), ortam değişkenleri, kullanım, yapay zekâ kullanımı, ölçümler, sınırlamalar, lisans | — |
