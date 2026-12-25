"""Hakem kalibrasyonu: kayıtlı LLM'li yanıtlardan 30 örnek seçer ve elle puanlama sayfasını üretir.

Örnekler ilk çalıştırmada `data/eval/judge_sample.jsonl`e dondurulur (SHA-256), sonra yalnızca okunur. Ölçüt:
`data/eval/judge_criterion.md`. Sayfa (`.gecici_hakem/puanla.html`, git dışı) dış istek yapmaz ve hiçbir otomatik puan göstermez.
Çalıştırma: $env:PYTHONPATH="src;scripts"; .venv\\Scripts\\python.exe scripts\\build_judge_page.py
"""
import hashlib
import json
import random
from pathlib import Path

from eval_llm import RUNS, load_labeled, load_v3
from recipe_assistant.config import EVAL_DIR, PROCESSED_JSONL, ROOT

SEED = 20261225
MODEL = "qwen_qwen3.8-27b"
SAMPLE, CRITERION = EVAL_DIR / "judge_sample.jsonl", EVAL_DIR / "judge_criterion.md"
PAGE = ROOT / ".gecici_hakem" / "puanla.html"
TEMPLATE = Path(__file__).with_name("judge_page.html")
# çalıştırma -> (etiketli set, tarif öneren yanıt sayısı)
SOURCES = {"kullanici1": ("kullanici1", 4), "kullanici2": ("kullanici2", 3), "pool_dev_fix2": ("pool_dev", 3),
           "pool_test": ("pool_test", 4), "pool_deepseek": ("pool_deepseek", 3), "final": ("v3", 2)}
STEP_RUN, STEP_N = "step_accuracy", 3
OTHERS = {"ret": 3, "kapsam dışı": 3, "takip": 2}


def group_of(row: dict, rec: dict) -> str:
    """Örnek türü: takip sorusu, kapsam dışı soru, ret/netleştirme ya da tarif öneren yanıt."""
    if row["intent"] == "followup" or len(rec["messages"]) > 1:
        return "takip"
    if rec["expected_behavior"] == "out_of_scope":
        return "kapsam dışı"
    return "öneri" if row["kind"] == "answer" else "ret" if row["kind"] == "not_found" else "netleştirme"


def pick(seed: int = SEED) -> list[dict]:
    """Sabit tohumla 30 örnek; aynı soru iki kez seçilmez. Sıra da karıştırılır, set adı sırayı belli etmez."""
    rng, chosen, pool = random.Random(seed), [], []
    for run, (name, n) in SOURCES.items():
        recs = {r["id"]: r for r in (load_v3() if name == "v3" else load_labeled(name))[0]}
        rows = [json.loads(x) for x in (RUNS / f"{run}_{MODEL}.jsonl").read_text(encoding="utf-8").splitlines()]
        items = [{"run": run, "id": r["id"], "group": group_of(r, recs[r["id"]]), "messages": recs[r["id"]]["messages"],
                  "answer": r["text"], "recipe_ids": r["recipe_ids"]} for r in rows if r["source"] == "llm"]
        offers = [x for x in items if x["group"] == "öneri"]
        chosen += rng.sample(offers, n)
        pool += [x for x in items if x["group"] in OTHERS]
    for group, n in OTHERS.items():
        chosen += rng.sample([x for x in pool if x["group"] == group], n)
    rows = [json.loads(x) for x in (RUNS / f"{STEP_RUN}_{MODEL}.jsonl").read_text(encoding="utf-8").splitlines()]
    chosen += [{"run": STEP_RUN, "id": r["id"], "group": "öneri", "messages": [r["question"]], "answer": r["answer"],
                "recipe_ids": r.get("recipe_ids") or [r["recipe_id"]]} for r in rng.sample(rows, STEP_N)]
    rng.shuffle(chosen)
    return [{"no": i, **x} for i, x in enumerate(chosen, 1)]


def freeze(path: Path) -> str:
    """Dosyanın SHA-256'sı: ilk kez yazılır, sonra eşleşmezse durur."""
    got, side = hashlib.sha256(path.read_bytes()).hexdigest(), path.with_suffix(".sha256")
    if not side.exists():
        side.write_text(f"{got}  {path.name}\n", encoding="utf-8", newline="\n")
    assert side.read_text(encoding="utf-8").split()[0] == got, f"{path.name} değişmiş"
    return got


def main() -> None:
    """Örnekleri (gerekirse seçip) dondurur ve sayfayı yazar."""
    if not SAMPLE.exists():
        SAMPLE.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in pick()), encoding="utf-8", newline="\n")
    sha, _ = freeze(SAMPLE), freeze(CRITERION)
    sample = [json.loads(x) for x in SAMPLE.read_text(encoding="utf-8").splitlines()]
    recipes = {r["recipe_id"]: r for r in map(json.loads, PROCESSED_JSONL.read_text(encoding="utf-8").splitlines())}
    data = {"sha": sha, "titles": sorted(r["title"] for r in recipes.values()), "items": [
        {"no": x["no"], "messages": x["messages"], "answer": x["answer"], "sources": [
            {"title": recipes[i]["title"], "id": i, "ingredients": [g["raw"] for g in recipes[i]["ingredients"]],
             "steps": recipes[i]["steps_text"]} for i in x["recipe_ids"]]} for x in sample]}
    PAGE.parent.mkdir(exist_ok=True)
    payload = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")  # </script> metni sayfayı bölmesin
    PAGE.write_text(TEMPLATE.read_text(encoding="utf-8").replace("/*DATA*/null", payload), encoding="utf-8")
    print(f"{len(sample)} örnek, SHA-256 {sha[:12]} -> {PAGE}")


if __name__ == "__main__":
    main()
