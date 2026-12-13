"""Semilla normativa oficial (Res. 2284/2023, Ley 1438/2011 art. 57, Res. 2275/2023)."""

from __future__ import annotations

from datetime import date

from audita_ips.bc2_conocimiento.domain.models import NormativeChunk

DEFAULT_NORMATIVE_CHUNKS: tuple[NormativeChunk, ...] = (
    NormativeChunk(
        chunk_id="RES2284-ANEXO1-SOPORTES-URG",
        fuente="Resolución 2284 de 2023 (MinSalud)",
        articulo="Anexo Técnico No. 1",
        numeral="1.2 Urgencias",
        contenido=(
            "Para atenciones de urgencias son soportes obligatorios de la factura electrónica "
            "en salud: resumen de atención o epicrisis, hoja de atención de urgencias, "
            "resultado de ayudas diagnósticas y copia de autorización cuando aplique."
        ),
        vigencia_desde=date(2024, 1, 1),
        modalidades=("URGENCIAS",),
        codigos_glosa=("SO", "SO21", "SO34"),
    ),
    NormativeChunk(
        chunk_id="RES2284-ANEXO1-SOPORTES-CIR",
        fuente="Resolución 2284 de 2023 (MinSalud)",
        articulo="Anexo Técnico No. 1",
        numeral="1.3 Cirugía y Procedimientos Quirúrgicos",
        contenido=(
            "Todo procedimiento quirúrgico facturado debe incluir como soportes obligatorios: "
            "descripción quirúrgica, registro de anestesia, epicrisis y autorización previa "
            "del pagador salvo urgencia vital documentada."
        ),
        vigencia_desde=date(2024, 1, 1),
        modalidades=("CIRUGIA",),
        codigos_glosa=("SO", "SO01", "AU01"),
    ),
    NormativeChunk(
        chunk_id="RES2284-ANEXO1-SOPORTES-CONS",
        fuente="Resolución 2284 de 2023 (MinSalud)",
        articulo="Anexo Técnico No. 1",
        numeral="1.1 Consulta Externa",
        contenido=(
            "La consulta externa requiere soporte de historia clínica o resumen de atención "
            "con diagnóstico CIE-10 coherente con el código CUPS facturado y comprobante "
            "de prestación de servicio."
        ),
        vigencia_desde=date(2024, 1, 1),
        modalidades=("CONSULTA",),
        codigos_glosa=("SO", "PE01"),
    ),
    NormativeChunk(
        chunk_id="RES2284-MANUAL-GLOSAS-TA",
        fuente="Resolución 2284 de 2023 (MinSalud)",
        articulo="Anexo Técnico No. 3 — Manual Único de Devoluciones, Glosas y Respuestas",
        numeral="Código General TA (Tarifas)",
        contenido=(
            "Aplica glosa por Tarifas (TA) cuando existe diferencia entre los valores facturados "
            "por la IPS y los pactados en el Acuerdo de Voluntades vigente según manual SOAT en UVT "
            "o ISS 2001 con su porcentaje acordado."
        ),
        vigencia_desde=date(2024, 1, 1),
        modalidades=("CONSULTA", "URGENCIAS", "CIRUGIA", "AYUDAS_DIAGNOSTICAS"),
        codigos_glosa=("TA", "TA01", "TA02"),
    ),
    NormativeChunk(
        chunk_id="RES2284-MANUAL-GLOSAS-PE",
        fuente="Resolución 2284 de 2023 (MinSalud)",
        articulo="Anexo Técnico No. 3 — Manual Único de Devoluciones, Glosas y Respuestas",
        numeral="Código General PE (Pertinencia)",
        contenido=(
            "La glosa por Pertinencia (PE) procede cuando no existe coherencia clínica entre el "
            "diagnóstico principal CIE-10, la evolución clínica en epicrisis y el procedimiento CUPS "
            "o ayuda diagnóstica facturada."
        ),
        vigencia_desde=date(2024, 1, 1),
        modalidades=("CONSULTA", "URGENCIAS", "CIRUGIA", "AYUDAS_DIAGNOSTICAS"),
        codigos_glosa=("PE", "PE01", "PE02"),
    ),
    NormativeChunk(
        chunk_id="LEY1438-ART57-PLAZO-15D",
        fuente="Ley 1438 de 2011 / Decreto 441 de 2022",
        articulo="Artículo 57",
        numeral="Trámite de Glosas — 15 días hábiles",
        contenido=(
            "El prestador de servicios de salud (IPS) dispone de un término perentorio de quince (15) "
            "días hábiles siguientes a la recepción de la glosa para dar respuesta sustentada "
            "(aceptando RS01, aceptando parcialmente RS02 u objetando RS03). El silencio implica "
            "aceptación tácita de la glosa."
        ),
        vigencia_desde=date(2011, 1, 19),
        modalidades=("CONSULTA", "URGENCIAS", "CIRUGIA", "AYUDAS_DIAGNOSTICAS"),
        codigos_glosa=("RS01", "RS02", "RS03", "SO", "TA", "PE", "FA"),
    ),
    NormativeChunk(
        chunk_id="RES2275-2023-RIPS-JSON",
        fuente="Resolución 2275 de 2023 (MinSalud)",
        articulo="Artículo 4",
        numeral="Validación Única de RIPS JSON",
        contenido=(
            "El Registro Individual de Prestación de Servicios de Salud (RIPS) debe transmitirse "
            "en formato JSON estructurado como soporte obligatorio de la Factura Electrónica de Venta "
            "en salud, incluyendo códigos CUPS y CIE-10 vigentes y valores unitarios consistentes."
        ),
        vigencia_desde=date(2024, 4, 1),
        modalidades=("CONSULTA", "URGENCIAS", "CIRUGIA", "AYUDAS_DIAGNOSTICAS"),
        codigos_glosa=("FA", "SO"),
    ),
)
