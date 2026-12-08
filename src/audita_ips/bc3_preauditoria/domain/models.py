"""Modelos de dominio puros para BC-3 Pre-Auditoría."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal
from enum import StrEnum

from audita_ips.bc2_conocimiento.domain.models import CitaVerificada


class SeveridadHallazgo(StrEnum):
    CRITICA = "CRITICA"
    ALTA = "ALTA"
    MEDIA = "MEDIA"
    BAJA = "BAJA"


class EstadoDictamen(StrEnum):
    APROBADO = "APROBADO"
    OBSERVADO = "OBSERVADO"
    BLOQUEADO_PRE_RADICACION = "BLOQUEADO_PRE_RADICACION"


@dataclass(frozen=True)
class TariffCalculationResult:
    """Resultado determinístico exacto de mcp-tariff-catalog (Zero-Hallucination Math)."""

    cups_code: str
    descripcion_cups: str
    cups_valido: bool
    cie10_valido: bool
    manual_tarifario: str
    factor_porcentaje: Decimal
    tarifa_esperada_cop: Decimal
    valor_facturado_cop: Decimal
    desviacion_cop: Decimal
    tiene_desviacion: bool


@dataclass(frozen=True)
class HallazgoPreAuditoria:
    """Hallazgo individual de pre-auditoría obligatoriamente respaldado por CitaVerificada."""

    codigo_causal: str  # TA, SO, PE, AU, FA
    severidad: SeveridadHallazgo
    descripcion: str
    valor_impactado_cop: Decimal
    citas: tuple[CitaVerificada, ...]


@dataclass(frozen=True)
class DictamenPreAuditoria:
    """Agregado raíz de BC-3 emitido tras pre-auditoría agéntica o fallback determinista."""

    dictamen_id: str
    paquete_id: str
    estado: EstadoDictamen
    puntaje_riesgo: int  # 0..100
    strategy: str  # "langgraph_agent" | "deterministic_fallback"
    hallazgos: tuple[HallazgoPreAuditoria, ...]
    blocked_ungrounded_count: int = 0
    created_at: str = field(default_factory=lambda: datetime.now(UTC).isoformat())
