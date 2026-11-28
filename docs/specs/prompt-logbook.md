# Bitácora de Prompt Engineering, Context Engineering, Razonamiento y Skills (`prompt-logbook.md`)

Este documento registra de forma estructurada y auditable cómo el equipo aplicó técnicas de **Prompt Engineering**, **Context Engineering** (flujo *Explorar → Destilar → Ejecutar en Contexto Limpio*), **Modelos de Razonamiento** y **Skills reutilizables** para construir y validar el modelo DDD, las especificaciones SDD y los escenarios BDD de **AuditaIPS**.

---

## Estrategia Transversal de Context Engineering e Higiene de Sesión

Para evitar *context rot* (degradación de atención por arrastrar hipótesis descartadas en hilos largos) y minimizar el consumo innecesario de tokens:
1. **Explorar → Planificar → Ejecutar:** En cada entrada se separó una fase exploratoria de análisis (sin generar artefactos definitivos) de la fase de redacción formal.
2. **Compactación (*Compaction*) y Contexto Limpio:** Al cerrar cada exploración se destiló un resumen breve (≤ 10 líneas) con las opciones descartadas y acuerdos aprobados, abriendo una **sesión limpia** para redactar el artefacto final.
3. **Delimitación con Etiquetas XML:** Todo prompt refinado separó instrucciones, reglas de dominio, ejemplos y datos mediante etiquetas (`<role>`, `<context>`, `<domain_rules>`, `<examples>`, `<task>`) para evitar ambigüedades e inyecciones de instrucción.
4. **Verificación Determinística:** Ninguna salida probabilística del LLM se aceptó sin validación determinística posterior (`skills/rtm-consistency-auditor/scripts/audit_rtm.py`).

---

## Entrada 01 — Extracción de Reglas de Negocio Normativas y Delimitación DDD

- **Objetivo:** Identificar los *Bounded Contexts*, invariantes y lenguaje ubicuo del dominio de auditoría de cuentas médicas y glosas en Colombia sin caer en diseños genéricos de facturación.
- **Técnica aplicada:** **Role Prompting con justificación (*Why*) + Instrucciones Afirmativas + Delimitación XML + Chain-of-Thought (CoT)**. Se asignó el rol de *Arquitecto DDD especializado en regulación de salud colombiana (SGSSS)*, explicando por qué la privacidad (Ley 1581) y la normativa vigente (Res. 2284/2023 y Res. 2275/2023) condicionan las fronteras del dominio, y exigiendo razonamiento paso a paso en `<analysis>` antes de emitir `<output>`.

### Iteración 1 (Prompt inicial — pobre y ambiguo)
> *"Diseña un modelo DDD para un sistema de facturación y glosas médicas en Colombia usando IA."*

- **Respuesta obtenida:** Propuso 6 microservicios genéricos (`Usuarios`, `Facturación`, `IA`, `Reportes`, `Notificaciones`, `Base de Datos`), mezclando historias clínicas crudas con llamadas directas a un LLM y citando erróneamente la derogada Resolución 3047 de 2008 como norma principal vigente de soportes.
- **Qué falló / quedó ambiguo:**
  1. **Alucinación/desactualización normativa:** aplicó Res. 3047/2008 en lugar de Res. 2284/2023 y Res. 2275/2023 (RIPS JSON).
  2. **Violación de privacidad (Ley 1581):** no aisló la pseudonimización PII/PHI en un *Bounded Context* dedicado.
  3. **Anti-patrón técnico en DDD:** creó un *Bounded Context* llamado `"IA"` en lugar de modelar capacidades del negocio.

### Iteración 2 (Refinamiento en sesión limpia con XML + CoT + Justificación)
```xml
<role>
Actúa como Arquitecto DDD senior especializado en regulación del SGSSS en Colombia.
</role>

<domain_rules>
- Normativa vigente obligatoria: Resolución 2284/2023 (soportes FEV y Manual Único de Glosas),
  Resolución 2275/2023 (RIPS JSON), Ley 1438/2011 art. 57 / Decreto 441/2022 (15 días hábiles)
  y Ley 1581/2012 (protección de datos sensibles PII/PHI).
- Por qué importa: enviar historia clínica sin pseudonimizar a un LLM externo es sancionable
  por la SIC, y delegar cálculos tarifarios o plazos legales a un LLM produce glosas firmes.
- Modela Bounded Contexts exclusivamente por capacidades de negocio (evita contextos técnicos
  como "IA" o "Reportes") y separa el razonamiento semántico (GenAI+RAG) de los cálculos
  determinísticos (servidores MCP).
</domain_rules>

<task>
Razona paso a paso dentro de <analysis> la delimitación de Bounded Contexts, invariantes de
cada Agregado Raíz y la Matriz de Decisión (Código Determinista MCP vs. GenAI). Luego emite el
modelo final estructurado en <output>.
</task>
```

- **Resultado válido obtenido:** Separación limpia en 4 *Bounded Contexts* orientados al negocio (`BC-1 Ingesta y Anonimización`, `BC-2 Gestión Contractual y Normativa`, `BC-3 Pre-Auditoría de Cuentas`, `BC-4 Gestión de Glosas y Términos Legales`) con invariantes explícitas y delegación determinística de RIPS, tarifas SOAT/ISS y días hábiles a servidores MCP (formalizado en `docs/specs/ddd-domain-model.md` y `docs/adr/001-aislamiento-privacidad-y-separacion-mcp.md`).

---

## Entrada 02 — Especificación Formal SDD y NFRs Cuantitativos

- **Objetivo:** Redactar Requisitos Funcionales (RF) y Requisitos No Funcionales (NFR) cuantitativos con métricas P95/P99, RPS, disponibilidad y resiliencia realistas para una arquitectura híbrida síncrona + agéntica.
- **Técnica aplicada:** **Few-Shot Prompting + Structured Output (YAML Schema) + Context Compaction**. Tras explorar los perfiles de carga y destilar los acuerdos de arquitectura, se abrió una sesión limpia suministrando 2 ejemplos canónicos YAML dentro de `<examples>` con métricas cuantitativas y método de medición explícito para impedir adjetivos vagos ("rápido", "seguro", "escalable").

### Iteración 1 (Prompt inicial)
> *"Genera los requisitos funcionales y no funcionales en YAML para AuditaIPS con métricas de latencia, throughput y disponibilidad."*

- **Respuesta obtenida:** Generó un único NFR de latencia global `P95 < 200 ms` aplicable a todo el sistema (incluyendo el Agente Pre-Auditor con RAG + LLM), lo cual es físicamente irrealizable, y omitió la tolerancia a fallos ante caídas del proveedor LLM.
- **Qué falló / quedó ambiguo:**
  1. **Métrica irrealista en pipeline LLM:** un agente RAG con múltiples pasos no puede garantizar `P95 < 200 ms`.
  2. **Falta de resiliencia ante fallo externo:** no especificó *circuit breaker*, RPO/RTO ni modo degradado.

### Iteración 2 (Refinamiento en sesión limpia con XML + Few-Shot)
```xml
<context>
Resumen destilado de arquitectura AuditaIPS: API síncrona en BC-1 (validación RIPS + bóveda
PII), servidores MCP determinísticos (tarifas SOAT/ISS, CUPS/CIE-10, calendario CO) y pipeline
asíncrono agéntico RAG + Guardrail en BC-3/BC-4.
</context>

<examples>
  <example>
    id: "NFR-01"
    category: "Latencia (Ingesta y API Síncrona)"
    target: { p95_ms: 850, p99_ms: 1500 }
    measurement_method: "Pruebas de carga k6 con 50 usuarios concurrentes"
  </example>
  <example>
    id: "NFR-06"
    category: "Tolerancia a Fallos y Resiliencia"
    target: { circuit_breaker_failure_threshold_percent: 50, rpo_minutes: 5, rto_minutes: 15 }
    measurement_method: "Chaos testing inyectando HTTP 503 hacia proveedor LLM"
  </example>
</examples>

<task>
Genera `sdd-functional-requirements.yaml` (RF-01..RF-10) y `sdd-nfr-requirements.yaml`
(NFR-01..NFR-08) separando latencias por capa (API síncrona, MCP determinístico y pipeline
agéntico RAG), e incluyendo throughput (RPS sostenido/pico), disponibilidad mensual (%),
tolerancia a fallos, fuga PII (0.0%) y fidelidad de citas (>= 99.5%).
</task>
```

- **Resultado válido obtenido:** Archivos `docs/specs/sdd-functional-requirements.yaml` (10 RFs) y `docs/specs/sdd-nfr-requirements.yaml` (8 NFRs) con metas realistas, diferenciadas por capa y verificables en pruebas de carga (`k6`), OpenTelemetry y *chaos testing*.

---

## Entrada 03 — Resolución de Casos Borde en Escenarios BDD (Gherkin)

- **Objetivo:** Construir escenarios Gherkin (`Given-When-Then`) en español que cubran casos borde críticos del dominio colombiano: cómputo de 15 días hábiles con festivos Ley Emiliani, invariante contable de glosas y bloqueo de alucinaciones.
- **Técnica aplicada:** **Extended Thinking (Razonamiento Profundo) + Self-Consistency + Adversarial Edge-Case Prompting**. Se ejecutaron 3 rutas independientes de verificación de calendario y reglas de borde antes de redactar el Gherkin definitivo para detectar ambigüedades en causales de glosa y plazos legales.

### Iteración 1 (Prompt inicial)
> *"Escribe escenarios Gherkin en español para BC-3 y BC-4 de AuditaIPS."*

- **Respuesta obtenida:** Produjo solo "caminos felices" (*happy paths*) y en el escenario de 15 días hábiles sumó días calendario (1 de junio + 15 = 16 de junio), violando la normativa colombiana de días hábiles y festivos.
- **Qué falló / quedó ambiguo:**
  1. **Error de cómputo legal:** confundió días calendario con días hábiles y omitió los festivos de junio en Colombia (Corpus Christi y Sagrado Corazón por Ley Emiliani).
  2. **Ausencia de invariantes negativas:** no probó descuadre contable (`valorAceptado + valorObjetado != valorGlosado`), ni bypass de aprobación humana (HITL), ni rechazo de citas alucinadas.

### Iteración 2 (Refinamiento con Extended Thinking + Self-Consistency + XML)
```xml
<domain_rules>
- Calendario Colombia 2026: festivos Ley Emiliani en junio = lunes 2026-06-08 (Corpus Christi)
  y lunes 2026-06-15 (Sagrado Corazón). Sábados y domingos no cuentan.
- Invariantes BC-3 y BC-4: bloqueo obligatorio ante causal crítica sin sustento verificado;
  valorAceptado + valorObjetado == valorGlosado; aprobación humana (AUDITOR_MEDICO) obligatoria
  antes de enviar a EPS; escalación automática a CRITICA_SLA cuando diasHabilesRestantes <= 3.
</domain_rules>

<task>
Usa razonamiento profundo (Extended Thinking) en <analysis> para verificar día por día el
cómputo de 15 días hábiles desde el lunes 2026-06-01. Luego genera en <output> los escenarios
Gherkin en español incluyendo por cada RF al menos un escenario positivo y un escenario
negativo/borde etiquetados con `@RF-XX` y `@BCx-SCxx` (en lenguaje ubicuo de negocio, sin
nombres de clases Python ni tablas SQL).
</task>
```

- **Resultado válido obtenido:** 27 escenarios Gherkin distribuidos en 5 archivos `.feature`, incluyendo el cómputo exacto verificado por consenso (`2026-06-01` → miércoles `2026-06-24`, 15 días hábiles reales en Colombia), validación de descuadre contable (`BC4-SC04`), bloqueo HITL (`BC4-SC05`) y descarte de citas inexistentes (`BC3-SC06`).

---

## Configuración de Skills/Tools Reutilizables

Para permitir la evolución incremental de **AuditaIPS** sin reescribir especificaciones desde cero ante nuevas resoluciones del MinSalud o cambios de alcance, se diseñaron, implementaron y validaron **2 Skills reutilizables** alojadas en `skills/`:

1. **`skills/ddd-to-bdd-impact-propagator/SKILL.md`**
   - **Propósito:** Recibe un cambio en el modelo de dominio DDD (nueva regla normativa, modificación de invariante o nuevo Value Object), ejecuta un análisis de impacto sobre `ddd-domain-model.md`, `sdd-functional-requirements.yaml`, `sdd-nfr-requirements.yaml` y los `.feature`, y propone parches incrementales verificando regresiones.
   - **Validación y corrección de alucinaciones:** Al probar la Skill con un cambio simulado (agregar causal de devolución `DE56` por firma digital ausente en FEV), la primera versión de la Skill propuso modificar el código `SO01` en lugar de añadir una regla independiente y olvidó actualizar el conteo de escenarios en el YAML. Se corrigió añadiendo una regla obligatoria de *preservación de escenarios existentes* y validación cruzada con la Skill 2.

2. **`skills/rtm-consistency-auditor/SKILL.md` + `scripts/audit_rtm.py`**
   - **Propósito:** Audita de forma determinística la consistencia bidireccional entre `sdd-functional-requirements.yaml`, `sdd-nfr-requirements.yaml` y todos los archivos `features/*.feature`. Detecta requisitos sin escenarios, escenarios huérfanos, etiquetas faltantes y NFRs sin métricas cuantitativas, y regenera/verifica `rtm.csv` y `rtm.md`.
   - **Validación y corrección de alucinaciones:** En la primera ejecución sobre los borradores, el script detectó un desfase real: un escenario usaba la etiqueta `@BC3-SC05` duplicada y otro NFR carecía de umbral numérico explícito en el `.feature`. Se corrigieron las etiquetas y se incorporó el script como compuerta obligatoria antes de etiquetar `v0.1.0`.
