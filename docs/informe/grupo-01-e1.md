# Informe Técnico — Entregable 1: AuditaIPS
**Universidad Nacional de Colombia — Fundamentos de Ingeniería de Software asistida por IA (2026-II)**  
**Unidades 1 y 2 — Base Analítica, DDD, SDD, BDD, Prompt Engineering y Skills**

---

## 1. Equipo
- **Identificador del grupo:** `Grupo 01` (Team 1)
- **Integrantes:**
  - `Camilo Andres Rodriguez Salamanca` — `camarodriguezsal@unal.edu.co`
  - `Jaider Andres Pinto Pinto` — `jpintop@unal.edu.co`
  - `Alvaro Fabian Valderrama` — `fabianvalderrama18@gmail.com`
  - `Camilo Alfonso Mosquera Benavides` — `camosquerab@unal.edu.co`

---

## 2. Sistema de Software / Problema de Negocio
- **Nombre de la solución:** **AuditaIPS** — Plataforma Agéntica de Pre-Auditoría de Cuentas Médicas y Defensa de Glosas para IPS en Colombia.
- **Descripción breve del dominio:** Plataforma de software asistida por IA orientada a Instituciones Prestadoras de Servicios de Salud (IPS) pequeñas y medianas en Colombia para pre-auditar paquetes de Factura Electrónica de Venta en Salud (FEV + RIPS JSON + soportes clínicos) antes de su radicación ante EPS/ERP y gestionar técnicamente respuestas a glosas dentro del plazo legal perentorio de 15 días hábiles (**Resolución 2284/2023**, **Resolución 2275/2023**, **Ley 1438/2011 art. 57**, **Decreto 441/2022** y **Ley 1581/2012**).
- **Arquitectura propuesta:** Arquitectura modular orientada a eventos por *Bounded Context* que integra:
  - **Zona de Privacidad Local (BC-1):** pseudonimización PII/PHI con bóveda `AES-256-GCM`.
  - **Motor RAG Híbrido (BC-2):** Vector + BM25 + *Reranker* sobre normativa MinSalud y Acuerdos de Voluntades.
  - **Server-Side Agents (BC-3 y BC-4):** *Agente Pre-Auditor* y *Agente Defensa de Glosas* con *Guardrail* anti-alucinación y aprobación *Human-in-the-Loop* (HITL).
  - **Servidores MCP determinísticos:** `mcp-rips-validator`, `mcp-tariff-catalog` y `mcp-co-calendar`.
- **Repositorio Git (tag/release `v0.1.0`):** <https://github.com/camarodriguezsal/AuditaIPS/releases/tag/v0.1.0>.

**Figura 1.** Mapa de Contextos (*Context Map*) e integración con la capa determinística MCP de AuditaIPS. Fuentes Mermaid en `docs/specs/diagrams/` (`context-map.mmd`, `ddd-aggregates.mmd`, `architecture-genai-mcp.mmd`, `bpmn-preauditoria-glosas.mmd`).

---

## 3. Delimitación del Problema y Análisis de Dominio (DDD)

### 3.1 Justificación Contextual en Colombia e Inexistencia de Solución Equivalente
En el SGSSS colombiano, la entrada en vigencia de la **Resolución 2284 de 2023** (soportes obligatorios de cobro de FEV y Manual Único de Devoluciones, Glosas y Respuestas) y la **Resolución 2275 de 2023** (RIPS JSON) aumentó la exigencia técnica y documental sobre las IPS. Mientras las EPS ejecutan auditorías automatizadas masivas, las IPS pequeñas y medianas revisan cuentas manualmente, sufriendo devoluciones evitables y pérdida definitiva de cartera cuando se vence el plazo de 15 días hábiles para responder glosas (Ley 1438/2011 art. 57 y Decreto 441/2022).

| Categoría existente | Ejemplos en Colombia | Por qué NO resuelve el problema (Brecha de AuditaIPS) |
| :--- | :--- | :--- |
| **HIS / ERP Clínicos** | Sahico, Medilink, Siigo Salud, SaludTools | Emiten FEV y RIPS JSON, pero no realizan pre-auditoría semántica clínica vs. tarifaria ni cruzan soportes contra la Res. 2284/2023 antes de radicar. |
| **Validadores MinSalud** | Validador RIPS / FEV SISPRO | Verifican sintaxis técnica JSON/XML, pero no validan tarifas contractuales SOAT/ISS por EPS, pertinencia clínica ni redactan defensas de glosas. |
| **Auditoría Enterprise / BPO** | Software privado de clínicas nivel IV | Cerradas, sin acceso público e inviables financieramente para IPS PyME; carecen de agentes RAG/MCP trazables. |
| **LLMs genéricos web** | ChatGPT, Gemini, Claude | Violan Ley 1581/2012 al recibir PHI sin pseudonimización y alucinan tarifas SOAT/ISS, códigos CUPS o días hábiles colombianos. |

### 3.2 Criticidad y Riesgo
1. **Riesgo financiero (Crítico):** cartera glosada retenida 60–180+ días y aceptación tácita irreversible al vencerse los 15 días hábiles.
2. **Riesgo legal y de privacidad (Crítico):** la historia clínica es dato sensible (Ley 1581/2012, Res. 1995/1999); toda fuga hacia LLMs externos expone a la IPS a sanciones de la SIC.
3. **Riesgo de alucinación IA (Crítico):** un cálculo erróneo de tarifa o plazo invalida la respuesta; por ello AuditaIPS prohíbe al LLM hacer aritmética o cómputo de fechas y los delega a servidores MCP.

### 3.3 Bounded Contexts, Lenguaje Ubicuo y Modelado Táctico

| Bounded Context | Agregado Raíz | Entidades y Value Objects | Invariante Principal del Dominio |
| :--- | :--- | :--- | :--- |
| **BC-1: Ingesta y Anonimización Clínica** | `PaqueteFacturacion` | Ent: `DocumentoSoporte`<br/>VO: `NumeroFEV`, `RipsPayloadValidado`, `MapaPseudonimizacion` | No puede emitirse `PaqueteAnonimizadoListo` con errores de esquema RIPS o PII residual detectado en doble pase. |
| **BC-2: Gestión Contractual y Normativa** | `AcuerdoVoluntades` | Ent: `ReglaTarifaria`, `DocumentoNormativo`<br/>VO: `VigenciaContractual`, `DineroCOP`, `CodigoCUPS`, `CodigoCIE10` | Prohibido el solapamiento de vigencias para la misma combinación (`nitEps`, `regimen`, `modalidadPago`). |
| **BC-3: Pre-Auditoría de Cuentas Médicas** | `AuditoriaPreRadicacion` | Ent: `HallazgoPreAuditoria`<br/>VO: `CodigoCausalGlosa`, `PuntajeRiesgoGlosa`, `CitaVerificada` | Todo hallazgo `CRITICO` obliga dictamen `BLOQUEADO_PRE_RADICACION`. Hallazgos sin `CitaVerificada` se descartan. |
| **BC-4: Gestión de Glosas y Términos Legales** | `ExpedienteGlosa` | Ent: `ItemGlosa`, `BorradorRespuesta`<br/>VO: `PlazoLegalGlosa`, `CodigoRespuestaGlosa` | Requiere firma `AUDITOR_MEDICO` (HITL) y exactitud contable `valorAceptado + valorObjetado == valorGlosado`. |

**Lenguaje Ubicuo clave:** FEV en Salud, RIPS JSON, Paquete de Facturación, Token de Pseudonimización, Acuerdo de Voluntades, Causal Oficial de Glosa (FA, TA, SO, AU, CO, PE, DE), Dictamen de Pre-Auditoría, Expediente de Glosa, Día Hábil Legal (CO) y Respuesta Técnica (RS01/RS02/RS03).

*(Detalle completo del Lenguaje Ubicuo, invariantes y diagramas en `docs/specs/ddd-domain-model.md` y `docs/specs/diagrams/`.)*

---

## 4. Especificación Formal de Requisitos (SDD y BDD)

### 4.1 Requisitos Funcionales (SDD — `sdd-functional-requirements.yaml`)

| ID | BC | Especificación Funcional | Escenarios BDD |
| :--- | :--- | :--- | :--- |
| **RF-01** | BC-1 | Ingesta de FEV XML + RIPS JSON + soportes PDF con validación estructural vía `mcp-rips-validator` (Res. 2275/2023). | `BC1-SC01`, `BC1-SC02` |
| **RF-02** | BC-1 | Pseudonimización obligatoria PII/PHI en doble pase (regex + NER) con bóveda AES-256-GCM antes de inferencia GenAI. | `BC1-SC03`, `BC1-SC04` |
| **RF-03** | BC-2 | Registro y versionado de Acuerdos de Voluntades (SOAT UVT / ISS / propio) impidiendo solapamiento de vigencias. | `BC2-SC01`, `BC2-SC02` |
| **RF-04** | BC-2 | Indexación versionada de Res. 2284/2023 y Manual de Glosas en motor RAG híbrido con metadatos de artículo/numeral. | `BC2-SC03` |
| **RF-05** | BC-3 | Pre-auditoría determinística de tarifas y cruce CUPS/CIE-10 (sexo/edad) vía `mcp-tariff-catalog` (causales TA, FA). | `BC3-SC01`, `BC3-SC02` |
| **RF-06** | BC-3 | Verificación agéntica vía RAG de soportes obligatorios Res. 2284/2023 y coherencia clínica en epicrisis anonimizada. | `BC3-SC03`, `BC3-SC04` |
| **RF-07** | BC-3 | Consolidación de dictamen (`APROBADO`/`OBSERVADO`/`BLOQUEADO_PRE_RADICACION`) y Guardrail anti-alucinación de citas. | `BC3-SC05`, `BC3-SC06` |
| **RF-08** | BC-4 | Creación de `ExpedienteGlosa` con cálculo exacto de 15 días hábiles colombianos (Ley Emiliani) vía `mcp-co-calendar` y alerta SLA (≤3 días). | `BC4-SC01`, `BC4-SC02` |
| **RF-09** | BC-4 | Generación agéntica de borrador de respuesta técnica (RS01/RS02/RS03) cumpliendo la invariante contable de montos. | `BC4-SC03`, `BC4-SC04` |
| **RF-10** | BC-4 | Aprobación obligatoria *Human-in-the-Loop* por `AUDITOR_MEDICO` y des-pseudonimización controlada solo en exportación final. | `BC4-SC05`, `BC4-SC06` |

### 4.2 Requisitos No Funcionales Cuantitativos (SDD — `sdd-nfr-requirements.yaml`)

| ID | Categoría | Métricas Cuantitativas Obligatorias | Verificación |
| :--- | :--- | :--- | :--- |
| **NFR-01** | Latencia Ingesta (BC-1) | `P95 ≤ 850 ms`, `P99 ≤ 1500 ms` (50 usuarios, paquetes ≤ 5 MB) | k6 + `NFR-SC01` |
| **NFR-02** | Latencia MCP | `P95 ≤ 120 ms`, `P99 ≤ 250 ms` (`mcp-tariff-catalog`, `mcp-co-calendar`) | OTel + `NFR-SC02` |
| **NFR-03** | Latencia Agente (BC-3) | `P95 ≤ 8000 ms`, `P99 ≤ 12000 ms` (extremo a extremo, ≤15 CUPS) | OTel + `NFR-SC03` |
| **NFR-04** | Throughput | `100 RPS` sostenidos (30 min), `250 RPS` pico, errores 5xx `≤ 0.5%` | Estrés + `NFR-SC04` |
| **NFR-05** | Disponibilidad | `≥ 99.5%` mensual (indisponibilidad máx. 216 min/mes) | Sintético + `NFR-SC05` |
| **NFR-06** | Tolerancia a Fallos | Circuit Breaker (50% fallo en 30 s), 3 reintentos, `RPO ≤ 5 min`, `RTO ≤ 15 min`, modo degradado MCP | Chaos + `NFR-SC06` |
| **NFR-07** | Privacidad Ley 1581 | Tasa de fuga PII/PHI = `0.0%` (500 historias sintéticas), AES-256-GCM / TLS 1.3 | Red-team + `NFR-SC07` |
| **NFR-08** | Fidelidad IA | `≥ 99.5%` citas verificadas; `100%` bloqueo de citas inexistentes | CI Eval + `NFR-SC08` |

### 4.3 Muestra de Escenarios Gherkin/BDD (27 escenarios totales en `docs/specs/features/`)

```gherkin
@RF-05 @BC3-SC01
Escenario: Detección de desviación tarifaria mediante cálculo determinístico MCP
  Dado un PaqueteAnonimizadoListo para la EPS "800130907-4" que factura el código CUPS "890201" por "95000" COP
  Y un AcuerdoVoluntades vigente cuya tarifa calculada vía MCP "mcp-tariff-catalog" para el CUPS "890201" es "78500" COP
  Cuando el Agente Pre-Auditor ejecuta la auditoría del paquete
  Entonces registra un HallazgoPreAuditoria con causal "TA01", severidad "CRITICA" y monto en riesgo de "16500" COP
  Y referencia la cláusula tarifaria del AcuerdoVoluntades vigente

@RF-08 @BC4-SC01
Escenario: Cálculo determinístico de 15 días hábiles excluyendo fines de semana y festivos colombianos
  Dado que una EPS notifica una glosa el lunes "2026-06-01" sobre la factura "FEV-10452"
  Y el calendario colombiano contempla los festivos Ley Emiliani del "2026-06-08" y "2026-06-15"
  Cuando se crea el ExpedienteGlosa en BC-4 invocando el servidor MCP "mcp-co-calendar"
  Entonces el PlazoLegalGlosa fija la fecha límite exacta en el miércoles "2026-06-24"
  Y registra "15" días hábiles totales conforme al Decreto 441 de 2022
```

Trazabilidad 100% (10 RF y 8 NFR) validada en `docs/specs/rtm.csv` y `docs/specs/rtm.md`.

---

## 5. Uso de Prompt Engineering y Modelos de Razonamiento
La bitácora completa de iteraciones reposa en `docs/specs/prompt-logbook.md`. A continuación se sintetizan las técnicas aplicadas y cómo cada refinamiento corrigió fallos concretos:

| Fase | Técnica Aplicada | Fallo / Ambigüedad en Iteración 1 | Refinamiento y Resultado Válido |
| :--- | :--- | :--- | :--- |
| **Dominio DDD** | Role Prompting con restricciones + Chain-of-Thought (CoT) | Citó Res. 3047/2008 derogada, mezcló PHI crudo con LLM y creó un contexto técnico "IA". | Restricción estricta a Res. 2284/2023, Res. 2275/2023 y Ley 1581; aislamiento de BC-1 y delegación a MCP. |
| **SDD y NFRs** | Few-Shot Prompting + Structured Output (YAML) | Fijó `P95 < 200 ms` global inviable para agentes LLM y omitió resiliencia ante caída de proveedor. | Separación en 3 niveles de latencia (API BC-1, MCP, Agente RAG) + NFR-06 (Circuit Breaker, RPO/RTO). |
| **Casos Borde BDD** | Extended Thinking + Adversarial Edge-Case Prompting | Solo generó *happy paths* y sumó 15 días calendario (`2026-06-16`) ignorando festivos de Colombia. | Cómputo verificado de 15 días hábiles con Ley Emiliani (`2026-06-24`) + invariantes negativas (HITL, descuadre, citas). |

---

## 6. Configuración de Skills/Tools e Informe de Correcciones
Se implementaron dos (2) Skills reutilizables en `skills/` para evolucionar el proyecto incrementalmente ante cambios normativos del MinSalud sin reescribir especificaciones desde cero:

1. **`ddd-to-bdd-impact-propagator`** (`skills/ddd-to-bdd-impact-propagator/SKILL.md`): recibe un cambio de regla de negocio o invariante en DDD, analiza su impacto en `ddd-domain-model.md`, los archivos YAML SDD y los `.feature`, y genera parches incrementales preservando escenarios existentes. **Corrección aplicada tras validación:** en una prueba simulada (causal de devolución `DE56`), la v0.1 sobrescribió `SO01` y olvidó actualizar el YAML; se añadieron reglas anti-regresión y compuerta obligatoria con `audit_rtm.py`.
2. **`rtm-consistency-auditor`** (`skills/rtm-consistency-auditor/SKILL.md` + `scripts/audit_rtm.py`): script determinístico en Python que valida trazabilidad bidireccional SDD ↔ BDD, unicidad de etiquetas y presencia de umbrales numéricos en NFRs, regenerando `rtm.csv`. **Correcciones reales detectadas:** identificó una etiqueta `@BC3-SC05` duplicada en el primer borrador, un NFR sin umbral numérico en Gherkin y un desfase de conteo manual en documentación (25 vs. 27 escenarios reales).

**Evidencia de ejecución determinística** (`audit_rtm.py --specs-dir docs/specs`):

```text
Requisitos Funcionales (RF): 10 | Requisitos No Funcionales: 8 | Escenarios Gherkin: 27 | Errores encontrados: 0 — 100% TRAZABILIDAD VERIFICADA
```

---

## 7. Hallazgos y Lecciones Aprendidas (Findings)

| ID | Defecto / Ambigüedad | Esperado | Observado (IA) | Lección Aprendida |
| :--- | :--- | :--- | :--- | :--- |
| **F-01** | Normativa obsoleta | Res. 2284/2023 y Res. 2275/2023 | Citó Res. 3047/2008 derogada | Anclar corpus normativo versionado en RAG y restringir fuentes en el prompt. |
| **F-02** | Latencia NFR monolítica | Umbrales por capa síncrona vs. agéntica | `P95 < 200 ms` para todo el sistema | Separar NFRs de API, MCP y LLM para que sean medibles y alcanzables. |
| **F-03** | Cálculo legal erróneo | 15 días hábiles CO (`2026-06-24`) | 15 días calendario (`2026-06-16`) | Nunca delegar aritmética financiera ni calendarios legales a modelos generativos; usar MCP. |
| **F-04** | Regresión en trazabilidad | Sincronía exacta YAML ↔ BDD ↔ RTM | Etiqueta duplicada y conteo manual desfasado (25 vs. 27) | Toda validación estructural debe ejecutarse con herramientas determinísticas (`audit_rtm.py`). |

### Componentes Difíciles de Definir y Justificación
1. **Equilibrio entre pseudonimización (BC-1) y utilidad clínica (BC-3):** eliminar nombres y cédulas sin perder variables clínicas esenciales (edad, sexo, antecedentes) para validar pertinencia CUPS/CIE-10 exigió diseñar un doble pase (regex determinístico + NER clínico) manteniendo metadatos demográficos no identificables en `RipsPayloadValidado`.
2. **Medición objetiva de alucinaciones en pertinencia médica (`NFR-08`):** a diferencia de las tarifas SOAT/ISS o los 15 días hábiles (100% verificables vía MCP), la pertinencia clínica tiene zonas grises interpretativas; por ello se combinó un *Guardrail* estricto de `CitaVerificada` (100% bloqueo sin fuente) con aprobación obligatoria *Human-in-the-Loop* (`RF-10`).
