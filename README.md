# AuditaIPS — Plataforma Agéntica de Pre-Auditoría de Cuentas Médicas y Defensa de Glosas

> **Curso:** Fundamentos de Ingeniería de Software Asistida por IA (ISIA) — Universidad Nacional de Colombia (2026-II)  
> **Entregable:** Entrega 3 — QA, Seguridad (STRIDE/OWASP), Evals/Graders y Release Final (**Rama `entregable-3` / Tag `v1.0.0`**)  
> **Grupo 01:** Camilo Andres Rodriguez Salamanca, Jaider Andres Pinto Pinto, Alvaro Fabian Valderrama, Camilo Alfonso Mosquera Benavides

---

## 1. Descripción del Sistema y Estado Final (`v1.0.0`)

**AuditaIPS** es una plataforma agéntica para Instituciones Prestadoras de Servicios de Salud (IPS) en Colombia, construida **100% con IA bajo supervisión humana** siguiendo **Arquitectura Hexagonal por Bounded Context (`ADR-001`..`ADR-006`)**:

- **BC-1 — Ingesta Segura y Privacidad (`Ley 1581/2012`):** Valida esquemas RIPS JSON (`Res. 2275/2023`), ejecuta pseudonimización de doble pase (regex + NER léxico), cifra el mapa de tokens en bóveda local **`AES-256-GCM`** (`0.0%` fuga PII) y emite `PaqueteAnonimizadoListo`.
- **BC-2 — Acuerdos de Voluntades y RAG Híbrido (`Res. 2284/2023`):** Versiona Acuerdos de Voluntades IPS-EPS impidiendo vigencias solapadas (`409 Conflict`) y expone búsqueda **RAG híbrida** (`PostgreSQL 16 + pgvector` HNSW 768d con `gemini-embedding-001` + `tsvector` léxico, con doble en memoria para pruebas offline).
- **BC-3 — Pre-Auditoría Agéntica Endurecida (V1):** Cruza tarifas exactas SOAT (UVT) / ISS 2001 en `Decimal` (sin LLM), ejecuta `LangGraphPreAuditAgent` con saneamiento + delimitadores XML (`<untrusted_epicrisis>`, `<untrusted_normative_chunk>`), **Guardrail que bloquea el 100% de hallazgos sin `CitaVerificada`** y **fallback determinista automático**.
- **BC-4 — Defensa de Glosas, 15 Días Hábiles (`Ley Emiliani`) y HITL Endurecido (V2):** Calcula 15 días hábiles colombianos vía `mcp-co-calendar`, escala `CRITICA_SLA` (`<= 3` días), protege `LangGraphGlosaDefenseAgent` contra inyección `RS01` y ruptura contable (`valorAceptado + valorObjetado == valorGlosado`), y exige aprobación/firma SHA-256 exclusiva de **`AUDITOR_MEDICO`** (`403` otros roles).
- **Fronteras Endurecidas (V3 y V4):** `MCPServer v2 (stdio)` con modo mínimo privilegio `AUDITAIPS_MCP_READONLY` y advertencia `untrusted_content_warning`; FastAPI con `X-API-Key` opcional (`hmac.compare_digest`), límites estrictos Pydantic (`422`) y error `500` opaco; `Dockerfile` no-root (`USER appuser`); observabilidad MLflow opt-in (`MLFLOW_TRACING_ENABLED=false`).
- **QA, Evals y CI/CD:** **36 pruebas automatizadas offline** (incluyendo **17 pruebas negativas de seguridad V1–V4**), **`94.88%` de cobertura** sobre lógica de negocio, **Golden Dataset de 20 tareas** con **2 Graders** (Determinista + LLM-as-a-Judge calibrado) y Quality Gate en `.github/workflows/ci.yml`.

---

## 2. Estructura del Repositorio

```text
AuditaIPS/
├── .github/workflows/ci.yml           # Quality & Security Gate CI/CD (GitHub Actions)
├── AGENTS.md                          # Manual operativo del repositorio
├── CHANGELOG.md                       # Historial de versiones (v0.1.0 -> v0.2.0 -> v1.0.0)
├── QA_SECURITY_LOG.md                 # Bitácora Threat Model, EDD RED->GREEN y Revisión Humana
├── README.md                          # Guía de instalación, pruebas, seguridad y Evals
├── pyproject.toml / uv.lock           # Proyecto Python 3.12 (uv, Ruff, Pytest)
├── Dockerfile / docker-compose.yml    # Contenedor no-root (appuser) + pgvector/pgvector:pg16
├── .env.example / opencode.json       # Plantilla sin secretos y registro MCP stdio
├── docs/
│   ├── ROADMAP.md                     # Hitos H001-H005
│   ├── constitution.md                # Principios innegociables (ADR-001..ADR-006)
│   ├── adr/                           # 6 ADRs MADR estrictos (001..006)
│   ├── informe/                       # Informes E1, E2 y E3 (grupo-01-e3.pdf)
│   └── specs/                         # DDD, SDD, BDD (.feature), RTM y Diseño Detallado
├── evals/
│   ├── datasets/                      # Golden Dataset (20 tareas de ingeniería)
│   ├── graders/                       # deterministic_grader.py + llm_judge_grader.py
│   ├── reports/                       # latest_eval_report.json / latest_eval_report.md
│   └── run_evals.py                   # Ejecutor maestro del pipeline de Evals
├── skills/
│   ├── ddd-to-bdd-impact-propagator/  # Skill E1
│   ├── rtm-consistency-auditor/       # Skill E1 (audit_rtm.py)
│   ├── hexagonal-boundary-enforcer/   # Skill E2 (verify_boundaries.py)
│   ├── mcp-server-builder/            # Skill E2
│   ├── langgraph-grounded-agent/      # Skill E2
│   ├── security-auditor/              # Skill E3 (STRIDE / OWASP Top 10 / OWASP LLM)
│   ├── qa-test-auditor/               # Skill E3 (TDD + Anti-Reward-Hacking + >=80% cov)
│   └── human-review-log.md            # Registro acumulado de revisión humana (REV-01..REV-10)
├── src/audita_ips/                    # Prototipo Hexagonal Endurecido (BC-1..BC-4 + Adaptadores)
└── tests/                             # 36 pruebas offline (unitarias, integración, NFR y 17 seguridad)
```

---

## 3. Instalación y Ejecución desde Cero

### Paso 1: Clonar rama `entregable-3` y preparar entorno

```bash
git clone -b entregable-3 https://github.com/camarodriguezsal/AuditaIPS.git
cd AuditaIPS
cp .env.example .env
uv sync --python 3.12
```

### Paso 2: Levantar el sistema con un único comando (Docker Compose)

```bash
docker compose up -d --build
docker compose ps
curl -s http://localhost:8000/health
curl -s http://localhost:8000/health/ready
```

Swagger UI disponible en `http://localhost:8000/docs`.

### Paso 3: Ejecutar Pruebas de Software, Seguridad (V1–V4) y Análisis Estático

```bash
# 1. Consistencia SDD <-> BDD <-> RTM (0 errores)
python3 skills/rtm-consistency-auditor/scripts/audit_rtm.py --specs-dir docs/specs

# 2. Fronteras hexagonales ruff.toml
python3 skills/hexagonal-boundary-enforcer/scripts/verify_boundaries.py

# 3. Estilo + fronteras TID251 + análisis estático de seguridad Bandit (S)
uv run --no-sync ruff check src/ evals/ tests/
uv run --no-sync ruff check --select S src/

# 4. Suite completa (36 pruebas: unitarias, integración, P95/P99 y 17 negativas de seguridad)
uv run --no-sync pytest -v

# 5. Validación de Docker Compose
docker compose config -q && echo "Compose OK"
```

### Paso 4: Ejecutar el Pipeline de Evals y Graders (`/evals`)

```bash
# Modo 100% offline reproducible (Grader Determinista + Grader Juez calibrado + reportes)
uv run --no-sync python -m evals.run_evals

# (Opcional) Modo LLM-as-a-Judge en vivo usando GEMINI_API_KEY de .env
uv run --no-sync python -m evals.run_evals --live-judge
```

Los reportes generados se guardan en `evals/reports/latest_eval_report.json` y `evals/reports/latest_eval_report.md`.
