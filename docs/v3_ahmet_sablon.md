# Kendi sorularını eklemek (v3 şablonu)

`data/eval/queries_v3_ahmet_template.jsonl` dosyasındaki iki örnek satırı kopyalayıp kendi sorularını yaz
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

Bu sorular benim yazdığım v3'ten bağımsız olduğu için en değerli ölçüm olur. Dosyayı ayrı bir adla
(`queries_ahmet.jsonl`) kaydedersen ben kabul listelerini doldurup aynı betikle tek seferde ölçerim.
