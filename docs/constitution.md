# Constitución del Proyecto — AuditaIPS

> Esta Constitución consolida los principios arquitectónicos, invariantes de dominio y reglas de gobernanza técnica innegociables de **AuditaIPS**, adoptando las decisiones previamente justificadas en `docs/adr/001-aislamiento-privacidad-y-separacion-mcp.md` y `docs/adr/002-arquitectura-hexagonal-por-bounded-context.md`.

## 1. Principios de Dominio Innegociables
1. **Privacy-by-Design (`ADR-001`, Ley 1581/2012 y Res. 1995/1999):** Ningún dato PII/PHI sale de `BC-1` sin pseudonimización verificada por doble pase (regex + NER) y resguardo en bóveda cifrada (`AES-256-GCM`). Tasa objetivo de fuga: `0.0%`.
2. **Zero-Hallucination Math (`ADR-001`):** Ningún LLM calcula tarifas SOAT/ISS, valida esquemas RIPS JSON (Res. 2275/2023), verifica códigos CUPS/CIE-10 ni cuenta los 15 días hábiles colombianos (Ley Emiliani). Toda operación exacta se delega a servidores MCP determinísticos.
3. **Grounding Normativo Obligatorio:** Todo hallazgo de pre-auditoría (`BC-3`) o argumento de defensa de glosa (`BC-4`) debe incluir al menos una `CitaVerificada` (Res. 2284/2023 o Acuerdo de Voluntades vigente); las afirmaciones sin sustento se bloquean al `100%`.
4. **Invariantes Contables y Human-in-the-Loop (HITL):** Ninguna respuesta a glosa se emite a la EPS sin aprobación y firma auditable de `AUDITOR_MEDICO`, ni con `valorAceptado + valorObjetado != valorGlosado`. Todo expediente con `diasHabilesRestantes <= 3` escala automáticamente a `CRITICA_SLA`.

## 2. Arquitectura y Fronteras (`ADR-002`)
1. **Bounded Contexts Cohesivos:** El sistema se organiza en 4 contextos de negocio (`BC-1`, `BC-2`, `BC-3`, `BC-4`) comunicados por eventos y contratos explícitos; no se permiten contextos técnicos genéricos (p. ej. `"IA"`).
2. **Arquitectura Hexagonal Estricta:** Al pasar a implementación, el dominio (`domain/`) permanece libre de imports de frameworks HTTP, drivers de BD y SDKs de LLM; `application/` define puertos (`typing.Protocol`) y casos de uso compartidos por adaptadores primarios (REST, CLI, MCP) y secundarios intercambiables.
3. **Evolución Causal Documentada:** Cualquier cambio estructural difícil de revertir (motor de BD, topología de despliegue, protocolo de comunicación) requiere aprobar su ADR en `docs/adr/` (formato MADR estricto) y actualizar esta Constitución antes de especificar o implementar el hito.

## 3. Gobernanza SDD, BDD y Verificación Determinística
1. **Separación QUÉ vs. CÓMO:** Los escenarios BDD (`.feature`) se escriben en lenguaje ubicuo de negocio (`Given / When / Then`) sin filtrar detalles de implementación; los NFRs son siempre cuantitativos (`P95/P99`, `RPS`, `%`, `RPO/RTO`).
2. **Compuertas Determinísticas Obligatorias:**
   - En fase de especificación: `python3 skills/rtm-consistency-auditor/scripts/audit_rtm.py --specs-dir docs/specs` debe reportar **0 errores**.
   - En fase de implementación: verificación estática de fronteras hexagonales con **Ruff** (`TID251`/`TID252`), pruebas BDD automatizadas en `pytest` (con `reference_time` determinista para calendario legal) y chequeo de salud real (`/health`) en contenedores.
