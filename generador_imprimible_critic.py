# -*- coding: utf-8 -*-
"""
generador_imprimible_critic.py
Genera un PDF Carta horizontal sobrio (3 páginas) para el Trabajo Autónomo Unidad VI (CRITIC).
Solo valores, tablas y gráfico vectorial limpio: sin interpretaciones, sin fórmulas y sin párrafos extra.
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


def _fmt_int(v) -> str:
    try:
        fv = float(v)
        if not np.isfinite(fv):
            return "-"
        return f"{int(round(fv)):,}".replace(",", ".")
    except Exception:
        return "-"


def generar_pdf_imprimible_critic(
    calc: dict,
    titulo_region: str = "Región del Biobío",
) -> bytes:
    """
    Genera PDF Carta horizontal de 3 páginas en estilo sobrio (solo valores):
      Hoja 1: Matriz de correlaciones (2017), ponderaciones, Spearman y tabla de disparidad/convergencia.
      Hoja 2: Tabla completa de índices y rankings comparados (2017 y 2024) + SD, Promedio y CV.
      Hoja 3: Gráfico de dispersión Convergencia Beta (CRITIC) y tabla de parámetros numéricos.
    """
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

    M_L, M_R, M_T, M_B = 28.0, 28.0, 26.0, 24.0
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
        c.setFont("Helvetica-Bold", 11.0)
        c.drawString(M_L, y - 10, titulo)
        c.setStrokeColor(C_TEXT)
        c.setLineWidth(0.9)
        c.line(M_L, y - 16, page_w - M_R, y - 16)
        return y - 24

    def draw_subtitle(x: float, y: float, texto: str) -> float:
        c.setFillColor(C_TEXT)
        c.setFont("Helvetica-Bold", 8.4)
        c.drawString(x, y - 8, texto)
        return y - 13

    def trunc_text(txt: str, max_w: float, font_name: str, font_size: float) -> str:
        s = str(txt)
        if c.stringWidth(s, font_name, font_size) <= max_w:
            return s
        while len(s) > 2 and c.stringWidth(s + ".", font_name, font_size) > max_w:
            s = s[:-1]
        return s + "."

    def wrap_lines(txt: str, max_w: float, font_name: str, font_size: float, max_lines: int = 2):
        words = str(txt).split()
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
        x0, y_top, col_widths, headers, rows, row_h=14.0, hdr_h=20.0,
        font_size=7.4, aligns=None, bold_rows=None, fill_rows=None, cell_styles=None,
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
            fs_h = max(font_size - 0.2, 6.2)
            lns = wrap_lines(hdr, cw - 4, "Helvetica-Bold", fs_h, max_lines=2)
            c.setFont("Helvetica-Bold", fs_h)
            line_step = fs_h + 1.4
            tot_h = len(lns) * line_step
            y_txt = y_curr + (hdr_h + tot_h) / 2.0 - fs_h + 1.0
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
                c.setLineWidth(0.4)
                if bg is not None:
                    c.setFillColor(bg)
                    c.rect(x, y_curr, cw, row_h, fill=1, stroke=1)
                else:
                    c.rect(x, y_curr, cw, row_h, fill=0, stroke=1)

                if val is not None and str(val) != "":
                    fn = "Helvetica-Bold" if is_b else "Helvetica"
                    c.setFont(fn, font_size)
                    c.setFillColor(fg)
                    s_val = trunc_text(str(val), cw - 4, fn, font_size)
                    ty = y_curr + max(1.0, (row_h - font_size) / 2.0 + 0.8)
                    if al == "L":
                        c.drawString(x + 2.5, ty, s_val)
                    elif al == "C":
                        c.drawCentredString(x + cw / 2.0, ty, s_val)
                    else:
                        c.drawRightString(x + cw - 2.5, ty, s_val)
                x += cw
        return y_curr

    dims = list(calc["dims_order"])
    n_d = len(dims)
    corr_df = calc["corr_17"]
    df_pesos = calc["df_pesos"]
    df_res = calc["df_res"].sort_values(["Rk24_CRITIC", "Territorio"]).reset_index(drop=True)
    df_conv = calc["df_conv"]
    sp = calc["spearman"]

    # =========================================================================
    # HOJA 1: CORRELACIONES, PONDERACIONES Y DISPARIDAD / CONVERGENCIA
    # =========================================================================
    y1 = draw_title(f"1. Correlaciones, Ponderaciones y Convergencia (2017–2024) — {titulo_region}")

    # Bloque superior: Izquierda Correlaciones (2017), Derecha Spearman
    corr_w = usable_w * 0.66
    sp_x = M_L + corr_w + 16.0
    sp_w = page_w - M_R - sp_x

    y_c_sub = draw_subtitle(M_L, y1, "Matriz de correlaciones (2017)")
    w_d_lbl = min(110.0, corr_w * 0.25)
    w_d_col = (corr_w - w_d_lbl) / max(n_d, 1)
    cw_corr = [w_d_lbl] + [w_d_col] * n_d
    hdr_corr = ["Dimensión"] + dims
    rows_corr = []
    cstyles_corr = {}
    for i_d, d_row in enumerate(dims):
        vals_r = [d_row]
        for j_d, d_col in enumerate(dims):
            v = float(corr_df.loc[d_row, d_col])
            vals_r.append(_fmt_dec(v, 3))
            if i_d == j_d:
                cstyles_corr[(i_d, 1 + j_d)] = {"bg": C_TOT, "bold": True}
        rows_corr.append(vals_r)

    rh_corr = 15.0 if n_d <= 5 else 13.5
    y_after_corr = draw_table(
        M_L, y_c_sub, cw_corr, hdr_corr, rows_corr,
        row_h=rh_corr, hdr_h=20.0, font_size=7.2 if n_d <= 5 else 6.8,
        aligns=["L"] + ["R"] * n_d, cell_styles=cstyles_corr,
    )

    # Tabla Spearman a la derecha
    y_sp_sub = draw_subtitle(sp_x, y1, "Correlación de rangos (Spearman)")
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

    # Bloque medio: Ponderaciones por dimensión (ancho completo)
    y_mid = min(y_after_corr, y_after_sp) - 14.0
    y_w_sub = draw_subtitle(M_L, y_mid, "Ponderaciones por dimensión (base 2017)")
    w_p_lbl = 148.0
    w_p_tot = 62.0
    w_p_dim = (usable_w - w_p_lbl - w_p_tot) / max(n_d, 1)
    cw_w = [w_p_lbl] + [w_p_dim] * n_d + [w_p_tot]
    hdr_w = ["Indicador"] + dims + ["Total"]

    rows_w = [
        ["Desviación estándar (2017)"] + [_fmt_dec(x, 4) for x in df_pesos["Desv_Est_2017"]] + ["-"],
        ["Suma (1 - r)"] + [_fmt_dec(x, 4) for x in df_pesos["Suma_1_menos_r"]] + ["-"],
        ["C"] + [_fmt_dec(x, 4) for x in df_pesos["Contenido_Info_C"]] + [_fmt_dec(df_pesos["Contenido_Info_C"].sum(), 4)],
        ["Ponderador CRITIC"] + [_fmt_pct(x, 2) for x in df_pesos["Peso_CRITIC"]] + [_fmt_pct(df_pesos["Peso_CRITIC"].sum(), 2)],
        ["Ponderador Igual"] + [_fmt_pct(x, 2) for x in df_pesos["Peso_Iguales"]] + [_fmt_pct(df_pesos["Peso_Iguales"].sum(), 2)],
        ["Ponderador Justificado"] + [_fmt_pct(x, 2) for x in df_pesos["Peso_Justificados"]] + [_fmt_pct(df_pesos["Peso_Justificados"].sum(), 2)],
    ]
    y_after_w = draw_table(
        M_L, y_w_sub, cw_w, hdr_w, rows_w,
        row_h=15.0, hdr_h=20.0, font_size=7.3,
        aligns=["L"] + ["R"] * (n_d + 1),
        bold_rows=[3],
        fill_rows={3: C_TOT},
    )

    # Bloque inferior: Disparidad y convergencia (solo valores numéricos)
    y_bot = y_after_w - 16.0
    y_cv_sub = draw_subtitle(M_L, y_bot, "Disparidad y convergencia (2017 vs. 2024)")
    hdr_cv = [
        "Método", "Prom. 17", "Prom. 24", "SD 17", "SD 24",
        "CV 17", "CV 24", "Sigma 17", "Sigma 24",
        "Gini 17", "Gini 24", "Beta", "R2", "p-valor", "N (ln)",
    ]
    w_cv_m = 92.0
    w_cv_num = (usable_w - w_cv_m) / (len(hdr_cv) - 1)
    cw_cv = [w_cv_m] + [w_cv_num] * (len(hdr_cv) - 1)

    n_tot_t = len(df_res)
    rows_cv = []
    for _, rm in df_conv.iterrows():
        n_inc = n_tot_t - int(rm["Excluidos_ln"])
        rows_cv.append([
            str(rm["Metodo"]),
            _fmt_dec(rm["Promedio_2017"], dec_id),
            _fmt_dec(rm["Promedio_2024"], dec_id),
            _fmt_dec(rm["SD_2017"], dec_id),
            _fmt_dec(rm["SD_2024"], dec_id),
            _fmt_dec(rm["CV_2017"], 4),
            _fmt_dec(rm["CV_2024"], 4),
            _fmt_dec(rm["Sigma_ln_2017"], 4),
            _fmt_dec(rm["Sigma_ln_2024"], 4),
            _fmt_dec(rm["Gini_2017"], 4),
            _fmt_dec(rm["Gini_2024"], 4),
            _fmt_dec(rm["Beta_OLS"], 4),
            _fmt_dec(rm["R2_Beta"], 4),
            _fmt_dec(rm["p_valor_Beta"], 4),
            f"{n_inc}/{n_tot_t}",
        ])
    draw_table(
        M_L, y_cv_sub, cw_cv, hdr_cv, rows_cv,
        row_h=16.5, hdr_h=22.0, font_size=6.9,
        aligns=["L"] + ["R"] * 13 + ["C"],
        bold_rows=[2],
        fill_rows={2: C_TOT},
    )
    c.showPage()

    # =========================================================================
    # HOJA 2: ÍNDICES Y RANKINGS COMPARADOS (2017 Y 2024) + SD, PROMEDIO Y CV
    # =========================================================================
    escala_lbl = "0 a 100" if escala_100 else "0 a 1"
    y2 = draw_title(f"2. Índice de Desarrollo y Rankings (2017–2024, escala {escala_lbl}) — {titulo_region}")

    hdr_rk = [
        "Territorio",
        "ID17 Igual", "ID17 Just.", "ID17 CRITIC",
        "Rk17 Ig.", "Rk17 Ju.", "Rk17 CR",
        "ID24 Igual", "ID24 Just.", "ID24 CRITIC",
        "Rk24 Ig.", "Rk24 Ju.", "Rk24 CR",
        "Var. Rk",
    ]
    w_terr = 122.0
    w_id_c = 52.0
    w_rk_c = 38.0
    w_var_c = usable_w - w_terr - 6 * w_id_c - 6 * w_rk_c
    cw_rk = [
        w_terr,
        w_id_c, w_id_c, w_id_c,
        w_rk_c, w_rk_c, w_rk_c,
        w_id_c, w_id_c, w_id_c,
        w_rk_c, w_rk_c, w_rk_c,
        w_var_c,
    ]

    rows_rk = []
    cstyles_rk = {}
    for idx_r, r in df_res.iterrows():
        chg = int(r["Cambio_Rk_CRITIC_17_24"])
        chg_txt = f"+{chg}" if chg > 0 else str(chg)
        rows_rk.append([
            str(r["Territorio"]),
            _fmt_dec(r["ID17_Iguales"], dec_id),
            _fmt_dec(r["ID17_Justif"], dec_id),
            _fmt_dec(r["ID17_CRITIC"], dec_id),
            str(int(r["Rk17_Iguales"])),
            str(int(r["Rk17_Justif"])),
            str(int(r["Rk17_CRITIC"])),
            _fmt_dec(r["ID24_Iguales"], dec_id),
            _fmt_dec(r["ID24_Justif"], dec_id),
            _fmt_dec(r["ID24_CRITIC"], dec_id),
            str(int(r["Rk24_Iguales"])),
            str(int(r["Rk24_Justif"])),
            str(int(r["Rk24_CRITIC"])),
            chg_txt,
        ])
        for ci_hi in (3, 6, 9, 12):
            cstyles_rk[(idx_r, ci_hi)] = {"bg": C_TOT, "bold": True}

    # 3 filas resumen idénticas a la hoja del curso: Desviación estándar, Promedio, CV
    cols_num_rk = ["ID17_Iguales", "ID17_Justif", "ID17_CRITIC", "ID24_Iguales", "ID24_Justif", "ID24_CRITIC"]
    sds = {col: float(df_res[col].std(ddof=1)) for col in cols_num_rk}
    avgs = {col: float(df_res[col].mean()) for col in cols_num_rk}
    cvs = {col: (sds[col] / abs(avgs[col]) if abs(avgs[col]) > 1e-12 else 0.0) for col in cols_num_rk}

    n_rows_data = len(rows_rk)
    rows_rk.append([
        "Desviación estándar",
        _fmt_dec(sds["ID17_Iguales"], dec_id), _fmt_dec(sds["ID17_Justif"], dec_id), _fmt_dec(sds["ID17_CRITIC"], dec_id),
        "-", "-", "-",
        _fmt_dec(sds["ID24_Iguales"], dec_id), _fmt_dec(sds["ID24_Justif"], dec_id), _fmt_dec(sds["ID24_CRITIC"], dec_id),
        "-", "-", "-", "-",
    ])
    rows_rk.append([
        "Promedio",
        _fmt_dec(avgs["ID17_Iguales"], dec_id), _fmt_dec(avgs["ID17_Justif"], dec_id), _fmt_dec(avgs["ID17_CRITIC"], dec_id),
        "-", "-", "-",
        _fmt_dec(avgs["ID24_Iguales"], dec_id), _fmt_dec(avgs["ID24_Justif"], dec_id), _fmt_dec(avgs["ID24_CRITIC"], dec_id),
        "-", "-", "-", "-",
    ])
    rows_rk.append([
        "CV",
        _fmt_dec(cvs["ID17_Iguales"], 4), _fmt_dec(cvs["ID17_Justif"], 4), _fmt_dec(cvs["ID17_CRITIC"], 4),
        "-", "-", "-",
        _fmt_dec(cvs["ID24_Iguales"], 4), _fmt_dec(cvs["ID24_Justif"], 4), _fmt_dec(cvs["ID24_CRITIC"], 4),
        "-", "-", "-", "-",
    ])

    hdr_h2 = 22.0
    tot_rows2 = len(rows_rk)
    rh2 = min(20.0, (y2 - M_B - hdr_h2 - 6.0) / max(tot_rows2, 1))
    fs2 = 7.4 if tot_rows2 <= 22 else (6.8 if tot_rows2 <= 38 else 5.8)

    draw_table(
        M_L, y2, cw_rk, hdr_rk, rows_rk,
        row_h=rh2, hdr_h=hdr_h2, font_size=fs2,
        aligns=["L", "R", "R", "R", "C", "C", "C", "R", "R", "R", "C", "C", "C", "C"],
        bold_rows=[n_rows_data, n_rows_data + 1, n_rows_data + 2],
        fill_rows={n_rows_data: C_HDR, n_rows_data + 1: C_TOT, n_rows_data + 2: C_HDR},
        cell_styles=cstyles_rk,
    )
    c.showPage()

    # =========================================================================
    # HOJA 3: GRÁFICO DE CONVERGENCIA BETA (CRITIC) Y PARÁMETROS NUMÉRICOS
    # =========================================================================
    y3 = draw_title(f"3. Convergencia Beta — Método CRITIC (2017–2024) — {titulo_region}")

    bd = calc["beta_details"].get("Método CRITIC", {})
    row_cr = df_conv[df_conv["Metodo"] == "Método CRITIC"].iloc[0]

    tbl_h_bot = 52.0
    ch_top = y3 - 2.0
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

        # Grilla limpia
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

        # Línea y=0 si está dentro del rango
        if y_lo < 0.0 < y_hi:
            y0_line = sy_b(0.0)
            c.setStrokeColor(C_BORDER)
            c.setLineWidth(0.7)
            c.line(px0, y0_line, px1, y0_line)

        # Ejes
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

        # Recta OLS punteada
        alpha_v = float(bd.get("alpha", 0.0))
        beta_v = float(bd.get("beta", 0.0))
        y_fit_lo = alpha_v + beta_v * x_min
        y_fit_hi = alpha_v + beta_v * x_max
        c.setStrokeColor(C_DARK)
        c.setLineWidth(1.2)
        c.setDash(4, 3)
        c.line(sx_b(x_min), sy_b(y_fit_lo), sx_b(x_max), sy_b(y_fit_hi))
        c.setDash()

        # Puntos y etiquetas ordenados por X para reducir cruces
        orden_pts = np.argsort(ln17)
        placed = []
        for idx_k, orig_i in enumerate(orden_pts):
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
                    ly = cy - dy
                    ly = max(py0 + 4.0, min(py1 - 6.0, ly))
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

    # Tabla compacta inferior: solo parámetros numéricos
    hdr_par = [
        "N", "Alpha", "Beta", "R2", "p-valor",
        "Lambda", "Semivida (años)", "Sigma 17", "Sigma 24",
        "CV 17", "CV 24", "Gini 17", "Gini 24",
    ]
    cw_par = [usable_w / len(hdr_par)] * len(hdr_par)
    n_inc_cr = n_tot_t - int(row_cr["Excluidos_ln"])
    rows_par = [[
        f"{n_inc_cr}/{n_tot_t}",
        _fmt_dec(row_cr["Alpha_OLS"], 4),
        _fmt_dec(row_cr["Beta_OLS"], 4),
        _fmt_dec(row_cr["R2_Beta"], 4),
        _fmt_dec(row_cr["p_valor_Beta"], 4),
        _fmt_dec(row_cr["Lambda_anual"], 4),
        _fmt_dec(row_cr["Semivida_anios"], 2),
        _fmt_dec(row_cr["Sigma_ln_2017"], 4),
        _fmt_dec(row_cr["Sigma_ln_2024"], 4),
        _fmt_dec(row_cr["CV_2017"], 4),
        _fmt_dec(row_cr["CV_2024"], 4),
        _fmt_dec(row_cr["Gini_2017"], 4),
        _fmt_dec(row_cr["Gini_2024"], 4),
    ]]
    draw_table(
        M_L, M_B + tbl_h_bot, cw_par, hdr_par, rows_par,
        row_h=18.0, hdr_h=20.0, font_size=7.3,
        aligns=["C"] * len(hdr_par),
        bold_rows=[0],
        fill_rows={0: C_TOT},
    )

    c.showPage()
    c.save()
    buf.seek(0)
    return buf.getvalue()
