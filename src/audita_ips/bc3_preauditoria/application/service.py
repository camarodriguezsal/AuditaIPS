"""Caso de uso principal de BC-3: Pre-Auditoría Pre-Radicación (RF-05, RF-06, RF-07)."""

from __future__ import annotations

from datetime import date
from uuid import uuid4

from audita_ips.bc1_ingesta.application.service import IngestaService
from audita_ips.bc2_conocimiento.application.service import ConocimientoService
from audita_ips.bc3_preauditoria.application.ports import (
    PreAuditAgentPort,
    PreAuditRepositoryPort,
)
from audita_ips.bc3_preauditoria.domain.models import DictamenPreAuditoria
from audita_ips.shared.errors import NotFoundError
from audita_ips.shared.events import DomainEvent, EventBusPort
from audita_ips.shared.logging import get_logger, log_event

_logger = get_logger("audita_ips.bc3_preauditoria")


class PreAuditService:
    """Coordina la pre-auditoría de paquetes anonimizados delegando en PreAuditAgentPort."""

    def __init__(
        self,
        *,
        ingesta_service: IngestaService,
        conocimiento_service: ConocimientoService,
        agent: PreAuditAgentPort,
        dictamen_repo: PreAuditRepositoryPort,
        event_bus: EventBusPort,
    ) -> None:
        self._ingesta = ingesta_service
        self._conocimiento = conocimiento_service
        self._agent = agent
        self._repo = dictamen_repo
        self._event_bus = event_bus

    def run_pre_audit(
        self,
        paquete_id: str,
        *,
        reference_date: date | None = None,
        correlation_id: str | None = None,
    ) -> DictamenPreAuditoria:
        corr_id = correlation_id or f"CORR-{uuid4().hex[:10].upper()}"
        paquete = self._ingesta.get_paquete(paquete_id)
        acuerdo = self._conocimiento.get_active_acuerdo(
            paquete.nit_eps,
            on_date=reference_date or date.today(),
        )
        dictamen = self._agent.evaluate_package(
            paquete=paquete,
            acuerdo=acuerdo,
            correlation_id=corr_id,
        )
        self._repo.save_dictamen(dictamen)

        self._event_bus.publish(
            DomainEvent(
                event_name="DictamenPreAuditoriaEmitido",
                bounded_context="BC-3",
                correlation_id=corr_id,
                payload={
                    "dictamen_id": dictamen.dictamen_id,
                    "paquete_id": dictamen.paquete_id,
                    "estado_dictamen": dictamen.estado.value,
                    "puntaje_riesgo": dictamen.puntaje_riesgo,
                    "strategy": dictamen.strategy,
                    "hallazgos_count": len(dictamen.hallazgos),
                    "blocked_ungrounded_count": dictamen.blocked_ungrounded_count,
                },
            )
        )
        log_event(
            _logger,
            "pre_audit_dictamen_emitted",
            correlation_id=corr_id,
            bounded_context="BC-3",
            dictamen_id=dictamen.dictamen_id,
            estado=dictamen.estado.value,
            strategy=dictamen.strategy,
            blocked_ungrounded=dictamen.blocked_ungrounded_count,
        )
        return dictamen

    def get_dictamen(self, dictamen_id: str) -> DictamenPreAuditoria:
        dictamen = self._repo.get_dictamen(dictamen_id)
        if dictamen is None:
            raise NotFoundError(f"Dictamen '{dictamen_id}' no encontrado.")
        return dictamen

    def get_latest_by_paquete(self, paquete_id: str) -> DictamenPreAuditoria | None:
        return self._repo.get_latest_by_paquete(paquete_id)
