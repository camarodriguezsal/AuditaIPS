# Changelog — AuditaIPS

Todos los cambios relevantes de **AuditaIPS** se documentan en este archivo siguiendo el formato [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y [Versionado Semántico (SemVer)](https://semver.org/lang/es/).

---

## [1.0.0] - 2026-12-13 (Entrega 3 — QA, Seguridad STRIDE/OWASP, Evals/Graders y CI/CD)

### Added
- **Gobernanza de Seguridad (`ADR-006`):** `docs/adr/006-estrategia-seguridad-y-guardrails-en-adaptadores.md` y Hito `H005` en `docs/ROADMAP.md`.
- **2 Skills Nuevas de Calidad y Seguridad (`skills/`):**
  - `skills/security-auditor/SKILL.md`: auditoría STRIDE / OWASP Top 10 / OWASP LLM y ciclo EDD RED → GREEN.
  - `skills/qa-test-auditor/SKILL.md`: TDD guiado por contratos, cobertura ≥ 80% y detección de 4 señales de *Reward Hacking*.
- **Guardrails y Observabilidad en Adaptadores (`ADR-006`):**
  - `src/audita_ips/adapters/outbound/agent_guardrails.py`: saneamiento de Prompt Injection, escape XML y delimitación `<untrusted_...>`.
  - `src/audita_ips/adapters/outbound/observability.py`: trazabilidad opt-in MLflow 3 (`MLFLOW_TRACING_ENABLED=false` por defecto).
- **Pruebas de Seguridad Negativas (17 casos V1–V4) y Cobertura/Latencia (`tests/`):**
  - `tests/test_security_negative_v1_v4.py`: 17 pruebas negativas/penetración (Antes RED: 16 failed → Después GREEN: 17 passed).
  - `tests/test_quality_coverage_and_nfr_latency.py`: casos borde reales + verificación cuantitativa `P95/P99` de `NFR-01`, `NFR-02` y `NFR-03` (**36 pruebas en PASSED**, **`94.88%`** de cobertura sobre lógica de negocio).
- **Pipeline de Evals y Graders (`evals/`):**
  - `evals/datasets/golden_engineering_tasks.json`: Golden Dataset de **20 tareas de ingeniería** con criterios exactos y revisión humana.
  - `evals/graders/deterministic_grader.py`: Grader determinista (RTM, fronteras, Ruff, Ruff `S`, Pytest, cobertura real y latencias `P95/P99`).
  - `evals/graders/llm_judge_grader.py`: Grader LLM-as-a-Judge con rúbrica de 5 dimensiones, auditor AST anti-*Reward-Hacking* y calibración humano vs. juez (`100%` acuerdo, MAE `0.12`).
  - `evals/run_evals.py` y reportes en `evals/reports/latest_eval_report.{json,md}`.
- **CI/CD, Bitácora e Informe Final:** `.github/workflows/ci.yml`, `QA_SECURITY_LOG.md` y `docs/informe/grupo-01-e3.pdf`.

### Security
- Endurecimiento **V1/V2** en `LangGraphPreAuditAgent` y `LangGraphGlosaDefenseAgent` contra Prompt Injection e Indirect RAG Poisoning (delimitación XML y piso de seguridad `RS01`).
- Endurecimiento **V3** en `mcp_server.py`: modo mínimo privilegio `AUDITAIPS_MCP_READONLY` (`PermissionError`) y advertencia `untrusted_content_warning`.
- Endurecimiento **V4** en FastAPI y Docker: `X-API-Key` opcional (`hmac.compare_digest`), límites Pydantic (`422`), manejador `500` opaco sin fugas, `USER appuser` no-root en `Dockerfile` y `ruff check --select S src/` limpio.

---

## [0.2.0] - 2026-12-07 (Entrega 2 — Arquitectura, Diseño Detallado y Prototipo Operativo)

### Added
- **Decisiones Arquitectónicas (ADRs MADR estrictos):**
  - `docs/adr/003-persistencia-unificada-postgresql-pgvector.md`: Persistencia unificada en PostgreSQL 16 + `pgvector` (índice HNSW 768d + `tsvector`) y dobles en memoria para pruebas offline.
  - `docs/adr/004-orquestacion-agentica-langgraph-y-fallback.md`: Agentes `LangGraph` (`StateGraph`) tras puertos `typing.Protocol`, salida estructurada Gemini, Guardrail 100% `CitaVerificada`, `CircuitBreaker` y fallback determinista.
  - `docs/adr/005-comunicacion-eventos-y-exposicion-multi-adaptador.md`: Monolito Modular Hexagonal con `EventBusPort` tipado y triple adaptador primario (FastAPI REST, Typer CLI y `MCPServer` v2 `stdio`).
- **Diseño Detallado (`docs/specs/sdd-detailed-design.md`):** Tabla comparativa ADRs vs. NFRs de E1 (`NFR-01`..`NFR-08`), ERD PostgreSQL 16 + `pgvector`, contratos API REST/MCP/Eventos y 3 diagramas de secuencia principales.
- **3 Skills Nuevas de Arquitectura y Programación (`skills/`):**
  - `skills/hexagonal-boundary-enforcer/` (+ `scripts/verify_boundaries.py`) para auditar 9 archivos `ruff.toml` jerárquicos con reglas `TID251`.
  - `skills/mcp-server-builder/` para estandarizar servidores MCP v2 (`stdio` limpio, `sys.stderr` exclusivo, docstrings contractuales y `opencode.json` con `{env:...}`).
  - `skills/langgraph-grounded-agent/` para agentes `LangGraph` con RAG híbrido, Guardrail de citas, `CircuitBreaker` y fallback determinista offline.
- **Registro de Revisión Humana y Limitaciones IA (`skills/human-review-log.md`):** Documentación trazable de 7 errores/riesgos corregidos (`REV-01`..`REV-07`) y análisis crítico de limitaciones reales de la IA.
- **Prototipo Hexagonal Operativo 100% Generado con IA (`src/audita_ips/`):**
  - `shared/`: excepciones de dominio, `EventBusPort` (`InMemoryEventBus`), logging JSON estructurado a `sys.stderr` (cero PII) y `CircuitBreaker`.
  - `bc1_ingesta/`: validador determinístico RIPS JSON (`Res. 2275/2023`), pseudonimización doble pase (regex + NER léxico) y bóveda cifrada real `AES-256-GCM` (`AesGcmPiiVault`).
  - `bc2_conocimiento/`: Acuerdos de Voluntades sin solapamiento (`409 Conflict`), semilla normativa `Res. 2284/2023` + `Ley 1438/2011` y motor RAG híbrido (`PgVectorNormativeRagStore` + `InMemoryHybridRagStore`).
  - `bc3_preauditoria/`: motor tarifario exacto `Decimal` SOAT/ISS (`mcp-tariff-catalog`), `LangGraphPreAuditAgent` con Guardrail 100% `CitaVerificada` y `deterministic_fallback`.
  - `bc4_glosas/`: calendario legal colombiano exacto de 15 días hábiles + 18 festivos Ley Emiliani (`mcp-co-calendar`), alerta `CRITICA_SLA`, invariante contable `valorAceptado + valorObjetado == valorGlosado`, `LangGraphGlosaDefenseAgent` y compuerta HITL exclusiva para `AUDITOR_MEDICO` con firma SHA-256 en `audit_log`.
  - `adapters/inbound/`: API REST **FastAPI** (`/api/v1/*`, `/health`, `/health/ready`, RBAC), CLI **Typer** (`audita-ips`) y **MCPServer v2 (`stdio`)** con 8 herramientas documentadas.
  - `adapters/outbound/factory.py`: composición centralizada única.
- **Infraestructura, Pruebas e Informe E2:**
  - `pyproject.toml`, `uv.lock`, `Dockerfile`, `docker-compose.yml` (`pgvector/pgvector:pg16` + `api`), `.env.example` y `opencode.json`.
  - Suite `tests/` 100% offline con **13 pruebas en PASSED** (`uv run --no-sync pytest -v`) y 0 errores Ruff (`uv run --no-sync ruff check src/ tests/`).
  - Informe técnico consolidado `docs/informe/grupo-01-e2.pdf` (9 páginas, fuente `grupo-01-e2.html`).

### Changed
- `docs/constitution.md`: actualizado con las reglas vinculantes de `ADR-003`..`ADR-005`, compuertas Ruff `TID251`, fallback determinista obligatorio y protocolo MCP `stdio`.
- `README.md` y `AGENTS.md`: actualizados con guía de instalación, ejecución (Docker/local/CLI/MCP) y verificación determinística desde cero.
- `.gitignore`: añadida excepción `!.env.example` y exclusión de bases locales `*.db` / `*.sqlite3`.

### Fixed
- **REV-01:** Evitado que `.env.*` ocultara `.env.example` en Git.
- **REV-02:** Compatibilidad resiliente en `mcp_server.py` entre `mcp` v2 (`MCPServer`) y v1 (`FastMCP`).
- **REV-03:** Confirmación explícita (`COMMIT`) de `CREATE EXTENSION IF NOT EXISTS vector;` antes de `register_vector(conn)` en `psycopg` v3.
- **REV-04:** Creación de `tests/__init__.py` y ajuste `pythonpath = [".", "src"]` para resolver `ModuleNotFoundError` en colección de `pytest`.
- **REV-05:** Resolución de 27 hallazgos iniciales de Ruff (`E501` e `I001`) manteniendo 0 violaciones de fronteras hexagonales `TID251`.
- **REV-06:** Bloqueo determinista de hallazgos sin `CitaVerificada` válida y degradación segura si el LLM rompe la invariante contable de glosas.
- **REV-07:** Alineación de la rama pública de entrega al nombre exacto `entregable-2`.

### Security
- Cifrado real en reposo `AES-256-GCM` (nonce aleatorio de 12 bytes + AAD por `paquete_id`) en `BC-1` con verificación de `0.0%` de fuga PII.
- Control de acceso RBAC con compuerta HITL estricta (`403 Forbidden` para roles distintos a `AUDITOR_MEDICO` al aprobar/emitir glosas).
- Credenciales gestionadas únicamente vía `.env` (ignorado por Git) e interpolación `{env:...}` en `opencode.json`.

---

## [0.1.0] - 2026-12-05 (Entrega 1 — Base Analítica, DDD, SDD, BDD y Skills E1)

### Added
- Modelado de dominio DDD con 4 *Bounded Contexts* (`BC-1`..`BC-4`), Lenguaje Ubicuo, agregados e invariantes (`docs/specs/ddd-domain-model.md` y diagramas Mermaid en `docs/specs/diagrams/`).
- Especificación formal SDD (`sdd-architecture.md`, 10 Requisitos Funcionales en `sdd-functional-requirements.yaml`, 8 NFRs cuantitativos en `sdd-nfr-requirements.yaml`).
- 27 escenarios BDD en Gherkin (`docs/specs/features/*.feature`) y Matriz de Trazabilidad Bidireccional (`rtm.csv`, `rtm.md`) con 0 errores.
- Gobernanza inicial: `AGENTS.md`, `docs/ROADMAP.md`, `docs/constitution.md`, `docs/adr/000-template.md`, `ADR-001` y `ADR-002`.
- 2 Skills de especificación (`skills/ddd-to-bdd-impact-propagator` y `skills/rtm-consistency-auditor` con `audit_rtm.py`).
- Bitácora de Prompt/Context Engineering (`docs/specs/prompt-logbook.md`) e informe técnico `docs/informe/grupo-01-e1.pdf`.

[0.2.0]: https://github.com/camarodriguezsal/AuditaIPS/compare/v0.1.0...entregable-2
[0.1.0]: https://github.com/camarodriguezsal/AuditaIPS/releases/tag/v0.1.0
