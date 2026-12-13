"""Esquemas Pydantic de entrada/salida de la API REST de AuditaIPS con límites OWASP (V4)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, Field


class IngestPackageRequest(BaseModel):
    nit_eps: str = Field(..., min_length=5, max_length=32)
    modalidad_atencion: str = Field(
        ...,
        min_length=3,
        max_length=40,
        description="URGENCIAS, CIRUGIA, CONSULTA, AYUDAS_DIAGNOSTICAS",
    )
    rips_payload: dict[str, Any]
    epicrisis_texto: str = Field(..., min_length=1, max_length=8000)
    soportes_adjuntos: list[str] = Field(default_factory=list, max_length=30)


class RegisterAcuerdoRequest(BaseModel):
    nit_eps: str = Field(..., min_length=5, max_length=32)
    nombre_eps: str = Field(..., min_length=2, max_length=120)
    regimen: str = Field(..., min_length=3, max_length=32, description="CONTRIBUTIVO o SUBSIDIADO")
    manual_tarifario: str = Field(..., min_length=3, max_length=32, description="SOAT_UVT, ISS_2001 o PROPIO")
    factor_porcentaje: Decimal = Field(default=Decimal("1.00"), gt=0)
    vigencia_inicio: date
    vigencia_fin: date


class RunPreAuditRequest(BaseModel):
    paquete_id: str = Field(..., min_length=3, max_length=64)
    reference_date: date | None = None


class RegisterGlosaRequest(BaseModel):
    paquete_id: str = Field(..., min_length=3, max_length=64)
    codigo_glosa: str = Field(..., min_length=2, max_length=16)
    descripcion_glosa: str = Field(..., min_length=3, max_length=2000)
    valor_glosado: Decimal = Field(..., gt=0)
    fecha_notificacion: date
    reference_date: date | None = None
