<!-- eval_exclusions.py --llm qwen/qwen3.8-27b; kirli: bugünkü kod -->

Sözlüğe göre: sonuç tarifinin eşlenmiş kanoniklerinde dışlanan malzeme. Ham metne göre: ham malzeme satırı ya da tarif adında dışlanan sözcük (sözlükten bağımsız; yanlış alarm öbekleri elenir).

| set | sözlüğe göre: ihlalli sonuç / sonuç | soru | ham metne göre: ihlalli sonuç | soru |
|---|---|---|---|---|
| pool_test | 0/10 | 0/1 | 1/10 | 1/1 |

Sözlüğe göre ihlaller:

| set | soru | mesaj | tarif | malzeme | neden |
|---|---|---|---|---|---|

Yalnızca ham metne göre görülenler (iki denetimin farkı):

| set | soru | tarif | satır / ad | sözcük |
|---|---|---|---|---|
| pool_test | gp04 | et-marinesi-terbiyesi-14c8e81e | 3 dilim et (isteğe göre kuşbaşı et olabilir) | et |
