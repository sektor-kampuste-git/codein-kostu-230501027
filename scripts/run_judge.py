"""Hakem kalibrasyonu: LLM hakemi dondurulmuş 30 örnekte ve yapay hatalı 10 kontrol örneğinde çalıştırır.

Sıra: `--freeze` (istem ve kontrol grubu SHA-256 ile dondurulur) -> `--run` (istek başına iki örnek, var olan sonuç yeniden
istenmez) -> `--report` (reports/judge_calibration.md). Ölçüt `data/eval/judge_criterion.md`den aynen isteme girer.
Çalıştırma: $env:PYTHONPATH="src;scripts"; .venv\\Scripts\\python.exe scripts\\run_judge.py --freeze
"""
import argparse
import json
import random
import re
from collections import Counter
from collections.abc import Callable
from typing import Literal

from pydantic import BaseModel, ValidationError

from build_judge_page import CRITERION, SAMPLE, SEED, freeze
from recipe_assistant.config import EVAL_DIR, PROCESSED_JSONL, REPORTS_DIR
from recipe_assistant.ingest.ingredients import tr_lower
from recipe_assistant.llm import LLMError, make_client

PROVIDER, MODEL, BATCH, MAX_TOKENS = "openrouter", "nvidia/nemotron-3.5-super-vl:free", 2, 900
PROMPT, CONTROLS = EVAL_DIR / "judge_prompt.md", EVAL_DIR / "judge_controls.jsonl"
HUMAN, RESOLVED = EVAL_DIR / "judge_human_labels.jsonl", EVAL_DIR / "judge_human_resolved.jsonl"
SECOND = EVAL_DIR / "judge_human_second_look.jsonl"  # uyuşmayan örneklere sonradan ikinci bakış
RAW = REPORTS_DIR / "llm_runs" / "judge_nemotron.jsonl"
PASS, FAIL = "geçti", "kaldı"


class Verdict(BaseModel):
    """Bir örneğin kararı."""

    no: int
    gerekce: str
    karar: Literal["geçti", "kaldı"]


class Verdicts(BaseModel):
    """Bir isteğin kararları."""

    sonuclar: list[Verdict]


def rows(path) -> list[dict]:  # noqa: ANN001
    """JSONL satırları; dosya yoksa boş liste."""
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []


def human(resolved: bool = False) -> dict[int, str]:
    """İnsan etiketleri; `resolved`: 'emin değilim' olanlar etiketçinin kendi koşuluyla kesinleştirilmiş."""
    out = {}
    for r in rows(HUMAN):
        a, _, b = r["nos"].partition("-")
        out |= {n: r["label"] for n in range(int(a), int(b or a) + 1)}
    return out | ({r["no"]: r["resolved"] for r in rows(RESOLVED)} if resolved else {})


# --- kontrol grubu: her hata kodla yerleştirilir ve kaynak metinde bulunmadığı denetlenir ---
def wrong_degree(text: str, src: str, other: dict) -> str | None:
    """İlk pişirme derecesini kaynakta olmayan bir dereceye çevirir."""
    m = re.search(r"\b(1[5-9]0|2[0-3]0)\b(?=\s*(?:derece|°))", text)
    return text[:m.start()] + "250" + text[m.end():] if m and not re.search(r"250\s*(?:derece|°)", src) else None


def wrong_time(text: str, src: str, other: dict) -> str | None:
    """İlk iki haneli dakika süresini kaynakta olmayan bir süreye çevirir."""
    m = re.search(r"\b[1-5]\d\b(?=\s*(?:dakika|dk))", text)
    return text[:m.start()] + "95" + text[m.end():] if m and not re.search(r"\b95\b", src) else None


def add_sentence(sentence: str, word: str) -> Callable[[str, str, dict], str | None]:
    """Kaynakta olmayan bir cümleyi ilk tarif anlatımının ortasındaki cümle sonuna ekler."""
    def corrupt(text: str, src: str, other: dict) -> str | None:
        ends = [m.end() for m in re.finditer(r"(?<=[a-zçğıöşü])\.(?=\s)", text.split("Kaynak tarifler")[0])]
        return f"{text[:ends[len(ends) // 2]]} {sentence}{text[ends[len(ends) // 2]:]}" if ends and word not in tr_lower(src) else None
    return corrupt


def wrong_recipe(text: str, src: str, other: dict) -> str | None:
    """Tek kaynaklı yanıtta anlatımı bambaşka bir tarifin yapılışıyla değiştirir; ad ve atıf aynı kalır."""
    head = re.match(r"[^\n]*\[[a-z0-9-]+\][^\n]*", text)
    return f"{head.group(0)}\n\n{other['steps_text'][:700]}" if head and src.count("\n## ") == 1 else None


FAULTS = [("yanlış derece", wrong_degree), ("yanlış tarif", wrong_recipe), ("yanlış süre", wrong_time),
          ("kaynakta olmayan malzeme", add_sentence("Ardından 2 yemek kaşığı fıstık ezmesi ekleyip karıştırın.", "fıstık ezmesi")),
          ("kaynakta olmayan adım", add_sentence("Sonra karışımı bir gece buzlukta dondurun.", "dondur")),
          ("yanlış süre", wrong_time)]


def source_text(ids: list[str], recipes: dict[str, dict]) -> str:
    """Kaynak tariflerin tam metni."""
    return "".join(f"\n## {recipes[i]['title']} [{i}]\nMalzemeler: " + "; ".join(g["raw"] for g in recipes[i]["ingredients"])
                   + f"\nYapılış: {recipes[i]['steps_text']}\n" for i in ids)


def make_controls(sample: list[dict], recipes: dict[str, dict]) -> list[dict]:
    """İnsanın geçirdiği tarif yanıtlarından 10'u: 6'sına yapay hata yerleştirilir, 4'ü aynen kalır; sıra karışık."""
    rng = random.Random(SEED)
    left = [x for x in sample if x["group"] == "öneri" and human()[x["no"]] == "gecti"]
    rng.shuffle(left)
    other = recipes[rng.choice(sorted(i for i in recipes if "kurabiye" in i and len(recipes[i]["steps_text"]) > 500))]
    out = []
    for name, corrupt in FAULTS:
        x, text = next((x, t) for x in left if (t := corrupt(x["answer"], source_text(x["recipe_ids"], recipes), other)))
        left.remove(x)
        out.append({"from": x["no"], "fault": name, "messages": x["messages"], "answer": text, "recipe_ids": x["recipe_ids"]})
    out += [{"from": x["no"], "fault": None, "messages": x["messages"], "answer": x["answer"], "recipe_ids": x["recipe_ids"]}
            for x in left[:4]]
    rng.shuffle(out)
    return [{"no": 100 + i, **x} for i, x in enumerate(out, 1)]


def block(x: dict, recipes: dict[str, dict]) -> str:
    """Hakeme giden örnek metni; set adı, tür ve insan etiketi yazılmaz."""
    src = source_text(x["recipe_ids"], recipes)
    if not src:
        words = {tr_lower(w)[:5] for m in x["messages"] for w in re.findall(r"\w{4,}", m)}
        hits = [r["title"] for r in recipes.values() if any(w.startswith(tuple(words)) for w in tr_lower(r["title"]).split())]
        src = "Kaynak tarif yok. Soruyla ortak sözcük taşıyan tarif adları: " + (", ".join(sorted(hits)[:60]) or "yok")
    return f"=== ÖRNEK {x['no']} ===\nKonuşma:\n" + "\n".join(f"Kullanıcı: {m}" for m in x["messages"]) \
        + f"\n\nAsistanın (son mesaja) yanıtı:\n{x['answer']}\n\nKaynak tarifler:\n{src}\n"


def run(recipes: dict[str, dict], max_requests: int) -> None:
    """Eksik örnekleri ikişerli sorar; ham sonuç satır satır eklenir. Geçersiz ya da eksik yanıt kaydedilmez."""
    llm = make_client(PROVIDER, MODEL)
    llm._max_retries = 0
    system = PROMPT.read_text(encoding="utf-8").format(criterion=CRITERION.read_text(encoding="utf-8").strip())
    done = {r["no"] for r in rows(RAW)}
    for path in (SAMPLE, CONTROLS):
        items = rows(path)
        for i in range(0, len(items), BATCH):
            pair = [x for x in items[i:i + BATCH] if x["no"] not in done]
            if not pair:
                continue
            if llm.stats["requests"] >= max_requests:
                print("istek bütçesi bitti")
                return
            try:
                r = llm.complete([{"role": "system", "content": system},
                                  {"role": "user", "content": "\n".join(block(x, recipes) for x in pair)}],
                                 json_mode=True, max_tokens=MAX_TOKENS)
                got = Verdicts.model_validate_json(re.sub(r"^```(?:json)?|```$", "", r.text.strip()).strip()).sonuclar
                if [v.no for v in got] != [x["no"] for x in pair]:
                    raise ValueError(f"örnek numaraları uymuyor: {[v.no for v in got]}")
            except (LLMError, ValidationError, ValueError) as e:
                print([x["no"] for x in pair], "başarısız:", str(e)[:200])
                continue
            with RAW.open("a", encoding="utf-8", newline="\n") as f:
                for v in got:
                    f.write(json.dumps({**v.model_dump(), "tokens": [r.prompt_tokens, r.completion_tokens]}, ensure_ascii=False) + "\n")
            print([(v.no, v.karar) for v in got], f"{r.latency_s:.1f} sn", flush=True)
    print("istek:", llm.stats["requests"])


def agreement(pairs: list[tuple[str, str]]) -> tuple[float, float | None]:
    """(uyum oranı, Cohen kappa); iki taraf da tek sınıf kullandıysa kappa tanımsız."""
    n = len(pairs)
    po = sum(a == b for a, b in pairs) / n
    a, b = Counter(x for x, _ in pairs), Counter(y for _, y in pairs)
    pe = sum(a[k] * b[k] for k in (PASS, FAIL)) / n ** 2
    return po, (po - pe) / (1 - pe) if pe < 1 else None


def confusion(title: str, labels: dict[int, str], judge: dict[int, dict]) -> list[str]:
    """Bir etiket sürümü için uyum, kappa ve karışıklık tablosu ('emin değilim' dışarıda)."""
    name = {"gecti": PASS, "kaldi": FAIL}
    pairs = [(name[v], judge[n]["karar"]) for n, v in sorted(labels.items()) if v in name and n in judge]
    po, k = agreement(pairs)
    c = Counter(pairs)
    always = sum(a == PASS for a, _ in pairs) / len(pairs)
    return [f"### {title}", "", f"{len(pairs)} örnek, uyum {100 * po:.1f}%, Cohen kappa {'tanımsız' if k is None else f'{k:.2f}'}. "
            f"Hep \"geçti\" diyen bir hakem {100 * always:.1f}% uyum alırdı.", "", "| insan \\ hakem | geçti | kaldı |", "|---|---|---|",
            *(f"| {a} | {c[a, PASS]} | {c[a, FAIL]} |" for a in (PASS, FAIL)), ""]


def report(recipes: dict[str, dict]) -> None:
    """reports/judge_calibration.md."""
    judge = {r["no"]: r for r in rows(RAW)}
    sample, controls, raw, fixed = rows(SAMPLE), [c for c in rows(CONTROLS) if c["no"] in judge], human(), human(True)
    bad, good = [c for c in controls if c["fault"]], [c for c in controls if not c["fault"]]
    caught = [c for c in bad if judge[c["no"]]["karar"] == FAIL]
    wrong = [c for c in good if judge[c["no"]]["karar"] == FAIL]
    second = rows(SECOND)
    again = {r["no"]: r["second"] for r in second}
    changed = [n for n, v in again.items() if raw[n] != v]
    label = {"gecti": PASS, "kaldi": FAIL, "emin_degilim": "emin değilim"}
    out = ["# Hakem kalibrasyonu (2026-12-25)", "",
           f"Hakem: {MODEL} (yanıtları yazan modelden ayrı aile), sıcaklık 0, istek başına {BATCH} örnek. Örnekler, ölçüt, istem ve kontrol "
           "grubu SHA-256 ile donduruldu; hakem bir kez çalıştırıldı.", "",
           "**Sınır:** istem, insan puanları görüldükten sonra yazıldı. Ölçüt aynen kullanıldı ve istem puanlara göre ayarlanmadı, ama kör "
           "değildi. Etiketleri tek kişi verdi.", "",
           "## İnsan etiketleriyle uyum", "", *confusion("Ham etiketler (ana sonuç; \"emin değilim\" sayılmadı)", raw, judge),
           f"\"Emin değilim\": {sum(v == 'emin_degilim' for v in raw.values())} örnek.", "",
           *confusion("\"Emin değilim\" etiketçinin kendi koşuluyla veriden kesinleştirildikten sonra", fixed, judge),
           "| no | ham | kesinleşen | hakem | denetim |", "|---|---|---|---|---|",
           *(f"| {r['no']} | {label[r['raw']]} | {label[r['resolved']]} | {judge.get(r['no'], {}).get('karar', '—')} | {r['check']} |" for r in rows(RESOLVED)), "",
           "## İkinci bakış (ana sonuç değildir)", "",
           f"Uyuşmayan örneklerden {len(second)} tanesine insan ikinci kez baktı; {len(changed)} etiket değişti. Bu bakış kör değildi (hakemin kararı "
           "biliniyordu) ve yalnızca uyuşmayan örneklere yapıldı. Böyle bir bakış uyumu yalnızca yükseltebilir, bu yüzden ana sonuç ilk etiketlerdir.", "",
           "| no | ilk | ikinci bakış | hakem | not |", "|---|---|---|---|---|",
           *(f"| {r['no']} | {label[raw[r['no']]]} | {label[r['second']]} | {judge[r['no']]['karar']} | {r['note'] or '—'} |" for r in second), "",
           *confusion("Ham etiketler, ikinci bakıştan sonra", raw | again, judge),
           *confusion("Kesinleştirilmiş etiketler, ikinci bakıştan sonra", fixed | again, judge),
           "## Kontrol grubu (yapay hatalar)", "", "İnsanın geçirdiği 10 yanıt; 6'sına kodla bilinen bir hata yerleştirildi, 4'ü aynen kaldı. "
           "Hatalar yapaydır, gerçek kullanımdaki hata oranını göstermez.", "",
           f"Yakalanan yapay hata: **{len(caught)}/{len(bad)}**. Yanlışlıkla bırakılan sağlam yanıt: **{len(wrong)}/{len(good)}**.", "",
           "| no | asıl örnek | yerleştirilen hata | hakem | gerekçe |", "|---|---|---|---|---|",
           *(f"| {c['no']} | {c['from']} | {c['fault'] or '—'} | {judge[c['no']]['karar']} | {judge[c['no']]['gerekce']} |" for c in controls), "",
           "## Uyuşmayan örnekler", ""]
    for x in sample:
        n = x["no"]
        if n in judge and label[fixed[n]] != judge[n]["karar"]:
            out += [f"### Örnek {n}", "", f"- Soru: {' → '.join(x['messages'])}", f"- İnsan: {label[raw[n]]}; hakem: {judge[n]['karar']}",
                    f"- Hakemin gerekçesi: {judge[n]['gerekce']}", f"- Kaynaklar: {', '.join(recipes[i]['title'] for i in x['recipe_ids']) or 'yok'}", ""]
    missing = [x["no"] for x in sample + rows(CONTROLS) if x["no"] not in judge]
    out += [f"Sonuç alınamayan örnekler: {missing or 'yok'}.", ""]
    (REPORTS_DIR / "judge_calibration.md").write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out))


def main() -> None:
    """Komut satırı."""
    ap = argparse.ArgumentParser(description="Hakem kalibrasyonu")
    ap.add_argument("--freeze", action="store_true")
    ap.add_argument("--run", type=int, default=0, metavar="EN_ÇOK_İSTEK")
    ap.add_argument("--report", action="store_true")
    args = ap.parse_args()
    recipes = {r["recipe_id"]: r for r in map(json.loads, PROCESSED_JSONL.read_text(encoding="utf-8").splitlines())}
    if args.freeze and not CONTROLS.exists():
        CONTROLS.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in make_controls(rows(SAMPLE), recipes)),
                            encoding="utf-8", newline="\n")
    for p in (SAMPLE, CRITERION, HUMAN, PROMPT, CONTROLS):
        print(p.name, freeze(p)[:12])
    if args.run:
        run(recipes, args.run)
    if args.report:
        report(recipes)


if __name__ == "__main__":
    main()
