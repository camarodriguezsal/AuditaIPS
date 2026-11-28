# ADR-001: Aislamiento Local de Privacidad (PII/PHI) y Separación Determinística vía MCP

- **Estado**: Aceptado
- **Fecha**: 2026-11-28
- **Autor(es)**: Equipo AuditaIPS

---

## 1. Contexto y Problema

AuditaIPS procesa historias clínicas, epicrisis, facturas electrónicas en salud (FEV) y RIPS JSON en Colombia. La **Ley 1581 de 2012** y la **Resolución 1995 de 1999** prohíben exponer datos personales y clínicos sensibles (PII/PHI) a proveedores externos sin salvaguardas estrictas. Adicionalmente, la validación de esquemas RIPS (Res. 2275/2023), el cálculo de tarifas SOAT/ISS, la verificación de códigos CUPS/CIE-10 y el cómputo de 15 días hábiles colombianos (Ley 1438/2011 art. 57 / Ley Emiliani) no toleran errores probabilísticos ni alucinaciones de modelos generativos.

Se requiere decidir la frontera estructural entre el procesamiento de datos sensibles, el razonamiento semántico con LLMs y la ejecución de validaciones/cálculos determinísticos.

---

## 2. Opciones Consideradas

1. **Opción A — Procesamiento directo con LLM y reglas en prompts**:
   - *Ventajas*: Menor número inicial de componentes y menor esfuerzo de integración en prototipos tempranos.
   - *Desventajas*: Expone PII/PHI a modelos externos (riesgo legal crítico ante la SIC), introduce alucinaciones en cálculos tarifarios y plazos legales, y hace inviable auditar resultados con determinismo del 100%.
2. **Opción B — Zona de Privacidad Local (BC-1) + Delegación Determinística a Servidores MCP**:
   - *Ventajas*: Garantiza `0.0%` de salida de PII/PHI crudo mediante pseudonimización reversible en bóveda cifrada local (`AES-256-GCM`), separa estrictamente el razonamiento semántico (GenAI + RAG) de la matemática/normativa exacta (servidores MCP dedicados) y permite pruebas deterministas auditables.
   - *Desventajas*: Mayor complejidad operativa (gestión de bóveda local, contratos JSON-RPC de servidores MCP y latencia adicional del doble pase de anonimización).

---

## 3. Decisión Arquitectónica

Se adopta la **Opción B: Zona de Privacidad Local (BC-1) con delegación obligatoria de cálculos y catálogos a servidores MCP determinísticos**. Ningún agente GenAI en BC-3 o BC-4 recibe PII/PHI crudo ni ejecuta cálculos aritméticos de tarifas, validación de esquemas RIPS o cómputo de días hábiles directamente.

```mermaid
flowchart LR
    IPS["IPS (FEV + RIPS + Soportes)"] --> BC1["BC-1: Zona de Privacidad Local\n(Validación + Bóveda PII AES-256-GCM)"]
    BC1 -->|Payload Pseudonimizado| AG["BC-3 / BC-4: Server-Side Agents\n(Razonamiento Semántico + RAG)"]
    AG <-->|JSON-RPC Determinístico| MCP["Servidores MCP\n(RIPS, Tarifas SOAT/ISS, Calendario CO)"]
    AG -->|Borrador con CitaVerificada| HITL["Auditor Humano (HITL)"]
```

---

## 4. Consecuencias y Trade-offs

- **Positivas**: Cumplimiento estructural de *Privacy-by-Design* (Ley 1581/2012), eliminación de alucinaciones matemáticas/legales (*Zero-Hallucination Math*) y trazabilidad verificable en auditorías frente a EPS.
- **Negativas / Trade-offs**: Requiere mantener sincronizados los catálogos oficiales en los servidores MCP, gestionar la rotación de llaves de la bóveda local y preservar atributos clínicos no identificables (edad, sexo) sin romper la pseudonimización.
