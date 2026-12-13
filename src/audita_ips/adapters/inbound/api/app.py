"""Adaptador primario FastAPI con RBAC, manejo uniforme de errores y logs cero-PII."""

from __future__ import annotations

import hmac
import os
from dataclasses import asdict
from typing import Any
from uuid import uuid4

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.responses import JSONResponse

from audita_ips.adapters.inbound.api.schemas import (
    IngestPackageRequest,
    RegisterAcuerdoRequest,
    RegisterGlosaRequest,
    RunPreAuditRequest,
)
from audita_ips.adapters.outbound.factory import AuditaIPSContainer, create_container
from audita_ips.shared.errors import AuditaIPSError, AuthorizationError
from audita_ips.shared.logging import get_logger, log_event

_logger = get_logger("audita_ips.adapters.api")

VALID_ROLES = {"FACTURADOR", "AUDITOR_MEDICO", "ADMIN_IPS"}


def _serialize(obj: Any) -> Any:
    raw = asdict(obj)
    return _normalize_json(raw)


def _normalize_json(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: _normalize_json(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_normalize_json(v) for v in value]
    if hasattr(value, "isoformat"):
        return value.isoformat()
    if hasattr(value, "value"):
        return value.value
    if type(value).__name__ == "Decimal":
        return str(value)
    return value


def create_app(container: AuditaIPSContainer | None = None) -> FastAPI:
    """Construye la aplicación FastAPI inyectando el contenedor hexagonal."""
    ctx = container or create_container()
    app = FastAPI(
        title="AuditaIPS API",
        version="0.2.0",
        description="Plataforma Agéntica de Pre-Auditoría de Cuentas Médicas y Defensa de Glosas",
    )

    def _verify_optional_api_key(
        x_api_key: str | None = Header(default=None, alias="X-API-Key"),
    ) -> None:
        expected = os.getenv("AUDITAIPS_API_KEY", "").strip()
        if not expected:
            return
        if not x_api_key or not hmac.compare_digest(x_api_key, expected):
            raise HTTPException(status_code=401, detail="X-API-Key faltante o inválida.")

    def _get_actor(
        _api_key_ok: None = Depends(_verify_optional_api_key),
        x_actor_role: str = Header(default="FACTURADOR", alias="X-Actor-Role"),
        x_actor_id: str = Header(default="user-default", alias="X-Actor-Id"),
        x_correlation_id: str | None = Header(default=None, alias="X-Correlation-Id"),
    ) -> dict[str, str]:
        role = x_actor_role.strip().upper()
        if role not in VALID_ROLES:
            raise AuthorizationError(f"Rol '{role}' no reconocido. Permitidos: {sorted(VALID_ROLES)}")
        return {
            "role": role,
            "actor_id": x_actor_id.strip() or "user-default",
            "correlation_id": x_correlation_id or f"CORR-{uuid4().hex[:10].upper()}",
        }

    def _require_roles(actor: dict[str, str], allowed: set[str]) -> None:
        if actor["role"] not in allowed:
            raise AuthorizationError(
                f"Rol '{actor['role']}' no autorizado para esta operación. "
                f"Requiere uno de: {sorted(allowed)}."
            )

    @app.exception_handler(AuditaIPSError)
    async def _handle_domain_error(request: Request, exc: AuditaIPSError) -> JSONResponse:
        corr_id = request.headers.get("X-Correlation-Id", "N/A")
        log_event(
            _logger,
            "domain_error_response",
            correlation_id=corr_id,
            bounded_context="API",
            error_code=exc.code,
            status_code=exc.http_status,
        )
        return JSONResponse(
            status_code=exc.http_status,
            content={
                "error_code": exc.code,
                "message": exc.message,
                "details": exc.details,
                "correlation_id": corr_id,
            },
        )

    @app.exception_handler(Exception)
    async def _handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        corr_id = request.headers.get("X-Correlation-Id", "N/A")
        log_event(
            _logger,
            "unexpected_internal_error",
            correlation_id=corr_id,
            bounded_context="API",
            error_type=type(exc).__name__,
        )
        return JSONResponse(
            status_code=500,
            content={
                "error_code": "INTERNAL_ERROR",
                "message": "Error interno inesperado al procesar la solicitud.",
                "correlation_id": corr_id,
            },
        )

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "service": "audita-ips", "version": "0.2.0"}

    @app.get("/health/ready")
    def health_ready() -> dict[str, Any]:
        return {
            "status": "ready",
            "rag_backend": ctx.rag_backend,
            "llm_configured": ctx.llm_configured,
            "events_recorded": len(ctx.event_bus.list_events()),
        }

    # --- BC-1: Ingesta y Privacidad ---
    @app.post("/api/v1/paquetes", status_code=201)
    def ingest_package(
        payload: IngestPackageRequest,
        actor: dict[str, str] = Depends(_get_actor),
    ) -> dict[str, Any]:
        _require_roles(actor, {"FACTURADOR", "ADMIN_IPS"})
        paquete = ctx.ingesta.ingest_package(
            nit_eps=payload.nit_eps,
            modalidad_atencion=payload.modalidad_atencion,
            rips_payload=payload.rips_payload,
            epicrisis_texto=payload.epicrisis_texto,
            soportes_adjuntos=payload.soportes_adjuntos,
            correlation_id=actor["correlation_id"],
        )
        return _serialize(paquete)

    @app.get("/api/v1/paquetes/{paquete_id}")
    def get_package(
        paquete_id: str,
        actor: dict[str, str] = Depends(_get_actor),
    ) -> dict[str, Any]:
        _require_roles(actor, VALID_ROLES)
        return _serialize(ctx.ingesta.get_paquete(paquete_id))

    # --- BC-2: Acuerdos de Voluntades y RAG Normativo ---
    @app.post("/api/v1/acuerdos", status_code=201)
    def register_acuerdo(
        payload: RegisterAcuerdoRequest,
        actor: dict[str, str] = Depends(_get_actor),
    ) -> dict[str, Any]:
        _require_roles(actor, {"ADMIN_IPS"})
        acuerdo = ctx.conocimiento.register_acuerdo(
            nit_eps=payload.nit_eps,
            nombre_eps=payload.nombre_eps,
            regimen=payload.regimen,
            manual_tarifario=payload.manual_tarifario,
            factor_porcentaje=payload.factor_porcentaje,
            vigencia_inicio=payload.vigencia_inicio,
            vigencia_fin=payload.vigencia_fin,
        )
        return _serialize(acuerdo)

    @app.get("/api/v1/normativa/search")
    def search_normativa(
        query: str = Query(..., min_length=1),
        limit: int = Query(default=4, ge=1, le=20),
        modalidad: str | None = None,
        codigo_glosa: str | None = None,
        actor: dict[str, str] = Depends(_get_actor),
    ) -> dict[str, Any]:
        _require_roles(actor, VALID_ROLES)
        citas = ctx.conocimiento.search_normativa(
            query,
            limit=limit,
            modalidad=modalidad,
            codigo_glosa=codigo_glosa,
        )
        return {"results": [_serialize(c) for c in citas], "rag_backend": ctx.rag_backend}

    # --- BC-3: Pre-Auditoría ---
    @app.post("/api/v1/preauditorias", status_code=201)
    def run_pre_audit(
        payload: RunPreAuditRequest,
        actor: dict[str, str] = Depends(_get_actor),
    ) -> dict[str, Any]:
        _require_roles(actor, {"FACTURADOR", "AUDITOR_MEDICO"})
        dictamen = ctx.pre_audit.run_pre_audit(
            payload.paquete_id,
            reference_date=payload.reference_date,
            correlation_id=actor["correlation_id"],
        )
        return _serialize(dictamen)

    # --- BC-4: Defensa de Glosas y HITL ---
    @app.post("/api/v1/glosas", status_code=201)
    def register_glosa(
        payload: RegisterGlosaRequest,
        actor: dict[str, str] = Depends(_get_actor),
    ) -> dict[str, Any]:
        _require_roles(actor, {"FACTURADOR", "AUDITOR_MEDICO"})
        expediente = ctx.glosas.register_glosa(
            paquete_id=payload.paquete_id,
            codigo_glosa=payload.codigo_glosa,
            descripcion_glosa=payload.descripcion_glosa,
            valor_glosado=payload.valor_glosado,
            fecha_notificacion=payload.fecha_notificacion,
            reference_date=payload.reference_date,
            correlation_id=actor["correlation_id"],
        )
        return _serialize(expediente)

    @app.post("/api/v1/glosas/{expediente_id}/borrador")
    def draft_glosa(
        expediente_id: str,
        actor: dict[str, str] = Depends(_get_actor),
    ) -> dict[str, Any]:
        _require_roles(actor, {"FACTURADOR", "AUDITOR_MEDICO"})
        expediente = ctx.glosas.generate_defense_draft(
            expediente_id,
            correlation_id=actor["correlation_id"],
        )
        return _serialize(expediente)

    @app.post("/api/v1/glosas/{expediente_id}/aprobar")
    def approve_glosa_hitl(
        expediente_id: str,
        actor: dict[str, str] = Depends(_get_actor),
    ) -> dict[str, Any]:
        expediente = ctx.glosas.approve_and_export(
            expediente_id,
            actor_role=actor["role"],
            actor_id=actor["actor_id"],
            correlation_id=actor["correlation_id"],
        )
        return _serialize(expediente)

    return app


app = create_app()
