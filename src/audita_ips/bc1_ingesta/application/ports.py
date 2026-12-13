"""Puertos secundarios de BC-1 (Bóveda PII AES-256-GCM y Repositorio de Paquetes)."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from audita_ips.bc1_ingesta.domain.models import PaqueteFacturacion


@runtime_checkable
class PiiVaultPort(Protocol):
    """Puerto hacia la bóveda cifrada local AES-256-GCM (ADR-001)."""

    def store_tokens(
        self,
        paquete_id: str,
        token_map: dict[str, tuple[str, str]],
    ) -> None: ...

    def depseudonymize_text(self, paquete_id: str, anonymized_text: str) -> str: ...


@runtime_checkable
class PaqueteRepositoryPort(Protocol):
    """Puerto de persistencia de paquetes anonimizados de BC-1."""

    def save_paquete(self, paquete: PaqueteFacturacion) -> None: ...
    def get_paquete(self, paquete_id: str) -> PaqueteFacturacion | None: ...
    def list_paquetes(self) -> list[PaqueteFacturacion]: ...
