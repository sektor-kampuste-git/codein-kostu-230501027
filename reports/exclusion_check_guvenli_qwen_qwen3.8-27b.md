<!-- eval_exclusions.py --llm qwen/qwen3.8-27b; kirli: bugünkü kod -->

Sözlüğe göre: sonuç tarifinin eşlenmiş kanoniklerinde dışlanan malzeme. Ham metne göre: ham malzeme satırı ya da tarif adında dışlanan sözcük (sözlükten bağımsız; yanlış alarm öbekleri elenir).

| set | sözlüğe göre: ihlalli sonuç / sonuç | soru | ham metne göre: ihlalli sonuç | soru |
|---|---|---|---|---|
| pool_test | 0/90 | 0/10 | 1/90 | 1/10 |

Sözlüğe göre ihlaller:

| set | soru | mesaj | tarif | malzeme | neden |
|---|---|---|---|---|---|

Yalnızca ham metne göre görülenler (iki denetimin farkı):

| set | soru | tarif | satır / ad | sözcük |
|---|---|---|---|---|
| pool_test | gm10 | kasar-peynirli-misir-ekmegi-d3a8ec32 | Kaşar Peynirli Mısır Ekmeği | ekmegi |
