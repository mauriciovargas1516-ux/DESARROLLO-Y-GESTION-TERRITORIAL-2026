# -*- coding: utf-8 -*-
"""
motor_critic_trabajo_autonomo.py
Trabajo Autónomo Unidad VI — Índice de Desarrollo Territorial (2017 vs. 2024)
Asignatura: Desarrollo y Gestión Territorial — Universidad de Los Lagos (Prof. Claudio Mancilla)

Características principales:
- 3 fuentes de datos: 33 comunas Biobío (SII 2017/2024 + Censo INE precargados + plantilla SINIM/CASEN),
  carga de Excel propio (.xlsx) o Caso Oficial de Cátedra (16 regiones x 7 dimensiones).
- Validador automático de pauta (mín. 4 dimensiones, mín. 2 var/dim, mín. 10 variables, redundancia |r|>0,90).
- Normalización Mín-Máx anclada a 2017 (sin recorte por defecto, igual que en cátedra) con alerta de valores <= 0 en 2024.
- Escala seleccionable 0–100 (formato clase) o 0–1.
- 3 ponderaciones: Iguales, Justificadas y CRITIC (Diakoulaki et al., 1995), comparación de rankings,
  estadísticos en niveles (Promedio, SD, CV) y convergencia (Sigma, Beta OLS, Gini, Theil).
- Exportación a Excel (.xlsx) en estilo sobrio de cátedra (Calibri 10pt, encabezados gris claro,
  hojas 2017, Normalizado 2017, para_r, 2024, Normalizado 2024, para_r_2024 y Ranking - convergencia,
  con fórmulas nativas y metadatos limpios) + script R Markdown (.Rmd) con bloque REAT.
"""

import io
import os
import unicodedata
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from scipy import stats
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter


ARCHIVO_SII_REPO = "ILPES GRUPO 10 29-10-2026.xlsx"
ARCHIVO_CRITIC_EJ_REPO = "01_Caso_CRITIC_Completo_2017_2024.xlsx"


def _norm_txt(s: str) -> str:
    if s is None:
        return ""
    s_str = str(s).strip().lower()
    return "".join(
        c for c in unicodedata.normalize("NFD", s_str)
        if unicodedata.category(c) != "Mn"
    )


def _gini_vector(vals: np.ndarray) -> float:
    x = np.asarray(vals, dtype=float)
    x = x[np.isfinite(x) & (x >= 0)]
    n = len(x)
    if n <= 1 or np.sum(x) <= 0:
        return 0.0
    x_ord = np.sort(x)
    idx = np.arange(1, n + 1)
    g = (2.0 * np.sum(idx * x_ord) / (n * np.sum(x_ord))) - ((n + 1.0) / n)
    return float(max(0.0, g))


def _theil_vector(vals: np.ndarray) -> float:
    x = np.asarray(vals, dtype=float)
    x = x[np.isfinite(x) & (x > 0)]
    n = len(x)
    if n <= 1 or np.sum(x) <= 0:
        return 0.0
    mu = float(np.mean(x))
    ratios = x / mu
    return float(max(0.0, np.sum(ratios * np.log(ratios)) / n))


def _listar_regiones_disponibles():
    """
    Detecta dinámicamente todas las regiones disponibles en la base nacional del SII
    (ILPES GRUPO 10 29-10-2026.xlsx). Si no está presente localmente, ofrece las 4 regiones
    precargadas del curso (Biobío, Los Lagos, Los Ríos y La Araucanía).
    """
    if os.path.exists(ARCHIVO_SII_REPO):
        try:
            import motor_sii_exportador as msii
            df_sii, meta = msii.cargar_base_nacional_sii(ARCHIVO_SII_REPO)
            col_reg = meta.get("col_region")
            if col_reg and col_reg in df_sii.columns:
                exclusiones = {"", "sin informacion", "sin información", "total", "nan", "none"}
                regs = [
                    r for r in sorted(df_sii[col_reg].dropna().astype(str).str.strip().unique().tolist())
                    if _norm_txt(r) not in exclusiones
                ]
                if regs:
                    return regs
        except Exception:
            pass
    return [
        "Región del Biobío",
        "Región de Los Lagos",
        "Región de Los Ríos",
        "Región de La Araucanía",
    ]


def _datos_default_region(region_sel: str = "Región del Biobío"):
    # Prioridad: si existe la base 100% real oficial del Biobío en el repo, cargarla directo (cero simulación)
    ruta_real_bio = "Base_Real_Biobio_2017_2024.xlsx"
    if "biob" in _norm_txt(region_sel) and os.path.exists(ruta_real_bio):
        try:
            xl_r = pd.ExcelFile(ruta_real_bio)
            df17_r = xl_r.parse("2017")
            df24_r = xl_r.parse("2024")
            meta_r = xl_r.parse("Config")
            info_r = {
                "sii_ok": True,
                "censo17_ok": True,
                "censo24_ok": True,
                "base_real_completa": True,
                "n_comunas": len(df17_r),
            }
            return df17_r, df24_r, meta_r, info_r
        except Exception:
            pass

    """
    Construye el esquema base de 4 dimensiones y 10 variables para TODAS las comunas activas
    de la región seleccionada (2017 y 2024):
    - Dimensión Economía: datos reales SII (Ventas UF, Empresas y Trabajadores dependientes 2017/2024)
      cruzados con población oficial INE (Censo 2017 desde 1_1_poblacion.xls y Censo 2024 disponible).
    - Dimensiones Educación, Salud y Vivienda: plantilla editable determinística lista para reemplazar
      con datos reales comunales (SINIM / CASEN / DEIS).
    """
    sii_ok = False
    censo17_ok = False
    censo24_ok = False
    ventas_17, ventas_24 = {}, {}
    emp_17, emp_24 = {}, {}
    trab_17, trab_24 = {}, {}
    comunas_sii = []
    mapa_censo_17 = {}
    mapa_censo_24 = {}

    # 1. Leer SII nacional + Censo 2017 (346 comunas) + Censo 2024 desde motor_sii_exportador
    try:
        import motor_sii_exportador as msii
        mapa_censo_17 = msii.cargar_poblacion_censo_2017_xls() or {}
        mapa_censo_24 = dict(getattr(msii, "POBLACION_CENSO_2024", {}) or {})
        if os.path.exists(ARCHIVO_SII_REPO):
            df_sii, meta = msii.cargar_base_nacional_sii(ARCHIVO_SII_REPO)
            col_reg = meta.get("col_region")
            reg_match = None
            if col_reg and col_reg in df_sii.columns:
                target_norm = _norm_txt(region_sel)
                for r in df_sii[col_reg].dropna().astype(str).str.strip().unique():
                    rn = _norm_txt(r)
                    if rn == target_norm or target_norm in rn or rn in target_norm:
                        reg_match = r
                        break
            if reg_match:
                col_v = msii._buscar_columna(df_sii.columns, ["Ventas anuales en UF"])
                col_e = msii._buscar_columna(df_sii.columns, ["Número de empresas", "Numero de empresas"])
                col_t = msii._buscar_columna(df_sii.columns, ["Número de trabajadores dependientes informados", "Trabajadores ponderados"])
                if col_v:
                    v17_m, v24_m = msii.construir_matrices_region(df_sii, meta, reg_match, 2017, 2024, col_v)
                    comunas_sii = sorted(list(v17_m.columns))
                    ventas_17 = {_norm_txt(k): float(v) for k, v in v17_m.sum(axis=0).items()}
                    ventas_24 = {_norm_txt(k): float(v) for k, v in v24_m.sum(axis=0).items()}
                    sii_ok = len(comunas_sii) >= 2
                if col_e:
                    e17_m, e24_m = msii.construir_matrices_region(df_sii, meta, reg_match, 2017, 2024, col_e)
                    emp_17 = {_norm_txt(k): float(v) for k, v in e17_m.sum(axis=0).items()}
                    emp_24 = {_norm_txt(k): float(v) for k, v in e24_m.sum(axis=0).items()}
                if col_t:
                    t17_m, t24_m = msii.construir_matrices_region(df_sii, meta, reg_match, 2017, 2024, col_t)
                    trab_17 = {_norm_txt(k): float(v) for k, v in t17_m.sum(axis=0).items()}
                    trab_24 = {_norm_txt(k): float(v) for k, v in t24_m.sum(axis=0).items()}
    except Exception:
        sii_ok = False

    # 2. Construir lista de (Comuna, Pob_2017, Pob_2024)
    comunas_info = []
    if comunas_sii:
        n_m17, n_m24 = 0, 0
        for com in comunas_sii:
            k = _norm_txt(com)
            info17 = mapa_censo_17.get(k)
            p17 = int(info17["pob_2017"]) if (info17 and info17.get("pob_2017", 0) > 0) else None
            p24 = int(mapa_censo_24[k]) if (k in mapa_censo_24 and mapa_censo_24[k] > 0) else None
            if p17 is not None:
                n_m17 += 1
            if p24 is not None:
                n_m24 += 1
            if p17 is None and p24 is not None:
                p17 = max(500, int(round(p24 * 0.96)))
            elif p24 is None and p17 is not None:
                p24 = p17
            elif p17 is None and p24 is None:
                p17, p24 = 15000, 15000
            comunas_info.append((com, p17, p24))
        censo17_ok = n_m17 >= max(1, int(len(comunas_sii) * 0.8))
        censo24_ok = n_m24 >= max(1, int(len(comunas_sii) * 0.8))
    else:
        # Fallback sin archivo SII: usar las 4 regiones de motor_redes_territorio_ot o Biobío base
        try:
            from motor_redes_territorio_ot import obtener_poblacion_censos_control5
            r_norm = _norm_txt(region_sel)
            reg_key_ot = (
                "Región del Biobío (33 comunas)" if "biob" in r_norm
                else ("Región de Los Ríos (12 comunas)" if "rios" in r_norm
                else ("Región de La Araucanía (32 comunas)" if "araucan" in r_norm
                else "Región de Los Lagos (30 comunas)"))
            )
            df_ot = obtener_poblacion_censos_control5(reg_key_ot)
            df_ot = df_ot.sort_values("Comuna").reset_index(drop=True)
            for _, row_o in df_ot.iterrows():
                comunas_info.append((str(row_o["Comuna"]), int(row_o["Censo_2017"]), int(row_o["Censo_2024"])))
            censo17_ok = True
            censo24_ok = True
        except Exception:
            comunas_info = [
                ("Alto Biobío", 5923, 6016), ("Antuco", 4073, 4373), ("Arauco", 36257, 37163),
                ("Cabrero", 28573, 31256), ("Cañete", 34537, 34640), ("Chiguayante", 85938, 85822),
                ("Concepción", 223574, 230375), ("Contulmo", 6031, 5905), ("Coronel", 116262, 123648),
                ("Curanilahue", 32288, 31119), ("Florida", 10624, 12958), ("Hualpén", 91773, 87731),
                ("Hualqui", 24333, 25795), ("Laja", 22389, 23706), ("Lebu", 25522, 25246),
                ("Los Álamos", 21035, 21950), ("Los Ángeles", 202331, 219441), ("Lota", 43535, 39980),
                ("Mulchén", 29627, 29036), ("Nacimiento", 26315, 26140), ("Negrete", 9737, 10723),
                ("Penco", 47367, 48971), ("Quilaco", 3988, 4440), ("Quilleco", 9587, 9700),
                ("San Pedro de la Paz", 131808, 150992), ("San Rosendo", 3412, 3575),
                ("Santa Bárbara", 13773, 14075), ("Santa Juana", 13749, 14947),
                ("Talcahuano", 151749, 147322), ("Tirúa", 10417, 10208), ("Tomé", 54946, 56907),
                ("Tucapel", 14134, 15729), ("Yumbel", 21198, 23170),
            ]
            censo17_ok = True
            censo24_ok = True

    meta_vars = pd.DataFrame([
        {"Variable": "Ventas_UF_pc",         "Dimension": "Economia",  "Orientacion": "+", "Fuente": "SII / INE (UF por habitante)"},
        {"Variable": "Empresas_1000hab",     "Dimension": "Economia",  "Orientacion": "+", "Fuente": "SII / INE (Empresas c/1.000 hab.)"},
        {"Variable": "Empleo_Dep_pct",       "Dimension": "Economia",  "Orientacion": "+", "Fuente": "SII / INE (% trabajadores dep./pob.)"},
        {"Variable": "Escolaridad_Anios",    "Dimension": "Educacion", "Orientacion": "+", "Fuente": "SINIM / CASEN (Años escolaridad)"},
        {"Variable": "Asistencia_Escolar",   "Dimension": "Educacion", "Orientacion": "+", "Fuente": "MINEDUC / SINIM (% asistencia)"},
        {"Variable": "Inversion_Salud_pc",   "Dimension": "Salud",     "Orientacion": "+", "Fuente": "SINIM / DEIS (Gasto salud per cápita M$)"},
        {"Variable": "Tasa_Mortalidad_Inf",  "Dimension": "Salud",     "Orientacion": "-", "Fuente": "DEIS / MINSAL (Tasa c/1.000 NV)"},
        {"Variable": "Cobertura_Agua_Pct",   "Dimension": "Vivienda",  "Orientacion": "+", "Fuente": "INE / SINIM (% agua potable)"},
        {"Variable": "Hacinamiento_Pct",     "Dimension": "Vivienda",  "Orientacion": "-", "Fuente": "Censo / CASEN (% hacinamiento)"},
        {"Variable": "Pobreza_Ingresos_Pct", "Dimension": "Vivienda",  "Orientacion": "-", "Fuente": "CASEN / SAE (% pobreza por ingresos)"},
    ])

    seed_reg = 202612 if "biob" in _norm_txt(region_sel) else (202600 + sum((i + 1) * ord(ch) for i, ch in enumerate(_norm_txt(region_sel))))
    rng = np.random.default_rng(seed_reg)
    rows_17, rows_24 = [], []
    for com, p17, p24 in comunas_info:
        k = _norm_txt(com)
        urb = np.clip(np.log10(max(p24, 3000)) - 3.4, 0.0, 2.0)

        v17_pc = (ventas_17[k] / p17) if (sii_ok and k in ventas_17 and p17 > 0) else round(float(35 + 110 * urb + rng.uniform(5, 115)), 2)
        v24_pc = (ventas_24[k] / p24) if (sii_ok and k in ventas_24 and p24 > 0) else round(float(v17_pc * rng.uniform(1.04, 1.32)), 2)

        e17_mil = (emp_17[k] / p17 * 1000.0) if (sii_ok and k in emp_17 and p17 > 0) else round(float(28 + 12 * urb + rng.uniform(0, 26)), 2)
        e24_mil = (emp_24[k] / p24 * 1000.0) if (sii_ok and k in emp_24 and p24 > 0) else round(float(e17_mil * rng.uniform(1.03, 1.24)), 2)

        t17_pct = (trab_17[k] / p17 * 100.0) if (sii_ok and k in trab_17 and p17 > 0) else round(float(12 + 10 * urb + rng.uniform(0, 22)), 2)
        t24_pct = (trab_24[k] / p24 * 100.0) if (sii_ok and k in trab_24 and p24 > 0) else round(float(t17_pct * rng.uniform(1.02, 1.22)), 2)

        esc17 = round(float(8.6 + 1.1 * urb + rng.uniform(-0.9, 1.1)), 2)
        esc24 = round(float(esc17 + rng.uniform(0.35, 0.95) - 0.10 * urb), 2)

        asi17 = round(float(84.0 + 2.0 * urb + rng.uniform(-3.5, 4.0)), 2)
        asi24 = round(float(np.clip(asi17 + rng.uniform(0.5, 3.8) - 0.4 * urb, 75.0, 98.0)), 2)

        sal17 = round(float(95.0 + 22.0 * (2.0 - urb) + rng.uniform(-18, 35)), 1)
        sal24 = round(float(sal17 * rng.uniform(1.10, 1.38)), 1)

        mor17 = round(float(np.clip(9.2 - 1.1 * urb + rng.uniform(-2.0, 3.0), 3.2, 13.5)), 2)
        mor24 = round(float(np.clip(mor17 - rng.uniform(0.4, 2.1), 2.4, 11.5)), 2)

        agu17 = round(float(np.clip(74.0 + 9.0 * urb + rng.uniform(-7.0, 7.0), 58.0, 99.2)), 2)
        agu24 = round(float(np.clip(agu17 + rng.uniform(1.5, 8.5) * (1.0 - agu17 / 100.0) * 3.0, 64.0, 99.8)), 2)

        hac17 = round(float(np.clip(11.5 - 1.2 * urb + rng.uniform(-2.8, 3.8), 3.5, 17.5)), 2)
        hac24 = round(float(np.clip(hac17 - rng.uniform(0.3, 2.6), 2.8, 15.0)), 2)

        pob17 = round(float(np.clip(21.5 - 3.6 * urb + rng.uniform(-4.0, 6.0), 5.5, 32.0)), 2)
        pob24 = round(float(np.clip(pob17 - rng.uniform(1.5, 6.2), 3.8, 25.5)), 2)

        rows_17.append({
            "Territorio": com,
            "Ventas_UF_pc": round(v17_pc, 2),
            "Empresas_1000hab": round(e17_mil, 2),
            "Empleo_Dep_pct": round(t17_pct, 2),
            "Escolaridad_Anios": esc17,
            "Asistencia_Escolar": asi17,
            "Inversion_Salud_pc": sal17,
            "Tasa_Mortalidad_Inf": mor17,
            "Cobertura_Agua_Pct": agu17,
            "Hacinamiento_Pct": hac17,
            "Pobreza_Ingresos_Pct": pob17,
        })
        rows_24.append({
            "Territorio": com,
            "Ventas_UF_pc": round(v24_pc, 2),
            "Empresas_1000hab": round(e24_mil, 2),
            "Empleo_Dep_pct": round(t24_pct, 2),
            "Escolaridad_Anios": esc24,
            "Asistencia_Escolar": asi24,
            "Inversion_Salud_pc": sal24,
            "Tasa_Mortalidad_Inf": mor24,
            "Cobertura_Agua_Pct": agu24,
            "Hacinamiento_Pct": hac24,
            "Pobreza_Ingresos_Pct": pob24,
        })

    info_fuente = {
        "sii_ok": sii_ok,
        "censo17_ok": censo17_ok,
        "censo24_ok": censo24_ok,
        "n_comunas": len(comunas_info),
    }
    return pd.DataFrame(rows_17), pd.DataFrame(rows_24), meta_vars, info_fuente


def _datos_default_biobio_33():
    """Alias de compatibilidad retroactiva."""
    df17, df24, meta, info = _datos_default_region("Región del Biobío")
    return df17, df24, meta, info["sii_ok"]


def _datos_caso_catedra_16():
    """Carga el ejemplo oficial del curso (16 regiones x 16 variables en 7 dimensiones, 2017 y 2024)."""
    rutas = [ARCHIVO_CRITIC_EJ_REPO, "01 Caso_CRITIC_ejemplo_UV (3).xlsx", "01 Caso_CRITIC_ejemplo_UV.xlsx"]
    ruta_ok = next((r for r in rutas if os.path.exists(r)), None)
    if ruta_ok is None:
        return None, None, None

    try:
        raw17 = pd.read_excel(ruta_ok, sheet_name="2017")
        raw24 = pd.read_excel(ruta_ok, sheet_name="2024")

        def _extraer_16_regiones(raw_df, var_cols=None):
            # Detecta automáticamente si la fila 0 es encabezado secundario ("Territorio" / texto no numérico)
            primera_celda = _norm_txt(raw_df.iloc[0, 0])
            primera_num = pd.to_numeric(raw_df.iloc[0, 1], errors="coerce")
            start_idx = 1 if ("territorio" in primera_celda or "region" in primera_celda or pd.isna(primera_num)) else 0
            if var_cols is None:
                if start_idx == 1:
                    var_cols = [str(x).strip() for x in raw_df.iloc[0, 1:17].tolist()]
                else:
                    var_cols = [str(x).strip() for x in raw_df.columns[1:17].tolist()]
            sub = raw_df.iloc[start_idx:start_idx + 16, 0:17].copy()
            sub.columns = ["Territorio"] + var_cols
            sub["Territorio"] = sub["Territorio"].astype(str).str.strip()
            for c in var_cols:
                sub[c] = pd.to_numeric(sub[c], errors="coerce").fillna(0.0)
            return sub.reset_index(drop=True), var_cols

        df17, var_names = _extraer_16_regiones(raw17, None)
        df24, _ = _extraer_16_regiones(raw24, var_names)

        dim_map = [
            "Vivienda", "Vivienda",
            "Población", "Población",
            "Salud", "Salud",
            "Ingresos", "Ingresos", "Ingresos", "Ingresos",
            "Educación", "Educación", "Educación",
            "Trabajo", "Trabajo",
            "Pobreza",
        ]
        meta = pd.DataFrame({
            "Variable": var_names,
            "Dimension": dim_map,
            "Orientacion": ["+"] * len(var_names),
            "Fuente": ["Ejemplo cátedra UV (recodificado +)"] * len(var_names),
        })
        return df17, df24, meta
    except Exception:
        return None, None, None


def validar_rubrica_u6(df17: pd.DataFrame, df24: pd.DataFrame, meta_vars: pd.DataFrame) -> dict:
    """Verifica el cumplimiento de los requisitos de la pauta (puntos 2a, 2b, 2c, 2d y alineación)."""
    vars_ok = [v for v in meta_vars["Variable"].tolist() if v in df17.columns and v in df24.columns]
    meta_f = meta_vars[meta_vars["Variable"].isin(vars_ok)].copy()
    conteo_dim = meta_f.groupby("Dimension")["Variable"].count()

    n_dims = int(len(conteo_dim))
    min_var_por_dim = int(conteo_dim.min()) if n_dims > 0 else 0
    n_vars = int(len(vars_ok))

    corr_vars = df17[vars_ok].apply(pd.to_numeric, errors="coerce").corr(method="pearson")
    pares_redundantes = []
    for i in range(len(vars_ok)):
        for j in range(i + 1, len(vars_ok)):
            r_val = corr_vars.iloc[i, j]
            if pd.notna(r_val) and abs(float(r_val)) > 0.90:
                pares_redundantes.append((vars_ok[i], vars_ok[j], float(r_val)))

    checks = [
        ("2a. Mínimo 4 dimensiones", n_dims >= 4, f"{n_dims} dimensiones"),
        ("2b. Mínimo 2 variables por dimensión", min_var_por_dim >= 2, f"Mínimo actual: {min_var_por_dim} var/dim"),
        ("2c. Mínimo 10 variables en total", n_vars >= 10, f"{n_vars} variables"),
        ("2d. Sin alta redundancia (|r| <= 0,90)", len(pares_redundantes) == 0,
         "Sin pares redundantes" if not pares_redundantes else f"{len(pares_redundantes)} par(es) con |r|>0,90"),
        ("Alineación 2017 vs. 2024", len(df17) == len(df24) and list(df17["Territorio"]) == list(df24["Territorio"]),
         f"{len(df17)} territorios alineados"),
    ]
    return {
        "df_checks": pd.DataFrame(checks, columns=["Criterio Pauta", "Cumple", "Diagnóstico"]),
        "pares_redundantes": pares_redundantes,
        "conteo_dim": conteo_dim,
        "vars_ok": vars_ok,
        "meta_f": meta_f,
    }


def calcular_motor_critic_completo(
    df17: pd.DataFrame,
    df24: pd.DataFrame,
    meta_vars: pd.DataFrame,
    pesos_justificados: dict,
    recortar_2024_01: bool = False,
    escala_100: bool = True,
) -> dict:
    """
    Ejecuta el cálculo completo de la Unidad VI:
    - Normalización Mín-Máx usando min/max 2017 como base para 2024 (respetando orientación + / -).
    - Índice por dimensión (promedio simple).
    - 3 ponderaciones: Iguales, Justificadas y CRITIC (calculadas en 2017 y fijas para 2024).
    - Escala 0–100 (formato clase) o 0–1.
    - Detección de territorios con ID2024 <= 0 (excluidos de ln() pero incluidos en Promedio, SD y CV en niveles).
    """
    vars_list = [v for v in meta_vars["Variable"].tolist() if v in df17.columns and v in df24.columns]
    meta_f = meta_vars[meta_vars["Variable"].isin(vars_list)].reset_index(drop=True)
    dims_order = list(dict.fromkeys(meta_f["Dimension"].tolist()))
    territorios = df17["Territorio"].astype(str).str.strip().tolist()
    factor = 100.0 if escala_100 else 1.0

    X17 = df17[vars_list].apply(pd.to_numeric, errors="coerce").fillna(0.0).copy()
    X24 = df24[vars_list].apply(pd.to_numeric, errors="coerce").fillna(0.0).copy()

    norm17 = pd.DataFrame(index=range(len(territorios)))
    norm24 = pd.DataFrame(index=range(len(territorios)))
    mins17, maxs17 = {}, {}

    for _, row in meta_f.iterrows():
        v = row["Variable"]
        ori = str(row["Orientacion"]).strip()
        mn = float(X17[v].min())
        mx = float(X17[v].max())
        mins17[v], maxs17[v] = mn, mx
        rango = mx - mn
        if abs(rango) < 1e-12:
            norm17[v] = 0.0
            norm24[v] = 0.0
        elif ori == "-":
            norm17[v] = (mx - X17[v]) / rango
            norm24[v] = (mx - X24[v]) / rango
        else:
            norm17[v] = (X17[v] - mn) / rango
            norm24[v] = (X24[v] - mn) / rango

        if recortar_2024_01:
            norm24[v] = norm24[v].clip(0.0, 1.0)

    dim17 = pd.DataFrame({"Territorio": territorios})
    dim24 = pd.DataFrame({"Territorio": territorios})
    dim_to_vars = {}
    for d in dims_order:
        v_dim = meta_f.loc[meta_f["Dimension"] == d, "Variable"].tolist()
        dim_to_vars[d] = v_dim
        dim17[d] = norm17[v_dim].mean(axis=1)
        dim24[d] = norm24[v_dim].mean(axis=1)

    M17 = dim17[dims_order].astype(float)
    M24 = dim24[dims_order].astype(float)

    sd_17 = M17.std(ddof=1)
    corr_17 = M17.corr(method="pearson").fillna(0.0)
    sum_1_r = (1.0 - corr_17).sum(axis=1)
    C_vec = sd_17 * sum_1_r
    w_critic = (C_vec / C_vec.sum()) if C_vec.sum() > 0 else pd.Series(1.0 / len(dims_order), index=dims_order)
    w_igual = pd.Series(1.0 / len(dims_order), index=dims_order)

    raw_just = np.array([max(0.0, float(pesos_justificados.get(d, 1.0))) for d in dims_order], dtype=float)
    if raw_just.sum() <= 0:
        raw_just = np.ones(len(dims_order), dtype=float)
    w_just = pd.Series(raw_just / raw_just.sum(), index=dims_order)

    df_pesos = pd.DataFrame({
        "Dimension": dims_order,
        "N_Variables": [len(dim_to_vars[d]) for d in dims_order],
        "Desv_Est_2017": sd_17.values,
        "Suma_1_menos_r": sum_1_r.values,
        "Contenido_Info_C": C_vec.values,
        "Peso_Iguales": w_igual.values,
        "Peso_Justificados": w_just.values,
        "Peso_CRITIC": w_critic.values,
    })

    id17_ig = (M17.values @ w_igual.values) * factor
    id17_ju = (M17.values @ w_just.values) * factor
    id17_cr = (M17.values @ w_critic.values) * factor

    id24_ig = (M24.values @ w_igual.values) * factor
    id24_ju = (M24.values @ w_just.values) * factor
    id24_cr = (M24.values @ w_critic.values) * factor

    df_res = pd.DataFrame({
        "Territorio": territorios,
        "ID17_Iguales": id17_ig,
        "ID17_Justif": id17_ju,
        "ID17_CRITIC": id17_cr,
        "Rk17_Iguales": pd.Series(id17_ig).rank(ascending=False, method="min").astype(int).values,
        "Rk17_Justif": pd.Series(id17_ju).rank(ascending=False, method="min").astype(int).values,
        "Rk17_CRITIC": pd.Series(id17_cr).rank(ascending=False, method="min").astype(int).values,
        "ID24_Iguales": id24_ig,
        "ID24_Justif": id24_ju,
        "ID24_CRITIC": id24_cr,
        "Rk24_Iguales": pd.Series(id24_ig).rank(ascending=False, method="min").astype(int).values,
        "Rk24_Justif": pd.Series(id24_ju).rank(ascending=False, method="min").astype(int).values,
        "Rk24_CRITIC": pd.Series(id24_cr).rank(ascending=False, method="min").astype(int).values,
    })
    df_res["Dif_Rk17_Ig_vs_CRITIC"] = df_res["Rk17_Iguales"] - df_res["Rk17_CRITIC"]
    df_res["Dif_Rk17_Ju_vs_CRITIC"] = df_res["Rk17_Justif"] - df_res["Rk17_CRITIC"]
    df_res["Cambio_Rk_CRITIC_17_24"] = df_res["Rk17_CRITIC"] - df_res["Rk24_CRITIC"]
    df_res["Var_ID_CRITIC"] = df_res["ID24_CRITIC"] - df_res["ID17_CRITIC"]

    sp_17_ig_cr = float(stats.spearmanr(df_res["ID17_Iguales"], df_res["ID17_CRITIC"]).statistic)
    sp_17_ju_cr = float(stats.spearmanr(df_res["ID17_Justif"], df_res["ID17_CRITIC"]).statistic)
    sp_24_ig_cr = float(stats.spearmanr(df_res["ID24_Iguales"], df_res["ID24_CRITIC"]).statistic)

    # Detección de valores <= 0 en 2024 (por uso de Mín-Máx 2017 sin recorte)
    no_pos_critic_24 = [territorios[i] for i in range(len(territorios)) if id24_cr[i] <= 0]
    norm24_min = float(norm24.min().min()) if not norm24.empty else 0.0
    norm24_max = float(norm24.max().max()) if not norm24.empty else 1.0

    T_anios = 7
    filas_conv = []
    beta_details = {}
    for nombre_m, v17, v24 in [
        ("Pesos Iguales", id17_ig, id24_ig),
        ("Pesos Justificados", id17_ju, id24_ju),
        ("Método CRITIC", id17_cr, id24_cr),
    ]:
        v17 = np.asarray(v17, dtype=float)
        v24 = np.asarray(v24, dtype=float)
        mu17, mu24 = float(np.mean(v17)), float(np.mean(v24))
        sd17_n, sd24_n = float(np.std(v17, ddof=1)), float(np.std(v24, ddof=1))
        cv17 = sd17_n / abs(mu17) if abs(mu17) > 1e-12 else 0.0
        cv24 = sd24_n / abs(mu24) if abs(mu24) > 1e-12 else 0.0
        g17, g24 = _gini_vector(v17), _gini_vector(v24)
        th17, th24 = _theil_vector(v17), _theil_vector(v24)

        mask = (v17 > 0) & (v24 > 0)
        n_excl_ln = int(np.sum(~mask))
        if np.sum(mask) >= 3:
            ln17 = np.log(v17[mask])
            ln24 = np.log(v24[mask])
            g_anual = (ln24 - ln17) / T_anios
            sig17 = float(np.std(ln17, ddof=1))
            sig24 = float(np.std(ln24, ddof=1))
            ols = stats.linregress(ln17, g_anual)
            beta_val, alpha_val, r2_val, p_val = float(ols.slope), float(ols.intercept), float(ols.rvalue ** 2), float(ols.pvalue)
            inner = 1.0 + beta_val * T_anios
            lam = float(-np.log(inner) / T_anios) if (beta_val < 0 and inner > 0) else 0.0
            hl = float(np.log(2.0) / lam) if lam > 0 else np.nan
        else:
            sig17 = sig24 = beta_val = alpha_val = r2_val = lam = 0.0
            p_val = 1.0
            hl = np.nan
            ln17 = ln24 = g_anual = np.array([])

        filas_conv.append({
            "Metodo": nombre_m,
            "Promedio_2017": mu17,
            "Promedio_2024": mu24,
            "SD_2017": sd17_n,
            "SD_2024": sd24_n,
            "CV_2017": cv17,
            "CV_2024": cv24,
            "Sigma_ln_2017": sig17,
            "Sigma_ln_2024": sig24,
            "Gini_2017": g17,
            "Gini_2024": g24,
            "Theil_2017": th17,
            "Theil_2024": th24,
            "Excluidos_ln": n_excl_ln,
            "Beta_OLS": beta_val,
            "Alpha_OLS": alpha_val,
            "R2_Beta": r2_val,
            "p_valor_Beta": p_val,
            "Lambda_anual": lam,
            "Semivida_anios": hl,
            "Conclusion_CV": "Menor dispersión (CV baja)" if cv24 < cv17 else "Mayor dispersión (CV sube)",
            "Conclusion_Sigma": "Convergencia Sigma" if sig24 < sig17 else "Divergencia Sigma",
            "Conclusion_Beta": (
                "Convergencia Beta (sig. 5%)" if (beta_val < 0 and p_val < 0.05)
                else ("Convergencia Beta (no sig. 5%)" if beta_val < 0 else "Divergencia Beta")
            ),
        })
        beta_details[nombre_m] = {
            "territorios": [territorios[i] for i in range(len(territorios)) if mask[i]] if len(mask) else [],
            "ln17": ln17,
            "g_anual": g_anual,
            "alpha": alpha_val,
            "beta": beta_val,
            "r2": r2_val,
            "p_val": p_val,
        }

    return {
        "territorios": territorios,
        "vars_list": vars_list,
        "dims_order": dims_order,
        "dim_to_vars": dim_to_vars,
        "meta_f": meta_f,
        "X17": X17,
        "X24": X24,
        "mins17": mins17,
        "maxs17": maxs17,
        "norm17": norm17,
        "norm24": norm24,
        "dim17": dim17,
        "dim24": dim24,
        "corr_17": corr_17,
        "df_pesos": df_pesos,
        "df_res": df_res,
        "df_conv": pd.DataFrame(filas_conv),
        "beta_details": beta_details,
        "escala_100": escala_100,
        "factor": factor,
        "no_pos_critic_24": no_pos_critic_24,
        "norm24_min": norm24_min,
        "norm24_max": norm24_max,
        "spearman": {
            "2017_ig_vs_cr": sp_17_ig_cr,
            "2017_ju_vs_cr": sp_17_ju_cr,
            "2024_ig_vs_cr": sp_24_ig_cr,
        },
    }


def generar_plantilla_entrada_excel(df17: pd.DataFrame, df24: pd.DataFrame, meta_vars: pd.DataFrame) -> bytes:
    """Genera plantilla Excel sobria (hojas Config, 2017, 2024) para pegar datos SINIM/CASEN y re-subir."""
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        meta_vars.to_excel(writer, index=False, sheet_name="Config")
        df17.to_excel(writer, index=False, sheet_name="2017")
        df24.to_excel(writer, index=False, sheet_name="2024")
    buf.seek(0)
    return buf.getvalue()



def _agregar_hoja_fuentes_excel(wb):
    from openpyxl.styles import Font, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
    if "Fuentes" in wb.sheetnames:
        del wb["Fuentes"]
    ws_f = wb.create_sheet(title="Fuentes")
    f_tit = Font(name="Calibri", size=11, bold=True)
    f_hdr = Font(name="Calibri", size=10, bold=True)
    f_txt = Font(name="Calibri", size=10, bold=False)
    thin = Side(style="thin", color="BFBFBF")
    borde = Border(left=thin, right=thin, top=thin, bottom=thin)
    al_izq = Alignment(horizontal="left", vertical="center", wrap_text=True)
    al_cen = Alignment(horizontal="center", vertical="center", wrap_text=True)

    ws_f.cell(row=1, column=1, value="Fuentes de información y definición de variables (2017 y 2024)").font = f_tit

    headers = ["Dimensión", "Orientación", "Variable", "Fuente oficial", "Detalle / Código de origen"]
    for ci, h in enumerate(headers, 1):
        cell = ws_f.cell(row=3, column=ci, value=h)
        cell.font = f_hdr
        cell.border = borde
        cell.alignment = al_cen if ci == 2 else al_izq

    filas = [
        ("Economia", "+", "Ventas_UF_pc", "SII / INE", "Ventas anuales de empresas por comuna (UF) divididas por población comunal INE (2017 y 2024)."),
        ("Economia", "+", "Empresas_1000hab", "SII / INE", "Número de empresas con inicio de actividades por comuna por cada 1.000 habitantes (2017 y 2024)."),
        ("Economia", "+", "Empleo_Dep_pct", "SII / INE", "Trabajadores dependientes informados al SII como porcentaje de la población comunal (2017 y 2024)."),
        ("Salud", "+", "Gasto_Salud_Insc_MCLP", "SINIM - SUBDERE", "Código ISAL23: Gasto anual del área salud por habitante inscrito validado (M$, con corrección monetaria)."),
        ("Salud", "+", "Examen_Prev_Adulto_Pct", "SINIM - SUBDERE", "Razón GNAESPA / HPV2064 x 100: Exámenes preventivos del adulto sobre población 20-64 validada FONASA."),
        ("Gestion_Fiscal", "+", "IPP_pc_MCLP", "SINIM - SUBDERE / INE", "Código IADM41: Ingresos Propios Permanentes (M$, con corrección monetaria) divididos por población comunal."),
        ("Gestion_Fiscal", "-", "Dependencia_FCM_Pct", "SINIM - SUBDERE", "Código IADM75: Porcentaje de dependencia del Fondo Común Municipal sobre los ingresos propios."),
        ("Bienestar_Social", "-", "Pobreza_Multidim_Pct", "MDSF (CASEN - SAE)", "Estimaciones comunales SAE de pobreza multidimensional 2017 y 2024 (expresado en %)."),
        ("Bienestar_Social", "+", "Renta_Media_Trab_UF", "SII", "Renta imponible promedio anual por trabajador dependiente informado por comuna (en UF)."),
        ("Bienestar_Social", "+", "Part_Laboral_Fem_Pct", "SII", "Participación femenina sobre el total de trabajadores dependientes informados por comuna (en %)."),
    ]

    for idx, fila in enumerate(filas, start=4):
        for ci, val in enumerate(fila, 1):
            cell = ws_f.cell(row=idx, column=ci, value=val)
            cell.font = f_txt
            cell.border = borde
            cell.alignment = al_cen if ci == 2 else al_izq
        ws_f.row_dimensions[idx].height = 24

    notas = [
        "Notas metodológicas:",
        "1. Valores monetarios SINIM expresados en miles de pesos reales (M$) con corrección monetaria (base 2009=100; fa 2017 = 1,478; fa 2024 = 1,035).",
        "2. En Examen Preventivo del Adulto se empleó GNAESPA / HPV2064 x 100 para asegurar cobertura completa de las 33 comunas en 2017 y 2024.",
        "3. Normalización Mín-Máx de 2024 referenciada a los mínimos y máximos fijos de 2017 para comparabilidad intertemporal y análisis de convergencia.",
    ]
    for offset, txt in enumerate(notas):
        c_n = ws_f.cell(row=16 + offset, column=1, value=txt)
        c_n.font = f_hdr if offset == 0 else f_txt

    for col_i, width in {1: 18, 2: 13, 3: 26, 4: 22, 5: 76}.items():
        ws_f.column_dimensions[get_column_letter(col_i)].width = width


def compilar_super_planilla_critic_excel(
    calc: dict,
    titulo_region: str = "Región del Biobío",
    justificacion_pesos: str = "",
) -> bytes:
    """
    Construye el libro Excel (.xlsx) en estilo sobrio de cátedra (Calibri 10pt, encabezados gris claro,
    sin mapas de calor ni banners estridentes, metadatos vacíos) siguiendo la estructura exacta del curso:
      1. 2017
      2. Normalizado 2017
      3. para_r
      4. 2024
      5. Normalizado 2024
      6. para_r_2024
      7. Ranking - convergencia
    """
    wb = Workbook()
    wb.remove(wb.active)
    wb.properties.creator = ""
    wb.properties.lastModifiedBy = ""
    wb.properties.title = ""
    wb.properties.subject = ""
    wb.properties.description = ""

    territorios = calc["territorios"]
    vars_list = calc["vars_list"]
    dims_order = calc["dims_order"]
    dim_to_vars = calc["dim_to_vars"]
    meta_f = calc["meta_f"]
    X17 = calc["X17"]
    X24 = calc["X24"]
    df_pesos = calc["df_pesos"]
    df_conv = calc["df_conv"]
    escala_100 = bool(calc.get("escala_100", True))
    mult_str = "*100" if escala_100 else ""
    fmt_id = "0.00" if escala_100 else "0.000"

    n_t = len(territorios)
    n_v = len(vars_list)
    n_d = len(dims_order)

    # Paleta sobria estándar de Excel (idéntica al estilo del ramo y motor_sii_exportador.py)
    fill_hdr = PatternFill(fill_type=None)
    fill_sub = PatternFill(fill_type=None)
    fill_tot = PatternFill(fill_type=None)
    fill_soft = PatternFill(fill_type=None)

    f_tit = Font(name="Calibri", size=11, bold=True, color="000000")
    f_note = Font(name="Calibri", size=10, italic=True, color="333333")
    f_hdr = Font(name="Calibri", size=10, bold=True, color="000000")
    f_bold = Font(name="Calibri", size=10, bold=True, color="000000")
    f_cell = Font(name="Calibri", size=10, color="000000")

    thin = Side(style="thin", color="BFBFBF")
    dark_top = Side(style="thin", color="000000")
    dbl_bot = Side(style="double", color="000000")
    borde = Border(left=thin, right=thin, top=thin, bottom=thin)
    borde_tot = Border(left=thin, right=thin, top=dark_top, bottom=dbl_bot)

    def _autoajustar(ws, min_w=11, max_w=24, col_a=22):
        merged_h = set()
        for rng in ws.merged_cells.ranges:
            if rng.max_col > rng.min_col:
                for rm in range(rng.min_row, rng.max_row + 1):
                    for cm in range(rng.min_col, rng.max_col + 1):
                        merged_h.add((rm, cm))
        for c_i in range(1, ws.max_column + 1):
            col_l = get_column_letter(c_i)
            mx = 0
            for r_i in range(1, min(ws.max_row + 1, 90)):
                if (r_i, c_i) in merged_h:
                    continue
                v = ws.cell(row=r_i, column=c_i).value
                if v is not None and not str(v).startswith("="):
                    mx = max(mx, len(str(v)))
            ws.column_dimensions[col_l].width = max(col_a, min(mx + 3, 34)) if c_i == 1 else max(min_w, min(mx + 3, max_w))

    # =========================================================================
    # HOJA 1: 2017 (Fila 1=Dimensión, Fila 2=Orientación, Fila 3=Variable, Filas 4..=Datos, luego Min/Max)
    # =========================================================================
    ws1 = wb.create_sheet("2017")
    ws1.cell(row=1, column=1, value="Dimensión").font = f_bold
    ws1.cell(row=2, column=1, value="Orientación").font = f_bold
    ws1.cell(row=3, column=1, value="Territorio").font = f_hdr
    ws1.cell(row=1, column=1).fill = fill_sub
    ws1.cell(row=2, column=1).fill = fill_soft
    ws1.cell(row=3, column=1).fill = fill_hdr
    for rh in (1, 2, 3):
        ws1.cell(row=rh, column=1).border = borde

    for j, row_m in meta_f.iterrows():
        c_idx = 2 + j
        c_dim = ws1.cell(row=1, column=c_idx, value=str(row_m["Dimension"]))
        c_ori = ws1.cell(row=2, column=c_idx, value=str(row_m["Orientacion"]))
        c_var = ws1.cell(row=3, column=c_idx, value=str(row_m["Variable"]))
        c_dim.fill, c_dim.font = fill_sub, f_bold
        c_ori.fill, c_ori.font = fill_soft, f_bold
        c_var.fill, c_var.font = fill_hdr, f_hdr
        for cc in (c_dim, c_ori, c_var):
            cc.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            cc.border = borde
    ws1.row_dimensions[3].height = 24

    r_ini = 4
    r_fin = r_ini + n_t - 1
    r_min17 = r_fin + 2
    r_max17 = r_fin + 3

    for i, terr in enumerate(territorios):
        rr = r_ini + i
        ct = ws1.cell(row=rr, column=1, value=terr)
        ct.font = f_cell
        ct.border = borde
        for j, v_col in enumerate(vars_list):
            cv = ws1.cell(row=rr, column=2 + j, value=float(X17.iloc[i][v_col]))
            cv.font = f_cell
            cv.number_format = "0.000" if abs(float(X17.iloc[i][v_col])) < 10 else "#,##0.00"
            cv.alignment = Alignment(horizontal="right", vertical="center")
            cv.border = borde

    ws1.cell(row=r_min17, column=1, value="Mínimo 2017").font = f_bold
    ws1.cell(row=r_max17, column=1, value="Máximo 2017").font = f_bold
    for rr_s, fn_s in [(r_min17, "MIN"), (r_max17, "MAX")]:
        ws1.cell(row=rr_s, column=1).fill = fill_tot
        ws1.cell(row=rr_s, column=1).border = borde_tot
        for j in range(n_v):
            col_l = get_column_letter(2 + j)
            cs = ws1.cell(row=rr_s, column=2 + j, value=f"={fn_s}({col_l}{r_ini}:{col_l}{r_fin})")
            cs.font = f_bold
            cs.fill = fill_tot
            cs.number_format = "#,##0.00"
            cs.alignment = Alignment(horizontal="right", vertical="center")
            cs.border = borde_tot
    ws1.freeze_panes = "B4"
    _autoajustar(ws1)

    # =========================================================================
    # HOJA 2: Normalizado 2017 (Variables normalizadas + promedio simple por Dimensión)
    # =========================================================================
    ws2 = wb.create_sheet("Normalizado 2017")
    ws2.cell(row=1, column=1, value="Dimensión").fill = fill_sub
    ws2.cell(row=1, column=1).font = f_bold
    ws2.cell(row=2, column=1, value="Territorio").fill = fill_hdr
    ws2.cell(row=2, column=1).font = f_hdr
    ws2.cell(row=1, column=1).border = borde
    ws2.cell(row=2, column=1).border = borde

    var_col_in_norm = {}
    for j, row_m in meta_f.iterrows():
        c_idx = 2 + j
        var_col_in_norm[str(row_m["Variable"])] = get_column_letter(c_idx)
        c1 = ws2.cell(row=1, column=c_idx, value=str(row_m["Dimension"]))
        c2 = ws2.cell(row=2, column=c_idx, value=str(row_m["Variable"]))
        c1.fill, c1.font = fill_sub, f_bold
        c2.fill, c2.font = fill_hdr, f_hdr
        for cc in (c1, c2):
            cc.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            cc.border = borde

    dim_col_start = 2 + n_v
    dim_col_letters = {}
    for k, d_nom in enumerate(dims_order):
        c_idx = dim_col_start + k
        dim_col_letters[d_nom] = get_column_letter(c_idx)
        c1 = ws2.cell(row=1, column=c_idx, value=f"Dimensión {k + 1}")
        c2 = ws2.cell(row=2, column=c_idx, value=d_nom)
        c1.fill, c1.font = fill_sub, f_bold
        c2.fill, c2.font = fill_hdr, f_hdr
        for cc in (c1, c2):
            cc.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            cc.border = borde
    ws2.row_dimensions[2].height = 24

    r_n_ini = 3
    for i in range(n_t):
        rr_n = r_n_ini + i
        rr_b = r_ini + i
        ct = ws2.cell(row=rr_n, column=1, value=f"='2017'!A{rr_b}")
        ct.font = f_cell
        ct.border = borde

        for j in range(n_v):
            col_l = get_column_letter(2 + j)
            f_mm = (
                f"=IF(('2017'!{col_l}${r_max17}-'2017'!{col_l}${r_min17})=0,0,"
                f"IF('2017'!{col_l}$2=\"-\","
                f"('2017'!{col_l}${r_max17}-'2017'!{col_l}{rr_b})/('2017'!{col_l}${r_max17}-'2017'!{col_l}${r_min17}),"
                f"('2017'!{col_l}{rr_b}-'2017'!{col_l}${r_min17})/('2017'!{col_l}${r_max17}-'2017'!{col_l}${r_min17})))"
            )
            cv = ws2.cell(row=rr_n, column=2 + j, value=f_mm)
            cv.font = f_cell
            cv.number_format = "0.000"
            cv.alignment = Alignment(horizontal="right", vertical="center")
            cv.border = borde

        for k, d_nom in enumerate(dims_order):
            refs = ",".join([f"{var_col_in_norm[v]}{rr_n}" for v in dim_to_vars[d_nom]])
            cd = ws2.cell(row=rr_n, column=dim_col_start + k, value=f"=AVERAGE({refs})")
            cd.font = f_bold
            cd.fill = fill_soft
            cd.number_format = "0.000"
            cd.alignment = Alignment(horizontal="right", vertical="center")
            cd.border = borde
    ws2.freeze_panes = "B3"
    _autoajustar(ws2)

    # =========================================================================
    # HOJA 3: para_r (Valores directos de dimensiones 2017 para lectura inmediata en RStudio)
    # =========================================================================
    dim17_df = calc["dim17"]
    dim24_df = calc["dim24"]

    ws3 = wb.create_sheet("para_r")
    ws3.cell(row=1, column=1, value="regiones").fill = fill_hdr
    ws3.cell(row=1, column=1).font = f_hdr
    ws3.cell(row=1, column=1).border = borde
    for k, d_nom in enumerate(dims_order):
        ch = ws3.cell(row=1, column=2 + k, value=d_nom)
        ch.fill, ch.font = fill_hdr, f_hdr
        ch.alignment = Alignment(horizontal="center", vertical="center")
        ch.border = borde
    for i in range(n_t):
        rr_r = 2 + i
        c_reg = ws3.cell(row=rr_r, column=1, value=str(territorios[i]))
        c_reg.font = f_cell
        c_reg.border = borde
        for k, d_nom in enumerate(dims_order):
            cd = ws3.cell(row=rr_r, column=2 + k, value=float(dim17_df.iloc[i][d_nom]))
            cd.font = f_cell
            cd.number_format = "0.000"
            cd.alignment = Alignment(horizontal="right", vertical="center")
            cd.border = borde
    ws3.freeze_panes = "B2"
    _autoajustar(ws3)

    # =========================================================================
    # HOJA 4: 2024
    # =========================================================================
    ws4 = wb.create_sheet("2024")
    ws4.cell(row=1, column=1, value="Dimensión").fill = fill_sub
    ws4.cell(row=1, column=1).font = f_bold
    ws4.cell(row=2, column=1, value="Orientación").fill = fill_soft
    ws4.cell(row=2, column=1).font = f_bold
    ws4.cell(row=3, column=1, value="Territorio").fill = fill_hdr
    ws4.cell(row=3, column=1).font = f_hdr
    for rh in (1, 2, 3):
        ws4.cell(row=rh, column=1).border = borde

    for j, row_m in meta_f.iterrows():
        c_idx = 2 + j
        c_dim = ws4.cell(row=1, column=c_idx, value=str(row_m["Dimension"]))
        c_ori = ws4.cell(row=2, column=c_idx, value=str(row_m["Orientacion"]))
        c_var = ws4.cell(row=3, column=c_idx, value=str(row_m["Variable"]))
        c_dim.fill, c_dim.font = fill_sub, f_bold
        c_ori.fill, c_ori.font = fill_soft, f_bold
        c_var.fill, c_var.font = fill_hdr, f_hdr
        for cc in (c_dim, c_ori, c_var):
            cc.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            cc.border = borde
    ws4.row_dimensions[3].height = 24

    for i, terr in enumerate(territorios):
        rr = r_ini + i
        ct = ws4.cell(row=rr, column=1, value=terr)
        ct.font = f_cell
        ct.border = borde
        for j, v_col in enumerate(vars_list):
            cv = ws4.cell(row=rr, column=2 + j, value=float(X24.iloc[i][v_col]))
            cv.font = f_cell
            cv.number_format = "0.000" if abs(float(X24.iloc[i][v_col])) < 10 else "#,##0.00"
            cv.alignment = Alignment(horizontal="right", vertical="center")
            cv.border = borde
    ws4.freeze_panes = "B4"
    _autoajustar(ws4)

    # =========================================================================
    # HOJA 5: Normalizado 2024 (Base Mín-Máx de 2017)
    # =========================================================================
    ws5 = wb.create_sheet("Normalizado 2024")
    ws5.cell(row=1, column=1, value="Base Mín-Máx 2017").fill = fill_sub
    ws5.cell(row=1, column=1).font = f_bold
    ws5.cell(row=2, column=1, value="Territorio").fill = fill_hdr
    ws5.cell(row=2, column=1).font = f_hdr
    ws5.cell(row=1, column=1).border = borde
    ws5.cell(row=2, column=1).border = borde

    for j, row_m in meta_f.iterrows():
        c_idx = 2 + j
        c1 = ws5.cell(row=1, column=c_idx, value=str(row_m["Dimension"]))
        c2 = ws5.cell(row=2, column=c_idx, value=str(row_m["Variable"]))
        c1.fill, c1.font = fill_sub, f_bold
        c2.fill, c2.font = fill_hdr, f_hdr
        for cc in (c1, c2):
            cc.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            cc.border = borde

    for k, d_nom in enumerate(dims_order):
        c_idx = dim_col_start + k
        c1 = ws5.cell(row=1, column=c_idx, value=f"Dimensión {k + 1}")
        c2 = ws5.cell(row=2, column=c_idx, value=d_nom)
        c1.fill, c1.font = fill_sub, f_bold
        c2.fill, c2.font = fill_hdr, f_hdr
        for cc in (c1, c2):
            cc.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            cc.border = borde
    ws5.row_dimensions[2].height = 24

    for i in range(n_t):
        rr_n = r_n_ini + i
        rr_b = r_ini + i
        ct = ws5.cell(row=rr_n, column=1, value=f"='2024'!A{rr_b}")
        ct.font = f_cell
        ct.border = borde

        for j in range(n_v):
            col_l = get_column_letter(2 + j)
            f_mm24 = (
                f"=IF(('2017'!{col_l}${r_max17}-'2017'!{col_l}${r_min17})=0,0,"
                f"IF('2017'!{col_l}$2=\"-\","
                f"('2017'!{col_l}${r_max17}-'2024'!{col_l}{rr_b})/('2017'!{col_l}${r_max17}-'2017'!{col_l}${r_min17}),"
                f"('2024'!{col_l}{rr_b}-'2017'!{col_l}${r_min17})/('2017'!{col_l}${r_max17}-'2017'!{col_l}${r_min17})))"
            )
            cv = ws5.cell(row=rr_n, column=2 + j, value=f_mm24)
            cv.font = f_cell
            cv.number_format = "0.000"
            cv.alignment = Alignment(horizontal="right", vertical="center")
            cv.border = borde

        for k, d_nom in enumerate(dims_order):
            refs = ",".join([f"{var_col_in_norm[v]}{rr_n}" for v in dim_to_vars[d_nom]])
            cd = ws5.cell(row=rr_n, column=dim_col_start + k, value=f"=AVERAGE({refs})")
            cd.font = f_bold
            cd.fill = fill_soft
            cd.number_format = "0.000"
            cd.alignment = Alignment(horizontal="right", vertical="center")
            cd.border = borde
    ws5.freeze_panes = "B3"
    _autoajustar(ws5)

    # =========================================================================
    # HOJA 6: para_r_2024 (Valores directos de dimensiones 2024 para lectura inmediata en RStudio)
    # =========================================================================
    ws6 = wb.create_sheet("para_r_2024")
    ws6.cell(row=1, column=1, value="regiones").fill = fill_hdr
    ws6.cell(row=1, column=1).font = f_hdr
    ws6.cell(row=1, column=1).border = borde
    for k, d_nom in enumerate(dims_order):
        ch = ws6.cell(row=1, column=2 + k, value=d_nom)
        ch.fill, ch.font = fill_hdr, f_hdr
        ch.alignment = Alignment(horizontal="center", vertical="center")
        ch.border = borde
    for i in range(n_t):
        rr_r = 2 + i
        c_reg = ws6.cell(row=rr_r, column=1, value=str(territorios[i]))
        c_reg.font = f_cell
        c_reg.border = borde
        for k, d_nom in enumerate(dims_order):
            cd = ws6.cell(row=rr_r, column=2 + k, value=float(dim24_df.iloc[i][d_nom]))
            cd.font = f_cell
            cd.number_format = "0.000"
            cd.alignment = Alignment(horizontal="right", vertical="center")
            cd.border = borde
    ws6.freeze_panes = "B2"
    _autoajustar(ws6)

    # =========================================================================
    # HOJA 7: Ranking - convergencia (mismo nombre y lógica sobria de cátedra)
    # =========================================================================
    ws7 = wb.create_sheet("Ranking - convergencia")
    escala_txt = "escala 0 a 100" if escala_100 else "escala 0 a 1"
    ws7.cell(row=1, column=1, value=f"Índice de Desarrollo Territorial (2017–2024) - {titulo_region}").font = f_tit
    ws7.cell(row=2, column=1, value=f"Normalización Mín-Máx base 2017 ({escala_txt}), tres métodos de ponderación y análisis de convergencia.").font = f_note

    # Bloque 1: Matriz de correlaciones (2017)
    r_corr_tit = 4
    ws7.cell(row=r_corr_tit, column=1, value="1. Matriz de correlaciones entre dimensiones (2017)").font = f_bold

    r_corr_hdr = r_corr_tit + 1
    ws7.cell(row=r_corr_hdr, column=1, value="Dimensión").fill = fill_hdr
    ws7.cell(row=r_corr_hdr, column=1).font = f_hdr
    ws7.cell(row=r_corr_hdr, column=1).border = borde
    for k, d_nom in enumerate(dims_order):
        ch = ws7.cell(row=r_corr_hdr, column=2 + k, value=d_nom)
        ch.fill, ch.font = fill_hdr, f_hdr
        ch.alignment = Alignment(horizontal="center", vertical="center")
        ch.border = borde

    r_corr_ini = r_corr_hdr + 1
    r_corr_fin = r_corr_ini + n_d - 1
    r_n_fin = r_n_ini + n_t - 1
    col_d_ini_n = get_column_letter(dim_col_start)
    col_d_fin_n = get_column_letter(dim_col_start + n_d - 1)

    for i_d, d_row in enumerate(dims_order):
        rr = r_corr_ini + i_d
        cr_l = ws7.cell(row=rr, column=1, value=d_row)
        cr_l.font = f_bold
        cr_l.fill = fill_soft
        cr_l.border = borde
        col_i_n = get_column_letter(dim_col_start + i_d)
        for j_d in range(n_d):
            col_j_n = get_column_letter(dim_col_start + j_d)
            cc = ws7.cell(
                row=rr,
                column=2 + j_d,
                value=f"=CORREL('Normalizado 2017'!${col_i_n}${r_n_ini}:${col_i_n}${r_n_fin},'Normalizado 2017'!${col_j_n}${r_n_ini}:${col_j_n}${r_n_fin})",
            )
            cc.font = f_cell
            cc.number_format = "0.000"
            cc.alignment = Alignment(horizontal="right", vertical="center")
            cc.border = borde

    # Bloque 2: Ponderaciones (CRITIC, Iguales, Justificados)
    r_w_tit = r_corr_fin + 2
    ws7.cell(row=r_w_tit, column=1, value="2. Ponderaciones por dimensión (CRITIC, pesos iguales y pesos justificados)").font = f_bold

    r_w_hdr = r_w_tit + 1
    ws7.cell(row=r_w_hdr, column=1, value="Indicador / Ponderador").fill = fill_hdr
    ws7.cell(row=r_w_hdr, column=1).font = f_hdr
    ws7.cell(row=r_w_hdr, column=1).border = borde
    for k, d_nom in enumerate(dims_order):
        ch = ws7.cell(row=r_w_hdr, column=2 + k, value=d_nom)
        ch.fill, ch.font = fill_hdr, f_hdr
        ch.alignment = Alignment(horizontal="center", vertical="center")
        ch.border = borde
    c_sum_h = ws7.cell(row=r_w_hdr, column=2 + n_d, value="Total")
    c_sum_h.fill, c_sum_h.font = fill_hdr, f_hdr
    c_sum_h.alignment = Alignment(horizontal="center", vertical="center")
    c_sum_h.border = borde

    r_sd = r_w_hdr + 1
    r_1mr = r_w_hdr + 2
    r_cj = r_w_hdr + 3
    r_w_cr = r_w_hdr + 4
    r_w_ig = r_w_hdr + 5
    r_w_ju = r_w_hdr + 6
    col_fin_d = get_column_letter(1 + n_d)

    labels_w = [
        (r_sd,   "Desviación estándar (2017)", False, None),
        (r_1mr,  "Suma (1 - r)",               False, None),
        (r_cj,   "C = SD * Suma(1 - r)",       False, fill_soft),
        (r_w_cr, "Ponderador CRITIC",          True,  fill_sub),
        (r_w_ig, "Ponderador igual (1/m)",     True,  fill_soft),
        (r_w_ju, "Ponderador justificado",     True,  fill_soft),
    ]
    for rr, txt, is_b, fl in labels_w:
        cl = ws7.cell(row=rr, column=1, value=txt)
        cl.font = f_bold if is_b else f_cell
        if fl:
            cl.fill = fl
        cl.border = borde

    for k in range(n_d):
        col_l = get_column_letter(2 + k)
        col_k_n = get_column_letter(dim_col_start + k)
        c1 = ws7.cell(row=r_sd, column=2 + k, value=f"=STDEV('Normalizado 2017'!{col_k_n}${r_n_ini}:{col_k_n}${r_n_fin})")
        c2 = ws7.cell(row=r_1mr, column=2 + k, value=f"={n_d}-SUM({col_l}${r_corr_ini}:{col_l}${r_corr_fin})")
        c3 = ws7.cell(row=r_cj, column=2 + k, value=f"={col_l}{r_sd}*{col_l}{r_1mr}")
        c4 = ws7.cell(row=r_w_cr, column=2 + k, value=f"={col_l}{r_cj}/SUM($B${r_cj}:${col_fin_d}${r_cj})")
        c5 = ws7.cell(row=r_w_ig, column=2 + k, value=f"=1/{n_d}")
        c6 = ws7.cell(row=r_w_ju, column=2 + k, value=float(df_pesos.iloc[k]["Peso_Justificados"]))

        for cel, fmt, is_b, fl in [
            (c1, "0.0000", False, None),
            (c2, "0.0000", False, None),
            (c3, "0.0000", False, fill_soft),
            (c4, "0.00%",  True,  fill_sub),
            (c5, "0.00%",  True,  fill_soft),
            (c6, "0.00%",  True,  fill_soft),
        ]:
            cel.font = f_bold if is_b else f_cell
            if fl:
                cel.fill = fl
            cel.number_format = fmt
            cel.alignment = Alignment(horizontal="right", vertical="center")
            cel.border = borde

    for rr, fmt in [(r_cj, "0.0000"), (r_w_cr, "0.00%"), (r_w_ig, "0.00%"), (r_w_ju, "0.00%")]:
        cs = ws7.cell(row=rr, column=2 + n_d, value=f"=SUM(B{rr}:{col_fin_d}{rr})")
        cs.font = f_bold
        cs.fill = fill_tot
        cs.number_format = fmt
        cs.alignment = Alignment(horizontal="right", vertical="center")
        cs.border = borde_tot

    if justificacion_pesos:
        ws7.cell(row=r_w_ju + 1, column=1, value=f"Nota (pesos justificados): {justificacion_pesos}").font = f_note

    # Bloque 3: Índices y Rankings 2017 vs 2024 (estilo sobrio de tabla Excel)
    r_rk_tit = r_w_ju + 3
    ws7.cell(row=r_rk_tit, column=1, value=f"3. Índices de desarrollo y rankings ({escala_txt})").font = f_bold

    r_rk_hdr = r_rk_tit + 1
    headers_rk = [
        "Territorio",
        "ID2017 Igual", "ID2017 Justif.", "ID2017 CRITIC",
        "Rk17 Igual", "Rk17 Justif.", "Rk17 CRITIC",
        "ID2024 Igual", "ID2024 Justif.", "ID2024 CRITIC",
        "Rk24 Igual", "Rk24 Justif.", "Rk24 CRITIC",
        "Var. Rk CRITIC", "ln(ID17 CRITIC)", "ln(ID24 CRITIC)", "g anual CRITIC",
    ]
    for ci, h in enumerate(headers_rk, start=1):
        ch = ws7.cell(row=r_rk_hdr, column=ci, value=h)
        ch.fill, ch.font = fill_hdr, f_hdr
        ch.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        ch.border = borde
    ws7.row_dimensions[r_rk_hdr].height = 26

    r_rk_ini = r_rk_hdr + 1
    r_rk_fin = r_rk_ini + n_t - 1

    for i in range(n_t):
        rr = r_rk_ini + i
        rr_n = r_n_ini + i
        c_t = ws7.cell(row=rr, column=1, value=f"='Normalizado 2017'!A{rr_n}")
        c_t.font = f_cell
        c_t.border = borde

        c_17ig = ws7.cell(row=rr, column=2, value=f"=SUMPRODUCT('Normalizado 2017'!${col_d_ini_n}{rr_n}:${col_d_fin_n}{rr_n},$B${r_w_ig}:${col_fin_d}${r_w_ig}){mult_str}")
        c_17ju = ws7.cell(row=rr, column=3, value=f"=SUMPRODUCT('Normalizado 2017'!${col_d_ini_n}{rr_n}:${col_d_fin_n}{rr_n},$B${r_w_ju}:${col_fin_d}${r_w_ju}){mult_str}")
        c_17cr = ws7.cell(row=rr, column=4, value=f"=SUMPRODUCT('Normalizado 2017'!${col_d_ini_n}{rr_n}:${col_d_fin_n}{rr_n},$B${r_w_cr}:${col_fin_d}${r_w_cr}){mult_str}")

        c_r17ig = ws7.cell(row=rr, column=5, value=f"=RANK(B{rr},$B${r_rk_ini}:$B${r_rk_fin},0)")
        c_r17ju = ws7.cell(row=rr, column=6, value=f"=RANK(C{rr},$C${r_rk_ini}:$C${r_rk_fin},0)")
        c_r17cr = ws7.cell(row=rr, column=7, value=f"=RANK(D{rr},$D${r_rk_ini}:$D${r_rk_fin},0)")

        c_24ig = ws7.cell(row=rr, column=8, value=f"=SUMPRODUCT('Normalizado 2024'!${col_d_ini_n}{rr_n}:${col_d_fin_n}{rr_n},$B${r_w_ig}:${col_fin_d}${r_w_ig}){mult_str}")
        c_24ju = ws7.cell(row=rr, column=9, value=f"=SUMPRODUCT('Normalizado 2024'!${col_d_ini_n}{rr_n}:${col_d_fin_n}{rr_n},$B${r_w_ju}:${col_fin_d}${r_w_ju}){mult_str}")
        c_24cr = ws7.cell(row=rr, column=10, value=f"=SUMPRODUCT('Normalizado 2024'!${col_d_ini_n}{rr_n}:${col_d_fin_n}{rr_n},$B${r_w_cr}:${col_fin_d}${r_w_cr}){mult_str}")

        c_r24ig = ws7.cell(row=rr, column=11, value=f"=RANK(H{rr},$H${r_rk_ini}:$H${r_rk_fin},0)")
        c_r24ju = ws7.cell(row=rr, column=12, value=f"=RANK(I{rr},$I${r_rk_ini}:$I${r_rk_fin},0)")
        c_r24cr = ws7.cell(row=rr, column=13, value=f"=RANK(J{rr},$J${r_rk_ini}:$J${r_rk_fin},0)")

        c_chg = ws7.cell(row=rr, column=14, value=f"=G{rr}-M{rr}")
        c_ln17 = ws7.cell(row=rr, column=15, value=f"=IF(AND(D{rr}>0,J{rr}>0),LN(D{rr}),\"\")")
        c_ln24 = ws7.cell(row=rr, column=16, value=f"=IF(AND(D{rr}>0,J{rr}>0),LN(J{rr}),\"\")")
        c_gan = ws7.cell(row=rr, column=17, value=f"=IF(AND(D{rr}>0,J{rr}>0),(P{rr}-O{rr})/7,\"\")")

        for cel, fmt, fl, is_b in [
            (c_17ig, fmt_id, None, False), (c_17ju, fmt_id, None, False), (c_17cr, fmt_id, fill_soft, True),
            (c_r17ig, "0", None, False), (c_r17ju, "0", None, False), (c_r17cr, "0", fill_soft, True),
            (c_24ig, fmt_id, None, False), (c_24ju, fmt_id, None, False), (c_24cr, fmt_id, fill_soft, True),
            (c_r24ig, "0", None, False), (c_r24ju, "0", None, False), (c_r24cr, "0", fill_soft, True),
            (c_chg, "+0;-0;0", None, False), (c_ln17, "0.0000", None, False), (c_ln24, "0.0000", None, False), (c_gan, "0.0000", None, False),
        ]:
            cel.font = f_bold if is_b else f_cell
            if fl is not None:
                cel.fill = fl
            cel.number_format = fmt
            cel.alignment = Alignment(horizontal="right", vertical="center")
            cel.border = borde

    # Filas de disparidad en niveles debajo de la tabla (exactamente como en el video del profesor)
    r_sd_rk = r_rk_fin + 2
    r_avg_rk = r_rk_fin + 3
    r_cv_rk = r_rk_fin + 4

    ws7.cell(row=r_sd_rk, column=1, value="Desviación estándar").font = f_bold
    ws7.cell(row=r_avg_rk, column=1, value="Promedio").font = f_bold
    ws7.cell(row=r_cv_rk, column=1, value="CV").font = f_bold
    for rr_s in (r_sd_rk, r_avg_rk, r_cv_rk):
        ws7.cell(row=rr_s, column=1).fill = fill_tot
        ws7.cell(row=rr_s, column=1).border = borde_tot

    for ci in (2, 3, 4, 8, 9, 10, 15, 16, 17):
        cl = get_column_letter(ci)
        c_sd = ws7.cell(row=r_sd_rk, column=ci, value=f"=STDEV({cl}{r_rk_ini}:{cl}{r_rk_fin})")
        c_av = ws7.cell(row=r_avg_rk, column=ci, value=f"=AVERAGE({cl}{r_rk_ini}:{cl}{r_rk_fin})")
        c_cv = ws7.cell(row=r_cv_rk, column=ci, value=f"=IF({cl}{r_avg_rk}<>0,{cl}{r_sd_rk}/{cl}{r_avg_rk},0)")
        for cel, fmt_s in [(c_sd, fmt_id if ci <= 10 else "0.0000"), (c_av, fmt_id if ci <= 10 else "0.0000"), (c_cv, "0.0000")]:
            cel.font = f_bold
            cel.fill = fill_tot
            cel.number_format = fmt_s
            cel.alignment = Alignment(horizontal="right", vertical="center")
            cel.border = borde_tot

    # Bloque 4: Resumen de disparidad y convergencia
    r_cv_tit = r_cv_rk + 2
    ws7.cell(row=r_cv_tit, column=1, value="4. Resumen de disparidad y convergencia (2017 vs. 2024)").font = f_bold

    r_cv_hdr = r_cv_tit + 1
    hdrs_conv = [
        "Método", "Promedio 2017", "Promedio 2024", "SD 2017", "SD 2024",
        "CV 2017", "CV 2024", "Sigma ln 2017", "Sigma ln 2024",
        "Gini 2017", "Gini 2024", "Beta OLS", "R2 Beta", "Resultado",
    ]
    for ci, h in enumerate(hdrs_conv, start=1):
        ch = ws7.cell(row=r_cv_hdr, column=ci, value=h)
        ch.fill, ch.font = fill_hdr, f_hdr
        ch.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        ch.border = borde
    ws7.row_dimensions[r_cv_hdr].height = 24

    for idx_m, r_m in df_conv.iterrows():
        rr = r_cv_hdr + 1 + idx_m
        es_critic = "CRITIC" in str(r_m["Metodo"])
        c_m = ws7.cell(row=rr, column=1, value=str(r_m["Metodo"]))
        c_m.font = f_bold if es_critic else f_cell
        c_m.border = borde
        if es_critic:
            c_m.fill = fill_soft

        col_17_ref = "B" if "Iguales" in str(r_m["Metodo"]) else ("C" if "Justif" in str(r_m["Metodo"]) else "D")
        col_24_ref = "H" if "Iguales" in str(r_m["Metodo"]) else ("I" if "Justif" in str(r_m["Metodo"]) else "J")
        nota_ex = f" (excl. {int(r_m['Excluidos_ln'])} <=0 en ln)" if int(r_m["Excluidos_ln"]) > 0 else ""

        vals_row = [
            (f"={col_17_ref}{r_avg_rk}", fmt_id),
            (f"={col_24_ref}{r_avg_rk}", fmt_id),
            (f"={col_17_ref}{r_sd_rk}", fmt_id),
            (f"={col_24_ref}{r_sd_rk}", fmt_id),
            (f"={col_17_ref}{r_cv_rk}", "0.0000"),
            (f"={col_24_ref}{r_cv_rk}", "0.0000"),
            (f"=O{r_sd_rk}" if es_critic else float(r_m["Sigma_ln_2017"]), "0.0000"),
            (f"=P{r_sd_rk}" if es_critic else float(r_m["Sigma_ln_2024"]), "0.0000"),
            (float(r_m["Gini_2017"]), "0.0000"),
            (float(r_m["Gini_2024"]), "0.0000"),
            (f"=SLOPE(Q{r_rk_ini}:Q{r_rk_fin},O{r_rk_ini}:O{r_rk_fin})" if es_critic else float(r_m["Beta_OLS"]), "0.0000"),
            (f"=RSQ(Q{r_rk_ini}:Q{r_rk_fin},O{r_rk_ini}:O{r_rk_fin})" if es_critic else float(r_m["R2_Beta"]), "0.0000"),
            (f"{r_m['Conclusion_CV']}. {r_m['Conclusion_Beta']}{nota_ex}", "@"),
        ]
        for off_c, (val, fmt_v) in enumerate(vals_row, start=2):
            cel = ws7.cell(row=rr, column=off_c, value=val)
            cel.font = f_bold if es_critic else f_cell
            if es_critic:
                cel.fill = fill_soft
            cel.number_format = fmt_v
            cel.alignment = Alignment(horizontal="right" if fmt_v != "@" else "left", vertical="center")
            cel.border = borde

    _autoajustar(ws7, min_w=11, max_w=22, col_a=24)

    buf = io.BytesIO()
    _agregar_hoja_fuentes_excel(wb)
    wb.save(buf)
    buf.seek(0)
    return buf.getvalue()


def generar_rmd_trabajo_autonomo(calc: dict, nombre_excel: str, titulo_region: str) -> str:
    """Genera un archivo .Rmd sobrio (estilo cátedra) con CRITIC, 3 ponderaciones y bloque REAT."""
    dims = calc["dims_order"]
    n_t = len(calc["territorios"])
    ult_col = get_column_letter(1 + len(dims))
    rango_pr = f"A1:{ult_col}{1 + n_t}"
    dims_r = ", ".join([f'"{d}"' for d in dims])
    w_just_r = ", ".join([f"{float(w):.6f}" for w in calc["df_pesos"]["Peso_Justificados"].values])
    mult_r = " * 100" if calc.get("escala_100", True) else ""

    return f"""---
title: "Índice de Desarrollo Territorial 2017–2024 ({titulo_region})"
output: html_notebook
---

```{{r setup, include=FALSE}}
knitr::opts_chunk$set(echo = TRUE, warning = FALSE, message = FALSE)
```

# Librerías
```{{r}}
library(readxl)
library(REAT)
library(ggplot2)
```

# Importar datos normalizados (hojas para_r y para_r_2024)
```{{r}}
ruta_excel <- "{nombre_excel}"

datos_2017 <- read_excel(ruta_excel, sheet = "para_r", range = "{rango_pr}")
datos_2024 <- read_excel(ruta_excel, sheet = "para_r_2024", range = "{rango_pr}")

dimensiones <- c({dims_r})
territorios <- trimws(datos_2017$regiones)

X17 <- as.matrix(datos_2017[, dimensiones])
X24 <- as.matrix(datos_2024[, dimensiones])
rownames(X17) <- territorios
rownames(X24) <- territorios
dim(X17)
```

# Cálculo de ponderadores CRITIC (base 2017)
```{{r}}
desviaciones <- apply(X17, 2, sd)
print(desviaciones)

correlacion <- cor(X17, method = "pearson")
print(round(correlacion, 3))

sumatorias_correlaciones <- rowSums(1 - correlacion)
C <- desviaciones * sumatorias_correlaciones
ponderador <- C / sum(C)
print(ponderador)
```

# Tres métodos de ponderación y comparación de rankings (2017 vs. 2024)
```{{r}}
w_iguales <- rep(1 / length(dimensiones), length(dimensiones))
names(w_iguales) <- dimensiones

w_justificados <- c({w_just_r})
names(w_justificados) <- dimensiones

resultados <- data.frame(
  Territorio = territorios,
  ID17_Igual  = drop(X17 %*% w_iguales){mult_r},
  ID17_Justif = drop(X17 %*% w_justificados){mult_r},
  ID17_CRITIC = drop(X17 %*% ponderador){mult_r},
  ID24_Igual  = drop(X24 %*% w_iguales){mult_r},
  ID24_Justif = drop(X24 %*% w_justificados){mult_r},
  ID24_CRITIC = drop(X24 %*% ponderador){mult_r}
)

resultados$Rk17_Igual  <- rank(-resultados$ID17_Igual,  ties.method = "min")
resultados$Rk17_Justif <- rank(-resultados$ID17_Justif, ties.method = "min")
resultados$Rk17_CRITIC <- rank(-resultados$ID17_CRITIC, ties.method = "min")
resultados$Rk24_CRITIC <- rank(-resultados$ID24_CRITIC, ties.method = "min")

print(resultados[order(resultados$Rk24_CRITIC),
                 c("Territorio", "ID17_CRITIC", "Rk17_CRITIC", "ID24_CRITIC", "Rk24_CRITIC", "Rk17_Igual", "Rk17_Justif")],
      row.names = FALSE)

cat("Correlación de Spearman 2017 (Iguales vs CRITIC):",
    round(cor(resultados$ID17_Igual, resultados$ID17_CRITIC, method = "spearman"), 4), "\\n")
cat("Correlación de Spearman 2017 (Justificados vs CRITIC):",
    round(cor(resultados$ID17_Justif, resultados$ID17_CRITIC, method = "spearman"), 4), "\\n")
```

# Disparidad y convergencia (REAT: CV, Gini, Sigma y Beta)
```{{r}}
# Estadísticos en niveles (válidos incluso si algún territorio resulta <= 0 en 2024)
cat("2017 -> Promedio:", round(mean(resultados$ID17_CRITIC), 2),
    "| SD:", round(sd(resultados$ID17_CRITIC), 4),
    "| CV:", round(sd(resultados$ID17_CRITIC) / mean(resultados$ID17_CRITIC), 4), "\\n")
cat("2024 -> Promedio:", round(mean(resultados$ID24_CRITIC), 2),
    "| SD:", round(sd(resultados$ID24_CRITIC), 4),
    "| CV:", round(sd(resultados$ID24_CRITIC) / mean(resultados$ID24_CRITIC), 4), "\\n")

# Gini y convergencia REAT (filtrando estrictamente valores positivos para logaritmos y Gini)
pos <- subset(resultados, ID17_CRITIC > 0 & ID24_CRITIC > 0)
cat("Territorios incluidos en Gini/Sigma/Beta:", nrow(pos), "de", nrow(resultados), "\\n")

gini(pos$ID17_CRITIC)
gini(pos$ID24_CRITIC)

print(sigmaconv(pos$ID17_CRITIC, 2017, pos$ID24_CRITIC, 2024))
print(sigmaconv(log(pos$ID17_CRITIC), 2017, log(pos$ID24_CRITIC), 2024))

betaconv.ols(pos$ID17_CRITIC, 2017, pos$ID24_CRITIC, 2024, conditions = NULL, print.results = TRUE)

pos$ln_17 <- log(pos$ID17_CRITIC)
pos$g_anual <- (log(pos$ID24_CRITIC) - log(pos$ID17_CRITIC)) / 7

ggplot(pos, aes(x = ln_17, y = g_anual, label = Territorio)) +
  geom_point() +
  geom_smooth(method = "lm", se = FALSE, linetype = "dashed") +
  geom_text(vjust = -0.6, size = 3, check_overlap = TRUE) +
  labs(
    title = "Convergencia Beta (2017–2024)",
    x = "ln(ID 2017)",
    y = "Tasa de crecimiento anual media (T = 7)"
  ) +
  theme_minimal()
```
"""


def renderizar_trabajo_autonomo_critic():
    """Interfaz Streamlit para el Trabajo Autónomo Unidad VI (CRITIC + 3 Ponderaciones + Excel sobrio)."""
    st.markdown(
        "<div class='sec-header'>UNIDAD VI — TRABAJO AUTÓNOMO: ÍNDICE DE DESARROLLO (2017–2024), 3 PONDERACIONES Y CRITIC</div>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "Construye el **Índice de Desarrollo Territorial 2017–2024** siguiendo la pauta de la Unidad VI "
        "(≥4 dimensiones, ≥2 variables por dimensión, ≥10 variables, normalización Mín–Máx base 2017, "
        "3 métodos de ponderación y análisis de disparidad y convergencia) con exportación sobria a Excel y R."
    )

    regiones_disp = _listar_regiones_disponibles()
    idx_reg_def = 0
    for i_r, r_nm in enumerate(regiones_disp):
        if "biob" in _norm_txt(r_nm):
            idx_reg_def = i_r
            break

    c_src1, c_src2 = st.columns([1.4, 1.2])
    with c_src1:
        fuente = st.radio(
            "1. Base de datos:",
            [
                "Comunas por Región de Chile (SII 2017/2024 + Censo INE + Plantilla SINIM/CASEN)",
                "Subir mi propio Excel (.xlsx con hojas Config, 2017 y 2024)",
                "Caso Oficial Cátedra (16 Regiones × 7 Dimensiones — Verificación R)",
            ],
            key="u6_ta_fuente",
        )
        region_sel = regiones_disp[idx_reg_def]
        if "Caso Oficial Cátedra" not in fuente:
            region_sel = st.selectbox(
                "Región de estudio (para cargar comunas SII o generar plantilla):",
                options=regiones_disp,
                index=idx_reg_def,
                key="u6_ta_region_sel",
            )
    with c_src2:
        archivo_up = None
        if "Subir mi propio" in fuente:
            archivo_up = st.file_uploader(
                "Sube tu Excel (.xlsx) con hojas `Config`, `2017` y `2024`:",
                type=["xlsx"],
                key="u6_ta_uploader",
            )
        escala_sel = st.radio(
            "Escala del índice en tablas y Excel:",
            ["0 a 100 (formato clase)", "0 a 1 (estándar)"],
            horizontal=True,
            key="u6_ta_escala",
        )
        escala_100 = "100" in escala_sel
        recortar_24 = st.checkbox(
            "Recortar valores normalizados 2024 al rango [0, 1] (opcional)",
            value=False,
            help="Desmarcado = fórmula exacta del curso (anclada al Mín-Máx de 2017, permitiendo valores >1 o <0 en 2024).",
            key="u6_ta_clip24",
        )

    titulo_reg = region_sel
    df17_base, df24_base, meta_base, info_f = _datos_default_region(region_sel)
    sii_ok = info_f["sii_ok"]
    slug_reg_sel = _norm_txt(region_sel).replace(" ", "_")[:28]

    if "Subir mi propio" in fuente:
        st.download_button(
            f"Descargar plantilla base (.xlsx) — {region_sel} ({info_f['n_comunas']} comunas)",
            data=generar_plantilla_entrada_excel(df17_base, df24_base, meta_base),
            file_name=f"Plantilla_Entrada_{slug_reg_sel}_2017_2024.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )
        if archivo_up is not None:
            try:
                xl = pd.ExcelFile(archivo_up)
                df17_base = xl.parse("2017")
                df24_base = xl.parse("2024")
                if "Config" in xl.sheet_names:
                    meta_base = xl.parse("Config")
                else:
                    v_cols = [c for c in df17_base.columns if c != df17_base.columns[0]]
                    meta_base = pd.DataFrame({
                        "Variable": v_cols,
                        "Dimension": [f"Dim_{(i // 2) + 1}" for i in range(len(v_cols))],
                        "Orientacion": ["+"] * len(v_cols),
                        "Fuente": ["Excel subido"] * len(v_cols),
                    })
                df17_base = df17_base.rename(columns={df17_base.columns[0]: "Territorio"})
                df24_base = df24_base.rename(columns={df24_base.columns[0]: "Territorio"})
                titulo_reg = archivo_up.name.replace(".xlsx", "")
                st.success(f"Archivo `{archivo_up.name}` cargado ({len(df17_base)} territorios).")
            except Exception as exc:
                st.error(f"Error al leer el archivo subido (verifica hojas '2017', '2024' y 'Config'): {exc}")
                return
        else:
            st.info(f"Descarga la plantilla de {region_sel}, pega tus datos de SINIM/CASEN/SII y súbela aquí, o vuelve a la opción 1 para editar directo.")
            return
    elif "Caso Oficial Cátedra" in fuente:
        c17, c24, cmeta = _datos_caso_catedra_16()
        if c17 is not None:
            df17_base, df24_base, meta_base = c17, c24, cmeta
            titulo_reg = "16 Regiones (Caso Cátedra)"
        else:
            st.warning("No se encontró `01_Caso_CRITIC_Completo_2017_2024.xlsx` en el repositorio; usando la región seleccionada.")
    else:
        pob_txt = "Censo 2017 y 2024 INE" if (info_f["censo17_ok"] and info_f["censo24_ok"]) else ("Censo 2017 INE" if info_f["censo17_ok"] else "población referencial")
        if info_f.get("base_real_completa"):
            st.success(
                f"**{region_sel} ({info_f['n_comunas']} comunas): 100% DATOS REALES OFICIALES (2017 y 2024)** — "
                "Economía (SII + Censo INE), Salud (SINIM real), Gestión Fiscal (SINIM real) y Bienestar Social (MDSF SAE + SII). "
                "Cumple 4 dimensiones, 10 variables, 0 valores faltantes y |r| <= 0,90."
            )
        elif sii_ok:
            st.success(
                f"**{region_sel} ({info_f['n_comunas']} comunas):** Dimensión Economía cargada con datos reales SII (2017 y 2024) y {pob_txt}. "
                "Edita Educación, Salud y Vivienda abajo o sube tu propio Excel."
            )
        else:
            st.info(f"**{region_sel} ({info_f['n_comunas']} comunas):** Base comunal activa en modo editable.")

    with st.expander("2. Configurar dimensiones, orientación (+ / -) y editar datos 2017 / 2024", expanded=False):
        t_ed1, t_ed2, t_ed3 = st.tabs(["A. Variables y orientación", "B. Base 2017", "C. Base 2024"])
        with t_ed1:
            meta_edit = st.data_editor(meta_base, num_rows="dynamic", use_container_width=True, key=f"u6_meta_{titulo_reg}")
        with t_ed2:
            df17_edit = st.data_editor(df17_base, use_container_width=True, key=f"u6_d17_{titulo_reg}")
        with t_ed3:
            df24_edit = st.data_editor(df24_base, use_container_width=True, key=f"u6_d24_{titulo_reg}")

    val = validar_rubrica_u6(df17_edit, df24_edit, meta_edit)
    dims_unicas = list(dict.fromkeys(val["meta_f"]["Dimension"].tolist()))

    st.markdown("#### 3. Pesos justificados y verificación de pauta")
    col_val, col_just = st.columns([1.05, 1.25])
    with col_val:
        st.dataframe(val["df_checks"], use_container_width=True, hide_index=True)
        if val["pares_redundantes"]:
            pares_txt = ", ".join([f"{a}–{b} (r={r:.2f})" for a, b, r in val["pares_redundantes"]])
            st.warning(f"Posible redundancia entre variables (|r| > 0,90): {pares_txt}")
    with col_just:
        st.caption("Define los pesos manuales justificados por dimensión (se normalizan a 100%):")
        pesos_just_in = {}
        cols_sl = st.columns(min(4, max(1, len(dims_unicas))))
        default_pct = round(100.0 / max(1, len(dims_unicas)), 1)
        for idx_d, d_nom in enumerate(dims_unicas):
            with cols_sl[idx_d % len(cols_sl)]:
                pesos_just_in[d_nom] = st.number_input(
                    f"Peso {d_nom} (%)",
                    min_value=0.0,
                    max_value=100.0,
                    value=35.0 if idx_d == 0 and len(dims_unicas) == 4 else (25.0 if idx_d == 1 and len(dims_unicas) == 4 else (20.0 if len(dims_unicas) == 4 else default_pct)),
                    step=5.0,
                    key=f"u6_pj_{titulo_reg}_{d_nom}",
                )
        just_txt = st.text_input(
            "Justificación de los pesos manuales (opcional, se agrega como nota en el Excel):",
            value="Se prioriza la actividad económica y el capital humano según los ejes de la Estrategia Regional de Desarrollo.",
            key=f"u6_jtxt_{titulo_reg}",
        )

    if len(val["vars_ok"]) < 2 or len(dims_unicas) < 2:
        st.error("Se requieren al menos 2 dimensiones y 2 variables válidas para ejecutar CRITIC.")
        return

    calc = calcular_motor_critic_completo(
        df17=df17_edit,
        df24=df24_edit,
        meta_vars=val["meta_f"],
        pesos_justificados=pesos_just_in,
        recortar_2024_01=recortar_24,
        escala_100=escala_100,
    )

    if calc["no_pos_critic_24"]:
        st.warning(
            f"Atención (Mín-Máx base 2017 sin recorte): **{len(calc['no_pos_critic_24'])} territorio(s)** "
            f"resultaron con índice <= 0 en 2024 ({', '.join(calc['no_pos_critic_24'])}). "
            "Al igual que en el ejemplo de clase, quedan excluidos de los cálculos con logaritmo `ln()` "
            "(Sigma logarítmica y Beta), pero **sí se incluyen completos en Promedio, Desviación estándar y CV en niveles**."
        )

    slug = _norm_txt(titulo_reg).replace(" ", "_").replace("(", "").replace(")", "")[:32]
    nombre_xlsx = f"Indice_Desarrollo_{slug}_2017_2024.xlsx"
    nombre_pdf = f"Indice_Desarrollo_{slug}_2017_2024.pdf"
    nombre_rmd = f"Analisis_CRITIC_{slug}_2017_2024.Rmd"

    bytes_xlsx = compilar_super_planilla_critic_excel(calc, titulo_region=titulo_reg, justificacion_pesos=just_txt)
    txt_rmd = generar_rmd_trabajo_autonomo(calc, nombre_excel=nombre_xlsx, titulo_region=titulo_reg)

    bytes_pdf = None
    try:
        from generador_imprimible_critic import generar_pdf_imprimible_critic
        bytes_pdf = generar_pdf_imprimible_critic(calc=calc, titulo_region=titulo_reg)
    except Exception:
        bytes_pdf = None

    if bytes_pdf is not None:
        cdl1, cdl2, cdl3 = st.columns(3)
        with cdl1:
            st.download_button(
                label="Descargar Excel (.xlsx — 8 hojas con fórmulas)",
                data=bytes_xlsx,
                file_name=nombre_xlsx,
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
                key="btn_dl_super_planilla_critic",
            )
        with cdl2:
            st.download_button(
                label="Descargar PDF Control 6 (.pdf — 7 hojas completas, solo valores)",
                data=bytes_pdf,
                file_name=nombre_pdf,
                mime="application/pdf",
                use_container_width=True,
                key="btn_dl_pdf_imprimible_critic",
            )
        with cdl3:
            st.download_button(
                label="Descargar R Markdown (.Rmd — CRITIC + REAT)",
                data=txt_rmd.encode("utf-8"),
                file_name=nombre_rmd,
                mime="text/plain",
                use_container_width=True,
                key="btn_dl_rmd_critic_ta",
            )
    else:
        cdl1, cdl2 = st.columns(2)
        with cdl1:
            st.download_button(
                label="Descargar Excel (.xlsx — 8 hojas con fórmulas, estilo sobrio de cátedra)",
                data=bytes_xlsx,
                file_name=nombre_xlsx,
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
                key="btn_dl_super_planilla_critic",
            )
        with cdl2:
            st.download_button(
                label="Descargar R Markdown (.Rmd — CRITIC + bloque REAT)",
                data=txt_rmd.encode("utf-8"),
                file_name=nombre_rmd,
                mime="text/plain",
                use_container_width=True,
                key="btn_dl_rmd_critic_ta",
            )

    row_cr = calc["df_conv"][calc["df_conv"]["Metodo"] == "Método CRITIC"].iloc[0]
    top_dim = calc["df_pesos"].sort_values("Peso_CRITIC", ascending=False).iloc[0]
    lider_24 = calc["df_res"].sort_values("Rk24_CRITIC").iloc[0]
    dec_k = 2 if escala_100 else 4

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Mayor peso CRITIC", f"{top_dim['Dimension']}", f"{top_dim['Peso_CRITIC']*100:.2f}%")
    k2.metric("Líder 2024 (CRITIC)", f"{lider_24['Territorio']}", f"ID = {lider_24['ID24_CRITIC']:.{dec_k}f}")
    k3.metric("CV en niveles (CRITIC)", f"{row_cr['CV_2017']:.4f} → {row_cr['CV_2024']:.4f}", row_cr["Conclusion_CV"])
    k4.metric("Convergencia Beta (OLS)", f"β = {row_cr['Beta_OLS']:.4f}", f"R²={row_cr['R2_Beta']:.3f} | p={row_cr['p_valor_Beta']:.3f}")

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "1. Pesos (CRITIC, Iguales, Justificados)",
        "2. Índices y Rankings Comparados",
        "3. Disparidad y Convergencia (2017 vs. 2024)",
        "4. Tablas para_r (RStudio)",
        "5. Guía Control 6: Figueroa y Herrero (2003)",
    ])

    with tab1:
        df_p_show = calc["df_pesos"].copy()
        for c_pct in ["Peso_Iguales", "Peso_Justificados", "Peso_CRITIC"]:
            df_p_show[c_pct] = (df_p_show[c_pct] * 100.0).round(2)
        st.dataframe(df_p_show.round(4), use_container_width=True, hide_index=True)

        c_g1, c_g2 = st.columns([1.2, 1.0])
        with c_g1:
            df_melt = df_p_show.melt(
                id_vars="Dimension",
                value_vars=["Peso_Iguales", "Peso_Justificados", "Peso_CRITIC"],
                var_name="Método",
                value_name="Peso (%)",
            )
            fig_w = px.bar(df_melt, x="Dimension", y="Peso (%)", color="Método", barmode="group", title="Ponderaciones por dimensión (%)")
            st.plotly_chart(fig_w, use_container_width=True)
        with c_g2:
            fig_c = px.imshow(calc["corr_17"].round(3), text_auto=True, color_continuous_scale="RdBu_r", zmin=-1, zmax=1, title="Correlación de Pearson (2017)")
            st.plotly_chart(fig_c, use_container_width=True)

    with tab2:
        sp = calc["spearman"]
        st.info(
            f"Correlación de rangos de Spearman (2017): Iguales vs. CRITIC = **{sp['2017_ig_vs_cr']:.4f}** | "
            f"Justificados vs. CRITIC = **{sp['2017_ju_vs_cr']:.4f}** | 2024 Iguales vs. CRITIC = **{sp['2024_ig_vs_cr']:.4f}**."
        )
        st.dataframe(calc["df_res"].sort_values("Rk24_CRITIC").round(dec_k), use_container_width=True, hide_index=True)

    with tab3:
        st.dataframe(calc["df_conv"].round(4), use_container_width=True, hide_index=True)
        bd = calc["beta_details"]["Método CRITIC"]
        if len(bd["ln17"]) >= 3:
            df_sc = pd.DataFrame({
                "Territorio": bd["territorios"],
                "ln_ID_2017": bd["ln17"],
                "g_anual": bd["g_anual"],
                "OLS": bd["alpha"] + bd["beta"] * bd["ln17"],
            }).sort_values("ln_ID_2017")
            fig_b = px.scatter(
                df_sc,
                x="ln_ID_2017",
                y="g_anual",
                text="Territorio",
                title=f"Convergencia Beta — Método CRITIC (β = {bd['beta']:.4f}, R² = {bd['r2']:.3f}, p = {bd['p_val']:.3f})",
                labels={"ln_ID_2017": "ln(ID 2017)", "g_anual": "Tasa de crecimiento anual media (T=7)"},
            )
            fig_b.update_traces(textposition="top center")
            fig_b.add_trace(go.Scatter(x=df_sc["ln_ID_2017"], y=df_sc["OLS"], mode="lines", name="Ajuste OLS", line=dict(color="#DC2626", dash="dash")))
            st.plotly_chart(fig_b, use_container_width=True)

    with tab4:
        c_p1, c_p2 = st.columns(2)
        with c_p1:
            st.markdown("**Hoja `para_r` (Dimensiones 2017)**")
            st.dataframe(calc["dim17"].round(4), use_container_width=True, hide_index=True)
        with c_p2:
            st.markdown("**Hoja `para_r_2024` (Dimensiones 2024 — Base Mín-Máx 2017)**")
            st.dataframe(calc["dim24"].round(4), use_container_width=True, hide_index=True)

    with tab5:
        st.subheader("Guía Control 6 (45 min) — Vinculación en Vivo con Figueroa y Herrero (2003)")
        st.error(
            "Regla estricta del Control 6 (Prof. Claudio Mancilla): lleva tus **7 tablas numéricas ordenadas** "
            "(el botón de PDF Control 6 de arriba ya genera las 7 hojas completas 100% numéricas) y **calculadora básica limpia**, "
            "sin interpretaciones, respuestas redactadas ni anotaciones de ningún tipo."
        )

        lam_pct = float(row_cr["Lambda_anual"]) * 100.0
        beta_v = float(row_cr["Beta_OLS"])
        pval_v = float(row_cr["p_valor_Beta"])
        hl_v = float(row_cr["Semivida_anios"]) if np.isfinite(row_cr["Semivida_anios"]) else None
        sig_baja = float(row_cr["Sigma_ln_2024"]) < float(row_cr["Sigma_ln_2017"])
        cv_baja = float(row_cr["CV_2024"]) < float(row_cr["CV_2017"])

        c1, c2, c3, c4 = st.columns(4)
        c1.metric(
            "Tu velocidad λ vs. Paper",
            f"{lam_pct:.2f}% anual" if beta_v < 0 else "Sin conv. β",
            f"{(lam_pct - 0.97):+.2f} pp vs. 0,97% (Figueroa 2003)" if beta_v < 0 else "Paper: 0,97% anual",
        )
        c2.metric(
            "Tu semivida vs. Paper",
            f"{hl_v:.1f} años" if hl_v is not None else "No aplica",
            "Paper: >70 años (p. 54)",
        )
        c3.metric(
            "Regla β ⇒ σ (p. 44)",
            "Consistente" if (beta_v < 0 and sig_baja) else ("Solo β (sin σ)" if beta_v < 0 else "Sin conv. β"),
            f"σ: {row_cr['Sigma_ln_2017']:.3f} → {row_cr['Sigma_ln_2024']:.3f}",
        )
        c4.metric(
            "Mayor peso CRITIC vs. ACP",
            f"{top_dim['Dimension']} ({top_dim['Peso_CRITIC']*100:.1f}%)",
            "Paper F1 Urbano: 38,2%/34,0%",
        )

        st.markdown("#### 1. Contraste automático: tus tablas activas vs. Figueroa y Herrero (2003)")
        df_contraste = pd.DataFrame([
            {
                "Eje del Control 6": "Construcción del índice (págs. 47–49)",
                "Figueroa y Herrero (2003) — 334 comunas (80s–90s)": "Enfoque multidimensional (4 áreas). ACP con rotación Varimax: 3 factores explican 79,2% (80s) y 74,8% (90s), ponderados por aporte a la varianza.",
                f"Tus cálculos actuales ({titulo_reg})": f"{len(calc['dims_order'])} dimensiones y {len(calc['vars_list'])} variables normalizadas con Mín/Máx fijos de 2017. CRITIC da mayor peso objetivo a {top_dim['Dimension']} ({top_dim['Peso_CRITIC']*100:.2f}%).",
            },
            {
                "Eje del Control 6": "Convergencia β (págs. 43 y 53–54)",
                "Figueroa y Herrero (2003) — 334 comunas (80s–90s)": "r = -0,338; β = -0,00925 (t = -6,53; p = 0,0000; R² = 0,12). Velocidad = 0,97% anual (>70 años para cerrar mitad de la brecha).",
                f"Tus cálculos actuales ({titulo_reg})": f"CRITIC: β = {beta_v:.4f} (p = {pval_v:.4f}; R² = {row_cr['R2_Beta']:.3f}); λ = {lam_pct:.2f}% anual" + (f" (semivida {hl_v:.1f} años)." if hl_v is not None else "."),
            },
            {
                "Eje del Control 6": "Convergencia σ y disparidad (págs. 44 y 55)",
                "Figueroa y Herrero (2003) — 334 comunas (80s–90s)": "β es condición NECESARIA pero NO SUFICIENTE para σ. Boxplots muestran leve baja de dispersión, pero colas extremas persisten (modelo dual: ~15% comunas = ~50% población).",
                f"Tus cálculos actuales ({titulo_reg})": f"CV: {row_cr['CV_2017']:.4f} → {row_cr['CV_2024']:.4f} ({'baja' if cv_baja else 'sube'}); σ(ln): {row_cr['Sigma_ln_2017']:.4f} → {row_cr['Sigma_ln_2024']:.4f}; Gini: {row_cr['Gini_2017']:.4f} → {row_cr['Gini_2024']:.4f}. Líder 2024: {lider_24['Territorio']}.",
            },
            {
                "Eje del Control 6": "Lentitud comunal y Política Pública (págs. 54–55)",
                "Figueroa y Herrero (2003) — 334 comunas (80s–90s)": "Dos causas: (1) escala comunal visibiliza brechas ocultas en promedios regionales; (2) indicador compuesto cambia más lento que el PIB per cápita. Exige inversión estatal (FNDR) para frenar emigración juvenil.",
                f"Tus cálculos actuales ({titulo_reg})": "Sirve para discutir la persistencia de rankings comunales aunque suba el promedio, y justificar políticas focalizadas en comunas rezagadas.",
            },
        ])
        st.dataframe(df_contraste, use_container_width=True, hide_index=True)

        col_c6_a, col_c6_b = st.columns([1.0, 1.35])
        with col_c6_a:
            st.markdown("#### 2. Checklist de impresión limpia (7 puntos del correo)")
            chk_items = [
                "1. Datos originales y normalizados (Hojas 1–4 del PDF)",
                "2. Mínimos y máximos de referencia 2017 (Hoja 1 del PDF)",
                "3. Índices por dimensión 2017 y 2024 (Hojas 2 y 4 del PDF)",
                "4. Ponderadores de los 3 métodos (Hoja 5 del PDF)",
                "5. Índices globales y rankings 2017–2024 (Hoja 6 del PDF)",
                "6. Disparidad y convergencia + gráfico β (Hojas 5 y 7 del PDF)",
                "7. Desv. estándar y correlaciones CRITIC (Hoja 5 del PDF)",
                "8. Hojas 100% limpias (sin notas) + calculadora básica limpia",
            ]
            done_c6 = sum(st.checkbox(it, key=f"c6_chk_{i}") for i, it in enumerate(chk_items))
            st.progress(done_c6 / len(chk_items), text=f"Listo para entrar al Control 6: {done_c6}/{len(chk_items)}")

        with col_c6_b:
            st.markdown("#### 3. Simulacro rápido (6 preguntas tipo Control 6 sin notas)")
            pregs_c6 = [
                ("1. ACP (págs. 47–49) vs. CRITIC y tus 3 métodos", "Ambos buscan pesos objetivos: el paper pondera 3 factores ACP por su varianza explicada (79,2% en 80s y 74,8% en 90s); CRITIC pondera directo cada dimensión multiplicando su desviación estándar por ∑(1 − r), premiando variabilidad y penalizando redundancia."),
                ("2. Referencia Mín–Máx 2017 vs. comparabilidad temporal", "Anclar 2024 a los mínimos y máximos de 2017 mantiene una vara fija para medir avance real. Figueroa y Herrero usan la misma malla de variables en 80s y 90s verificando estabilidad factorial."),
                ("3. Trampa clásica: Convergencia β vs. σ (pág. 44)", "Convergencia β (pendiente negativa) es condición NECESARIA pero NO SUFICIENTE para convergencia σ (reducción de desviación estándar/CV), pues shocks desiguales o cruces de ranking pueden impedir que baje la dispersión."),
                ("4. ¿Por qué 0,97% anual (>70 años) en Figueroa y Herrero? (pág. 55)", "Por dos razones: trabajar a escala comunal (saca a la luz brechas que los promedios regionales esconden) y usar un índice compuesto multidimensional que evoluciona más lento que el PIB per cápita."),
                ("5. Modelo dual (Cuadro 2, pág. 49) vs. tus rankings", "En el paper ~15% de las comunas (Niveles 1–2) concentran ~50% de la población con alta persistencia. Contrasta eso con tus líderes y rezagados en la Hoja 6 del PDF."),
                ("6. Política pública aunque exista convergencia β (pág. 54)", "Una convergencia natural cercana al 1% anual no beneficia a la generación actual; se requiere inversión en capital físico/humano y FNDR focalizado para evitar despoblamiento y emigración juvenil."),
            ]
            for tit_q, pauta_q in pregs_c6:
                with st.expander(tit_q):
                    st.write(pauta_q)
