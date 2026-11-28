# ADR-002: Adopción de Arquitectura Hexagonal por Bounded Context

- **Estado**: Aceptado
- **Fecha**: 2026-11-28
- **Autor(es)**: Equipo AuditaIPS

---

## 1. Contexto y Problema

AuditaIPS debe exponer capacidades de negocio a través de múltiples interfaces primarias (API REST para facturadores y auditores, CLI operativa y servidores MCP para agentes) e integrarse con adaptadores secundarios sujetos a evolución tecnológica (motores de persistencia SQLite/PostgreSQL, índices RAG híbridos, proveedores LLM intercambiables y bóveda PII).

Se necesita decidir el patrón estructural interno de los módulos de software para evitar que las reglas del dominio clínico-tarifario queden acopladas a frameworks web, SDKs de IA o drivers de base de datos.

---

## 2. Opciones Consideradas

1. **Opción A — Arquitectura en capas tradicional acoplada a framework y ORM**:
   - *Ventajas*: Arranque más rápido para endpoints CRUD simples y menor número de archivos de contrato.
   - *Desventajas*: Acopla las invariantes de negocio a modelos HTTP/ORM, obliga a duplicar lógica entre API REST, CLI y servidores MCP, y dificulta probar reglas críticas sin levantar base de datos o proveedores LLM reales.
2. **Opción B — Arquitectura Hexagonal (Puertos y Adaptadores) por Bounded Context**:
   - *Ventajas*: Mantiene el núcleo de dominio puro (sin dependencias externas), comparte casos de uso entre API REST, CLI y servidores MCP, permite intercambiar adaptadores secundarios (SQLite en pruebas rápidas vs. PostgreSQL en producción; mocks deterministas vs. proveedores LLM) y habilita la verificación estática de fronteras de importación.
   - *Desventajas*: Introduce indirección adicional mediante puertos (`typing.Protocol`), mapeadores explícitos entre capas y disciplina de validación estática en CI.

---

## 3. Decisión Arquitectónica

Se adopta la **Opción B: Arquitectura Hexagonal (Puertos y Adaptadores)** dentro de cada *Bounded Context* de AuditaIPS. Todas las dependencias apuntan estrictamente hacia el núcleo (`adapters` → `application` → `domain`), con fronteras verificables mediante análisis estático al iniciar la fase de implementación.

```mermaid
flowchart TB
    subgraph Inbound["Adaptadores Primarios (Inbound)"]
        REST["API REST"]
        CLI["CLI Operativa"]
        MCP_IN["Servidores MCP"]
    end

    subgraph Core["Núcleo de Aplicación y Dominio"]
        APP["Application\n(Casos de Uso + Puertos Protocol)"]
        DOM["Domain\n(Agregados, VOs, Invariantes Puras)"]
    end

    subgraph Outbound["Adaptadores Secundarios (Outbound)"]
        DB["Persistencia\n(SQLite / PostgreSQL)"]
        RAG["Motor RAG Híbrido"]
        LLM["Proveedor LLM"]
        VAULT["Bóveda PII (BC-1)"]
    end

    REST --> APP
    CLI --> APP
    MCP_IN --> APP
    APP --> DOM
    DB -. implementa puertos .-> APP
    RAG -. implementa puertos .-> APP
    LLM -. implementa puertos .-> APP
    VAULT -. implementa puertos .-> APP
```

---

## 4. Consecuencias y Trade-offs

- **Positivas**: Alta testabilidad determinista de invariantes críticas (tarifas, glosas, plazos legales), paridad garantizada entre REST/CLI/MCP y facilidad para evolucionar hacia microservicios independientes por *Bounded Context* si la carga lo requiere.
- **Negativas / Trade-offs**: Mayor esfuerzo inicial de diseño de puertos y adaptadores, y necesidad de mantener reglas de linting estático para prevenir fugas de dependencias entre capas.
