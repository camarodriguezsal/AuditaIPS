# Especificación de Arquitectura del Sistema (SDD) — AuditaIPS

## 1. Estilo Arquitectónico y Principios de Diseño

AuditaIPS adopta una arquitectura **Modular Monolith / Microservicios orientados a eventos por Bounded Context** con separación estricta entre **razonamiento semántico (GenAI + RAG)** y **ejecución determinística (MCP Servers)**:

1. **Privacy-by-Design (Ley 1581 de 2012):** Ningún dato personal o clínico identificable (PII/PHI) sale de la Zona de Privacidad Local (BC-1). Todo texto enviado a modelos generativos viaja pseudonimizado mediante tokens que solo son reversibles dentro de la bóveda local cifrada (`AES-256-GCM`) de BC-1; fuera de ella no es posible re-identificar al paciente.
2. **Determinismo para Cálculos y Catálogos (Zero-Hallucination Math):** Los LLMs tienen prohibido calcular tarifas SOAT/ISS, validar códigos CUPS/CIE-10 o contar días hábiles. Esas operaciones son delegadas obligatoriamente a servidores **MCP (Model Context Protocol)** verificables.
3. **Grounding Normativo Obligatorio (RAG Híbrido):** Cada hallazgo de pre-auditoría o argumento de defensa de glosa debe incluir al menos una `CitaVerificada` recuperada del índice híbrido (búsqueda vectorial + BM25 + *reranking*) sobre la Resolución 2284/2023 y el Acuerdo de Voluntades activo.
4. **Human-in-the-Loop (HITL):** Ninguna respuesta a glosa se emite hacia la EPS sin aprobación explícita y firma auditable de un auditor médico o facturador autorizado.

## 2. Componentes Técnicos

| Capa | Componente | Responsabilidad Técnica |
| :--- | :--- | :--- |
| **Entrada y Seguridad** | API Gateway + RBAC | Terminación TLS 1.3, autenticación OIDC/JWT, autorización por rol (`FACTURADOR`, `AUDITOR_MEDICO`, `ADMIN_IPS`), rate limiting. |
| **BC-1 (Privacidad)** | Servicio de Ingesta + Bóveda PII | Ingesta FEV/RIPS/PDF, OCR controlado, doble pase de anonimización (regex determinístico + NER clínico), almacenamiento de `MapaPseudonimizacion` en bóveda cifrada. |
| **BC-2 (Conocimiento)** | Motor RAG Híbrido + Gestor Contractual | Versionado de Acuerdos de Voluntades, chunking por artículo/numeral de la Res. 2284/2023, indexación vectorial + léxica BM25 y *cross-encoder reranker*. |
| **BC-3 y BC-4 (IA)** | Orquestador de Server-Side Agents | Ejecución asíncrona con máquina de estados, *Agente Pre-Auditor* y *Agente Defensa de Glosas*, *Guardrail* de citas y reintentos con *circuit breaker*. |
| **Herramientas MCP** | `mcp-rips-validator`, `mcp-tariff-catalog`, `mcp-co-calendar` | Servidores MCP dedicados para: (1) JSON Schema RIPS Res. 2275, (2) búsqueda exacta CUPS/CIE-10 y cálculo aritmético decimal SOAT (UVT)/ISS, (3) cómputo de 15 días hábiles colombianos (Ley Emiliani). |
| **Persistencia y Eventos** | PostgreSQL + Event Bus | Persistencia transaccional de agregados, bitácora inmutable de auditoría (`audit_log`), bus de eventos (`PaqueteAnonimizadoListo`, `DictamenPreAuditoriaEmitido`, `GlosaVencimientoCritico`). |
