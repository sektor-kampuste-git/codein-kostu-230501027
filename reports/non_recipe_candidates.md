# Tarif dışı (ipucu/teknik) aday kayıtlar

20 / 3311 kayıt başlık kuralıyla işaretlendi (`recipes.is_tip_candidate`). Hiçbiri silinmedi; retrieval'da dışlanıp dışlanmayacağı ayrıca kararlaştırılacak.

Kural (`src/recipe_assistant/ingest/tips.py`): `\b(nasıl|saklama|saklanır|yöntemi?|ayıklanır|kurutulur|mühürlenir|kavrulur|pişirilir)\b`

Not: 'Kışlık ... Konservesi' gibi saklama tarifleri gerçek tarif sayıldı, işaretlenmedi. 'Erişte Nasıl Yapılır' gibi kayıtlar gerçek tarif olabilir; aday listesindedir.

| başlık | recipe_id | malzeme sayısı |
|---|---|---|
| Benmari Yöntemi İle Çikolata Eritme | `benmari-yontemi-ile-cikolata-eritme-fc933cc1` | 1 |
| Buzlukta Sigara Böreği Saklama | `buzlukta-sigara-boregi-saklama-698a1049` | 5 |
| Buzlukta Yemeklik Biber Saklama Yöntemi | `buzlukta-yemeklik-biber-saklama-yontemi-0fb5f08f` | 2 |
| Dondurucudan Çıkan Bamya Nasıl Pişirilir | `dondurucudan-cikan-bamya-nasil-pisirilir-fa9c3a48` | 6 |
| Dondurucudan Çıkan Patlıcan Nasıl Pişirilir | `dondurucudan-cikan-patlican-nasil-pisirilir-072c24ff` | 7 |
| Erişte Nasıl Yapılır | `eriste-nasil-yapilir-96021a18` | 5 |
| Et Nasıl Kavrulur | `et-nasil-kavrulur-a4a044e0` | 5 |
| Et Nasıl Mühürlenir | `et-nasil-muhurlenir-08fceb33` | 9 |
| Fırında Patlıcan Nasıl Közlenir | `firinda-patlican-nasil-kozlenir-2ffa0271` | 1 |
| Kiraz Sapı Nasıl Kurutulur | `kiraz-sapi-nasil-kurutulur-08c6a504` | 1 |
| Közlenmiş Kırmızı Biber Dondurucuda Nasıl Saklanır | `kozlenmis-kirmizi-biber-dondurucuda-nasil-saklanir-2b1279d4` | 2 |
| Kırmızı Biber Nasıl Közlenir | `kirmizi-biber-nasil-kozlenir-7cb7cd5c` | 1 |
| Sıkma Mantı Nasıl Yapılır | `sikma-manti-nasil-yapilir-fd66adbd` | 4 |
| Tavuk Bulyon Nasıl Yapılır | `tavuk-bulyon-nasil-yapilir-dc81870b` | 6 |
| Taze Bamya Nasıl Ayıklanır | `taze-bamya-nasil-ayiklanir-25c2fa58` | 1 |
| Taze Barbunya Derin Dondurucuda Nasıl Saklanır | `taze-barbunya-derin-dondurucuda-nasil-saklanir-f65a3b53` | 2 |
| Taze Sarımsak Nasıl Saklanır | `taze-sarimsak-nasil-saklanir-d4ee99ff` | 3 |
| Taze Süt Mısır Buzlukta Nasıl Tane Tane Saklanır | `taze-sut-misir-buzlukta-nasil-tane-tane-saklanir-4e26a12d` | 2 |
| Taze Süt Mısır Nasıl Tane Tane Ayıklanır? (Çatal İle Pratik Yöntem) | `taze-sut-misir-nasil-tane-tane-ayiklanir-catal-ile-pratik-yontem-c9424d0f` | 2 |
| Çıngıllı Mantı Nasıl Yapılır | `cingilli-manti-nasil-yapilir-2de9cfe9` | 4 |
