# Informe Técnico — Entregable 1: AuditaIPS
**Universidad Nacional de Colombia — Fundamentos de Ingeniería de Software asistida por IA (2026-II)**  
**Unidades 1 y 2 — Base Analítica, DDD, SDD, BDD, Prompt Engineering y Skills**

---

## 1. Equipo
- **Identificador del grupo:** `Grupo XX` *(reemplazar por el número de grupo asignado)*
- **Integrantes:**
  - `[Nombre Completo Integrante 1]` — `integrante1@unal.edu.co`
  - `[Nombre Completo Integrante 2]` — `integrante2@unal.edu.co`
  - `[Nombre Completo Integrante 3]` — `integrante3@unal.edu.co`

---

## 2. Sistema de Software / Problema de Negocio
- **Nombre de la solución:** **AuditaIPS** — Plataforma Agéntica de Pre-Auditoría de Cuentas Médicas y Defensa de Glosas para IPS en Colombia.
- **Descripción breve del dominio:** AuditaIPS resuelve la alta tasa de devoluciones, glosas y pérdida de cartera por vencimiento de términos que enfrentan las Instituciones Prestadoras de Servicios de Salud (IPS) pequeñas y medianas en Colombia frente a las EPS/ERP, bajo la **Resolución 2284 de 2023**, la **Resolución 2275 de 2023** (RIPS JSON), la **Ley 1438 de 2011 (art. 57) / Decreto 441 de 2022** y la **Ley 1581 de 2012**.
- **Arquitectura propuesta:** Arquitectura modular orientada a eventos por *Bounded Context* con separación estricta entre:
  - **Zona de Privacidad Local (BC-1):** validación RIPS y pseudonimización PII/PHI (AES-256-GCM) previa a cualquier inferencia GenAI.
  - **Motor RAG Híbrido (BC-2):** búsqueda vectorial + BM25 + *reranking* sobre Res. 2284/2023, Manual Único de Glosas y Acuerdos de Voluntades.
  - **Server-Side Agents (BC-3 y BC-4):** *Agente Pre-Auditor* y *Agente Defensa de Glosas* gobernados por un *Guardrail* anti-alucinación y flujo *Human-in-the-Loop (HITL)*.
  - **Servidores MCP Determinísticos:** `mcp-rips-validator` (esquema RIPS JSON), `mcp-tariff-catalog` (CUPS/CIE-10 y cálculo aritmético decimal SOAT UVT/ISS) y `mcp-co-calendar` (cómputo exacto de 15 días hábiles colombianos con Ley Emiliani).
- **Repositorio Git (tag/release `v0.1.0`):** `[URL oficial del repositorio Git en el tag/release v0.1.0]` *(actualizar antes de compilar el PDF final)*.

---

## 3. Delimitación del Problema y Análisis de Dominio (DDD)

### 3.1 Justificación Contextual en Colombia e Inexistencia de Solución Equivalente
Las IPS pequeñas y medianas en Colombia enfrentan auditorías automatizadas masivas de las EPS sin contar con equipos amplios de auditoría médica. Las herramientas disponibles en el mercado no cubren el problema:
- **HIS / ERP de facturación** (Sahico, Medilink, Siigo Salud, SaludTools): generan FEV y RIPS JSON, pero **no** realizan pre-auditoría semántica clínica-tarifaria ni redactan defensas normativas a glosas.
- **Validadores oficiales SISPRO / MinSalud:** validan sintaxis JSON/XML, pero no cruzan pertinencia clínica, contratos SOAT/ISS por EPS ni soportes de la Res. 2284/2023.
- **Auditoría hospitalaria Enterprise / BPO:** cerrada, manual/legacy y financieramente inaccesible para IPS PyME.
- **LLMs genéricos:** incumplen la Ley 1581/2012 al exponer historias clínicas sin pseudonimizar y alucinan tarifas SOAT/ISS, códigos CUPS o plazos legales.

### 3.2 Justificación de Criticidad y Riesgo
1. **Financiero (Crítico):** cartera retenida 60–180+ días y aceptación tácita irreversible si se vence el plazo de 15 días hábiles.
2. **Privacidad (Crítico):** datos sensibles de historia clínica protegidos por Ley 1581/2012 y Res. 1995/1999.
3. **Confiabilidad IA (Crítico):** exige cero cálculos financieros/legales por el LLM (delegados a MCP) y trazabilidad obligatoria de citas normativas.

### 3.3 Bounded Contexts, Lenguaje Ubicuo y Modelado Táctico
- **BC-1: Ingesta y Anonimización Clínica** (*Supporting*) — Agregado Raíz: `PaqueteFacturacion`; Entidad: `DocumentoSoporte`; VOs: `NumeroFEV`, `RipsPayloadValidado`, `MapaPseudonimizacion`.
- **BC-2: Gestión Contractual y Normativa** (*Supporting*) — Agregado Raíz: `AcuerdoVoluntades`; Entidades: `ReglaTarifaria`, `DocumentoNormativo`; VOs: `VigenciaContractual`, `DineroCOP`, `CodigoCUPS`, `CodigoCIE10`.
- **BC-3: Pre-Auditoría de Cuentas Médicas** (*Core*) — Agregado Raíz: `AuditoriaPreRadicacion`; Entidad: `HallazgoPreAuditoria`; VOs: `CodigoCausalGlosa`, `PuntajeRiesgoGlosa`, `CitaVerificada`.
- **BC-4: Gestión de Glosas y Términos Legales** (*Core*) — Agregado Raíz: `ExpedienteGlosa`; Entidades: `ItemGlosa`, `BorradorRespuesta`; VOs: `PlazoLegalGlosa`, `CodigoRespuestaGlosa`.

*(Ver detalle completo del Lenguaje Ubicuo, invariantes y diagramas Mermaid en `docs/specs/ddd-domain-model.md` y `docs/specs/diagrams/`.)*

---

## 4. Especificación Formal de Requisitos (SDD y BDD)

### 4.1 Requisitos Funcionales (RF-01 a RF-10)
- **RF-01 (BC-1):** Ingesta y validación estructural de FEV + RIPS JSON vía `mcp-rips-validator`.
- **RF-02 (BC-1):** Pseudonimización obligatoria PII/PHI en doble pase (regex + NER) y bóveda AES-256-GCM.
- **RF-03 (BC-2):** Gestión versionada de Acuerdos de Voluntades sin solapamiento de vigencias.
- **RF-04 (BC-2):** Indexación versionada de la Res. 2284/2023 y Manual Único de Glosas en motor RAG híbrido.
- **RF-05 (BC-3):** Pre-auditoría determinística de tarifas SOAT/ISS y cruce CUPS/CIE-10 vía `mcp-tariff-catalog`.
- **RF-06 (BC-3):** Verificación agéntica de soportes obligatorios (Res. 2284) y coherencia clínica sobre epicrisis anonimizada.
- **RF-07 (BC-3):** Emisión de dictamen (`APROBADO`, `OBSERVADO`, `BLOQUEADO_PRE_RADICACION`) con Guardrail anti-alucinación.
- **RF-08 (BC-4):** Radicación de ExpedienteGlosa y cálculo determinístico de 15 días hábiles colombianos vía `mcp-co-calendar`.
- **RF-09 (BC-4):** Generación agéntica de borrador de respuesta técnica (`RS01`/`RS02`/`RS03`) cumpliendo `valorAceptado + valorObjetado == valorGlosado`.
- **RF-10 (BC-4):** Aprobación *Human-in-the-Loop* por `AUDITOR_MEDICO` y des-pseudonimización controlada final.

### 4.2 Requisitos No Funcionales Cuantitativos (NFR-01 a NFR-08)
| ID | Categoría | Métrica Cuantitativa |
| :--- | :--- | :--- |
| **NFR-01** | Latencia API Ingesta (BC-1) | `P95 <= 850 ms`, `P99 <= 1500 ms` (50 usuarios concurrentes, paquetes <= 5 MB) |
| **NFR-02** | Latencia MCP Determinístico | `P95 <= 120 ms`, `P99 <= 250 ms` (`mcp-tariff-catalog`, `mcp-co-calendar`) |
| **NFR-03** | Latencia Pipeline Agéntico (BC-3) | `P95 <= 8000 ms`, `P99 <= 12000 ms` (hasta 15 ítems CUPS) |
| **NFR-04** | Throughput | `100 RPS` sostenidos (30 min), `250 RPS` pico, tasa de error `<= 0.5%` |
| **NFR-05** | Disponibilidad | `>= 99.5%` mensual (`<= 216 min/mes` de indisponibilidad máxima) |
| **NFR-06** | Tolerancia a Fallos | Circuit Breaker (`50%` fallo en `30 s`), `3` reintentos, `RPO <= 5 min`, `RTO <= 15 min`, modo degradado MCP |
| **NFR-07** | Privacidad (Ley 1581) | `0.0%` fuga de PII/PHI en 500 historias sintéticas; AES-256-GCM / TLS 1.3 |
| **NFR-08** | Fidelidad IA / Guardrail | `>= 99.5%` citas verificadas; `100%` bloqueo de afirmaciones sin sustento |

### 4.3 Escenarios BDD (Gherkin)
Se especificaron **27 escenarios Gherkin** verificables (`Given-When-Then`) en `docs/specs/features/`, cubriendo el 100% de los 10 RF y 8 NFR (trazabilidad validada en `docs/specs/rtm.csv` y `docs/specs/rtm.md`).

---

## 5. Uso de Prompt Engineering y Modelos de Razonamiento
1. **Role Prompting + Justificación (*Why*) + XML + Chain-of-Thought (DDD):** Corrigió alucinación normativa inicial (Res. 3047/2008 derogada → Res. 2284/2023 y Res. 2275/2023) y eliminó el anti-patrón de crear un *Bounded Context* técnico llamado `"IA"`.
2. **Few-Shot + Structured Output YAML + Context Hygiene (SDD/NFR):** Aplicando sesiones limpias con *compaction* (resumen destilado entre fases para evitar *context rot*), corrigió metas irrealistas (`P95 < 200 ms` global para agentes LLM), separando latencias por capa (API BC-1, MCP determinístico y pipeline agéntico) e incorporando tolerancia a fallos.
3. **Extended Thinking + Self-Consistency + Adversarial Edge-Case Prompting (BDD):** Corrigió el error de contar días calendario en lugar de días hábiles colombianos (verificando lunes `2026-06-01` + 15 días hábiles con festivos Ley Emiliani del `2026-06-08` y `2026-06-15` = miércoles `2026-06-24`) e incorporó escenarios negativos de descuadre contable, bloqueo HITL y citas alucinadas.

*(Bitácora completa en `docs/specs/prompt-logbook.md` y gobernanza SDD en `AGENTS.md`, `docs/ROADMAP.md`, `docs/adr/` y `docs/constitution.md`.)*

---

## 6. Configuración de Skills/Tools e Informe de Correcciones
Se diseñaron y validaron **2 Skills reutilizables** en `skills/`:
1. **`ddd-to-bdd-impact-propagator` (`SKILL.md`):** propaga cambios normativos o de dominio DDD hacia SDD y `.feature` sin reescribir ni romper escenarios previos. En pruebas simuladas (causal `DE56`), se corrigió la tendencia del asistente a sobrescribir causales existentes (`SO01`) y omitir la actualización de YAML.
2. **`rtm-consistency-auditor` (`SKILL.md` + `scripts/audit_rtm.py`):** auditor determinístico en Python que verifica trazabilidad bidireccional SDD ↔ BDD, unicidad de etiquetas y presencia de métricas numéricas en NFRs. En las pruebas iniciales detectó una etiqueta `@BC3-SC05` duplicada, un NFR sin umbral numérico en Gherkin y un desfase en el conteo manual de escenarios (25 vs. 27 reales), todos corregidos hasta alcanzar **0 errores**.

---

## 7. Hallazgos y Lecciones Aprendidas (Findings)

| # | Defecto / Hallazgo | Esperado | Observado en primera iteración IA | Corrección / Lección Aprendida |
| :--- | :--- | :--- | :--- | :--- |
| **F-01** | Norma desactualizada en DDD | Res. 2284/2023 y Res. 2275/2023 | Citó Res. 3047/2008 derogada | Anclar normativa vigente explícita en prompts y en índice RAG versionado (BC-2). |
| **F-02** | Latencia NFR inviable | Metas diferenciadas por capa | `P95 < 200 ms` aplicado a LLM | Separar NFR-01 (API), NFR-02 (MCP) y NFR-03 (Agente RAG). |
| **F-03** | Error de calendario legal CO | 15 días hábiles con Ley Emiliani (`2026-06-24`) | Sumó 15 días calendario (`2026-06-16`) | Delegar todo cómputo de fechas legales y tarifas a servidores MCP determinísticos. |
| **F-04** | Desfase de trazabilidad | 100% sincronía YAML ↔ Gherkin ↔ RTM | Etiqueta duplicada y conteo manual erróneo (25 vs 27) | Automatizar compuerta determinística (`audit_rtm.py`) en lugar de auditar manualmente con LLM. |

### Componentes Más Difíciles de Definir y Justificación
1. **Frontera entre privacidad (BC-1) y razonamiento clínico (BC-3):** pseudonimizar sin destruir contexto clínico esencial (edad, sexo, antecedentes relevantes para pertinencia CUPS/CIE-10) requirió definir un doble pase (regex + NER) y conservar atributos demográficos no identificables en el `RipsPayloadValidado`.
2. **Criterio objetivo de alucinación en pertinencia clínica (`NFR-08`):** mientras tarifas y días hábiles son 100% verificables vía MCP, la coherencia clínica tiene matices interpretativos; por eso se estableció el *Guardrail* de `CitaVerificada` obligatoria y el flujo *Human-in-the-Loop* (`RF-10`) para decisiones legales frente a EPS.
