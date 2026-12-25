# Kendi sorularını eklemek (v3 şablonu)

`data/eval/queries_v3_kullanici_template.jsonl` dosyasındaki iki örnek satırı kopyalayıp kendi sorularını yaz
(her satır bir JSON). Alanlar:

- `id`: `a001`, `a002`, ... (benzersiz)
- `scenario`: S1 tüm malzemeler elde · S2 birkaç eksik · S3 yazım hatası · S4 kategori/çoklu tarif · S5 belirsiz ·
  S6 veride olmayan yemek · S7 çok turlu konuşma · S8 belirli tarif sorusu
- `messages`: kullanıcının mesajları (çok turluysa sırayla)
- `expected_behavior`: `answer` | `clarify` (soru sorulmalı) | `refuse` (veride yok denmeli)
- `expected_canonicals`: sorudaki malzemelerin doğru yazımı (sözlükteki kanonik adlar, `data/dictionary/ingredients.csv`)
- `excluded_canonicals`: "olmasın / istemiyorum / -sız" ile istenmeyen malzemeler
- `acceptable_recipe_ids`: boş bırakılabilir; kural ile veritabanından doldurulur (S1–S3 malzeme kapsamı, S4 kategori,
  S8 başlık). Doldurmak istersen tarif ID'lerini yaz.

Dosyayı `data/eval/` altına ayrı bir adla kaydet ve sistemi çalıştırmadan önce SHA-256 özetini al. Kabul listeleri
dolduktan sonra set bir kez ölçülür.
