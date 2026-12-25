"""Seçili LLM sağlayıcısıyla uygulamanın gerçek hattında beş demo girdisi: reports/provider_trial_<sağlayıcı>.md.

LLM hata verirse satır 'kural' olarak görünür, gizlenmez. İstek sayısı `--max-requests` ile sınırlıdır.
Çalıştırma: $env:PYTHONPATH="src;scripts"; $env:LLM_PROVIDER="openrouter"; .venv\\Scripts\\python.exe scripts\\try_provider.py
"""
import argparse
import time
from datetime import datetime

from eval_llm import make_bot
from recipe_assistant import config
from recipe_assistant.db import connect
from recipe_assistant.ingest.canonical import Dictionary
from recipe_assistant.llm import LLMError, collect_usage, make_client
from recipe_assistant.llm.analysis import ConversationState
from recipe_assistant.retrieval.query_parser import QueryParser

DEMO = [["Elimde kıyma, patlıcan ve domates var", "Bunu fırında yapabilir miyim?"], ["İçinde soğan olmayan bir çorba önerir misin?"],
        ["Karnıyarık nasıl yapılır?"], ["Sushi tarifi verir misin?"]]


def main() -> None:
    """Demo konuşmalarını çalıştırır ve tur başına sonuç, süre ve token tablosunu yazar."""
    ap = argparse.ArgumentParser(description="Sağlayıcı denemesi")
    ap.add_argument("--max-requests", type=int, default=14)
    args = ap.parse_args()
    llm = make_client(max_wait_s=30)
    complete = llm.complete

    def capped(*a, **k):  # noqa: ANN002, ANN003, ANN202
        """Bütçe bitince istek göndermeden hata verir."""
        if llm.stats["requests"] >= args.max_requests:
            raise LLMError("deneme bütçesi bitti")
        return complete(*a, **k)

    llm.complete = capped
    llm._max_retries = 1
    rows, texts = [], []
    with connect() as conn:
        bot = make_bot(conn, QueryParser(Dictionary.load()), llm)
        for talk in DEMO:
            state = ConversationState()
            for q in talk:
                t0 = time.perf_counter()
                with collect_usage() as used:
                    turn = bot.respond(q, state)
                a = turn.answer
                rows.append(f"| {q} | {turn.source} | {a.kind} | {', '.join(a.titles) or '—'} | {time.perf_counter() - t0:.1f} "
                            f"| {len(used)} | {sum(u.prompt_tokens for u in used)} + {sum(u.completion_tokens for u in used)} |")
                texts += [f"### {q}", "", a.text, ""]
    name = config.llm_provider()
    out = "\n".join([f"# Sağlayıcı denemesi: {name}, {llm.model} ({datetime.now():%Y-%m-%d %H:%M})", "",
                     f"Uygulamanın gerçek hattı, anlam araması {'açık' if config.semantic_search() else 'kapalı'}. Gönderilen istek: "
                     f"{llm.stats['requests']} (yeniden deneme {llm.stats['retries']}). 'llm': soru analizi şemadan geçti; 'rules-fallback': LLM "
                     "analizi alınamadı, kurallar kullanıldı.", "",
                     "| girdi | analiz | yanıt türü | kaynak tarifler | süre (sn) | başarılı çağrı | token (girdi + çıktı) |",
                     "|---|---|---|---|---|---|---|", *rows, "", "## Yanıtlar", "", *texts])
    (config.REPORTS_DIR / f"provider_trial_{name}.md").write_text(out, encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()
