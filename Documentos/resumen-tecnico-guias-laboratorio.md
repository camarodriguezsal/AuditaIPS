# Resumen Técnico de las Guías de Laboratorio (ISIA) y su Aplicación en AuditaIPS

Este documento consolida los patrones técnicos, herramientas, flujos de trabajo y decisiones de ingeniería extraídos de las guías de laboratorio del curso (**Semana 1** y **Semana 2**, sesiones guiadas y talleres autónomos), mapeados directamente a las necesidades de diseño, especificación e implementación de **AuditaIPS**.

**Documentos fuente revisados (en `Documentos/`):**
- `01_practica_guiada_v2.pdf` — Semana 1: *Prompt Engineering*, *Context Engineering*, Matriz de Decisión IA y Economía de Tokens (LSP + `tiktoken`).
- `02_taller_autonomo_v2.pdf` — Semana 1: Refactorización de reglas de negocio, cálculo determinista de SLA en horario hábil, ADRs y bitácora `CONTEXT_LOG.md`.
- `01_practica_guiada_sdd.pdf` — Semana 2: *Spec-Driven Development* (SDD) manual en OpenCode, GitHub Spec Kit, Arquitectura Hexagonal, Ruff estático y *Agent Skills*.
- `02_taller_autonomo_sdd.pdf` — Semana 2: Ciclo de vida persistente, *Agent Skill* `adr-writer`, persistencia dual SQLite/PostgreSQL sin ORM, Docker Compose y `SDD_LOG.md`.
- `[ISIA_2026II] Entregable 1 Proyecto.pdf` — Lineamientos de alineación para Entrega 1 (DDD, SDD, BDD, bitácora de prompts y *Skills*).

---

## 1. Prompt Engineering y Context Engineering (Semana 1)

### 1.1 Técnicas Clásicas de Prompt Engineering y Anti-patrones
Las guías establecen una transición desde prompts vagos (propensos a alucinaciones y ruptura de contratos) hacia prompts verificables:

| Técnica | Práctica Recomendada | Anti-patrón que Evita | Aplicación Directa en **AuditaIPS** |
| :--- | :--- | :--- | :--- |
| **Instrucciones Afirmativas (*Do* vs. *Don't*)** | Definir explícitamente qué **sí** hacer, enumeraciones válidas y esquema de salida exacto. | Listas vagas de prohibiciones (*"no te equivoques"*, *"no pongas si no es grave"*). | Definir códigos cerrados de causales de glosa Res. 2284 (`FA`, `TA`, `SO`, `AU`, `CO`, `PE`, `DE`) y dictámenes (`APROBADO`, `OBSERVADO`, `BLOQUEADO_PRE_RADICACION`). |
| **Rol + Justificación (*Why*)** | Asignar perspectiva técnica y explicar **por qué** existe cada regla para generalizar en casos borde. | Reglas léxicas superficiales sin criterio de impacto. | Explicar al *Agente Pre-Auditor* por qué una desviación tarifaria > 0 COP o falta de soporte obligatorio exige bloqueo (riesgo de devolución/glosa firme). |
| **Delimitación con Etiquetas XML** | Separar bloques lógicos: `<role>`, `<context>`, `<domain_rules>`, `<examples>`, `<task>`. | Mezclar instrucciones con texto crudo no confiable (riesgo de *prompt injection*). | Aislar estrictamente texto clínico pseudonimizado (epicrisis, notas médicas) y fragmentos RAG dentro de etiquetas XML en BC-3 y BC-4. |
| **Few-Shot Canónico** | Incluir 2–4 ejemplos entrada → salida dentro de `<examples>`, cubriendo casos típicos y casos borde. | Depender solo de *Zero-Shot* en criterios de negocio idiosincráticos. | Mostrar ejemplos canónicos de cruce CUPS/CIE-10, soportes Res. 2284 y respuesta a glosas (`RS01`/`RS02`/`RS03`) con `CitaVerificada`. |
| **Chain-of-Thought (CoT)** | Forzar razonamiento paso a paso en `<analysis>` antes de emitir la salida final estructurada en `<output>`. | Emitir veredictos directos sin trazabilidad ni verificación intermedia. | Exigir análisis previo de: (1) validez estructural, (2) soporte normativo RAG, (3) cálculo MCP, antes de emitir un `HallazgoPreAuditoria`. |
| **Self-Consistency y `temperature`** | Ejecutar múltiples rutas independientes para casos ambiguos y medir consenso mayoritario. | Implementar reglas sub-especificadas sin detectar ambigüedad previa. | Validar consistencia de criterios de pertinencia clínica (`PE`) y clasificación de glosas en `prompt-logbook.md` antes de codificar. |

### 1.2 Higiene de Contexto y Nuevas Reglas de Context Engineering
El contexto es un **presupuesto de atención finito** sujeto a degradación (*Context Rot* / *Lost in the Middle*). Las guías aplican tres reglas operativas:
1. **Explorar → Planificar → Ejecutar (*Explore → Plan → Code*):** analizar el problema y casos borde con *"no escribas código todavía"* antes de editar archivos.
2. **Compactación (*Compaction*), Notas Estructuradas y Contexto Limpio:** al cerrar una fase exploratoria, destilar acuerdos en un resumen breve (≤ 10 líneas), persistir decisiones en un **ADR** y abrir una sesión limpia (`/clear` o nuevo chat) para implementar sin arrastrar hipótesis descartadas.
3. **Curaduría sin *Micromanagement*:** evitar mega-prompts sobre-restringidos (aplicar la *prueba de eliminación*: *"¿Un modelo capaz se comportaría peor sin esta línea?"*), priorizar alta relación señal-ruido y validar siempre con **verificaciones deterministas** en terminal.

### 1.3 Economía de Tokens, Navegación Semántica (LSP) y Serialización
- **Niveles de recolección de contexto** (medidos con `tiktoken` / `o200k_base`):
  1. *Nivel 1 — Fuerza Bruta (`glob` + `read`)*: leer todo el repositorio (máximo costo y ruido).
  2. *Nivel 2 — Búsqueda Textual (`grep` + `read`)*: leer archivos completos donde aparece un símbolo (arrastra miles de tokens irrelevantes y exige búsquedas extra para descubrir tipos).
  3. *Nivel 3 — Semántica vía LSP (`definition`, `hover`/`typeDefinition`, `references`)*: extraer únicamente el cuerpo del símbolo objetivo, sus tipos asociados y ventanas de invocación (`<lsp_context>`).
- **Serialización de datos en prompts:** comparar el costo en tokens entre JSON indentado, JSON compacto, YAML y CSV según el caso de uso (p. ej., CSV/JSON compacto para lotes tabulares de ítems RIPS/tarifas; YAML/JSON estructurado para esquemas jerárquicos).

### 1.4 Matriz de Decisión Arquitectónica y Selección de Modelos
- **Código Determinista vs. ML Clásico vs. GenAI:** nunca usar LLMs donde el código determinista o ML clásico son superiores en determinismo, costo y latencia.
  - **En AuditaIPS (principio *Zero-Hallucination Math*):**
    - *Código Determinista (Servidores MCP):* validación JSON Schema RIPS Res. 2275 (`mcp-rips-validator`), cálculos tarifarios decimales SOAT (UVT)/ISS y catálogos CUPS/CIE-10 (`mcp-tariff-catalog`), conteo exacto de **15 días hábiles** con festivos Ley Emiliani (`mcp-co-calendar`), pseudonimización por regex y cifrado `AES-256-GCM`.
    - *ML/NER Especializado:* segundo pase de detección de entidades PII/PHI clínicas en BC-1.
    - *GenAI + RAG:* análisis semántico de coherencia clínica/contractual (BC-3), redacción sustentada de respuestas a glosas con citas verificadas (BC-4), y asistencia en diseño/especificación SDLC.
- **Modelos Rápidos vs. Modelos de Razonamiento (*Reasoning / Extended Thinking*):**
  - Usar *Reasoning* en análisis de ambigüedades, elicitación (`/speckit.clarify`), arquitectura (`/speckit.plan`), auditoría cruzada (`/speckit.analyze`) y casos borde complejos.
  - Usar modelos rápidos en implementación mecánica de tareas bien especificadas (`/speckit.implement`).

---

## 2. Spec-Driven Development (SDD), Agent Harness y Gobernanza (Semana 2)

### 2.1 OpenCode como *Agent Harness* en Terminal
- Alternar explícitamente entre **Modo `Plan` (solo lectura)** para análisis, preguntas de clarificación y diseño, y **Modo `Build` (escritura/ejecución)** para crear/editar archivos y ejecutar comandos tras aprobación.
- Comandos base: `/init` (inspección y generación de `AGENTS.md` operativo), `/models` y `/connect`.

### 2.2 Separación Estricta de Artefactos SDD (Fronteras y Orden Causal)
Las guías definen una separación clara para evitar el *vibe coding* y la inflación documental:

| Artefacto | Rol y Responsabilidad | Lo que NO debe contener |
| :--- | :--- | :--- |
| **`AGENTS.md`** | Manual operativo del repositorio (estructura actual, comandos `uv`/`pytest`/`ruff`, reglas de trabajo del agente). | Decisiones futuras de producto ni reglas de negocio/arquitectura extensas (no reemplaza la Constitución). |
| **`docs/ROADMAP.md`** | Tabla ejecutiva y concisa de hitos de producto en lenguaje de negocio (*hacia dónde vamos*). | Rutas HTTP, librerías, esquemas SQL ni contratos técnicos prematuros. |
| **ADR (`docs/adr/NNN-*.md`)** | Registro histórico **inmutable (*append-only*)** de **1 sola decisión arquitectónica estructural y difícil de revertir** (formato MADR estricto). | Escenarios BDD de `spec.md`, listas tácticas de archivos/tareas de `plan.md`, secciones frágiles de *Componentes Afectados* o diagramas de flujo `if/else`. |
| **Constitución** (`docs/constitution.md` / `.specify/memory/constitution.md`) | Principios arquitectónicos, invariantes de dominio y gobernanza técnica innegociables que todos los hitos respetan. | Decisiones impuestas sin análisis previo: sigue el orden causal **ADR → Constitución → Hito**. |
| **RFC / Design Doc** | Propuesta previa discutible de diseño técnico antes de aprobarse. | Confundirse con un ADR ya aceptado o con una especificación BDD. |
| **Spec + Plan + Tasks** (`specs/NNN-*/{spec,plan,tasks}.md`) | Separación estricta entre el **QUÉ/POR QUÉ** en BDD (`spec.md`), el **CÓMO** técnico (`plan.md`) y el desglose atómico ejecutable (`tasks.md`). | Mezclar detalles de implementación (clases Python, tablas SQL) dentro de los escenarios BDD de `spec.md`. |

- **Formato MADR estricto para ADRs:** Metadatos (`Estado`, `Fecha`, `Autor(es)`, `Reemplaza a`), `1. Contexto y Problema`, `2. Opciones Consideradas` (mínimo **2 opciones reales**, sin *strawmen*), `3. Decisión Arquitectónica` (Mermaid opcional y **solo estructural**), `4. Consecuencias y Trade-offs` (Positivas / Negativas).
- **Control de verbosidad (advertencia de Birgitta Böckeler):** evaluar el nivel de madurez SDD (*Spec-first*, *Spec-anchored*, *Spec-as-source*) y aplicar **curaduría humana anti-verbosidad** sobre `spec.md`, `plan.md` y `tasks.md` para evitar "montañas de Markdown" aprobadas a ciegas.

### 2.3 Flujo Estructurado con GitHub Spec Kit (`specify-cli`)
Instalación e integración:
```bash
uv tool install specify-cli
specify init --here --integration opencode
```
Tubería SDD repetible por cada hito/feature:
1. `/speckit.constitution` — Formaliza/actualiza `.specify/memory/constitution.md` a partir de ADRs aprobados.
2. `/speckit.specify` — Redacta `spec.md` únicamente con el *qué* y *por qué* en lenguaje ubicuo y escenarios BDD.
3. `/speckit.clarify` — Audita vacíos, ambigüedades, RNF y casos borde (ideal con modelo de *Reasoning*).
4. `/speckit.plan` — Define diseño técnico respetando Constitución y *Agent Skills*.
5. `/speckit.tasks` — Desglosa tareas atómicas ordenadas en `tasks.md`.
6. `/speckit.analyze` — Auditoría cruzada de consistencia entre Constitución, `spec.md`, `plan.md` y `tasks.md` antes de codificar.
7. `/speckit.implement` — Ejecución controlada de las tareas aprobadas + verificación determinista.

### 2.4 *Commands* vs. *Agent Skills* (`SKILL.md`)
- **Commands (`.opencode/commands/`):** atajos slash invocados explícitamente por el humano para flujos SDD repetibles (`/speckit.*`).
- **Agent Skills (`.opencode/skills/<nombre>/SKILL.md`):** manuales técnicos especializados con **carga progresiva (*progressive disclosure*)**. El agente solo indexa el frontmatter YAML (`name` y `description`) al inicio y carga el cuerpo completo bajo demanda, evitando inflar `AGENTS.md`.
- **Tres *Skills* de referencia de las guías** (complementarias a las dos que ya tenemos en `skills/`):
  1. `hexagonal-architecture`: reglas de importación por capa, paridad REST/CLI/MCP y validación estática con Ruff.
  2. `bdd-acceptance`: redacción de escenarios *Given/When/Then* (estilo Dan North) en lenguaje ubicuo y mapeo 1:1 a `pytest` (`test_bdd_*`).
  3. `adr-writer`: redacción bajo estándar MADR estricto (1 decisión, ≥2 opciones reales, *append-only*, sin duplicar `spec.md`/`plan.md`).

---

## 3. Arquitectura Hexagonal, Calidad Estática, BDD y Runtime (Semana 2)

### 3.1 Arquitectura Hexagonal (Puertos y Adaptadores) en Python
Estructura propuesta para aislar el núcleo de negocio y permitir múltiples interfaces primarias (REST, CLI, **MCP**) y motores de persistencia intercambiables:

```text
src/
├── domain/                  # Núcleo puro (modelos, invariantes, reglas de negocio). Cero imports externos.
│   └── ruff.toml            # Reglas estáticas prohibiendo frameworks/HTTP/BD/capas externas
├── application/             # Puertos secundarios (typing.Protocol) y casos de uso (services.py). Solo stdlib + domain.
│   ├── ports.py
│   ├── services.py
│   └── ruff.toml
└── adapters/
    ├── inbound/             # Adaptadores primarios: FastAPI + Pydantic v2, Typer CLI, y futuros MCP Servers.
    │   ├── api/             # schemas.py, app.py (create_app())
    │   ├── cli.py           # Subcomandos con paridad funcional sobre el mismo servicio de aplicación
    │   └── ruff.toml        # Prohíbe importar drivers BD o repositorios concretos directamente
    └── outbound/            # Adaptadores secundarios: SQLite, PostgreSQL, proveedores RAG/LLM, bóveda PII.
        ├── sqlite_repository.py
        ├── postgres_repository.py
        └── factory.py       # Selección vía DATABASE_URL
```

### 3.2 Enforcement Estático de Fronteras Arquitectónicas con Ruff
En lugar de confiar solo en revisión manual o prompts, las fronteras hexagonales se verifican determinísticamente con **Ruff** (`uv run ruff check src/`):
- En `pyproject.toml`: activar `[tool.ruff.lint]` con `select = ["E4", "E7", "E9", "F", "TID"]`.
- En archivos jerárquicos `ruff.toml` dentro de `src/domain/`, `src/application/` y `src/adapters/inbound/`: usar `extend = "../../pyproject.toml"` junto con reglas `TID251` (`banned-api`) y `TID252` (`ban-relative-imports = "parents"`) para impedir físicamente que el dominio importe FastAPI/psycopg/SDKs de LLM o que un adaptador primario salte la capa de aplicación.

### 3.3 Pruebas BDD Deterministas y Verificación de Contratos
- **Herramientas:** `uv` como gestor único, `pytest`, `httpx` + `fastapi.testclient.TestClient` (API), `typer.testing.CliRunner` (CLI).
- **Determinismo temporal:** inyectar parámetro opcional `reference_time` (ISO 8601) en evaluaciones de SLA/plazos legales para pruebas reproducibles en fines de semana, cierres de jornada y festivos (clave para los **15 días hábiles de glosas** en BC-4 de AuditaIPS).
- **Pruebas de contrato y resiliencia:** verificar cumplimiento de `Protocol` en cada repositorio (SQLite y PostgreSQL) y probar fallos de infraestructura (`503 Service Unavailable` en `/health` usando dobles de prueba).
- **Prevención de cuellos de botella en BD:** consultas parametrizadas (`?` en SQLite, `%s` en PostgreSQL), eliminación de patrones N+1 mediante `INNER JOIN`, `INSERT ... ON CONFLICT DO UPDATE`, e índices compuestos orientados a los filtros reales de consulta.

### 3.4 Persistencia Dual sin ORM y Runtime en Contenedores
- **Selección transparente por `DATABASE_URL`:** `sqlite:///:memory:` (o archivo local) para desarrollo y pruebas rápidas sin daemon Docker; `postgresql://...` con `psycopg[binary]` (`dict_row`, sin ORM pesado) para producción/contenedores.
- **Paridad temporal entre motores:** almacenar timestamps ISO 8601 normalizados (manejo consistente *naive/aware*) para evitar divergencias entre SQLite y PostgreSQL.
- **Chequeo de salud real:** `GET /health` (y CLI `health`) ejecutando `SELECT 1` real contra la BD (`200 OK` vs. `503 Service Unavailable`).
- **Contenerización reproducible:** `Dockerfile` con `uv` sobre `python:3.12-slim`, `.dockerignore` limpio, y `docker-compose.yml` con servicio `db` (`postgres:16-alpine`, volumen persistente, `healthcheck` con `pg_isready`) y servicio `api` (`depends_on` con `condition: service_healthy` y `healthcheck` sobre `/health`), validable con `docker compose config -q`.

---

## 4. Qué Podemos Aplicar de Inmediato en AuditaIPS

| Área Técnica de las Guías | Estado Actual en AuditaIPS | Acción Concreta Recomendada para el Proyecto |
| :--- | :--- | :--- |
| **Prompts estructurados y Bitácora** | Ya existe `docs/specs/prompt-logbook.md`. | Asegurar que cada entrada documente técnica (XML, Role+*Why*, Few-Shot, CoT, *Self-Consistency*, *Extended Thinking*), prompt inicial, fallo/ambigüedad observada y refinamiento, más uso de sesiones limpias (*compaction*). |
| **Skills Reutilizables** | Ya existen `skills/ddd-to-bdd-impact-propagator` y `skills/rtm-consistency-auditor` (con script determinista `audit_rtm.py`). | Al iniciar la fase de código, incorporar las skills `hexagonal-architecture`, `bdd-acceptance` y `adr-writer` en `.opencode/skills/` siguiendo *progressive disclosure*. |
| **Gobernanza SDD (`AGENTS.md`, `ROADMAP`, ADRs, Constitución)** | Existen especificaciones en `docs/specs/` (DDD, SDD, NFR, RTM, `.feature`). | Crear `AGENTS.md` operativo, `docs/ROADMAP.md` por hitos de BC-1 a BC-4, plantilla MADR estricta (`docs/adr/000-template.md`) y ADRs clave (p. ej. `ADR-001` Privacidad/Bóveda PII, `ADR-002` Arquitectura Hexagonal + MCP, `ADR-003` Persistencia PostgreSQL + RAG Híbrido) antes de formalizar `.specify/memory/constitution.md` con Spec Kit. |
| **Arquitectura Hexagonal + MCP** | Definida conceptualmente en `docs/specs/sdd-architecture.md`. | Implementar cada Bounded Context (`BC-1`..`BC-4`) aislando `domain/` puro (invariantes de `PaqueteFacturacion`, `AcuerdoVoluntades`, `AuditoriaPreRadicacion`, `ExpedienteGlosa`) y exponiendo los servidores MCP (`mcp-rips-validator`, `mcp-tariff-catalog`, `mcp-co-calendar`) y la API REST como adaptadores primarios sobre los mismos casos de uso en `application/`. |
| **Validación Estática de Fronteras (Ruff)** | Aún sin código `src/`. | Configurar `pyproject.toml` (`TID251`/`TID252`) y `ruff.toml` jerárquicos desde el primer commit de código para garantizar por análisis estático que el dominio nunca importe SDKs de LLM, FastAPI ni drivers de BD, y que BC-3/BC-4 nunca accedan a la bóveda PII de BC-1. |
| **Determinismo Temporal y Pruebas BDD** | Escenarios Gherkin ya escritos en `docs/specs/features/*.feature`. | Mapear cada escenario `.feature` 1:1 a `tests/test_bdd_*.py` con `pytest`, inyectando `reference_time` determinista para probar el cálculo de **15 días hábiles colombianos (Ley Emiliani)** y la escalación a `CRITICA_SLA` (`<= 3` días hábiles). |
| **Persistencia Dual y Docker Compose** | PostgreSQL + Event Bus especificados en `sdd-architecture.md`. | Adoptar el patrón `factory.py` + `DATABASE_URL` (SQLite en memoria para tests rápidos + PostgreSQL `psycopg[binary]` en contenedores) junto con `GET /health` real y `docker-compose.yml` con `healthcheck` verificable. |
