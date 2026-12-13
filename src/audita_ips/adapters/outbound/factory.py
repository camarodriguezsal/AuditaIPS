"""Fábrica centralizada de composición hexagonal (único punto de cableado)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

from dotenv import load_dotenv

from audita_ips.adapters.outbound.langgraph_agents import (
    LangGraphGlosaDefenseAgent,
    LangGraphPreAuditAgent,
)
from audita_ips.adapters.outbound.memory_stores import (
    InMemoryAcuerdoRepository,
    InMemoryAuditLog,
    InMemoryGlosaRepository,
    InMemoryHybridRagStore,
    InMemoryPaqueteRepository,
    InMemoryPreAuditRepository,
)
from audita_ips.adapters.outbound.observability import configure_mlflow_tracing
from audita_ips.adapters.outbound.pii_vault import AesGcmPiiVault
from audita_ips.bc1_ingesta.application.service import IngestaService
from audita_ips.bc2_conocimiento.application.ports import NormativeRagPort
from audita_ips.bc2_conocimiento.application.service import ConocimientoService
from audita_ips.bc3_preauditoria.application.service import PreAuditService
from audita_ips.bc4_glosas.application.service import GlosaService
from audita_ips.shared.events import InMemoryEventBus
from audita_ips.shared.logging import get_logger, log_event
from audita_ips.shared.resilience import CircuitBreaker

_logger = get_logger("audita_ips.adapters.factory")


@dataclass
class AuditaIPSContainer:
    """Contenedor de servicios hexagonales compartido por FastAPI, CLI y MCPServer."""

    ingesta: IngestaService
    conocimiento: ConocimientoService
    pre_audit: PreAuditService
    glosas: GlosaService
    event_bus: InMemoryEventBus
    audit_log: InMemoryAuditLog
    pii_vault: AesGcmPiiVault
    rag_backend: str
    llm_configured: bool
    database_url: str


def create_container(
    *,
    force_in_memory: bool = False,
    pre_audit_llm_runner: Any | None = None,
    glosa_llm_runner: Any | None = None,
    api_key_override: str | None = None,
) -> AuditaIPSContainer:
    """Construye y cablea los 4 Bounded Contexts respetando ADR-001..ADR-005."""
    if not force_in_memory:
        load_dotenv(override=False)
    configure_mlflow_tracing()

    database_url = os.getenv("DATABASE_URL", "sqlite:///./auditaips_dev.db")
    gemini_api_key = (
        api_key_override
        if api_key_override is not None
        else os.getenv("GEMINI_API_KEY", "").strip()
    )
    rag_store: NormativeRagPort
    rag_backend = "in_memory_hybrid"

    if (
        not force_in_memory
        and database_url.startswith("postgresql://")
        and gemini_api_key
    ):
        try:
            from audita_ips.adapters.outbound.pgvector_rag_store import (
                PgVectorNormativeRagStore,
            )

            dims = int(os.getenv("GEMINI_EMBEDDING_DIMENSIONS", "768"))
            rag_store = PgVectorNormativeRagStore(database_url, dimensions=dims)
            rag_backend = "pgvector_hnsw_hybrid"
        except Exception as exc:  # noqa: BLE001
            log_event(
                _logger,
                "pgvector_unavailable_falling_back_to_memory",
                correlation_id="BOOT",
                bounded_context="BC-2",
                error=type(exc).__name__,
            )
            rag_store = InMemoryHybridRagStore()
    else:
        rag_store = InMemoryHybridRagStore()

    event_bus = InMemoryEventBus()
    audit_log = InMemoryAuditLog()
    pii_vault = AesGcmPiiVault()
    paquete_repo = InMemoryPaqueteRepository()
    acuerdo_repo = InMemoryAcuerdoRepository()
    dictamen_repo = InMemoryPreAuditRepository()
    glosa_repo = InMemoryGlosaRepository()

    ingesta = IngestaService(
        paquete_repo=paquete_repo,
        pii_vault=pii_vault,
        event_bus=event_bus,
    )
    conocimiento = ConocimientoService(
        acuerdo_repo=acuerdo_repo,
        rag_store=rag_store,
    )
    conocimiento.seed_default_normativa()

    cb_threshold = float(os.getenv("CIRCUIT_BREAKER_THRESHOLD", "0.5"))
    cb_window = float(os.getenv("CIRCUIT_BREAKER_WINDOW_SECONDS", "30"))
    cb = CircuitBreaker(failure_threshold=cb_threshold, window_seconds=cb_window)

    pre_audit_agent = LangGraphPreAuditAgent(
        rag_store=rag_store,
        circuit_breaker=cb,
        api_key=gemini_api_key,
        llm_runner=pre_audit_llm_runner,
    )
    pre_audit = PreAuditService(
        ingesta_service=ingesta,
        conocimiento_service=conocimiento,
        agent=pre_audit_agent,
        dictamen_repo=dictamen_repo,
        event_bus=event_bus,
    )

    glosa_agent = LangGraphGlosaDefenseAgent(
        rag_store=rag_store,
        circuit_breaker=cb,
        api_key=gemini_api_key,
        llm_runner=glosa_llm_runner,
    )
    glosas = GlosaService(
        ingesta_service=ingesta,
        pre_audit_service=pre_audit,
        defense_agent=glosa_agent,
        glosa_repo=glosa_repo,
        pii_vault=pii_vault,
        audit_log=audit_log,
        event_bus=event_bus,
    )

    return AuditaIPSContainer(
        ingesta=ingesta,
        conocimiento=conocimiento,
        pre_audit=pre_audit,
        glosas=glosas,
        event_bus=event_bus,
        audit_log=audit_log,
        pii_vault=pii_vault,
        rag_backend=rag_backend,
        llm_configured=bool(gemini_api_key),
        database_url=database_url,
    )
