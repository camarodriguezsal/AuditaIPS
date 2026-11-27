# language: es
@NFR @calidad @rendimiento @resiliencia @privacidad
Característica: Requisitos No Funcionales cuantitativos del sistema AuditaIPS (NFRs)
  Como arquitecto de software y responsable de operación de AuditaIPS
  Quiero verificar cuantitativamente latencia, throughput, disponibilidad, resiliencia, privacidad y control de alucinaciones
  Para asegurar operación confiable en cierres mensuales de facturación en salud en Colombia

  @NFR-01 @NFR-SC01
  Escenario: Latencia P95 y P99 en ingesta, validación RIPS y pseudonimización
    Dado un escenario de carga con 50 usuarios concurrentes enviando paquetes estándar de hasta 5 MB
    Cuando se mide la latencia de respuesta del endpoint "POST /api/v1/paquetes" durante 15 minutos
    Entonces la latencia en percentil P95 debe ser menor o igual a 850 ms
    Y la latencia en percentil P99 debe ser menor o igual a 1500 ms

  @NFR-02 @NFR-SC02
  Escenario: Latencia P95 y P99 de herramientas determinísticas MCP
    Dado un flujo continuo de consultas a los servidores "mcp-tariff-catalog" y "mcp-co-calendar"
    Cuando se recolectan métricas OpenTelemetry en una ventana de 5 minutos
    Entonces la latencia P95 de cada invocación MCP debe ser menor o igual a 120 ms
    Y la latencia P99 debe ser menor o igual a 250 ms

  @NFR-03 @NFR-SC03
  Escenario: Latencia extremo a extremo del pipeline agéntico de pre-auditoría
    Dado un paquete pseudonimizado con hasta 15 ítems CUPS y 3 documentos soporte
    Cuando el Agente Pre-Auditor ejecuta recuperación RAG, consultas MCP y guardrail de citas
    Entonces el percentil P95 de emisión del dictamen debe ser menor o igual a 8000 ms
    Y el percentil P99 debe ser menor o igual a 12000 ms

  @NFR-04 @NFR-SC04
  Escenario: Throughput sostenido y picos de cierre mensual de facturación
    Dado una simulación de cierre contable con 40 IPS enviando tráfico mixto de ingesta y consultas
    Cuando el sistema recibe 100 RPS sostenidos durante 30 minutos con ráfagas pico de 250 RPS
    Entonces la tasa de error HTTP 5xx debe ser menor o igual al 0.5%
    Y no debe producirse caída ni agotamiento de conexiones en PostgreSQL o el bus de eventos

  @NFR-05 @NFR-SC05
  Escenario: Disponibilidad operativa mensual del 99.5%
    Dado el monitoreo sintético continuo cada 60 segundos sobre "/health/ready" durante un mes calendario
    Cuando se consolida el reporte mensual de disponibilidad
    Entonces el tiempo operativo acumulado debe ser mayor o igual al 99.5%
    Y la indisponibilidad total acumulada no debe superar 216 minutos al mes

  @NFR-06 @NFR-SC06
  Escenario: Tolerancia a fallos mediante Circuit Breaker y modo degradado determinístico
    Dado que el proveedor LLM externo devuelve errores HTTP 503 en más del 50% de las peticiones durante 30 segundos
    Cuando el orquestador agéntico intenta ejecutar nuevas pre-auditorías
    Entonces el Circuit Breaker se abre automáticamente tras 3 reintentos con backoff exponencial
    Y los paquetes se preservan sin pérdida en la cola de reintentos (RPO <= 5 min, RTO <= 15 min)
    Y el sistema mantiene operativo el modo degradado determinístico (validación RIPS y tarifas MCP)

  @NFR-07 @NFR-SC07
  Escenario: Cero fuga de PII/PHI en suite de red-teaming Ley 1581 de 2012
    Dado un conjunto de prueba de 500 historias clínicas sintéticas con cédulas, nombres, teléfonos y direcciones colombianas
    Cuando todas las historias pasan por BC-1 hacia los prompts de los agentes GenAI
    Entonces la tasa de fuga de PII/PHI en los payloads salientes debe ser exactamente 0.0%

  @NFR-08 @NFR-SC08
  Escenario: Tasa mínima de citas verificadas y bloqueo total de hallazgos sin sustento
    Dado un golden dataset de evaluación en CI con 100 facturas y 50 expedientes de glosas etiquetados
    Cuando se ejecutan el Agente Pre-Auditor y el Agente Defensa de Glosas con el Guardrail activo
    Entonces al menos el 99.5% de los hallazgos y argumentos publicados deben contar con CitaVerificada válida
    Y el 100% de las afirmaciones con citas inexistentes deben ser bloqueadas antes de llegar al usuario
