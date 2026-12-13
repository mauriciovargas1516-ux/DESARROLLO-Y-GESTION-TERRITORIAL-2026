# -*- coding: utf-8 -*-
from datetime import date, datetime, timedelta, timezone
import json
import os
from urllib.parse import quote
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
        "temario": "Eficiencia de mercados, instrumentos de financiamiento y estructura de capital."
    },
    {
        "id": "proy-p-03dic",
        "ramo": "proyectos",
        "ramo_label": "Evaluacion Integrada de Proyectos",
        "hito": "Prueba Evaluacion Social y Ambiental (RA2)",
        "fecha": "2026-12-03",
        "temario": "Externalidades, mercado internacional (desde Aeropuerto), Guia ejercicios 2 y 3, reciclaje/turismo, VET y Valor de Opcion."
    },
    {
        "id": "dgt-c4",
        "ramo": "territorial",
        "ramo_label": "Desarrollo y Gestion Territorial",
        "hito": "Control 4 - Unidad IV",
        "fecha": "2026-12-04",
        "temario": "Redes empresariales (Dini 2010), Cadenas de Valor (CEPAL) y UCINET."
    },
    {
        "id": "dgt-c6",
        "ramo": "territorial",
        "ramo_label": "Desarrollo y Gestion Territorial",
        "hito": "Control 6 (45 min) - Indices de Desarrollo, Convergencia y Figueroa & Herrero (2003)",
        "fecha": "2026-12-04",
        "temario": "Llevar 7 tablas limpias (sin anotaciones ni interpretaciones) + calculadora basica limpia. Vincular con Figueroa y Herrero (2003): pags. 47-49 (indice) y 43-44 / 53-55 (convergencia)."
    },
    {
        "id": "fin-ra3-t",
        "ramo": "finanzas",
        "ramo_label": "Finanzas Avanzadas",
        "hito": "Taller Proceso RA3 (60%)",
        "fecha": "2026-12-09",
        "temario": "Estructura de capital y modelos de Modigliani-Miller."
    },
    {
        "id": "dgt-ra2",
        "ramo": "territorial",
        "ramo_label": "Desarrollo y Gestion Territorial",
        "hito": "Poster (15%), Exposicion 8 min (20%) y Defensa Oral (65%)",
        "fecha": "2026-12-14",
        "temario": "Entrega digital hasta 9:59 hrs (77x110 cm). Exposicion 8 min y defensa oral de las 6 unidades. Version papel en Pabellon F al dia siguiente."
    },
    {
        "id": "dgt-papel-pab-f",
        "ramo": "territorial",
        "ramo_label": "Desarrollo y Gestion Territorial",
        "hito": "Publicacion Poster en Papel (Pabellon F)",
        "fecha": "2026-12-15",
        "temario": "Pegar version impresa 77x110 cm en pasillo Pabellon F (requisito obligatorio de producto)."
    },
    {
        "id": "proy-ra2",
        "ramo": "proyectos",
        "ramo_label": "Evaluacion Integrada de Proyectos",
        "hito": "Cierre RA2 (fecha referencial)",
        "fecha": "2026-12-18",
        "temario": "Economia abierta (Puente/Salmon), MCV, Hedonicos, MVC, Dixon/Barzev y SEIA."
    },
    {
        "id": "fin-ra3-p",
        "ramo": "finanzas",
        "ramo_label": "Finanzas Avanzadas",
        "hito": "Prueba Producto RA3 (40%)",
        "fecha": "2026-12-22",
        "temario": "Estructura de capital, M&M, politica de dividendos y recompra de acciones."
    }
]


def _hoy_chile() -> date:
    return datetime.now(TZ_CL).date()


def _generar_ics(eventos: list[dict]) -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lineas = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//ULagos//Calendario Hitos 2026//ES", "CALSCALE:GREGORIAN"]
    for ev in eventos:
        ini = date.fromisoformat(ev["fecha"])
        fin = ini + timedelta(days=1)
        lineas.extend([
            "BEGIN:VEVENT", f"UID:{ev['id']}@ulagos-2026", f"DTSTAMP:{stamp}",
            f"DTSTART;VALUE=DATE:{ini.strftime('%Y%m%d')}", f"DTEND;VALUE=DATE:{fin.strftime('%Y%m%d')}",
            f"SUMMARY:{ev['ramo_label']} - {ev['hito']}", f"DESCRIPTION:{ev['temario']}", "END:VEVENT",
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


def _cargar_indice_ra_local():
    ruta = os.path.join("apuntes_moodle", "INDICE_RA.json")
    if not os.path.exists(ruta):
        return None
    try:
        with open(ruta, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def render_barra_calendario(ramo_actual: str | None = None, expanded: bool = False) -> None:
    hoy = _hoy_chile()
    lista_base = [h for h in HITOS_2026 if ramo_actual is None or h["ramo"] == ramo_actual]
    pendientes = [h for h in lista_base if date.fromisoformat(h["fecha"]) >= hoy]
    proximo = min(pendientes, key=lambda h: h["fecha"]) if pendientes else None
    encabezado = (
        f"Calendario Academico | Proximo hito: {proximo['hito']} ({_etiqueta_dias((date.fromisoformat(proximo['fecha']) - hoy).days)})"
        if proximo else "Calendario Academico | Sin evaluaciones pendientes en este ramo"
    )
    with st.expander(encabezado, expanded=expanded):
        c1, c2 = st.columns([3, 1])
        ver_todos = c1.checkbox("Mostrar calendario completo del semestre (todos los ramos)", value=False, key=f"cal_todos_{ramo_actual or 'all'}")
        eventos = sorted(HITOS_2026 if ver_todos else lista_base, key=lambda h: h["fecha"])
        c2.download_button(
            "Exportar .ics",
            data=_generar_ics(eventos).encode("utf-8"),
            file_name=f"hitos_{'todos' if ver_todos else (ramo_actual or 'semestre')}_2026.ics",
            mime="text/calendar",
            use_container_width=True,
        )
        st.dataframe(
            [
                {
                    "Fecha": date.fromisoformat(ev["fecha"]).strftime("%d-%m-%Y"),
                    "Estado": _etiqueta_dias((date.fromisoformat(ev["fecha"]) - hoy).days),
                    "Ramo": ev["ramo_label"],
                    "Evaluacion": ev["hito"],
                    "Temario": ev["temario"],
                }
                for ev in eventos
            ],
            use_container_width=True,
            hide_index=True,
        )

        idx_ra = _cargar_indice_ra_local()
        if idx_ra and idx_ra.get("archivos"):
            resumen_ra = idx_ra.get("resumen_ra") or {}
            repo_nm = idx_ra.get("repo", "")
            st.markdown("---")
            etq_res = " · ".join(f"**{k}:** {v}" for k, v in sorted(resumen_ra.items()))
            st.markdown(f"**Apuntes clasificados por RA (Robot Moodle):** {etq_res}")
            opciones_ra = ["Todos"] + sorted(resumen_ra.keys())
            sel_ra = st.selectbox(
                "Filtrar material de estudio por RA:",
                options=opciones_ra,
                index=0,
                key=f"cal_ra_sel_{ramo_actual or 'all'}",
            )
            filas_ra = []
            for it in idx_ra["archivos"]:
                if sel_ra != "Todos" and it.get("ra") != sel_ra:
                    continue
                ruta_r = it.get("ruta_repo", "")
                url_gh = f"https://github.com/mauriciovargas1516-ux/{repo_nm}/blob/main/{quote(ruta_r)}" if repo_nm and ruta_r else ""
                info_s = str(it.get("tamano") or "")
                if it.get("paginas"):
                    info_s = f"{info_s} · {it['paginas']}p" if info_s else f"{it['paginas']}p"
                filas_ra.append({
                    "RA": it.get("ra", "General"),
                    "Archivo": it.get("archivo", ""),
                    "Modulo": it.get("modulo", "-"),
                    "Info": info_s or "-",
                    "Abrir": url_gh,
                })
            if filas_ra:
                st.dataframe(
                    filas_ra,
                    column_config={"Abrir": st.column_config.LinkColumn("GitHub")},
                    use_container_width=True,
                    hide_index=True,
                )
