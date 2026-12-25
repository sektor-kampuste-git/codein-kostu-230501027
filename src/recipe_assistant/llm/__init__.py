"""LLM katmanı: `LLMClient` protokolü, OpenAI uyumlu sohbet istemcisi, hız sınırlayıcı ve testler için
`FakeLLMClient`.

Sağlayıcı SDK'ları yerine standart kütüphane (`urllib`) kullanılır: sağlayıcılar aynı OpenAI uyumlu `/chat/completions`
uç noktasını sunuyor, tek bir küçük istemci hepsini karşılıyor ve yeni bağımlılık gerekmiyor. Ollama kendi ucuyla çağrılır.
Zaman aşımı, 429'da `retry-after`'a uyma, 5xx'te üstel geri çekilme ve istemci tarafı RPM/TPM sınırlaması buradadır.
"""
from __future__ import annotations

import json
import logging
import re
import threading
import time
import urllib.error
import urllib.request
from collections import deque
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from typing import Any, Protocol, runtime_checkable

from recipe_assistant import config

__all__ = ["LLMClient", "LLMResponse", "LLMError", "ChatAPIClient", "RateLimiter", "FakeLLMClient", "collect_usage",
           "make_client"]

log = logging.getLogger(__name__)
Message = dict[str, str]
USER_AGENT = "recipe-assistant/0.3 (+urllib)"
THINK_RE = re.compile(r"<think>.*?</think>", re.DOTALL)  # bazı modeller akıl yürütmeyi içeriğe yazar
Transport = Callable[[str, dict[str, str], bytes, float], tuple[int, dict[str, str], bytes]]


class LLMError(RuntimeError):
    """LLM çağrısı başarısız (ağ, kota, geçersiz yanıt). Mesajlar API anahtarı içermez."""


@dataclass
class LLMResponse:
    """Tek bir tamamlamanın metni ve token kullanımı."""

    text: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    latency_s: float = 0.0
    truncated: bool = False  # yanıt `max_tokens` sınırında kesildi


_USAGE: ContextVar[list[LLMResponse] | None] = ContextVar("llm_usage", default=None)


@contextmanager
def collect_usage() -> Iterator[list[LLMResponse]]:
    """Blok içinde bu iş parçacığında tamamlanan LLM yanıtlarını toplar; eşzamanlı turların tokenları karışmaz."""
    used: list[LLMResponse] = []
    token = _USAGE.set(used)
    try:
        yield used
    finally:
        _USAGE.reset(token)


@runtime_checkable
class LLMClient(Protocol):
    """Sohbet tamamlama arayüzü. Somut sağlayıcı dışarıdan enjekte edilir."""

    model: str
    stats: dict[str, int]

    def complete(self, messages: Sequence[Message], *, json_mode: bool = False, max_tokens: int = 512,
                 temperature: float = 0.0) -> LLMResponse:
        """Mesajlardan bir yanıt üretir; `json_mode` geçerli bir JSON nesnesi ister."""
        ...


class RateLimiter:
    """Kayan 60 sn pencerede istek (RPM) ve token (TPM) sınırı; 0 = sınırsız. Saat/uyku testte enjekte edilir."""

    def __init__(self, rpm: int, tpm: int, clock: Callable[[], float] = time.monotonic,
                 sleep: Callable[[float], None] = time.sleep) -> None:
        self.rpm, self.tpm, self._clock, self._sleep = rpm, tpm, clock, sleep
        self._events: deque[tuple[float, int]] = deque()
        self._lock = threading.Lock()  # web API'de eşzamanlı istekler aynı pencereyi paylaşır

    def acquire(self, tokens: int, max_wait: float | None = None) -> float:
        """Sınır aşılacaksa pencere boşalana kadar bekler, sonra isteği kaydeder; beklenen süreyi döner.
        `max_wait` verilirse toplam bekleme onu aşacaksa beklemeden `LLMError` fırlatır (web demosu için)."""
        waited = 0.0
        while True:
            with self._lock:
                wait = self._try(tokens)
            if wait is None:
                return waited
            if max_wait is not None and waited + wait > max_wait:
                raise LLMError(f"hız sınırı beklemesi {max_wait:.0f} sn sınırını aşıyor")
            self._sleep(wait)
            waited += wait

    def _try(self, tokens: int) -> float | None:
        """Sınır içindeyse isteği kaydeder (None); değilse beklenecek süre. Kilit altında çağrılır."""
        now = self._clock()
        while self._events and now - self._events[0][0] >= 60:
            self._events.popleft()
        over_r = self.rpm and len(self._events) >= self.rpm
        over_t = self.tpm and self._events and sum(t for _, t in self._events) + tokens > self.tpm
        if not (over_r or over_t):
            self._events.append((now, tokens))
            return None
        return max(0.05, 60 - (now - self._events[0][0]))

    def settle(self, tokens: int) -> None:
        """Son isteğin tahmini token sayısını gerçek kullanımla değiştirir (tahmin hep üst sınırdır)."""
        with self._lock:
            if self._events:
                self._events[-1] = (self._events[-1][0], tokens)


def _ollama_transport(url: str, headers: dict[str, str], body: bytes, timeout: float) -> tuple[int, dict, bytes]:
    """OpenAI biçimli isteği Ollama'nın yerel `/api/chat` ucuna çevirir. OpenAI uyumlu ucu bağlam boyunu almaz;
    varsayılan sınırı aşan istemin başı sessizce kesilirdi."""
    p = json.loads(body)
    native = {"model": p["model"], "messages": p["messages"], "stream": False, "think": False,
              "options": {"num_ctx": config.OLLAMA_NUM_CTX, "num_predict": p["max_tokens"], "temperature": p["temperature"]},
              **({"format": "json"} if "response_format" in p else {})}
    status, rh, data = _urllib_transport(url.replace("/v1/chat/completions", "/api/chat"), headers,
                                         json.dumps(native, ensure_ascii=False).encode("utf-8"), timeout)
    if status != 200:
        return status, rh, data
    try:
        d = json.loads(data)
        out = {"choices": [{"message": d["message"], "finish_reason": d.get("done_reason")}],
               "usage": {"prompt_tokens": d.get("prompt_eval_count", 0), "completion_tokens": d.get("eval_count", 0)}}
    except (ValueError, KeyError, TypeError):
        return status, rh, data  # beklenmeyen gövde: istemci `LLMError` üretir
    return status, rh, json.dumps(out).encode()


def _urllib_transport(url: str, headers: dict[str, str], body: bytes, timeout: float) -> tuple[int, dict, bytes]:
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:  # noqa: S310 (adres yalnızca yapılandırmadan gelir)
            return r.status, {k.lower(): v for k, v in r.headers.items()}, r.read()
    except urllib.error.HTTPError as e:
        return e.code, {k.lower(): v for k, v in (e.headers or {}).items()}, e.read()
    except (urllib.error.URLError, TimeoutError) as e:
        return 0, {}, str(e).encode()


class ChatAPIClient:
    """OpenAI uyumlu `/chat/completions` istemcisi. 429'da `retry-after` (yoksa üstel), 5xx/ağ hatasında üstel
    geri çekilme; diğer 4xx yeniden denenmez. `stats` istek, yeniden deneme ve token sayaçlarını tutar."""

    def __init__(self, base_url: str, api_key: str, model: str, *, timeout: float = config.LLM_TIMEOUT_S,
                 max_retries: int = config.LLM_MAX_RETRIES, limiter: RateLimiter | None = None,
                 extra: dict[str, Any] | None = None, transport: Transport = _urllib_transport,
                 clock: Callable[[], float] = time.monotonic, sleep: Callable[[float], None] = time.sleep,
                 max_wait_s: float | None = None) -> None:
        self.model = model
        self._max_wait = max_wait_s  # bir tamamlamada toplam bekleme üst sınırı (sınırlayıcı + 429); None = sınırsız
        self._url = base_url.rstrip("/") + "/chat/completions"
        self._key = api_key
        self._timeout, self._max_retries = timeout, max_retries
        self._limiter = limiter or RateLimiter(0, 0)
        self._extra = extra or {}
        self._transport, self._clock, self._sleep = transport, clock, sleep
        self.stats = {"requests": 0, "retries": 0, "prompt_tokens": 0, "completion_tokens": 0}

    def __repr__(self) -> str:
        return f"ChatAPIClient(url={self._url!r}, model={self.model!r})"

    def complete(self, messages: Sequence[Message], *, json_mode: bool = False, max_tokens: int = 512,
                 temperature: float = 0.0) -> LLMResponse:
        """Yanıt üretir; tüm denemeler başarısızsa `LLMError`."""
        payload: dict[str, Any] = {"model": self.model, "messages": list(messages), "max_tokens": max_tokens,
                                   "temperature": temperature, **self._extra}
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        # varsayılan 'Python-urllib' ajanı bazı CDN'lerde 403 alıyor
        headers = {"Content-Type": "application/json", "User-Agent": USER_AGENT}
        if self._key:
            headers["Authorization"] = f"Bearer {self._key}"
        est = len(body) // 3 + max_tokens  # kaba token tahmini (TPM sınırlayıcı için)
        last = ""
        waited = 0.0
        for attempt in range(self._max_retries + 1):
            left = None if self._max_wait is None else self._max_wait - waited
            waited += self._limiter.acquire(est, left)
            t0 = self._clock()
            self.stats["requests"] += 1
            status, rh, data = self._transport(self._url, headers, body, self._timeout)
            if status == 200:
                r = self._parse(data, self._clock() - t0)
                self._limiter.settle(r.prompt_tokens + r.completion_tokens or est)
                if (used := _USAGE.get()) is not None:
                    used.append(r)
                return r
            last = f"HTTP {status}: {data[:200].decode('utf-8', 'replace')}"
            if self._key:
                last = last.replace(self._key, "***")
            if status not in (0, 429) and status < 500 or attempt == self._max_retries:
                break
            wait = float(rh.get("retry-after", 0) or 0) if status == 429 else 0.0
            wait = wait or 2.0 ** attempt
            if self._max_wait is not None and waited + wait > self._max_wait:
                raise LLMError(f"HTTP {status}: bekleme ({wait:.0f} sn) {self._max_wait:.0f} sn sınırını aşıyor")
            log.warning("LLM yeniden deneme %d (%s), %.1f sn bekleniyor", attempt + 1, status, wait)
            self.stats["retries"] += 1
            self._sleep(wait)
            waited += wait
        raise LLMError(last)

    def _parse(self, data: bytes, latency: float) -> LLMResponse:
        try:
            d = json.loads(data)
            choice = d["choices"][0]
            text = THINK_RE.sub("", choice["message"].get("content") or "").strip()
            usage = d.get("usage") or {}
        except (ValueError, KeyError, IndexError, TypeError) as e:
            raise LLMError(f"geçersiz yanıt gövdesi: {e}") from None
        r = LLMResponse(text, int(usage.get("prompt_tokens", 0)), int(usage.get("completion_tokens", 0)), latency,
                        choice.get("finish_reason") == "length")
        self.stats["prompt_tokens"] += r.prompt_tokens
        self.stats["completion_tokens"] += r.completion_tokens
        return r


class FakeLLMClient:
    """Testler için: sırayla verilen yanıtları döner (str ya da `LLMResponse`) ya da hatayı fırlatır (Exception); ya da
    `responder(messages, json_mode)` fonksiyonunu çağırır. Çağrılar `calls` içinde tutulur."""

    def __init__(self, replies: Sequence[str | LLMResponse | Exception] = (),
                 responder: Callable[[Sequence[Message], bool], str] | None = None, model: str = "fake") -> None:
        self.model = model
        self._replies = list(replies)
        self._responder = responder
        self.calls: list[dict[str, Any]] = []
        self.stats = {"requests": 0, "retries": 0, "prompt_tokens": 0, "completion_tokens": 0}

    def complete(self, messages: Sequence[Message], *, json_mode: bool = False, max_tokens: int = 512,
                 temperature: float = 0.0) -> LLMResponse:
        """Sıradaki yanıtı döner; Exception ise `LLMError` olarak fırlatır."""
        self.calls.append({"messages": list(messages), "json_mode": json_mode, "max_tokens": max_tokens})
        self.stats["requests"] += 1
        reply = self._responder(messages, json_mode) if self._responder else self._replies.pop(0)
        if isinstance(reply, Exception):
            raise LLMError(str(reply))
        return reply if isinstance(reply, LLMResponse) else LLMResponse(reply)


def make_client(provider: str | None = None, model: str | None = None,
                max_wait_s: float | None = None) -> ChatAPIClient:
    """Ayarlardaki sağlayıcı için istemci kurar (anahtar `config.llm_api_key`).
    `max_wait_s`: bir çağrıda toplam bekleme/zaman aşımı üst sınırı (web demosu); None = CLI/değerlendirme davranışı."""
    name = provider or config.llm_provider()
    p = config.LLM_PROVIDERS[name]
    model = model or config.llm_model(name)
    # gpt-oss akıl yürütme modelidir: düşük çaba token bütçesini korur, akıl yürütme metni yanıta girmez.
    extra = {"reasoning_effort": "low", "include_reasoning": False} if "gpt-oss" in model else {}
    if name == "gemini":
        extra = {"reasoning_effort": "low"}  # Gemini 3'te akıl yürütme kapatılamıyor, token bütçesini yer
    if "openrouter.ai" in config.llm_base_url(name):
        if not model.endswith(":free"):
            raise RuntimeError(f"OpenRouter'da yalnızca ':free' ile biten ücretsiz modeller kullanılır, seçili model: {model}")
        extra = {"reasoning": {"enabled": False}}
    return ChatAPIClient(config.llm_base_url(name), config.llm_api_key(name), model, extra=extra,
                         transport=_ollama_transport if name == "ollama" else _urllib_transport,
                         limiter=RateLimiter(p["rpm"], p["tpm"]), max_wait_s=max_wait_s,
                         timeout=min(config.LLM_TIMEOUT_S, max_wait_s) if max_wait_s else config.LLM_TIMEOUT_S)
