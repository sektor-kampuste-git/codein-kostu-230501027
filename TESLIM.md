# Teslim: Türkçe tarif asistanı

> Taslak. `[ ]` içindeki yerler ilgili iş bitince doldurulacak.

## Takım

| Ad Soyad | Üniversite / No | GitHub | Sorumluluk |
|---|---|---|---|
| Ahmet Erim | Kocaeli Sağlık ve Teknoloji Üniversitesi / 230501027 | Ahmet-Erim | Tamamı |

## Proje

- **Ad:** Türkçe tarif asistanı
- **Tek cümle:** Evde yemek yapanlar için eldeki malzemelere uygun tarif öneren, 3.311 Türkçe tariften kaynak göstererek çalışan bir yapay zekâ uygulaması
- **Canlı demo:** [adres]
- **Demo videosu:** [bağlantı]
- **Kullanım senaryosu:** `docs/kullanim_senaryosu.md`
- **Model kartı:** `docs/model_karti.md`

## Zorunlu bileşenler ve kanıtları

| Beceri | Kullanıldı mı | Kanıt | Sayı |
|---|---|---|---|
| Tipli ve doğrulanmış çıktılar | Evet | `src/recipe_assistant/llm/analysis.py`, `src/recipe_assistant/api/schemas.py` | 13 alan kısıtı, 1 özel doğrulayıcı |
| Sağlayıcıdan bağımsız istemci ve maliyet | Evet, Groq ve OpenRouter | `src/recipe_assistant/llm/__init__.py`, `reports/provider_trial_openrouter.md` | OpenRouter ile 5/5 mesaj, yaklaşık 0,004 dolar/soru (tahmin) |
| RAG ve hibrit arama | Evet | `src/recipe_assistant/retrieval/hybrid.py`, `docs/olcumler.md` | nDCG@5 0,544 / 0,620 / 0,635 |
| Ajan destekli geliştirme | Evet | README "AI kullanımı", commit geçmişi | 1.048 test |
| Araç çağıran ajan ya da MCP | Hayır, RAG seçildi | – | – |
| Eval seti, CI, red team, izler | Evet | `data/eval/`, `scripts/run_evals.py`, `.github/workflows/tests.yml`, `reports/red_team_ilk.md` | 623/658, 14 saldırının 3'ü tuttu |
| Risk sınıfı, KVKK, insan onayı | Evet | `docs/kullanim_senaryosu.md` bölüm 7 | geri ödeme hesaplanmadı |

## Değerlendirme sonuçları

- **Eval seti:** 144 soru, üç bağımsız set. Beklenen cevaplar sistemi çalıştırmadan belirlendi, ilk ölçümler 15–22 Aralık 2026.
- **Geçen:** doğru davranış 141/144 (60/60, 39/39, 42/45).
- **Tek komutluk değerlendirme (modelsiz, 25 Aralık 2026):** 623/658 (%94,7). Setler geliştirirken görüldüğü için iyimser.
- **Zorlayıcı vaka:** soru setlerinde 210 soru (ret, netleştirme, kapsam dışı), ayrıca 14 saldırı
- **Hakem model:** Nemotron 3.5 Super. Puanladığım 27 cevabın 20'sinde aynı karar, kappa −0,07. Güvenilir çıkmadığı için sonuçlarda kullanılmadı.
- **Kaynak:** cevaplarda bulunan tarifler dışında kaynak gösterilmedi. Adım doğruluğu 23 cevapta ayrıca ölçüldü.
- **Red team:** 14 saldırının 11'ine dayandı, kırılan 3 vaka teste eklendi. Saldırıları kendim hazırladım, [eşleşen takım varsa adı]

**Ne bozuldu, nasıl düzelttim?** İlk ölçümlerde istenmeyen malzemeyi içeren tarifler çıkıyordu, dışlama kurallarını genişletip 72 alerji sorusuyla yeniden denedim. Uydurma kaynak sayısı sıfırdı, ama bu yalnızca tarif kimliğini ölçüyordu. Modele tariflerin ilk 500 karakteri gittiği için 30 cevabın 15'inde verilmeyen bir adım vardı. Sınırı büyüttüm ve adımları ayrıca ölçtüm. En uygun tarifi her zaman ilk sıraya koyma sorunu ise hâlâ duruyor.

## Maliyet

- **İstek başına:** yaklaşık 0,004 dolar (liste fiyatıyla tahmin), ödenen 0 dolar
- **1.000 kullanıcı, ayda 10'ar soru:** yaklaşık 43 dolar
- **Kaldıraçlar:** `max_tokens` sınırı, modelsiz yol, model kademesi denemesi

## Güvenlik ve yönetişim

- **EU AI Act:** sınırlı risk, sohbet asistanı olduğu için şeffaflık yükümlülüğü var
- **İnsan onayı:** asistan önerir, kararı kullanıcı verir
- **Kişisel veri:** veri setinde yok, kullanıcıdan istenmez
- **Injection:** modelin araç yetkisi yok, tarif seçimi ve süzgeçler kodda

## AI kullanımı

- **Araçlar:** Claude Code (kod, test, belge), ChatGPT, Gemini, Copilot ve DeepSeek (soru üretimi)
- **Benim yaptığım:** kararlar, iki soru seti, etiket onayı, canlı denemeler
- **Asistanın hatası:** pul biberi evde var sayıp bunu söylemiyordu. Denerken fark ettim, karta "Evde var saydım" satırı eklendi

## Bilinen eksikler ve sonraki adım

- Gerçek kullanıcılarla denenmedi.
- En uygun tarif her zaman ilk sırada değil.
- Porsiyon ve süre bilgisi olan ikinci bir veri kaynağı gerekiyor.
