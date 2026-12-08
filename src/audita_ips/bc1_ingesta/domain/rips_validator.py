"""Validador determinístico de esquema RIPS JSON según Resolución 2275 de 2023."""

from __future__ import annotations

import re
from typing import Any

from audita_ips.bc1_ingesta.domain.models import RipsValidationResult

_CUPS_RE = re.compile(r"^[0-9A-Z]{6}$")
_CIE10_RE = re.compile(r"^[A-Z][0-9]{2}[0-9A-Z]?$")
_NIT_RE = re.compile(r"^\d{6,12}(-\d)?$")


def validate_rips_json(rips_payload: dict[str, Any]) -> RipsValidationResult:
    """Valida determinísticamente la estructura mínima obligatoria RIPS Res. 2275/2023."""
    errors: list[str] = []
    if not isinstance(rips_payload, dict):
        return RipsValidationResult(
            is_valid=False,
            errors=("El payload RIPS debe ser un objeto JSON.",),
        )

    num_doc_obligado = str(rips_payload.get("numDocumentoIdObligado", "")).strip()
    num_factura = str(rips_payload.get("numFactura", "")).strip()
    if not num_doc_obligado or not _NIT_RE.match(num_doc_obligado):
        errors.append("numDocumentoIdObligado (NIT IPS) es obligatorio y debe ser numérico válido.")
    if not num_factura:
        errors.append("numFactura es obligatorio en RIPS Res. 2275/2023.")

    usuarios = rips_payload.get("usuarios")
    if not isinstance(usuarios, list) or len(usuarios) == 0:
        errors.append("usuarios debe ser una lista no vacía.")
        return RipsValidationResult(is_valid=False, errors=tuple(errors))

    procedimientos_count = 0
    diagnosticos_count = 0

    for idx, usuario in enumerate(usuarios):
        if not isinstance(usuario, dict):
            errors.append(f"usuarios[{idx}] debe ser un objeto.")
            continue
        if not str(usuario.get("tipoDocumentoIdentificacion", "")).strip():
            errors.append(f"usuarios[{idx}].tipoDocumentoIdentificacion es obligatorio.")
        if not str(usuario.get("numDocumentoIdentificacion", "")).strip():
            errors.append(f"usuarios[{idx}].numDocumentoIdentificacion es obligatorio.")
        servicios = usuario.get("servicios")
        if not isinstance(servicios, dict):
            errors.append(f"usuarios[{idx}].servicios es obligatorio.")
            continue

        for proc_idx, proc in enumerate(servicios.get("procedimientos", [])):
            procedimientos_count += 1
            cod_proc = str(proc.get("codProcedimiento", "")).strip().upper()
            cod_diag = str(proc.get("codDiagnosticoPrincipal", "")).strip().upper()
            valor = proc.get("vrServicio")
            if not _CUPS_RE.match(cod_proc):
                errors.append(
                    f"usuarios[{idx}].procedimientos[{proc_idx}].codProcedimiento "
                    f"'{cod_proc}' no cumple formato CUPS de 6 caracteres."
                )
            if not _CIE10_RE.match(cod_diag):
                errors.append(
                    f"usuarios[{idx}].procedimientos[{proc_idx}].codDiagnosticoPrincipal "
                    f"'{cod_diag}' no cumple formato CIE-10."
                )
            else:
                diagnosticos_count += 1
            if not isinstance(valor, (int, float)) or valor <= 0:
                errors.append(
                    f"usuarios[{idx}].procedimientos[{proc_idx}].vrServicio "
                    "debe ser un valor positivo en COP."
                )

        for cons_idx, cons in enumerate(servicios.get("consultas", [])):
            procedimientos_count += 1
            cod_cons = str(cons.get("codConsulta", "")).strip().upper()
            cod_diag = str(cons.get("codDiagnosticoPrincipal", "")).strip().upper()
            valor = cons.get("vrServicio")
            if not _CUPS_RE.match(cod_cons):
                errors.append(
                    f"usuarios[{idx}].consultas[{cons_idx}].codConsulta "
                    f"'{cod_cons}' no cumple formato CUPS."
                )
            if not _CIE10_RE.match(cod_diag):
                errors.append(
                    f"usuarios[{idx}].consultas[{cons_idx}].codDiagnosticoPrincipal "
                    f"'{cod_diag}' no cumple formato CIE-10."
                )
            else:
                diagnosticos_count += 1
            if not isinstance(valor, (int, float)) or valor <= 0:
                errors.append(
                    f"usuarios[{idx}].consultas[{cons_idx}].vrServicio "
                    "debe ser un valor positivo en COP."
                )

    if procedimientos_count == 0:
        errors.append("Debe existir al menos un procedimiento o consulta en servicios.")

    return RipsValidationResult(
        is_valid=len(errors) == 0,
        errors=tuple(errors),
        procedimientos_count=procedimientos_count,
        diagnosticos_count=diagnosticos_count,
    )
