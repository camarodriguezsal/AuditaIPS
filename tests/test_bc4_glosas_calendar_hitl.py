"""Pruebas offline de BC-4: Calendario Ley Emiliani (15 días hábiles), SLA y HITL."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from audita_ips.adapters.outbound.factory import create_container
from audita_ips.bc4_glosas.domain.colombian_calendar import calculate_glosa_deadline
from audita_ips.bc4_glosas.domain.models import EstadoGlosa, PrioridadSla
from audita_ips.shared.errors import AuthorizationError
from tests.test_bc1_ingesta_privacy import sample_rips_payload


def test_bc4_calendario_colombiano_excluye_semana_santa_y_ley_emiliani() -> None:
    # 2026: Jueves Santo = 2026-04-02, Viernes Santo = 2026-04-03
    res = calculate_glosa_deadline(
        date(2026, 3, 25),
        business_days=15,
        reference_date=date(2026, 4, 15),
    )
    # 15 días hábiles desde 2026-03-25 saltando 02-abr y 03-abr -> 2026-04-17
    assert res.fecha_limite_legal == date(2026, 4, 17)
    assert res.dias_habiles_restantes == 2
    assert res.prioridad_sla == PrioridadSla.CRITICA_SLA
    assert any("Jueves Santo" in h for h in res.festivos_en_ventana)
    assert any("Viernes Santo" in h for h in res.festivos_en_ventana)


def test_bc4_flujo_glosa_invariante_contable_y_compuerta_hitl_auditor_medico() -> None:
    ctx = create_container(force_in_memory=True, api_key_override="")
    paquete = ctx.ingesta.ingest_package(
        nit_eps="800130907",
        modalidad_atencion="URGENCIAS",
        rips_payload=sample_rips_payload(cups="890701", cie10="J189", vr_servicio=129477),
        epicrisis_texto="Paciente: María Fernanda Ruiz con CC 52987654 atendida en urgencias.",
        soportes_adjuntos=["EPICRISIS", "HOJA_URGENCIAS"],
    )

    # Radicar glosa con <= 3 días hábiles restantes -> CRITICA_SLA + evento
    exp = ctx.glosas.register_glosa(
        paquete_id=paquete.paquete_id,
        codigo_glosa="SO21",
        descripcion_glosa="EPS solicita soporte adicional de urgencias.",
        valor_glosado=Decimal("129477"),
        fecha_notificacion=date(2026, 3, 25),
        reference_date=date(2026, 4, 15),
    )
    assert exp.prioridad_sla == PrioridadSla.CRITICA_SLA
    assert len(ctx.event_bus.list_events("GlosaVencimientoCritico")) == 1

    # Generar borrador técnico
    drafted = ctx.glosas.generate_defense_draft(exp.expediente_id)
    assert drafted.estado == EstadoGlosa.PENDIENTE_APROBACION_HITL
    assert drafted.valor_aceptado + drafted.valor_objetado == drafted.valor_glosado
    assert len(drafted.citas) >= 1

    # FACTURADOR no puede aprobar HITL (403 AuthorizationError)
    with pytest.raises(AuthorizationError):
        ctx.glosas.approve_and_export(
            drafted.expediente_id,
            actor_role="FACTURADOR",
            actor_id="fact-01",
        )

    # AUDITOR_MEDICO sí aprueba, firma y registra en audit_log inmutable
    approved = ctx.glosas.approve_and_export(
        drafted.expediente_id,
        actor_role="AUDITOR_MEDICO",
        actor_id="aud-med-07",
    )
    assert approved.estado == EstadoGlosa.ENVIADA_A_EPS
    assert approved.aprobado_por_auditor == "aud-med-07"
    assert approved.firma_hash is not None and len(approved.firma_hash) == 64
    assert approved.oficio_oficial_final is not None

    audit_entries = ctx.audit_log.list_entries(approved.expediente_id)
    assert len(audit_entries) == 1
    assert audit_entries[0]["actor_role"] == "AUDITOR_MEDICO"
    assert audit_entries[0]["accion"] == "APROBAR_Y_EMITIR_GLOSA_HITL"
