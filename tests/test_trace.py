"""Tur izleri: içerik, gizlilik varsayılanı, maliyet ve yazma hatası (ağ ve veritabanı yok)."""
import json
import sys

import pytest

from recipe_assistant import config
from recipe_assistant.api.service import ChatService
from recipe_assistant.llm import LLMResponse
from recipe_assistant.llm.analysis import ConversationState, LLMAnalyzer, RuleAnalyzer
from recipe_assistant.llm.answer import GroundedAnswerer
from recipe_assistant.assistant import RecipeAssistant
from recipe_assistant.trace import PROMPT_VERSION, TraceLog, cost_usd
from test_api import PARSER, Repo, Retriever, analysis
from test_llm_client import client, ok_body

sys.path.insert(0, str(config.ROOT / "scripts"))

from show_traces import table  # noqa: E402

MODEL = "qwen/qwen3.8-27b"


def service(tmp_path, replies=None, with_messages=False):
    rule = RecipeAssistant(RuleAnalyzer(PARSER), Retriever(), GroundedAnswerer(None, Repo()))
    llm_bot = None
    if replies is not None:
        c, _, _ = client([(200, {}, ok_body(r, 1000, 100)) if isinstance(r, str) else r for r in replies], max_wait_s=1)
        llm_bot = RecipeAssistant(LLMAnalyzer(c, PARSER), Retriever(), GroundedAnswerer(c, Repo()))
    trace = TraceLog(tmp_path / "t", "groq" if llm_bot else None, MODEL if llm_bot else None, with_messages)
    return ChatService(llm_bot, rule, trace=trace)


def rows(tmp_path):
    return [json.loads(line) for f in (tmp_path / "t").glob("*.jsonl") for line in f.read_text(encoding="utf-8").splitlines()]


def test_llm_turn_row(tmp_path):
    s = service(tmp_path, [analysis(), "Menemen [menemen-1] ve [uydurma-tarif-1] yapın."])
    s.chat("oturum-kimligi", "domates yumurta var, soğan olmasın", ConversationState())
    (r,) = rows(tmp_path)
    assert (r["provider"], r["model"], r["prompt_version"], r["mode"]) == ("groq", MODEL, PROMPT_VERSION, "llm")
    assert r["recipe_ids"] == ["menemen-1"] and r["intent"] == "ingredients" and r["message_chars"] == 34
    assert (r["llm_calls"], r["prompt_tokens"], r["completion_tokens"]) == (2, 2000, 200)
    assert r["cost_usd"] == pytest.approx((2000 * 0.80 + 200 * 4.00) / 1e6)
    assert "atıf çıkarıldı" in r["checks"] and "dışlama süzgeci" in r["checks"] and r["duration_ms"] >= 0
    text = json.dumps(r, ensure_ascii=False)
    assert "domates" not in text and "oturum-kimligi" not in text  # ne mesaj ne oturum kimliği yazılır


def test_rule_turn_costs_nothing_and_message_is_opt_in(tmp_path):
    service(tmp_path, with_messages=True).chat("s", "domates var", ConversationState())
    (r,) = rows(tmp_path)
    assert r["mode"] == "kural" and r["llm_calls"] == 0 and r["cost_usd"] == 0 and r["message"] == "domates var"


def test_quota_fallback_is_visible(tmp_path):
    limited = (429, {"retry-after": "900"}, b"{}")
    service(tmp_path, [limited] * 3).chat("s", "domates var", ConversationState())
    (r,) = rows(tmp_path)
    assert r["mode"] == "kural" and "LLM'siz yedek" in r["checks"]


def test_unknown_price_is_none_not_zero():
    used = [LLMResponse("x", 10, 10)]
    assert cost_usd("bilinmeyen", used) is None and cost_usd("google/gemma-4-31b-it:free", used) == 0


def test_unwritable_folder_does_not_break_chat(tmp_path):
    (tmp_path / "t").write_text("klasör değil", encoding="utf-8")
    assert service(tmp_path).chat("s", "domates var", ConversationState()).recipes


def test_settings_and_table(tmp_path, monkeypatch):
    monkeypatch.setenv("TRACE_LOG", "0")
    assert config.trace_settings() == {"enabled": False, "with_messages": False}
    monkeypatch.delenv("TRACE_LOG")
    monkeypatch.setenv("TRACE_MESSAGES", "1")
    assert config.trace_settings() == {"enabled": True, "with_messages": True}
    service(tmp_path).chat("s", "domates var", ConversationState())
    text = "\n".join(table(rows(tmp_path)))
    assert "menemen-1" in text and "1 tur (0 LLM'li)" in text
