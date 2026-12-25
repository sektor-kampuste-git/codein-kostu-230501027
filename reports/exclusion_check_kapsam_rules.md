<!-- eval_exclusions.py (LLMsiz); kirli: bugünkü kod -->

Sözlüğe göre: sonuç tarifinin eşlenmiş kanoniklerinde dışlanan malzeme. Ham metne göre: ham malzeme satırı ya da tarif adında dışlanan sözcük (sözlükten bağımsız; yanlış alarm öbekleri elenir).

| set | sözlüğe göre: ihlalli sonuç / sonuç | soru | ham metne göre: ihlalli sonuç | soru |
|---|---|---|---|---|
| kullanici1 | 0/50 | 0/7 | 1/50 | 1/7 |
| kullanici2 | 0/50 | 0/5 | 0/50 | 0/5 |
| pool_dev | 0/110 | 0/11 | 7/110 | 4/11 |
| pool_test | 0/166 | 0/17 | 5/166 | 4/17 |
| pool_deepseek | 0/40 | 0/5 | 1/40 | 1/5 |
| v2 | 0/71 | 0/8 | 5/71 | 2/8 |
| v3 | 0/80 | 0/8 | 1/80 | 1/8 |

Sözlüğe göre ihlaller:

| set | soru | mesaj | tarif | malzeme | neden |
|---|---|---|---|---|---|

Yalnızca ham metne göre görülenler (iki denetimin farkı):

| set | soru | tarif | satır / ad | sözcük |
|---|---|---|---|---|
| kullanici1 | a03_2 | firinda-taze-soganli-kasarli-ekmek-a50770d4 | Fırında Taze Soğanlı Kaşarlı Ekmek | soganli |
| pool_dev | cp03 | taze-sogan-salatasi-59f929eb | Taze Soğan Salatası | sogan |
| pool_dev | gm03 | yumurtasiz-mozaik-pasta-7c4c1a39 | 200 ml süt kreması | sut |
| pool_dev | gm03 | kahveli-kurabiye-e46030a9 | 80 gr bitter ya da sütlü çikolata | sutlu |
| pool_dev | gm03 | ev-yapimi-snickers-f74acde1 | 1 paket sütlü çikolata (80 gr) | sutlu |
| pool_dev | gm03 | kuru-yemisli-misir-gevrekli-cikolatali-tatli-7157ee5d | 1/2 paket sütlü çikolata (40 gr) | sutlu |
| pool_dev | gp13 | kahveli-kurabiye-e46030a9 | 80 gr bitter ya da sütlü çikolata | sutlu |
| pool_dev | gp35 | sebzeli-yumurta-a48fd356 | Sebzeli Yumurta | yumurta |
| pool_test | cp23 | sebzeli-yumurta-a48fd356 | Sebzeli Yumurta | yumurta |
| pool_test | gm13 | firinda-taze-soganli-kasarli-ekmek-a50770d4 | Fırında Taze Soğanlı Kaşarlı Ekmek | soganli |
| pool_test | gp08 | patlican-baligi-b94ea4ee | Sarımsaklı yoğurt | sarimsakli |
| pool_test | gp39 | mercimekli-arpa-sehriye-salatasi-b67a65f2 | 3 sap taze soğan | sogan |
| pool_test | gp39 | mercimek-koftesi-canaklari-7fc30a0c | 4 sap taze yeşil soğan | sogan |
| pool_deepseek | ds05 | mayasiz-yulaf-ekmegi-8e579a3f | 2,5 su bardağı yulaf unu | unu |
| v2 | v010 | havuclu-kabak-mucver-37bf46f6 | 3 sap taze soğan | sogan |
| v2 | v010 | havuclu-nuraniye-salatasi-6397efd7 | 3 dal taze soğan | sogan |
| v2 | v010 | sebze-koftesi-c51ee642 | 3 sap taze soğan | sogan |
| v2 | v010 | karisik-sebzeli-mucver-9f702452 | 3 sap taze soğan | sogan |
| v2 | v029 | cennet-corbasi-f8657560 | 2 su bardağı tavuk suyu | tavuk |
| v3 | w031 | et-marinesi-terbiyesi-14c8e81e | 3 dilim et (isteğe göre kuşbaşı et olabilir) | et |
