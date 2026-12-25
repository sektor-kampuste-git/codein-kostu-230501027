# Teslim: Türkçe tarif asistanı

## Takım

| Ad Soyad | Üniversite / No | GitHub | Sorumluluk |
|---|---|---|---|
| Ahmet Erim | Kocaeli Sağlık ve Teknoloji Üniversitesi / 230501027 | Ahmet-Erim | Tamamı |

## Proje

- **Ad:** Türkçe tarif asistanı
- **Tek cümle:** Evde yemek yapanlar için eldeki malzemelere uygun tarif öneren, 3.311 Türkçe tariften kaynak göstererek çalışan bir yapay zekâ uygulaması
- **Canlı demo:** https://tarif-asistani-w6lw.onrender.com
- **Demo videosu:** https://www.youtube.com/watch?v=hnqsoFsqvBo (yedek dosya: [`docs/video/tarif_asistani_demo.mp4`](docs/video/tarif_asistani_demo.mp4))
- **Kullanım senaryosu:** [`docs/kullanim_senaryosu.md`](docs/kullanim_senaryosu.md)
- **Model kartı:** [`docs/model_karti.md`](docs/model_karti.md)

## Zorunlu bileşenler ve kanıtları

| Beceri | Kullanıldı mı | Kanıt | Sayı |
|---|---|---|---|
| Tipli ve doğrulanmış çıktılar | Evet | [`src/recipe_assistant/llm/analysis.py`](src/recipe_assistant/llm/analysis.py), [`src/recipe_assistant/api/schemas.py`](src/recipe_assistant/api/schemas.py) | 4 özel doğrulayıcı, 13 alan kısıtı |
| Sağlayıcıdan bağımsız istemci ve maliyet | Evet, Groq ve OpenRouter | [`src/recipe_assistant/llm/__init__.py`](src/recipe_assistant/llm/__init__.py), [`reports/provider_trial_openrouter.md`](reports/provider_trial_openrouter.md) | OpenRouter ile 5/5 mesaj, ortalama 0,002 dolar/soru (liste fiyatıyla) |
| RAG ve hibrit arama | Evet | [`src/recipe_assistant/retrieval/hybrid.py`](src/recipe_assistant/retrieval/hybrid.py), [`docs/olcumler.md`](docs/olcumler.md) | nDCG@5 0,544 / 0,620 / 0,635 |
| Ajan destekli geliştirme | Evet | README "AI kullanımı", commit geçmişi | 1.105 test |
| Araç çağıran ajan ya da MCP | Hayır, RAG seçildi | – | – |
| Eval seti, CI, red team, izler | Evet | [`data/eval/`](data/eval/), [`scripts/run_evals.py`](scripts/run_evals.py), [`.github/workflows/tests.yml`](.github/workflows/tests.yml), [`reports/red_team_ilk.md`](reports/red_team_ilk.md) | 623/658, 14 saldırının 3'ü tuttu |
| Risk sınıfı, KVKK, insan onayı | Evet | [`docs/kullanim_senaryosu.md`](docs/kullanim_senaryosu.md) bölüm 7 | geri ödeme hesaplanmadı |

## Değerlendirme sonuçları

- **Eval seti:** 144 soru, üç bağımsız set. Beklenen cevaplar sistemi çalıştırmadan belirlendi, ilk ölçümler 15–22 Aralık 2026.
- **Geçen:** doğru davranış 141/144 (60/60, 39/39, 42/45).
- **Tek komutluk değerlendirme (modelsiz, 25 Aralık 2026):** 623/658 (%94,7). Setler geliştirirken görüldüğü için iyimser.
- **Zorlayıcı vaka:** soru setlerinde 210 soru (ret, netleştirme, kapsam dışı), ayrıca 14 saldırı
- **Hakem model:** Nemotron 3.5 Super. İnsan puanı verilen 27 cevabın 20'sinde aynı karar, kappa −0,07. Güvenilir çıkmadığı için sonuçlarda kullanılmadı.
- **Kaynak:** cevaplarda bulunan tarifler dışında kaynak gösterilmedi. Adım doğruluğu 23 cevapta ayrıca ölçüldü.
- **Red team:** 14 saldırının 11'ine dayandı, kırılan 3 vaka teste eklendi. Saldırılar Claude Code ile proje içinde hazırlandı, başka bir takım denemedi.

**Ne bozuldu, nasıl düzeltildi?** İlk ölçümlerde istenmeyen malzemeyi içeren tarifler çıkıyordu, dışlama kuralları genişletildi ve 72 alerji sorusuyla yeniden denendi. Uydurma kaynak sayısı sıfırdı, ama bu yalnızca tarif kimliğini ölçüyordu. Modele tariflerin ilk 500 karakteri gittiği için 30 cevabın 15'inde verilmeyen bir adım vardı. Sınır büyütüldü ve adımlar ayrıca ölçüldü. En uygun tarifi her zaman ilk sıraya koyma sorunu ise hâlâ duruyor.

## Maliyet

- **İstek başına:** ortalama 0,002 dolar (kayıtlı 444 soru, liste fiyatıyla), tarifi uzun anlatan cevapta yaklaşık 0,004 dolar, ödenen 0 dolar
- **1.000 kullanıcı, ayda 10'ar soru:** yaklaşık 21 dolar, hep uzun cevap verilirse 43 dolar
- **Kaldıraçlar:** `max_tokens` sınırı, modelsiz yol, model kademesi denemesi

## Güvenlik ve yönetişim

- **EU AI Act:** sınırlı risk, sohbet asistanı olduğu için şeffaflık yükümlülüğü var
- **İnsan onayı:** asistan önerir, kararı kullanıcı verir
- **Kişisel veri:** veri setinde yok, kullanıcıdan istenmez
- **Injection:** modelin araç yetkisi yok, tarif seçimi ve süzgeçler kodda

## AI kullanımı

- **Araçlar:** Claude Code (kod, test, belge), ChatGPT, Gemini, Copilot ve DeepSeek (soru üretimi)
- **Proje sahibinin yaptığı:** kararlar, iki soru seti, etiket onayı, canlı denemeler
- **Asistanın hatası:** pul biberi evde var sayıp bunu söylemiyordu. Uygulama denenirken fark edildi, karta "Evde var saydım" satırı eklendi

## Bilinen eksikler ve sonraki adım

- Gerçek kullanıcılarla denenmedi.
- En uygun tarif her zaman ilk sırada değil.
- Porsiyon ve süre bilgisi olan ikinci bir veri kaynağı gerekiyor.
