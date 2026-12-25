<!-- eval_exclusions.py (LLMsiz); kirli: bugünkü kod -->

Sözlüğe göre: sonuç tarifinin eşlenmiş kanoniklerinde dışlanan malzeme. Ham metne göre: ham malzeme satırı ya da tarif adında dışlanan sözcük (sözlükten bağımsız; yanlış alarm öbekleri elenir).

| set | sözlüğe göre: ihlalli sonuç / sonuç | soru | ham metne göre: ihlalli sonuç | soru |
|---|---|---|---|---|
| kullanici1 | 0/41 | 0/7 | 0/41 | 0/7 |
| kullanici2 | 0/36 | 0/5 | 0/36 | 0/5 |
| pool_dev | 0/80 | 0/11 | 0/80 | 0/11 |
| pool_test | 0/136 | 0/17 | 1/136 | 1/17 |
| pool_deepseek | 0/37 | 0/5 | 0/37 | 0/5 |
| v2 | 0/71 | 0/8 | 0/71 | 0/8 |
| v3 | 0/80 | 0/8 | 0/80 | 0/8 |

Sözlüğe göre ihlaller:

| set | soru | mesaj | tarif | malzeme | neden |
|---|---|---|---|---|---|

Yalnızca ham metne göre görülenler (iki denetimin farkı):

| set | soru | tarif | satır / ad | sözcük |
|---|---|---|---|---|
| pool_test | gp30 | misir-unlu-kabakli-kek-6b474934 | Mısır Unlu Kabaklı Kek | kek |
