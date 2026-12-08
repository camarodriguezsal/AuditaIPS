"""Puertos secundarios de BC-2 (Acuerdos de Voluntades y Motor RAG Híbrido)."""

from __future__ import annotations

from datetime import date
from typing import Protocol, runtime_checkable

from audita_ips.bc2_conocimiento.domain.models import (
    AcuerdoVoluntades,
    CitaVerificada,
    NormativeChunk,
    RegimenSalud,
)


@runtime_checkable
class AcuerdoRepositoryPort(Protocol):
    """Puerto de persistencia de Acuerdos de Voluntades IPS-EPS."""

    def save_acuerdo(self, acuerdo: AcuerdoVoluntades) -> None: ...
    def list_by_eps_regimen(
        self, nit_eps: str, regimen: RegimenSalud
    ) -> list[AcuerdoVoluntades]: ...
    def find_active(
        self, nit_eps: str, on_date: date, regimen: RegimenSalud | None = None
    ) -> AcuerdoVoluntades | None: ...


@runtime_checkable
class NormativeRagPort(Protocol):
    """Puerto de indexación y recuperación RAG híbrida (pgvector + BM25)."""

    def index_chunks(self, chunks: list[NormativeChunk]) -> int: ...

    def hybrid_search(
        self,
        query: str,
        *,
        limit: int = 4,
        modalidad: str | None = None,
        codigo_glosa: str | None = None,
    ) -> list[CitaVerificada]: ...

    def get_chunk(self, chunk_id: str) -> NormativeChunk | None: ...
