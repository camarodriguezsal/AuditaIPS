"""Circuit Breaker determinístico para resiliencia LLM/MCP (NFR-06, ADR-004)."""

from __future__ import annotations

import time
from collections import deque


class CircuitBreaker:
    """Circuit breaker de ventana deslizante (umbral 50% en 30s por defecto)."""

    def __init__(
        self,
        *,
        failure_threshold: float = 0.5,
        window_seconds: float = 30.0,
        min_calls: int = 3,
        clock=time.monotonic,
    ) -> None:
        self._failure_threshold = failure_threshold
        self._window_seconds = window_seconds
        self._min_calls = min_calls
        self._clock = clock
        self._events: deque[tuple[float, bool]] = deque()

    def _prune(self, now: float) -> None:
        cutoff = now - self._window_seconds
        while self._events and self._events[0][0] < cutoff:
            self._events.popleft()

    def record_success(self) -> None:
        now = self._clock()
        self._prune(now)
        self._events.append((now, True))

    def record_failure(self) -> None:
        now = self._clock()
        self._prune(now)
        self._events.append((now, False))

    def is_open(self) -> bool:
        now = self._clock()
        self._prune(now)
        total = len(self._events)
        if total < self._min_calls:
            return False
        failures = sum(1 for _, ok in self._events if not ok)
        return (failures / total) >= self._failure_threshold

    def reset(self) -> None:
        self._events.clear()
