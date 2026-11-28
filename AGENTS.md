# AGENTS.md — Manual Operativo del Repositorio (AuditaIPS)

> Este archivo describe únicamente el **estado actual y operativo** del repositorio. No reemplaza la Constitución (`docs/constitution.md`) ni el diseño de negocio (`docs/specs/ddd-domain-model.md`).

## Estado Actual del Repositorio (Entrega 1 — Especificación y Diseño)

```text
AuditaIPS/
├── AGENTS.md
├── README.md
├── docs/
│   ├── ROADMAP.md                    # Hitos de producto en lenguaje de negocio
│   ├── constitution.md               # Principios arquitectónicos e invariantes innegociables
│   ├── adr/                          # Architecture Decision Records (formato MADR estricto)
│   ├── informe/                      # Informe técnico del entregable
│   └── specs/                        # DDD, SDD (YAML), BDD (.feature), RTM y diagramas Mermaid
└── skills/
    ├── ddd-to-bdd-impact-propagator/ # Propagación incremental DDD -> SDD -> BDD
    └── rtm-consistency-auditor/      # Validador determinístico SDD <-> BDD <-> RTM
```

*(Nota: la fase actual corresponde a la Entrega 1; aún no existe código fuente en `src/` ni suite `tests/`.)*

## Comandos de Verificación Determinística

Ejecutar desde la raíz del repositorio antes de cualquier commit o tag:

```bash
# Auditar consistencia bidireccional SDD <-> BDD <-> RTM (debe terminar con 0 errores)
python3 skills/rtm-consistency-auditor/scripts/audit_rtm.py --specs-dir docs/specs

# Regenerar docs/specs/rtm.csv y docs/specs/rtm.md tras cambios válidos en YAML o .feature
python3 skills/rtm-consistency-auditor/scripts/audit_rtm.py --specs-dir docs/specs --update-rtm
```

## Reglas Operativas de Trabajo para Agentes

1. **Plan → Build:** Analizar impacto, ambigüedades y cumplimiento de `docs/constitution.md` antes de modificar archivos.
2. **Orden causal arquitectónico:** Ninguna decisión estructural nueva se incorpora a `docs/constitution.md` o a un hito sin registrar primero su ADR en `docs/adr/` usando `docs/adr/000-template.md`.
3. **Uso de Skills:** Ante cambios en `docs/specs/ddd-domain-model.md`, activar `skills/ddd-to-bdd-impact-propagator/SKILL.md` y validar al cierre con `skills/rtm-consistency-auditor/SKILL.md`.
4. **Higiene del repositorio:** No versionar archivos dentro de `Documentos/` (ignorado en `.gitignore`).
