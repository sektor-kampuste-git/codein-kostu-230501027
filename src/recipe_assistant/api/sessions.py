"""Sohbet oturumları: `SessionStore` arayüzü ve bellek içi uygulama (yerel demo için)."""
from __future__ import annotations

import secrets
import threading
import time
from collections import OrderedDict
from collections.abc import Callable
from typing import Protocol, runtime_checkable

from recipe_assistant.llm.analysis import ConversationState


@runtime_checkable
class SessionStore(Protocol):
    """Oturum kimliği -> konuşma durumu. Çok süreçli dağıtımda (ör. Redis) aynı arayüzle değiştirilir."""

    def get_or_create(self, session_id: str | None) -> tuple[str, ConversationState]:
        """Geçerli oturumu döner; yoksa, süresi dolmuşsa ya da kimlik bilinmiyorsa yenisini oluşturur."""
        ...

    def get(self, session_id: str) -> ConversationState | None:
        """Geçerli oturumun durumu; yoksa ya da süresi dolmuşsa None (yeni oturum açılmaz)."""
        ...

    def reset(self, session_id: str) -> None:
        """Oturumu siler (yoksa bir şey yapmaz)."""
        ...


class InMemorySessionStore:
    """Bellek içi oturumlar: hareketsiz `ttl_s` saniyede dolar, `max_sessions` aşılınca en eski düşer.
    shortcut: tek süreçli bellek içi depo; birden çok işçi/sunucuda Redis gibi paylaşılan depo gerekir."""

    def __init__(self, ttl_s: float, max_sessions: int, clock: Callable[[], float] = time.monotonic) -> None:
        self.ttl_s, self.max_sessions, self._clock = ttl_s, max_sessions, clock
        self._items: OrderedDict[str, tuple[ConversationState, float]] = OrderedDict()
        self._lock = threading.Lock()

    def get_or_create(self, session_id: str | None) -> tuple[str, ConversationState]:
        """Geçerli oturumu döner ya da yenisini oluşturur (kimlik tahmin edilemez, 128 bit)."""
        now = self._clock()
        with self._lock:
            for sid in [s for s, (_, seen) in self._items.items() if now - seen > self.ttl_s]:
                del self._items[sid]
            if session_id in self._items:
                state = self._items.pop(session_id)[0]
            else:
                session_id, state = secrets.token_urlsafe(16), ConversationState()
                while len(self._items) >= self.max_sessions:
                    self._items.popitem(last=False)
            self._items[session_id] = (state, now)
            return session_id, state

    def get(self, session_id: str) -> ConversationState | None:
        """Geçerli oturumun durumu (son kullanım zamanı yenilenir); yoksa ya da süresi dolmuşsa None."""
        now = self._clock()
        with self._lock:
            item = self._items.get(session_id)
            if item is None or now - item[1] > self.ttl_s:
                return None
            self._items.move_to_end(session_id)
            self._items[session_id] = (item[0], now)
            return item[0]

    def reset(self, session_id: str) -> None:
        """Oturumu siler."""
        with self._lock:
            self._items.pop(session_id, None)
