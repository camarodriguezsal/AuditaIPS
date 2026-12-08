"""Caso de uso principal de BC-1: Ingesta segura y pseudonimización obligatoria."""

from __future__ import annotations

from typing import Any
from uuid import uuid4

from audita_ips.bc1_ingesta.application.ports import PaqueteRepositoryPort, PiiVaultPort
from audita_ips.bc1_ingesta.domain.models import EstadoPaquete, PaqueteFacturacion
from audita_ips.bc1_ingesta.domain.pii_anonymizer import (
    anonymize_clinical_text,
    anonymize_rips_structure,
)
from audita_ips.bc1_ingesta.domain.rips_validator import validate_rips_json
from audita_ips.shared.errors import NotFoundError, PiiLeakDetectedError, ValidationError
from audita_ips.shared.events import DomainEvent, EventBusPort
from audita_ips.shared.logging import get_logger, log_event

_logger = get_logger("audita_ips.bc1_ingesta")


class IngestaService:
    """Orquesta RF-01 (validación RIPS) y RF-02 (pseudonimización + bóveda AES-256-GCM)."""

    def __init__(
        self,
        *,
        paquete_repo: PaqueteRepositoryPort,
        pii_vault: PiiVaultPort,
        event_bus: EventBusPort,
    ) -> None:
        self._paquete_repo = paquete_repo
        self._pii_vault = pii_vault
        self._event_bus = event_bus

    def ingest_package(
        self,
        *,
        nit_eps: str,
        modalidad_atencion: str,
        rips_payload: dict[str, Any],
        epicrisis_texto: str,
        soportes_adjuntos: list[str] | None = None,
        correlation_id: str | None = None,
        force_residual_leak: bool = False,
    ) -> PaqueteFacturacion:
        corr_id = correlation_id or f"CORR-{uuid4().hex[:10].upper()}"
        if not nit_eps.strip():
            raise ValidationError("nit_eps es obligatorio.")
        if not modalidad_atencion.strip():
            raise ValidationError("modalidad_atencion es obligatoria.")

        # 1. Validación determinística RIPS JSON (Res. 2275/2023)
        validation = validate_rips_json(rips_payload)
        if not validation.is_valid:
            log_event(
                _logger,
                "rips_validation_failed",
                correlation_id=corr_id,
                bounded_context="BC-1",
                error_count=len(validation.errors),
            )
            raise ValidationError(
                "El paquete RIPS no cumple la Resolución 2275 de 2023.",
                details={"rips_errors": list(validation.errors)},
            )

        # 2. Pseudonimización estructural de RIPS y doble pase sobre epicrisis
        rips_anon, rips_tokens = anonymize_rips_structure(rips_payload)
        known_ids = [(cat, raw) for cat, raw in rips_tokens.values()]
        outcome = anonymize_clinical_text(
            epicrisis_texto,
            known_identifiers=known_ids,
            force_residual_leak=force_residual_leak,
        )

        if not outcome.is_clean:
            log_event(
                _logger,
                "pii_residual_leak_blocked",
                correlation_id=corr_id,
                bounded_context="BC-1",
                leak_categories=list(outcome.residual_leaks),
            )
            raise PiiLeakDetectedError(
                "Bloqueo Privacy-by-Design: el segundo pase detectó PII residual.",
                details={"residual_leaks": list(outcome.residual_leaks)},
            )

        combined_tokens = {**rips_tokens, **outcome.token_map}
        paquete_id = f"PAQ-{uuid4().hex[:10].upper()}"

        # 3. Persistencia segura en bóveda AES-256-GCM y repositorio de paquetes anonimizados
        self._pii_vault.store_tokens(paquete_id, combined_tokens)

        paquete = PaqueteFacturacion(
            paquete_id=paquete_id,
            numero_factura=str(rips_payload["numFactura"]).strip(),
            nit_ips=str(rips_payload["numDocumentoIdObligado"]).strip(),
            nit_eps=nit_eps.strip(),
            modalidad_atencion=modalidad_atencion.strip().upper(),
            estado=EstadoPaquete.ANONIMIZADO_LISTO,
            rips_anonimizado=rips_anon,
            epicrisis_anonimizada=outcome.anonymized_text,
            soportes_adjuntos=tuple(s.strip().upper() for s in (soportes_adjuntos or [])),
            tokens_protegidos=tuple(combined_tokens.keys()),
        )
        self._paquete_repo.save_paquete(paquete)

        # 4. Publicación de evento cero-PII hacia BC-3
        self._event_bus.publish(
            DomainEvent(
                event_name="PaqueteAnonimizadoListo",
                bounded_context="BC-1",
                correlation_id=corr_id,
                payload={
                    "paquete_id": paquete.paquete_id,
                    "numero_factura": paquete.numero_factura,
                    "nit_eps": paquete.nit_eps,
                    "modalidad_atencion": paquete.modalidad_atencion,
                    "tokens_protegidos_count": len(paquete.tokens_protegidos),
                },
            )
        )
        log_event(
            _logger,
            "package_anonymized_ready",
            correlation_id=corr_id,
            bounded_context="BC-1",
            paquete_id=paquete.paquete_id,
            tokens_count=len(paquete.tokens_protegidos),
        )
        return paquete

    def get_paquete(self, paquete_id: str) -> PaqueteFacturacion:
        paquete = self._paquete_repo.get_paquete(paquete_id)
        if paquete is None:
            raise NotFoundError(f"Paquete '{paquete_id}' no encontrado.")
        return paquete
