"""Casos de uso de BC-4: Radicación (RF-08), Borrador (RF-09) y HITL (RF-10)."""

from __future__ import annotations

import hashlib
from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import uuid4

from audita_ips.bc1_ingesta.application.ports import PiiVaultPort
from audita_ips.bc1_ingesta.application.service import IngestaService
from audita_ips.bc3_preauditoria.application.service import PreAuditService
from audita_ips.bc4_glosas.application.ports import (
    AuditLogPort,
    GlosaDefenseAgentPort,
    GlosaRepositoryPort,
)
from audita_ips.bc4_glosas.domain.colombian_calendar import calculate_glosa_deadline
from audita_ips.bc4_glosas.domain.models import (
    EstadoGlosa,
    ExpedienteGlosa,
    PrioridadSla,
)
from audita_ips.shared.errors import AuthorizationError, NotFoundError, ValidationError
from audita_ips.shared.events import DomainEvent, EventBusPort
from audita_ips.shared.logging import get_logger, log_event

_logger = get_logger("audita_ips.bc4_glosas")


class GlosaService:
    """Orquesta plazos legales (15 días hábiles), defensa agéntica e invariantes HITL."""

    def __init__(
        self,
        *,
        ingesta_service: IngestaService,
        pre_audit_service: PreAuditService,
        defense_agent: GlosaDefenseAgentPort,
        glosa_repo: GlosaRepositoryPort,
        pii_vault: PiiVaultPort,
        audit_log: AuditLogPort,
        event_bus: EventBusPort,
    ) -> None:
        self._ingesta = ingesta_service
        self._pre_audit = pre_audit_service
        self._agent = defense_agent
        self._repo = glosa_repo
        self._pii_vault = pii_vault
        self._audit_log = audit_log
        self._event_bus = event_bus

    def register_glosa(
        self,
        *,
        paquete_id: str,
        codigo_glosa: str,
        descripcion_glosa: str,
        valor_glosado: Decimal,
        fecha_notificacion: date,
        reference_date: date | None = None,
        correlation_id: str | None = None,
    ) -> ExpedienteGlosa:
        corr_id = correlation_id or f"CORR-{uuid4().hex[:10].upper()}"
        if not codigo_glosa.strip():
            raise ValidationError("codigo_glosa es obligatorio.")
        if valor_glosado <= Decimal("0"):
            raise ValidationError("valor_glosado debe ser mayor que cero.")

        paquete = self._ingesta.get_paquete(paquete_id)
        deadline = calculate_glosa_deadline(
            fecha_notificacion,
            business_days=15,
            reference_date=reference_date,
        )

        expediente = ExpedienteGlosa(
            expediente_id=f"GLO-{uuid4().hex[:10].upper()}",
            paquete_id=paquete.paquete_id,
            numero_factura=paquete.numero_factura,
            codigo_glosa=codigo_glosa.strip().upper(),
            descripcion_glosa=descripcion_glosa.strip(),
            valor_glosado=valor_glosado,
            fecha_notificacion=fecha_notificacion,
            fecha_limite_legal=deadline.fecha_limite_legal,
            dias_habiles_restantes=deadline.dias_habiles_restantes,
            prioridad_sla=deadline.prioridad_sla,
            estado=EstadoGlosa.RADICADA,
        )
        self._repo.save_expediente(expediente)

        if expediente.prioridad_sla in (PrioridadSla.CRITICA_SLA, PrioridadSla.VENCIDA):
            self._event_bus.publish(
                DomainEvent(
                    event_name="GlosaVencimientoCritico",
                    bounded_context="BC-4",
                    correlation_id=corr_id,
                    payload={
                        "expediente_id": expediente.expediente_id,
                        "numero_factura": expediente.numero_factura,
                        "fecha_limite_legal": expediente.fecha_limite_legal.isoformat(),
                        "dias_habiles_restantes": expediente.dias_habiles_restantes,
                        "prioridad_sla": expediente.prioridad_sla.value,
                    },
                )
            )
            log_event(
                _logger,
                "glosa_critical_sla_alert",
                correlation_id=corr_id,
                bounded_context="BC-4",
                expediente_id=expediente.expediente_id,
                dias_habiles_restantes=expediente.dias_habiles_restantes,
            )

        return expediente

    def generate_defense_draft(
        self,
        expediente_id: str,
        *,
        correlation_id: str | None = None,
    ) -> ExpedienteGlosa:
        corr_id = correlation_id or f"CORR-{uuid4().hex[:10].upper()}"
        expediente = self.get_expediente(expediente_id)
        dictamen_previo = self._pre_audit.get_latest_by_paquete(expediente.paquete_id)

        borrador = self._agent.draft_defense(
            expediente=expediente,
            dictamen_previo=dictamen_previo,
            correlation_id=corr_id,
        )

        # Invariante contable innegociable (Constitución §1.4 / RF-09)
        if borrador.valor_aceptado + borrador.valor_objetado != expediente.valor_glosado:
            raise ValidationError(
                "Violación de invariante contable: valorAceptado + valorObjetado != valorGlosado.",
                details={
                    "valor_aceptado": str(borrador.valor_aceptado),
                    "valor_objetado": str(borrador.valor_objetado),
                    "valor_glosado": str(expediente.valor_glosado),
                },
            )
        if not borrador.citas:
            raise ValidationError(
                "Guardrail NFR-08: todo borrador de glosa debe incluir al menos una CitaVerificada."
            )

        updated = replace(
            expediente,
            valor_aceptado=borrador.valor_aceptado,
            valor_objetado=borrador.valor_objetado,
            codigo_respuesta=borrador.codigo_respuesta,
            borrador_tecnico=borrador.borrador_tecnico,
            citas=borrador.citas,
            strategy=borrador.strategy,
            estado=EstadoGlosa.PENDIENTE_APROBACION_HITL,
        )
        self._repo.save_expediente(updated)
        return updated

    def approve_and_export(
        self,
        expediente_id: str,
        *,
        actor_role: str,
        actor_id: str,
        correlation_id: str | None = None,
    ) -> ExpedienteGlosa:
        """Compuerta HITL obligatoria (RF-10): solo AUDITOR_MEDICO puede aprobar y exportar."""
        corr_id = correlation_id or f"CORR-{uuid4().hex[:10].upper()}"
        if actor_role.strip().upper() != "AUDITOR_MEDICO":
            raise AuthorizationError(
                "Compuerta HITL (RF-10): únicamente un usuario con rol AUDITOR_MEDICO "
                "puede aprobar y emitir respuestas de glosa hacia la EPS."
            )
        if not actor_id.strip():
            raise ValidationError("actor_id del auditor médico es obligatorio para firma.")

        expediente = self.get_expediente(expediente_id)
        if expediente.estado != EstadoGlosa.PENDIENTE_APROBACION_HITL:
            raise ValidationError(
                f"El expediente '{expediente_id}' debe estar en PENDIENTE_APROBACION_HITL "
                f"(estado actual: {expediente.estado.value})."
            )
        if expediente.valor_aceptado + expediente.valor_objetado != expediente.valor_glosado:
            raise ValidationError("Invariante contable inválida antes de aprobación HITL.")

        # Des-pseudonimización controlada únicamente al exportar el oficio final oficial
        oficio_final = self._pii_vault.depseudonymize_text(
            expediente.paquete_id,
            expediente.borrador_tecnico,
        )
        now_iso = datetime.now(UTC).isoformat()
        signature_seed = (
            f"{expediente.expediente_id}|{expediente.numero_factura}|"
            f"{actor_id}|{expediente.valor_aceptado}|{expediente.valor_objetado}|{now_iso}"
        )
        firma_hash = hashlib.sha256(signature_seed.encode("utf-8")).hexdigest()

        approved = replace(
            expediente,
            estado=EstadoGlosa.ENVIADA_A_EPS,
            aprobado_por_auditor=actor_id.strip(),
            firma_hash=firma_hash,
            oficio_oficial_final=oficio_final,
            aprobado_at=now_iso,
        )
        self._repo.save_expediente(approved)

        self._audit_log.append(
            correlation_id=corr_id,
            actor_role="AUDITOR_MEDICO",
            actor_id=actor_id.strip(),
            bounded_context="BC-4",
            accion="APROBAR_Y_EMITIR_GLOSA_HITL",
            entidad_id=approved.expediente_id,
            metadata_sin_pii={
                "numero_factura": approved.numero_factura,
                "codigo_respuesta": approved.codigo_respuesta.value
                if approved.codigo_respuesta
                else None,
                "firma_hash": firma_hash,
                "strategy": approved.strategy,
            },
        )
        log_event(
            _logger,
            "glosa_approved_hitl_and_emitted",
            correlation_id=corr_id,
            bounded_context="BC-4",
            expediente_id=approved.expediente_id,
            firma_hash=firma_hash[:16],
        )
        return approved

    def get_expediente(self, expediente_id: str) -> ExpedienteGlosa:
        expediente = self._repo.get_expediente(expediente_id)
        if expediente is None:
            raise NotFoundError(f"Expediente de glosa '{expediente_id}' no encontrado.")
        return expediente
