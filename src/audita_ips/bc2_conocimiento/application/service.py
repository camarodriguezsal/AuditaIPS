"""Casos de uso de BC-2: Acuerdos de Voluntades (RF-03) y RAG Normativo (RF-04)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from uuid import uuid4

from audita_ips.bc2_conocimiento.application.ports import (
    AcuerdoRepositoryPort,
    NormativeRagPort,
)
from audita_ips.bc2_conocimiento.domain.models import (
    AcuerdoVoluntades,
    CitaVerificada,
    ManualTarifario,
    NormativeChunk,
    RegimenSalud,
)
from audita_ips.bc2_conocimiento.domain.normative_seed import DEFAULT_NORMATIVE_CHUNKS
from audita_ips.shared.errors import ConflictError, ValidationError


class ConocimientoService:
    """Gestiona vigencias contractuales sin solapamiento e índice RAG normativo."""

    def __init__(
        self,
        *,
        acuerdo_repo: AcuerdoRepositoryPort,
        rag_store: NormativeRagPort,
    ) -> None:
        self._acuerdo_repo = acuerdo_repo
        self._rag_store = rag_store

    def seed_default_normativa(self) -> int:
        """Indexa los artículos base de Res. 2284/2023, Ley 1438/2011 y Res. 2275/2023."""
        return self._rag_store.index_chunks(list(DEFAULT_NORMATIVE_CHUNKS))

    def register_acuerdo(
        self,
        *,
        nit_eps: str,
        nombre_eps: str,
        regimen: str,
        manual_tarifario: str,
        factor_porcentaje: Decimal,
        vigencia_inicio: date,
        vigencia_fin: date,
    ) -> AcuerdoVoluntades:
        if not nit_eps.strip():
            raise ValidationError("nit_eps es obligatorio.")
        if vigencia_fin < vigencia_inicio:
            raise ValidationError("vigencia_fin no puede ser anterior a vigencia_inicio.")
        if factor_porcentaje <= Decimal("0"):
            raise ValidationError("factor_porcentaje debe ser positivo.")

        try:
            regimen_enum = RegimenSalud(regimen.strip().upper())
            manual_enum = ManualTarifario(manual_tarifario.strip().upper())
        except ValueError as exc:
            raise ValidationError(f"Valor contractual inválido: {exc}") from exc

        existing = self._acuerdo_repo.list_by_eps_regimen(nit_eps.strip(), regimen_enum)
        candidate = AcuerdoVoluntades(
            acuerdo_id=f"ACU-{uuid4().hex[:10].upper()}",
            nit_eps=nit_eps.strip(),
            nombre_eps=nombre_eps.strip() or f"EPS {nit_eps.strip()}",
            regimen=regimen_enum,
            manual_tarifario=manual_enum,
            factor_porcentaje=factor_porcentaje,
            vigencia_inicio=vigencia_inicio,
            vigencia_fin=vigencia_fin,
            version=len(existing) + 1,
        )

        for prev in existing:
            if candidate.overlaps_with(prev):
                raise ConflictError(
                    f"Vigencia solapada con el acuerdo existente '{prev.acuerdo_id}' "
                    f"({prev.vigencia_inicio} a {prev.vigencia_fin}) para EPS {nit_eps} "
                    f"y régimen {regimen_enum.value}."
                )

        self._acuerdo_repo.save_acuerdo(candidate)
        return candidate

    def get_active_acuerdo(
        self,
        nit_eps: str,
        on_date: date | None = None,
        regimen: RegimenSalud | None = None,
    ) -> AcuerdoVoluntades | None:
        return self._acuerdo_repo.find_active(nit_eps, on_date or date.today(), regimen)

    def index_normative_chunks(self, chunks: list[NormativeChunk]) -> int:
        if not chunks:
            raise ValidationError("Debe suministrar al menos un fragmento normativo.")
        return self._rag_store.index_chunks(chunks)

    def search_normativa(
        self,
        query: str,
        *,
        limit: int = 4,
        modalidad: str | None = None,
        codigo_glosa: str | None = None,
    ) -> list[CitaVerificada]:
        if not query.strip():
            raise ValidationError("La consulta normativa no puede estar vacía.")
        if limit <= 0 or limit > 20:
            raise ValidationError("limit debe estar entre 1 y 20.")
        return self._rag_store.hybrid_search(
            query.strip(),
            limit=limit,
            modalidad=modalidad,
            codigo_glosa=codigo_glosa,
        )
