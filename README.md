# AuditaIPS — Plataforma Agéntica de Pre-Auditoría de Cuentas Médicas y Defensa de Glosas

> **Curso:** Fundamentos de Ingeniería de Software Asistida por IA (ISIA) — Universidad Nacional de Colombia (2026-II)  
> **Entregable:** Entrega 2 — Arquitectura, Diseño Detallado y Prototipo Funcional Operativo (Rama `entregable-2`)  
> **Grupo 01:** Camilo Andres Rodriguez Salamanca, Jaider Andres Pinto Pinto, Alvaro Fabian Valderrama, Camilo Alfonso Mosquera Benavides

---

## 1. Descripción del Sistema y Funcionalidades Operativas

**AuditaIPS** es una plataforma agéntica diseñada para Instituciones Prestadoras de Servicios de Salud (IPS) en Colombia, construida **100% con IA bajo supervisión humana** siguiendo **Arquitectura Hexagonal por Bounded Context (`ADR-001`..`ADR-005`)**:

- **BC-1 — Ingesta Segura y Privacidad (`Ley 1581/2012`):** Valida esquemas RIPS JSON (`Res. 2275/2023`), ejecuta pseudonimización de doble pase (regex + detector NER léxico), cifra el mapa de tokens en bóveda local **`AES-256-GCM`** (`0.0%` fuga PII) y emite `PaqueteAnonimizadoListo`.
- **BC-2 — Acuerdos de Voluntades y RAG Híbrido (`Res. 2284/2023`):** Versiona Acuerdos de Voluntades IPS-EPS impidiendo vigencias solapadas (`409 Conflict`) y expone búsqueda **RAG híbrida** (`PostgreSQL 16 + pgvector` HNSW 768d con `gemini-embedding-001` + `tsvector` léxico, con doble en memoria para pruebas offline).
- **BC-3 — Pre-Auditoría Agéntica (`LangGraph` + `mcp-tariff-catalog`):** Cruza tarifas exactas SOAT (UVT) / ISS 2001 en `Decimal` (sin LLM), verifica soportes obligatorios `Res. 2284/2023`, ejecuta `LangGraphPreAuditAgent` (`StateGraph` + `ChatGoogleGenerativeAI` salida estructurada) con **Guardrail que bloquea el 100% de hallazgos sin `CitaVerificada`** y **fallback determinista automático** si falta `GEMINI_API_KEY` o falla el proveedor.
- **BC-4 — Defensa de Glosas, 15 Días Hábiles (`Ley Emiliani`) y HITL:** Calcula el término perentorio de 15 días hábiles colombianos vía `mcp-co-calendar`, escala a `CRITICA_SLA` si restan `<= 3` días (`GlosaVencimientoCritico`), genera borradores técnicos (`RS01`/`RS02`/`RS03`) cumpliendo `valorAceptado + valorObjetado == valorGlosado` y exige aprobación/firma auditable exclusiva de **`AUDITOR_MEDICO`** (`403` para otros roles) antes de des-pseudonimizar y emitir a la EPS.
- **Triple Adaptador Primario:** Paridad funcional entre **FastAPI REST** (`/api/v1/*`, `/health`, `/health/ready`, RBAC), **Typer CLI** (`audita-ips`) y **MCPServer v2 (`stdio`)** (`opencode.json`).

---

## 2. Estructura del Repositorio

```text
AuditaIPS/
├── AGENTS.md                          # Manual operativo del repositorio
├── CHANGELOG.md                       # Historial de versiones (Keep a Changelog: v0.1.0 -> v0.2.0)
├── README.md                          # Guía de instalación, ejecución y pruebas
├── pyproject.toml                     # Proyecto Python 3.12 (uv, Ruff, Pytest)
├── Dockerfile                         # Imagen de la API FastAPI
├── docker-compose.yml                 # PostgreSQL 16 (pgvector) + API FastAPI
├── .env.example                       # Plantilla de variables de entorno (sin secretos)
├── opencode.json                      # Registro local del servidor MCP (stdio)
├── docs/
│   ├── ROADMAP.md                     # Hitos H001-H004
│   ├── constitution.md                # Principios innegociables (ADR-001..ADR-005)
│   ├── adr/                           # 5 ADRs en formato MADR estricto (001..005)
│   ├── informe/                       # Informes E1 y E2 (grupo-01-e2.pdf)
│   └── specs/                         # DDD, SDD, BDD (.feature), RTM y Diseño Detallado
├── skills/
│   ├── ddd-to-bdd-impact-propagator/  # Skill E1
│   ├── rtm-consistency-auditor/       # Skill E1 (audit_rtm.py)
│   ├── hexagonal-boundary-enforcer/   # Skill E2 (Arquitectura + verify_boundaries.py)
│   ├── mcp-server-builder/            # Skill E2 (Protocolo MCP stdio)
│   ├── langgraph-grounded-agent/      # Skill E2 (LangGraph + Guardrail + Fallback)
│   └── human-review-log.md            # Registro de revisión humana y limitaciones IA
├── src/audita_ips/
│   ├── shared/                        # Excepciones, EventBusPort, Logging JSON stderr, CircuitBreaker
│   ├── bc1_ingesta/                   # domain/ + application/ (+ ruff.toml)
│   ├── bc2_conocimiento/              # domain/ + application/ (+ ruff.toml)
│   ├── bc3_preauditoria/              # domain/ + application/ (+ ruff.toml)
│   ├── bc4_glosas/                    # domain/ + application/ (+ ruff.toml)
│   └── adapters/
│       ├── inbound/                   # FastAPI (api/), Typer (cli.py), MCP (mcp_server.py)
│       └── outbound/                  # AES-256-GCM vault, pgvector RAG, LangGraph agents, factory.py
└── tests/                             # Suite pytest 100% offline (13 pruebas)
```

---

## 3. Instalación y Ejecución desde Cero

### Prerrequisitos
- **Python 3.11+** y **[uv](https://docs.astral.sh/uv/)** (`uv --version`)
- **Docker** y **Docker Compose** (para levantar PostgreSQL 16 + `pgvector` y la API en contenedores)
- *(Opcional)* Clave gratuita de Google AI Studio (`GEMINI_API_KEY`) para activar embeddings `gemini-embedding-001` en `pgvector` y razonamiento `LangGraph` con Gemini. Sin la clave, el sistema opera normalmente en modo `deterministic_fallback`.

### Paso 1: Clonar rama `entregable-2` y configurar entorno

```bash
git clone -b entregable-2 https://github.com/camarodriguezsal/AuditaIPS.git
cd AuditaIPS
cp .env.example .env
# (Opcional) Edita .env y coloca tu GEMINI_API_KEY real
uv sync --python 3.12
```

### Paso 2: Ejecutar todas las compuertas de verificación (100% offline)

```bash
# 1. Consistencia SDD <-> BDD <-> RTM (debe dar 0 errores)
python3 skills/rtm-consistency-auditor/scripts/audit_rtm.py --specs-dir docs/specs

# 2. Auditoría de fronteras hexagonales ruff.toml
python3 skills/hexagonal-boundary-enforcer/scripts/verify_boundaries.py

# 3. Análisis estático Ruff (TID251 fronteras + lint)
uv run --no-sync ruff check src/ tests/

# 4. Suite de pruebas automatizadas 100% offline
uv run --no-sync pytest -v

# 5. Validación de Docker Compose
docker compose config -q && echo "Compose OK"
```

### Paso 3: Levantar con Docker Compose (`pgvector/pgvector:pg16` + API FastAPI)

```bash
docker compose up -d --build
docker compose ps
curl -s http://localhost:8000/health
curl -s http://localhost:8000/health/ready
```

Documentación interactiva Swagger UI disponible en: `http://localhost:8000/docs`.

### Paso 4: Ejecutar localmente sin Docker (API, CLI o Servidor MCP)

```bash
# API REST local
uv run --no-sync uvicorn audita_ips.adapters.inbound.api.app:app --reload --port 8000

# CLI operativa (ejemplos determinísticos)
uv run --no-sync audita-ips health
uv run --no-sync audita-ips tariff 890701 J189 129477
uv run --no-sync audita-ips glosa-deadline 2026-03-25 --reference-date 2026-04-15
uv run --no-sync audita-ips search-normativa "soportes obligatorios urgencias"

# Servidor MCP (transporte stdio — configurado también en opencode.json)
uv run --no-sync python -m audita_ips.adapters.inbound.mcp_server
```
