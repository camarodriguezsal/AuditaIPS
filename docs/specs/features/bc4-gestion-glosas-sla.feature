# language: es
@BC-4 @glosas @sla
Característica: Gestión de expedientes de glosas, términos legales y defensa técnica (BC-4)
  Como auditor médico de una IPS
  Quiero controlar el plazo legal de 15 días hábiles y generar respuestas técnicas trazables con aprobación humana
  Para evitar la aceptación tácita de glosas y recuperar la cartera facturada

  @RF-08 @BC4-SC01
  Escenario: Cálculo determinístico de 15 días hábiles excluyendo fines de semana y festivos colombianos
    Dado que una EPS notifica una glosa el lunes "2026-06-01" sobre la factura "FEV-10452"
    Y el calendario colombiano contempla los festivos Ley Emiliani del "2026-06-08" y "2026-06-15"
    Cuando se crea el ExpedienteGlosa en BC-4 invocando el servidor MCP "mcp-co-calendar"
    Entonces el PlazoLegalGlosa fija la fecha límite exacta en el miércoles "2026-06-24"
    Y registra "15" días hábiles totales conforme al Decreto 441 de 2022

  @RF-08 @BC4-SC02
  Escenario: Escalamiento automático a prioridad CRITICA_SLA cuando restan 3 días hábiles o menos
    Dado un ExpedienteGlosa en estado "EN_GESTION" cuya fecha límite vence en exactamente 3 días hábiles
    Cuando el monitor diario de términos consulta "mcp-co-calendar"
    Entonces el expediente cambia su prioridad a "CRITICA_SLA"
    Y emite el evento "GlosaVencimientoCritico" para notificar al auditor médico y al coordinador

  @RF-09 @BC4-SC03
  Escenario: Generación de borrador de respuesta técnica objetando una glosa infundada (RS03)
    Dado un ExpedienteGlosa con causal "SO03" por valor glosado de "450000" COP
    Y el dictamen histórico de BC-3 demuestra que el soporte de autorización fue radicado con hash SHA-256 verificado
    Cuando el Agente Defensa de Glosas genera el BorradorRespuesta
    Entonces propone código de respuesta "RS03" con valorAceptado "0" COP y valorObjetado "450000" COP
    Y cita el artículo aplicable de la Resolución 2284 de 2023 y el hash del soporte radicado

  @RF-09 @BC4-SC04
  Escenario: Rechazo de borrador de respuesta que viola la invariante contable de montos
    Dado un ItemGlosa con valorGlosado de "300000" COP
    Cuando se intenta guardar un BorradorRespuesta con valorAceptado "100000" COP y valorObjetado "150000" COP
    Entonces el agregado ExpedienteGlosa rechaza el borrador con el error "DESCUADRE_CONTABLE_GLOSA"
    Y exige que valorAceptado + valorObjetado sea exactamente igual a "300000" COP

  @RF-10 @BC4-SC05
  Escenario: Bloqueo de envío a EPS sin aprobación previa de un auditor médico (HITL)
    Dado un ExpedienteGlosa con un BorradorRespuesta generado por el agente en estado "PENDIENTE"
    Cuando un usuario con rol "FACTURADOR" intenta cambiar el expediente a estado "ENVIADA_A_EPS"
    Entonces el sistema deniega la transición con error "APROBACION_AUDITOR_REQUERIDA"
    Y mantiene el expediente en estado "PENDIENTE_APROBACION"

  @RF-10 @BC4-SC06
  Escenario: Aprobación auditable y exportación des-pseudonimizada controlada
    Dado un ExpedienteGlosa con BorradorRespuesta validado y un usuario autenticado con rol "AUDITOR_MEDICO"
    Cuando el auditor aprueba y firma el borrador de respuesta
    Entonces el sistema registra "aprobadoPorUsuarioId" y marca temporal inmutable
    Y solicita a BC-1 la des-pseudonimización controlada únicamente para generar el PDF/JSON oficial de respuesta
    Y actualiza el estado del expediente a "ENVIADA_A_EPS"
