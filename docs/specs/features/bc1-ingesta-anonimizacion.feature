# language: es
@BC-1 @ingesta @privacidad
Característica: Ingesta de paquetes de facturación y pseudonimización clínica (BC-1)
  Como auxiliar de facturación de una IPS colombiana
  Quiero cargar paquetes FEV + RIPS JSON + soportes clínicos con validación estructural y anonimización automática
  Para garantizar integridad técnica (Res. 2275/2023) y privacidad de datos sensibles (Ley 1581/2012) antes de la auditoría IA

  @RF-01 @BC1-SC01
  Escenario: Ingesta exitosa de un paquete con RIPS JSON válido
    Dado que existe un archivo FEV XML con CUFE válido de 96 caracteres hexadecimales
    Y un archivo RIPS JSON conforme al esquema de la Resolución 2275 de 2023
    Y un documento soporte PDF de tipo "EPICRISIS"
    Cuando el facturador carga el paquete en el módulo de ingesta de BC-1
    Entonces el sistema invoca al servidor MCP "mcp-rips-validator" y obtiene validación exitosa
    Y crea el agregado PaqueteFacturacion en estado "VALIDADO_ESTRUCTURALMENTE"

  @RF-01 @BC1-SC02
  Escenario: Rechazo de paquete por error estructural en el RIPS JSON
    Dado que el archivo RIPS JSON omite el campo obligatorio "codDiagnosticoPrincipal" en una consulta
    Cuando el facturador carga el paquete en el módulo de ingesta de BC-1
    Entonces el servidor MCP "mcp-rips-validator" reporta un error de esquema en la ruta "consultas[0].codDiagnosticoPrincipal"
    Y el paquete queda en estado "RECHAZADO_ESTRUCTURAL"
    Y no se publica el evento "PaqueteAnonimizadoListo"

  @RF-02 @BC1-SC03
  Escenario: Pseudonimización exitosa de PII/PHI antes de enviar a pre-auditoría
    Dado un PaqueteFacturacion en estado "VALIDADO_ESTRUCTURALMENTE" cuya epicrisis contiene el nombre "María Fernanda Gómez" y la cédula "1020456789"
    Cuando se ejecuta el pipeline de pseudonimización de doble pase en BC-1
    Entonces el texto resultante reemplaza los identificadores por tokens opacos "[PACIENTE_001]" y "[DOC_001]"
    Y el MapaPseudonimizacion se almacena cifrado con AES-256-GCM en la bóveda local
    Y se publica el evento "PaqueteAnonimizadoListo" sin ningún dato PII/PHI crudo

  @RF-02 @BC1-SC04
  Escenario: Bloqueo del paquete cuando el verificador de segundo pase detecta PII residual
    Dado un PaqueteFacturacion cuyo documento soporte contiene un número telefónico en formato no estándar dentro de una nota libre
    Cuando el verificador NER de segundo pase detecta un dato PII residual tras la anonimización inicial
    Entonces el sistema bloquea el paquete en estado "BLOQUEADO_PRIVACIDAD"
    Y registra una alerta de cumplimiento Ley 1581 en el log de auditoría
    Y no se publica el evento "PaqueteAnonimizadoListo"
