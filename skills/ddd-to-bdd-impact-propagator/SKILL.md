---
name: ddd-to-bdd-impact-propagator
description: Analiza el impacto incremental de cambios en el modelo de dominio DDD de AuditaIPS (nuevas reglas normativas MinSalud, agregados, invariantes o Value Objects) y los propaga de forma controlada hacia las especificaciones SDD (YAML) y escenarios BDD (Gherkin .feature) sin reescribir desde cero ni introducir regresiones.
---

# Skill: Propagador Incremental de Impacto DDD → SDD → BDD (`ddd-to-bdd-impact-propagator`)

## Cuándo usar esta Skill
Activa esta Skill cada vez que ocurra un cambio de alcance, una actualización normativa colombiana (p. ej., nueva circular MinSalud, modificación a la Res. 2284/2023 o cambio en RIPS Res. 2275/2023) o una refactorización del modelo de dominio DDD en `docs/specs/ddd-domain-model.md`.

## Entradas requeridas
1. **Descripción del cambio de dominio:** regla de negocio agregada, modificada o deprecada, con su referencia normativa/contractual exacta.
2. **Bounded Context afectado:** `BC-1`, `BC-2`, `BC-3` o `BC-4` (o varios).
3. **Artefactos base del repositorio:**
   - `docs/specs/ddd-domain-model.md`
   - `docs/specs/sdd-functional-requirements.yaml`
   - `docs/specs/sdd-nfr-requirements.yaml`
   - `docs/specs/features/*.feature`

## Procedimiento Paso a Paso

### Paso 1: Análisis de Impacto en el Modelo DDD
- Identifica si el cambio afecta:
  - El **Lenguaje Ubicuo** (nuevos términos o redefiniciones).
  - Un **Agregado Raíz**, sus **invariantes** o sus **Entidades/Value Objects**.
  - El **Context Map** (nuevos eventos de dominio o contratos MCP).
- **Regla anti-alucinación:** Ninguna regla normativa nueva puede añadirse sin citar el acto administrativo o cláusula contractual real suministrada por el usuario o verificada en el repositorio.

### Paso 2: Matriz de Impacto SDD (YAML)
- Mapea qué requisitos `RF-XX` o `NFR-XX` resultan afectados:
  - Si es una capacidad nueva, crea un nuevo ID consecutivo (`RF-11`, `NFR-09`, etc.) sin renumerar IDs existentes.
  - Si es un NFR, exige obligatoriamente métricas cuantitativas (`p95_ms`, `p99_ms`, `rps`, `%`, `RPO/RTO`).
  - Verifica si requiere nueva herramienta determinística MCP (cálculos financieros, catálogos o fechas legales jamás deben delegarse al LLM).

### Paso 3: Propagación Incremental a Escenarios Gherkin (`.feature`)
- Por cada requisito creado o modificado, añade o ajusta escenarios en el archivo `docs/specs/features/*.feature` correspondiente siguiendo estas restricciones:
  1. **Preservación de regresión:** nunca elimines ni sobrescribas escenarios existentes no relacionados con el cambio.
  2. **Cobertura dual obligatoria:** incluye al menos un escenario positivo (*happy path*) y un escenario negativo/borde que pruebe la invariante del agregado.
  3. **Etiquetado estricto:** cada escenario debe llevar exactamente dos etiquetas de trazabilidad: `@RF-XX` (o `@NFR-XX`) y su ID único `@BCx-SCxx` (o `@NFR-SCxx`).

### Paso 4: Verificación Cruzada Obligatoria
- Al finalizar la propagación, invoca la Skill `rtm-consistency-auditor` ejecutando:
  ```bash
  python3 skills/rtm-consistency-auditor/scripts/audit_rtm.py --specs-dir docs/specs --update-rtm
  ```
- Si el auditor reporta huérfanos, etiquetas duplicadas o NFRs sin métrica numérica, corrige antes de cerrar el cambio.

## Registro de Validación y Corrección de Alucinaciones
- **Caso de prueba ejecutado:** Simulación de incorporación de causal de devolución `DE56` (ausencia de firma digital válida en FEV).
- **Fallo detectado en v0.1 de la Skill:** El asistente propuso reutilizar la causal `SO01` y omitió actualizar el arreglo `bdd_scenarios` en `sdd-functional-requirements.yaml`.
- **Corrección aplicada en v1.0:** Se añadieron las restricciones explícitas de no sobrescribir causales/escenarios existentes y la compuerta obligatoria con `audit_rtm.py` en el Paso 4.
