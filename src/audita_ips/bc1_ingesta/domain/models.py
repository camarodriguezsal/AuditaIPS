"""Modelos de dominio puros para BC-1 Ingesta y Privacidad (ADR-001)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any


class EstadoPaquete(StrEnum):
    ANONIMIZADO_LISTO = "ANONIMIZADO_LISTO"
    RECHAZADO_RIPS = "RECHAZADO_RIPS"
    BLOQUEADO_PII = "BLOQUEADO_PII"


@dataclass(frozen=True)
class RipsValidationResult:
    """Resultado determinístico de validación estructural RIPS JSON (Res. 2275/2023)."""

    is_valid: bool
    errors: tuple[str, ...] = ()
    procedimientos_count: int = 0
    diagnosticos_count: int = 0


@dataclass(frozen=True)
class AnonymizationOutcome:
    """Resultado del doble pase de pseudonimización PII/PHI."""

    anonymized_text: str
    token_map: dict[str, tuple[str, str]]  # token -> (categoria_pii, valor_original)
    residual_leaks: tuple[str, ...] = ()

    @property
    def is_clean(self) -> bool:
        return len(self.residual_leaks) == 0


@dataclass(frozen=True)
class PaqueteFacturacion:
    """Agregado raíz de BC-1 persistido exclusivamente en forma pseudonimizada."""

    paquete_id: str
    numero_factura: str
    nit_ips: str
    nit_eps: str
    modalidad_atencion: str
    estado: EstadoPaquete
    rips_anonimizado: dict[str, Any]
    epicrisis_anonimizada: str
    soportes_adjuntos: tuple[str, ...] = ()
    tokens_protegidos: tuple[str, ...] = ()
    created_at: str = field(default_factory=lambda: datetime.now(UTC).isoformat())
