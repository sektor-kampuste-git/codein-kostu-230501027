"""Basit sohbet komutu: python -m recipe_assistant.cli [--no-llm] [--debug]

LLM sağlayıcısı .env'deki LLM_PROVIDER/LLM_MODEL ile seçilir; anahtar yoksa ya da --no-llm verilirse
kural tabanlı analiz ve kodla üretilen kaynak listesiyle çalışır. Çıkmak için boş satır ya da 'çık'.
"""
from __future__ import annotations

import argparse
import logging

from recipe_assistant.assistant import build_assistant
from recipe_assistant.db import connect
from recipe_assistant.db.recipes import RecipeRepository
from recipe_assistant.ingest.canonical import Dictionary
from recipe_assistant.llm import make_client
from recipe_assistant.llm.analysis import ConversationState, LLMAnalyzer, RuleAnalyzer
from recipe_assistant.llm.answer import GroundedAnswerer
from recipe_assistant.retrieval.query_parser import QueryParser


def main() -> None:
    """Etkileşimli sohbet döngüsü."""
    ap = argparse.ArgumentParser(description="Türkçe tarif asistanı (CLI)")
    ap.add_argument("--no-llm", action="store_true", help="LLM kullanma (kural tabanlı analiz, şablon yanıt)")
    ap.add_argument("--debug", action="store_true", help="niyet, analiz kaynağı ve getirilen ID'leri göster")
    args = ap.parse_args()
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(name)s: %(message)s")
    parser = QueryParser(Dictionary.load())
    llm = None
    if not args.no_llm:
        try:
            llm = make_client()
        except (RuntimeError, NotImplementedError) as e:
            print(f"LLM kullanılamıyor ({e}); LLM'siz devam ediliyor.")
    with connect() as conn:
        bot = build_assistant(conn, LLMAnalyzer(llm, parser) if llm else RuleAnalyzer(parser),
                              GroundedAnswerer(llm, RecipeRepository(conn)))
        state = ConversationState()
        print("Tarif asistanı hazır. Çıkmak için boş satır ya da 'çık'.")
        while True:
            try:
                msg = input("\nSiz: ").strip()
            except (EOFError, KeyboardInterrupt):
                break
            if not msg or msg.lower() in ("çık", "cik", "q", "exit"):
                break
            turn = bot.respond(msg, state)
            print(f"\nAsistan: {turn.answer.text}")
            if args.debug:
                print(f"[niyet={turn.intent} kaynak={turn.source} sonuç={[h.recipe_id for h in turn.hits[:5]]} "
                      f"malzemeler={state.have} hariç={state.excluded}]")
    if llm:
        print(f"LLM istekleri: {llm.stats}")


if __name__ == "__main__":
    main()
