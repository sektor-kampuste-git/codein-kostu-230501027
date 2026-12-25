# Kural + LLM sonuç birleştirme denemesi (çevrim dışı)

Betik `scripts/eval_fusion.py`. Aynı kodla alınmış LLM'siz ve LLM'li satırların sonuç listeleri ağırlıklı RRF ile birleştirildi; yanıt türü LLM'li hattan. w = LLM listesinin ağırlığı (1 = yalnız LLM, 0 = yalnız kural). Setler kirli; ayar pool_dev'de, kontrol DeepSeek'te.

## pool_dev (16 soru)

| w | nDCG@5 | MRR | yanlış ret | veride olmayanda ret | hariç tutma ihlali |
|---|---|---|---|---|---|
| 1.0 | 0.744 | 0.926 | 0.0% | 100.0% | 0.0% |
| 0.8 | 0.744 | 0.926 | 0.0% | 100.0% | 0.0% |
| 0.65 | 0.753 | 0.944 | 0.0% | 100.0% | 0.0% |
| 0.5 | 0.750 | 0.944 | 0.0% | 100.0% | 0.0% |
| 0.35 | 0.712 | 0.847 | 0.0% | 100.0% | 0.0% |
| 0.0 | 0.691 | 0.903 | 0.0% | 100.0% | 0.0% |

## pool_deepseek (39 soru)

| w | nDCG@5 | MRR | yanlış ret | veride olmayanda ret | hariç tutma ihlali |
|---|---|---|---|---|---|
| 1.0 | 0.646 | 0.742 | 0.0% | 100.0% | 0.9% |
| 0.8 | 0.645 | 0.742 | 0.0% | 100.0% | 0.9% |
| 0.65 | 0.645 | 0.742 | 0.0% | 100.0% | 0.9% |
| 0.5 | 0.662 | 0.786 | 0.0% | 100.0% | 0.8% |
| 0.35 | 0.689 | 0.788 | 0.0% | 100.0% | 0.5% |
| 0.0 | 0.628 | 0.700 | 0.0% | 100.0% | 0.5% |

## Sonuç: denendi, uygulanmadı (2026-12-22)

- pool_dev'in LLM'li ölçümü Groq günlük sınırına takıldı: **16/60 soru** (analiz çıktılarıyla kayıtlı). Ayar bu 16
  soruda yapıldı; sonuç ön bulgu niteliğinde.
- pool_dev'de en iyi ağırlık w=0,65: nDCG@5 0,744 → 0,753 (+0,009), MRR 0,926 → 0,944. Kazanç küçük ve 16 soruda;
  birkaç soruya dayanıyor, genel kazanç sayılmadı.
- Aynı ağırlık DeepSeek'te (39 soru, kayıtlı çıktılar): nDCG@5 0,646 → 0,645, MRR 0,742 → 0,742 — **kazanç yok**.
  DeepSeek'te w=0,35 daha iyi (0,689) görünse de bu ağırlık DeepSeek'e bakılarak seçilmiş olur (kontrol setinde ayar).
- Yanlış ret, veride olmayanı reddetme ve hariç tutma ihlali hiçbir ağırlıkta kötüleşmedi.
- Karar: ayar setinde seçilen ağırlık kontrol setinde kazanç vermediği için birleştirme koda eklenmedi. pool_dev'in
  60 sorusu tamamlanınca (aynı komutla kalan 44 soru) yeniden denenebilir.
