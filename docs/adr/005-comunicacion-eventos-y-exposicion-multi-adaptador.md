# ADR-005: Comunicación Inter-Contextos por Bus de Eventos y Exposición Multi-Adaptador (REST, CLI y MCP)

- **Estado**: Aceptado
- **Fecha**: 2026-12-07
- **Autor(es)**: Equipo AuditaIPS (Grupo 01)

---

## 1. Contexto y Problema

AuditaIPS divide el negocio en cuatro *Bounded Contexts* (`BC-1` a `BC-4`) que deben coordinarse sin acoplamiento directo de bases de datos (`ADR-002`), además de exponer capacidades tanto a usuarios humanos (facturadores y auditores médicos) como a hosts agénticos externos (p. ej. OpenCode / clientes MCP) y herramientas determinísticas (`mcp-rips-validator`, `mcp-tariff-catalog`, `mcp-co-calendar`) con latencia `P95 <= 120 ms` (`NFR-02`) y `P95 <= 850 ms` en ingesta (`NFR-01`).

Se necesita decidir la topología de comunicación entre contextos y el mecanismo de exposición de interfaces primarias para el prototipo operativo de la Entrega 2.

---

## 2. Opciones Consideradas

1. **Opción A — Microservicios físicamente separados con broker distribuido (Kafka/RabbitMQ) desde el día uno**:
   - *Ventajas*: Despliegue y escalamiento completamente independientes por *Bounded Context*.
   - *Desventajas*: Sobrecarga de infraestructura, latencia de serialización/red entre servicios, complejidad de trazabilidad distribuida y alto riesgo de cronograma para un prototipo operativo académico.
2. **Opción B — Monolito Modular Hexagonal con `EventBusPort` in-process tipado y tres Adaptadores Primarios paritarios (FastAPI REST, Typer CLI y `MCPServer` sobre `stdio`)**:
   - *Ventajas*: Mantiene fronteras estrictas entre `bc1_ingesta`, `bc2_conocimiento`, `bc3_preauditoria` y `bc4_glosas` (comunicación exclusiva vía eventos de dominio `PaqueteAnonimizadoListo`, `DictamenPreAuditoriaEmitido`, `GlosaVencimientoCritico` y contratos de aplicación); garantiza `P95 << 120 ms` en herramientas MCP determinísticas (`NFR-02`); permite sustituir el bus in-process por Kafka/NATS en producción sin modificar el dominio; y asegura paridad funcional entre REST, CLI y MCP compartiendo una única fábrica de composición (`factory.py`).
   - *Desventajas*: Todos los *Bounded Contexts* comparten el mismo proceso en el despliegue inicial, por lo que las fronteras deben vigilarse mediante reglas estáticas de importación (`ruff.toml`).

---

## 3. Decisión Arquitectónica

Se adopta la **Opción B: Monolito Modular Hexagonal con `EventBusPort` tipado y triple adaptador primario (FastAPI REST, Typer CLI y `MCPServer` v2 sobre `stdio`)**:

- **Comunicación inter-BC:** Los contextos publican y suscriben eventos inmutables de dominio a través de `EventBusPort`, acompañados de `correlation_id` para trazabilidad en logs JSON estructurados.
- **Adaptador Primario MCP (`src/audita_ips/adapters/inbound/mcp_server.py`):** Implementado con el SDK oficial `mcp` v2 (`from mcp.server import MCPServer`), transporte `stdio`, **cero salida por `stdout`** (toda traza diagnóstica va a `sys.stderr`), docstrings contractuales detallados y delegación exclusiva a los servicios de aplicación y herramientas determinísticas (`validate_rips_package`, `calculate_tariff_soat_iss`, `calculate_colombian_business_days`).
- **Seguridad y Observabilidad en REST:** FastAPI expone `/health`, `/health/ready`, autorización RBAC por rol (`FACTURADOR`, `AUDITOR_MEDICO`, `ADMIN_IPS`) y manejo uniforme de excepciones de dominio (`400`/`403`/`404`/`409`/`422`).

```mermaid
flowchart LR
    subgraph Inbound["Adaptadores Primarios (Paridad Funcional)"]
        API["FastAPI REST\n(/api/v1/*, /health, RBAC)"]
        CLI["Typer CLI\n(audita-ips)"]
        MCP["MCPServer (stdio)\n(Tools + Determinismo MCP)"]
    end

    subgraph Factory["Composición Única"]
        FAC["factory.py"]
    end

    subgraph BCs["Monolito Modular Hexagonal"]
        BC1["BC-1 Ingesta & PII"]
        BC2["BC-2 Conocimiento & RAG"]
        BC3["BC-3 Pre-Auditoría"]
        BC4["BC-4 Defensa Glosas"]
        BUS["EventBusPort\n(PaqueteAnonimizadoListo,\nDictamenPreAuditoriaEmitido,\nGlosaVencimientoCritico)"]
    end

    API & CLI & MCP --> FAC
    FAC --> BC1 & BC2 & BC3 & BC4
    BC1 -->|evento| BUS
    BUS -->|suscripción| BC3
    BC3 -->|evento| BUS
    BUS -->|suscripción| BC4
```

---

## 4. Consecuencias y Trade-offs

- **Positivas**: Latencia determinística muy inferior a `120 ms` (`NFR-02`), despliegue reproducible con `docker-compose.yml`, paridad verificada entre REST/CLI/MCP y ruta limpia hacia microservicios futuros simplemente cambiando la implementación de `EventBusPort`.
- **Negativas / Trade-offs**: Exige mantener reglas estrictas en `ruff.toml` para evitar importaciones cruzadas indebidas entre capas y entre *Bounded Contexts*, y asegurar que ninguna librería invocada por el servidor MCP escriba a `stdout`.
