# Diseño Detallado del Sistema — AuditaIPS (Entrega 2)

> Este documento materializa las decisiones de `ADR-001` a `ADR-005` y los requisitos de `docs/specs/sdd-functional-requirements.yaml` (`RF-01`..`RF-10`) y `docs/specs/sdd-nfr-requirements.yaml` (`NFR-01`..`NFR-08`) en contratos verificables de base de datos, API REST, herramientas MCP, eventos de dominio y flujos de secuencia.

---

## 1. Matriz Comparativa: Decisiones Arquitectónicas vs. Metas de Rendimiento (E1)

| NFR (Entrega 1) | Meta Cuantitativa | Decisiones que lo Habilitan | Justificación Técnica y Mecanismo de Cumplimiento |
| :--- | :--- | :--- | :--- |
| **NFR-01** Latencia Ingesta | `P95 <= 850 ms`, `P99 <= 1500 ms` (`<= 5 MB`) | `ADR-001`, `ADR-003`, `ADR-005` | Validación RIPS y doble pase regex+NER en memoria local sin llamadas externas de red; persistencia ACID en PostgreSQL local en una sola transacción. |
| **NFR-02** Latencia MCP | `P95 <= 120 ms`, `P99 <= 250 ms` | `ADR-001`, `ADR-005` | Herramientas determinísticas (`mcp-rips-validator`, `mcp-tariff-catalog`, `mcp-co-calendar`) ejecutadas localmente en Python (`Decimal` y calendario Ley Emiliani en memoria) sobre JSON-RPC `stdio`. |
| **NFR-03** Pipeline Agéntico | `P95 <= 8000 ms`, `P99 <= 12000 ms` | `ADR-003`, `ADR-004` | Índice HNSW coseno en `pgvector` (< 25 ms), salida estructurada con modelo rápido (`gemini-2.5-flash`) y cortocircuito determinista si no requiere inferencia LLM. |
| **NFR-04** Throughput | `100 RPS` sostenidos, `250 RPS` pico, error `<= 0.5%` | `ADR-002`, `ADR-003`, `ADR-005` | API asíncrona FastAPI + Uvicorn desacoplada vía `EventBusPort` (encolamiento rápido en ingesta y procesamiento desacoplado de pre-auditoría). |
| **NFR-05** Disponibilidad | `99.5%` mensual (`<= 216 min` downtime) | `ADR-003`, `ADR-004`, `ADR-005` | Healthchecks reales `/health` y `/health/ready` en Docker Compose, modo degradado determinista si falla el LLM externo y base de datos unificada con menos puntos de fallo. |
| **NFR-06** Tolerancia a Fallos | Circuit Breaker `50% / 30s`, `3` reintentos, `RPO <= 5 min`, `RTO <= 15 min`, `0` pérdida | `ADR-003`, `ADR-004` | `CircuitBreaker` en adaptadores LangGraph + `deterministic_fallback` automático sin pérdida de paquetes; respaldo transaccional continuo en PostgreSQL. |
| **NFR-07** Privacidad Ley 1581 | `0.0%` fuga PII/PHI, `AES-256-GCM` en reposo | `ADR-001`, `ADR-003` | Pseudonimización de doble pase obligatoria en `BC-1` con bóveda cifrada `AES-256-GCM` aislada; bloqueo automático si el segundo pase detecta residuos; logs JSON cero-PII. |
| **NFR-08** Fidelidad Normativa | `>= 99.5%` citas válidas, `100%` bloqueo sin cita | `ADR-003`, `ADR-004` | RAG híbrido (`pgvector` + BM25) con metadatos de artículo/numeral + nodo `guardrail_citations` en LangGraph que bloquea el 100% de afirmaciones sin `CitaVerificada`. |

---

## 2. Diseño de Base de Datos (PostgreSQL 16 + `pgvector`)

### 2.1 Diagrama Entidad-Relación (ERD)

```mermaid
erDiagram
    BC1_PAQUETES {
        text paquete_id PK
        text numero_factura UK
        text nit_ips
        text nit_eps
        text estado
        jsonb rips_anonimizado
        text epicrisis_anonimizada
        timestamptz created_at
    }
    BC1_PII_VAULT {
        text token PK
        text paquete_id FK
        text categoria_pii
        bytea nonce_gcm
        bytea ciphertext_gcm
        timestamptz created_at
    }
    BC2_ACUERDOS {
        text acuerdo_id PK
        text nit_eps
        text regimen
        text manual_tarifario
        numeric factor_porcentaje
        date vigencia_inicio
        date vigencia_fin
        int version
    }
    BC2_NORMATIVE_CHUNKS {
        text chunk_id PK
        text fuente
        text articulo
        text numeral
        text contenido
        date vigencia_desde
        vector_768 embedding
        tsvector contenido_tsv
    }
    BC3_DICTAMENES {
        text dictamen_id PK
        text paquete_id FK
        text estado_dictamen
        int puntaje_riesgo
        text strategy
        int blocked_ungrounded_count
        jsonb hallazgos_json
        timestamptz created_at
    }
    BC4_EXPEDIENTES_GLOSA {
        text expediente_id PK
        text paquete_id FK
        text numero_factura
        text codigo_glosa
        numeric valor_glosado
        numeric valor_aceptado
        numeric valor_objetado
        date fecha_notificacion
        date fecha_limite_legal
        int dias_habiles_restantes
        text prioridad_sla
        text estado
        text codigo_respuesta
        text borrador_defensa
        jsonb citas_json
        text strategy
        text aprobado_por_auditor
        text firma_hash
        timestamptz aprobado_at
    }
    AUDIT_LOG {
        bigserial log_id PK
        text correlation_id
        text actor_role
        text bounded_context
        text accion
        text entidad_id
        jsonb metadata_sin_pii
        timestamptz created_at
    }

    BC1_PAQUETES ||--o{ BC1_PII_VAULT : "protege tokens"
    BC1_PAQUETES ||--o{ BC3_DICTAMENES : "genera"
    BC1_PAQUETES ||--o{ BC4_EXPEDIENTES_GLOSA : "origina"
    BC2_ACUERDOS ||--o{ BC3_DICTAMENES : "parametriza tarifa"
```

### 2.2 Índices Críticos

- `CREATE EXTENSION IF NOT EXISTS vector;` (confirmada antes de `register_vector(conn)` en `psycopg` v3).
- Índice vectorial HNSW coseno sobre `bc2_normative_chunks(embedding vector_cosine_ops)` para consultas RAG sub-30 ms.
- Índice GIN sobre `bc2_normative_chunks(contenido_tsv)` para búsqueda léxica BM25/`ts_rank_cd`.
- Índice compuesto en `bc2_acuerdos(nit_eps, regimen, vigencia_inicio, vigencia_fin)` para validación de no solapamiento de vigencias (`RF-03`).

---

## 3. Contratos de API REST, MCP y Eventos

### 3.1 API REST (FastAPI — `/api/v1`)

Header de autorización simulada RBAC para el prototipo: `X-Actor-Role` (`FACTURADOR`, `AUDITOR_MEDICO`, `ADMIN_IPS`), `X-Actor-Id` y `X-Correlation-Id` (autogenerado si se omite).

| Método y Ruta | BC | Roles Permitidos | Descripción y Respuestas |
| :--- | :--- | :--- | :--- |
| `GET /health` | Shared | Público | Liveness check (`200 OK`). |
| `GET /health/ready` | Shared | Público | Readiness check con estado de BD, `pgvector` y proveedor LLM (`200 OK` / `503`). |
| `POST /api/v1/paquetes` | BC-1 | `FACTURADOR`, `ADMIN_IPS` | Ingesta FEV+RIPS+epicrisis, valida RIPS (`mcp-rips-validator`), pseudonimiza con doble pase + AES-256-GCM y publica `PaqueteAnonimizadoListo` (`201 Created` / `422` si RIPS inválido o fuga PII). |
| `GET /api/v1/paquetes/{paquete_id}` | BC-1 | `FACTURADOR`, `AUDITOR_MEDICO`, `ADMIN_IPS` | Consulta el paquete **anonimizado** (sin exponer PII crudo) (`200` / `404`). |
| `POST /api/v1/acuerdos` | BC-2 | `ADMIN_IPS` | Registra Acuerdo de Voluntades validando no solapamiento de vigencias (`201` / `409 Conflict`). |
| `GET /api/v1/normativa/search` | BC-2 | Todos | Búsqueda RAG híbrida (`pgvector` + BM25) sobre Res. 2284/2023 y acuerdos (`200`). |
| `POST /api/v1/preauditorias` | BC-3 | `FACTURADOR`, `AUDITOR_MEDICO` | Ejecuta Pre-Auditoría agéntica (`LangGraph` + `mcp-tariff-catalog` + RAG + Guardrail de citas + fallback) y publica `DictamenPreAuditoriaEmitido` (`201`). |
| `POST /api/v1/glosas` | BC-4 | `FACTURADOR`, `AUDITOR_MEDICO` | Radica `ExpedienteGlosa`, calcula 15 días hábiles colombianos vía `mcp-co-calendar`, escala a `CRITICA_SLA` si `<= 3` días y publica `GlosaVencimientoCritico` (`201`). |
| `POST /api/v1/glosas/{expediente_id}/borrador` | BC-4 | `FACTURADOR`, `AUDITOR_MEDICO` | Genera borrador técnico (`RS01`/`RS02`/`RS03`) con `CitaVerificada` e invariante contable `valorAceptado + valorObjetado == valorGlosado` (`200`). |
| `POST /api/v1/glosas/{expediente_id}/aprobar` | BC-4 | **`AUDITOR_MEDICO` exclusivo** | Compuerta HITL: firma auditable, transición a `ENVIADA_A_EPS` y des-pseudonimización controlada del oficio final (`200` / `403 Forbidden` para otros roles). |

### 3.2 Herramientas MCP (`src/audita_ips/adapters/inbound/mcp_server.py`)

| Herramienta `@mcp.tool()` | Tipo | Propósito |
| :--- | :--- | :--- |
| `validate_rips_package` | Determinística (`mcp-rips-validator`) | Valida esquema RIPS JSON (Res. 2275/2023) y retorna lista exacta de errores. |
| `calculate_tariff_soat_iss` | Determinística (`mcp-tariff-catalog`) | Verifica códigos CUPS/CIE-10 y calcula tarifa exacta en `Decimal` (SOAT UVT / ISS 2001). |
| `calculate_colombian_business_days` | Determinística (`mcp-co-calendar`) | Calcula fecha límite de 15 días hábiles colombianos (Ley Emiliani) y `dias_habiles_restantes` con `reference_date`. |
| `ingest_and_anonymize_package` | Caso de Uso (BC-1) | Ingesta, valida RIPS y pseudonimiza en bóveda AES-256-GCM. |
| `search_normative_rag` | Caso de Uso (BC-2) | Consulta RAG híbrido sobre Res. 2284/2023 y acuerdos vigentes. |
| `run_pre_audit` | Caso de Uso (BC-3) | Ejecuta pre-auditoría agéntica con Guardrail de citas y fallback determinista. |
| `register_and_draft_glosa` | Caso de Uso (BC-4) | Radica glosa con SLA legal y genera borrador técnico sustentado. |
| `check_health` | Operativa | Verifica salud del repositorio, motor RAG y estado del proveedor Gemini. |

### 3.3 Contratos de Eventos de Dominio (`EventBusPort`)

| Evento | Emisor | Suscriptores | Payload Clave (Cero PII) |
| :--- | :--- | :--- | :--- |
| `PaqueteAnonimizadoListo` | `BC-1` | `BC-3`, `AuditLog` | `event_id`, `correlation_id`, `paquete_id`, `numero_factura`, `nit_eps`, `tokens_protegidos_count`, `occurred_at` |
| `DictamenPreAuditoriaEmitido` | `BC-3` | `BC-4`, `AuditLog` | `event_id`, `correlation_id`, `dictamen_id`, `paquete_id`, `estado_dictamen`, `puntaje_riesgo`, `strategy`, `occurred_at` |
| `GlosaVencimientoCritico` | `BC-4` | `AuditLog` / Alertas | `event_id`, `correlation_id`, `expediente_id`, `numero_factura`, `fecha_limite_legal`, `dias_habiles_restantes`, `occurred_at` |

---

## 4. Diagramas de Secuencia de los 3 Flujos Principales

### 4.1 Flujo 1 — Ingesta FEV/RIPS y Pseudonimización Segura (`BC-1`)

```mermaid
sequenceDiagram
    actor Facturador
    participant API as FastAPI / MCP (Inbound)
    participant BC1 as IngestaService (BC-1)
    participant RIPS as mcp-rips-validator
    participant Vault as PiiVault (AES-256-GCM)
    participant Bus as EventBusPort

    Facturador->>API: POST /api/v1/paquetes (FEV + RIPS + Epicrisis)
    API->>BC1: ingest_package(payload, correlation_id)
    BC1->>RIPS: validate_rips_json(rips)
    alt Esquema RIPS inválido (Res. 2275)
        RIPS-->>BC1: Errores de esquema
        BC1-->>API: ValidationError (422)
        API-->>Facturador: 422 Unprocessable Entity
    else Esquema RIPS válido
        RIPS-->>BC1: OK
        BC1->>BC1: Doble pase PII (Regex + NER léxico)
        BC1->>Vault: encrypt_and_store(tokens, AES-256-GCM)
        Vault-->>BC1: Mapa guardado
        BC1->>BC1: Verificador residual segundo pase (0.0% fuga)
        BC1->>Bus: publish(PaqueteAnonimizadoListo)
        BC1-->>API: PaqueteAnonimizado (sin PII)
        API-->>Facturador: 201 Created
    end
```

### 4.2 Flujo 2 — Pre-Auditoría Agéntica LangGraph con Guardrail y Fallback (`BC-2` + `BC-3`)

```mermaid
sequenceDiagram
    actor Facturador
    participant API as FastAPI / MCP (Inbound)
    participant BC3 as PreAuditService (BC-3)
    participant Agent as LangGraphPreAuditAgent
    participant RAG as NormativeRagPort (BC-2)
    participant Tariff as mcp-tariff-catalog
    participant Gemini as ChatGoogleGenerativeAI
    participant Bus as EventBusPort

    Facturador->>API: POST /api/v1/preauditorias (paquete_id)
    API->>BC3: run_pre_audit(paquete_id)
    BC3->>Agent: evaluate(paquete_anonimizado, acuerdo)
    Agent->>RAG: hybrid_search(modalidad, cups, cie10)
    RAG-->>Agent: Fragmentos Res. 2284/2023 + chunk_ids
    Agent->>Tariff: calculate_tariff(cups, manual, factor)
    Tariff-->>Agent: Tarifa esperada exacta (Decimal) + desvío TA
    alt GEMINI_API_KEY presente y CircuitBreaker cerrado
        Agent->>Gemini: with_structured_output(hallazgos)
        Gemini-->>Agent: Hallazgos propuestos + citas
        Agent->>Agent: Guardrail CitaVerificada (bloquea 100% sin cita)
    else Sin API Key / Timeout / CircuitBreaker abierto
        Agent->>Agent: DeterministicFallback (reglas + MCP + RAG)
    end
    Agent-->>BC3: DictamenPreAuditoria (strategy, hallazgos, puntaje_riesgo)
    BC3->>Bus: publish(DictamenPreAuditoriaEmitido)
    BC3-->>API: Dictamen JSON
    API-->>Facturador: 201 Created
```

### 4.3 Flujo 3 — Defensa de Glosa, 15 Días Hábiles y Aprobación HITL (`BC-4`)

```mermaid
sequenceDiagram
    actor Facturador
    actor Auditor as AUDITOR_MEDICO
    participant API as FastAPI (RBAC)
    participant BC4 as GlosaService (BC-4)
    participant Cal as mcp-co-calendar
    participant Agent as LangGraphGlosaDefenseAgent
    participant Vault as PiiVaultPort (BC-1)

    Facturador->>API: POST /api/v1/glosas (notificación EPS)
    API->>BC4: register_glosa(datos, reference_date)
    BC4->>Cal: add_colombian_business_days(fecha_notif, 15)
    Cal-->>BC4: fecha_limite_legal, dias_restantes
    opt dias_restantes <= 3
        BC4->>BC4: Escala prioridad = CRITICA_SLA + evento GlosaVencimientoCritico
    end
    BC4-->>API: ExpedienteGlosa creado
    Facturador->>API: POST /api/v1/glosas/{id}/borrador
    API->>BC4: generate_defense_draft(id)
    BC4->>Agent: draft_defense(expediente, dictamen_bc3, rag)
    Agent-->>BC4: Borrador RS01/RS02/RS03 + CitaVerificada + invariante contable
    BC4-->>API: Borrador en estado PENDIENTE_APROBACION_HITL
    Auditor->>API: POST /api/v1/glosas/{id}/aprobar (X-Actor-Role: AUDITOR_MEDICO)
    API->>BC4: approve_and_export(id, auditor_id)
    BC4->>Vault: controlled_depseudonymize(paquete_id, borrador)
    Vault-->>BC4: Oficio final des-pseudonimizado
    BC4->>BC4: Registra firma_hash + audit_log + estado ENVIADA_A_EPS
    BC4-->>API: Respuesta oficial aprobada y firmada
    API-->>Auditor: 200 OK
```
