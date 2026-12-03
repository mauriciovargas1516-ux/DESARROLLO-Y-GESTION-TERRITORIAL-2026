# -*- coding: utf-8 -*-
"""
generador_imprimible_critic.py
Genera un PDF Carta horizontal sobrio (7 páginas) para Control 6 / Trabajo Autónomo Unidad VI (CRITIC).
Cubre estrictamente los 7 puntos numéricos permitidos (sin interpretaciones ni anotaciones):
  Hoja 1: Datos originales 2017 + Orientación (+/-) + Mínimos y Máximos de referencia 2017.
  Hoja 2: Datos normalizados 2017 + Índices por dimensión 2017.
  Hoja 3: Datos originales 2024.
  Hoja 4: Datos normalizados 2024 (anclados a Mín/Máx 2017) + Índices por dimensión 2024.
  Hoja 5: Correlaciones (2017), Desv. estándar y Ponderadores (3 métodos), Spearman y Disparidad/Convergencia.
  Hoja 6: Índices globales y Rankings comparados (2017 y 2024) + SD, Promedio y CV.
  Hoja 7: Gráfico de dispersión Convergencia Beta (CRITIC) y tabla de parámetros numéricos.
"""

import io
import numpy as np
import pandas as pd


def _fmt_dec(v, dec: int = 2) -> str:
    try:
        fv = float(v)
        if not np.isfinite(fv):
            return "-"
        s = f"{fv:,.{dec}f}"
        return s.replace(",", "_").replace(".", ",").replace("_", ".")
    except Exception:
        return "-"


def _fmt_pct(v, dec: int = 2) -> str:
    try:
        fv = float(v)
        if not np.isfinite(fv):
            return "-"
        return f"{_fmt_dec(fv * 100.0, dec)}%"
    except Exception:
        return "-"


def _fmt_raw(v) -> str:
    try:
        fv = float(v)
        if not np.isfinite(fv):
            return "-"
        if abs(fv) >= 1000:
            return _fmt_dec(fv, 1)
        if abs(fv) >= 10:
            return _fmt_dec(fv, 2)
        return _fmt_dec(fv, 3)
    except Exception:
        return "-"


def generar_pdf_imprimible_critic(
    calc: dict,
    titulo_region: str = "Región del Biobío",
) -> bytes:
    """Genera PDF Carta horizontal (7 páginas) 100% numérico para Control 6 (cero anotaciones)."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter, landscape
    from reportlab.pdfgen import canvas

    buf = io.BytesIO()
    page_w, page_h = landscape(letter)
    c = canvas.Canvas(buf, pagesize=(page_w, page_h))
    c.setAuthor("")
    c.setTitle("")
    c.setSubject("")
    c.setCreator("")

    M_L, M_R, M_T, M_B = 26.0, 26.0, 24.0, 22.0
    usable_w = page_w - M_L - M_R

    C_TEXT = colors.HexColor("#111827")
    C_MUTED = colors.HexColor("#4B5563")
    C_GRID = colors.HexColor("#D1D5DB")
    C_BORDER = colors.HexColor("#9CA3AF")
    C_HDR = colors.HexColor("#E5E7EB")
    C_TOT = colors.HexColor("#F3F4F6")
    C_BLUE = colors.HexColor("#2F5597")
    C_DARK = colors.HexColor("#1F2937")

    escala_100 = bool(calc.get("escala_100", True))
    dec_id = 2 if escala_100 else 3

    def draw_title(titulo: str) -> float:
        y = page_h - M_T
        c.setFillColor(C_TEXT)
        c.setFont("Helvetica-Bold", 10.6)
        c.drawString(M_L, y - 10, titulo)
        c.setStrokeColor(C_TEXT)
        c.setLineWidth(0.9)
        c.line(M_L, y - 15, page_w - M_R, y - 15)
        return y - 22

    def draw_subtitle(x: float, y: float, texto: str) -> float:
        c.setFillColor(C_TEXT)
        c.setFont("Helvetica-Bold", 8.2)
        c.drawString(x, y - 8, texto)
        return y - 12

    def trunc_text(txt: str, max_w: float, font_name: str, font_size: float) -> str:
        s = str(txt)
        if c.stringWidth(s, font_name, font_size) <= max_w:
            return s
        while len(s) > 2 and c.stringWidth(s + ".", font_name, font_size) > max_w:
            s = s[:-1]
        return s + "."

    def wrap_lines(txt: str, max_w: float, font_name: str, font_size: float, max_lines: int = 2):
        words = str(txt).replace("_", " ").split()
        lines, cur = [], ""
        for w in words:
            cand = (cur + " " + w).strip()
            if c.stringWidth(cand, font_name, font_size) <= max_w:
                cur = cand
            else:
                if cur:
                    lines.append(cur)
                cur = w
                if len(lines) >= max_lines - 1:
                    break
        if cur:
            lines.append(cur)
        if not lines:
            lines = [""]
        return [trunc_text(ln, max_w, font_name, font_size) for ln in lines[:max_lines]]

    def draw_table(
        x0, y_top, col_widths, headers, rows, row_h=13.0, hdr_h=20.0,
        font_size=7.0, aligns=None, bold_rows=None, fill_rows=None, cell_styles=None,
    ):
        n_cols = len(col_widths)
        aligns = aligns or ["L"] + ["R"] * (n_cols - 1)
        bold_rows = set(bold_rows or [])
        fill_rows = fill_rows or {}
        cell_styles = cell_styles or {}

        y_curr = y_top - hdr_h
        x = x0
        for hdr, cw in zip(headers, col_widths):
            c.setFillColor(C_HDR)
            c.setStrokeColor(C_BORDER)
            c.setLineWidth(0.5)
            c.rect(x, y_curr, cw, hdr_h, fill=1, stroke=1)
            c.setFillColor(C_TEXT)
            fs_h = max(min(font_size - 0.1, 6.8), 5.2)
            lns = wrap_lines(hdr, cw - 3.5, "Helvetica-Bold", fs_h, max_lines=2)
            c.setFont("Helvetica-Bold", fs_h)
            line_step = fs_h + 1.2
            tot_h = len(lns) * line_step
            y_txt = y_curr + (hdr_h + tot_h) / 2.0 - fs_h + 0.8
            for ln in lns:
                c.drawCentredString(x + cw / 2.0, y_txt, ln)
                y_txt -= line_step
            x += cw

        for ri, rvals in enumerate(rows):
            y_curr -= row_h
            is_bold_r = ri in bold_rows
            bg_r = fill_rows.get(ri, None)
            x = x0
            for ci, (val, cw) in enumerate(zip(rvals, col_widths)):
                cs = cell_styles.get((ri, ci), {})
                bg = cs.get("bg", bg_r)
                fg = cs.get("fg", C_TEXT)
                is_b = cs.get("bold", is_bold_r)
                al = cs.get("align", aligns[ci])

                c.setStrokeColor(C_GRID)
                c.setLineWidth(0.35)
                if bg is not None:
                    c.setFillColor(bg)
                    c.rect(x, y_curr, cw, row_h, fill=1, stroke=1)
                else:
                    c.rect(x, y_curr, cw, row_h, fill=0, stroke=1)

                if val is not None and str(val) != "":
                    fn = "Helvetica-Bold" if is_b else "Helvetica"
                    c.setFont(fn, font_size)
                    c.setFillColor(fg)
                    s_val = trunc_text(str(val), cw - 3.0, fn, font_size)
                    ty = y_curr + max(1.0, (row_h - font_size) / 2.0 + 0.7)
                    if al == "L":
                        c.drawString(x + 2.0, ty, s_val)
                    elif al == "C":
                        c.drawCentredString(x + cw / 2.0, ty, s_val)
                    else:
                        c.drawRightString(x + cw - 2.0, ty, s_val)
                x += cw
        return y_curr

    territorios = list(calc["territorios"])
    vars_list = list(calc["vars_list"])
    dims = list(calc["dims_order"])
    meta_f = calc["meta_f"]
    X17 = calc["X17"]
    X24 = calc["X24"]
    mins17 = calc["mins17"]
    maxs17 = calc["maxs17"]
    norm17 = calc["norm17"]
    norm24 = calc["norm24"]
    dim17 = calc["dim17"]
    dim24 = calc["dim24"]
    corr_df = calc["corr_17"]
    df_pesos = calc["df_pesos"]
    df_res = calc["df_res"].sort_values(["Rk24_CRITIC", "Territorio"]).reset_index(drop=True)
    df_conv = calc["df_conv"]
    sp = calc["spearman"]

    n_t = len(territorios)
    n_v = len(vars_list)
    n_d = len(dims)
    ori_map = dict(zip(meta_f["Variable"], meta_f["Orientacion"]))
    dim_map = dict(zip(meta_f["Variable"], meta_f["Dimension"]))

    def _calc_row_h_fs(y_top_val, n_filas, hdr_h_val, n_cols_tot):
        rh = min(19.0, (y_top_val - M_B - hdr_h_val - 4.0) / max(n_filas, 1))
        fs_r = 7.0 if n_filas <= 22 else (6.3 if n_filas <= 38 else 5.4)
        if n_cols_tot >= 15:
            fs_r = min(fs_r, 5.6)
        elif n_cols_tot >= 12:
            fs_r = min(fs_r, 6.2)
        return rh, fs_r

    # HOJA 1: DATOS ORIGINALES 2017 + MÍNIMOS Y MÁXIMOS DE REFERENCIA 2017
    y_h1 = draw_title(f"1. Datos Originales 2017 y Mínimos/Máximos de Referencia 2017 — {titulo_region}")
    w_t_raw = min(112.0, usable_w * 0.16)
    w_v_raw = (usable_w - w_t_raw) / max(n_v, 1)
    cw_raw = [w_t_raw] + [w_v_raw] * n_v
    hdr_raw = ["Territorio"] + [f"{v} ({ori_map.get(v, '+')})" for v in vars_list]

    rows_x17 = [["Dimensión"] + [str(dim_map.get(v, "")) for v in vars_list]]
    for i, terr in enumerate(territorios):
        rows_x17.append([terr] + [_fmt_raw(X17.iloc[i][v]) for v in vars_list])
    rows_x17.append(["Mínimo ref. 2017"] + [_fmt_raw(mins17[v]) for v in vars_list])
    rows_x17.append(["Máximo ref. 2017"] + [_fmt_raw(maxs17[v]) for v in vars_list])

    rh_x17, fs_x17 = _calc_row_h_fs(y_h1, len(rows_x17), 24.0, 1 + n_v)
    draw_table(
        M_L, y_h1, cw_raw, hdr_raw, rows_x17,
        row_h=rh_x17, hdr_h=24.0, font_size=fs_x17,
        aligns=["L"] + ["R"] * n_v,
        bold_rows=[0, len(rows_x17) - 2, len(rows_x17) - 1],
        fill_rows={0: C_TOT, len(rows_x17) - 2: C_HDR, len(rows_x17) - 1: C_TOT},
        cell_styles={(0, j + 1): {"align": "C"} for j in range(n_v)},
    )
    c.showPage()

    # HOJA 2: DATOS NORMALIZADOS 2017 E ÍNDICES POR DIMENSIÓN 2017
    y_h2 = draw_title(f"2. Datos Normalizados 2017 e Índices por Dimensión 2017 — {titulo_region}")
    w_t_nd = min(102.0, usable_w * 0.145)
    w_c_nd = (usable_w - w_t_nd) / max(n_v + n_d, 1)
    cw_nd = [w_t_nd] + [w_c_nd] * (n_v + n_d)
    hdr_nd = ["Territorio"] + vars_list + [f"Dim: {d}" for d in dims]

    rows_n17, cs_n17 = [], {}
    for i, terr in enumerate(territorios):
        rows_n17.append([terr] + [_fmt_dec(norm17.iloc[i][v], 3) for v in vars_list] + [_fmt_dec(dim17.iloc[i][d], 3) for d in dims])
        for k_d in range(n_d):
            cs_n17[(i, 1 + n_v + k_d)] = {"bg": C_TOT, "bold": True}
    rows_n17.append(
        ["Desv. Est. (2017)"]
        + [_fmt_dec(float(norm17[v].std(ddof=1)), 3) for v in vars_list]
        + [_fmt_dec(float(dim17[d].std(ddof=1)), 4) for d in dims]
    )

    rh_n17, fs_n17 = _calc_row_h_fs(y_h2, len(rows_n17), 24.0, 1 + n_v + n_d)
    draw_table(
        M_L, y_h2, cw_nd, hdr_nd, rows_n17,
        row_h=rh_n17, hdr_h=24.0, font_size=fs_n17,
        aligns=["L"] + ["R"] * (n_v + n_d),
        bold_rows=[len(rows_n17) - 1],
        fill_rows={len(rows_n17) - 1: C_HDR},
        cell_styles=cs_n17,
    )
    c.showPage()

    # HOJA 3: DATOS ORIGINALES 2024
    y_h3 = draw_title(f"3. Datos Originales 2024 — {titulo_region}")
    rows_x24 = [["Dimensión"] + [str(dim_map.get(v, "")) for v in vars_list]]
    for i, terr in enumerate(territorios):
        rows_x24.append([terr] + [_fmt_raw(X24.iloc[i][v]) for v in vars_list])
    rows_x24.append(["Mínimo 2024"] + [_fmt_raw(float(X24[v].min())) for v in vars_list])
    rows_x24.append(["Máximo 2024"] + [_fmt_raw(float(X24[v].max())) for v in vars_list])

    rh_x24, fs_x24 = _calc_row_h_fs(y_h3, len(rows_x24), 24.0, 1 + n_v)
    draw_table(
        M_L, y_h3, cw_raw, hdr_raw, rows_x24,
        row_h=rh_x24, hdr_h=24.0, font_size=fs_x24,
        aligns=["L"] + ["R"] * n_v,
        bold_rows=[0, len(rows_x24) - 2, len(rows_x24) - 1],
        fill_rows={0: C_TOT, len(rows_x24) - 2: C_HDR, len(rows_x24) - 1: C_TOT},
        cell_styles={(0, j + 1): {"align": "C"} for j in range(n_v)},
    )
    c.showPage()

    # HOJA 4: DATOS NORMALIZADOS 2024 (BASE 2017) E ÍNDICES POR DIMENSIÓN 2024
    y_h4 = draw_title(f"4. Datos Normalizados 2024 (Base Mín/Máx 2017) e Índices por Dimensión 2024 — {titulo_region}")
    rows_n24, cs_n24 = [], {}
    for i, terr in enumerate(territorios):
        rows_n24.append([terr] + [_fmt_dec(norm24.iloc[i][v], 3) for v in vars_list] + [_fmt_dec(dim24.iloc[i][d], 3) for d in dims])
        for k_d in range(n_d):
            cs_n24[(i, 1 + n_v + k_d)] = {"bg": C_TOT, "bold": True}
    rows_n24.append(
        ["Promedio (2024)"]
        + [_fmt_dec(float(norm24[v].mean()), 3) for v in vars_list]
        + [_fmt_dec(float(dim24[d].mean()), 4) for d in dims]
    )

    rh_n24, fs_n24 = _calc_row_h_fs(y_h4, len(rows_n24), 24.0, 1 + n_v + n_d)
    draw_table(
        M_L, y_h4, cw_nd, hdr_nd, rows_n24,
        row_h=rh_n24, hdr_h=24.0, font_size=fs_n24,
        aligns=["L"] + ["R"] * (n_v + n_d),
        bold_rows=[len(rows_n24) - 1],
        fill_rows={len(rows_n24) - 1: C_HDR},
        cell_styles=cs_n24,
    )
    c.showPage()

    # HOJA 5: CORRELACIONES, DESV. ESTÁNDAR, PONDERADORES (3 MÉTODOS) Y CONVERGENCIA
    y5 = draw_title(f"5. Correlaciones (CRITIC), Ponderadores de los 3 Métodos y Disparidad/Convergencia — {titulo_region}")
    corr_w = usable_w * 0.66
    sp_x = M_L + corr_w + 16.0
    sp_w = page_w - M_R - sp_x

    y_c_sub = draw_subtitle(M_L, y5, "Matriz de correlaciones entre dimensiones (2017)")
    w_d_lbl = min(110.0, corr_w * 0.25)
    w_d_col = (corr_w - w_d_lbl) / max(n_d, 1)
    cw_corr = [w_d_lbl] + [w_d_col] * n_d
    hdr_corr = ["Dimensión"] + dims
    rows_corr, cstyles_corr = [], {}
    for i_d, d_row in enumerate(dims):
        vals_r = [d_row]
        for j_d, d_col in enumerate(dims):
            vals_r.append(_fmt_dec(float(corr_df.loc[d_row, d_col]), 3))
            if i_d == j_d:
                cstyles_corr[(i_d, 1 + j_d)] = {"bg": C_TOT, "bold": True}
        rows_corr.append(vals_r)

    rh_corr = 15.0 if n_d <= 5 else 13.5
    y_after_corr = draw_table(
        M_L, y_c_sub, cw_corr, hdr_corr, rows_corr,
        row_h=rh_corr, hdr_h=20.0, font_size=7.2 if n_d <= 5 else 6.8,
        aligns=["L"] + ["R"] * n_d, cell_styles=cstyles_corr,
    )

    y_sp_sub = draw_subtitle(sp_x, y5, "Correlación de rangos (Spearman)")
    cw_sp = [sp_w * 0.68, sp_w * 0.32]
    rows_sp = [
        ["2017: Iguales vs. CRITIC", _fmt_dec(sp.get("2017_ig_vs_cr", 0.0), 4)],
        ["2017: Justificados vs. CRITIC", _fmt_dec(sp.get("2017_ju_vs_cr", 0.0), 4)],
        ["2024: Iguales vs. CRITIC", _fmt_dec(sp.get("2024_ig_vs_cr", 0.0), 4)],
    ]
    y_after_sp = draw_table(
        sp_x, y_sp_sub, cw_sp, ["Comparación", "Rho"], rows_sp,
        row_h=16.0, hdr_h=20.0, font_size=7.3, aligns=["L", "R"],
    )

    y_mid = min(y_after_corr, y_after_sp) - 14.0
    y_w_sub = draw_subtitle(M_L, y_mid, "Desviaciones estándar y ponderadores de los 3 métodos (base 2017)")
    w_p_lbl, w_p_tot = 148.0, 62.0
    w_p_dim = (usable_w - w_p_lbl - w_p_tot) / max(n_d, 1)
    cw_w = [w_p_lbl] + [w_p_dim] * n_d + [w_p_tot]
    hdr_w = ["Indicador"] + dims + ["Total"]
    rows_w = [
        ["Desviación estándar (2017)"] + [_fmt_dec(x, 4) for x in df_pesos["Desv_Est_2017"]] + ["-"],
        ["Suma (1 - r)"] + [_fmt_dec(x, 4) for x in df_pesos["Suma_1_menos_r"]] + ["-"],
        ["C = SD * Suma(1 - r)"] + [_fmt_dec(x, 4) for x in df_pesos["Contenido_Info_C"]] + [_fmt_dec(df_pesos["Contenido_Info_C"].sum(), 4)],
        ["Ponderador CRITIC"] + [_fmt_pct(x, 2) for x in df_pesos["Peso_CRITIC"]] + [_fmt_pct(df_pesos["Peso_CRITIC"].sum(), 2)],
        ["Ponderador Igual"] + [_fmt_pct(x, 2) for x in df_pesos["Peso_Iguales"]] + [_fmt_pct(df_pesos["Peso_Iguales"].sum(), 2)],
        ["Ponderador Justificado"] + [_fmt_pct(x, 2) for x in df_pesos["Peso_Justificados"]] + [_fmt_pct(df_pesos["Peso_Justificados"].sum(), 2)],
    ]
    y_after_w = draw_table(
        M_L, y_w_sub, cw_w, hdr_w, rows_w,
        row_h=15.0, hdr_h=20.0, font_size=7.3,
        aligns=["L"] + ["R"] * (n_d + 1),
        bold_rows=[3], fill_rows={3: C_TOT},
    )

    y_bot = y_after_w - 16.0
    y_cv_sub = draw_subtitle(M_L, y_bot, "Disparidad y convergencia (2017 vs. 2024)")
    hdr_cv = ["Método", "Prom. 17", "Prom. 24", "SD 17", "SD 24", "CV 17", "CV 24", "Sigma 17", "Sigma 24", "Gini 17", "Gini 24", "Beta", "R2", "p-valor", "N (ln)"]
    w_cv_m = 92.0
    w_cv_num = (usable_w - w_cv_m) / (len(hdr_cv) - 1)
    cw_cv = [w_cv_m] + [w_cv_num] * (len(hdr_cv) - 1)
    rows_cv = []
    for _, rm in df_conv.iterrows():
        n_inc = n_t - int(rm["Excluidos_ln"])
        rows_cv.append([
            str(rm["Metodo"]),
            _fmt_dec(rm["Promedio_2017"], dec_id), _fmt_dec(rm["Promedio_2024"], dec_id),
            _fmt_dec(rm["SD_2017"], dec_id), _fmt_dec(rm["SD_2024"], dec_id),
            _fmt_dec(rm["CV_2017"], 4), _fmt_dec(rm["CV_2024"], 4),
            _fmt_dec(rm["Sigma_ln_2017"], 4), _fmt_dec(rm["Sigma_ln_2024"], 4),
            _fmt_dec(rm["Gini_2017"], 4), _fmt_dec(rm["Gini_2024"], 4),
            _fmt_dec(rm["Beta_OLS"], 4), _fmt_dec(rm["R2_Beta"], 4), _fmt_dec(rm["p_valor_Beta"], 4),
            f"{n_inc}/{n_t}",
        ])
    draw_table(
        M_L, y_cv_sub, cw_cv, hdr_cv, rows_cv,
        row_h=16.5, hdr_h=22.0, font_size=6.9,
        aligns=["L"] + ["R"] * 13 + ["C"], bold_rows=[2], fill_rows={2: C_TOT},
    )
    c.showPage()

    # HOJA 6: ÍNDICES GLOBALES Y RANKINGS COMPARADOS (2017 Y 2024)
    escala_lbl = "0 a 100" if escala_100 else "0 a 1"
    y6 = draw_title(f"6. Índices Globales y Rankings Comparados (2017–2024, escala {escala_lbl}) — {titulo_region}")
    hdr_rk = ["Territorio", "ID17 Igual", "ID17 Just.", "ID17 CRITIC", "Rk17 Ig.", "Rk17 Ju.", "Rk17 CR", "ID24 Igual", "ID24 Just.", "ID24 CRITIC", "Rk24 Ig.", "Rk24 Ju.", "Rk24 CR", "Var. Rk"]
    w_terr, w_id_c, w_rk_c = 122.0, 52.0, 38.0
    w_var_c = usable_w - w_terr - 6 * w_id_c - 6 * w_rk_c
    cw_rk = [w_terr, w_id_c, w_id_c, w_id_c, w_rk_c, w_rk_c, w_rk_c, w_id_c, w_id_c, w_id_c, w_rk_c, w_rk_c, w_rk_c, w_var_c]

    rows_rk, cstyles_rk = [], {}
    for idx_r, r in df_res.iterrows():
        chg = int(r["Cambio_Rk_CRITIC_17_24"])
        rows_rk.append([
            str(r["Territorio"]),
            _fmt_dec(r["ID17_Iguales"], dec_id), _fmt_dec(r["ID17_Justif"], dec_id), _fmt_dec(r["ID17_CRITIC"], dec_id),
            str(int(r["Rk17_Iguales"])), str(int(r["Rk17_Justif"])), str(int(r["Rk17_CRITIC"])),
            _fmt_dec(r["ID24_Iguales"], dec_id), _fmt_dec(r["ID24_Justif"], dec_id), _fmt_dec(r["ID24_CRITIC"], dec_id),
            str(int(r["Rk24_Iguales"])), str(int(r["Rk24_Justif"])), str(int(r["Rk24_CRITIC"])),
            f"+{chg}" if chg > 0 else str(chg),
        ])
        for ci_hi in (3, 6, 9, 12):
            cstyles_rk[(idx_r, ci_hi)] = {"bg": C_TOT, "bold": True}

    cols_num_rk = ["ID17_Iguales", "ID17_Justif", "ID17_CRITIC", "ID24_Iguales", "ID24_Justif", "ID24_CRITIC"]
    sds = {col: float(df_res[col].std(ddof=1)) for col in cols_num_rk}
    avgs = {col: float(df_res[col].mean()) for col in cols_num_rk}
    cvs = {col: (sds[col] / abs(avgs[col]) if abs(avgs[col]) > 1e-12 else 0.0) for col in cols_num_rk}

    n_rows_data = len(rows_rk)
    rows_rk.append(["Desviación estándar", _fmt_dec(sds["ID17_Iguales"], dec_id), _fmt_dec(sds["ID17_Justif"], dec_id), _fmt_dec(sds["ID17_CRITIC"], dec_id), "-", "-", "-", _fmt_dec(sds["ID24_Iguales"], dec_id), _fmt_dec(sds["ID24_Justif"], dec_id), _fmt_dec(sds["ID24_CRITIC"], dec_id), "-", "-", "-", "-"])
    rows_rk.append(["Promedio", _fmt_dec(avgs["ID17_Iguales"], dec_id), _fmt_dec(avgs["ID17_Justif"], dec_id), _fmt_dec(avgs["ID17_CRITIC"], dec_id), "-", "-", "-", _fmt_dec(avgs["ID24_Iguales"], dec_id), _fmt_dec(avgs["ID24_Justif"], dec_id), _fmt_dec(avgs["ID24_CRITIC"], dec_id), "-", "-", "-", "-"])
    rows_rk.append(["CV", _fmt_dec(cvs["ID17_Iguales"], 4), _fmt_dec(cvs["ID17_Justif"], 4), _fmt_dec(cvs["ID17_CRITIC"], 4), "-", "-", "-", _fmt_dec(cvs["ID24_Iguales"], 4), _fmt_dec(cvs["ID24_Justif"], 4), _fmt_dec(cvs["ID24_CRITIC"], 4), "-", "-", "-", "-"])

    rh6, fs6 = _calc_row_h_fs(y6, len(rows_rk), 22.0, 14)
    draw_table(
        M_L, y6, cw_rk, hdr_rk, rows_rk,
        row_h=rh6, hdr_h=22.0, font_size=max(fs6, 6.4),
        aligns=["L", "R", "R", "R", "C", "C", "C", "R", "R", "R", "C", "C", "C", "C"],
        bold_rows=[n_rows_data, n_rows_data + 1, n_rows_data + 2],
        fill_rows={n_rows_data: C_HDR, n_rows_data + 1: C_TOT, n_rows_data + 2: C_HDR},
        cell_styles=cstyles_rk,
    )
    c.showPage()

    # HOJA 7: GRÁFICO DE CONVERGENCIA BETA (CRITIC) Y PARÁMETROS NUMÉRICOS
    y7 = draw_title(f"7. Convergencia Beta — Método CRITIC (2017–2024) — {titulo_region}")
    bd = calc["beta_details"].get("Método CRITIC", {})
    row_cr = df_conv[df_conv["Metodo"] == "Método CRITIC"].iloc[0]

    tbl_h_bot = 52.0
    ch_top = y7 - 2.0
    ch_bot = M_B + tbl_h_bot + 12.0
    ch_h = max(240.0, ch_top - ch_bot)
    c.setStrokeColor(C_GRID)
    c.setLineWidth(0.6)
    c.rect(M_L, ch_bot, usable_w, ch_h, fill=0, stroke=1)

    ln17 = np.asarray(bd.get("ln17", []), dtype=float)
    g_an = np.asarray(bd.get("g_anual", []), dtype=float)
    t_lbls = list(bd.get("territorios", []))
    px0, px1 = M_L + 58.0, page_w - M_R - 28.0
    py0, py1 = ch_bot + 34.0, ch_top - 24.0

    if len(ln17) >= 2:
        x_min, x_max = float(np.min(ln17)), float(np.max(ln17))
        y_min, y_max = float(np.min(g_an)), float(np.max(g_an))
        dx_pad = max((x_max - x_min) * 0.12, 0.08)
        dy_pad = max((y_max - y_min) * 0.16, 0.015)
        x_lo, x_hi = x_min - dx_pad, x_max + dx_pad
        y_lo, y_hi = y_min - dy_pad, y_max + dy_pad

        def sx_b(xv):
            return px0 + ((float(xv) - x_lo) / max(x_hi - x_lo, 1e-9)) * (px1 - px0)

        def sy_b(yv):
            return py0 + ((float(yv) - y_lo) / max(y_hi - y_lo, 1e-9)) * (py1 - py0)

        for k in range(5):
            yv = y_lo + ((y_hi - y_lo) / 4.0) * k
            yy = sy_b(yv)
            c.setStrokeColor(colors.HexColor("#E5E7EB"))
            c.setLineWidth(0.5)
            c.line(px0, yy, px1, yy)
            c.setFillColor(C_MUTED)
            c.setFont("Helvetica", 7.2)
            c.drawRightString(px0 - 6, yy - 2.3, _fmt_dec(yv, 3))

            xv = x_lo + ((x_hi - x_lo) / 4.0) * k
            xx = sx_b(xv)
            c.setStrokeColor(colors.HexColor("#F3F4F6"))
            c.line(xx, py0, xx, py1)
            c.drawCentredString(xx, py0 - 12, _fmt_dec(xv, 2))

        if y_lo < 0.0 < y_hi:
            c.setStrokeColor(C_BORDER)
            c.setLineWidth(0.7)
            c.line(px0, sy_b(0.0), px1, sy_b(0.0))

        c.setStrokeColor(C_DARK)
        c.setLineWidth(0.9)
        c.line(px0, py0, px1, py0)
        c.line(px0, py0, px0, py1)

        c.setFillColor(C_TEXT)
        c.setFont("Helvetica-Bold", 7.8)
        c.drawCentredString((px0 + px1) / 2.0, ch_bot + 8, "ln(ID 2017)")
        c.saveState()
        c.translate(M_L + 14, (py0 + py1) / 2.0)
        c.rotate(90)
        c.drawCentredString(0, 0, "Tasa de crecimiento anual media (T = 7)")
        c.restoreState()

        alpha_v = float(bd.get("alpha", 0.0))
        beta_v = float(bd.get("beta", 0.0))
        c.setStrokeColor(C_DARK)
        c.setLineWidth(1.2)
        c.setDash(4, 3)
        c.line(sx_b(x_min), sy_b(alpha_v + beta_v * x_min), sx_b(x_max), sy_b(alpha_v + beta_v * x_max))
        c.setDash()

        placed = []
        for idx_k, orig_i in enumerate(np.argsort(ln17)):
            cx, cy = sx_b(ln17[orig_i]), sy_b(g_an[orig_i])
            c.setFillColor(C_BLUE)
            c.setStrokeColor(colors.white)
            c.setLineWidth(0.8)
            c.circle(cx, cy, 3.8, fill=1, stroke=1)
            lbl = trunc_text(t_lbls[orig_i], 90.0, "Helvetica", 6.8)
            dy = 6.5 if (idx_k % 2 == 0) else -10.0
            ly = max(py0 + 4.0, min(py1 - 6.0, cy + dy))
            for ox, oy in placed:
                if abs(cx - ox) < 42.0 and abs(ly - oy) < 8.5:
                    ly = max(py0 + 4.0, min(py1 - 6.0, cy - dy))
                    break
            placed.append((cx, ly))
            c.setFillColor(C_TEXT)
            c.setFont("Helvetica", 6.8)
            if cx > px1 - 60:
                c.drawRightString(cx - 4, ly, lbl)
            elif cx < px0 + 45:
                c.drawString(cx + 4, ly, lbl)
            else:
                c.drawCentredString(cx, ly, lbl)

    hdr_par = ["N", "Alpha", "Beta", "R2", "p-valor", "Lambda", "Semivida (años)", "Sigma 17", "Sigma 24", "CV 17", "CV 24", "Gini 17", "Gini 24"]
    cw_par = [usable_w / len(hdr_par)] * len(hdr_par)
    n_inc_cr = n_t - int(row_cr["Excluidos_ln"])
    rows_par = [[
        f"{n_inc_cr}/{n_t}",
        _fmt_dec(row_cr["Alpha_OLS"], 4), _fmt_dec(row_cr["Beta_OLS"], 4),
        _fmt_dec(row_cr["R2_Beta"], 4), _fmt_dec(row_cr["p_valor_Beta"], 4),
        _fmt_dec(row_cr["Lambda_anual"], 4), _fmt_dec(row_cr["Semivida_anios"], 2),
        _fmt_dec(row_cr["Sigma_ln_2017"], 4), _fmt_dec(row_cr["Sigma_ln_2024"], 4),
        _fmt_dec(row_cr["CV_2017"], 4), _fmt_dec(row_cr["CV_2024"], 4),
        _fmt_dec(row_cr["Gini_2017"], 4), _fmt_dec(row_cr["Gini_2024"], 4),
    ]]
    draw_table(
        M_L, M_B + tbl_h_bot, cw_par, hdr_par, rows_par,
        row_h=18.0, hdr_h=20.0, font_size=7.3,
        aligns=["C"] * len(hdr_par), bold_rows=[0], fill_rows={0: C_TOT},
    )
    c.showPage()
    c.save()
    buf.seek(0)
    return buf.getvalue()
