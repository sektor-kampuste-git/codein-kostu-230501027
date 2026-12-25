# Değerlendirme havuzu (pool_v1): birleştirme ve bölme

Durum: donduruldu, 2026-12-21. Betik: `scripts/build_pool.py` (birim testi `tests/test_build_pool.py`).

## Kaynaklar

| kaynak | dosya | soru | kimlik | SHA-256 |
|---|---|---|---|---|
| Gemini | `data/eval/pool_raw/gemini.txt` | 40 | gm01–gm40 | `e0cd141b…c2d9` |
| Microsoft Copilot | `data/eval/pool_raw/copilot.txt` | 40 | cp01–cp40 | `20586705…8b63` |
| ChatGPT | `data/eval/pool_raw/chatgpt.txt` | 40 | gp01–gp40 | `cc403c03…5b8e` |

Sorular yapay zekâ araçlarına yazdırıldı. Metin değiştirilmedi. Tek istisna Copilot'taki
aktarım bozulmasıdır ("İstanbul&#39;da" → "İstanbul'da"). Çok turlu sorular " → " işaretinden turlara ayrıldı.

## Yöntem

1. Üç ham dosya SHA-256'larıyla doğrulanır, sırayla (gemini, copilot, chatgpt) `pool_v1.jsonl`'de birleştirilir.
2. **Tohum:** `pool_v1.jsonl`'in SHA-256'sının ilk 8 hex karakteri tamsayıya çevrilir. Tohum, sonuçlara bakılmadan
   bu kuralla sabitlendi: `77d1a942` → **2010229058**.
3. **Katmanlı bölme:** her kaynağın 40 sorusu bu tohumla (`random.Random`) karıştırılır; ilk 20'si geliştirme,
   kalan 20'si test yarısına gider. Toplam 60 / 60.

| dosya | kayıt | SHA-256 |
|---|---|---|
| `data/eval/pool_v1.jsonl` | 120 | `77d1a94287f0242eb9e5752c6afb5b946c8624d6fcee4c91bcb15bf74a82c0f7` |
| `data/eval/pool_dev.jsonl` | 60 | `a7ddb5411ffdf8623ee1da7a3066d5c9fc1bc5b30cc76d458c1e8c45b8eac01a` |
| `data/eval/pool_test.jsonl` | 60 | `4b3d5c1b63ea27208add369a27a1983ebdb900d2191090c24afd95d1646cfa40` |

## Kurallar

- **Geliştirme yarısı (`pool_dev.jsonl`):** etiketlenir, etiketleri proje sahibi onaylar; hatalarına bakılarak düzeltme yapılabilir.
  Bu yarıdaki sonuçlar düzeltmelerden sonra **kirli** sayılır.
- **Test yarısı (`pool_test.jsonl`) KİLİTLİ:** okunmaz, etiketlenmez, sistemle çalıştırılmaz. Sonda etiketleri
  bağımsız olarak hazırlandıktan sonra **bir kez** ölçülür. Projenin son bağımsız sonucu budur.
- Not: soruları dosyaya kaydeden yapay zekâ asistanı ham metinleri kayıt sırasında gördü. Bölme sonrası, ölçüme
  kadar test yarısına hiçbir işlem yapılmadı. Bölme betiği test içeriğini yazdırmaz.
