# Matriz de Trazabilidad de Requisitos (RTM) — AuditaIPS

> **Generada y auditada mediante la Skill `rtm-consistency-auditor`.**  
> Cobertura actual: **10/10 Requisitos Funcionales (100%)** y **8/8 Requisitos No Funcionales Cuantitativos (100%)**, trazados contra **27 escenarios Gherkin** y **4 Bounded Contexts DDD**.

| ID | Tipo | Bounded Context | Agregado DDD | Prioridad | Escenarios BDD | Archivo `.feature` | Componente IA / MCP | Estado |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **RF-01** | Funcional | BC-1 | `PaqueteFacturacion` | CRITICA | `BC1-SC01`, `BC1-SC02` | `bc1-ingesta-anonimizacion.feature` | `mcp-rips-validator` | VERIFICADO |
| **RF-02** | Funcional | BC-1 | `PaqueteFacturacion` | CRITICA | `BC1-SC03`, `BC1-SC04` | `bc1-ingesta-anonimizacion.feature` | Pipeline PII/PHI + Bóveda AES-256-GCM | VERIFICADO |
| **RF-03** | Funcional | BC-2 | `AcuerdoVoluntades` | ALTA | `BC2-SC01`, `BC2-SC02` | `bc2-gestion-contractual.feature` | `mcp-tariff-catalog` | VERIFICADO |
| **RF-04** | Funcional | BC-2 | `AcuerdoVoluntades` | ALTA | `BC2-SC03` | `bc2-gestion-contractual.feature` | Motor RAG Híbrido (Vector + BM25) | VERIFICADO |
| **RF-05** | Funcional | BC-3 | `AuditoriaPreRadicacion` | CRITICA | `BC3-SC01`, `BC3-SC02` | `bc3-preauditoria-cuentas.feature` | Agente Pre-Auditor + `mcp-tariff-catalog` | VERIFICADO |
| **RF-06** | Funcional | BC-3 | `AuditoriaPreRadicacion` | CRITICA | `BC3-SC03`, `BC3-SC04` | `bc3-preauditoria-cuentas.feature` | Agente Pre-Auditor + RAG Res. 2284 | VERIFICADO |
| **RF-07** | Funcional | BC-3 | `AuditoriaPreRadicacion` | CRITICA | `BC3-SC05`, `BC3-SC06` | `bc3-preauditoria-cuentas.feature` | Guardrail Anti-Alucinación | VERIFICADO |
| **RF-08** | Funcional | BC-4 | `ExpedienteGlosa` | CRITICA | `BC4-SC01`, `BC4-SC02` | `bc4-gestion-glosas-sla.feature` | `mcp-co-calendar` | VERIFICADO |
| **RF-09** | Funcional | BC-4 | `ExpedienteGlosa` | ALTA | `BC4-SC03`, `BC4-SC04` | `bc4-gestion-glosas-sla.feature` | Agente Defensa + RAG + `mcp-tariff-catalog` | VERIFICADO |
| **RF-10** | Funcional | BC-4 | `ExpedienteGlosa` | CRITICA | `BC4-SC05`, `BC4-SC06` | `bc4-gestion-glosas-sla.feature` | Flujo HITL + Des-pseudonimización BC-1 | VERIFICADO |
| **NFR-01** | No Funcional | BC-1 | `PaqueteFacturacion` | CRITICA | `NFR-SC01` | `nfr-calidad-sistema.feature` | API Ingesta (`P95<=850ms`, `P99<=1500ms`) | VERIFICADO |
| **NFR-02** | No Funcional | BC-2, BC-3, BC-4 | `AcuerdoVoluntades` / `ExpedienteGlosa` | ALTA | `NFR-SC02` | `nfr-calidad-sistema.feature` | MCP Tools (`P95<=120ms`, `P99<=250ms`) | VERIFICADO |
| **NFR-03** | No Funcional | BC-3 | `AuditoriaPreRadicacion` | ALTA | `NFR-SC03` | `nfr-calidad-sistema.feature` | Agente Pre-Auditor (`P95<=8000ms`, `P99<=12000ms`) | VERIFICADO |
| **NFR-04** | No Funcional | Todos | Sistema Completo | ALTA | `NFR-SC04` | `nfr-calidad-sistema.feature` | Throughput (`100 RPS` / `250 RPS` pico) | VERIFICADO |
| **NFR-05** | No Funcional | Todos | Sistema Completo | ALTA | `NFR-SC05` | `nfr-calidad-sistema.feature` | Disponibilidad (`>=99.5%` mensual) | VERIFICADO |
| **NFR-06** | No Funcional | BC-3, BC-4 | `AuditoriaPreRadicacion` / `ExpedienteGlosa` | CRITICA | `NFR-SC06` | `nfr-calidad-sistema.feature` | Circuit Breaker + `RPO<=5m` / `RTO<=15m` | VERIFICADO |
| **NFR-07** | No Funcional | BC-1 | `PaqueteFacturacion` | CRITICA | `NFR-SC07` | `nfr-calidad-sistema.feature` | Privacidad Ley 1581 (`0.0%` fuga PII) | VERIFICADO |
| **NFR-08** | No Funcional | BC-3, BC-4 | `AuditoriaPreRadicacion` / `ExpedienteGlosa` | CRITICA | `NFR-SC08` | `nfr-calidad-sistema.feature` | Guardrail (`>=99.5%` citas, `100%` bloqueo) | VERIFICADO |
