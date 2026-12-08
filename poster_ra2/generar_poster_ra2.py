#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os
import io
import sys
import types
import zipfile
import numpy as np
import pandas as pd
from PIL import Image


def _instalar_stubs():
    if "streamlit" not in sys.modules:
        st_mod = types.ModuleType("streamlit")
        st_mod.cache_data = lambda **kw: (lambda f: f)
        sys.modules["streamlit"] = st_mod
    for mod_nm in ("plotly", "plotly.express", "plotly.graph_objects", "networkx"):
        if mod_nm not in sys.modules:
            sys.modules[mod_nm] = types.ModuleType(mod_nm)


_instalar_stubs()

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from pptx import Presentation
from pptx.util import Cm, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE

WORK_DIR = os.path.expanduser(os.environ.get("POSTER_WORK_DIR", "~/poster_dgt_2026"))
REPO_DIR = os.path.join(WORK_DIR, "repo")
TPL_DIR = os.path.join(WORK_DIR, "ulagos_tpl")
OUT_DIR = os.path.join(REPO_DIR, "poster_ra2")
IMG_DIR = os.path.join(OUT_DIR, "graficos")
os.makedirs(TPL_DIR, exist_ok=True)
os.makedirs(IMG_DIR, exist_ok=True)

AUTORES_STR = os.environ.get("POSTER_AUTORES", "Oliver Muñoz y Mauricio Vargas")
REGION_OBJ = "Región del Biobío"
ANIO_0 = 2014
ANIO_T = 2024

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Calibri", "DejaVu Sans", "Arial"],
    "axes.edgecolor": "#94A3B8",
    "axes.linewidth": 0.9,
    "figure.facecolor": "#FFFFFF",
    "axes.facecolor": "#FFFFFF",
})

NAVY = RGBColor(15, 41, 74)
BLUE_ULA = RGBColor(0, 84, 159)
TEAL = RGBColor(15, 118, 110)
SLATE_DK = RGBColor(15, 23, 42)
SLATE_MD = RGBColor(51, 65, 85)
SLATE_LT = RGBColor(244, 246, 249)
ICE_BG = RGBColor(241, 245, 249)
BORDER_GR = RGBColor(203, 213, 225)
WHITE = RGBColor(255, 255, 255)
AMBER = RGBColor(217, 119, 6)


def fmt_cl(val, dec=2):
    try:
        fv = float(val)
        if not np.isfinite(fv):
            return "-"
        return f"{fv:,.{dec}f}".replace(",", "_").replace(".", ",").replace("_", ".")
    except Exception:
        return "-"


def fmt_int(val):
    try:
        return f"{int(round(float(val))):,}".replace(",", ".")
    except Exception:
        return "0"


def _limpiar_metadatos(prs, titulo):
    cp = prs.core_properties
    cp.author = AUTORES_STR
    cp.last_modified_by = AUTORES_STR
    cp.title = titulo
    cp.subject = "Desarrollo y Gestión Territorial - Ingeniería Comercial ULagos"
    cp.comments = ""
    cp.category = ""
    cp.keywords = ""


def _conectar_dbx():
    env_p = os.path.expanduser("~/.env")
    if not os.path.exists(env_p):
        return None
    import dropbox
    env = dict(
        l.strip().replace('"', "").split("=", 1)
        for l in open(env_p, encoding="utf-8")
        if "=" in l and not l.strip().startswith("#")
    )
    return dropbox.Dropbox(
        app_key=env["DROPBOX_APP_KEY"],
        app_secret=env["DROPBOX_APP_SECRET"],
        oauth2_refresh_token=env["DROPBOX_REFRESH_TOKEN"],
        timeout=90,
    )


def detectar_plantillas_ulagos(sin_dbx=False):
    if not sin_dbx:
        try:
            dbx = _conectar_dbx()
            if dbx is not None:
                res = dbx.files_list_folder("/ULAGOS")
                for e in res.entries:
                    low = e.name.lower()
                    if low.endswith((".pptx", ".docx", ".png", ".jpg", ".jpeg")):
                        dst = os.path.join(TPL_DIR, e.name)
                        _, resp = dbx.files_download(e.path_lower)
                        open(dst, "wb").write(resp.content)
        except Exception as exc:
            print(f"  [AVISO /ULAGOS] {exc}")

    ppt_tpl = doc_tpl = logo_img = None
    for fn in sorted(os.listdir(TPL_DIR)):
        fp = os.path.join(TPL_DIR, fn)
        low = fn.lower()
        if low.endswith(".pptx") and ("blanco" in low or ppt_tpl is None):
            ppt_tpl = fp
        elif low.endswith(".docx") and ("blanco" in low or doc_tpl is None):
            doc_tpl = fp
        elif low.endswith((".png", ".jpg", ".jpeg")) and "logo" in low and "oficial" not in low:
            logo_img = fp

    if logo_img is None:
        logo_auto = os.path.join(TPL_DIR, "logo_ulagos_oficial.png")
        extraido = False
        if doc_tpl and os.path.exists(doc_tpl):
            try:
                with zipfile.ZipFile(doc_tpl) as z:
                    cands = []
                    for m in z.namelist():
                        if m.startswith("word/media/") and m.lower().endswith((".png", ".jpg", ".jpeg")):
                            im = Image.open(io.BytesIO(z.read(m))).convert("RGBA")
                            w, h = im.size
                            if 1.0 <= (w / max(h, 1)) <= 4.5 and w >= 120:
                                cands.append((w * h, im))
                    if cands:
                        cands.sort(key=lambda x: x[0], reverse=True)
                        im = cands[0][1]
                        bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
                        bg.alpha_composite(im)
                        bg.convert("RGB").save(logo_auto)
                        logo_img = logo_auto
                        extraido = True
            except Exception:
                pass

        if not extraido and ppt_tpl and os.path.exists(ppt_tpl):
            try:
                with zipfile.ZipFile(ppt_tpl) as z:
                    if "ppt/media/image2.png" in z.namelist():
                        im = Image.open(io.BytesIO(z.read("ppt/media/image2.png"))).convert("RGBA")
                        arr = np.array(im)
                        h, w = arr.shape[:2]
                        is_vis = (arr[:, :, 3] > 20) & ((arr[:, :, 0] < 245) | (arr[:, :, 1] < 245) | (arr[:, :, 2] < 245))
                        tl = is_vis[:int(h * 0.24), :int(w * 0.22)]
                        ys, xs = np.where(tl)
                        if len(ys):
                            pad = 12
                            crop = im.crop((max(0, int(xs.min()) - pad), max(0, int(ys.min()) - pad), min(w, int(xs.max()) + pad), min(h, int(ys.max()) + pad)))
                            bg = Image.new("RGBA", crop.size, (255, 255, 255, 255))
                            bg.alpha_composite(crop)
                            bg.convert("RGB").save(logo_auto)
                            logo_img = logo_auto
            except Exception:
                pass

    return ppt_tpl, doc_tpl, logo_img


def cargar_motores_y_calcular():
    orig_cwd = os.getcwd()
    os.chdir(REPO_DIR)
    if REPO_DIR not in sys.path:
        sys.path.insert(0, REPO_DIR)

    import motor_sii_exportador as msii
    import motor_critic_trabajo_autonomo as mcritic
    import motor_redes_dinamicas_dini as mdini

    ruta_sii = os.path.join(REPO_DIR, msii.ARCHIVO_DEFAULT_REPO)
    df_sii, meta = msii.cargar_base_nacional_sii(ruta_sii)
    col_reg = meta["col_region"]
    reg_match = REGION_OBJ
    if col_reg and col_reg in df_sii.columns:
        for r in df_sii[col_reg].dropna().astype(str).str.strip().unique():
            if "biob" in msii._normalizar_texto(r):
                reg_match = r
                break

    var_sii = msii._buscar_columna(df_sii.columns, ["Ventas anuales en UF"]) or meta["columnas_metricas"][0]
    anios = sorted(df_sii[meta["col_anio"]].dropna().unique().tolist())
    a0 = ANIO_0 if ANIO_0 in anios else anios[0]
    at = ANIO_T if ANIO_T in anios else anios[-1]

    V0, Vt = msii.construir_matrices_region(df_sii, meta, reg_match, a0, at, var_sii)
    res_sii = msii.calcular_todo_el_ramo(V0, Vt, a0, at, alpha_hk=2.0)

    df_ss = res_sii["df_shift_share"].copy()
    pobs_24 = msii._obtener_poblacion_comunas(list(df_ss["Comuna"]))
    T_per = max(int(at) - int(a0), 1)
    v0_arr = df_ss[f"Nivel_{a0}"].values.astype(float)
    vt_arr = df_ss[f"Nivel_{at}"].values.astype(float)
    tpa_pct = np.where((v0_arr > 0) & (vt_arr > 0), ((vt_arr / v0_arr) ** (1.0 / T_per) - 1.0) * 100.0, 0.0)
    tot_0 = res_sii["totales"]["total_reg_0"]
    tot_t = res_sii["totales"]["total_reg_t"]
    tpa_reg = (((tot_t / tot_0) ** (1.0 / T_per)) - 1.0) * 100.0 if tot_0 > 0 and tot_t > 0 else 0.0
    pob_arr = np.array(pobs_24, dtype=float) if pobs_24 else np.ones(len(df_ss))
    pc_arr = vt_arr / np.maximum(pob_arr, 1.0)
    umbral_x = tot_t / max(float(np.sum(pob_arr)), 1.0)
    cuads = [
        "Dinámica" if (pc_arr[i] >= umbral_x and tpa_pct[i] >= tpa_reg)
        else ("Emergente" if (pc_arr[i] < umbral_x and tpa_pct[i] >= tpa_reg)
        else ("Estancada" if (pc_arr[i] >= umbral_x and tpa_pct[i] < tpa_reg)
        else "En retroceso"))
        for i in range(len(df_ss))
    ]
    df_silva = pd.DataFrame({
        "Comuna": df_ss["Comuna"].values,
        "V0": v0_arr, "Vt": vt_arr, "Pob24": pob_arr,
        "Ventas_pc": pc_arr, "TPA_pct": tpa_pct, "Cuadrante": cuads,
        "ET": df_ss["Efecto_Total_ET"].values,
        "EE": df_ss["Efecto_Estructural_EE"].values,
        "ED": df_ss["Efecto_Diferencial_ED"].values,
    })

    nom_r, rol_r, xs_r, ys_r, enl_r, _ = mdini.obtener_topologia_dini(
        "7. Caso Control 4: Clúster Forestal-Maderero PymeMad (Biobío)"
    )
    res_red, df_nodos = mdini.calcular_metricas_red_en_paso(nom_r, rol_r, enl_r)

    datos_ot = msii.construir_datos_ot_region(reg_match, res_sii, dimension_ot=msii.DIMENSIONES_GUTTMAN_OT[0])
    df_rond, _, _, _, _ = msii.calcular_rondinelli_df(datos_ot["df_guttman"], datos_ot["df_censo"])
    df_aisl = msii.calcular_aislamiento_df(datos_ot["df_aislamiento"])

    df17_u6, df24_u6, meta_u6, info_u6 = mcritic._datos_default_region(reg_match)
    dims_u6 = list(dict.fromkeys(meta_u6["Dimension"].tolist()))
    pesos_just = {
        d: (35.0 if i == 0 and len(dims_u6) == 4 else (25.0 if i == 1 and len(dims_u6) == 4 else (20.0 if len(dims_u6) == 4 else 100.0 / len(dims_u6))))
        for i, d in enumerate(dims_u6)
    }
    calc_u6 = mcritic.calcular_motor_critic_completo(
        df17=df17_u6, df24=df24_u6, meta_vars=meta_u6,
        pesos_justificados=pesos_just, recortar_2024_01=False, escala_100=True,
    )

    os.chdir(orig_cwd)
    return {
        "region": reg_match, "anio_0": a0, "anio_t": at, "var_sii": var_sii,
        "res_sii": res_sii, "df_silva": df_silva, "umbral_x": umbral_x, "tpa_reg": tpa_reg,
        "u4": {"nombres": nom_r, "roles": rol_r, "xs": xs_r, "ys": ys_r, "enlaces": enl_r, "res": res_red, "nodos": df_nodos},
        "u5": {"ot": datos_ot, "rond": df_rond, "aisl": df_aisl},
        "u6": {"calc": calc_u6, "info": info_u6},
    }


def _pie_fuente(fig, texto):
    fig.text(0.012, 0.012, texto, fontsize=8.3, color="#475569", style="italic")


def generar_graficos(data):
    a0, at = data["anio_0"], data["anio_t"]
    rutas = {}

    df_s = data["df_silva"].copy()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.4, 4.65), dpi=300, gridspec_kw={"width_ratios": [1.35, 1.0]})
    col_map = {"Dinámica": "#15803D", "Emergente": "#1D4ED8", "Estancada": "#D97706", "En retroceso": "#DC2626"}
    for cuad, col in col_map.items():
        sub = df_s[df_s["Cuadrante"] == cuad]
        if not sub.empty:
            ax1.scatter(sub["Ventas_pc"], sub["TPA_pct"], s=62, color=col, alpha=0.88, edgecolors="white", lw=0.8, label=f"{cuad} ({len(sub)})", zorder=3)
    ax1.axvline(data["umbral_x"], color="#0F294A", ls="--", lw=1.1, alpha=0.75)
    ax1.axhline(data["tpa_reg"], color="#DC2626", ls="--", lw=1.1, alpha=0.75)
    clave = set(df_s.nlargest(4, "Ventas_pc")["Comuna"]).union(
        set(df_s.nlargest(3, "TPA_pct")["Comuna"]), set(df_s.nsmallest(2, "TPA_pct")["Comuna"]),
        {"Concepción", "Los Ángeles", "Talcahuano", "Coronel"},
    )
    for _, r in df_s[df_s["Comuna"].isin(clave)].iterrows():
        ax1.annotate(r["Comuna"], (r["Ventas_pc"], r["TPA_pct"]), xytext=(4, 3), textcoords="offset points", fontsize=7.5, color="#0F172A", fontweight="bold")
    ax1.set_title(f"Tipología de Silva Lira ({a0}-{at})", fontsize=10.5, fontweight="bold", color="#0F294A")
    ax1.set_xlabel(f"Ventas per cápita {at} (UF por habitante)", fontsize=8.8, fontweight="bold")
    ax1.set_ylabel(f"Crecimiento anual promedio {a0}-{at} (%)", fontsize=8.8, fontweight="bold")
    ax1.grid(True, ls=":", alpha=0.45)
    ax1.legend(fontsize=7.4, loc="best", framealpha=0.92)

    df_top_m = df_s.reindex(df_s["ET"].abs().sort_values(ascending=False).index).head(6).iloc[::-1]
    y_pos = np.arange(len(df_top_m))
    ax2.barh(y_pos + 0.18, df_top_m["EE"] / 1e6, height=0.34, color="#1D4ED8", label="Efecto estructural (EE)")
    ax2.barh(y_pos - 0.18, df_top_m["ED"] / 1e6, height=0.34, color="#EA580C", label="Efecto diferencial (ED)")
    ax2.axvline(0, color="#334155", lw=0.9)
    ax2.set_yticks(y_pos)
    ax2.set_yticklabels(df_top_m["Comuna"], fontsize=8.2)
    ax2.set_title(f"Descomposición MADE en 6 comunas ({a0}-{at})", fontsize=10.5, fontweight="bold", color="#0F294A")
    ax2.set_xlabel("Variación en millones de UF", fontsize=8.8, fontweight="bold")
    ax2.grid(True, axis="x", ls=":", alpha=0.45)
    ax2.legend(fontsize=7.3, loc="lower right", framealpha=0.92)
    _pie_fuente(fig, f"Fuente: Elaboración propia con datos del SII ({a0}-{at}) y Censo 2024 del INE. Región del Biobío (33 comunas).")
    fig.tight_layout(rect=[0, 0.045, 1, 1])
    rutas["u1"] = os.path.join(IMG_DIR, "grafico_1_crecimiento.png")
    fig.savefig(rutas["u1"], dpi=300)
    plt.close(fig)

    custom_u2 = os.path.join(WORK_DIR, "mapa_u2.png")
    if os.path.exists(custom_u2):
        rutas["u2"] = custom_u2
    else:
        df_esp = data["res_sii"]["df_especializacion"].merge(data["u5"]["ot"]["df_censo"][["Comuna", "Provincia"]], on="Comuna", how="left")
        df_esp["Provincia"] = df_esp["Provincia"].fillna("Biobío")
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.4, 4.65), dpi=300, gridspec_kw={"width_ratios": [1.1, 1.25]})
        for pr, col in {"Concepción": "#1D4ED8", "Biobío": "#0F766E", "Arauco": "#D97706"}.items():
            sub = df_esp[df_esp["Provincia"] == pr]
            if not sub.empty:
                ax1.scatter(sub[f"Qr_Especializacion_{at}"], sub["CRr_Reestructuracion"],
                            s=45 + sub[f"Part_Reg_{at}_%"] * 12, color=col, alpha=0.85, edgecolors="white", lw=0.8, label=f"Prov. de {pr} ({len(sub)})")
        for _, r in df_esp.nlargest(6, f"Part_Reg_{at}_%").iterrows():
            ax1.annotate(r["Comuna"], (r[f"Qr_Especializacion_{at}"], r["CRr_Reestructuracion"]), xytext=(4, 3), textcoords="offset points", fontsize=7.5, fontweight="bold")
        ax1.set_title("Especialización (Qr) y reestructuración (CRr)", fontsize=10.3, fontweight="bold", color="#0F294A")
        ax1.set_xlabel(f"Coeficiente de especialización Qr ({at})", fontsize=8.8, fontweight="bold")
        ax1.set_ylabel(f"Coeficiente de reestructuración CRr ({a0}-{at})", fontsize=8.8, fontweight="bold")
        ax1.grid(True, ls=":", alpha=0.45)
        ax1.legend(fontsize=7.3, loc="upper left", framealpha=0.92)

        Qt, Vt = data["res_sii"]["Q_ij_t"], data["res_sii"]["Vt"]
        top_coms = list(Vt.sum(axis=0).nlargest(8).index)
        top_rubs = list(Vt.sum(axis=1).nlargest(7).index)
        im = ax2.imshow(Qt.loc[top_rubs, top_coms].clip(upper=4.0).values, cmap="YlOrRd", aspect="auto", vmin=0, vmax=3.0)
        ax2.set_xticks(range(len(top_coms)))
        ax2.set_xticklabels([c[:11] for c in top_coms], rotation=32, ha="right", fontsize=7.6)
        ax2.set_yticks(range(len(top_rubs)))
        ax2.set_yticklabels([r[:24] + ("..." if len(r) > 24 else "") for r in top_rubs], fontsize=7.4)
        for ii in range(len(top_rubs)):
            for jj in range(len(top_coms)):
                vq = float(Qt.loc[top_rubs[ii], top_coms[jj]])
                ax2.text(jj, ii, f"{vq:.1f}", ha="center", va="center", fontsize=6.9,
                         fontweight="bold" if vq > 1.0 else "normal", color="white" if vq >= 2.0 else "#0F172A")
        ax2.set_title(f"Cociente de localización Qij ({at}, >1 indica especialización)", fontsize=10.0, fontweight="bold", color="#0F294A")
        fig.colorbar(im, ax=ax2, fraction=0.04, pad=0.02).ax.tick_params(labelsize=7.2)
        _pie_fuente(fig, f"Fuente: Elaboración propia con datos del SII ({a0}-{at}, ventas anuales en UF). Región del Biobío (33 comunas).")
        fig.tight_layout(rect=[0, 0.045, 1, 1])
        rutas["u2"] = os.path.join(IMG_DIR, "grafico_2_espacio.png")
        fig.savefig(rutas["u2"], dpi=300)
        plt.close(fig)

    mb = data["res_sii"]["metricas_beta"]
    df_b = data["res_sii"]["df_beta_comunas"].sort_values(f"ln_Y_{a0}")
    df_rt = data["res_sii"]["df_reat_resumen"]
    g0 = float(df_rt.loc[df_rt["Indicador_REAT"].str.contains("Gini Estándar"), f"Año_{a0}"].iloc[0])
    gt = float(df_rt.loc[df_rt["Indicador_REAT"].str.contains("Gini Estándar"), f"Año_{at}"].iloc[0])
    s0 = float(df_rt.loc[df_rt["Indicador_REAT"].str.contains("Sigma"), f"Año_{a0}"].iloc[0])
    st_v = float(df_rt.loc[df_rt["Indicador_REAT"].str.contains("Sigma"), f"Año_{at}"].iloc[0])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.4, 4.65), dpi=300)
    ax1.scatter(df_b[f"ln_Y_{a0}"], df_b["Tasa_Crec_Anual_Log"] * 100.0, s=54, color="#1D4ED8", alpha=0.85, edgecolors="white", lw=0.7)
    ax1.plot(df_b[f"ln_Y_{a0}"], df_b["Prediccion_OLS"] * 100.0, color="#DC2626", ls="--", lw=1.8,
             label=f"Ajuste OLS: β = {fmt_cl(mb['beta'],4)}, R² = {fmt_cl(mb['r2'],3)}, p = {fmt_cl(mb['p_value'],3)}")
    ax1.axhline(0, color="#94A3B8", lw=0.8)
    for _, r in pd.concat([df_b.head(2), df_b.tail(3)]).drop_duplicates().iterrows():
        ax1.annotate(r["Comuna"], (r[f"ln_Y_{a0}"], r["Tasa_Crec_Anual_Log"] * 100.0), xytext=(4, 3), textcoords="offset points", fontsize=7.4, fontweight="bold")
    ax1.set_title(f"Convergencia beta en ventas comunales ({a0}-{at})", fontsize=10.4, fontweight="bold", color="#0F294A")
    ax1.set_xlabel(f"Logaritmo de ventas UF en {a0}", fontsize=8.8, fontweight="bold")
    ax1.set_ylabel("Crecimiento anual logarítmico (%)", fontsize=8.8, fontweight="bold")
    ax1.grid(True, ls=":", alpha=0.45)
    ax1.legend(fontsize=7.5, loc="best", framealpha=0.92)

    ax2.plot([0, 1], [0, 1], color="#64748B", ls="--", lw=1.1, label="Equidad perfecta")
    ax2.plot(mb["lorenz_p_0"], mb["lorenz_l_0"], color="#2563EB", lw=2.0, label=f"{a0} (Gini = {fmt_cl(g0,3)}, σ = {fmt_cl(s0,3)})")
    ax2.plot(mb["lorenz_p_t"], mb["lorenz_l_t"], color="#DC2626", lw=2.0, label=f"{at} (Gini = {fmt_cl(gt,3)}, σ = {fmt_cl(st_v,3)})")
    ax2.fill_between(mb["lorenz_p_t"], mb["lorenz_l_t"], mb["lorenz_p_t"], color="#FCA5A5", alpha=0.18)
    ax2.set_title(f"Curva de Lorenz y desigualdad ({a0} y {at})", fontsize=10.4, fontweight="bold", color="#0F294A")
    ax2.set_xlabel("Proporción acumulada de comunas", fontsize=8.8, fontweight="bold")
    ax2.set_ylabel("Proporción acumulada de ventas (UF)", fontsize=8.8, fontweight="bold")
    ax2.grid(True, ls=":", alpha=0.45)
    ax2.legend(fontsize=7.5, loc="upper left", framealpha=0.92)
    _pie_fuente(fig, f"Fuente: Elaboración propia con datos del SII ({a0}-{at}, ventas anuales en UF). Región del Biobío (33 comunas).")
    fig.tight_layout(rect=[0, 0.045, 1, 1])
    rutas["u3"] = os.path.join(IMG_DIR, "grafico_3_convergencia.png")
    fig.savefig(rutas["u3"], dpi=300)
    plt.close(fig)

    u4 = data["u4"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.4, 4.65), dpi=300, gridspec_kw={"width_ratios": [1.3, 1.0]})
    xs, ys = u4["xs"], u4["ys"]
    grados = u4["res"]["matriz_A"].sum(axis=1)
    for u_i, v_i in u4["enlaces"]:
        ax1.plot([xs[u_i], xs[v_i]], [ys[u_i], ys[v_i]], color="#1D4ED8" if (u_i == 0 or v_i == 0) else "#94A3B8", lw=2.2 if (u_i == 0 or v_i == 0) else 1.2, alpha=0.8, zorder=1)
    ax1.scatter(xs, ys, s=220 + grados * 95, c=grados, cmap="YlOrRd", vmin=0, vmax=max(grados) + 1, edgecolors="#0F172A", lw=1.4, zorder=3)
    for i, nom in enumerate(u4["nombres"]):
        ax1.text(xs[i], ys[i], str(grados[i]), ha="center", va="center", fontsize=8.5, fontweight="bold", color="white" if grados[i] >= 5 else "#0F172A", zorder=4)
        ax1.text(xs[i], ys[i] + (0.19 if ys[i] >= 0 else -0.23), nom, ha="center", va="center", fontsize=7.6, fontweight="bold",
                 bbox=dict(boxstyle="round,pad=0.18", fc="#FFFFFF", ec="#CBD5E1", alpha=0.92), zorder=5)
    ax1.set_xlim(-1.65, 1.65)
    ax1.set_ylim(-1.45, 1.45)
    ax1.axis("off")
    ax1.set_title(f"Red forestal-maderera PymeMad (D = {fmt_cl(u4['res']['densidad_pct'],1)}%, GC = {fmt_cl(u4['res']['gradiente_conc_pct'],1)}%)", fontsize=10.0, fontweight="bold", color="#0F294A")

    df_nd = u4["nodos"].iloc[::-1]
    ax2.barh(df_nd["Empresa_Actor"], df_nd["Grado_Vinculos_ki"], color=["#DC2626" if k == u4["res"]["k_max"] else "#1D4ED8" for k in df_nd["Grado_Vinculos_ki"]], alpha=0.9)
    for idx_b, (_, rb) in enumerate(df_nd.iterrows()):
        ax2.text(rb["Grado_Vinculos_ki"] + 0.12, idx_b, f"k = {int(rb['Grado_Vinculos_ki'])} ({rb['Centralidad_Grado_%']:.0f}%)", va="center", fontsize=7.6, fontweight="bold")
    ax2.set_xlim(0, max(grados) + 2.3)
    ax2.set_xlabel("Vínculos activos por actor (grado nodal k)", fontsize=8.8, fontweight="bold")
    ax2.set_title("Centralidad de actores en la red (Dini, 2010)", fontsize=10.1, fontweight="bold", color="#0F294A")
    ax2.tick_params(axis="y", labelsize=7.7)
    ax2.grid(True, axis="x", ls=":", alpha=0.45)
    _pie_fuente(fig, f"Fuente: Elaboración propia según metodología de Dini (2010) y CEPAL (n = {u4['res']['n']} actores, L = {u4['res']['L']} vínculos). Clúster forestal-maderero del Biobío.")
    fig.tight_layout(rect=[0, 0.045, 1, 1])
    rutas["u4"] = os.path.join(IMG_DIR, "grafico_4_redes_spl.png")
    fig.savefig(rutas["u4"], dpi=300)
    plt.close(fig)

    df_r, df_a, ot = data["u5"]["rond"], data["u5"]["aisl"], data["u5"]["ot"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.4, 4.65), dpi=300, gridspec_kw={"width_ratios": [1.25, 1.0]})
    ax1.scatter(df_r["Poblacion_2024"] / 1000.0, df_r["Indice_Rondinelli"], s=65 + df_r["Total_Funciones"] * 14, color="#0F766E", alpha=0.88, edgecolors="white", lw=0.9)
    for idx_i, r in df_r.iterrows():
        ax1.annotate(f"{r['Comuna']} ({r['Indice_Rondinelli']:.0f})", (r["Poblacion_2024"] / 1000.0, r["Indice_Rondinelli"]),
                     xytext=(4, 6 if idx_i % 2 == 0 else -11), textcoords="offset points", fontsize=7.4, fontweight="bold")
    ax1.set_title(f"Centralidad de Rondinelli (IP4 2024 = {fmt_cl(ot['ip4_24'],3)})", fontsize=10.1, fontweight="bold", color="#0F294A")
    ax1.set_xlabel("Población Censo 2024 (miles de habitantes)", fontsize=8.8, fontweight="bold")
    ax1.set_ylabel("Índice de centralidad funcional (puntos)", fontsize=8.8, fontweight="bold")
    ax1.grid(True, ls=":", alpha=0.45)

    extremos = pd.concat([df_a.head(4), df_a.tail(4)]).iloc[::-1]
    prom_a = float(df_a["Indice_Aislamiento_%"].mean())
    ax2.barh(extremos["Comuna_Localidad"], extremos["Indice_Aislamiento_%"], color=["#DC2626" if v >= prom_a else "#0F766E" for v in extremos["Indice_Aislamiento_%"]], alpha=0.88)
    ax2.axvline(prom_a, color="#0F294A", ls="--", lw=1.2, label=f"Promedio regional: {fmt_cl(prom_a,1)}%")
    for i_b, (_, rb) in enumerate(extremos.iterrows()):
        ax2.text(rb["Indice_Aislamiento_%"] + 0.8, i_b, f"{fmt_cl(rb['Indice_Aislamiento_%'],1)}%", va="center", fontsize=7.5, fontweight="bold")
    ax2.set_xlim(0, 112)
    ax2.set_xlabel("Índice de aislamiento vial (%)", fontsize=8.8, fontweight="bold")
    ax2.set_title("Conectividad vial: extremos regionales (33 comunas)", fontsize=10.0, fontweight="bold", color="#0F294A")
    ax2.tick_params(axis="y", labelsize=7.8)
    ax2.grid(True, axis="x", ls=":", alpha=0.45)
    ax2.legend(fontsize=7.3, loc="lower right", framealpha=0.92)
    _pie_fuente(fig, "Fuente: Elaboración propia con datos de los Censos 2017 y 2024 (INE), servicios a la producción y red vial pavimentada (MOP). Región del Biobío.")
    fig.tight_layout(rect=[0, 0.045, 1, 1])
    rutas["u5"] = os.path.join(IMG_DIR, "grafico_5_ordenamiento.png")
    fig.savefig(rutas["u5"], dpi=300)
    plt.close(fig)

    c6 = data["u6"]["calc"]
    df_w = c6["df_pesos"]
    bd = c6["beta_details"]["Método CRITIC"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.4, 4.65), dpi=300, gridspec_kw={"width_ratios": [1.0, 1.3]})
    x_w = np.arange(len(df_w))
    w_bar = 0.27
    ax1.bar(x_w - w_bar, df_w["Peso_Iguales"] * 100, width=w_bar, color="#94A3B8", label="Pesos iguales")
    ax1.bar(x_w, df_w["Peso_Justificados"] * 100, width=w_bar, color="#3B82F6", label="Pesos justificados")
    ax1.bar(x_w + w_bar, df_w["Peso_CRITIC"] * 100, width=w_bar, color="#0F294A", label="CRITIC")
    for i_w, val_c in enumerate(df_w["Peso_CRITIC"] * 100):
        ax1.text(i_w + w_bar, val_c + 0.8, f"{val_c:.1f}%", ha="center", va="bottom", fontsize=7.4, fontweight="bold", color="#0F294A")
    ax1.set_xticks(x_w)
    ax1.set_xticklabels([d.replace("_", "\n") for d in df_w["Dimension"]], fontsize=7.8, fontweight="bold")
    ax1.set_ylim(0, max(df_w["Peso_CRITIC"].max(), df_w["Peso_Justificados"].max()) * 125)
    ax1.set_ylabel("Ponderación (%)", fontsize=8.8, fontweight="bold")
    ax1.set_title("Ponderación por dimensión (año base 2017)", fontsize=10.2, fontweight="bold", color="#0F294A")
    ax1.grid(True, axis="y", ls=":", alpha=0.45)
    ax1.legend(fontsize=7.2, loc="upper right", framealpha=0.92)

    ln17 = np.asarray(bd["ln17"], dtype=float)
    g_an = np.asarray(bd["g_anual"], dtype=float) * 100.0
    terrs = bd["territorios"]
    ax2.scatter(ln17, g_an, s=55, color="#1D4ED8", alpha=0.86, edgecolors="white", lw=0.7)
    if len(ln17) >= 2:
        ord_i = np.argsort(ln17)
        ax2.plot(ln17[ord_i], (bd["alpha"] + bd["beta"] * ln17[ord_i]) * 100.0, color="#DC2626", ls="--", lw=1.8,
                 label=f"β = {fmt_cl(bd['beta'],4)}, R² = {fmt_cl(bd['r2'],3)}, p = {fmt_cl(bd['p_val'],3)}")
        for ii in dict.fromkeys(list(ord_i[:2]) + list(ord_i[-3:])):
            ax2.annotate(terrs[ii], (ln17[ii], g_an[ii]), xytext=(4, 3), textcoords="offset points", fontsize=7.4, fontweight="bold")
    ax2.axhline(0, color="#94A3B8", lw=0.8)
    ax2.set_title("Convergencia beta del índice CRITIC (2017-2024)", fontsize=10.1, fontweight="bold", color="#0F294A")
    ax2.set_xlabel("Logaritmo del índice CRITIC en 2017", fontsize=8.8, fontweight="bold")
    ax2.set_ylabel("Crecimiento anual promedio (%, T = 7)", fontsize=8.8, fontweight="bold")
    ax2.grid(True, ls=":", alpha=0.45)
    ax2.legend(fontsize=7.4, loc="best", framealpha=0.92)
    _pie_fuente(fig, "Fuente: Elaboración propia con datos del SII, INE, SINIM-SUBDERE y MDSF (2017 y 2024, escala 0 a 100). Región del Biobío (33 comunas).")
    fig.tight_layout(rect=[0, 0.045, 1, 1])
    rutas["u6"] = os.path.join(IMG_DIR, "grafico_6_desarrollo_critic.png")
    fig.savefig(rutas["u6"], dpi=300)
    plt.close(fig)

    return rutas


def _textos_naturales(data):
    a0, at = data["anio_0"], data["anio_t"]
    df_s = data["df_silva"]
    tot = data["res_sii"]["totales"]
    mb = data["res_sii"]["metricas_beta"]
    df_rt = data["res_sii"]["df_reat_resumen"]
    df_esp = data["res_sii"]["df_especializacion"]
    u4r, u4n = data["u4"]["res"], data["u4"]["nodos"]
    ot, df_r, df_a = data["u5"]["ot"], data["u5"]["rond"], data["u5"]["aisl"]
    c6 = data["u6"]["calc"]
    rc6 = c6["df_conv"][c6["df_conv"]["Metodo"] == "Método CRITIC"].iloc[0]
    top_w = c6["df_pesos"].sort_values("Peso_CRITIC", ascending=False).iloc[0]
    dim_top_lbl = str(top_w["Dimension"]).replace("_", " ")
    lid6 = c6["df_res"].sort_values("Rk24_CRITIC").iloc[0]
    rez6 = c6["df_res"].sort_values("Rk24_CRITIC").iloc[-1]

    n_din = int((df_s["Cuadrante"] == "Dinámica").sum())
    n_eme = int((df_s["Cuadrante"] == "Emergente").sum())
    lider_v = df_s.sort_values("Vt", ascending=False).iloc[0]
    lider_pc = df_s.sort_values("Ventas_pc", ascending=False).iloc[0]
    top_qr = df_esp.sort_values(f"Qr_Especializacion_{at}", ascending=False).iloc[0]
    top_cr = df_esp.sort_values("CRr_Reestructuracion", ascending=False).iloc[0]

    g0 = float(df_rt.loc[df_rt["Indicador_REAT"].str.contains("Gini Estándar"), f"Año_{a0}"].iloc[0])
    gt = float(df_rt.loc[df_rt["Indicador_REAT"].str.contains("Gini Estándar"), f"Año_{at}"].iloc[0])
    th_t = float(df_rt.loc[df_rt["Indicador_REAT"].str.contains("Theil"), f"Año_{at}"].iloc[0])
    s0 = float(df_rt.loc[df_rt["Indicador_REAT"].str.contains("Sigma"), f"Año_{a0}"].iloc[0])
    st_v = float(df_rt.loc[df_rt["Indicador_REAT"].str.contains("Sigma"), f"Año_{at}"].iloc[0])
    hk_t = float(df_rt.loc[df_rt["Indicador_REAT"].str.contains("Hannah-Kay"), f"Año_{at}"].iloc[0])

    top_ron = df_r.sort_values("Indice_Rondinelli", ascending=False).iloc[0]
    mej_ais, peor_ais = df_a.iloc[0], df_a.iloc[-1]
    prom_ais = float(df_a["Indice_Aislamiento_%"].mean())
    conv_u3_txt = "convergencia beta" if mb["beta"] < 0 else "divergencia beta"
    conv_u6_txt = "convergencia beta" if rc6["Beta_OLS"] < 0 else "divergencia beta"

    unidades = [
        {
            "num": "Unidad 1: Crecimiento económico",
            "titulo": f"Expansión regional de {fmt_cl(tot['tasa_var_reg'],1)}% con {n_din} comunas dinámicas y {n_eme} emergentes",
            "img_key": "u1",
            "nota_tiempo": "Tiempo sugerido: 50 segundos. Comentar el crecimiento regional acumulado, las comunas líderes en Silva Lira y la diferencia entre efecto estructural y diferencial en MADE.",
            "bullets": [
                f"Entre {a0} y {at}, las ventas regionales crecieron de {fmt_cl(tot['total_reg_0']/1e6,1)} a {fmt_cl(tot['total_reg_t']/1e6,1)} millones de UF, a una tasa anual promedio de {fmt_cl(data['tpa_reg'],2)}%.",
                f"{lider_v['Comuna']} concentra el mayor volumen total y {lider_pc['Comuna']} alcanza el mayor nivel per cápita ({fmt_cl(lider_pc['Ventas_pc'],1)} UF por habitante).",
                "Al descomponer el crecimiento con MADE, se observa que el dinamismo fuera del Gran Concepción depende fuertemente de factores locales de competitividad (efecto diferencial).",
            ],
        },
        {
            "num": "Unidad 2: Espacio y economía",
            "titulo": f"Especialización productiva marcada (Qr hasta {fmt_cl(top_qr[f'Qr_Especializacion_{at}'],2)}) y fuerte aglomeración urbana",
            "img_key": "u2",
            "nota_tiempo": "Tiempo sugerido: 50 segundos. Explicar cómo Qij > 1 separa servicios e industria en Concepción-Talcahuano frente a la base agroforestal de Biobío y Arauco.",
            "bullets": [
                f"{top_qr['Comuna']} presenta la mayor especialización relativa en {at} (Qr = {fmt_cl(top_qr[f'Qr_Especializacion_{at}'],3)}), mientras {top_cr['Comuna']} registra el mayor cambio estructural (CRr = {fmt_cl(top_cr['CRr_Reestructuracion'],3)}).",
                "Los cocientes de localización (Qij > 1) muestran una concentración clara de servicios e industria en Concepción y Talcahuano, frente a rubros silvoagropecuarios en las provincias de Biobío y Arauco.",
                "Esta distribución responde a economías de aglomeración que favorecen al polo metropolitano y elevan los costos de acceso en las comunas periféricas.",
            ],
        },
        {
            "num": "Unidad 3: Disparidades y convergencia",
            "titulo": f"Concentración económica alta (Gini {fmt_cl(gt,3)}) con señal de {conv_u3_txt} (β = {fmt_cl(mb['beta'],4)})",
            "img_key": "u3",
            "nota_tiempo": "Tiempo sugerido: 55 segundos. Destacar que el índice de Gini sigue alto y recordar que convergencia beta no garantiza por sí sola convergencia sigma.",
            "bullets": [
                f"La regresión de convergencia beta sobre ventas comunales entrega una pendiente β = {fmt_cl(mb['beta'],4)} (R² = {fmt_cl(mb['r2'],3)} y p = {fmt_cl(mb['p_value'],3)}).",
                f"Entre {a0} y {at}, la desviación estándar logarítmica σ pasó de {fmt_cl(s0,3)} a {fmt_cl(st_v,3)} y el coeficiente de Gini de {fmt_cl(g0,3)} a {fmt_cl(gt,3)} (Theil = {fmt_cl(th_t,3)}).",
                f"El índice de Hannah-Kay (HK = {fmt_cl(hk_t,2)}) indica que la actividad económica de las 33 comunas se concentra como si operaran solo cerca de {fmt_cl(hk_t,1)} polos equivalentes.",
            ],
        },
        {
            "num": "Unidad 4: Sistemas productivos locales",
            "titulo": f"Red forestal PymeMad con alta densidad ({fmt_cl(u4r['densidad_pct'],1)}%) y liderazgo compartido (GC {fmt_cl(u4r['gradiente_conc_pct'],1)}%)",
            "img_key": "u4",
            "nota_tiempo": "Tiempo sugerido: 55 segundos. Explicar densidad y gradiente de concentración (Dini 2010) y por qué conviene escalar hacia remanufactura y CLT (CEPAL).",
            "bullets": [
                f"La red analizada reúne {u4r['n']} actores y {u4r['L']} vínculos activos, logrando una densidad de {fmt_cl(u4r['densidad_pct'],1)}% que refleja cooperación horizontal sostenida.",
                f"El gradiente de concentración moderado ({fmt_cl(u4r['gradiente_conc_pct'],1)}%) muestra liderazgo compartido entre {u4n.iloc[0]['Empresa_Actor']} y {u4n.iloc[1]['Empresa_Actor']} (k = {u4r['k_max']}), reduciendo el riesgo de depender de una sola empresa ancla.",
                "El principal desafío en la cadena de valor es avanzar en escalamiento funcional hacia remanufactura, madera estructural (CLT) y mejor abastecimiento de trozas.",
            ],
        },
        {
            "num": "Unidad 5: Ordenamiento territorial",
            "titulo": f"Sistema urbano {ot['cat_ip4'].lower()} (IP4 = {fmt_cl(ot['ip4_24'],3)}) y aislamiento vial promedio de {fmt_cl(prom_ais,1)}%",
            "img_key": "u5",
            "nota_tiempo": "Tiempo sugerido: 55 segundos. Comentar el cambio censal 2017-2024, la bicentralidad en Rondinelli (Concepción y Los Ángeles) y la brecha de aislamiento vial.",
            "bullets": [
                f"La población regional creció de {fmt_int(ot['pob_reg_17'])} habitantes en 2017 a {fmt_int(ot['pob_reg_24'])} en 2024, manteniendo una estructura urbana {ot['cat_ip4'].lower()} (IP4 = {fmt_cl(ot['ip4_24'],3)}, valor {ot['cod_ip4']}).",
                f"La matriz de Rondinelli en servicios a la producción confirma dos grandes polos funcionales: {top_ron['Comuna']} y Los Ángeles encabezan la región con {fmt_cl(top_ron['Indice_Rondinelli'],1)} puntos.",
                f"En conectividad vial directa asfaltada, {mej_ais['Comuna_Localidad']} es la comuna mejor conectada ({fmt_cl(mej_ais['Indice_Aislamiento_%'],1)}% de aislamiento), en contraste con {peor_ais['Comuna_Localidad']} ({fmt_cl(peor_ais['Indice_Aislamiento_%'],1)}%).",
            ],
        },
        {
            "num": "Unidad 6: Desarrollo económico (CRITIC)",
            "titulo": f"Índice CRITIC (2017-2024): {dim_top_lbl} concentra {fmt_cl(top_w['Peso_CRITIC']*100,1)}% del peso y se observa {conv_u6_txt}",
            "img_key": "u6",
            "nota_tiempo": "Tiempo sugerido: 60 segundos. Explicar las 4 dimensiones con 10 variables reales, por qué se fijan los pesos de 2017 y la evolución del promedio, CV y beta.",
            "bullets": [
                f"Con 4 dimensiones y 10 variables oficiales normalizadas respecto a 2017, el método CRITIC asigna la mayor ponderación objetiva a {dim_top_lbl} ({fmt_cl(top_w['Peso_CRITIC']*100,2)}%).",
                f"El promedio regional del índice subió de {fmt_cl(rc6['Promedio_2017'],1)} a {fmt_cl(rc6['Promedio_2024'],1)} puntos; en 2024 lidera {lid6['Territorio']} ({fmt_cl(lid6['ID24_CRITIC'],1)}) y cierra {rez6['Territorio']} ({fmt_cl(rez6['ID24_CRITIC'],1)}).",
                f"El coeficiente de variación pasó de {fmt_cl(rc6['CV_2017'],3)} a {fmt_cl(rc6['CV_2024'],3)}, σ de {fmt_cl(rc6['Sigma_ln_2017'],3)} a {fmt_cl(rc6['Sigma_ln_2024'],3)} y la regresión beta arroja β = {fmt_cl(rc6['Beta_OLS'],4)} (p = {fmt_cl(rc6['p_valor_Beta'],3)}).",
            ],
        },
    ]

    conclusiones = [
        f"La Región del Biobío funciona con dos grandes centros, el Gran Concepción y Los Ángeles, que concentran población, ventas y servicios productivos, mientras las comunas de Arauco y la cordillera enfrentan mayor aislamiento vial ({fmt_cl(prom_ais,1)}% en promedio).",
        f"La actividad económica sigue altamente concentrada en pocas comunas (Gini de {fmt_cl(gt,3)} y HK de {fmt_cl(hk_t,1)}), pero al medir el desarrollo de forma multidimensional con CRITIC se aprecia una mejora general del promedio regional ({fmt_cl(rc6['Promedio_2017'],1)} a {fmt_cl(rc6['Promedio_2024'],1)} puntos).",
        f"La experiencia de la red forestal PymeMad (densidad de {fmt_cl(u4r['densidad_pct'],1)}% y gradiente de {fmt_cl(u4r['gradiente_conc_pct'],1)}%) muestra que la cooperación horizontal permite a las pequeñas empresas sostener escala y reducir la dependencia de un único comprador.",
        "Las seis unidades apuntan a un mismo diagnóstico: las comunas con menor competitividad local coinciden con menor conectividad vial y menores puntajes en desarrollo multidimensional.",
    ]

    recomendaciones = [
        "1. Fomento productivo para comunas emergentes y rezagadas: impulsar programas de proveedores locales y diversificación productiva fuera del polo metropolitano. Actores clave: GORE Biobío (FNDR), CORFO, SERCOTEC y municipios.",
        "2. Escalamiento de la cadena forestal-maderera: promover centros de remanufactura, certificación estructural (CLT) y compras conjuntas entre aserraderos pequeños. Actores clave: PymeMad, INFOR, universidades regionales y CORFO.",
        f"3. Conectividad vial y descentralización de servicios mediante el PROT: priorizar pavimentación y enlaces directos para comunas con aislamiento sobre 90% (como {peor_ais['Comuna_Localidad']} y zonas de Arauco). Actores clave: MOP, GORE, SUBDERE y MINVU.",
        f"4. Focalización de inversión social y fiscal guiada por CRITIC: reforzar recursos en {dim_top_lbl} y en las comunas más rezagadas ({rez6['Territorio']}), evaluando el cierre real de brechas en cada ciclo censal. Actores clave: GORE Biobío, SUBDERE, MDSF y MINSAL.",
    ]
    return unidades, conclusiones, recomendaciones


def _add_rect(slide, x, y, w, h, fill_rgb, line_rgb=None, line_pt=1.0, rounded=False):
    sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE, Cm(x), Cm(y), Cm(w), Cm(h))
    if rounded:
        try:
            sh.adjustments[0] = 0.03
        except Exception:
            pass
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill_rgb
    if line_rgb is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line_rgb
        sh.line.width = Pt(line_pt)
    return sh


def _add_textbox(slide, x, y, w, h, lines, font_size=16, bold=False, color=SLATE_DK, align=PP_ALIGN.LEFT, bullet=False, space_after=4):
    tb = slide.shapes.add_textbox(Cm(x), Cm(y), Cm(w), Cm(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Cm(0.18)
    tf.margin_top = tf.margin_bottom = Cm(0.08)
    for idx, txt in enumerate(lines):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(space_after)
        run = p.add_run()
        run.text = (f"• {txt}" if bullet else txt)
        run.font.name = "Calibri"
        run.font.size = Pt(font_size)
        run.font.bold = bold
        run.font.color.rgb = color
    return tb


def _set_notes(slide, texto):
    try:
        slide.notes_slide.notes_text_frame.text = texto
    except Exception:
        pass


def construir_poster_pptx(data, rutas_img, unidades, conclusiones, recomendaciones, logo_path=None):
    prs = Presentation()
    prs.slide_width = Cm(77.0)
    prs.slide_height = Cm(110.0)
    _limpiar_metadatos(prs, "Diagnóstico económico y territorial de la Región del Biobío (2014-2024)")

    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _add_rect(slide, 0, 0, 77.0, 110.0, SLATE_LT)
    _add_rect(slide, 2.0, 2.0, 73.0, 11.4, NAVY, rounded=True)
    _add_rect(slide, 2.0, 12.8, 73.0, 0.6, AMBER)

    if logo_path and os.path.exists(logo_path):
        _add_rect(slide, 3.0, 3.3, 11.4, 8.0, WHITE, line_rgb=BORDER_GR, line_pt=1.0, rounded=True)
        with Image.open(logo_path) as im_l:
            lw, lh = im_l.size
        scale = min(10.2 / max(lw, 1), 6.8 / max(lh, 1))
        pic_w, pic_h = lw * scale, lh * scale
        slide.shapes.add_picture(logo_path, Cm(3.0 + (11.4 - pic_w) / 2.0), Cm(3.3 + (8.0 - pic_h) / 2.0), width=Cm(pic_w), height=Cm(pic_h))
        tx_x, tx_w = 15.6, 58.2
    else:
        _add_rect(slide, 3.0, 3.2, 9.8, 8.2, BLUE_ULA, line_rgb=WHITE, line_pt=1.5, rounded=True)
        _add_textbox(slide, 3.1, 4.7, 9.6, 5.2, ["ULAGOS"], font_size=22, bold=True, color=WHITE, align=PP_ALIGN.CENTER, space_after=2)
        tx_x, tx_w = 14.2, 59.5

    _add_textbox(slide, tx_x, 2.7, tx_w, 3.6, ["DIAGNÓSTICO ECONÓMICO Y TERRITORIAL DE LA REGIÓN DEL BIOBÍO (2014-2024)"], font_size=42, bold=True, color=WHITE, space_after=2)
    _add_textbox(slide, tx_x, 6.6, tx_w, 2.0, ["Crecimiento económico, localización, disparidades, sistemas productivos locales, ordenamiento territorial e índice CRITIC"], font_size=22, color=RGBColor(219, 234, 254), space_after=2)
    _add_textbox(slide, tx_x, 8.9, tx_w, 3.2, [f"Autores: {AUTORES_STR}", "Desarrollo y Gestión Territorial (Prof. Claudio Mancilla)   |   Ingeniería Comercial   |   Universidad de Los Lagos, 2026"], font_size=18.5, color=RGBColor(226, 232, 240), space_after=4)

    _add_rect(slide, 2.0, 14.5, 73.0, 10.5, WHITE, line_rgb=BORDER_GR, line_pt=1.5, rounded=True)
    _add_rect(slide, 2.0, 14.5, 73.0, 2.1, BLUE_ULA)
    _add_textbox(slide, 2.6, 14.7, 71.8, 1.7, ["Introducción, materiales y métodos"], font_size=24, bold=True, color=WHITE)
    _add_textbox(slide, 2.6, 17.0, 23.0, 7.6, ["Territorio y objetivo", "Evaluar el desempeño económico, la organización espacial, la articulación productiva y el nivel de desarrollo de las 33 comunas de la Región del Biobío (provincias de Concepción, Biobío y Arauco) para fundamentar propuestas de gestión territorial."], font_size=16.2, color=SLATE_DK, space_after=5)
    _add_textbox(slide, 26.8, 17.0, 23.2, 7.6, ["Fuentes de información", "• Servicio de Impuestos Internos (2014-2024): ventas anuales en UF, empresas y trabajadores por rubro y comuna.", "• INE: resultados comunales de los Censos 2017 y 2024.", "• SINIM-SUBDERE y MDSF (CASEN-SAE): indicadores municipales de salud, gestión fiscal y pobreza (2017 y 2024)."], font_size=15.4, color=SLATE_DK, space_after=3)
    _add_textbox(slide, 51.2, 17.0, 23.2, 7.6, ["Metodologías empleadas", "• Análisis regional: cuadrantes de Silva Lira, descomposición MADE, cocientes Qij, Qr, CRr y base exportadora.", "• Disparidades: convergencia beta y sigma, curva de Lorenz, Gini, Theil y Hannah-Kay (REAT).", "• Redes, OT y desarrollo: sociometría de Dini (2010), primacía IP4, Rondinelli, aislamiento vial y ponderación CRITIC."], font_size=15.4, color=SLATE_DK, space_after=3)

    col_xs, row_ys = [2.0, 39.4], [26.2, 48.8, 71.4]
    card_w, card_h = 35.6, 21.2
    accent_cols = [NAVY, BLUE_ULA, TEAL, RGBColor(76, 29, 149), TEAL, NAVY]
    for idx_u, u in enumerate(unidades):
        cx, cy, hdr_c = col_xs[idx_u % 2], row_ys[idx_u // 2], accent_cols[idx_u]
        _add_rect(slide, cx, cy, card_w, card_h, WHITE, line_rgb=BORDER_GR, line_pt=1.5, rounded=True)
        _add_rect(slide, cx, cy, card_w, 2.9, hdr_c)
        _add_textbox(slide, cx + 0.5, cy + 0.15, card_w - 1.0, 0.9, [u["num"]], font_size=14.5, bold=True, color=RGBColor(253, 224, 71), space_after=0)
        _add_textbox(slide, cx + 0.5, cy + 0.95, card_w - 1.0, 1.85, [u["titulo"]], font_size=17.2, bold=True, color=WHITE, space_after=0)
        slide.shapes.add_picture(rutas_img[u["img_key"]], Cm(cx + 0.7), Cm(cy + 3.2), width=Cm(card_w - 1.4), height=Cm(12.8))
        _add_rect(slide, cx + 0.6, cy + 16.2, card_w - 1.2, 4.5, ICE_BG, line_rgb=BORDER_GR, line_pt=0.8)
        _add_textbox(slide, cx + 0.9, cy + 16.35, card_w - 1.8, 4.2, u["bullets"], font_size=14.6, color=SLATE_DK, bullet=True, space_after=3)

    _add_rect(slide, 2.0, 94.0, 73.0, 14.0, WHITE, line_rgb=NAVY, line_pt=2.0, rounded=True)
    _add_rect(slide, 2.0, 94.0, 73.0, 2.2, NAVY)
    _add_textbox(slide, 2.6, 94.2, 71.8, 1.8, ["Conclusiones y recomendaciones"], font_size=24, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    _add_rect(slide, 2.8, 96.6, 34.8, 10.8, ICE_BG, line_rgb=BORDER_GR, line_pt=0.9)
    _add_textbox(slide, 3.2, 96.8, 34.0, 1.1, ["Principales conclusiones del diagnóstico"], font_size=17.5, bold=True, color=NAVY)
    _add_textbox(slide, 3.2, 97.9, 34.0, 9.3, conclusiones, font_size=14.6, color=SLATE_DK, bullet=True, space_after=4)
    _add_rect(slide, 38.6, 96.6, 35.6, 10.8, RGBColor(240, 253, 244), line_rgb=TEAL, line_pt=0.9)
    _add_textbox(slide, 39.0, 96.8, 34.8, 1.1, ["Recomendaciones y actores territoriales"], font_size=17.5, bold=True, color=TEAL)
    _add_textbox(slide, 39.0, 97.9, 34.8, 9.3, recomendaciones, font_size=14.6, color=SLATE_DK, bullet=False, space_after=4)

    ruta_out = os.path.join(OUT_DIR, "Poster Biobio - Munoz y Vargas.pptx")
    prs.save(ruta_out)
    return ruta_out


def _remove_slide(prs, idx):
    sldIdLst = prs.slides._sldIdLst
    sldId = sldIdLst[idx]
    prs.part.drop_rel(sldId.rId)
    sldIdLst.remove(sldId)


def _limpiar_placeholders(slide):
    for sh in list(slide.shapes):
        sh._element.getparent().remove(sh._element)


def construir_exposicion_pptx(data, rutas_img, unidades, conclusiones, recomendaciones, ppt_tpl=None):
    usa_tpl = bool(ppt_tpl and os.path.exists(ppt_tpl))
    if usa_tpl:
        prs = Presentation(ppt_tpl)
        while len(prs.slides) > 1:
            _remove_slide(prs, len(prs.slides) - 1)
        s1 = prs.slides[0]
        _limpiar_placeholders(s1)
        lay_blank = prs.slide_layouts[6] if len(prs.slide_layouts) > 6 else prs.slide_layouts[-1]
    else:
        prs = Presentation()
        prs.slide_width = Cm(25.4)
        prs.slide_height = Cm(14.287)
        s1 = prs.slides.add_slide(prs.slide_layouts[6])
        lay_blank = prs.slide_layouts[6]

    _limpiar_metadatos(prs, "Diagnóstico económico y territorial de la Región del Biobío")
    W, H = prs.slide_width.cm, prs.slide_height.cm
    if not usa_tpl:
        _add_rect(s1, 0, 0, W, H, WHITE)
        _add_rect(s1, 0, 0, 1.1, H, BLUE_ULA)

    _add_rect(s1, 5.7, 1.7, 18.4, 0.12, BLUE_ULA)
    _add_textbox(s1, 5.7, 2.0, 18.4, 0.85, ["Ingeniería Comercial  |  Desarrollo y Gestión Territorial"], font_size=12, bold=True, color=BLUE_ULA, space_after=0)
    _add_textbox(s1, 5.7, 3.0, 18.4, 3.2, ["Diagnóstico económico y territorial de la Región del Biobío (2014-2024)"], font_size=26, bold=True, color=NAVY, space_after=4)
    _add_textbox(s1, 5.7, 6.4, 18.4, 1.7, ["Síntesis de resultados de las seis unidades del semestre y propuestas de desarrollo territorial"], font_size=13.5, color=SLATE_MD, space_after=4)
    _add_rect(s1, 5.7, 8.6, 18.4, 2.45, ICE_BG, line_rgb=BORDER_GR, line_pt=0.9, rounded=True)
    _add_textbox(s1, 6.1, 8.85, 17.6, 2.0, [f"Integrantes: {AUTORES_STR}", "Profesor: Claudio Mancilla   |   Universidad de Los Lagos   |   Diciembre de 2026"], font_size=12.5, bold=True, color=SLATE_DK, space_after=6)
    _set_notes(s1, "Portada (15 segundos). Presentar el territorio analizado (Región del Biobío, 33 comunas) y el objetivo del estudio.")

    def _nueva_lamina(subtitulo_sup, titulo, nota_orador=""):
        sl = prs.slides.add_slide(lay_blank)
        _limpiar_placeholders(sl)
        _add_textbox(sl, 1.7, 0.34, 19.5, 0.52, [subtitulo_sup], font_size=10, bold=True, color=BLUE_ULA, space_after=0)
        _add_textbox(sl, 1.7, 0.90, 23.0, 1.05, [titulo], font_size=15.5, bold=True, color=NAVY, space_after=0)
        _add_rect(sl, 1.7, 1.98, 23.0, 0.08, AMBER)
        if nota_orador:
            _set_notes(sl, nota_orador)
        return sl

    s2 = _nueva_lamina(
        "Introducción, materiales y métodos",
        "Territorio analizado, fuentes oficiales y metodologías aplicadas",
        "Tiempo sugerido: 45 segundos. Resumir las 33 comunas, las 4 fuentes oficiales y las técnicas aplicadas de las unidades 1 a 6.",
    )
    cajas_m = [
        ("Territorio de estudio", ["Región del Biobío: 33 comunas distribuidas en las provincias de Concepción, Biobío y Arauco.", f"Población regional: {fmt_int(data['u5']['ot']['pob_reg_17'])} habitantes en 2017 y {fmt_int(data['u5']['ot']['pob_reg_24'])} en 2024.", "Diagnóstico integrado de economía, espacio, redes, ordenamiento y desarrollo."]),
        ("Fuentes de datos", ["SII (2014-2024): ventas anuales en UF, empresas y empleo dependiente.", "INE: resultados comunales de los Censos 2017 y 2024.", "SINIM-SUBDERE y MDSF (CASEN-SAE): salud, gestión fiscal y pobreza.", "Red vial pavimentada (MOP) y actores del sector forestal-maderero."]),
        ("Metodologías", ["Unidades 1 y 2: Silva Lira, MADE, Qij, Qr, CRr y base exportadora.", "Unidad 3: convergencia beta y sigma, Lorenz, Gini, Theil y Hannah-Kay.", "Unidad 4: redes empresariales (Dini, 2010) y cadenas de valor (CEPAL).", "Unidades 5 y 6: primacía IP4, Rondinelli, aislamiento vial y CRITIC."]),
    ]
    for i_c, (t_c, b_c) in enumerate(cajas_m):
        xx = 1.7 + i_c * 7.8
        _add_rect(s2, xx, 2.4, 7.45, 11.1, WHITE, line_rgb=BORDER_GR, line_pt=1.0, rounded=True)
        _add_rect(s2, xx, 2.4, 7.45, 1.15, BLUE_ULA)
        _add_textbox(s2, xx + 0.2, 2.55, 7.05, 0.85, [t_c], font_size=12.5, bold=True, color=WHITE)
        _add_textbox(s2, xx + 0.25, 3.8, 6.95, 9.4, b_c, font_size=11.0, color=SLATE_DK, bullet=True, space_after=6)

    for u in unidades:
        sl = _nueva_lamina(u["num"], u["titulo"], u["nota_tiempo"])
        _add_rect(sl, 1.7, 2.2, 23.0, 8.55, WHITE, line_rgb=BORDER_GR, line_pt=0.8)
        sl.shapes.add_picture(rutas_img[u["img_key"]], Cm(2.0), Cm(2.3), width=Cm(22.4), height=Cm(8.35))
        _add_rect(sl, 1.7, 10.9, 23.0, 2.85, ICE_BG, line_rgb=BLUE_ULA, line_pt=0.8, rounded=True)
        _add_textbox(sl, 1.95, 11.0, 22.5, 2.65, u["bullets"], font_size=10.2, color=SLATE_DK, bullet=True, space_after=2)

    s9 = _nueva_lamina(
        "Síntesis del diagnóstico",
        "Principales conclusiones del análisis territorial",
        "Tiempo sugerido: 40 segundos. Conectar la bicentralidad urbana con las brechas de conectividad y los resultados de CRITIC.",
    )
    _add_rect(s9, 1.7, 2.4, 23.0, 11.1, WHITE, line_rgb=NAVY, line_pt=1.2, rounded=True)
    _add_textbox(s9, 2.1, 2.85, 22.2, 10.2, conclusiones, font_size=12.8, color=SLATE_DK, bullet=True, space_after=10)

    s10 = _nueva_lamina(
        "Propuestas de desarrollo",
        "Recomendaciones fundamentadas y actores territoriales",
        "Tiempo sugerido: 40 segundos. Cerrar vinculando cada recomendación con los hallazgos de las 6 unidades y los actores públicos/privados.",
    )
    _add_rect(s10, 1.7, 2.4, 23.0, 11.1, RGBColor(240, 253, 244), line_rgb=TEAL, line_pt=1.2, rounded=True)
    _add_textbox(s10, 2.1, 2.8, 22.2, 10.3, recomendaciones, font_size=12.2, color=SLATE_DK, bullet=False, space_after=9)

    ruta_out = os.path.join(OUT_DIR, "Presentacion Biobio - Munoz y Vargas.pptx")
    prs.save(ruta_out)
    return ruta_out


def construir_guia_defensa(data, unidades, conclusiones, recomendaciones):
    a0, at = data["anio_0"], data["anio_t"]
    mb = data["res_sii"]["metricas_beta"]
    u4r, ot, df_a = data["u4"]["res"], data["u5"]["ot"], data["u5"]["aisl"]
    lineas = [
        f"APUNTE DE ESTUDIO PARA DEFENSA ORAL - REGION DEL BIOBIO ({a0}-{at})",
        f"Integrantes: {AUTORES_STR}",
        "Asignatura: Desarrollo y Gestion Territorial (Prof. Claudio Mancilla)",
        "",
        "1. RESUMEN DE RESULTADOS POR UNIDAD",
    ]
    for u in unidades:
        lineas.append(f"\n{u['num']} - {u['titulo']}")
        for b in u["bullets"]:
            lineas.append(f"  - {b}")
    lineas.extend([
        "",
        "2. PREGUNTAS FRECUENTES DE DEFENSA ORAL",
        "  1) Que diferencia el efecto estructural (EE) del diferencial (ED) en MADE?",
        "     EE refleja si la comuna participa en rubros que crecen rapido en la region; ED mide competitividad local propia frente al promedio del rubro.",
        "  2) Que significa Qij > 1 y como se relaciona con la base exportadora Xij?",
        "     Indica que el rubro tiene mayor peso relativo en la comuna que en la region; el excedente corresponde a Xij y permite estimar el multiplicador Mj = Vj / Xj.",
        f"  3) Como se lee el resultado de beta ({fmt_cl(mb['beta'],4)}, p = {fmt_cl(mb['p_value'],3)}) frente a sigma y Gini?",
        "     Un beta negativo muestra que las comunas inicialmente rezagadas crecen mas rapido, pero es condicion necesaria y no suficiente para que disminuya la dispersion (convergencia sigma).",
        f"  4) Que muestra la red PymeMad (D = {fmt_cl(u4r['densidad_pct'],1)}%, GC = {fmt_cl(u4r['gradiente_conc_pct'],1)}%) segun Dini (2010)?",
        "     Refleja buena cohesion horizontal y liderazgo compartido, evitando la fragilidad de una red estrella (GC = 100%) si sale el actor principal.",
        "  5) Diferencia entre escalamiento de proceso y escalamiento funcional (CEPAL)?",
        "     El de proceso mejora eficiencia en el mismo eslabon; el funcional incorpora nuevas etapas de mayor valor agregado como remanufactura, CLT o comercializacion directa.",
        f"  6) Por que el sistema urbano del Biobio clasifica como '{ot['cat_ip4']}' (IP4 = {fmt_cl(ot['ip4_24'],3)})?",
        "     Porque Concepcion no duplica a las tres comunas siguientes (Los Angeles, San Pedro y Talcahuano); la matriz de Rondinelli confirma esa bicentralidad funcional.",
        f"  7) Como se interpreta el signo en la matriz de aislamiento (promedio {fmt_cl(df_a['Indice_Aislamiento_%'].mean(),1)}%)?",
        "     0 significa conexion vial asfaltada directa y 1 ausencia de conexion directa; por lo tanto, menor porcentaje indica mejor conectividad.",
        "  8) Por que en CRITIC se fijan los minimos/maximos y los pesos de 2017 al evaluar 2024?",
        "     Para mantener una escala comparable en el tiempo y asegurar que los cambios reflejen avance real y no un cambio de ponderadores.",
        "  9) Como dialogan los resultados de CRITIC con Figueroa y Herrero (2003)?",
        "     Al trabajar a escala comunal con indices multidimensionales, las brechas persisten y justifican inversion publica focalizada (FNDR) en las comunas mas rezagadas.",
    ])
    ruta_txt = os.path.join(OUT_DIR, "Apunte Defensa Oral - Biobio.txt")
    open(ruta_txt, "w", encoding="utf-8").write("\n".join(lineas) + "\n")
    return ruta_txt


def subir_a_dropbox(archivos):
    dbx = _conectar_dbx()
    if dbx is None:
        return
    import dropbox
    carpeta = "/POSTER_TERRITORIAL_RA2_2026"
    for viejo in ("Poster_RA2_Biobio_77x110cm.pptx", "Exposicion_RA2_Biobio_8min.pptx", "Guia_Defensa_Oral_65pct_Biobio.txt", "graficos_300dpi"):
        try:
            dbx.files_delete_v2(f"{carpeta}/{viejo}")
        except Exception:
            pass
    for r_loc, sub_dest in archivos:
        raw = open(r_loc, "rb").read()
        dest = f"{carpeta}/{sub_dest}"
        dbx.files_upload(raw, dest, mode=dropbox.files.WriteMode.overwrite)
        print(f"  [DROPBOX OK] {dest} ({len(raw)/1024:.1f} KB)")


def main():
    sin_dbx = "--sin-dropbox" in sys.argv
    ppt_tpl, doc_tpl, logo_img = detectar_plantillas_ulagos(sin_dbx=sin_dbx)
    data = cargar_motores_y_calcular()
    rutas_img = generar_graficos(data)
    unidades, conclusiones, recomendaciones = _textos_naturales(data)
    p_poster = construir_poster_pptx(data, rutas_img, unidades, conclusiones, recomendaciones, logo_path=logo_img)
    p_expo = construir_exposicion_pptx(data, rutas_img, unidades, conclusiones, recomendaciones, ppt_tpl=ppt_tpl)
    p_guia = construir_guia_defensa(data, unidades, conclusiones, recomendaciones)
    print(f"[OK] {os.path.basename(p_poster)} ({os.path.getsize(p_poster)/1024:.1f} KB)")
    print(f"[OK] {os.path.basename(p_expo)} ({os.path.getsize(p_expo)/1024:.1f} KB)")
    print(f"[OK] {os.path.basename(p_guia)} ({os.path.getsize(p_guia)/1024:.1f} KB)")
    if not sin_dbx:
        subir_a_dropbox([
            (p_poster, os.path.basename(p_poster)),
            (p_expo, os.path.basename(p_expo)),
            (p_guia, os.path.basename(p_guia)),
        ] + [(rp, f"graficos/{os.path.basename(rp)}") for rp in rutas_img.values()])


if __name__ == "__main__":
    main()
