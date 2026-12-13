# ADR-004: Orquestación Agéntica con LangGraph, Salida Estructurada Gemini y Fallback Determinista

- **Estado**: Aceptado
- **Fecha**: 2026-12-07
- **Autor(es)**: Equipo AuditaIPS (Grupo 01)

---

## 1. Contexto y Problema

Los *Bounded Contexts* `BC-3` (Pre-Auditoría) y `BC-4` (Defensa de Glosas) combinan tres requisitos difíciles de conciliar simultáneamente (`NFR-03`, `NFR-06`, `NFR-08`):

1. **Razonamiento semántico sobre texto clínico y normativo** (pertinencia entre epicrisis pseudonimizada, diagnóstico CIE-10, procedimiento CUPS y anexos de la Res. 2284/2023).
2. **Fidelidad normativa estricta (`NFR-08`)**: al menos `99.5%` de hallazgos y argumentos respaldados por `CitaVerificada` existente y **`100%` de bloqueo** de afirmaciones sin sustento.
3. **Resiliencia operativa (`NFR-06`)**: el sistema no puede quedar inoperativo cuando el proveedor LLM externo (Google Gemini) sufra timeouts, cuotas agotadas, errores HTTP 503 o ausencia de `GEMINI_API_KEY` en entornos locales/CI.

Se debe definir el patrón estructural para orquestar los agentes de IA sin contaminar el dominio ni comprometer disponibilidad o veracidad.

---

## 2. Opciones Consideradas

1. **Opción A — Invocación directa ad-hoc al SDK del LLM desde los servicios de negocio**:
   - *Ventajas*: Menor cantidad de código inicial y flujo lineal simple.
   - *Desventajas*: Acopla `domain/` y `application/` al SDK de Gemini, carece de estado verificable entre recuperación RAG, herramientas MCP y validación de citas, y falla por completo ante indisponibilidad de red o cuota del LLM.
2. **Opción B — Grafos de estado `LangGraph` (`StateGraph`) detrás de puertos secundarios con salida estructurada, Guardrail de citas, *Circuit Breaker* y Fallback Determinista**:
   - *Ventajas*: Mantiene `domain/` y `application/` 100% libres de `langgraph` y `langchain_google_genai` (verificado por `ruff.toml`); modela explícitamente los nodos (`retrieve_normativa` → `verify_mcp_tools` → `reason_structured` → `guardrail_citations` / `deterministic_fallback`); garantiza salida tipada con `ChatGoogleGenerativeAI.with_structured_output(...)`; bloquea hallazgos sin `CitaVerificada`; y degrada automáticamente a reglas deterministas auditables ante fallo o ausencia de `GEMINI_API_KEY`.
   - *Desventajas*: Introduce mayor disciplina de diseño (estado tipado del grafo, esquemas Pydantic internos al adaptador y dobles de prueba deterministas para pruebas offline).

---

## 3. Decisión Arquitectónica

Se adopta la **Opción B: Agentes `LangGraph` (`StateGraph`) encapsulados en `adapters/outbound/` detrás de puertos `typing.Protocol` (`PreAuditAgentPort` y `GlosaDefenseAgentPort`)**, con:

- **Salida estructurada** vía `ChatGoogleGenerativeAI` (modelo configurable por `GEMINI_MODEL`, por defecto `gemini-2.5-flash`).
- **Guardrail anti-alucinación obligatorio** que valida cada `CitaVerificada` contra los fragmentos efectivamente recuperados de `BC-2` y resultados de servidores MCP, descartando/bloqueando el `100%` de afirmaciones sin respaldo.
- **Resiliencia (`NFR-06`)**: *Circuit Breaker* (umbral `50%` de fallos en ventana de `30s`) + reintentos con *backoff* (máx. 3) + **fallback determinista automático** (`strategy="deterministic_fallback"` vs. `strategy="langgraph_agent"`).

```mermaid
flowchart TB
    subgraph App["Capa de Aplicación (Sin imports de LangGraph/LLM)"]
        SVC["PreAuditService / GlosaDefenseService"]
        PORT["PreAuditAgentPort / GlosaDefenseAgentPort\n(typing.Protocol)"]
    end

    subgraph Outbound["Adaptador Secundario Agéntico (adapters/outbound)"]
        LG["LangGraph StateGraph Adapter"]
        CB["Circuit Breaker + Retry Backoff"]
        LLM["ChatGoogleGenerativeAI\n(Structured Output)"]
        GR["Citation Guardrail\n(100% CitaVerificada)"]
        FB["Deterministic Fallback Engine\n(Reglas + Catálogo MCP + RAG)"]
    end

    SVC --> PORT
    PORT -. implementado por .-> LG
    LG --> CB
    CB -->|Cerrado + API Key| LLM
    CB -->|Abierto / Error / Sin Key| FB
    LLM --> GR
    GR -->|Citas válidas| SVC
    FB --> SVC
```

---

## 4. Consecuencias y Trade-offs

- **Positivas**: Cumplimiento verificable de `NFR-06` (cero pérdida de paquetes, degradación segura) y `NFR-08` (bloqueo 100% de afirmaciones sin cita), trazabilidad de estrategia ejecutada (`langgraph_agent` vs. `deterministic_fallback`), y suite `pytest` 100% determinista y offline mediante inyección de LLM falso.
- **Negativas / Trade-offs**: En modo `deterministic_fallback`, el análisis de pertinencia clínica sobre texto libre de epicrisis es menos expresivo que con Gemini, aunque preserva íntegras todas las validaciones tarifarias MCP, soportes Res. 2284, plazos de 15 días hábiles e invariantes contables.
