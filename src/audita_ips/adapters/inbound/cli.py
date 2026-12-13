"""Adaptador primario CLI (Typer) compartiendo casos de uso y dominio puro."""

from __future__ import annotations

import json
from dataclasses import asdict
from datetime import date
from decimal import Decimal
from typing import Any

import typer

from audita_ips.adapters.outbound.factory import create_container
from audita_ips.bc2_conocimiento.domain.models import ManualTarifario
from audita_ips.bc3_preauditoria.domain.tariff_catalog import calculate_tariff_deterministic
from audita_ips.bc4_glosas.domain.colombian_calendar import calculate_glosa_deadline
from audita_ips.shared.errors import AuditaIPSError

app = typer.Typer(
    name="audita-ips",
    help="CLI operativa de AuditaIPS (paridad hexagonal con FastAPI y MCPServer).",
)


def _echo_json(data: Any) -> None:
    typer.echo(json.dumps(data, ensure_ascii=False, indent=2, default=str))


@app.command("health")
def health() -> None:
    """Verifica el estado operativo del contenedor AuditaIPS."""
    ctx = create_container()
    _echo_json(
        {
            "status": "ok",
            "rag_backend": ctx.rag_backend,
            "llm_configured": ctx.llm_configured,
        }
    )


@app.command("tariff")
def tariff(
    cups: str = typer.Argument(..., help="Código CUPS de 6 caracteres (p. ej. 890701)"),
    cie10: str = typer.Argument(..., help="Código CIE-10 (p. ej. J189)"),
    billed: str = typer.Argument(..., help="Valor facturado en COP (p. ej. 150000)"),
    manual: str = typer.Option("SOAT_UVT", help="SOAT_UVT o ISS_2001"),
    factor: str = typer.Option("1.00", help="Factor contractual (p. ej. 1.00 o 1.30)"),
) -> None:
    """Calcula tarifa determinística SOAT/ISS sin LLM (Zero-Hallucination Math)."""
    try:
        res = calculate_tariff_deterministic(
            cups_code=cups,
            cie10_code=cie10,
            valor_facturado_cop=Decimal(billed),
            manual_tarifario=ManualTarifario(manual.upper()),
            factor_porcentaje=Decimal(factor),
        )
        _echo_json(asdict(res))
    except Exception as exc:  # noqa: BLE001
        typer.echo(f"Error: {exc}", err=True)
        raise typer.Exit(code=1) from exc


@app.command("glosa-deadline")
def glosa_deadline(
    fecha_notificacion: str = typer.Argument(..., help="Fecha ISO YYYY-MM-DD de notificación"),
    reference_date: str | None = typer.Option(None, help="Fecha ISO de referencia (opcional)"),
) -> None:
    """Calcula fecha límite de 15 días hábiles colombianos (Ley Emiliani)."""
    try:
        notif = date.fromisoformat(fecha_notificacion)
        ref = date.fromisoformat(reference_date) if reference_date else None
        res = calculate_glosa_deadline(notif, reference_date=ref)
        _echo_json(asdict(res))
    except Exception as exc:  # noqa: BLE001
        typer.echo(f"Error: {exc}", err=True)
        raise typer.Exit(code=1) from exc


@app.command("search-normativa")
def search_normativa(
    query: str = typer.Argument(..., help="Consulta sobre Res. 2284/2023 o Ley 1438"),
    limit: int = typer.Option(4, help="Número máximo de citas"),
) -> None:
    """Ejecuta búsqueda RAG híbrida sobre la base normativa de BC-2."""
    try:
        ctx = create_container()
        citas = ctx.conocimiento.search_normativa(query, limit=limit)
        _echo_json([asdict(c) for c in citas])
    except AuditaIPSError as exc:
        typer.echo(f"Error: {exc.message}", err=True)
        raise typer.Exit(code=1) from exc


if __name__ == "__main__":
    app()
