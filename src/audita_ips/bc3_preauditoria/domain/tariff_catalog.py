"""Motor determinístico mcp-tariff-catalog (Zero-Hallucination Math, ADR-001)."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from audita_ips.bc2_conocimiento.domain.models import CitaVerificada, ManualTarifario
from audita_ips.bc3_preauditoria.domain.models import (
    EstadoDictamen,
    HallazgoPreAuditoria,
    SeveridadHallazgo,
    TariffCalculationResult,
)

# Valor UVT de referencia para cálculo determinístico SOAT en UVT
UVT_COP_2026 = Decimal("49799")

# Catálogo determinístico CUPS: (descripcion, base_soat_uvt, base_iss_cop)
CUPS_CATALOG: dict[str, tuple[str, Decimal, Decimal]] = {
    "890201": ("Consulta de primera vez por medicina general", Decimal("1.40"), Decimal("42000")),
    "890202": (
        "Consulta de primera vez por medicina especializada",
        Decimal("2.15"),
        Decimal("78000"),
    ),
    "890701": ("Consulta de urgencias por medicina general", Decimal("2.60"), Decimal("85000")),
    "871121": ("Radiografía de tórax (PA o AP y lateral)", Decimal("2.20"), Decimal("65000")),
    "902210": ("Hemograma IV automatizado", Decimal("0.95"), Decimal("28000")),
    "471102": ("Apendicectomía por laparoscopia", Decimal("38.50"), Decimal("1450000")),
    "883101": (
        "Resonancia magnética de cerebro sin contraste",
        Decimal("19.80"),
        Decimal("680000"),
    ),
}

# Catálogo CIE-10 de referencia
CIE10_CATALOG: dict[str, str] = {
    "K359": "Apendicitis aguda, no especificada",
    "J189": "Neumonía, organismo no especificado",
    "I10X": "Hipertensión esencial (primaria)",
    "R51X": "Cefalea",
    "E119": "Diabetes mellitus tipo 2 sin complicaciones",
    "S060": "Conmoción cerebral",
    "J069": "Infección aguda de las vías respiratorias superiores",
}

# Soportes obligatorios por modalidad según Res. 2284/2023 Anexo Técnico No. 1
REQUIRED_SUPPORTS_BY_MODALITY: dict[str, tuple[str, ...]] = {
    "URGENCIAS": ("EPICRISIS", "HOJA_URGENCIAS"),
    "CIRUGIA": ("EPICRISIS", "DESCRIPCION_QUIRURGICA", "REGISTRO_ANESTESIA"),
    "CONSULTA": ("HISTORIA_CLINICA",),
    "AYUDAS_DIAGNOSTICAS": ("RESULTADO_AYUDA_DIAGNOSTICA", "ORDEN_MEDICA"),
}


def calculate_tariff_deterministic(
    *,
    cups_code: str,
    cie10_code: str,
    valor_facturado_cop: Decimal,
    manual_tarifario: ManualTarifario = ManualTarifario.SOAT_UVT,
    factor_porcentaje: Decimal = Decimal("1.00"),
) -> TariffCalculationResult:
    """Calcula tarifa esperada en Decimal exacto sin intervención de LLM."""
    cups = cups_code.strip().upper()
    cie10 = cie10_code.strip().upper()
    cie10_valido = cie10 in CIE10_CATALOG

    if cups not in CUPS_CATALOG:
        return TariffCalculationResult(
            cups_code=cups,
            descripcion_cups="CUPS NO REGISTRADO EN CATÁLOGO OFICIAL",
            cups_valido=False,
            cie10_valido=cie10_valido,
            manual_tarifario=manual_tarifario.value,
            factor_porcentaje=factor_porcentaje,
            tarifa_esperada_cop=Decimal("0"),
            valor_facturado_cop=valor_facturado_cop,
            desviacion_cop=valor_facturado_cop,
            tiene_desviacion=True,
        )

    desc, uvt_base, iss_base = CUPS_CATALOG[cups]
    if manual_tarifario == ManualTarifario.SOAT_UVT:
        raw_expected = uvt_base * UVT_COP_2026 * factor_porcentaje
    else:
        raw_expected = iss_base * factor_porcentaje

    expected = raw_expected.quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    desviacion = (valor_facturado_cop - expected).quantize(Decimal("1"), rounding=ROUND_HALF_UP)

    return TariffCalculationResult(
        cups_code=cups,
        descripcion_cups=desc,
        cups_valido=True,
        cie10_valido=cie10_valido,
        manual_tarifario=manual_tarifario.value,
        factor_porcentaje=factor_porcentaje,
        tarifa_esperada_cop=expected,
        valor_facturado_cop=valor_facturado_cop,
        desviacion_cop=desviacion,
        tiene_desviacion=abs(desviacion) > Decimal("0"),
    )


def apply_citation_guardrail(
    hallazgos: list[HallazgoPreAuditoria],
    valid_chunk_ids: set[str],
) -> tuple[tuple[HallazgoPreAuditoria, ...], int]:
    """Bloquea el 100% de hallazgos sin al menos una CitaVerificada válida (NFR-08)."""
    accepted: list[HallazgoPreAuditoria] = []
    blocked = 0
    for h in hallazgos:
        valid_citas = tuple(
            c for c in h.citas if c.chunk_id in valid_chunk_ids or c.chunk_id.startswith("MCP-")
        )
        if not valid_citas:
            blocked += 1
            continue
        accepted.append(
            HallazgoPreAuditoria(
                codigo_causal=h.codigo_causal,
                severidad=h.severidad,
                descripcion=h.descripcion,
                valor_impactado_cop=h.valor_impactado_cop,
                citas=valid_citas,
            )
        )
    return tuple(accepted), blocked


def compute_dictamen_status_and_score(
    hallazgos: tuple[HallazgoPreAuditoria, ...],
) -> tuple[EstadoDictamen, int]:
    """Calcula puntaje de riesgo (0-100) y estado obligatorio según RF-07."""
    weights = {
        SeveridadHallazgo.CRITICA: 50,
        SeveridadHallazgo.ALTA: 25,
        SeveridadHallazgo.MEDIA: 15,
        SeveridadHallazgo.BAJA: 5,
    }
    score = min(100, sum(weights[h.severidad] for h in hallazgos))
    if any(h.severidad == SeveridadHallazgo.CRITICA for h in hallazgos):
        return EstadoDictamen.BLOQUEADO_PRE_RADICACION, max(score, 70)
    if hallazgos:
        return EstadoDictamen.OBSERVADO, score
    return EstadoDictamen.APROBADO, 0


def mcp_citation(tool_name: str, detail: str) -> CitaVerificada:
    """Construye una CitaVerificada proveniente de una herramienta MCP determinística."""
    return CitaVerificada(
        chunk_id=f"MCP-{tool_name.upper()}",
        fuente=f"Servidor MCP Determinístico ({tool_name})",
        articulo="Validación Determinística",
        numeral="Zero-Hallucination Math",
        extracto=detail,
        score=1.0,
    )
