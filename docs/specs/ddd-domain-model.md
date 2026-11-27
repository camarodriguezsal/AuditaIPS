# Delimitación del Problema y Análisis de Dominio (DDD) — AuditaIPS

## 1. Caracterización del Problema de Negocio en Colombia

En el Sistema General de Seguridad Social en Salud (SGSSS) de Colombia, las Instituciones Prestadoras de Servicios de Salud (IPS) facturan servicios a las Entidades Promotoras de Salud (EPS) y Entidades Responsables de Pago (ERP). Con la entrada en vigencia de la **Resolución 2284 de 2023** (soportes de cobro de la Factura Electrónica de Venta en Salud y Manual Único de Devoluciones, Glosas y Respuestas) y la **Resolución 2275 de 2023** (RIPS en formato JSON como soporte obligatorio), el margen de error formal, técnico y tarifario en la radicación de cuentas médicas se redujo drásticamente.

Las IPS pequeñas y medianas (consultorios especializados, clínicas regionales, centros diagnósticos y laboratorios) enfrentan un cuello de botella crítico:

- **Alta tasa de devoluciones y glosas evitables:** inconsistencias entre notas de historia clínica/epicrisis, códigos **CUPS** (procedimientos), diagnósticos **CIE-10**, autorizaciones de la EPS y tarifas pactadas (Manual **SOAT** en UVT según Decreto 2644 de 2022, Manual **ISS 2001/2004** o acuerdos propios).
- **Asimetría operativa frente a las EPS:** las EPS operan auditorías masivas automatizadas y tercerizadas, mientras que una IPS pequeña/mediana suele depender de 1 o 2 auxiliares de facturación revisando PDFs y hojas de cálculo manualmente.
- **Pérdida definitiva de cartera por vencimiento de términos:** conforme al **artículo 57 de la Ley 1438 de 2011** y el **Decreto 441 de 2022**, la IPS dispone de **15 días hábiles** exactos para responder a una glosa formulada por la EPS; si no responde con sustento normativo y soportes dentro del plazo, la glosa queda en firme (aceptación tácita) y el dinero se pierde.

### 1.1 Demostración de Inexistencia de Solución Pública o Comercial Equivalente

| Categoría de solución existente en Colombia | Ejemplos | Qué resuelven | Brecha que demuestra la originalidad de **AuditaIPS** |
| :--- | :--- | :--- | :--- |
| **HIS / ERP de facturación clínica** | Sahico, Siigo Salud, Medilink, Hosvital, SaludTools | Generación de FEV, historia clínica básica y exportación de RIPS JSON. | **No** realizan pre-auditoría semántica clínica vs. tarifaria ni cruzan soportes PDF contra el Manual Único de Glosas de la Res. 2284/2023 antes de radicar. |
| **Validadores oficiales del MinSalud** | Validador RIPS / FEV MinSalud (SISPRO) | Validación sintáctica de esquema JSON/XML y catálogos básicos. | Solo validan formato técnico; **no** detectan inconsistencias de pertinencia clínica, tarifas contractuales por EPS ni redactan respuestas técnicas a glosas. |
| **Plataformas de auditoría hospitalaria Enterprise** | Soluciones a medida / BPO de auditoría médica para clínicas nivel IV | Auditoría concurrente con equipos humanos y reglas legacy costosas. | Son cerradas, no públicas y financieramente inaccesibles para IPS pequeñas/medianas; carecen de agentes RAG/MCP trazables adaptados a contratos específicos. |
| **LLMs genéricos de propósito general** | ChatGPT, Claude, Gemini web | Redacción de texto libre. | Violan **Ley 1581 de 2012** al exponer PHI/PII sin pseudonimización, alucinan tarifas SOAT/ISS o códigos CUPS/CIE-10 y no ejecutan validación determinística de días hábiles ni esquemas RIPS. |

### 1.2 Justificación de Criticidad y Riesgo

1. **Riesgo Financiero y de Continuidad Operativa (Crítico):** la cartera glosada o devuelta retrasa el flujo de caja de las IPS entre 60 y 180+ días, poniendo en riesgo el pago de nómina asistencial, insumos y continuidad de servicios de salud.
2. **Riesgo Regulatorio y Legal (Alto):** el incumplimiento de plazos del Decreto 441 de 2022 (15 días hábiles para respuesta) genera aceptación tácita irreversible de glosas.
3. **Riesgo de Privacidad y Datos Sensibles (Crítico):** la historia clínica es un dato sensible protegido por la **Ley 1581 de 2012** y la **Resolución 1995 de 1999**. Enviar datos identificables de pacientes a un LLM externo constituye una infracción sancionable por la Superintendencia de Industria y Comercio (SIC).
4. **Riesgo de Alucinación en IA (Crítico):** una tarifa mal calculada, un código CUPS inexistente o un plazo legal mal contado invalidan la radicación o la defensa de la glosa. Por ello, **AuditaIPS** separa estrictamente el razonamiento semántico (LLM + RAG) de los cálculos y validaciones determinísticas (herramientas **MCP**).

---

## 2. Delimitación de Bounded Contexts (DDD Estratégico)

AuditaIPS se organiza en **cuatro (4) Bounded Contexts** con responsabilidades cohesivas y comunicación mediante eventos de dominio y contratos explícitos:

1. **BC-1: Ingesta y Anonimización Clínica (`Clinical Ingestion & Privacy`)** — *Supporting Subdomain*
   - **Responsabilidad:** recibir paquetes de facturación (FEV XML, RIPS JSON y soportes clínicos en PDF/imagen), validar integridad estructural vía MCP y ejecutar pseudonimización reversible controlada (bóveda local aislada) de todo dato PII/PHI antes de emitir eventos hacia otros contextos.
2. **BC-2: Gestión Contractual y Normativa (`Tariff & Normative Governance`)** — *Supporting Subdomain*
   - **Responsabilidad:** versionar y gobernar los Acuerdos de Voluntades entre la IPS y cada EPS (manual tarifario SOAT en UVT, ISS 2001/2004, porcentajes de incremento/descuento, paquetes integrales), sincronizar catálogos oficiales CUPS/CIE-10 y mantener el índice RAG normativo (Res. 2284/2023, Manual Único de Glosas, circulares).
3. **BC-3: Pre-Auditoría de Cuentas Médicas (`Pre-Billing Audit`)** — *Core Domain*
   - **Responsabilidad:** orquestar el **Agente Pre-Auditor** que analiza el paquete pseudonimizado cruzando RIPS, factura, notas clínicas y acuerdo contractual vigente. Clasifica hallazgos según las causales oficiales de devolución/glosa (Facturación `FA`, Tarifas `TA`, Soportes `SO`, Autorización `AU`, Cobertura `CO`, Pertinencia `PE`), estima un puntaje de riesgo y emite un dictamen (`APROBADO`, `OBSERVADO`, `BLOQUEADO_PRE_RADICACION`).
4. **BC-4: Gestión de Glosas y Términos Legales (`Glosa Defense & SLA`)** — *Core Domain*
   - **Responsabilidad:** registrar glosas radicadas por EPS, calcular con precisión el vencimiento de los **15 días hábiles** (excluyendo sábados, domingos y festivos colombianos Ley Emiliani vía MCP), orquestar el **Agente de Respuesta a Glosas** para generar borradores técnicos con cita normativa exacta y gestionar el flujo de aprobación humana (*Human-in-the-Loop*) antes del envío formal.

### Relación entre Contextos (Context Map)
- `BC-1` → `BC-3`: **Published Language / Event-Driven** (`PaqueteAnonimizadoListo`). `BC-3` nunca consume PII crudo.
- `BC-2` → `BC-3` y `BC-4`: **Customer–Supplier** (con **Anti-Corruption Layer** en `BC-3` y `BC-4` para aislar cambios en manuales tarifarios o actualizaciones de resoluciones MinSalud).
- `BC-3` → `BC-4`: **Published Language** (`DictamenPreAuditoriaEmitido`) para reutilizar evidencia histórica cuando una factura previamente aprobada recibe glosa posterior.

*(Ver diagrama fuente en `docs/specs/diagrams/context-map.mmd`.)*

---

## 3. Lenguaje Ubicuo (Ubiquitous Language)

| Término del Dominio | Definición Precisa en AuditaIPS | Contexto |
| :--- | :--- | :--- |
| **FEV en Salud** | Factura Electrónica de Venta con campos sectoriales de salud (Res. 2284/2023) emitida por la IPS a una EPS/ERP. | BC-1, BC-3 |
| **RIPS JSON** | Registro Individual de Prestación de Servicios de Salud en formato JSON obligatorio (Res. 2275/2023) asociado a una FEV. | BC-1, BC-3 |
| **Paquete de Facturación** | Unidad atómica de radicación compuesta por una FEV, su RIPS JSON validado y el conjunto de soportes clínicos exigidos según el tipo de atención. | BC-1, BC-3 |
| **Token de Pseudonimización** | Identificador opaco generado localmente en BC-1 que reemplaza nombres, cédulas, teléfonos e historias clínicas antes del procesamiento GenAI. | BC-1 |
| **Acuerdo de Voluntades** | Contrato vigente entre la IPS y una EPS/ERP que fija el manual tarifario base (SOAT/ISS/propio), porcentajes de ajuste, vigencias y reglas de autorización. | BC-2 |
| **Código CUPS / CIE-10** | Clasificación Única de Procedimientos en Salud (CUPS) y Clasificación Internacional de Enfermedades (CIE-10) vigentes en Colombia. | BC-2, BC-3 |
| **Causal Oficial de Glosa** | Código estandarizado del Manual Único de Devoluciones, Glosas y Respuestas (Res. 2284/2023): `FA`, `TA`, `SO`, `AU`, `CO`, `PE`, `DE` (Devolución). | BC-3, BC-4 |
| **Hallazgo de Pre-Auditoría** | Inconsistencia detectada antes de radicar una factura, acompañada de severidad, impacto económico estimado (COP), evidencia citada y acción correctiva. | BC-3 |
| **Dictamen de Pre-Auditoría** | Resolución estructurada del paquete (`APROBADO`, `OBSERVADO` o `BLOQUEADO_PRE_RADICACION`) con nivel de riesgo calculado (0–100). | BC-3 |
| **Expediente de Glosa** | Caso formal abierto cuando una EPS notifica una o más glosas sobre una factura radicada, gobernado por el plazo legal de 15 días hábiles. | BC-4 |
| **Día Hábil Legal (CO)** | Día laborable en Colombia (lunes a viernes, excluyendo festivos nacionales y traslados de Ley Emiliani) usado para cómputo estricto de términos. | BC-4 |
| **Respuesta Técnica de Glosa** | Documento estructurado (aceptación total, aceptación parcial o levantamiento/objeción) respaldado con cita normativa, tarifa determinística y aprobación de auditor humano. | BC-4 |

---

## 4. Modelado Táctico: Agregados, Entidades y Objetos de Valor

### 4.1 BC-1: Ingesta y Anonimización Clínica
- **Agregado Raíz:** `PaqueteFacturacion` (`paqueteId: UUID`)
  - **Invariante:** Ningún paquete puede pasar al estado `LISTO_PARA_AUDITORIA` si tiene errores de esquema RIPS JSON o si persiste algún patrón PII/PHI sin tokenizar (verificado por doble pase: regex determinístico + detector NER).
- **Entidades:**
  - `DocumentoSoporte` (`documentoId`, `tipoSoporte` [EPICRISIS, AUTORIZACION, RESULTADO_DX, FORMULA], `hashSha256`, `estadoAnonimizacion`).
- **Objetos de Valor (Value Objects):**
  - `NumeroFEV` (prefijo + consecutivo + CUFE de 96 caracteres hexadecimales).
  - `RipsPayloadValidado` (versión de esquema, resumen de usuarios/consultas/procedimientos, checksum).
  - `MapaPseudonimizacion` (encapsulado en bóveda cifrada AES-256-GCM; nunca serializado hacia agentes GenAI).

### 4.2 BC-2: Gestión Contractual y Normativa
- **Agregado Raíz:** `AcuerdoVoluntades` (`acuerdoId: UUID`)
  - **Invariante:** No pueden coexistir dos acuerdos activos simultáneos para la misma combinación `(nitEps, regimen, modalidadPago)` con vigencias solapadas.
- **Entidades:**
  - `ReglaTarifaria` (`reglaId`, `codigoCups`, `manualBase` [SOAT_UVT, ISS_2001, PROPIO], `porcentajeAjuste`, `valorPactadoCop`).
  - `DocumentoNormativo` (`normaId`, `codigoNorma`, `fechaVigencia`, `estadoIndexacionRag`).
- **Objetos de Valor (Value Objects):**
  - `VigenciaContractual` (`fechaInicio`, `fechaFin`; invariante `fechaInicio < fechaFin`).
  - `DineroCOP` (`montoDecimal`, `moneda = "COP"`; invariante `monto >= 0`, aritmética exacta sin punto flotante).
  - `CodigoCUPS` (6 dígitos válidos según catálogo vigente) y `CodigoCIE10` (formato `[A-Z][0-9]{2}[0-9X]?`).

### 4.3 BC-3: Pre-Auditoría de Cuentas Médicas
- **Agregado Raíz:** `AuditoriaPreRadicacion` (`auditoriaId: UUID`)
  - **Invariante:** Un dictamen `BLOQUEADO_PRE_RADICACION` es obligatorio si existe al menos un hallazgo con severidad `CRITICA` (p. ej. falta de soporte obligatorio Res. 2284, desviación tarifaria > 0 COP sin justificación contractual, o incompatibilidad sexo/edad vs. CUPS/CIE-10). Todo hallazgo generado por IA debe referenciar al menos una fuente normativa o contractual verificada; de lo contrario, se marca `SIN_SUSTENTO` y se descarta/escala.
- **Entidades:**
  - `HallazgoPreAuditoria` (`hallazgoId`, `causalGlosa`, `severidad`, `montoEnRiesgo: DineroCOP`, `citaNormativa`, `estadoResolucion`).
- **Objetos de Valor (Value Objects):**
  - `CodigoCausalGlosa` (código estandarizado Res. 2284/2023, ej. `TA01`, `SO03`, `FA02`, `PE01`, `DE56`).
  - `PuntajeRiesgoGlosa` (entero `0..100`, nivel `BAJO | MEDIO | ALTO | CRITICO`).
  - `CitaVerificada` (`documentoId`, `articuloOClausula`, `fragmentoExacto`, `scoreRecuperacion`).

### 4.4 BC-4: Gestión de Glosas y Términos Legales
- **Agregado Raíz:** `ExpedienteGlosa` (`expedienteId: UUID`)
  - **Invariante:** Toda respuesta de glosa debe pasar por aprobación explícita de un auditor humano (`aprobadoPorUsuarioId`, `firmaTimestamp`) antes de cambiar a estado `ENVIADA_A_EPS`. Si `diasHabilesRestantes <= 3`, el expediente escala automáticamente a prioridad `CRITICA_SLA`. Nunca se permite emitir una respuesta con `valorAceptado + valorObjetado != valorGlosado`.
- **Entidades:**
  - `ItemGlosa` (`itemId`, `codigoCausal`, `valorGlosado: DineroCOP`, `valorAceptado: DineroCOP`, `valorObjetado: DineroCOP`, `sustentacionTecnica`).
  - `BorradorRespuesta` (`borradorId`, `version`, `generadoPorAgente`, `estadoRevision` [PENDIENTE, APROBADO, RECHAZADO]).
- **Objetos de Valor (Value Objects):**
  - `PlazoLegalGlosa` (`fechaNotificacion`, `fechaLimiteRespuesta`, `diasHabilesTotales = 15`, `diasHabilesRestantes`).
  - `CodigoRespuestaGlosa` (códigos oficiales de respuesta Res. 2284/2023: `RS01` aceptada, `RS02` parcialmente aceptada, `RS03` no aceptada/objetada).
