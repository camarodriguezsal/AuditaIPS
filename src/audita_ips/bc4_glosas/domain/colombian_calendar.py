"""Motor determinístico mcp-co-calendar: 15 días hábiles colombianos (Ley Emiliani)."""

from __future__ import annotations

from datetime import date, timedelta

from audita_ips.bc4_glosas.domain.models import CalendarDeadlineResult, PrioridadSla


def _easter_sunday(year: int) -> date:
    """Algoritmo gregoriano exacto de Meeus/Jones/Butcher para Domingo de Pascua."""
    a = year % 19
    b = year // 100
    c = year % 100
    d = b // 4
    e = b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i = c // 4
    k = c % 4
    ell = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * ell) // 451
    month = (h + ell - 7 * m + 114) // 31
    day = ((h + ell - 7 * m + 114) % 31) + 1
    return date(year, month, day)


def _next_monday(d: date) -> date:
    """Ley 51 de 1983 (Ley Emiliani): traslada festivos al lunes siguiente si no caen lunes."""
    if d.weekday() == 0:
        return d
    return d + timedelta(days=(7 - d.weekday()))


def colombian_holidays(year: int) -> dict[date, str]:
    """Retorna el conjunto exacto de festivos oficiales de Colombia para un año dado."""
    easter = _easter_sunday(year)
    holidays: dict[date, str] = {
        # Fijos inamovibles
        date(year, 1, 1): "Año Nuevo",
        date(year, 5, 1): "Día del Trabajo",
        date(year, 7, 20): "Independencia de Colombia",
        date(year, 8, 7): "Batalla de Boyacá",
        date(year, 12, 8): "Inmaculada Concepción",
        date(year, 12, 25): "Navidad",
        # Relativos a Pascua inamovibles
        easter - timedelta(days=3): "Jueves Santo",
        easter - timedelta(days=2): "Viernes Santo",
        # Trasladables (Ley Emiliani)
        _next_monday(date(year, 1, 6)): "Reyes Magos",
        _next_monday(date(year, 3, 19)): "San José",
        _next_monday(date(year, 6, 29)): "San Pedro y San Pablo",
        _next_monday(date(year, 8, 15)): "Asunción de la Virgen",
        _next_monday(date(year, 10, 12)): "Día de la Raza",
        _next_monday(date(year, 11, 1)): "Todos los Santos",
        _next_monday(date(year, 11, 11)): "Independencia de Cartagena",
        _next_monday(easter + timedelta(days=39)): "Ascensión del Señor",
        _next_monday(easter + timedelta(days=60)): "Corpus Christi",
        _next_monday(easter + timedelta(days=68)): "Sagrado Corazón",
    }
    return holidays


def is_colombian_business_day(d: date) -> bool:
    """True si es lunes a viernes y no es festivo colombiano."""
    if d.weekday() >= 5:
        return False
    return d not in colombian_holidays(d.year)


def calculate_glosa_deadline(
    fecha_notificacion: date,
    *,
    business_days: int = 15,
    reference_date: date | None = None,
) -> CalendarDeadlineResult:
    """Calcula la fecha límite de 15 días hábiles colombianos y días restantes."""
    ref = reference_date or fecha_notificacion
    current = fecha_notificacion
    counted = 0
    holidays_crossed: list[str] = []

    while counted < business_days:
        current += timedelta(days=1)
        year_holidays = colombian_holidays(current.year)
        if current in year_holidays:
            holidays_crossed.append(f"{current.isoformat()} ({year_holidays[current]})")
            continue
        if current.weekday() < 5:
            counted += 1

    fecha_limite = current

    # Contar días hábiles restantes entre reference_date y fecha_limite
    if ref > fecha_limite:
        remaining = -_count_business_days_between(fecha_limite, ref)
    elif ref == fecha_limite:
        remaining = 0
    else:
        remaining = _count_business_days_between(ref, fecha_limite)

    if remaining < 0:
        prioridad = PrioridadSla.VENCIDA
    elif remaining <= 3:
        prioridad = PrioridadSla.CRITICA_SLA
    else:
        prioridad = PrioridadSla.NORMAL

    return CalendarDeadlineResult(
        fecha_notificacion=fecha_notificacion,
        fecha_limite_legal=fecha_limite,
        reference_date=ref,
        dias_habiles_restantes=remaining,
        prioridad_sla=prioridad,
        festivos_en_ventana=tuple(holidays_crossed),
    )


def _count_business_days_between(start: date, end: date) -> int:
    count = 0
    cursor = start
    while cursor < end:
        cursor += timedelta(days=1)
        if is_colombian_business_day(cursor):
            count += 1
    return count
