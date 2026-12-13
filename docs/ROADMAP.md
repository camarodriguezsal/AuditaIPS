# Roadmap de Producto — AuditaIPS

Visión ejecutiva de los hitos de entrega de **AuditaIPS** en lenguaje de negocio (sin adelantar contratos técnicos, rutas HTTP ni librerías de implementación).

| Hito | Nombre | Objetivo de Negocio | Contextos Involucrados |
| :--- | :--- | :--- | :--- |
| **H001** | **Ingesta Segura y Pseudonimización Clínica** | Recibir paquetes de facturación en salud (FEV, RIPS y soportes clínicos), validar su integridad estructural y pseudonimizar todo dato personal o clínico sensible antes de cualquier análisis. | BC-1 |
| **H002** | **Gobernanza Contractual y Base Normativa** | Versionar los Acuerdos de Voluntades por EPS sin solapamientos de vigencia, gobernar catálogos oficiales de procedimientos/diagnósticos y mantener actualizada la base normativa de devoluciones y glosas. | BC-2 |
| **H003** | **Pre-Auditoría Inteligente Pre-Radicación** | Analizar paquetes anonimizados cruzando tarifas contractuales, soportes exigidos y coherencia clínica para emitir dictámenes trazables que prevengan devoluciones y glosas antes de radicar ante la EPS. | BC-1, BC-2, BC-3 |
| **H004** | **Defensa de Glosas, Plazos Legales y Operación Productiva** | Gestionar expedientes de glosas bajo el término perentorio de 15 días hábiles colombianos, generar borradores técnicos sustentados con aprobación humana obligatoria y operar el servicio de forma reproducible en producción. | BC-2, BC-3, BC-4 |
| **H005** | **Endurecimiento de Seguridad, Evals y Quality Gates** | Proteger los agentes y fronteras (REST, MCP, Contenedor) contra Prompt Injection, RAG Poisoning, Confused Deputy y riesgos OWASP sin contaminar el dominio, incorporando observabilidad opt-in, cobertura ≥ 80%, Golden Dataset de ingeniería y Graders automatizados en CI/CD. | BC-1, BC-2, BC-3, BC-4 |
