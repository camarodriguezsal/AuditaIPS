"""Esquemas Pydantic de entrada/salida de la API REST de AuditaIPS."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, Field


class IngestPackageRequest(BaseModel):
    nit_eps: str = Field(..., min_length=5)
    modalidad_atencion: str = Field(..., description="URGENCIAS, CIRUGIA, CONSULTA, AYUDAS_DIAGNOSTICAS")
    rips_payload: dict[str, Any]
    epicrisis_texto: str = Field(..., min_length=1)
    soportes_adjuntos: list[str] = Field(default_factory=list)


class RegisterAcuerdoRequest(BaseModel):
    nit_eps: str = Field(..., min_length=5)
    nombre_eps: str = Field(..., min_length=2)
    regimen: str = Field(..., description="CONTRIBUTIVO o SUBSIDIADO")
    manual_tarifario: str = Field(..., description="SOAT_UVT, ISS_2001 o PROPIO")
    factor_porcentaje: Decimal = Field(default=Decimal("1.00"), gt=0)
    vigencia_inicio: date
    vigencia_fin: date


class RunPreAuditRequest(BaseModel):
    paquete_id: str = Field(..., min_length=3)
    reference_date: date | None = None


class RegisterGlosaRequest(BaseModel):
    paquete_id: str = Field(..., min_length=3)
    codigo_glosa: str = Field(..., min_length=2)
    descripcion_glosa: str = Field(..., min_length=3)
    valor_glosado: Decimal = Field(..., gt=0)
    fecha_notificacion: date
    reference_date: date | None = None
