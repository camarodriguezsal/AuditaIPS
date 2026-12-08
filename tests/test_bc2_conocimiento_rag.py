"""Pruebas offline de BC-2: Acuerdos de Voluntades sin solapamiento y RAG Híbrido."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from audita_ips.adapters.outbound.factory import create_container
from audita_ips.shared.errors import ConflictError, ValidationError


def test_bc2_registra_acuerdo_y_rechaza_vigencia_solapada() -> None:
    ctx = create_container(force_in_memory=True, api_key_override="")

    acuerdo = ctx.conocimiento.register_acuerdo(
        nit_eps="800130907",
        nombre_eps="EPS Salud Total",
        regimen="CONTRIBUTIVO",
        manual_tarifario="ISS_2001",
        factor_porcentaje=Decimal("1.30"),
        vigencia_inicio=date(2026, 1, 1),
        vigencia_fin=date(2026, 12, 31),
    )
    assert acuerdo.version == 1

    # Solapamiento para misma EPS y régimen debe lanzar ConflictError (409)
    with pytest.raises(ConflictError):
        ctx.conocimiento.register_acuerdo(
            nit_eps="800130907",
            nombre_eps="EPS Salud Total",
            regimen="CONTRIBUTIVO",
            manual_tarifario="SOAT_UVT",
            factor_porcentaje=Decimal("1.00"),
            vigencia_inicio=date(2026, 6, 1),
            vigencia_fin=date(2027, 5, 31),
        )

    # Régimen distinto (SUBSIDIADO) sí se permite
    sub = ctx.conocimiento.register_acuerdo(
        nit_eps="800130907",
        nombre_eps="EPS Salud Total",
        regimen="SUBSIDIADO",
        manual_tarifario="SOAT_UVT",
        factor_porcentaje=Decimal("0.95"),
        vigencia_inicio=date(2026, 1, 1),
        vigencia_fin=date(2026, 12, 31),
    )
    assert sub.acuerdo_id != acuerdo.acuerdo_id


def test_bc2_rag_hibrido_recupera_citas_res_2284_y_ley_1438() -> None:
    ctx = create_container(force_in_memory=True, api_key_override="")

    citas_urg = ctx.conocimiento.search_normativa(
        "soportes obligatorios urgencias epicrisis",
        modalidad="URGENCIAS",
    )
    assert len(citas_urg) >= 1
    assert citas_urg[0].chunk_id == "RES2284-ANEXO1-SOPORTES-URG"

    citas_glosa = ctx.conocimiento.search_normativa(
        "plazo 15 dias habiles respuesta glosa RS03",
        codigo_glosa="RS03",
    )
    assert any(c.chunk_id == "LEY1438-ART57-PLAZO-15D" for c in citas_glosa)

    with pytest.raises(ValidationError):
        ctx.conocimiento.search_normativa("   ")
