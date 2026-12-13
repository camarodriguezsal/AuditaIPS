# AGENTS.md — Manual Operativo del Repositorio (AuditaIPS)

> Este archivo describe el **estado actual y operativo** del repositorio en la **Entrega 2** (rama `entregable-2`). No reemplaza la Constitución (`docs/constitution.md`) ni el diseño de negocio (`docs/specs/ddd-domain-model.md`).

## Estado Actual del Repositorio (Entrega 2 — Arquitectura, Diseño Detallado y Prototipo Operativo)

```text
AuditaIPS/
├── AGENTS.md
├── CHANGELOG.md
├── README.md
├── pyproject.toml / uv.lock
├── Dockerfile / docker-compose.yml / .env.example / opencode.json
├── docs/
│   ├── ROADMAP.md                    # Hitos H001-H004
│   ├── constitution.md               # Principios innegociables (ADR-001..ADR-005)
│   ├── adr/                          # 5 ADRs en formato MADR estricto (001..005)
│   ├── informe/                      # Informes técnicos E1 y E2 (grupo-01-e2.pdf)
│   └── specs/                        # DDD, SDD, BDD (.feature), RTM y Diseño Detallado
├── skills/
│   ├── ddd-to-bdd-impact-propagator/ # Propagación DDD -> SDD -> BDD (E1)
│   ├── rtm-consistency-auditor/      # Validador SDD <-> BDD <-> RTM (E1)
│   ├── hexagonal-boundary-enforcer/  # Fronteras hexagonales Ruff TID251 (E2)
│   ├── mcp-server-builder/           # Estándar MCPServer stdio (E2)
│   ├── langgraph-grounded-agent/     # Agentes LangGraph + Guardrail + Fallback (E2)
│   └── human-review-log.md           # Registro de revisión humana y limitaciones IA (E2)
├── src/audita_ips/                   # Prototipo Hexagonal (BC-1..BC-4, REST, CLI, MCP, LangGraph, pgvector)
└── tests/                            # Suite pytest 100% offline (13 pruebas)
```

## Comandos de Verificación Determinística

Ejecutar desde la raíz del repositorio antes de cualquier commit o tag:

```bash
# 1. Consistencia SDD <-> BDD <-> RTM (0 errores)
python3 skills/rtm-consistency-auditor/scripts/audit_rtm.py --specs-dir docs/specs

# 2. Fronteras hexagonales ruff.toml
python3 skills/hexagonal-boundary-enforcer/scripts/verify_boundaries.py

# 3. Análisis estático Ruff (TID251 + lint)
uv run --no-sync ruff check src/ tests/

# 4. Suite de pruebas automatizadas 100% offline
uv run --no-sync pytest -v

# 5. Validación de Docker Compose
docker compose config -q && echo "Compose OK"
```

## Reglas Operativas de Trabajo para Agentes

1. **Plan → Build:** Analizar impacto, ambigüedades y cumplimiento de `docs/constitution.md` antes de modificar archivos.
2. **Orden causal arquitectónico:** Ninguna decisión estructural nueva se incorpora sin registrar primero su ADR en `docs/adr/` usando `docs/adr/000-template.md`.
3. **Uso de Skills:** Activar `hexagonal-boundary-enforcer`, `mcp-server-builder` y `langgraph-grounded-agent` al modificar `src/audita_ips/`, y registrar cualquier error detectado en `skills/human-review-log.md`.
4. **Higiene y secretos:** Nunca commitear `.env`, `*.db` ni archivos dentro de `Documentos/` (ignorados en `.gitignore`).
