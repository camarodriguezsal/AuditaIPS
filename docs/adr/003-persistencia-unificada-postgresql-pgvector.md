# ADR-003: Persistencia Unificada en PostgreSQL 16 + pgvector (Transaccional, RAG Híbrido y Bóveda PII)

- **Estado**: Aceptado
- **Fecha**: 2026-12-07
- **Autor(es)**: Equipo AuditaIPS (Grupo 01)

---

## 1. Contexto y Problema

AuditaIPS requiere almacenar simultáneamente cuatro clases de datos con requisitos estrictos de consistencia, latencia y seguridad (`NFR-01`, `NFR-04`, `NFR-05`, `NFR-07`, `NFR-08`):

1. **Agregados transaccionales** de los cuatro *Bounded Contexts* (`PaqueteFacturacion`, `AcuerdoVoluntades`, `AuditoriaPreRadicacion`, `ExpedienteGlosa`) con invariantes contables y vigencias sin solapamiento.
2. **Índice RAG híbrido** sobre la Resolución 2284/2023 y anexos contractuales, combinando recuperación semántica vectorial (`gemini-embedding-001`, 768 dimensiones) y coincidencia léxica exacta por código de glosa/artículo (BM25 / `tsvector`).
3. **Bóveda de pseudonimización PII/PHI** (`MapaPseudonimizacion`) cifrada en reposo con `AES-256-GCM` y aislada en `BC-1` (Ley 1581 de 2012).
4. **Bitácora inmutable de auditoría (`audit_log`)** que registre cada acceso, dictamen y firma HITL (`AUDITOR_MEDICO`).

Se requiere decidir la arquitectura de persistencia para el prototipo operativo y su evolución productiva sin multiplicar innecesariamente los puntos de fallo ni romper el aislamiento hexagonal (`ADR-002`).

---

## 2. Opciones Consideradas

1. **Opción A — Persistencia políglota con motores separados (PostgreSQL + Qdrant/Chroma + Redis)**:
   - *Ventajas*: Escalamiento independiente del índice vectorial y caché en memoria para consultas de alta frecuencia.
   - *Desventajas*: Incrementa la complejidad operativa y de despliegue (`docker-compose`), introduce inconsistencia eventual entre acuerdos contractuales y sus vectores indexados, dificulta respaldos atómicos (`RPO <= 5 min` en `NFR-06`) y multiplica la superficie de fallos de red en el prototipo.
2. **Opción B — PostgreSQL 16 unificado con extensión `pgvector` (HNSW) + `tsvector` + tablas aisladas por BC (y adaptador SQLite/en memoria para pruebas offline)**:
   - *Ventajas*: Transacciones ACID unificadas entre agregados, metadatos normativos y vectores (`vector(768)` con índice HNSW coseno `vector_cosine_ops`); búsqueda híbrida (vectorial + léxica) en una sola consulta SQL; aislamiento lógico por prefijo/esquema de *Bounded Context* (la bóveda PII solo es accesible desde el repositorio de `BC-1`); despliegue reproducible con un único contenedor `pgvector/pgvector:pg16` y compatibilidad con dobles en memoria/SQLite tras puertos `typing.Protocol` para `pytest` 100% offline.
   - *Desventajas*: En volúmenes masivos (>10M de fragmentos) el índice HNSW en PostgreSQL compite por RAM con las consultas transaccionales, requiriendo réplicas de lectura o extracción futura del motor vectorial.

---

## 3. Decisión Arquitectónica

Se adopta la **Opción B: PostgreSQL 16 + `pgvector` como motor unificado tras puertos hexagonales**, con extensión `vector` (`gemini-embedding-001`, `output_dimensionality=768`, índice HNSW coseno) y búsqueda léxica nativa para el RAG híbrido de `BC-2`, cifrado a nivel de aplicación `AES-256-GCM` para la bóveda PII de `BC-1`, y adaptadores en memoria/SQLite para ejecución y pruebas deterministas sin red.

```mermaid
flowchart TB
    subgraph Core["Puertos de Aplicación (typing.Protocol)"]
        P1["PiiVaultPort / PaqueteRepoPort (BC-1)"]
        P2["AcuerdoRepoPort / NormativeRagPort (BC-2)"]
        P3["PreAuditRepoPort (BC-3)"]
        P4["GlosaRepoPort / AuditLogPort (BC-4)"]
    end

    subgraph Outbound["Adaptadores Secundarios (src/audita_ips/.../adapters/outbound)"]
        PG["PostgreSQL + pgvector Adapter\n(psycopg v3 + register_vector)"]
        MEM["In-Memory / SQLite Adapter\n(Pruebas 100% offline)"]
    end

    subgraph DB["PostgreSQL 16 (pgvector/pgvector:pg16)"]
        T1["bc1_paquetes + bc1_pii_vault (AES-256-GCM)"]
        T2["bc2_acuerdos + bc2_normative_chunks (vector 768 HNSW + tsvector)"]
        T3["bc3_dictamenes + bc3_hallazgos"]
        T4["bc4_expedientes_glosa + audit_log (append-only)"]
    end

    P1 & P2 & P3 & P4 -. implementados por .-> PG
    P1 & P2 & P3 & P4 -. implementados por .-> MEM
    PG --> T1 & T2 & T3 & T4
```

---

## 4. Consecuencias y Trade-offs

- **Positivas**: Consistencia transaccional ACID entre contratos y embeddings, menor latencia en `NFR-01` y `NFR-03` al evitar saltos de red extra, respaldo simplificado (`RPO <= 5 min`), `0.0%` de fuga PII mediante cifrado `AES-256-GCM` en `BC-1` y pruebas `pytest` sub-segundo con adaptadores en memoria.
- **Negativas / Trade-offs**: Requiere ejecutar `CREATE EXTENSION IF NOT EXISTS vector;` y confirmar (`commit`) antes de invocar `register_vector(conn)` en `psycopg` v3; además, a escala nacional (>500 IPS concurrentes) deberá planificarse una réplica dedicada para cargas vectoriales HNSW.
