"""Altın küme için tekrar üretilebilir örneklem (seed=42): 90 rastgele + 10 zor satır.

Yalnızca ham satırı yazdırır; etiketler elle data/eval/ingredient_gold.csv'ye girilir.
"""
import json
import random
import re

from recipe_assistant.config import PROCESSED_JSONL

HARD_RE = re.compile(r"ya da|veya|,|\(|-|\+|parmak|yarım|buçuk", re.I)


def sample(seed: int = 42) -> list[dict]:
    """Tekrar üretilebilir örneklem: `seed` ile 90 rastgele + 10 zor malzeme satırı."""
    lines = []
    for rec in map(json.loads, open(PROCESSED_JSONL, encoding="utf-8")):
        for pos, ing in enumerate(rec["ingredients"]):
            lines.append({"recipe_id": rec["recipe_id"], "position": pos, "raw": ing["raw"], "group": ing["group"]})
    rng = random.Random(seed)
    picked = rng.sample(lines, 90)
    seen = {(x["recipe_id"], x["position"]) for x in picked}
    hard = [x for x in lines if HARD_RE.search(x["raw"]) and (x["recipe_id"], x["position"]) not in seen]
    return picked + rng.sample(hard, 10)


if __name__ == "__main__":
    for i, x in enumerate(sample(), 1):
        print(f"{i}\t{x['recipe_id']}\t{x['position']}\t{x['raw']}\t{x['group'] or ''}")
