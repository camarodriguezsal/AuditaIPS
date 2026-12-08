"""Pruebas offline de BC-3: Tarifas MCP, Agente LangGraph, Guardrail de citas y Fallback."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from audita_ips.adapters.outbound.factory import create_container
from audita_ips.adapters.outbound.langgraph_agents import (
    _LlmHallazgoItem,
    _LlmPreAuditOutput,
)
from audita_ips.bc3_preauditoria.domain.models import EstadoDictamen
from tests.test_bc1_ingesta_privacy import sample_rips_payload


def test_bc3_fallback_determinista_detecta_desviacion_tarifaria_y_soportes() -> None:
    # Sin GEMINI_API_KEY -> debe degradar limpiamente a deterministic_fallback (NFR-06)
    ctx = create_container(force_in_memory=True, api_key_override="")
    ctx.conocimiento.register_acuerdo(
        nit_eps="800130907",
        nombre_eps="EPS Demo",
        regimen="CONTRIBUTIVO",
        manual_tarifario="ISS_2001",
        factor_porcentaje=Decimal("1.00"),
        vigencia_inicio=date(2026, 1, 1),
        vigencia_fin=date(2026, 12, 31),
    )

    # CUPS 890701 en ISS_2001 = 85.000 COP; facturamos 200.000 COP (desviación +115.000) y falta HOJA_URGENCIAS
    paquete = ctx.ingesta.ingest_package(
        nit_eps="800130907",
        modalidad_atencion="URGENCIAS",
        rips_payload=sample_rips_payload(cups="890701", cie10="J189", vr_servicio=200000),
        epicrisis_texto="Paciente en urgencias con neumonía.",
        soportes_adjuntos=["EPICRISIS"],
    )

    dictamen = ctx.pre_audit.run_pre_audit(paquete.paquete_id, reference_date=date(2026, 6, 15))
    assert dictamen.strategy == "deterministic_fallback"
    assert dictamen.estado == EstadoDictamen.BLOQUEADO_PRE_RADICACION
    assert dictamen.puntaje_riesgo >= 70
    codigos = {h.codigo_causal for h in dictamen.hallazgos}
    assert "TA" in codigos
    assert "SO" in codigos
    assert all(len(h.citas) >= 1 for h in dictamen.hallazgos)
    assert len(ctx.event_bus.list_events("DictamenPreAuditoriaEmitido")) == 1


def test_bc3_langgraph_agent_y_guardrail_bloquea_100_porciento_sin_cita() -> None:
    def fake_llm_runner(_ctx: dict) -> _LlmPreAuditOutput:
        return _LlmPreAuditOutput(
            hallazgos=[
                # Hallazgo válido con chunk_id real del RAG
                _LlmHallazgoItem(
                    codigo_causal="PE",
                    severidad="MEDIA",
                    descripcion="Se recomienda ampliar justificación clínica del examen.",
                    valor_impactado_cop=0,
                    chunk_ids=["RES2284-MANUAL-GLOSAS-PE"],
                ),
                # Hallazgo alucinado con chunk_id inexistente -> DEBE SER BLOQUEADO
                _LlmHallazgoItem(
                    codigo_causal="PE",
                    severidad="CRITICA",
                    descripcion="Alucinación sin respaldo normativo.",
                    valor_impactado_cop=999999,
                    chunk_ids=["CHUNK-INVENTADO-999"],
                ),
            ]
        )

    ctx = create_container(
        force_in_memory=True,
        pre_audit_llm_runner=fake_llm_runner,
        api_key_override="fake-key",
    )
    ctx.conocimiento.register_acuerdo(
        nit_eps="800130907",
        nombre_eps="EPS Demo",
        regimen="CONTRIBUTIVO",
        manual_tarifario="ISS_2001",
        factor_porcentaje=Decimal("1.00"),
        vigencia_inicio=date(2026, 1, 1),
        vigencia_fin=date(2026, 12, 31),
    )
    paquete = ctx.ingesta.ingest_package(
        nit_eps="800130907",
        modalidad_atencion="URGENCIAS",
        rips_payload=sample_rips_payload(cups="890701", cie10="J189", vr_servicio=85000),
        epicrisis_texto="Paciente en urgencias con neumonía bacteriana.",
        soportes_adjuntos=["EPICRISIS", "HOJA_URGENCIAS"],
    )

    dictamen = ctx.pre_audit.run_pre_audit(paquete.paquete_id, reference_date=date(2026, 6, 15))
    assert dictamen.strategy == "langgraph_agent"
    assert dictamen.blocked_ungrounded_count == 1
    assert dictamen.estado == EstadoDictamen.OBSERVADO
    assert len(dictamen.hallazgos) == 1
    assert dictamen.hallazgos[0].citas[0].chunk_id == "RES2284-MANUAL-GLOSAS-PE"


def test_bc3_degrada_a_fallback_si_llm_lanza_excepcion() -> None:
    def failing_llm_runner(_ctx: dict) -> _LlmPreAuditOutput:
        raise TimeoutError("Simulated Gemini 503 timeout")

    ctx = create_container(
        force_in_memory=True,
        pre_audit_llm_runner=failing_llm_runner,
        api_key_override="fake-key",
    )
    paquete = ctx.ingesta.ingest_package(
        nit_eps="800130907",
        modalidad_atencion="URGENCIAS",
        rips_payload=sample_rips_payload(cups="890701", cie10="J189", vr_servicio=129477),
        epicrisis_texto="Paciente estable en observación.",
        soportes_adjuntos=["EPICRISIS", "HOJA_URGENCIAS"],
    )

    dictamen = ctx.pre_audit.run_pre_audit(paquete.paquete_id)
    assert dictamen.strategy == "deterministic_fallback"
    assert dictamen.estado == EstadoDictamen.APROBADO
