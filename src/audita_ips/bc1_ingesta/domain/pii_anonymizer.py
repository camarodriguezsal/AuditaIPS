"""Pseudonimización obligatoria de doble pase PII/PHI (Ley 1581/2012, NFR-07)."""

from __future__ import annotations

import copy
import re
from typing import Any

from audita_ips.bc1_ingesta.domain.models import AnonymizationOutcome

# Pase 1: Reglas determinísticas regex para PII colombiano
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_PHONE_RE = re.compile(r"\b(?:\+?57[\s-]?)?3\d{2}[\s-]?\d{3}[\s-]?\d{4}\b")
_CC_LABEL_RE = re.compile(
    r"(?i)\b(?:CC|C\.C\.|TI|T\.I\.|CE|C\.E\.|c[eé]dula|documento|identificaci[oó]n|HC|historia\s+cl[ií]nica)"
    r"[\s:#-]*([0-9]{6,12})\b"
)
_ADDRESS_RE = re.compile(
    r"(?i)\b(?:Calle|Carrera|Cra\.?|Cl\.?|Avenida|Av\.?|Diagonal|Transversal)\s+"
    r"\d+[A-Z]?\s*(?:#|No\.?|N°)\s*\d+[A-Z]?\s*-\s*\d+\b"
)
# Pase 1b (NER léxico ligero): Nombres tras etiquetas clínicas o de paciente
_NAME_LABEL_RE = re.compile(
    r"(?i)\b(Paciente|Nombre(?:\s+completo)?|Sr\.?|Sra\.?|Usuario)\s*:\s*"
    r"([A-ZÁÉÍÓÚÑ][a-záéíóúñ]+(?:\s+[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+){1,3})"
)

# Pase 2: Verificador independiente de fuga residual
_RESIDUAL_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("EMAIL", _EMAIL_RE),
    ("PHONE_CO", _PHONE_RE),
    ("ADDRESS_CO", _ADDRESS_RE),
    ("DOCUMENT_ID", re.compile(r"(?i)\b(?:CC|C\.C\.|c[eé]dula|HC)[\s:#-]*\d{6,12}\b")),
)


def anonymize_clinical_text(
    text: str,
    *,
    known_identifiers: list[tuple[str, str]] | None = None,
    force_residual_leak: bool = False,
) -> AnonymizationOutcome:
    """Ejecuta doble pase de pseudonimización sobre texto clínico (epicrisis/notas)."""
    token_map: dict[str, tuple[str, str]] = {}
    counters: dict[str, int] = {}

    def _register(category: str, raw_value: str) -> str:
        clean_val = raw_value.strip()
        for existing_tok, (_, existing_val) in token_map.items():
            if existing_val == clean_val:
                return existing_tok
        counters[category] = counters.get(category, 0) + 1
        token = f"[{category}_{counters[category]:03d}]"
        token_map[token] = (category, clean_val)
        return token

    result = text

    # Reemplazar identificadores conocidos del RIPS (p. ej. numDocumentoIdentificacion)
    for category, value in known_identifiers or []:
        val = value.strip()
        if val and len(val) >= 5 and val in result:
            tok = _register(category, val)
            result = result.replace(val, tok)

    # Pase 1: Regex + NER léxico basado en etiquetas
    result = _EMAIL_RE.sub(lambda m: _register("EMAIL", m.group(0)), result)
    result = _PHONE_RE.sub(lambda m: _register("TELEFONO", m.group(0)), result)
    result = _ADDRESS_RE.sub(lambda m: _register("DIRECCION", m.group(0)), result)

    def _replace_cc(match: re.Match[str]) -> str:
        full = match.group(0)
        number = match.group(1)
        tok = _register("DOC_ID", number)
        return full.replace(number, tok)

    result = _CC_LABEL_RE.sub(_replace_cc, result)

    def _replace_name(match: re.Match[str]) -> str:
        label = match.group(1)
        name = match.group(2)
        tok = _register("PACIENTE", name)
        return f"{label}: {tok}"

    result = _NAME_LABEL_RE.sub(_replace_name, result)

    # Pase 2: Verificador independiente de fugas residuales
    leaks: list[str] = []
    if force_residual_leak:
        leaks.append("FORCED_TEST_RESIDUAL_PII")
    for leak_type, pattern in _RESIDUAL_PATTERNS:
        if pattern.search(result):
            leaks.append(leak_type)

    return AnonymizationOutcome(
        anonymized_text=result,
        token_map=token_map,
        residual_leaks=tuple(leaks),
    )


def anonymize_rips_structure(
    rips_payload: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, tuple[str, str]]]:
    """Pseudonimiza los identificadores personales dentro de la estructura RIPS JSON."""
    cloned = copy.deepcopy(rips_payload)
    token_map: dict[str, tuple[str, str]] = {}
    doc_counter = 0

    for usuario in cloned.get("usuarios", []):
        if not isinstance(usuario, dict):
            continue
        raw_doc = str(usuario.get("numDocumentoIdentificacion", "")).strip()
        if raw_doc:
            doc_counter += 1
            tok = f"[RIPS_DOC_{doc_counter:03d}]"
            token_map[tok] = ("RIPS_DOC_ID", raw_doc)
            usuario["numDocumentoIdentificacion"] = tok
        raw_name = str(usuario.get("nombreCompleto", "")).strip()
        if raw_name:
            tok_name = f"[RIPS_PACIENTE_{doc_counter:03d}]"
            token_map[tok_name] = ("RIPS_PACIENTE", raw_name)
            usuario["nombreCompleto"] = tok_name

    return cloned, token_map
