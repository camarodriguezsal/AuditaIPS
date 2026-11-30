# AuditaIPS — Plataforma Agéntica de Pre-Auditoría de Cuentas Médicas y Defensa de Glosas para IPS en Colombia

> **Curso:** Fundamentos de Ingeniería de Software Asistida por IA (ISAI) — Universidad Nacional de Colombia (2026-II)  
> **Entregable:** Entrega 1 (Unidades 1 y 2) — Tag/Release `v0.1.0`  
> **Grupo:** `Grupo 01` (Team 1) — Camilo Andres Rodriguez Salamanca, Jaider Andres Pinto Pinto, Alvaro Fabian Valderrama, Camilo Alfonso Mosquera Benavides

## Descripción General

**AuditaIPS** es una solución de software original diseñada para Instituciones Prestadoras de Servicios de Salud (IPS) pequeñas y medianas en Colombia. Integra **GenAI**, **Server-Side Agents**, **Retrieval-Augmented Generation (RAG)** y **Model Context Protocol (MCP)** para:

1. **Pre-auditar paquetes de facturación electrónica en salud (FEV + RIPS JSON + soportes clínicos)** antes de su radicación ante EPS/ERP, previniendo devoluciones y glosas bajo la **Resolución 2284 de 2023** y la **Resolución 2275 de 2023**.
2. **Garantizar cumplimiento de privacidad (Ley 1581 de 2012 y Res. 1995 de 1999)** mediante pseudonimización determinística de datos personales y clínicos (PII/PHI) previa a toda inferencia con modelos generativos.
3. **Gestionar respuestas técnicas a glosas radicadas** dentro del término perentorio de **15 días hábiles** (Ley 1438 de 2011 art. 57 / Decreto 441 de 2022), con trazabilidad normativa y contractual verificable.

## Estructura del Repositorio

```text
AuditaIPS/
├── AGENTS.md                          # Manual operativo del repositorio para agentes
├── README.md
├── docs/
│   ├── ROADMAP.md                     # Hoja de ruta ejecutiva de producto (H001-H004)
│   ├── constitution.md                # Constitución arquitectónica y de dominio
│   ├── adr/
│   │   ├── 000-template.md            # Plantilla MADR estricta
│   │   ├── 001-aislamiento-privacidad-y-separacion-mcp.md
│   │   └── 002-arquitectura-hexagonal-por-bounded-context.md
│   ├── informe/
│   │   ├── grupo-01-e1.html           # Fuente HTML del informe (origen del PDF)
│   │   ├── grupo-01-e1.md             # Versión Markdown del informe técnico
│   │   └── grupo-01-e1.pdf            # Informe técnico PDF compilado
│   └── specs/
│       ├── ddd-domain-model.md        # Delimitación del problema y modelo DDD
│       ├── sdd-architecture.md        # Arquitectura GenAI + Agents + RAG + MCP
│       ├── sdd-functional-requirements.yaml  # Requisitos Funcionales (SDD)
│       ├── sdd-nfr-requirements.yaml  # Requisitos No Funcionales cuantitativos (SDD)
│       ├── rtm.csv                    # Matriz de Trazabilidad (CSV)
│       ├── rtm.md                     # Matriz de Trazabilidad (Markdown)
│       ├── prompt-logbook.md          # Bitácora de Prompt/Context Engineering y Razonamiento
│       ├── features/                  # Escenarios BDD en Gherkin (.feature)
│       │   ├── bc1-ingesta-anonimizacion.feature
│       │   ├── bc2-gestion-contractual.feature
│       │   ├── bc3-preauditoria-cuentas.feature
│       │   ├── bc4-gestion-glosas-sla.feature
│       │   └── nfr-calidad-sistema.feature
│       └── diagrams/                  # Fuentes Mermaid (Context Map, DDD, Arquitectura, BPMN)
│           ├── context-map.mmd
│           ├── ddd-aggregates.mmd
│           ├── architecture-genai-mcp.mmd
│           └── bpmn-preauditoria-glosas.mmd
└── skills/                            # Skills reutilizables para evolución incremental
    ├── ddd-to-bdd-impact-propagator/
    │   └── SKILL.md
    └── rtm-consistency-auditor/
        ├── SKILL.md
        └── scripts/
            └── audit_rtm.py           # Validador determinístico de consistencia y generador RTM
```

## Validación Automatizada de Especificaciones

Para ejecutar el auditor determinístico de consistencia (Skill `rtm-consistency-auditor`):

```bash
python3 skills/rtm-consistency-auditor/scripts/audit_rtm.py --specs-dir docs/specs
```
