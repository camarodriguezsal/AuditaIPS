"""Puertos secundarios de BC-3 (Agente Pre-Auditor y Repositorio de Dictámenes)."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from audita_ips.bc1_ingesta.domain.models import PaqueteFacturacion
from audita_ips.bc2_conocimiento.domain.models import AcuerdoVoluntades
from audita_ips.bc3_preauditoria.domain.models import DictamenPreAuditoria


@runtime_checkable
class PreAuditAgentPort(Protocol):
    """Puerto del Agente Pre-Auditor (LangGraph o Fallback Determinista)."""

    def evaluate_package(
        self,
        *,
        paquete: PaqueteFacturacion,
        acuerdo: AcuerdoVoluntades | None,
        correlation_id: str,
    ) -> DictamenPreAuditoria: ...


@runtime_checkable
class PreAuditRepositoryPort(Protocol):
    """Puerto de persistencia de dictámenes de pre-auditoría."""

    def save_dictamen(self, dictamen: DictamenPreAuditoria) -> None: ...
    def get_dictamen(self, dictamen_id: str) -> DictamenPreAuditoria | None: ...
    def get_latest_by_paquete(self, paquete_id: str) -> DictamenPreAuditoria | None: ...
