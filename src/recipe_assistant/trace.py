"""Tur izi: her sohbet turu için yerel bir JSONL satırı (`traces/YYYY-AA-GG.jsonl`, git dışı).

Mesaj metni varsayılan olarak yazılmaz, yalnızca uzunluğu. Okunur tablo: `scripts/show_traces.py`.
"""
from __future__ import annotations

import hashlib
import json
import logging
import threading
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path
from typing import Any

from recipe_assistant import config
from recipe_assistant.llm import LLMResponse
from recipe_assistant.llm import analysis, answer

log = logging.getLogger(__name__)
# İstem metinlerinin özeti: istem değişince sürüm kendiliğinden değişir
PROMPT_VERSION = hashlib.sha256((analysis.SYSTEM_PROMPT + answer.SYSTEM_PROMPT).encode()).hexdigest()[:8]


def cost_usd(model: str | None, used: Sequence[LLMResponse]) -> float | None:
    """Ücretli tarifeyle tahmini maliyet; LLM kullanılmadıysa 0, modelin fiyatı bilinmiyorsa None."""
    if not used:
        return 0.0
    price = (0.0, 0.0) if (model or "").endswith(":free") else config.LLM_PRICES_USD.get(model or "")
    if price is None:
        return None
    return round(sum(u.prompt_tokens * price[0] + u.completion_tokens * price[1] for u in used) / 1e6, 6)


class TraceLog:
    """Turları günlük dosyaya ekler. Yazılamazsa sohbet sürer, yalnızca uyarı loglanır."""

    def __init__(self, folder: Path, provider: str | None, model: str | None, with_messages: bool = False) -> None:
        self.folder, self.provider, self.model, self.with_messages = folder, provider, model, with_messages
        self._lock = threading.Lock()

    def write(self, message: str, used: Sequence[LLMResponse], duration_s: float, **turn: Any) -> None:
        """Bir turu yazar; `turn`: niyet, tarif kimlikleri, mod ve çalışan kontroller."""
        now = datetime.now().astimezone()
        row = {"time": now.isoformat(timespec="seconds"), "provider": self.provider, "model": self.model,
               "prompt_version": PROMPT_VERSION, "message_chars": len(message), **turn, "llm_calls": len(used),
               "prompt_tokens": sum(u.prompt_tokens for u in used),
               "completion_tokens": sum(u.completion_tokens for u in used),
               "duration_ms": round(duration_s * 1000), "llm_ms": round(sum(u.latency_s for u in used) * 1000),
               "cost_usd": cost_usd(self.model, used)}
        if self.with_messages:
            row["message"] = message
        try:
            with self._lock:
                self.folder.mkdir(parents=True, exist_ok=True)
                with open(self.folder / f"{now:%Y-%m-%d}.jsonl", "a", encoding="utf-8") as f:
                    f.write(json.dumps(row, ensure_ascii=False) + "\n")
        except OSError as e:
            log.warning("İz yazılamadı: %s", e)
