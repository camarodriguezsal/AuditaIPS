"""Repositorios en memoria y RAG híbrido determinista para pruebas 100% offline."""

from __future__ import annotations

import math
import re
from collections import Counter
from datetime import UTC, date, datetime
from typing import Any

from audita_ips.bc1_ingesta.domain.models import PaqueteFacturacion
from audita_ips.bc2_conocimiento.domain.models import (
    AcuerdoVoluntades,
    CitaVerificada,
    NormativeChunk,
    RegimenSalud,
)
from audita_ips.bc3_preauditoria.domain.models import DictamenPreAuditoria
from audita_ips.bc4_glosas.domain.models import ExpedienteGlosa

_WORD_RE = re.compile(r"[a-záéíóúñ0-9]+", re.IGNORECASE)


def _tokenize(text: str) -> list[str]:
    return [tok.lower() for tok in _WORD_RE.findall(text)]


def _cosine_bow(a: Counter[str], b: Counter[str]) -> float:
    if not a or not b:
        return 0.0
    common = set(a.keys()) & set(b.keys())
    dot = sum(a[k] * b[k] for k in common)
    norm_a = math.sqrt(sum(v * v for v in a.values()))
    norm_b = math.sqrt(sum(v * v for v in b.values()))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


class InMemoryPaqueteRepository:
    def __init__(self) -> None:
        self._items: dict[str, PaqueteFacturacion] = {}

    def save_paquete(self, paquete: PaqueteFacturacion) -> None:
        self._items[paquete.paquete_id] = paquete

    def get_paquete(self, paquete_id: str) -> PaqueteFacturacion | None:
        return self._items.get(paquete_id)

    def list_paquetes(self) -> list[PaqueteFacturacion]:
        return list(self._items.values())


class InMemoryAcuerdoRepository:
    def __init__(self) -> None:
        self._items: list[AcuerdoVoluntades] = []

    def save_acuerdo(self, acuerdo: AcuerdoVoluntades) -> None:
        self._items.append(acuerdo)

    def list_by_eps_regimen(
        self, nit_eps: str, regimen: RegimenSalud
    ) -> list[AcuerdoVoluntades]:
        return [a for a in self._items if a.nit_eps == nit_eps and a.regimen == regimen]

    def find_active(
        self, nit_eps: str, on_date: date, regimen: RegimenSalud | None = None
    ) -> AcuerdoVoluntades | None:
        for a in reversed(self._items):
            if a.nit_eps != nit_eps:
                continue
            if regimen is not None and a.regimen != regimen:
                continue
            if a.vigencia_inicio <= on_date <= a.vigencia_fin:
                return a
        return None


class InMemoryHybridRagStore:
    """Doble en memoria de NormativeRagPort con puntuación híbrida (coseno + BM25 léxico)."""

    def __init__(self) -> None:
        self._chunks: dict[str, NormativeChunk] = {}

    def index_chunks(self, chunks: list[NormativeChunk]) -> int:
        for chunk in chunks:
            self._chunks[chunk.chunk_id] = chunk
        return len(chunks)

    def get_chunk(self, chunk_id: str) -> NormativeChunk | None:
        return self._chunks.get(chunk_id)

    def hybrid_search(
        self,
        query: str,
        *,
        limit: int = 4,
        modalidad: str | None = None,
        codigo_glosa: str | None = None,
    ) -> list[CitaVerificada]:
        query_tokens = _tokenize(query)
        query_vec = Counter(query_tokens)
        mod_upper = modalidad.strip().upper() if modalidad else None
        glosa_upper = codigo_glosa.strip().upper() if codigo_glosa else None
        glosa_prefix = glosa_upper[:2] if glosa_upper else None

        scored: list[tuple[float, NormativeChunk]] = []
        for chunk in self._chunks.values():
            full_text = f"{chunk.fuente} {chunk.articulo} {chunk.numeral} {chunk.contenido}"
            doc_vec = Counter(_tokenize(full_text))
            vec_score = _cosine_bow(query_vec, doc_vec)

            # Componente léxico (BM25 simplificado por coincidencia de términos y metadatos)
            lexical_hits = sum(1 for tok in set(query_tokens) if tok in doc_vec)
            bm25_score = lexical_hits / max(len(set(query_tokens)), 1)

            boost = 0.0
            if mod_upper and mod_upper in chunk.modalidades:
                boost += 0.35
            if glosa_upper and (
                glosa_upper in chunk.codigos_glosa
                or (glosa_prefix and glosa_prefix in chunk.codigos_glosa)
            ):
                boost += 0.45

            total_score = round(0.55 * vec_score + 0.45 * bm25_score + boost, 4)
            if total_score > 0.0:
                scored.append((total_score, chunk))

        scored.sort(key=lambda item: item[0], reverse=True)
        return [
            CitaVerificada(
                chunk_id=chunk.chunk_id,
                fuente=chunk.fuente,
                articulo=chunk.articulo,
                numeral=chunk.numeral,
                extracto=chunk.contenido,
                score=min(1.0, score),
            )
            for score, chunk in scored[:limit]
        ]


class InMemoryPreAuditRepository:
    def __init__(self) -> None:
        self._items: dict[str, DictamenPreAuditoria] = {}

    def save_dictamen(self, dictamen: DictamenPreAuditoria) -> None:
        self._items[dictamen.dictamen_id] = dictamen

    def get_dictamen(self, dictamen_id: str) -> DictamenPreAuditoria | None:
        return self._items.get(dictamen_id)

    def get_latest_by_paquete(self, paquete_id: str) -> DictamenPreAuditoria | None:
        matches = [d for d in self._items.values() if d.paquete_id == paquete_id]
        return matches[-1] if matches else None


class InMemoryGlosaRepository:
    def __init__(self) -> None:
        self._items: dict[str, ExpedienteGlosa] = {}

    def save_expediente(self, expediente: ExpedienteGlosa) -> None:
        self._items[expediente.expediente_id] = expediente

    def get_expediente(self, expediente_id: str) -> ExpedienteGlosa | None:
        return self._items.get(expediente_id)

    def list_expedientes(self) -> list[ExpedienteGlosa]:
        return list(self._items.values())


class InMemoryAuditLog:
    def __init__(self) -> None:
        self._entries: list[dict[str, Any]] = []

    def append(
        self,
        *,
        correlation_id: str,
        actor_role: str,
        actor_id: str,
        bounded_context: str,
        accion: str,
        entidad_id: str,
        metadata_sin_pii: dict[str, Any],
    ) -> None:
        self._entries.append(
            {
                "log_id": len(self._entries) + 1,
                "correlation_id": correlation_id,
                "actor_role": actor_role,
                "actor_id": actor_id,
                "bounded_context": bounded_context,
                "accion": accion,
                "entidad_id": entidad_id,
                "metadata_sin_pii": dict(metadata_sin_pii),
                "created_at": datetime.now(UTC).isoformat(),
            }
        )

    def list_entries(self, entidad_id: str | None = None) -> list[dict[str, Any]]:
        if entidad_id is None:
            return list(self._entries)
        return [e for e in self._entries if e["entidad_id"] == entidad_id]
