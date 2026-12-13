"""Excepciones de dominio y aplicación independientes de transporte HTTP/CLI/MCP."""

from __future__ import annotations


class AuditaIPSError(Exception):
    """Error base del dominio AuditaIPS."""

    code: str = "AUDITAIPS_ERROR"
    http_status: int = 400

    def __init__(self, message: str, *, details: dict | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}


class ValidationError(AuditaIPSError):
    """Error de validación de esquema RIPS, datos de entrada o invariantes de dominio."""

    code = "VALIDATION_ERROR"
    http_status = 422


class PiiLeakDetectedError(AuditaIPSError):
    """Bloqueo obligatorio cuando el segundo pase detecta PII/PHI residual (NFR-07)."""

    code = "PII_LEAK_DETECTED"
    http_status = 422


class ConflictError(AuditaIPSError):
    """Conflicto de negocio (p. ej. vigencias solapadas en Acuerdo de Voluntades)."""

    code = "CONFLICT_ERROR"
    http_status = 409


class NotFoundError(AuditaIPSError):
    """Recurso o agregado no encontrado."""

    code = "NOT_FOUND"
    http_status = 404


class AuthorizationError(AuditaIPSError):
    """Fallo de control de acceso RBAC o compuerta HITL (solo AUDITOR_MEDICO)."""

    code = "FORBIDDEN"
    http_status = 403
