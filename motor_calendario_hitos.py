# -*- coding: utf-8 -*-
from datetime import date, datetime, timedelta, timezone
import streamlit as st

try:
    from zoneinfo import ZoneInfo
    TZ_CL = ZoneInfo("America/Santiago")
except Exception:
    TZ_CL = timezone(timedelta(hours=-3))

HITOS_2026 = [
    {
        "id": "fin-ra3-c",
        "ramo": "finanzas",
        "ramo_label": "Finanzas Avanzadas",
        "hito": "Control Proceso RA3 (30%)",
        "fecha": "2026-12-01",
        "temario": "Eficiencia de mercados, instrumentos de financiamiento y estructura de capital.",
    },
    {
        "id": "dgt-c4",
        "ramo": "territorial",
        "ramo_label": "Desarrollo y Gestion Territorial",
        "hito": "Control 4 - Unidad IV",
        "fecha": "2026-12-04",
        "temario": "Redes empresariales (Dini 2010), Cadenas de Valor (CEPAL) y UCINET.",
    },
    {
        "id": "fin-ra3-t",
        "ramo": "finanzas",
        "ramo_label": "Finanzas Avanzadas",
        "hito": "Taller Proceso RA3 (60%)",
        "fecha": "2026-12-09",
        "temario": "Estructura de capital y modelos de Modigliani-Miller.",
    },
    {
        "id": "dgt-ra2",
        "ramo": "territorial",
        "ramo_label": "Desarrollo y Gestion Territorial",
        "hito": "Cierre RA2 / Control 5 - U.V y U.VI",
        "fecha": "2026-12-14",
        "temario": "Ordenamiento Territorial (IP4, Guttman/Rondinelli, Aislamiento, PROT) y CRITIC.",
    },
    {
        "id": "proy-ra2",
        "ramo": "proyectos",
        "ramo_label": "Evaluacion Integrada de Proyectos",
        "hito": "Cierre RA2 (fecha referencial)",
        "fecha": "2026-12-18",
        "temario": "Economia abierta (Puente/Salmon), MCV, Hedonicos, MVC, Dixon/Barzev y SEIA.",
    },
    {
        "id": "fin-ra3-p",
        "ramo": "finanzas",
        "ramo_label": "Finanzas Avanzadas",
        "hito": "Prueba Producto RA3 (40%)",
        "fecha": "2026-12-22",
        "temario": "Estructura de capital, M&M, politica de dividendos y recompra de acciones.",
    },
]

def _hoy_chile() -> date:
    return datetime.now(TZ_CL).date()

def _generar_ics(eventos: list[dict]) -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lineas = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//ULagos//Calendario Hitos 2026//ES",
        "CALSCALE:GREGORIAN",
    ]
    for ev in eventos:
        ini = date.fromisoformat(ev["fecha"])
        fin = ini + timedelta(days=1)
        lineas.extend([
            "BEGIN:VEVENT",
            f"UID:{ev['id']}@ulagos-2026",
            f"DTSTAMP:{stamp}",
            f"DTSTART;VALUE=DATE:{ini.strftime('%Y%m%d')}",
            f"DTEND;VALUE=DATE:{fin.strftime('%Y%m%d')}",
            f"SUMMARY:{ev['ramo_label']} - {ev['hito']}",
            f"DESCRIPTION:{ev['temario']}",
            "END:VEVENT",
        ])
    lineas.append("END:VCALENDAR")
    return "\r\n".join(lineas) + "\r\n"

def _etiqueta_dias(delta: int) -> str:
    if delta < 0:
        return f"Finalizado hace {abs(delta)} d"
    if delta == 0:
        return "HOY"
    if delta == 1:
        return "Manana (1 dia)"
    return f"En {delta} dias"

def render_barra_calendario(ramo_actual: str | None = None, expanded: bool = False) -> None:
    hoy = _hoy_chile()
    lista_base = [h for h in HITOS_2026 if ramo_actual is None or h["ramo"] == ramo_actual]
    pendientes = [h for h in lista_base if date.fromisoformat(h["fecha"]) >= hoy]
    proximo = min(pendientes, key=lambda h: h["fecha"]) if pendientes else None

    if proximo:
        d_rest = (date.fromisoformat(proximo["fecha"]) - hoy).days
        encabezado = f"Calendario Academico | Proximo hito: {proximo['hito']} ({_etiqueta_dias(d_rest)})"
    else:
        encabezado = "Calendario Academico | Sin evaluaciones pendientes en este ramo"

    with st.expander(encabezado, expanded=expanded):
        c1, c2 = st.columns([3, 1])
        ver_todos = c1.checkbox(
            "Mostrar calendario completo del semestre (todos los ramos)",
            value=False,
            key=f"cal_todos_{ramo_actual or 'all'}",
        )
        eventos = sorted(HITOS_2026 if ver_todos else lista_base, key=lambda h: h["fecha"])
        c2.download_button(
            label="Exportar .ics",
            data=_generar_ics(eventos).encode("utf-8"),
            file_name=f"hitos_{'todos' if ver_todos else (ramo_actual or 'semestre')}_2026.ics",
            mime="text/calendar",
            use_container_width=True,
        )
        filas = [
            {
                "Fecha": date.fromisoformat(ev["fecha"]).strftime("%d-%m-%Y"),
                "Estado": _etiqueta_dias((date.fromisoformat(ev["fecha"]) - hoy).days),
                "Ramo": ev["ramo_label"],
                "Evaluacion": ev["hito"],
                "Temario": ev["temario"],
            }
            for ev in eventos
        ]
        st.dataframe(filas, use_container_width=True, hide_index=True)
