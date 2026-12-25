"""Tur izlerini okunur tablo olarak yazdırır (bkz. `recipe_assistant.trace`).

Çalıştırma: $env:PYTHONPATH="src"; .venv\\Scripts\\python.exe scripts\\show_traces.py [--day 2026-12-25] [--last 20]
"""
import argparse
import json

from recipe_assistant.config import TRACES_DIR


def table(rows: list[dict]) -> list[str]:
    """Markdown tablosu ve altında toplam satırı. Fiyatı bilinmeyen model '?' olarak görünür, toplama girmez."""
    out = ["| saat | mod | sağlayıcı / model | niyet | tarifler | token (girdi+çıktı) | süre | maliyet | kontroller |",
           "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        cost = "?" if r["cost_usd"] is None else f"${r['cost_usd']:.6f}"
        out.append(f"| {r['time'][11:19]} | {r['mode']} | {r['provider'] or '—'} / {r['model'] or '—'} | {r['intent']} "
                   f"| {', '.join(r['recipe_ids']) or '—'} | {r['prompt_tokens']}+{r['completion_tokens']} "
                   f"| {r['duration_ms'] / 1000:.1f} sn | {cost} | {', '.join(r['checks']) or '—'} |")
    known = [r["cost_usd"] for r in rows if r["cost_usd"] is not None]
    llm = sum(r["mode"] == "llm" for r in rows)
    tokens = sum(r["prompt_tokens"] + r["completion_tokens"] for r in rows)
    return [*out, "", f"{len(rows)} tur ({llm} LLM'li), {tokens} token, tahmini ${sum(known):.6f}"
            + (f" ({len(rows) - len(known)} turun fiyatı bilinmiyor)" if len(known) < len(rows) else "")]


def main() -> None:
    """Seçilen günün (varsayılan: son gün) izlerini yazdırır."""
    ap = argparse.ArgumentParser(description="Tur izleri tablosu")
    ap.add_argument("--day", help="YYYY-AA-GG; verilmezse son gün")
    ap.add_argument("--last", type=int, default=20, help="en son kaç tur")
    args = ap.parse_args()
    files = sorted(TRACES_DIR.glob(f"{args.day or '*'}.jsonl"))
    if not files:
        print("İz yok: uygulamada bir soru sorun (.env içinde TRACE_LOG=0 ise izler kapalıdır).")
        return
    rows = [json.loads(line) for line in files[-1].read_text(encoding="utf-8").splitlines()]
    print(f"{files[-1].stem}\n\n" + "\n".join(table(rows[-args.last:])))


if __name__ == "__main__":
    main()
