# Bitácora de Prompt Engineering, Modelos de Razonamiento y Configuración de Skills (`prompt-logbook.md`)

Este documento registra de forma estructurada y auditable cómo el equipo utilizó técnicas de **Prompt Engineering**, **Modelos de Razonamiento** y **Skills reutilizables** para construir y validar el modelo DDD, las especificaciones SDD y los escenarios BDD de **AuditaIPS**.

---

## Entrada 01 — Extracción de Reglas de Negocio Normativas y Delimitación DDD

- **Objetivo:** Identificar los *Bounded Contexts*, invariantes y lenguaje ubicuo del dominio de auditoría de cuentas médicas y glosas en Colombia sin caer en diseños genéricos de facturación.
- **Técnica aplicada:** **Role Prompting con restricciones estrictas + Chain-of-Thought (CoT)**. Se asignó el rol de *Arquitecto DDD especializado en regulación de salud colombiana (SGSSS)*, restringiendo la salida a normativa real (Resolución 2284/2023, Resolución 2275/2023, Decreto 441/2022, Ley 1581/2012) y exigiendo razonar paso a paso por qué cada subdominio debe separarse.

### Iteración 1 (Prompt inicial)
> *"Diseña un modelo DDD para un sistema de facturación y glosas médicas en Colombia usando IA."*

- **Respuesta obtenida:** Propuso 6 microservicios genéricos (`Usuarios`, `Facturación`, `IA`, `Reportes`, `Notificaciones`, `Base de Datos`), mezclando historias clínicas crudas con llamadas directas a un LLM y citando erróneamente la derogada Resolución 3047 de 2008 como norma principal vigente de soportes.
- **Qué falló / quedó ambiguo:**
  1. **Alucinación/desactualización normativa:** aplicó Res. 3047/2008 en lugar de Res. 2284/2023 y Res. 2275/2023 (RIPS JSON).
  2. **Violación de privacidad (Ley 1581):** no aisló la pseudonimización PII/PHI en un *Bounded Context* dedicado.
  3. **Anti-patrón técnico en DDD:** creó un Bounded Context llamado `"IA"` en lugar de modelar capacidades del negocio.

### Iteración 2 (Refinamiento hasta resultado válido)
> *"Actúa como Arquitecto DDD senior en salud colombiana. Restricciones: (1) Basa las reglas exclusivamente en Res. 2284/2023, Res. 2275/2023, Ley 1438/2011 art. 57 / Decreto 441/2022 y Ley 1581/2012; (2) Prohibido crear contextos técnicos como 'IA' o 'Reportes'; (3) Aísla la privacidad PII/PHI antes de cualquier procesamiento generativo; (4) Razona paso a paso (CoT) las invariantes de cada Agregado Raíz y justifica qué cálculos deben ser determinísticos vía MCP."*

- **Resultado válido obtenido:** Separación limpia en 4 Bounded Contexts orientados al negocio (`BC-1 Ingesta y Anonimización`, `BC-2 Gestión Contractual y Normativa`, `BC-3 Pre-Auditoría de Cuentas`, `BC-4 Gestión de Glosas y Términos Legales`) con invariantes explícitas y delegación determinística de RIPS, tarifas SOAT/ISS y días hábiles a servidores MCP.

---

## Entrada 02 — Especificación Formal SDD y NFRs Cuantitativos

- **Objetivo:** Redactar Requisitos Funcionales (RF) y Requisitos No Funcionales (NFR) cuantitativos con métricas P95/P99, RPS, disponibilidad y resiliencia realistas para una arquitectura híbrida síncrona + agéntica.
- **Técnica aplicada:** **Few-Shot Prompting + Structured Output (YAML Schema)**. Se suministraron 2 ejemplos completos de formato YAML con métricas cuantitativas verificables y método de medición explícito para impedir adjetivos vagos ("rápido", "seguro", "escalable").

### Iteración 1 (Prompt inicial)
> *"Genera los requisitos funcionales y no funcionales en YAML para AuditaIPS con métricas de latencia, throughput y disponibilidad."*

- **Respuesta obtenida:** Generó un único NFR de latencia global `P95 < 200 ms` aplicable a todo el sistema (incluyendo el Agente Pre-Auditor con RAG + LLM), lo cual es físicamente irrealizable, y omitió la tolerancia a fallos ante caídas del proveedor LLM.
- **Qué falló / quedó ambiguo:**
  1. **Métrica irrealista en pipeline LLM:** un agente RAG con múltiples pasos no puede garantizar `P95 < 200 ms`.
  2. **Falta de resiliencia ante fallo externo:** no especificó *circuit breaker*, RPO/RTO ni modo degradado.

### Iteración 2 (Refinamiento hasta resultado válido)
> *"Usa el esquema YAML de los 2 ejemplos Few-Shot adjuntos. Separa obligatoriamente las latencias en tres niveles: (a) API síncrona BC-1 (ms), (b) herramientas MCP determinísticas (ms) y (c) pipeline agéntico RAG+Guardrail (ms). Incluye NFRs cuantitativos de throughput (RPS sostenido/pico), disponibilidad mensual (%), tolerancia a fallos (circuit breaker, reintentos, RPO/RTO), tasa de fuga PII (0.0%) y fidelidad de citas (>=99.5%)."*

- **Resultado válido obtenido:** Archivos `sdd-functional-requirements.yaml` (10 RFs) y `sdd-nfr-requirements.yaml` (8 NFRs) con metas realistas, diferenciadas por capa y verificables en pruebas de carga (`k6`), OpenTelemetry y *chaos testing*.

---

## Entrada 03 — Resolución de Casos Borde en Escenarios BDD (Gherkin)

- **Objetivo:** Construir escenarios Gherkin (`Given-When-Then`) en español que cubran casos borde críticos del dominio colombiano: cómputo de 15 días hábiles con festivos Ley Emiliani, invariante contable de glosas y bloqueo de alucinaciones.
- **Técnica aplicada:** **Extended Thinking (Razonamiento Profundo) + Adversarial Edge-Case Prompting**. Se pidió al modelo razonar exhaustivamente sobre cómo podría fallar un cálculo legal o financiero en producción antes de emitir el Gherkin.

### Iteración 1 (Prompt inicial)
> *"Escribe escenarios Gherkin en español para BC-3 y BC-4 de AuditaIPS."*

- **Respuesta obtenida:** Produjo solo "caminos felices" (*happy paths*) y en el escenario de 15 días hábiles sumó días calendario (1 de junio + 15 = 16 de junio), violando la normativa colombiana de días hábiles y festivos.
- **Qué falló / quedó ambiguo:**
  1. **Error de cómputo legal:** confundió días calendario con días hábiles y omitió los festivos de junio en Colombia (Corpus Christi y Sagrado Corazón por Ley Emiliani).
  2. **Ausencia de invariantes negativas:** no probó descuadre contable (`valorAceptado + valorObjetado != valorGlosado`), ni bypass de aprobación humana (HITL), ni rechazo de citas alucinadas.

### Iteración 2 (Refinamiento hasta resultado válido)
> *"Aplica razonamiento profundo (Extended Thinking) paso a paso sobre los casos borde de BC-3 y BC-4. Verifica en el calendario real de Colombia 2026 los festivos de junio (lunes 8 y lunes 15 de junio de 2026) contando exactamente 15 días hábiles desde el lunes 1 de junio de 2026. Por cada requisito funcional incluye al menos un escenario positivo y un escenario negativo/borde con etiquetas `@RF-XX` y `@BCx-SCxx`."*

- **Resultado válido obtenido:** 27 escenarios Gherkin distribuidos en 5 archivos `.feature`, incluyendo el cómputo exacto del lunes `2026-06-01` → miércoles `2026-06-24` (15 días hábiles reales en Colombia), validación de descuadre contable (`BC4-SC04`), bloqueo HITL (`BC4-SC05`) y descarte de citas inexistentes (`BC3-SC06`).

---

## Configuración de Skills/Tools Reutilizables

Para permitir la evolución incremental de **AuditaIPS** sin reescribir especificaciones desde cero ante nuevas resoluciones del MinSalud o cambios de alcance, se diseñaron, implementaron y validaron **2 Skills reutilizables** alojadas en `proyecto/skills/`:

1. **`skills/ddd-to-bdd-impact-propagator/SKILL.md`**
   - **Propósito:** Recibe un cambio en el modelo de dominio DDD (nueva regla normativa, modificación de invariante o nuevo Value Object), ejecuta un análisis de impacto sobre `ddd-domain-model.md`, `sdd-functional-requirements.yaml`, `sdd-nfr-requirements.yaml` y los `.feature`, y propone parches incrementales verificando regresiones.
   - **Validación y corrección de alucinaciones:** Al probar la Skill con un cambio simulado (agregar causal de devolución `DE56` por firma digital ausente en FEV), la primera versión de la Skill propuso modificar el código `SO01` en lugar de añadir una regla independiente y olvidó actualizar el conteo de escenarios en el YAML. Se corrigió añadiendo una regla obligatoria de *preservación de escenarios existentes* y validación cruzada con la Skill 2.

2. **`skills/rtm-consistency-auditor/SKILL.md` + `scripts/audit_rtm.py`**
   - **Propósito:** Audita de forma determinística la consistencia bidireccional entre `sdd-functional-requirements.yaml`, `sdd-nfr-requirements.yaml` y todos los archivos `features/*.feature`. Detecta requisitos sin escenarios, escenarios huérfanos, etiquetas faltantes y NFRs sin métricas cuantitativas, y regenera/verifica `rtm.csv` y `rtm.md`.
   - **Validación y corrección de alucinaciones:** En la primera ejecución sobre los borradores, el script detectó un desfase real: un escenario usaba la etiqueta `@BC3-SC05` duplicada y otro NFR carecía de umbral numérico explícito en el `.feature`. Se corrigieron las etiquetas y se incorporó el script como compuerta obligatoria antes de etiquetar `v0.1.0`.
