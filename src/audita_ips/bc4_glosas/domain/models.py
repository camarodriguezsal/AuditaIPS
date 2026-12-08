"""Modelos de dominio puros para BC-4 Defensa de Glosas y HITL."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from decimal import Decimal
from enum import StrEnum

from audita_ips.bc2_conocimiento.domain.models import CitaVerificada


class PrioridadSla(StrEnum):
    NORMAL = "NORMAL"
    CRITICA_SLA = "CRITICA_SLA"
    VENCIDA = "VENCIDA"


class EstadoGlosa(StrEnum):
    RADICADA = "RADICADA"
    PENDIENTE_APROBACION_HITL = "PENDIENTE_APROBACION_HITL"
    ENVIADA_A_EPS = "ENVIADA_A_EPS"


class CodigoRespuestaGlosa(StrEnum):
    RS01 = "RS01"  # Glosa aceptada totalmente
    RS02 = "RS02"  # Glosa aceptada parcialmente
    RS03 = "RS03"  # Glosa objetada / rechazada totalmente


@dataclass(frozen=True)
class CalendarDeadlineResult:
    """Resultado determinístico de mcp-co-calendar (Ley 1438/2011 art. 57 + Ley Emiliani)."""

    fecha_notificacion: date
    fecha_limite_legal: date
    reference_date: date
    dias_habiles_restantes: int
    prioridad_sla: PrioridadSla
    festivos_en_ventana: tuple[str, ...] = ()


@dataclass(frozen=True)
class BorradorDefensaGlosa:
    """Resultado del agente de defensa de glosas (o fallback determinista)."""

    codigo_respuesta: CodigoRespuestaGlosa
    valor_aceptado: Decimal
    valor_objetado: Decimal
    borrador_tecnico: str
    citas: tuple[CitaVerificada, ...]
    strategy: str
    blocked_ungrounded_count: int = 0


@dataclass(frozen=True)
class ExpedienteGlosa:
    """Agregado raíz de BC-4 con invariantes contables y compuerta HITL."""

    expediente_id: str
    paquete_id: str
    numero_factura: str
    codigo_glosa: str
    descripcion_glosa: str
    valor_glosado: Decimal
    fecha_notificacion: date
    fecha_limite_legal: date
    dias_habiles_restantes: int
    prioridad_sla: PrioridadSla
    estado: EstadoGlosa
    valor_aceptado: Decimal = Decimal("0")
    valor_objetado: Decimal = Decimal("0")
    codigo_respuesta: CodigoRespuestaGlosa | None = None
    borrador_tecnico: str = ""
    citas: tuple[CitaVerificada, ...] = ()
    strategy: str = ""
    aprobado_por_auditor: str | None = None
    firma_hash: str | None = None
    oficio_oficial_final: str | None = None
    aprobado_at: str | None = None
    created_at: str = field(default_factory=lambda: datetime.now(UTC).isoformat())
