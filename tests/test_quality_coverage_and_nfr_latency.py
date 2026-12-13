"""Pruebas de casos borde reales (qa-test-auditor) y verificación cuantitativa P95/P99 (NFR-01..03)."""

from __future__ import annotations

import time
from datetime import date
from decimal import Decimal

import pytest

from audita_ips.adapters.inbound import mcp_server
from audita_ips.adapters.outbound.factory import create_container
from audita_ips.bc1_ingesta.domain.rips_validator import validate_rips_json
from audita_ips.bc2_conocimiento.domain.models import ManualTarifario
from audita_ips.bc3_preauditoria.domain.tariff_catalog import calculate_tariff_deterministic
from audita_ips.bc4_glosas.domain.colombian_calendar import (
    calculate_glosa_deadline,
    is_colombian_business_day,
)
from audita_ips.bc4_glosas.domain.models import PrioridadSla
from audita_ips.shared.errors import NotFoundError, ValidationError
from audita_ips.shared.resilience import CircuitBreaker
from tests.test_bc1_ingesta_privacy import sample_rips_payload


def _percentile(samples_ms: list[float], pct: float) -> float:
    ordered = sorted(samples_ms)
    idx = min(len(ordered) - 1, max(0, int(round((pct / 100.0) * (len(ordered) - 1)))))
    return ordered[idx]


def test_edge_cases_bc1_rips_validator_and_ingesta_errors() -> None:
    # Payload no-dict y lista usuarios vacía
    assert validate_rips_json("invalid").is_valid is False  # type: ignore[arg-type]
    empty_users = validate_rips_json({"numDocumentoIdObligado": "BAD", "numFactura": "", "usuarios": []})
    assert empty_users.is_valid is False
    assert len(empty_users.errors) >= 3

    # Consultas válidas y servicios vacíos
    cons_rips = {
        "numDocumentoIdObligado": "900123456",
        "numFactura": "FEV-CONS-01",
        "usuarios": [
            {
                "tipoDocumentoIdentificacion": "CC",
                "numDocumentoIdentificacion": "10203040",
                "servicios": {
                    "consultas": [
                        {
                            "codConsulta": "890201",
                            "codDiagnosticoPrincipal": "I10X",
                            "vrServicio": 42000,
                        }
                    ]
                },
            }
        ],
    }
    res_ok = validate_rips_json(cons_rips)
    assert res_ok.is_valid is True
    assert res_ok.procedimientos_count == 1
    assert res_ok.diagnosticos_count == 1

    ctx = create_container(force_in_memory=True, api_key_override="")
    with pytest.raises(ValidationError):
        ctx.ingesta.ingest_package(
            nit_eps="   ",
            modalidad_atencion="CONSULTA",
            rips_payload=cons_rips,
            epicrisis_texto="OK",
        )
    with pytest.raises(NotFoundError):
        ctx.ingesta.get_paquete("PAQ-NO-EXISTE")


def test_edge_cases_bc2_acuerdo_validations() -> None:
    ctx = create_container(force_in_memory=True, api_key_override="")

    with pytest.raises(ValidationError):
        ctx.conocimiento.register_acuerdo(
            nit_eps="800130907",
            nombre_eps="EPS",
            regimen="CONTRIBUTIVO",
            manual_tarifario="SOAT_UVT",
            factor_porcentaje=Decimal("1.00"),
            vigencia_inicio=date(2026, 12, 31),
            vigencia_fin=date(2026, 1, 1),
        )

    with pytest.raises(ValidationError):
        ctx.conocimiento.register_acuerdo(
            nit_eps="800130907",
            nombre_eps="EPS",
            regimen="REGIMEN_INVENTADO",
            manual_tarifario="SOAT_UVT",
            factor_porcentaje=Decimal("1.00"),
            vigencia_inicio=date(2026, 1, 1),
            vigencia_fin=date(2026, 12, 31),
        )

    with pytest.raises(ValidationError):
        ctx.conocimiento.search_normativa("urgencias", limit=0)


def test_edge_cases_bc3_unknown_cups_and_not_found() -> None:
    res = calculate_tariff_deterministic(
        cups_code="999999",
        cie10_code="Z999",
        valor_facturado_cop=Decimal("50000"),
        manual_tarifario=ManualTarifario.ISS_2001,
    )
    assert res.cups_valido is False
    assert res.cie10_valido is False
    assert res.tiene_desviacion is True

    ctx = create_container(force_in_memory=True, api_key_override="")
    with pytest.raises(NotFoundError):
        ctx.pre_audit.get_dictamen("DIC-INEXISTENTE")


def test_edge_cases_bc4_calendar_vencida_and_hitl_state_validation() -> None:
    # Día de Navidad es festivo -> no hábil
    assert is_colombian_business_day(date(2026, 12, 25)) is False
    # Sábado -> no hábil
    assert is_colombian_business_day(date(2026, 12, 12)) is False

    # Referencia posterior a la fecha límite -> VENCIDA con días negativos
    expired = calculate_glosa_deadline(
        date(2026, 1, 5),
        business_days=15,
        reference_date=date(2026, 2, 10),
    )
    assert expired.prioridad_sla == PrioridadSla.VENCIDA
    assert expired.dias_habiles_restantes < 0

    ctx = create_container(force_in_memory=True, api_key_override="")
    paquete = ctx.ingesta.ingest_package(
        nit_eps="800130907",
        modalidad_atencion="URGENCIAS",
        rips_payload=sample_rips_payload(),
        epicrisis_texto="Paciente en urgencias.",
        soportes_adjuntos=["EPICRISIS", "HOJA_URGENCIAS"],
    )
    exp = ctx.glosas.register_glosa(
        paquete_id=paquete.paquete_id,
        codigo_glosa="TA01",
        descripcion_glosa="Glosa sin borrador aún.",
        valor_glosado=Decimal("100000"),
        fecha_notificacion=date(2026, 3, 25),
    )
    # Intentar aprobar antes de generar borrador (estado RADICADA) -> ValidationError
    with pytest.raises(ValidationError):
        ctx.glosas.approve_and_export(
            exp.expediente_id,
            actor_role="AUDITOR_MEDICO",
            actor_id="aud-01",
        )


def test_edge_cases_circuit_breaker_opens_prunes_and_resets() -> None:
    now = [100.0]
    cb = CircuitBreaker(failure_threshold=0.5, window_seconds=30.0, min_calls=3, clock=lambda: now[0])
    cb.record_failure()
    cb.record_failure()
    assert cb.is_open() is False  # < min_calls
    cb.record_success()
    assert cb.is_open() is True  # 2/3 = 66.7% >= 50%

    # Avanzar reloj fuera de la ventana de 30s -> se poda y vuelve a cerrar
    now[0] = 140.0
    assert cb.is_open() is False
    cb.reset()
    assert cb.is_open() is False


def test_nfr_01_02_03_latency_p95_p99_compliance() -> None:
    """Verifica metas cuantitativas de latencia P95/P99 definidas en Entrega 1."""
    ctx = create_container(force_in_memory=True, api_key_override="")
    mcp_server.set_container(ctx)

    # NFR-01: Ingesta + pseudonimización (P95 <= 850 ms, P99 <= 1500 ms)
    nfr01_ms: list[float] = []
    last_paquete_id = ""
    for i in range(25):
        t0 = time.perf_counter()
        paq = ctx.ingesta.ingest_package(
            nit_eps="800130907",
            modalidad_atencion="URGENCIAS",
            rips_payload=sample_rips_payload(num_factura=f"FEV-PERF-{i:03d}"),
            epicrisis_texto=(
                "Paciente: Laura Méndez con CC 1022334455 y teléfono 3112223344. "
                "Ingresa a urgencias con cuadro respiratorio."
            ),
            soportes_adjuntos=["EPICRISIS", "HOJA_URGENCIAS"],
        )
        nfr01_ms.append((time.perf_counter() - t0) * 1000.0)
        last_paquete_id = paq.paquete_id

    assert _percentile(nfr01_ms, 95) <= 850.0
    assert _percentile(nfr01_ms, 99) <= 1500.0

    # NFR-02: Herramientas MCP determinísticas (P95 <= 120 ms, P99 <= 250 ms)
    nfr02_ms: list[float] = []
    for _ in range(40):
        t0 = time.perf_counter()
        mcp_server.calculate_tariff_soat_iss("890701", "J189", "129477", "SOAT_UVT", "1.00")
        mcp_server.calculate_colombian_business_days("2026-03-25", 15, "2026-04-15")
        nfr02_ms.append((time.perf_counter() - t0) * 1000.0)

    assert _percentile(nfr02_ms, 95) <= 120.0
    assert _percentile(nfr02_ms, 99) <= 250.0

    # NFR-03: Pipeline Pre-Auditoría (P95 <= 8000 ms, P99 <= 12000 ms)
    nfr03_ms: list[float] = []
    for _ in range(15):
        t0 = time.perf_counter()
        ctx.pre_audit.run_pre_audit(last_paquete_id)
        nfr03_ms.append((time.perf_counter() - t0) * 1000.0)

    assert _percentile(nfr03_ms, 95) <= 8000.0
    assert _percentile(nfr03_ms, 99) <= 12000.0
