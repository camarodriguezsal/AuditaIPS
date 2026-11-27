# language: es
@BC-2 @contratos @normativa
Característica: Gestión contractual de Acuerdos de Voluntades e indexación normativa RAG (BC-2)
  Como coordinador de contratación y auditoría de una IPS
  Quiero administrar Acuerdos de Voluntades vigentes con cada EPS y mantener indexada la normativa MinSalud
  Para que los agentes de auditoría y defensa de glosas utilicen tarifas exactas y citas normativas vigentes

  @RF-03 @BC2-SC01
  Escenario: Registro exitoso de un Acuerdo de Voluntades con tarifa SOAT en UVT
    Dado que no existe un acuerdo activo para la EPS con NIT "800130907-4" en régimen "CONTRIBUTIVO" modalidad "EVENTO"
    Cuando el coordinador registra un AcuerdoVoluntades vigente del "2026-01-01" al "2026-12-31" con manual base "SOAT_UVT" y ajuste "-10%"
    Entonces el sistema crea el agregado AcuerdoVoluntades en estado "ACTIVO"
    Y las consultas de tarifa para esa EPS reflejan el descuento pactado del 10% mediante aritmética decimal exacta

  @RF-03 @BC2-SC02
  Escenario: Rechazo de Acuerdo de Voluntades por solapamiento de vigencias
    Dado que existe un AcuerdoVoluntades activo para la EPS con NIT "800130907-4" régimen "CONTRIBUTIVO" vigente del "2026-01-01" al "2026-12-31"
    Cuando el coordinador intenta registrar otro acuerdo para la misma EPS y régimen con vigencia del "2026-06-01" al "2027-05-31"
    Entonces el sistema rechaza la operación con el error de dominio "SOLAPAMIENTO_VIGENCIA_CONTRACTUAL"
    Y mantiene intacto el acuerdo activo existente

  @RF-04 @BC2-SC03
  Escenario: Indexación versionada de la Resolución 2284 de 2023 en el motor RAG
    Dado el documento oficial "Resolución 2284 de 2023" con anexos del Manual Único de Devoluciones y Glosas
    Cuando el administrador ejecuta la indexación normativa en BC-2
    Entonces el motor RAG fragmenta el texto preservando metadatos de "codigoNorma", "articulo" y "fechaVigencia"
    Y una consulta sobre la causal "SO03" retorna el numeral exacto con puntaje de recuperación mayor o igual a 0.80
