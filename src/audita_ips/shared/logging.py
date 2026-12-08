"""Logging JSON estructurado exclusivo a sys.stderr (regla MCP stdio y cero PII)."""

from __future__ import annotations

import json
import logging
import sys
from datetime import UTC, datetime
from typing import Any


class _JsonStderrFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        extra_fields = getattr(record, "structured", None)
        if isinstance(extra_fields, dict):
            payload.update(extra_fields)
        return json.dumps(payload, ensure_ascii=False, default=str)


def get_logger(name: str) -> logging.Logger:
    """Retorna un logger configurado exclusivamente hacia sys.stderr en formato JSON."""
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stderr)
        handler.setFormatter(_JsonStderrFormatter())
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        logger.propagate = False
    return logger


def log_event(
    logger: logging.Logger,
    message: str,
    *,
    correlation_id: str,
    bounded_context: str,
    level: int = logging.INFO,
    **fields: Any,
) -> None:
    """Emite un evento estructurado sin PII a sys.stderr."""
    logger.log(
        level,
        message,
        extra={
            "structured": {
                "correlation_id": correlation_id,
                "bounded_context": bounded_context,
                **fields,
            }
        },
    )
