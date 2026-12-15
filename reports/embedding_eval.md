# Embedding modeli kıyası (yalnız-embedding getirme)

Üretim: `scripts/eval_embeddings.py`. Set: `queries_v1.jsonl` `answer` soruları; tohum 42 ile katmanlı bölme (ayar 59 / test 61 soru, `answer` olanlar ölçülür). Cihaz: NVIDIA GeForce RTX 5060 Laptop GPU. Temsiller: `title` = başlık + kategoriler, `ingredients` = kanonik malzemeler (staple dahil, gereç hariç), `steps` = yapılış (512 token'a kırpılır), `max` = 3 temsilin en yüksek cosine'i. R@k kırpılmış recall (bkz. retrieval_eval.md). Sorgu metni ayrıştırılmadan, ham soru olarak kodlanır; filtre uygulanmaz.

**Seçim: `BAAI/bge-m3`** — ayar bölümünde max-temsil MRR@10 en yüksek olan (aşağıdaki tablolar test bölümü).

## Model özeti (test, max temsil)

| model | boyut | R@5 | R@10 | MRR@10 | ayar MRR@10 | indeksleme (s) | kodlanan metin | VRAM tepe | sorgu p50 / p95 |
|---|---|---|---|---|---|---|---|---|---|
| BAAI/bge-m3 | 1024 | 0.790 | 0.782 | 0.884 | 0.812 | 157 | 9872 | 2.88 GB | 160 / 186 ms |
| intfloat/multilingual-e5-large | 1024 | 0.702 | 0.681 | 0.764 | 0.770 | 155 | 9872 | 2.85 GB | 93 / 96 ms |
| intfloat/multilingual-e5-base | 768 | 0.655 | 0.657 | 0.693 | 0.719 | 52 | 9872 | 2.09 GB | 77 / 79 ms |

İndeksleme süresi: o çalıştırmada kodlanan metinler + yükleme + HNSW indeksi (önceden yüklenmiş temsiller atlanır; 'kodlanan metin' 0 ise süre ölçülmemiştir). Sorgu gecikmesi: sorgu kodlama + 3 temsilde pgvector araması.

## Temsil bazında (test)

| model | temsil | R@5 | R@10 | MRR@10 |
|---|---|---|---|---|
| BAAI/bge-m3 | title | 0.464 | 0.555 | 0.513 |
| BAAI/bge-m3 | ingredients | 0.484 | 0.475 | 0.566 |
| BAAI/bge-m3 | steps | 0.649 | 0.691 | 0.669 |
| BAAI/bge-m3 | max | 0.790 | 0.782 | 0.884 |
| intfloat/multilingual-e5-large | title | 0.456 | 0.514 | 0.582 |
| intfloat/multilingual-e5-large | ingredients | 0.477 | 0.456 | 0.526 |
| intfloat/multilingual-e5-large | steps | 0.623 | 0.675 | 0.579 |
| intfloat/multilingual-e5-large | max | 0.702 | 0.681 | 0.764 |
| intfloat/multilingual-e5-base | title | 0.392 | 0.438 | 0.503 |
| intfloat/multilingual-e5-base | ingredients | 0.410 | 0.393 | 0.484 |
| intfloat/multilingual-e5-base | steps | 0.604 | 0.589 | 0.588 |
| intfloat/multilingual-e5-base | max | 0.655 | 0.657 | 0.693 |

## Senaryo bazında (test, max temsil) — R@10 / MRR@10

| model | S1 | S2 | S3 | S4 | S7 | S8 |
|---|---|---|---|---|---|---|
| BAAI/bge-m3 | 0.84 / 0.84 | 0.58 / 0.93 | 0.64 / 0.78 | 0.90 / 1.00 | 1.00 / 1.00 | 0.92 / 0.86 |
| intfloat/multilingual-e5-large | 0.75 / 0.54 | 0.51 / 0.88 | 0.62 / 0.80 | 0.64 / 0.90 | 0.68 / 0.55 | 0.87 / 0.82 |
| intfloat/multilingual-e5-base | 0.62 / 0.46 | 0.57 / 0.92 | 0.54 / 0.49 | 0.78 / 0.85 | 0.62 / 0.44 | 0.85 / 0.90 |

## En iyi skor dağılımı (max temsil, min / medyan / maks) — eşik için

| model | bölüm | answer | S5 belirsiz | S6 veride yok |
|---|---|---|---|---|
| BAAI/bge-m3 | tune | 0.536 / 0.742 / 0.897 | 0.515 / 0.601 / 0.653 | 0.475 / 0.580 / 0.685 |
| BAAI/bge-m3 | test | 0.550 / 0.706 / 0.871 | 0.602 / 0.642 / 0.725 | 0.562 / 0.590 / 0.698 |
| intfloat/multilingual-e5-large | tune | 0.818 / 0.888 / 0.915 | 0.831 / 0.842 / 0.867 | 0.845 / 0.858 / 0.872 |
| intfloat/multilingual-e5-large | test | 0.837 / 0.885 / 0.918 | 0.840 / 0.867 / 0.871 | 0.834 / 0.843 / 0.874 |
| intfloat/multilingual-e5-base | tune | 0.834 / 0.878 / 0.909 | 0.822 / 0.833 / 0.857 | 0.833 / 0.850 / 0.875 |
| intfloat/multilingual-e5-base | test | 0.824 / 0.879 / 0.907 | 0.833 / 0.856 / 0.873 | 0.831 / 0.836 / 0.869 |

Yorum için bkz. `reports/retrieval_eval.md` (eşik yalnız-embedding skoruyla değil, hibrit skorla ayar bölümünde seçilir).
