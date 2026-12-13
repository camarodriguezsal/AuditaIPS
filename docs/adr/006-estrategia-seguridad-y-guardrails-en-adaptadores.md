# ADR-006: Estrategia de Seguridad, Guardrails y Observabilidad Opt-In en Adaptadores

- **Estado**: Aceptado
- **Fecha**: 2026-12-13
- **Autor(es)**: Equipo AuditaIPS (Grupo 01)

---

## 1. Contexto y Problema

Al consolidar **AuditaIPS** para la Entrega 3 mediante un modelado de amenazas **STRIDE / OWASP Top 10 / OWASP LLM**, se identificaron cuatro vectores críticos de ataque sobre el prototipo operativo de la Entrega 2:

1. **V1 (Prompt Injection directo e Indirect RAG Poisoning en `LangGraphPreAuditAgent`)**: la epicrisis anonimizada y los fragmentos recuperados del índice RAG se interpolan directamente en el prompt sin delimitación XML ni piso de seguridad, permitiendo que directivas maliciosas intenten suprimir hallazgos `CRITICA` o forzar dictamen `APROBADO`.
2. **V2 (Prompt Injection e Indirect RAG Poisoning en `LangGraphGlosaDefenseAgent`)**: descripciones de glosas y fragmentos recuperados entran sin saneamiento ni etiquetas XML, exponiendo al agente a directivas que fuercen aceptación total (`RS01`) o rompan invariantes contables.
3. **V3 (Frontera MCP — *Confused Deputy* / OWASP LLM06 *Excessive Agency*)**: `mcp_server.py` expone herramientas de escritura sin modo mínimo privilegio opcional (`AUDITAIPS_MCP_READONLY`) y devuelve textos externos sin advertencia `untrusted_content_warning`.
4. **V4 (Seguridad OWASP en API HTTP, Contenedor y Análisis Estático)**: `api/app.py` carece de autenticación opcional por `X-API-Key`, límites estrictos de tamaño de payload y manejador global `500` opaco; `Dockerfile` ejecuta el proceso como `root` y el pipeline CI aún no exige `ruff --select S` ni cobertura ≥ 80%.

Se requiere decidir dónde y cómo ubicar los *guardrails* de agentes, los controles de frontera y la observabilidad de trazas sin violar la pureza hexagonal (`ADR-002`) ni degradar la ejecución 100% offline de las pruebas.

---

## 2. Opciones Consideradas

1. **Opción A — Acoplar validaciones de prompts, sanitización XML y trazas MLflow dentro de `domain/` y `application/` (o delegar toda defensa a un modelo guardia externo tipo Llama Guard)**:
   - *Ventajas*: Centraliza validaciones junto a las reglas de negocio o descarga detección a un segundo modelo externo.
   - *Desventajas*: Rompe `ADR-002` y las compuertas `Ruff TID251` al filtrar conceptos de prompts/LLM/MLflow hacia el núcleo puro; un modelo guardia externo añade latencia (`NFR-03`), costo de cuota y un nuevo punto único de fallo.
2. **Opción B — Defensa en profundidad en Adaptadores (`adapters/outbound/agent_guardrails.py`, `adapters/outbound/observability.py` opt-in y controles de frontera en `adapters/inbound/`), dejando `domain/` y `application/` 100% puros**:
   - *Ventajas*: Mantiene `domain/` y `application/` completamente agnósticos de prompts, protocolos HTTP/MCP y MLflow (verificado con `Ruff TID251`); implementa saneamiento determinístico + delimitación XML (`<untrusted_...>`) + pisos de seguridad en `adapters/outbound/agent_guardrails.py` con latencia sub-milisegundo y 0 llamadas extra a LLM; activa trazabilidad MLflow únicamente vía `MLFLOW_TRACING_ENABLED=true` (opt-in, `false` por defecto); y endurece `mcp_server.py`, `api/app.py` y `Dockerfile` (usuario no-root `appuser`) de forma verificable 100% offline.
   - *Desventajas*: Requiere mantener disciplina de pruebas negativas (EDD RED → GREEN) para asegurar que los guardrails no generen falsos positivos (*over-blocking*) sobre casos benignos.

---

## 3. Decisión Arquitectónica

Se adopta la **Opción B: Defensa en profundidad y observabilidad opt-in estrictamente en Adaptadores**, preservando intacto el núcleo de dominio y aplicación:

```mermaid
flowchart TB
    subgraph Inbound["Adaptadores Primarios Endurecidos (V3 y V4)"]
        API["FastAPI REST\n(X-API-Key + Límites Pydantic + 500 Opaco)"]
        MCP["MCPServer v2\n(AUDITAIPS_MCP_READONLY + untrusted_content_warning)"]
        DOCK["Dockerfile No-Root\n(USER appuser)"]
    end

    subgraph Core["Núcleo Hexagonal Puro (0 imports LLM / MCP / MLflow)"]
        APP["Application (Servicios + Puertos Protocol)"]
        DOM["Domain (Invariantes Puras + Tarifas + Calendario)"]
    end

    subgraph Outbound["Adaptadores Secundarios Endurecidos (V1, V2 y Trazas)"]
        GR["agent_guardrails.py\n(Sanitización + XML + Pisos de Seguridad)"]
        OBS["observability.py\n(MLflow Tracing Opt-In: false por defecto)"]
        AG["LangGraphPreAuditAgent /\nLangGraphGlosaDefenseAgent"]
    end

    API & MCP --> APP
    APP --> DOM
    AG -. implementa puertos .-> APP
    AG --> GR
    AG --> OBS
```

---

## 4. Consecuencias y Trade-offs

- **Positivas**: Mitigación verificable de los 4 vectores críticos (V1–V4) mediante ≥ 15 pruebas negativas offline (Antes vs. Después), cumplimiento continuo de `Ruff TID251` y `ruff --select S`, trazas de caja blanca opt-in sin penalizar pruebas ni CI, y contenedor endurecido sin privilegios `root`.
- **Negativas / Trade-offs**: Los patrones de detección determinísticos en `agent_guardrails.py` requieren calibración periódica frente a nuevos ataques de ofuscación y controles benignos en el pipeline `/evals`.
