# SOLID refactor önerisi (uygulanmadı — Ahmet onayı bekliyor)

Kaynak: `docs/akademi_denetim.md` §2. Amaç: hibrit arama ve asistanın somut sınıflara bağımlılığını küçük
protokollerle kaldırmak; **davranış değişmeden** (aynı girdi → aynı sonuç ve skor).

## Bugünkü bağımlılıklar

| kullanan | somut bağımlılık | kullanılan yüzey |
|---|---|---|
| `retrieval/hybrid.py` `HybridRetriever` | `StructuredMatcher` | `search`, `hit_for`, `coverage`, `in_categories` |
| | `KeywordRetriever` | `search`, `unknown_terms` |
| | `SemanticRetriever` | `search` |
| | `TitleMatcher` | `search`, `has_dish` |
| `assistant.py` `RecipeAssistant._missing` | `getattr(self.retriever, "structured")` | `coverage` |
| `llm/answer.py` `GroundedAnswerer` | `RecipeRepository` | `cards` |

## Öneri

`retrieval/base.py`'ye üç küçük protokol (yalnızca kullanılan yöntemler; arayüz ayrımı):

```python
class CoverageIndex(Retriever, Protocol):
    def hit_for(self, query: ParsedQuery, recipe_id: str) -> Hit | None: ...
    def coverage(self, query: ParsedQuery, recipe_id: str) -> tuple[float, int, list[str]] | None: ...
    def in_categories(self, recipe_id: str, categories: list[str]) -> bool: ...

class Vocabulary(Retriever, Protocol):
    def unknown_terms(self, words: list[str]) -> list[str]: ...

class TitleIndex(Retriever, Protocol):
    def has_dish(self, dish_name: str) -> bool: ...
```

`db/recipes.py`'ye `RecipeSource(Protocol): cards(ids) -> list[RecipeCard]`.

Değişiklikler:
1. `HybridRetriever.__init__` tip ipuçları somut sınıflar yerine protokoller: `structured: CoverageIndex`,
   `keyword: Vocabulary`, `semantic: Retriever`, `title: TitleIndex`. Gövde değişmez.
2. `RecipeAssistant`'a isteğe bağlı `coverage: CoverageIndex | None` parametresi; `_missing` `getattr` yerine onu kullanır.
   `build_hybrid` yerine küçük bir kompozisyon fonksiyonu `build_assistant(conn, llm)` hem getiriciyi hem kapsama
   dizinini aynı `StructuredMatcher` örneğiyle verir (CLI ve değerlendirme betiği bunu çağırır).
3. `GroundedAnswerer(repo: RecipeSource)`.
4. Somut sınıflar değişmez (zaten protokollere uyuyor); `isinstance(..., Protocol)` testleri eklenir.

Kapsam dışı (ayrı iş, önerilmez şimdilik): güven sinyallerinin sırasını strateji nesnelerine bölmek (açık-kapalı ilkesi).
Davranışı değiştirme riski var ve ölçümlerle yeniden doğrulama gerektirir.

## Etkilenen dosyalar

`retrieval/base.py`, `retrieval/hybrid.py`, `assistant.py`, `llm/answer.py`, `db/recipes.py`, `cli.py`,
`scripts/eval_llm.py` (kompozisyon çağrısı), `tests/test_retrievers.py`, `tests/test_answer.py`.

## Risk

Düşük: yalnızca tip ipuçları, bir kurucu parametresi ve kompozisyon fonksiyonu. Asıl risk `RecipeAssistant`'ın
kurucu imzasının değişmesi (CLI, değerlendirme betiği ve testler çağırıyor) — hepsi aynı committe güncellenir.

## Test stratejisi

1. Önce: mevcut 278 test yeşil; v1 test bölümü ölçümü kaydedilir (`eval_retrieval.py`, API'siz).
2. Protokol uyumu: her somut sınıf için `isinstance(obj, Protocol)` testi; sahte `CoverageIndex` ile
   `RecipeAssistant._missing` testi (getattr olmadan).
3. Sonra: tüm testler + v1 test ölçümü birebir aynı sayılar (nDCG@5 0,850, MRR 0,921); `eval_llm.py --ahmet none`
   kaydedilmiş satırlardan aynı tabloyu üretmeli (yeniden ölçüm değil, aynı girdiyle tutarlılık).
4. LLM'li yol değişmediği için API çağrısı gerekmez.
