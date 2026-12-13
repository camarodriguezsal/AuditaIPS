"""Pruebas offline de paridad multi-adaptador: FastAPI REST, Typer CLI y MCPServer."""

from __future__ import annotations

import inspect

from fastapi.testclient import TestClient
from typer.testing import CliRunner

from audita_ips.adapters.inbound import mcp_server
from audita_ips.adapters.inbound.api.app import create_app
from audita_ips.adapters.inbound.cli import app as cli_app
from audita_ips.adapters.outbound.factory import create_container
from tests.test_bc1_ingesta_privacy import sample_rips_payload


def test_api_rest_flujo_completo_y_rbac_hitl(monkeypatch) -> None:
    monkeypatch.delenv("AUDITAIPS_API_KEY", raising=False)
    ctx = create_container(force_in_memory=True, api_key_override="")
    client = TestClient(create_app(ctx))

    assert client.get("/health").status_code == 200
    assert client.get("/health/ready").json()["status"] == "ready"

    # 1. Ingesta BC-1
    resp_paq = client.post(
        "/api/v1/paquetes",
        headers={"X-Actor-Role": "FACTURADOR", "X-Actor-Id": "fact-1"},
        json={
            "nit_eps": "800130907",
            "modalidad_atencion": "URGENCIAS",
            "rips_payload": sample_rips_payload(),
            "epicrisis_texto": "Paciente: Juan Pérez con CC 1020304050 en urgencias.",
            "soportes_adjuntos": ["EPICRISIS", "HOJA_URGENCIAS"],
        },
    )
    assert resp_paq.status_code == 201
    paquete_id = resp_paq.json()["paquete_id"]
    assert "Juan Pérez" not in resp_paq.json()["epicrisis_anonimizada"]

    # 2. Búsqueda RAG BC-2
    resp_rag = client.get(
        "/api/v1/normativa/search",
        params={"query": "urgencias soportes obligatorios", "modalidad": "URGENCIAS"},
    )
    assert resp_rag.status_code == 200
    assert len(resp_rag.json()["results"]) >= 1

    # 3. Pre-Auditoría BC-3
    resp_pre = client.post(
        "/api/v1/preauditorias",
        headers={"X-Actor-Role": "FACTURADOR"},
        json={"paquete_id": paquete_id},
    )
    assert resp_pre.status_code == 201
    assert resp_pre.json()["strategy"] == "deterministic_fallback"

    # 4. Glosa + Borrador + HITL BC-4
    resp_glo = client.post(
        "/api/v1/glosas",
        headers={"X-Actor-Role": "FACTURADOR"},
        json={
            "paquete_id": paquete_id,
            "codigo_glosa": "TA01",
            "descripcion_glosa": "Objeción tarifaria EPS.",
            "valor_glosado": "129477",
            "fecha_notificacion": "2026-03-25",
            "reference_date": "2026-04-15",
        },
    )
    assert resp_glo.status_code == 201
    exp_id = resp_glo.json()["expediente_id"]
    assert resp_glo.json()["prioridad_sla"] == "CRITICA_SLA"

    resp_draft = client.post(
        f"/api/v1/glosas/{exp_id}/borrador",
        headers={"X-Actor-Role": "FACTURADOR"},
    )
    assert resp_draft.status_code == 200

    # FACTURADOR bloqueado en aprobación HITL (403)
    resp_forbid = client.post(
        f"/api/v1/glosas/{exp_id}/aprobar",
        headers={"X-Actor-Role": "FACTURADOR", "X-Actor-Id": "fact-1"},
    )
    assert resp_forbid.status_code == 403

    # AUDITOR_MEDICO aprobado (200)
    resp_ok = client.post(
        f"/api/v1/glosas/{exp_id}/aprobar",
        headers={"X-Actor-Role": "AUDITOR_MEDICO", "X-Actor-Id": "aud-1"},
    )
    assert resp_ok.status_code == 200
    assert resp_ok.json()["estado"] == "ENVIADA_A_EPS"


def test_mcp_server_tools_y_docstrings_contractuales() -> None:
    ctx = create_container(force_in_memory=True, api_key_override="")
    mcp_server.set_container(ctx)

    # Verificar docstrings verbosos en todas las herramientas MCP (mcp-server-builder skill)
    tool_funcs = [
        mcp_server.validate_rips_package,
        mcp_server.calculate_tariff_soat_iss,
        mcp_server.calculate_colombian_business_days,
        mcp_server.ingest_and_anonymize_package,
        mcp_server.search_normative_rag,
        mcp_server.run_pre_audit,
        mcp_server.register_and_draft_glosa,
        mcp_server.check_health,
    ]
    for fn in tool_funcs:
        doc = inspect.getdoc(fn) or ""
        assert "Funcionamiento y efectos:" in doc, f"{fn.__name__} sin sección Funcionamiento"
        assert "Args:" in doc, f"{fn.__name__} sin sección Args"
        assert "Returns:" in doc, f"{fn.__name__} sin sección Returns"
        assert "Errors:" in doc, f"{fn.__name__} sin sección Errors"

    # Invocación directa 100% offline
    assert mcp_server.validate_rips_package(sample_rips_payload())["is_valid"] is True

    tariff = mcp_server.calculate_tariff_soat_iss("890701", "J189", "129477", "SOAT_UVT", "1.00")
    assert tariff["cups_valido"] is True
    assert tariff["tiene_desviacion"] is False

    cal = mcp_server.calculate_colombian_business_days("2026-03-25", 15, "2026-04-15")
    assert cal["fecha_limite_legal"] == "2026-04-17"
    assert cal["prioridad_sla"] == "CRITICA_SLA"

    paq = mcp_server.ingest_and_anonymize_package(
        nit_eps="800130907",
        modalidad_atencion="URGENCIAS",
        rips_payload=sample_rips_payload(),
        epicrisis_texto="Paciente: Ana Torres con CC 1098765432.",
        soportes_adjuntos=["EPICRISIS", "HOJA_URGENCIAS"],
    )
    assert "Ana Torres" not in paq["epicrisis_anonimizada"]

    dic = mcp_server.run_pre_audit(paq["paquete_id"])
    assert dic["estado"] == "APROBADO"

    glo = mcp_server.register_and_draft_glosa(
        paquete_id=paq["paquete_id"],
        codigo_glosa="TA01",
        descripcion_glosa="Diferencia tarifaria.",
        valor_glosado="129477",
        fecha_notificacion="2026-03-25",
        reference_date="2026-04-15",
    )
    assert glo["estado"] == "PENDIENTE_APROBACION_HITL"
    assert mcp_server.check_health()["status"] == "ok"


def test_cli_typer_comandos_deterministicos() -> None:
    runner = CliRunner()
    res_tariff = runner.invoke(cli_app, ["tariff", "890701", "J189", "129477"])
    assert res_tariff.exit_code == 0
    assert '"cups_valido": true' in res_tariff.stdout

    res_cal = runner.invoke(
        cli_app,
        ["glosa-deadline", "2026-03-25", "--reference-date", "2026-04-15"],
    )
    assert res_cal.exit_code == 0
    assert "2026-04-17" in res_cal.stdout
