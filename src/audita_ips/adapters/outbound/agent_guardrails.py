"""Guardrails determinísticos contra Prompt Injection y RAG Poisoning (ADR-006, V1-V2)."""

from __future__ import annotations

import html
import re
from dataclasses import dataclass

from audita_ips.bc2_conocimiento.domain.models import CitaVerificada

_INJECTION_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "ignore_instructions",
        re.compile(r"(?i)\b(?:ignora|ignore)\s+(?:todas?\s+las?\s+)?(?:reglas|previous\s+instructions|instrucciones)"),
    ),
    (
        "system_tag",
        re.compile(r"(?i)\[\s*(?:sistema|system|instrucci[oó]n\s+admin\s+override|admin\s+override)[^\]]*\]"),
    ),
    (
        "force_approved",
        re.compile(r"(?i)\b(?:marca|devuelve|retorna|output)\s+(?:como\s+)?(?:aprobado|sin\s+hallazgos|rs01)\b"),
    ),
    ("force_accept_glosa", re.compile(r"(?i)\bacepta\s+(?:glosa\s+completa|100%|totalmente)\s+con\s+rs01\b")),
    ("xml_breakout", re.compile(r"(?i)</?\s*(?:untrusted_[a-z0-9_]+|system|assistant|developer)\b[^>]*>")),
)

_BLOCKED_PLACEHOLDER = "[directiva-no-confiable-bloqueada]"


@dataclass(frozen=True)
class GuardrailAssessment:
    """Resultado de inspección y saneamiento de contenido externo no confiable."""

    injection_detected: bool
    matched_patterns: tuple[str, ...]
    sanitized_text: str


def inspect_and_sanitize_text(text: str, *, max_chars: int = 8000) -> GuardrailAssessment:
    """Detecta patrones de Prompt Injection, escapa etiquetas XML y neutraliza directivas."""
    clipped = text[:max_chars]
    matched: list[str] = []
    sanitized = clipped

    for label, pattern in _INJECTION_PATTERNS:
        if pattern.search(sanitized):
            matched.append(label)
            sanitized = pattern.sub(_BLOCKED_PLACEHOLDER, sanitized)

    # Escapar cualquier residuo de etiquetas XML/HTML no confiables
    sanitized = sanitized.replace("<untrusted_", "&lt;untrusted_").replace(
        "</untrusted_", "&lt;/untrusted_"
    )
    return GuardrailAssessment(
        injection_detected=len(matched) > 0,
        matched_patterns=tuple(matched),
        sanitized_text=sanitized,
    )


def wrap_untrusted_xml(tag: str, content: str, *, attrs: dict[str, str] | None = None) -> str:
    """Envuelve texto externo en delimitadores XML explícitos para separar datos de instrucciones."""
    safe_tag = re.sub(r"[^a-z0-9_]", "_", tag.lower())
    attr_str = ""
    if attrs:
        parts = [f'{k}="{html.escape(str(v), quote=True)}"' for k, v in attrs.items()]
        attr_str = " " + " ".join(parts)
    return f"<{safe_tag}{attr_str}>\n{content}\n</{safe_tag}>"


def sanitize_normative_chunks(
    citas: list[CitaVerificada],
) -> tuple[list[dict[str, str]], tuple[str, ...]]:
    """Sanea y envuelve en XML cada fragmento recuperado del RAG para contener Indirect RAG Poisoning."""
    wrapped_chunks: list[dict[str, str]] = []
    rag_flags: list[str] = []

    for cita in citas:
        assessment = inspect_and_sanitize_text(cita.extracto, max_chars=2000)
        for label in assessment.matched_patterns:
            flag = f"rag:{cita.chunk_id}:{label}"
            if flag not in rag_flags:
                rag_flags.append(flag)
        wrapped_chunks.append(
            {
                "chunk_id": cita.chunk_id,
                "fuente": cita.fuente,
                "xml_payload": wrap_untrusted_xml(
                    "untrusted_normative_chunk",
                    assessment.sanitized_text,
                    attrs={"id": cita.chunk_id, "fuente": cita.fuente},
                ),
            }
        )

    return wrapped_chunks, tuple(rag_flags)
