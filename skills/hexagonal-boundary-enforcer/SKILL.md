---
name: hexagonal-boundary-enforcer
description: >
  Garantiza y audita el cumplimiento estricto de la Arquitectura Hexagonal (ADR-002)
  por Bounded Context en AuditaIPS mediante reglas jerárquicas de Ruff (TID251),
  aislamiento puro de domain/ y application/, y composición centralizada en factory.py.
---

# Skill: Hexagonal Boundary Enforcer (AuditaIPS)

## Cuándo activar esta Skill

Actívala antes y después de crear o modificar cualquier módulo en `src/audita_ips/` para garantizar que la IA no introduzca fugas de dependencias desde infraestructura, frameworks web, bases de datos, MCP o SDKs de IA hacia el núcleo de dominio o aplicación.

## Reglas de Frontera Obligatorias

1. **Dirección única de dependencias:**
   `adapters/inbound` → `application` → `domain` ← `adapters/outbound` (implementando `typing.Protocol`).
2. **Prohibiciones estrictas en `domain/` y `application/` (`ruff.toml` local con `TID251`):**
   - Prohibido importar: `fastapi`, `starlette`, `typer`, `click`, `mcp`, `langgraph`, `langchain_core`, `langchain_google_genai`, `psycopg`, `sqlite3`, `pgvector`, `httpx`, `requests`.
   - `domain/` solo usa librería estándar de Python (`dataclasses`, `decimal`, `datetime`, `enum`, `typing`, `uuid`) y value objects puros (`@dataclass(frozen=True)`).
   - `application/` define puertos (`@runtime_checkable class ...Port(Protocol)`) y servicios/casos de uso sin conocer adaptadores concretos.
3. **Prohibiciones estrictas en `adapters/inbound/` (`ruff.toml` local con `TID251`):**
   - Prohibido importar `langgraph`, `langchain_core`, `langchain_google_genai`, `pgvector`, `psycopg`, `sqlite3` ni adaptadores concretos de salida.
   - Todo adaptador primario (FastAPI, Typer CLI, MCPServer) recibe los servicios únicamente desde `src/audita_ips/adapters/outbound/factory.py`.
4. **Aislamiento de Privacidad (`ADR-001`):**
   - Ningún módulo de `bc3_preauditoria` o `bc4_glosas` puede importar la bóveda PII (`bc1_ingesta/.../pii_vault.py`) directamente; la des-pseudonimización solo ocurre a través del puerto controlado tras aprobación `AUDITOR_MEDICO`.

## Plantilla de `ruff.toml` para `domain/` y `application/`

```toml
extend = "../../../../pyproject.toml"

[lint]
extend-select = ["TID251"]

[lint.flake8-tidy-imports.banned-api]
"fastapi".msg = "Arquitectura Hexagonal (ADR-002): prohibido importar FastAPI en el núcleo."
"typer".msg = "Arquitectura Hexagonal (ADR-002): prohibido importar Typer en el núcleo."
"mcp".msg = "Arquitectura Hexagonal (ADR-002): prohibido importar MCP en el núcleo."
"langgraph".msg = "Arquitectura Hexagonal (ADR-002): prohibido importar LangGraph en el núcleo."
"langchain_core".msg = "Arquitectura Hexagonal (ADR-002): prohibido importar LangChain en el núcleo."
"langchain_google_genai".msg = "Arquitectura Hexagonal (ADR-002): prohibido importar SDK Gemini en el núcleo."
"pgvector".msg = "Arquitectura Hexagonal (ADR-002): prohibido importar pgvector en el núcleo."
"psycopg".msg = "Arquitectura Hexagonal (ADR-002): prohibido importar psycopg en el núcleo."
"sqlite3".msg = "Arquitectura Hexagonal (ADR-002): prohibido importar sqlite3 en el núcleo."
```

## Verificación Determinística

Ejecutar desde la raíz del repositorio antes de cada commit:

```bash
python3 skills/hexagonal-boundary-enforcer/scripts/verify_boundaries.py
uv run ruff check src/
```

El resultado esperado es **0 violaciones** (`All checks passed!`). Si Ruff reporta un error `TID251`, mover la dependencia a `adapters/outbound/` detrás de un puerto `typing.Protocol` y registrar el incidente en `skills/human-review-log.md`.
