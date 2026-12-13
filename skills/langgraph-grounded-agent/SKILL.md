---
name: langgraph-grounded-agent
description: >
  Patrón de diseño e implementación de agentes LangGraph (StateGraph) en AuditaIPS
  detrás de puertos hexagonales con RAG híbrido (pgvector + BM25), salida estructurada
  Gemini, Guardrail 100% CitaVerificada, Circuit Breaker y Fallback Determinista offline.
---

# Skill: LangGraph Grounded Agent (AuditaIPS)

## Cuándo activar esta Skill

Actívala al diseñar, implementar o probar cualquier agente generativo en `BC-3` (Pre-Auditoría) o `BC-4` (Defensa de Glosas) bajo `src/audita_ips/adapters/outbound/`.

## Arquitectura Obligatoria del Agente

1. **Encapsulamiento tras Puerto Secundario (`ADR-002`, `ADR-004`):**
   - El servicio de aplicación (`PreAuditService`, `GlosaDefenseService`) solo conoce un `typing.Protocol` (`PreAuditAgentPort`, `GlosaDefenseAgentPort`).
   - El adaptador `LangGraph...Agent` vive en `adapters/outbound/` y encapsula `StateGraph`, `ChatGoogleGenerativeAI` y los esquemas Pydantic internos de salida estructurada.
2. **Topología Estándar del Grafo (`StateGraph`):**
   - **Nodo 1 — `retrieve_normativa`:** consulta `NormativeRagPort` (RAG híbrido `pgvector` coseno + BM25 léxico) filtrando por normativa vigente (Res. 2284/2023 y Acuerdo de Voluntades activo).
   - **Nodo 2 — `verify_mcp_tools`:** ejecuta cálculos exactos determinísticos (`mcp-tariff-catalog` en `Decimal`, validación CUPS/CIE-10, `mcp-co-calendar` 15 días hábiles Ley Emiliani). **Nunca delegar aritmética ni fechas al LLM.**
   - **Enrutador Condicional (`route_before_llm`):**
     - Si falta `GEMINI_API_KEY` o el `CircuitBreaker` está abierto → ir directo a `deterministic_fallback`.
     - En caso contrario → ir a `reason_structured`.
   - **Nodo 3 — `reason_structured`:** invoca `ChatGoogleGenerativeAI(...).with_structured_output(Schema)` con el texto **ya pseudonimizado** (`BC-1`), los fragmentos recuperados y los resultados MCP. Ante excepción o timeout, registra fallo en el `CircuitBreaker` y transiciona a `deterministic_fallback`.
   - **Nodo 4 — `guardrail_citations`:** valida que **100%** de los hallazgos/argumentos incluyan al menos una `CitaVerificada` cuyo `chunk_id` pertenezca al conjunto recuperado en el Nodo 1 o a una verificación MCP del Nodo 2. Cualquier afirmación sin cita válida es bloqueada (`blocked_ungrounded_count`).
   - **Nodo 5 — `deterministic_fallback`:** genera el dictamen o borrador usando exclusivamente reglas determinísticas + catálogo MCP + fragmentos RAG recuperados, etiquetando `strategy="deterministic_fallback"`.
3. **Trazabilidad y Cero PII:**
   - Retornar siempre `strategy` (`"langgraph_agent"` o `"deterministic_fallback"`) y `citations` verificadas.
   - Registrar en logs estructurados (`sys.stderr`) únicamente `correlation_id`, `strategy`, latencia en ms y conteo de citas bloqueadas; **nunca** texto clínico con PII.
4. **Pruebas 100% Offline Obligatorias:**
   - Inyectar un doble en memoria de `NormativeRagPort` y un LLM falso determinista (o simular excepción/ausencia de `GEMINI_API_KEY`) para probar en `pytest` sin red:
     1. Flujo feliz con salida estructurada y `strategy="langgraph_agent"`.
     2. Bloqueo del `100%` de hallazgos sin `CitaVerificada` (`NFR-08`).
     3. Degradación automática a `strategy="deterministic_fallback"` cuando falta `GEMINI_API_KEY`, el LLM lanza error o se abre el `CircuitBreaker` (`NFR-06`).
