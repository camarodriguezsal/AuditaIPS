"""Pruebas offline de BC-1: Validación RIPS Res. 2275, doble pase PII y bóveda AES-256-GCM."""

from __future__ import annotations

import pytest

from audita_ips.adapters.outbound.factory import create_container
from audita_ips.bc1_ingesta.domain.models import EstadoPaquete
from audita_ips.shared.errors import PiiLeakDetectedError, ValidationError


def sample_rips_payload(
    *,
    num_factura: str = "FEV-2026-001",
    cups: str = "890701",
    cie10: str = "J189",
    vr_servicio: int = 129477,
) -> dict:
    return {
        "numDocumentoIdObligado": "900123456",
        "numFactura": num_factura,
        "usuarios": [
            {
                "tipoDocumentoIdentificacion": "CC",
                "numDocumentoIdentificacion": "1018456789",
                "nombreCompleto": "Carlos Alberto Gómez",
                "servicios": {
                    "procedimientos": [
                        {
                            "codProcedimiento": cups,
                            "codDiagnosticoPrincipal": cie10,
                            "vrServicio": vr_servicio,
                        }
                    ]
                },
            }
        ],
    }


def test_bc1_ingesta_valida_y_pseudonimiza_con_boveda_aes_gcm() -> None:
    ctx = create_container(force_in_memory=True, api_key_override="")
    epicrisis = (
        "Paciente: Carlos Alberto Gómez con CC 1018456789, teléfono 3104567890, "
        "correo carlos.gomez@ejemplo.co y dirección Calle 45 # 12-34. "
        "Ingresa a urgencias por cuadro febril compatible con neumonía."
    )

    paquete = ctx.ingesta.ingest_package(
        nit_eps="800130907",
        modalidad_atencion="URGENCIAS",
        rips_payload=sample_rips_payload(),
        epicrisis_texto=epicrisis,
        soportes_adjuntos=["EPICRISIS", "HOJA_URGENCIAS"],
    )

    assert paquete.estado == EstadoPaquete.ANONIMIZADO_LISTO
    # Cero PII en texto anonimizado y en RIPS anonimizado (NFR-07)
    for sensitive in ("Carlos Alberto Gómez", "1018456789", "3104567890", "carlos.gomez@ejemplo.co"):
        assert sensitive not in paquete.epicrisis_anonimizada
        assert sensitive not in str(paquete.rips_anonimizado)

    # Verificar que la bóveda almacena ciphertext AES-256-GCM y NO texto plano
    assert len(paquete.tokens_protegidos) >= 4
    first_token = paquete.tokens_protegidos[0]
    blob = ctx.pii_vault.inspect_encrypted_blob(paquete.paquete_id, first_token)
    assert blob is not None
    assert b"1018456789" not in blob
    assert b"Carlos" not in blob

    # Evento PaqueteAnonimizadoListo emitido sin PII
    events = ctx.event_bus.list_events("PaqueteAnonimizadoListo")
    assert len(events) == 1
    assert events[0].payload["paquete_id"] == paquete.paquete_id
    assert "Carlos" not in str(events[0].payload)


def test_bc1_rechaza_rips_invalido_res_2275() -> None:
    ctx = create_container(force_in_memory=True, api_key_override="")
    bad_rips = sample_rips_payload(cups="BAD", cie10="999", vr_servicio=-50)

    with pytest.raises(ValidationError) as exc_info:
        ctx.ingesta.ingest_package(
            nit_eps="800130907",
            modalidad_atencion="URGENCIAS",
            rips_payload=bad_rips,
            epicrisis_texto="Evolución sin datos personales.",
        )

    assert len(exc_info.value.details["rips_errors"]) >= 3


def test_bc1_bloquea_flujo_si_segundo_pase_detecta_fuga_residual() -> None:
    ctx = create_container(force_in_memory=True, api_key_override="")

    with pytest.raises(PiiLeakDetectedError):
        ctx.ingesta.ingest_package(
            nit_eps="800130907",
            modalidad_atencion="CONSULTA",
            rips_payload=sample_rips_payload(),
            epicrisis_texto="Nota clínica estándar.",
            force_residual_leak=True,
        )

    assert len(ctx.event_bus.list_events("PaqueteAnonimizadoListo")) == 0
