"""Embedding modeli kıyası (yalnız-embedding getirme) -> reports/embedding_eval.md.

Her aday model için tüm tarif temsilleri (başlık+kategori, kanonik malzemeler, yapılış) kodlanıp pgvector'e
yüklenir (idempotent), ardından `queries_v1.jsonl`'in `answer` sorularında temsil bazında ve 3 temsilin
max'ı ile Recall@5/10 ve MRR@10 ölçülür. Model seçimi AYAR bölümündeki max-temsil MRR@10'a göre yapılır;
raporlanan karşılaştırma TEST bölümündedir. S5/S6 (cevapsız) sorularının en iyi skor dağılımı eşik içindir.
Çalıştırma (DB ayakta, GPU önerilir): $env:PYTHONPATH="src"; .venv\\Scripts\\python.exe scripts\\eval_embeddings.py
"""
from __future__ import annotations

import sys
import time
from statistics import mean

import psycopg
import torch

from recipe_assistant.config import EMBEDDING_CANDIDATES, REPORTS_DIR, ROOT
from recipe_assistant.db import connect
from recipe_assistant.embedding import SentenceTransformerEmbedder
from recipe_assistant.embedding.store import REPRESENTATIONS, index_embeddings
from recipe_assistant.retrieval.metrics import mrr, percentile, recall_at, split
from recipe_assistant.retrieval.query_parser import ParsedQuery
from recipe_assistant.retrieval.semantic import SemanticRetriever

sys.path.insert(0, str(ROOT / "scripts"))
from eval_retrieval import SEED, load_queries, query_text  # noqa: E402

OUT = REPORTS_DIR / "embedding_eval.md"
VIEWS = (*REPRESENTATIONS, "max")


def run_model(conn: psycopg.Connection, model_id: str, tune: list[dict], test: list[dict]) -> dict:
    """Modeli yükler, indeksler ve iki bölümde ölçer."""
    device = "cuda" if torch.cuda.is_available() else "cpu"
    if device == "cuda":
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()
    emb = SentenceTransformerEmbedder(model_id, device=device)
    t0 = time.perf_counter()
    stats = index_embeddings(conn, emb)
    index_s = time.perf_counter() - t0
    res: dict = {"model": model_id, "dim": emb.dim, "index_s": index_s, "stats": stats}
    for part, recs in (("tune", tune), ("test", test)):
        for view in VIEWS:
            r = SemanticRetriever(conn, emb, REPRESENTATIONS if view == "max" else (view,))
            rows, lat, top = [], [], {"S5": [], "S6": [], "answer": []}
            for rec in recs:
                t1 = time.perf_counter()
                hits = r.search(ParsedQuery(text=query_text(rec)), 10)
                lat.append((time.perf_counter() - t1) * 1000)
                best = hits[0].score if hits else 0.0
                top[rec["scenario"] if rec["scenario"] in ("S5", "S6") else "answer"].append(best)
                if rec["expected_behavior"] == "answer":
                    ranked, rel = [h.recipe_id for h in hits], set(rec["acceptable_recipe_ids"])
                    rows.append({"scen": rec["scenario"], "R@5": recall_at(ranked, rel, 5),
                                 "R@10": recall_at(ranked, rel, 10), "MRR": mrr(ranked, rel, 10)})
            res[(part, view)] = {
                "all": {m: mean(x[m] for x in rows) for m in ("R@5", "R@10", "MRR")},
                "scen": {s: {m: mean(x[m] for x in rows if x["scen"] == s) for m in ("R@5", "R@10", "MRR")}
                         for s in sorted({x["scen"] for x in rows})},
                "lat": (percentile(lat, 50), percentile(lat, 95)), "top": top}
    res["vram_gb"] = torch.cuda.max_memory_allocated() / 2**30 if device == "cuda" else None
    res["device"] = torch.cuda.get_device_name(0) if device == "cuda" else "cpu"
    del emb
    if device == "cuda":
        torch.cuda.empty_cache()
    return res


def _dist(xs: list[float]) -> str:
    return f"{min(xs):.3f} / {percentile(xs, 50):.3f} / {max(xs):.3f}" if xs else "—"


def write_report(results: list[dict], best: str, n_tune: int, n_test: int) -> None:
    """Raporu yazar."""
    out = [
        "# Embedding modeli kıyası (yalnız-embedding getirme)",
        "",
        f"Üretim: `scripts/eval_embeddings.py`. Set: `queries_v1.jsonl` `answer` soruları; tohum {SEED} ile katmanlı "
        f"bölme (ayar {n_tune} / test {n_test} soru, `answer` olanlar ölçülür). Cihaz: {results[0]['device']}. "
        "Temsiller: `title` = başlık + kategoriler, `ingredients` = kanonik malzemeler (staple dahil, gereç hariç), "
        "`steps` = yapılış (512 token'a kırpılır), `max` = 3 temsilin en yüksek cosine'i. R@k kırpılmış recall "
        "(bkz. retrieval_eval.md). Sorgu metni ayrıştırılmadan, ham soru olarak kodlanır; filtre uygulanmaz.",
        "",
        f"**Seçim: `{best}`** — ayar bölümünde max-temsil MRR@10 en yüksek olan (aşağıdaki tablolar test bölümü).",
        "",
        "## Model özeti (test, max temsil)",
        "",
        "| model | boyut | R@5 | R@10 | MRR@10 | ayar MRR@10 | indeksleme (s) | kodlanan metin | VRAM tepe | "
        "sorgu p50 / p95 |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in results:
        t, tu = r[("test", "max")], r[("tune", "max")]
        vram = "—" if r["vram_gb"] is None else f"{r['vram_gb']:.2f} GB"
        out.append(f"| {r['model']} | {r['dim']} | {t['all']['R@5']:.3f} | {t['all']['R@10']:.3f} | "
                   f"{t['all']['MRR']:.3f} | {tu['all']['MRR']:.3f} | {r['index_s']:.0f} | {r['stats']['encoded']} | "
                   f"{vram} | "
                   f"{t['lat'][0]:.0f} / {t['lat'][1]:.0f} ms |")
    out += ["", "İndeksleme süresi: o çalıştırmada kodlanan metinler + yükleme + HNSW indeksi (önceden yüklenmiş "
            "temsiller atlanır; 'kodlanan metin' 0 ise süre ölçülmemiştir). Sorgu gecikmesi: sorgu kodlama + 3 temsilde "
            "pgvector araması.", "", "## Temsil bazında (test)", "",
            "| model | temsil | R@5 | R@10 | MRR@10 |", "|---|---|---|---|---|"]
    for r in results:
        for v in VIEWS:
            a = r[("test", v)]["all"]
            out.append(f"| {r['model']} | {v} | {a['R@5']:.3f} | {a['R@10']:.3f} | {a['MRR']:.3f} |")
    out += ["", "## Senaryo bazında (test, max temsil) — R@10 / MRR@10", ""]
    scens = sorted(results[0][("test", "max")]["scen"])
    out += ["| model | " + " | ".join(scens) + " |", "|---|" + "---|" * len(scens)]
    for r in results:
        sc = r[("test", "max")]["scen"]
        out.append(f"| {r['model']} | " + " | ".join(f"{sc[s]['R@10']:.2f} / {sc[s]['MRR']:.2f}" for s in scens) + " |")
    out += ["", "## En iyi skor dağılımı (max temsil, min / medyan / maks) — eşik için", "",
            "| model | bölüm | answer | S5 belirsiz | S6 veride yok |", "|---|---|---|---|---|"]
    for r in results:
        for part in ("tune", "test"):
            top = r[(part, "max")]["top"]
            out.append(f"| {r['model']} | {part} | {_dist(top['answer'])} | {_dist(top['S5'])} | {_dist(top['S6'])} |")
    out += ["", "Yorum için bkz. `reports/retrieval_eval.md` (eşik yalnız-embedding skoruyla değil, hibrit "
            "skorla ayar bölümünde seçilir)."]
    OUT.write_text("\n".join(out) + "\n", encoding="utf-8")


def main() -> None:
    """Tüm aday modelleri ölçer ve raporu yazar."""
    recs = load_queries()
    tune, test = split(recs, seed=SEED)
    results = []
    with connect() as conn:
        for model_id in EMBEDDING_CANDIDATES:
            r = run_model(conn, model_id, tune, test)
            results.append(r)
            print(model_id, r["stats"], f"{r['index_s']:.0f}s", "test", r[("test", "max")]["all"],
                  "tune", r[("tune", "max")]["all"], flush=True)
    best = max(results, key=lambda r: (r[("tune", "max")]["all"]["MRR"], r[("tune", "max")]["all"]["R@10"]))["model"]
    write_report(results, best, len(tune), len(test))
    print("best:", best)


if __name__ == "__main__":
    main()
