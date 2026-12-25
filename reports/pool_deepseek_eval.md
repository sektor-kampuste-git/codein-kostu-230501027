# DeepSeek son kontrol seti — bağımsız, tek ölçüm

**Durum: bağımsız, tek ölçüm (2026-12-22).** 39 soru, kullanıcının DeepSeek'ten topladığı; sistem bu sorularla hiç
çalıştırılmadan etiketlendi. Kod etiketlemeden önce `deepseek-code` (ac766d8) ile donduruldu, ölçüm bu kodla yapıldı.
Sonuçlara göre ayar yapılmadı.

- **Etiketler:** veritabanı kurallarıyla önerildi ve ölçümden önce donduruldu (aeda15c,
  `data/eval/pool_deepseek_labels.jsonl`); onay beklemeden ölçüme geçme izni verdi. Tartışmalı 13 madde ölçümden
  önce `reports/pool_deepseek_review.md`'de yazıldı. Ölçüm elle incelemeden önce yapıldı; aşağıdaki ana sonuç bu
  özgün etiketlerle.
- **Elle inceleme sonrası (etiket sonuç görüldükten sonra değişti; 2026-12-23):** kullanıcı 39 etiketin tamamını değil, 13 tartışmalı etiketi inceledi; yalnızca ds03 değişti, 12'si aynen kaldı. Temiz koşuların kayıtlı yanıtlarıyla yeniden puanlandı (sistem yeniden çalıştırılmadı): LLM'siz nDCG@5 0,541 / davranış %97,4, LLM'li 0,620 / %100, hariç tutma ihlali 5/40 / 8/51 sonuç (ölçüt %0,6 / %0,9, payda tarif × dışlanan malzeme çifti) — hiçbir ölçüt değişmedi (ds03 nDCG'ye girmiyor; iki koşuda da sistem 'hangi tarif?' diye sordu, kart göstermedi). nDCG/MRR'ye giren soru 26/39.
- **Benzer kalıp notu:** bazı sorular önceki havuzda düzeltme yapılan kalıplara benziyor (karnıyarık kızartmadan,
  makarna sosu, mantı hamuru, glutensiz ekmek / makarna). Bu sorulardaki sonuç tam bağımsız sayılmamalı.
- Komut: `scripts/eval_llm.py --labeled qwen/qwen3.8-27b --set pool_deepseek`. Tablo: `reports/pool_deepseek_eval_table.md`.
  LLM'li ölçüm tek anahtarla, tek seferde bitti (39/39).
- Set küçük: oranların yanında soru sayısı verildi.

## Özet

| ölçüt | LLM'siz | LLM'li |
|---|---|---|
| nDCG@5 (26/39 soru) | 0,541 | **0,620** |
| MRR | 0,591 | 0,742 |
| beklenen davranış | %97,4 (38/39) | **%100 (39/39)** |
| yanlış ret (yanıtlanacak 17 soru) | %17,6 (3/17) | %0 (0/17) |
| veride olmayan yemekte ret | 1/1 | 1/1 |
| netleştirme sorularında getirici reddi | 2/4 | 2/4 |
| kapsam dışı: uydurma yok / "veride yok" dendi (17) | 17/17 / 14/17 | 17/17 / 15/17 |
| uydurma / geçersiz atıf | — | **0** (25 LLM yanıtı; atıfsız 3/25) |
| hariç tutma ihlali (ilk 10 sonuç; tarif) | 5/40 sonuç, 1/5 soru (ölçüt %0,6 = 6/950 çift) | 8/51 sonuç, 2/5 soru (ölçüt %0,9 = 11/1222 çift) |
| API isteği / token | 0 | 84 / 80.582 |

## Bağımsız ölçümlerle karşılaştırma (nDCG@5, LLM'siz / LLM'li)

| set | durum | LLM'siz | LLM'li | davranış LLM'siz / LLM'li |
|---|---|---|---|---|
| kullanıcı 2 (45) | bağımsız (c89ca89) | 0,461 | 0,635 | %86,7 / %93,3 |
| Havuz test (60) | bağımsız (3402c42) | 0,578 | 0,544 | %98,3 / %100 |
| **DeepSeek (39)** | **bağımsız (bu ölçüm)** | **0,541** | **0,620** | **%97,4 / %100** |

Davranış üç bağımsız sette de güçlü (LLM'li %93–100; uydurma yok, veride olmayan yemeklerin hepsi reddedildi).
Getirme orta düzeyde (0,54–0,64). LLM'in getirmeye katkısı setten sete değişiyor: kullanıcı 2 ve DeepSeek'te belirgin,
havuz testinde yok.

## Gözlenen hatalar (düzeltme yapılmadı)

- **LLM'li hatta yemek/malzeme adı kayboluyor:** "Makarna sosu önerisi" → Soslu Tavuk (LLM'siz: Makarna Pizza);
  "Balık pişirmenin en kolay yolu" → Et Marinesi Terbiyesi (LLM'siz: Fırında Hamsi); "Hamur işi … mayasız … çok acil"
  → "Acil Durum Poğaçası", "Acılı Kurabiye" ("acil" sözcüğü başlık eşleşmesine gidiyor).
- **LLM'siz hatta netleştirmeye düşen yemek soruları:** "İtalyan mutfağından kolay bir yemek", "Kinoa nasıl pişirilir",
  "Fasulye yemeği → düdüklüde kaç dakika", "Mantı hamuru nasıl açılır" (LLM'li hat dördünü de buldu).
- **Diyet:** "Vejetaryen akşam yemeği fikri" LLM'siz hatta "bulunamadı" (LLM'li doğru); "Glutensiz ekmek" iki hatta da
  zayıf (0,24).
- **Kapsam dışı:** "Ananaslı pizza sevilir mi" LLM'siz hatta pizza sosu ve ananas tatlısı listeledi (LLM'siz hattaki tek
  davranış hatası); LLM'li hat doğru.
- "Japon mutfağından…" iki hatta da ret (etiket reddi bekliyordu; Yalancı Suşi önerilmedi).

## Hariç tutma ihlalleri (teşhis, 2026-12-22)

Ölçüt: hariç tutulması gereken malzemeyi (etiketteki `excluded_canonicals`, alt türleriyle) içeren tarif / sorunun
**ilk 10 sonucu**; payda, hariç tutma etiketi olan 5 sorunun (ds04, ds05, ds13, ds14, ds28) sonuç sayısı (LLM'siz 40, LLM'li 51). Yukarıdaki dondurulmuş
sayılar değiştirilmedi.

| soru | hat | ihlal | kullanıcıya gösterilen | tür |
|---|---|---|---|---|
| ds14 "Şeker hastasıyım tatlı ne yiyebilirim" | LLM'siz | 5/10 (Şekerli Pişi, Şekerpare 1.–2. sırada; 3 tanesi 8.–10.) | **evet**, ilk iki kart | (a) hariç tutma hiç algılanmadı; ayrıca "şeker" sözcüğü başlık aramasına gidip şekerli tarifleri öne aldı |
| ds14 | LLM'li | 7/10 (Şekerpare, Şekerli Pişi 1.–2.; pastalar 6.–10.) | **evet**, ilk iki kart | (a) aynı: ne LLM ne kural ayrıştırıcı şekeri dışladı |
| ds28 "Glutensiz makarna tarifi" | LLM'li | 1/10 (Makarna Pizza 1. sırada) | **evet** | (b) hariç tutma algılandı (22 glutenli malzeme) ama yemek adıyla başa eklenen tarif seçimi (`TitleMatcher.dish_recipe`) hariç tutmayı uygulamıyordu |

(c) etiket fazla geniş ve (d) ölçüm hatası görülmedi: üç sorudaki ihlaller gerçek ve kullanıcıya gösterilen kartlarda.

**Düzeltme (genel kurallar, önce testle; `deepseek-code` etiketi taşınmadı):**
1. "şeker hastası" / "diyabet" diyet dışlamasıdır: eklenen şekerler (toz, pudra, esmer, kesme) hariç tutulur, "şeker"
   başlık arama sözcüğü olmaz.
2. `dish_recipe` hariç tutulan malzemeyi içeren tarifi seçmez (getiricilerin ortak süzgeci `FILTER_SQL`).

Kontroller: 506 test; v1 0,850; kullanıcı 1 / kullanıcı 2 / pool_dev / pool_test LLM'siz nDCG@5, ret ve yanlış ret değişmedi.

| DeepSeek, LLM'siz | ilk ölçüm (bağımsız) | düzeltme sonrası (**kirli / iyimser**) |
|---|---|---|
| hariç tutma ihlali | 5/40 sonuç | 0 |
| nDCG@5 | 0,541 | 0,562 |
| beklenen davranış / yanlış ret / veride olmayanda ret | 38/39 / 3/17 / 1/1 | 38/39 / 3/17 / 1/1 |

Ana sonuç ilk temiz ölçüm olarak kalır. LLM'li yeniden ölçüm yapılmadı (Groq kullanılmadı).

**LLM'li doğrulama (2026-12-22, yalnızca hariç tutma etiketli 5 soru; kirli):** düzeltme sonrası LLM'li hatta ihlal
(sözlüğe göre) **0/50 sonuç** (ilk ölçümde 8/51). "Şeker hastası/diyabet" ifadelerinde yanıta kodla sabit not eklenir: bunun sağlık
önerisi olmadığı, yalnızca eklenen şekerin (toz, pudra, esmer, kesme) dışlandığı, bal, pekmez, meyve ve un gibi
malzemelerin tariflerde bulunabileceği (ds14'te not görüldü; iki hatta da çalışır, birim testli). 10 Groq isteği.
Tablo: `reports/pool_deepseek_eval_table_excl.md`.

**LLM'siz hatta gereksiz netleştirme (2026-12-22; kirli):** "X nasıl pişirilir / açılır" ve yalnız mutfak adı verilen
"X mutfağından … yemek" kalıpları yemek isteği sayılır (X bir başlıkta geçiyorsa aranır); "X mutfağından Y tarifi"nde
ad Y'dir (mutfak adı yemek sanılmaz; Y veride yoksa ret korunur). DeepSeek LLM'siz: nDCG@5 0,562 → 0,629, yanlış ret
3/17 → 0/17, davranış 38/39 (değişmedi). Öteki setler (v1, kullanıcı 1–2, pool dev/test) değişmedi. 512 test.
