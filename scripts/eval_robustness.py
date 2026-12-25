r"""Sağlamlık ölçümü: mevcut setlerin soruları kurallı ve tohumlu biçimde bozulur, LLM'siz hat özgün ve bozulmuş
sorularla ölçülür (yeni soru seti gerekmeden "yazım hatasına dayanıklılık").

  $env:PYTHONPATH="src;scripts"; .venv\Scripts\python.exe scripts\eval_robustness.py

Bozulmalar (her biri ayrı bir kopya, tohum 42; sorunun her turuna uygulanır):
- **harf hatası:** 5+ harfli sözcüklerin ~%30'unda bir harf silinir, yinelenir ya da komşusuyla yer değiştirir;
- **Türkçe karaktersiz:** ç→c, ğ→g, ı→i, ö→o, ş→s, ü→u (büyükleri de);
- **büyük/küçük:** tümü BÜYÜK harf ya da tümü küçük harf (dönüşümlü);
- **kısaltma:** sohbet kısaltmaları (bir→bi, şey→şy, misin→msn, var mı→varmı, nasıl→nsl, yapabilirim→yapabilrm).
Etiketler özgün setinkilerdir. Çıktı: reports/robustness_eval.md; ham satırlar llm_runs/robust_<set>_<bozulma>_rules.jsonl.
"""
from __future__ import annotations

import random
import re

from eval_llm import ALL_CANONICALS_SQL, _f, connect, load_labeled, make_bot, metrics, run_all
from recipe_assistant.config import REPORTS_DIR
from recipe_assistant.ingest.canonical import Dictionary
from recipe_assistant.retrieval.query_parser import QueryParser

SEED = 42
SETS = ("kullanici2", "pool_dev", "pool_test")
_ASCII = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
_ABBREV = [(r"\bbir\b", "bi"), (r"\bşey\b", "şy"), (r"\bmisin\b", "msn"), (r"\bvar mı\b", "varmı"),
           (r"\bnasıl\b", "nsl"), (r"\byapabilirim\b", "yapabilrm")]


def typo(text: str, rng: random.Random, rate: float = 0.3) -> str:
    """5+ harfli sözcüklerin bir kısmına tek harf hatası: silme, yineleme ya da komşu harfle yer değiştirme."""
    def one(m: re.Match) -> str:
        """Eşleşen sözcüğe, rate olasılığıyla tek bir harf hatası uygular."""
        w = m.group(0)
        if rng.random() >= rate:
            return w
        i = rng.randrange(1, len(w) - 1)
        op = rng.choice(("del", "dup", "swap"))
        if op == "del":
            return w[:i] + w[i + 1:]
        if op == "dup":
            return w[:i] + w[i] + w[i:]
        return w[:i] + w[i + 1] + w[i] + w[i + 2:]
    return re.sub(r"\w{5,}", one, text)


def ascii_tr(text: str, rng: random.Random) -> str:
    """Türkçe karakterleri düşürür."""
    return text.translate(_ASCII)


def case(text: str, rng: random.Random) -> str:
    """Tümü büyük ya da tümü küçük harf (Türkçe i/ı kurallarıyla)."""
    if rng.random() < 0.5:
        return text.replace("i", "İ").replace("ı", "I").upper()
    return text.replace("I", "ı").replace("İ", "i").lower()


def abbrev(text: str, rng: random.Random) -> str:
    """Sık sohbet kısaltmaları (büyük/küçük harf duyarsız)."""
    for pat, rep in _ABBREV:
        text = re.sub(pat, rep, text, flags=re.IGNORECASE)
    return text


PERTURBATIONS = {"harf_hatasi": typo, "turkce_karaktersiz": ascii_tr, "buyuk_kucuk": case, "kisaltma": abbrev}


def perturb(recs: list[dict], fn, seed: int = SEED) -> list[dict]:
    """Kayıtların her turunu bozar (tohum sabit); kimlik ve etiketler aynı kalır."""
    rng = random.Random(seed)
    return [r | {"messages": [fn(m, rng) for m in r["messages"]]} for r in recs]


def main() -> None:
    """Her set ve bozulma için LLM'siz ölçüm; özgünle karşılaştırma tablosu."""
    parser = QueryParser(Dictionary.load())
    out = ["# Sağlamlık ölçümü (LLM'siz, otomatik bozulmuş sorular)", "",
           "Betik `scripts/eval_robustness.py` (tohum 42). Etiketler özgün setlerinkidir. Setler kirli (geliştirme ve "
           "düzeltme sırasında görüldü); amaç mutlak değer değil, özgün ile bozulmuş arasındaki **fark**.", ""]
    with connect() as conn:
        allcanon: dict[str, set[str]] = {}
        for rid, name, parent in conn.execute(ALL_CANONICALS_SQL).fetchall():
            allcanon.setdefault(rid, set()).update(x for x in (name, parent) if x)
        bot = make_bot(conn, parser, None)
        for st in SETS:
            recs, _ = load_labeled(st)
            rows = {"özgün": run_all(f"robust_{st}_ozgun_rules", bot, recs, None)}
            for name, fn in PERTURBATIONS.items():
                rows[name] = run_all(f"robust_{st}_{name}_rules", bot, perturb(recs, fn), None)
            out += [f"## {st} ({len(recs)} soru)", "", "| bozulma | nDCG@5 | MRR | davranış | yanlış ret | veride olmayanda ret |",
                    "|---|---|---|---|---|---|"]
            for name, rs in rows.items():
                m = metrics(rs, recs, allcanon, False)
                out.append(f"| {name} | {_f(m['nDCG@5'])} | {_f(m['MRR'])} | {_f(m['policy'], True)} | "
                           f"{_f(m['false_reject'], True)} | {_f(m['S6_ret'], True)} |")
            out.append("")
    (REPORTS_DIR / "robustness_eval.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out))


if __name__ == "__main__":
    main()
