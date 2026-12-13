"""Puertos secundarios de BC-4 (Agente Defensa de Glosas, Repositorio y Audit Log)."""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable

from audita_ips.bc3_preauditoria.domain.models import DictamenPreAuditoria
from audita_ips.bc4_glosas.domain.models import BorradorDefensaGlosa, ExpedienteGlosa


@runtime_checkable
class GlosaDefenseAgentPort(Protocol):
    """Puerto del Agente Defensa de Glosas (LangGraph o Fallback Determinista)."""

    def draft_defense(
        self,
        *,
        expediente: ExpedienteGlosa,
        dictamen_previo: DictamenPreAuditoria | None,
        correlation_id: str,
    ) -> BorradorDefensaGlosa: ...


@runtime_checkable
class GlosaRepositoryPort(Protocol):
    """Puerto de persistencia de expedientes de glosa."""

    def save_expediente(self, expediente: ExpedienteGlosa) -> None: ...
    def get_expediente(self, expediente_id: str) -> ExpedienteGlosa | None: ...
    def list_expedientes(self) -> list[ExpedienteGlosa]: ...


@runtime_checkable
class AuditLogPort(Protocol):
    """Bitácora inmutable append-only (cero PII) para trazabilidad HITL."""

    def append(
        self,
        *,
        correlation_id: str,
        actor_role: str,
        actor_id: str,
        bounded_context: str,
        accion: str,
        entidad_id: str,
        metadata_sin_pii: dict[str, Any],
    ) -> None: ...

    def list_entries(self, entidad_id: str | None = None) -> list[dict[str, Any]]: ...
