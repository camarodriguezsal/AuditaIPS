---
name: rtm-consistency-auditor
description: Audita determinísticamente la consistencia bidireccional entre las especificaciones SDD (YAML), los escenarios BDD Gherkin (.feature) y la Matriz de Trazabilidad (RTM) de AuditaIPS, detectando requisitos huérfanos, etiquetas duplicadas, NFRs sin métricas cuantitativas y actualizando automáticamente rtm.csv y rtm.md.
---

# Skill: Auditor de Consistencia y Generador RTM (`rtm-consistency-auditor`)

## Cuándo usar esta Skill
Activa esta Skill después de cualquier edición en `docs/specs/sdd-functional-requirements.yaml`, `docs/specs/sdd-nfr-requirements.yaml` o `docs/specs/features/*.feature`, y como compuerta obligatoria previa a generar cualquier release/tag en Git (p. ej. `v0.1.0`).

## Reglas de Auditoría Determinística
El script `scripts/audit_rtm.py` valida sin intervención probabilística del LLM:

1. **Trazabilidad hacia adelante (SDD → BDD):** Todo `RF-XX` y `NFR-XX` declarado en YAML debe referenciar al menos un escenario BDD existente en `docs/specs/features/*.feature`.
2. **Trazabilidad hacia atrás (BDD → SDD):** Toda etiqueta `@BCx-SCxx` o `@NFR-SCxx` presente en un `.feature` debe estar registrada en algún requisito del YAML (cero escenarios huérfanos).
3. **Unicidad de identificadores:** No se permiten IDs de requisitos ni etiquetas de escenario duplicadas.
4. **Cuantificación obligatoria de NFRs:** Todo `NFR-XX` debe contener valores numéricos explícitos en su bloque `target` y en su escenario Gherkin asociado (p. ej., `ms`, `RPS`, `%`, `min`).
5. **Sincronización automática de RTM:** Con la bandera `--update-rtm`, regenera `docs/specs/rtm.csv` y `docs/specs/rtm.md` reflejando el estado real del repositorio.

## Ejecución

```bash
python3 skills/rtm-consistency-auditor/scripts/audit_rtm.py --specs-dir docs/specs
```

Para actualizar automáticamente la RTM tras un cambio válido:

```bash
python3 skills/rtm-consistency-auditor/scripts/audit_rtm.py --specs-dir docs/specs --update-rtm
```

## Registro de Validación y Corrección de Alucinaciones
- **Hallazgo real durante pruebas de la Skill:** Al auditar el primer borrador generado con IA, el script detectó dos defectos inmediatos: (1) etiqueta `@BC3-SC05` duplicada por error de copiado del LLM en dos escenarios distintos, y (2) un NFR redactado sin umbral numérico en el bloque `Entonces` del archivo `.feature`.
- **Corrección aplicada:** Se añadieron las reglas de unicidad de etiquetas y validación cuantitativa de bloques `Entonces` dentro de `audit_rtm.py`, logrando 0 errores en la línea base `v0.1.0`.
