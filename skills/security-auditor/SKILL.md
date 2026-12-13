---
name: security-auditor
description: >
  Audita fronteras de confianza, APIs REST, servidores MCP, contenedores y prompts de agentes
  frente a STRIDE, OWASP Top 10 y OWASP Top 10 for LLM (Prompt Injection directo/indirecto,
  RAG Poisoning, Confused Deputy / Excessive Agency, fuga de secretos/errores y análisis
  estático Ruff S), produciendo hallazgos estructurados y escenarios de abuso para EDD RED -> GREEN.
---

# Skill: Security Auditor (AuditaIPS — STRIDE & OWASP)

## Cuándo activar esta Skill

Actívala antes de liberar cualquier agente LangGraph, endpoint FastAPI, herramienta MCP o `Dockerfile` para identificar vulnerabilidades, construir escenarios adversarios (fase RED) y verificar su mitigación (fase GREEN) sin comprometer la pureza hexagonal (`ADR-002`, `ADR-006`).

## Protocolo de Auditoría

1. **Modelado de Amenazas (4 pasos de Shostack + STRIDE + OWASP):**
   - **Spoofing & Tampering / OWASP LLM01 (Prompt Injection directo e Indirect RAG Poisoning):** verificar si texto de entrada o fragmentos recuperados de RAG (`pgvector`) se interpolan en prompts sin saneamiento ni delimitadores XML (`<untrusted_...>`).
   - **Elevation of Privilege / OWASP LLM06 (Excessive Agency / Confused Deputy):** verificar si herramientas MCP de escritura operan sin modo mínimo privilegio (`AUDITAIPS_MCP_READONLY`) o si lecturas devuelven datos externos sin advertencia `untrusted_content_warning`.
   - **Information Disclosure / OWASP API Top 10:** verificar autenticación (`X-API-Key` con `hmac.compare_digest`), límites estrictos de tamaño de payload (`422`), manejador global `500` sin fugas de stacktrace/credenciales, y cero PII en logs.
   - **Infraestructura y Análisis Estático:** verificar usuario no-root (`USER appuser`) en `Dockerfile` y ejecutar `uv run ruff check --select S src/` (detectando SQL dinámico `S608`, `assert` en producción, secretos literales, etc.).
2. **Formato de Reporte Estructurado:**
   - Reportar cada hallazgo con: `Vector`, `Categoría (STRIDE / OWASP)`, `Severidad`, `Archivo/Ubicación`, `Escenario de Abuso` y `Mitigación Recomendada (respetando arquitectura por capas)`.
3. **Ciclo Eval-Driven Development (EDD) de Seguridad:**
   - **Fase RED:** construir pruebas negativas y casos adversarios que reproduzcan la vulnerabilidad **antes** de tocar el código de producción.
   - **Fase GREEN:** implementar los guardrails estrictamente en `adapters/outbound/` o `adapters/inbound/` (nunca en `domain/`), re-ejecutar las pruebas negativas y confirmar que los **controles benignos** no sufren *over-blocking*.
