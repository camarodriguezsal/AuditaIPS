# language: es
@BC-3 @preauditoria @agentes
Característica: Pre-auditoría agéntica de cuentas médicas antes de radicación (BC-3)
  Como auditor médico o facturador de una IPS
  Quiero que el Agente Pre-Auditor verifique tarifas, códigos CUPS/CIE-10 y soportes de la Res. 2284/2023 antes de radicar
  Para evitar devoluciones y glosas evitables por parte de las EPS

  @RF-05 @BC3-SC01
  Escenario: Detección de desviación tarifaria mediante cálculo determinístico MCP
    Dado un PaqueteAnonimizadoListo para la EPS "800130907-4" que factura el código CUPS "890201" por "95000" COP
    Y un AcuerdoVoluntades vigente cuya tarifa calculada vía MCP "mcp-tariff-catalog" para el CUPS "890201" es "78500" COP
    Cuando el Agente Pre-Auditor ejecuta la auditoría del paquete
    Entonces registra un HallazgoPreAuditoria con causal "TA01", severidad "CRITICA" y monto en riesgo de "16500" COP
    Y referencia la cláusula tarifaria del AcuerdoVoluntades vigente

  @RF-05 @BC3-SC02
  Escenario: Detección de código CUPS inexistente o incompatible con sexo/edad del RIPS
    Dado un PaqueteAnonimizadoListo que reporta un usuario sexo "M" con procedimiento CUPS exclusivo de atención obstétrica
    Cuando el Agente Pre-Auditor valida el cruce CUPS y CIE-10 vía MCP "mcp-tariff-catalog"
    Entonces registra un HallazgoPreAuditoria con causal "FA02" y severidad "CRITICA"
    Y sugiere corregir el código CUPS o verificar el registro demográfico en el RIPS

  @RF-06 @BC3-SC03
  Escenario: Detección de soporte clínico obligatorio faltante según Resolución 2284 de 2023
    Dado un PaqueteAnonimizadoListo correspondiente a un procedimiento quirúrgico ambulatorio
    Y el paquete no adjunta el soporte de tipo "DESCRIPCION_QUIRURGICA" exigido por la Resolución 2284 de 2023
    Cuando el Agente Pre-Auditor consulta el motor RAG normativo y audita los soportes adjuntos
    Entonces registra un HallazgoPreAuditoria con causal "SO01" y severidad "CRITICA"
    Y adjunta una CitaVerificada apuntando al anexo de soportes de la Resolución 2284 de 2023

  @RF-06 @BC3-SC04
  Escenario: Validación satisfactoria de coherencia clínica entre epicrisis, CIE-10 y CUPS
    Dado un PaqueteAnonimizadoListo con diagnóstico CIE-10 "J069", procedimiento CUPS "890201", tarifa exacta y soportes completos
    Cuando el Agente Pre-Auditor evalúa la coherencia clínica sobre la epicrisis pseudonimizada
    Entonces no registra hallazgos críticos ni de pertinencia
    Y calcula un PuntajeRiesgoGlosa menor o igual a 15 con nivel "BAJO"

  @RF-07 @BC3-SC05
  Escenario: Emisión obligatoria de dictamen BLOQUEADO_PRE_RADICACION ante hallazgo crítico
    Dado que la AuditoriaPreRadicacion contiene al menos un HallazgoPreAuditoria con severidad "CRITICA"
    Cuando el sistema consolida el dictamen de pre-auditoría
    Entonces emite el dictamen "BLOQUEADO_PRE_RADICACION"
    Y bloquea la exportación del paquete para radicación hasta que el facturador resuelva el hallazgo

  @RF-07 @BC3-SC06
  Escenario: Descarte y escalamiento de hallazgo generado por IA sin cita verificada
    Dado que el modelo generativo propone un hallazgo de pertinencia "PE01" citando un artículo inexistente en el índice RAG
    Cuando el Guardrail anti-alucinación valida la CitaVerificada contra BC-2
    Entonces el Guardrail rechaza la cita inválida, marca el hallazgo como "SIN_SUSTENTO"
    Y excluye el hallazgo del dictamen oficial registrando un evento de auditoría de calidad IA
