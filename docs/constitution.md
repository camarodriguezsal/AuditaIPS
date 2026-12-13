# Constitución del Proyecto — AuditaIPS

> Esta Constitución consolida los principios arquitectónicos, invariantes de dominio y reglas de gobernanza técnica innegociables de **AuditaIPS**, adoptando las decisiones justificadas en `ADR-001` a `ADR-005` (`docs/adr/`).

## 1. Principios de Dominio Innegociables
1. **Privacy-by-Design (`ADR-001`, Ley 1581/2012 y Res. 1995/1999):** Ningún dato PII/PHI sale de `BC-1` sin pseudonimización verificada por doble pase (regex + detector NER/léxico) y resguardo en bóveda cifrada (`AES-256-GCM`). Tasa objetivo de fuga: `0.0%`. Ningún log estructurado puede contener PII crudo.
2. **Zero-Hallucination Math (`ADR-001`, `ADR-005`):** Ningún LLM calcula tarifas SOAT/ISS, valida esquemas RIPS JSON (Res. 2275/2023), verifica códigos CUPS/CIE-10 ni cuenta los 15 días hábiles colombianos (Ley Emiliani). Toda operación exacta se delega a herramientas determinísticas expuestas vía MCP.
3. **Grounding Normativo Obligatorio (`ADR-003`, `ADR-004`):** Todo hallazgo de pre-auditoría (`BC-3`) o argumento de defensa de glosa (`BC-4`) debe incluir al menos una `CitaVerificada` (Res. 2284/2023 o Acuerdo de Voluntades vigente recuperada del RAG híbrido `pgvector` + BM25 o de un resultado MCP); las afirmaciones sin sustento se bloquean al `100%`.
4. **Invariantes Contables y Human-in-the-Loop (HITL):** Ninguna respuesta a glosa se emite a la EPS sin aprobación y firma auditable de `AUDITOR_MEDICO`, ni con `valorAceptado + valorObjetado != valorGlosado`. Todo expediente con `diasHabilesRestantes <= 3` escala automáticamente a `CRITICA_SLA`.

## 2. Arquitectura, Fronteras y Resiliencia (`ADR-002`, `ADR-003`, `ADR-004`, `ADR-005`)
1. **Bounded Contexts Cohesivos:** El sistema se organiza como Monolito Modular Hexagonal en 4 contextos de negocio (`bc1_ingesta`, `bc2_conocimiento`, `bc3_preauditoria`, `bc4_glosas`) comunicados mediante eventos tipados tras `EventBusPort`; no se permiten contextos técnicos genéricos (p. ej. `"IA"`).
2. **Arquitectura Hexagonal Estricta:** El dominio (`domain/`) y la aplicación (`application/`) permanecen 100% libres de imports de frameworks HTTP (`fastapi`), CLI (`typer`), drivers de BD (`psycopg`, `sqlite3`, `pgvector`), protocolos (`mcp`) y SDKs de IA (`langgraph`, `langchain_core`, `langchain_google_genai`). La composición de adaptadores se centraliza exclusivamente en `factory.py`.
3. **Persistencia Unificada (`ADR-003`):** En ejecución productiva/Docker se utiliza `PostgreSQL 16 + pgvector` (`vector(768)` con `gemini-embedding-001` e índice HNSW coseno + búsqueda léxica). Todo puerto de persistencia y búsqueda vectorial debe contar con un adaptador en memoria/SQLite para pruebas `pytest` 100% offline.
4. **Agentes Resilientes con Fallback Determinista (`ADR-004`):** Todo agente `LangGraph` reside en `adapters/outbound/` detrás de un puerto `typing.Protocol`, usa salida estructurada verificada por *Guardrail* de citas y garantiza degradación automática a motor determinista (`deterministic_fallback`) ante ausencia de `GEMINI_API_KEY`, errores o disparo del *Circuit Breaker*.
5. **Protocolo MCP Seguro (`ADR-005`):** El adaptador primario `MCPServer` sobre transporte `stdio` tiene estrictamente prohibido emitir `print()` o logs a `stdout`; toda traza diagnóstica (JSON estructurado con `correlation_id`) se escribe en `sys.stderr`. Cada herramienta `@mcp.tool()` debe incluir un docstring contractual completo (funcionamiento, `Args`, `Returns`, `Errors`).
6. **Evolución Causal Documentada:** Cualquier cambio estructural difícil de revertir requiere aprobar su ADR en `docs/adr/` (formato MADR estricto) y actualizar esta Constitución antes de implementarlo.

## 3. Gobernanza SDD, BDD y Verificación Determinística
1. **Separación QUÉ vs. CÓMO:** Los escenarios BDD (`.feature`) se escriben en lenguaje ubicuo de negocio (`Given / When / Then`) sin filtrar detalles de implementación; los NFRs son siempre cuantitativos (`P95/P99`, `RPS`, `%`, `RPO/RTO`).
2. **Compuertas Determinísticas Obligatorias:**
   - Especificación: `python3 skills/rtm-consistency-auditor/scripts/audit_rtm.py --specs-dir docs/specs` debe reportar **0 errores**.
   - Fronteras hexagonales: `uv run ruff check src/` con archivos `ruff.toml` jerárquicos (`TID251`) debe reportar **`All checks passed!`**.
   - Pruebas automatizadas: `uv run pytest -v` debe pasar al **100% offline** (incluyendo `reference_time` determinista para calendario legal, privacidad PII, *Guardrail* de citas, fallback determinista y paridad REST/CLI/MCP).
   - Contenedores: `docker compose config -q` válido y chequeo de salud real (`/health` y `/health/ready`).
3. **Construcción 100% Asistida por IA y Revisión Humana:** Todo código fuente y configuración se genera mediante IA bajo supervisión humana, documentando en `skills/human-review-log.md` cada error o alucinación detectada y su corrección.
