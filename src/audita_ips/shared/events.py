"""Bus de eventos de dominio desacoplado (ADR-005) y registro de auditoría."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Protocol, runtime_checkable
from uuid import uuid4


@dataclass(frozen=True)
class DomainEvent:
    """Evento inmutable de dominio libre de PII."""

    event_name: str
    bounded_context: str
    correlation_id: str
    payload: dict[str, Any]
    event_id: str = field(default_factory=lambda: f"EVT-{uuid4().hex[:12].upper()}")
    occurred_at: str = field(default_factory=lambda: datetime.now(UTC).isoformat())


EventHandler = Callable[[DomainEvent], None]


@runtime_checkable
class EventBusPort(Protocol):
    """Puerto del bus de eventos inter-contextos (ADR-005)."""

    def publish(self, event: DomainEvent) -> None: ...
    def subscribe(self, event_name: str, handler: EventHandler) -> None: ...
    def list_events(self, event_name: str | None = None) -> list[DomainEvent]: ...


class InMemoryEventBus:
    """Implementación in-process tipada y auditable del bus de eventos."""

    def __init__(self) -> None:
        self._subscribers: dict[str, list[EventHandler]] = defaultdict(list)
        self._history: list[DomainEvent] = []

    def subscribe(self, event_name: str, handler: EventHandler) -> None:
        self._subscribers[event_name].append(handler)

    def publish(self, event: DomainEvent) -> None:
        self._history.append(event)
        for handler in self._subscribers.get(event.event_name, []):
            handler(event)

    def list_events(self, event_name: str | None = None) -> list[DomainEvent]:
        if event_name is None:
            return list(self._history)
        return [ev for ev in self._history if ev.event_name == event_name]
