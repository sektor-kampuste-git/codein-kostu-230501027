"""LLM istemcisi birim testleri: ağa çıkılmaz, taşıma katmanı ve saat sahtedir."""
import json

import pytest

from recipe_assistant import config
from recipe_assistant.llm import (ChatAPIClient, FakeLLMClient, LLMClient, LLMError, RateLimiter, collect_usage,
                                  make_client)


class Clock:
    def __init__(self):
        self.t = 0.0
        self.sleeps: list[float] = []

    def now(self):
        return self.t

    def sleep(self, s):
        self.sleeps.append(s)
        self.t += s


def ok_body(text="merhaba", pt=10, ct=5):
    return json.dumps({"choices": [{"message": {"content": text}}],
                       "usage": {"prompt_tokens": pt, "completion_tokens": ct}}).encode()


class Transport:
    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = []

    def __call__(self, url, headers, body, timeout):
        self.calls.append((url, headers, json.loads(body), timeout))
        return self.replies.pop(0)


def client(replies, clock=None, **kw):
    clock = clock or Clock()
    t = Transport(replies)
    c = ChatAPIClient("https://api.example/v1", "SECRET-KEY", "m1", transport=t, clock=clock.now, sleep=clock.sleep,
                      limiter=RateLimiter(0, 0, clock=clock.now, sleep=clock.sleep), **kw)
    return c, t, clock


def test_rate_limiter_rpm_and_tpm():
    clock = Clock()
    rl = RateLimiter(rpm=2, tpm=100, clock=clock.now, sleep=clock.sleep)
    rl.acquire(10)
    rl.acquire(10)
    rl.acquire(10)  # 3. istek pencerenin dolmasını bekler
    assert clock.sleeps and clock.t >= 60
    clock2 = Clock()
    rl2 = RateLimiter(rpm=0, tpm=100, clock=clock2.now, sleep=clock2.sleep)
    rl2.acquire(80)
    rl2.acquire(30)  # 110 > 100 token/dk
    assert clock2.t >= 60


def test_complete_parses_counts_and_sends_json_mode():
    c, t, _ = client([(200, {}, ok_body('{"a": 1}', 12, 3))])
    assert isinstance(c, LLMClient)
    r = c.complete([{"role": "user", "content": "x"}], json_mode=True, max_tokens=50)
    assert r.text == '{"a": 1}' and r.prompt_tokens == 12 and r.completion_tokens == 3
    url, headers, body, timeout = t.calls[0]
    assert url == "https://api.example/v1/chat/completions"
    assert body["response_format"] == {"type": "json_object"} and body["model"] == "m1" and body["max_tokens"] == 50
    assert headers["Authorization"] == "Bearer SECRET-KEY"
    assert c.stats == {"requests": 1, "retries": 0, "prompt_tokens": 12, "completion_tokens": 3}


def test_429_honors_retry_after_then_succeeds():
    c, t, clock = client([(429, {"retry-after": "7"}, b"{}"), (200, {}, ok_body())])
    assert c.complete([{"role": "user", "content": "x"}]).text == "merhaba"
    assert clock.sleeps == [7.0] and c.stats["retries"] == 1 and c.stats["requests"] == 2


def test_5xx_exponential_backoff_and_giving_up_hides_key():
    c, _, clock = client([(500, {}, b"err")] * 3, max_retries=2)
    with pytest.raises(LLMError) as e:
        c.complete([{"role": "user", "content": "x"}])
    assert clock.sleeps == [1.0, 2.0]
    assert "SECRET-KEY" not in str(e.value) and "SECRET-KEY" not in repr(c)


def test_4xx_is_not_retried():
    c, _, clock = client([(402, {}, b'{"message": "subscription"}')])
    with pytest.raises(LLMError, match="402"):
        c.complete([{"role": "user", "content": "x"}])
    assert clock.sleeps == []


def test_extra_params_are_sent():
    c, t, _ = client([(200, {}, ok_body())], extra={"reasoning_effort": "low", "include_reasoning": False})
    c.complete([{"role": "user", "content": "x"}])
    assert t.calls[0][2]["reasoning_effort"] == "low" and t.calls[0][2]["include_reasoning"] is False


def test_fake_client_scripts_and_records():
    f = FakeLLMClient(['{"x": 1}', RuntimeError("down")])
    assert isinstance(f, LLMClient)
    assert f.complete([{"role": "user", "content": "a"}], json_mode=True).text == '{"x": 1}'
    with pytest.raises(LLMError):
        f.complete([{"role": "user", "content": "b"}])
    assert len(f.calls) == 2 and f.calls[0]["json_mode"] is True and f.stats["requests"] == 2


def test_make_client(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "k")
    monkeypatch.delenv("LLM_MODEL", raising=False)
    c = make_client("groq")
    assert c.model == "qwen/qwen3.8-27b" and "k" not in repr(c)
    monkeypatch.delenv("GROQ_API_KEY")
    with pytest.raises(RuntimeError, match="GROQ_API_KEY"):
        make_client("groq")


@pytest.fixture
def clean_env(monkeypatch):
    for k in ("LLM_PROVIDER", "LLM_MODEL", "LLM_BASE_URL", "LLM_API_KEY", "OPENROUTER_API_KEY", "GEMINI_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("GROQ_API_KEY", "k")
    return monkeypatch


@pytest.mark.parametrize(("name", "key", "host"), [("openrouter", "OPENROUTER_API_KEY", "openrouter.ai"),
                                                   ("gemini", "GEMINI_API_KEY", "generativelanguage.googleapis.com")])
def test_ready_providers_need_only_their_key(clean_env, name, key, host):
    clean_env.setenv("LLM_PROVIDER", name)
    with pytest.raises(RuntimeError, match=key):
        make_client()
    clean_env.setenv(key, "SECRET-KEY")
    c = make_client()
    assert host in repr(c) and c.model == config.LLM_PROVIDERS[name]["default_model"] and "SECRET-KEY" not in repr(c)


def test_generic_endpoint_from_env(clean_env):
    clean_env.setenv("LLM_PROVIDER", "groq")  # .env.example'daki değer kalsa da genel uç kazanır
    clean_env.setenv("LLM_BASE_URL", "http://localhost:9/v1/")
    with pytest.raises(RuntimeError, match="LLM_MODEL"):
        make_client()
    clean_env.setenv("LLM_MODEL", "her-model")
    c = make_client()  # anahtar istemeyen yerel uçlar için LLM_API_KEY boş olabilir
    assert "http://localhost:9/v1/chat/completions" in repr(c) and c.model == "her-model"
    assert config.llm_provider() == "custom"


def test_llm_model_never_reaches_another_provider(clean_env):
    clean_env.setenv("LLM_MODEL", "baska/model")
    clean_env.setenv("GEMINI_API_KEY", "k")
    assert make_client().model == "baska/model"  # seçili sağlayıcı: groq
    assert make_client("gemini").model == config.LLM_PROVIDERS["gemini"]["default_model"]
    clean_env.setenv("LLM_MODEL", "qwen/qwen3.8-27b")  # sağlayıcı değişti, eski model satırı .env'de unutuldu
    clean_env.setenv("LLM_PROVIDER", "gemini")
    with pytest.raises(RuntimeError, match="LLM_MODEL.*groq"):
        make_client()


def test_ollama_native_request_keeps_long_prompts(clean_env):
    """Ollama'nın OpenAI uyumlu ucu bağlam boyunu almaz ve uzun istemi sessizce keser: yerel uç num_ctx ile çağrılır."""
    clean_env.setattr("recipe_assistant.llm._urllib_transport", t := Transport([(200, {}, json.dumps(
        {"message": {"content": '{"a": 1}'}, "prompt_eval_count": 9, "eval_count": 4, "done_reason": "length"}).encode())]))
    r = make_client("ollama").complete([{"role": "user", "content": "x"}], json_mode=True, max_tokens=50)
    url, headers, body, _ = t.calls[0]
    assert url.endswith(":11434/api/chat") and "Authorization" not in headers
    assert body["options"] == {"num_ctx": 8192, "num_predict": 50, "temperature": 0.0}
    assert body["format"] == "json" and body["stream"] is False and body["think"] is False
    assert (r.text, r.prompt_tokens, r.completion_tokens, r.truncated) == ('{"a": 1}', 9, 4, True)


def test_ollama_broken_body_is_llm_error(clean_env):
    clean_env.setattr("recipe_assistant.llm._urllib_transport", Transport([(200, {}, b"<html>")]))
    with pytest.raises(LLMError, match="geçersiz yanıt"):
        make_client("ollama").complete([{"role": "user", "content": "x"}])


def test_missing_key_does_not_garble_errors():
    t = Transport([(400, {}, b"model yok")])
    with pytest.raises(LLMError, match="HTTP 400: model yok"):
        ChatAPIClient("http://x/v1", "", "m", transport=t).complete([{"role": "user", "content": "x"}])


def test_turn_usage_collects_only_this_turn():
    c, _, _ = client([(200, {}, ok_body(pt=10, ct=5)), (200, {}, ok_body(pt=1, ct=2))])
    c.complete([{"role": "user", "content": "tur dışı"}])
    with collect_usage() as used:
        c.complete([{"role": "user", "content": "x"}])
    assert [(u.prompt_tokens, u.completion_tokens) for u in used] == [(1, 2)]


def test_think_blocks_stripped_and_limiter_settles_actual_tokens():
    clock = Clock()
    rl = RateLimiter(rpm=0, tpm=1000, clock=clock.now, sleep=clock.sleep)
    t = Transport([(200, {}, ok_body("<think>uzun düşünce</think> cevap", 50, 10))])
    c = ChatAPIClient("https://x/v1", "k", "m", transport=t, limiter=rl, clock=clock.now, sleep=clock.sleep)
    assert c.complete([{"role": "user", "content": "x"}], max_tokens=900).text == "cevap"
    rl.acquire(900)  # tahmin 900+ idi ama gerçek 60 token yazıldı: beklemeden geçer
    assert clock.sleeps == []


def test_max_wait_raises_instead_of_long_429_wait():
    c, _, clock = client([(429, {"retry-after": "864"}, b"{}")], max_wait_s=20)
    with pytest.raises(LLMError, match="sınırını aşıyor"):
        c.complete([{"role": "user", "content": "x"}])
    assert clock.sleeps == []


def test_max_wait_limits_rate_limiter_wait():
    clock = Clock()
    rl = RateLimiter(rpm=1, tpm=0, clock=clock.now, sleep=clock.sleep)
    rl.acquire(1)
    with pytest.raises(LLMError):
        rl.acquire(1, max_wait=20)  # 60 sn beklemek gerekirdi
    assert rl.acquire(1) == 60 and clock.t == 60  # sınırsız çağrı eskisi gibi bekler (CLI/değerlendirme)


def test_response_cut_at_token_limit_is_marked():
    cut = json.dumps({"choices": [{"message": {"content": "yarım"}, "finish_reason": "length"}]}).encode()
    c, _, _ = client([(200, {}, cut), (200, {}, ok_body("tam"))])
    ask = [{"role": "user", "content": "x"}]
    assert c.complete(ask).truncated is True and c.complete(ask).truncated is False
