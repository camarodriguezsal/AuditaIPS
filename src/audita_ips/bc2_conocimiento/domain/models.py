"""Modelos de dominio puros para BC-2 (Acuerdos de Voluntades y Normativa RAG)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import StrEnum


class RegimenSalud(StrEnum):
    CONTRIBUTIVO = "CONTRIBUTIVO"
    SUBSIDIADO = "SUBSIDIADO"


class ManualTarifario(StrEnum):
    SOAT_UVT = "SOAT_UVT"
    ISS_2001 = "ISS_2001"
    PROPIO = "PROPIO"


@dataclass(frozen=True)
class AcuerdoVoluntades:
    """Agregado raíz de BC-2: Acuerdo contractual IPS-EPS versionado sin solapamientos."""

    acuerdo_id: str
    nit_eps: str
    nombre_eps: str
    regimen: RegimenSalud
    manual_tarifario: ManualTarifario
    factor_porcentaje: Decimal  # Ej: 1.00 (pleno), 0.90 (ISS -10%), 1.30 (ISS +30%)
    vigencia_inicio: date
    vigencia_fin: date
    version: int = 1

    def overlaps_with(self, other: AcuerdoVoluntades) -> bool:
        """Verifica si dos vigencias contractuales se solapan para la misma EPS y régimen."""
        if self.nit_eps != other.nit_eps or self.regimen != other.regimen:
            return False
        return self.vigencia_inicio <= other.vigencia_fin and other.vigencia_inicio <= self.vigencia_fin


@dataclass(frozen=True)
class NormativeChunk:
    """Fragmento normativo o contractual indexado con metadatos de trazabilidad exacta."""

    chunk_id: str
    fuente: str
    articulo: str
    numeral: str
    contenido: str
    vigencia_desde: date
    modalidades: tuple[str, ...] = ()
    codigos_glosa: tuple[str, ...] = ()


@dataclass(frozen=True)
class CitaVerificada:
    """Objeto de valor obligatorio en todo hallazgo de BC-3 y argumento de BC-4 (NFR-08)."""

    chunk_id: str
    fuente: str
    articulo: str
    numeral: str
    extracto: str
    score: float = 1.0
