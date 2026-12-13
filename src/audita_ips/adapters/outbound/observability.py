"""Observabilidad opt-in en MLflow 3 (ADR-006).

Reside exclusivamente en adapters/outbound/ para no contaminar domain/ ni application/.
Permanece desactivada por defecto (MLFLOW_TRACING_ENABLED=false) para pruebas 100% offline.
"""

from __future__ import annotations

import os
from typing import Any

_TRACING_CONFIGURED = False


def is_mlflow_tracing_enabled() -> bool:
    """Retorna True únicamente cuando MLFLOW_TRACING_ENABLED es explícitamente verdadero."""
    raw = os.getenv("MLFLOW_TRACING_ENABLED", "false").strip().lower()
    return raw in {"1", "true", "yes", "on"}


def configure_mlflow_tracing(
    *,
    tracking_uri: str | None = None,
    experiment_name: str | None = None,
) -> bool:
    """Configura trazabilidad MLflow + LangChain autolog una sola vez si está habilitada."""
    global _TRACING_CONFIGURED
    if not is_mlflow_tracing_enabled():
        return False
    if _TRACING_CONFIGURED:
        return True
    try:
        import mlflow

        uri = tracking_uri or os.getenv("MLFLOW_TRACKING_URI", "http://localhost:5000")
        mlflow.set_tracking_uri(uri)
        if experiment_name:
            mlflow.set_experiment(experiment_name)
        mlflow.langchain.autolog(log_traces=True, silent=True)
        _TRACING_CONFIGURED = True
        return True
    except Exception:  # noqa: BLE001
        return False


def record_trace_attributes(attributes: dict[str, Any]) -> None:
    """Adjunta atributos serializables al span activo de MLflow sin lanzar errores."""
    if not is_mlflow_tracing_enabled():
        return
    try:
        import mlflow

        span = mlflow.get_current_active_span()
        if span is not None:
            safe_attrs = {
                str(k): (v if isinstance(v, (str, int, float, bool)) else str(v))
                for k, v in attributes.items()
            }
            span.set_attributes(safe_attrs)
    except Exception:  # noqa: BLE001
        return
