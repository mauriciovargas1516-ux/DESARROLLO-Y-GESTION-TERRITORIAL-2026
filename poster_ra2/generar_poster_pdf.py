#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os
import sys
import matplotlib
from PIL import Image
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase.pdfmetrics import stringWidth
from pypdf import PdfReader

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import generar_poster_ra2 as gp


def _registrar_fuentes():
    ttf_mpl = os.path.join(os.path.dirname(matplotlib.__file__), "mpl-data", "fonts", "ttf")
    candidatos = [
        ("/usr/share/fonts/truetype/crosextra/Carlito-Regular.ttf", "/usr/share/fonts/truetype/crosextra/Carlito-Bold.ttf"),
        ("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"),
        ("/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf", "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf"),
        (os.path.join(ttf_mpl, "DejaVuSans.ttf"), os.path.join(ttf_mpl, "DejaVuSans-Bold.ttf")),
    ]
    for reg_p, bold_p in candidatos:
        if os.path.exists(reg_p) and os.path.exists(bold_p):
            pdfmetrics.registerFont(TTFont("PosterSans", reg_p))
            pdfmetrics.registerFont(TTFont("PosterSans-Bold", bold_p))
            return "PosterSans", "PosterSans-Bold"
    return "Helvetica", "Helvetica-Bold"


def _wrap_lines(text, font_name, font_size, max_w_pt):
    words = str(text).split()
    lines, cur = [], ""
    for w in words:
        cand = (cur + " " + w).strip()
        if stringWidth(cand, font_name, font_size) <= max_w_pt:
            cur = cand
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines or [""]


def construir_poster_pdf(rutas_img, unidades, conclusiones, recomendaciones, logo_path=None):
    fn_reg, fn_bold = _registrar_fuentes()
    W_CM, H_CM = 77.0, 110.0
    out_path = os.path.join(gp.OUT_DIR, "Poster Biobio - Munoz y Vargas.pdf")

    c = canvas.Canvas(out_path, pagesize=(W_CM * cm, H_CM * cm))
    c.setAuthor(gp.AUTORES_STR)
    c.setTitle("Diagnóstico económico y territorial de la Región del Biobío (2014-2024)")
    c.setSubject("Desarrollo y Gestión Territorial - Ingeniería Comercial ULagos")
    c.setCreator(gp.AUTORES_STR)

    C_NAVY = colors.HexColor("#0F294A")
    C_BLUE = colors.HexColor("#00549F")
    C_TEAL = colors.HexColor("#0F766E")
    C_PURP = colors.HexColor("#4C1D95")
    C_AMBER = colors.HexColor("#D97706")
    C_GOLD = colors.HexColor("#FDE047")
    C_SLATE_DK = colors.HexColor("#0F172A")
    C_SLATE_LT = colors.HexColor("#F4F6F9")
    C_ICE = colors.HexColor("#F1F5F9")
    C_GREEN_BG = colors.HexColor("#F0FDF4")
    C_BORDER = colors.HexColor("#CBD5E1")
    C_WHITE = colors.white
    C_SUB = colors.HexColor("#DBEAFE")
    C_SUB2 = colors.HexColor("#E2E8F0")

    def y_top(y_cm, h_cm=0.0):
        return (H_CM - y_cm - h_cm) * cm

    def draw_box(x_cm, y_cm, w_cm, h_cm, fill_c, stroke_c=None, lw=1.0, radius_cm=0.0):
        c.saveState()
        c.setFillColor(fill_c)
        if stroke_c is not None:
            c.setStrokeColor(stroke_c)
            c.setLineWidth(lw)
        if radius_cm > 0:
            c.roundRect(x_cm * cm, y_top(y_cm, h_cm), w_cm * cm, h_cm * cm, radius_cm * cm, fill=1, stroke=1 if stroke_c else 0)
        else:
            c.rect(x_cm * cm, y_top(y_cm, h_cm), w_cm * cm, h_cm * cm, fill=1, stroke=1 if stroke_c else 0)
        c.restoreState()

    def draw_wrapped(x_cm, y_cm, w_cm, h_cm, paragraphs, font_name, font_size, color=C_SLATE_DK, align="left", bullet=False, leading_mult=1.22, para_gap_pt=4):
        c.saveState()
        c.setFillColor(color)
        c.setFont(font_name, font_size)
        max_w = (w_cm - 0.36) * cm
        y_curr = y_top(y_cm) - font_size * 0.95
        y_min = y_top(y_cm, h_cm) + 3
        leading = font_size * leading_mult
        for p_txt in paragraphs:
            full = f"• {p_txt}" if bullet else str(p_txt)
            lns = _wrap_lines(full, font_name, font_size, max_w)
            for li, ln in enumerate(lns):
                if y_curr < y_min:
                    break
                if align == "center":
                    c.drawCentredString((x_cm + w_cm / 2.0) * cm, y_curr, ln)
                else:
                    indent = (0.30 * cm) if (bullet and li > 0) else 0.0
                    c.drawString(x_cm * cm + 0.18 * cm + indent, y_curr, ln)
                y_curr -= leading
            y_curr -= para_gap_pt
        c.restoreState()

    draw_box(0, 0, W_CM, H_CM, C_SLATE_LT)

    # 1. Cabecera superior
    draw_box(2.0, 2.0, 73.0, 11.4, C_NAVY, radius_cm=0.45)
    draw_box(2.0, 12.8, 73.0, 0.6, C_AMBER)

    if logo_path and os.path.exists(logo_path):
        draw_box(3.0, 3.3, 11.4, 8.0, C_WHITE, stroke_c=C_BORDER, lw=1.0, radius_cm=0.35)
        with Image.open(logo_path) as im_l:
            lw_px, lh_px = im_l.size
        sc = min(10.2 / max(lw_px, 1), 6.8 / max(lh_px, 1))
        pw, ph = lw_px * sc, lh_px * sc
        c.drawImage(logo_path, (3.0 + (11.4 - pw) / 2.0) * cm, y_top(3.3 + (8.0 - ph) / 2.0, ph), width=pw * cm, height=ph * cm, preserveAspectRatio=True, mask="auto")
        tx_x, tx_w = 15.6, 58.2
    else:
        draw_box(3.0, 3.2, 9.8, 8.2, C_BLUE, stroke_c=C_WHITE, lw=1.5, radius_cm=0.35)
        draw_wrapped(3.1, 6.4, 9.6, 2.0, ["ULAGOS"], fn_bold, 26, C_WHITE, align="center")
        tx_x, tx_w = 14.2, 59.5

    draw_wrapped(tx_x, 2.75, tx_w, 3.6, ["DIAGNÓSTICO ECONÓMICO Y TERRITORIAL DE LA REGIÓN DEL BIOBÍO (2014-2024)"], fn_bold, 37, C_WHITE, leading_mult=1.15)
    draw_wrapped(tx_x, 6.65, tx_w, 2.0, ["Crecimiento económico, localización, disparidades, sistemas productivos locales, ordenamiento territorial e índice CRITIC"], fn_reg, 20, C_SUB, leading_mult=1.18)
    draw_wrapped(tx_x, 9.15, tx_w, 3.0, [f"Autores: {gp.AUTORES_STR}", "Desarrollo y Gestión Territorial (Prof. Claudio Mancilla)   |   Ingeniería Comercial   |   Universidad de Los Lagos, 2026"], fn_reg, 17, C_SUB2, leading_mult=1.22, para_gap_pt=5)

    # 2. Introducción, materiales y métodos
    draw_box(2.0, 14.5, 73.0, 10.5, C_WHITE, stroke_c=C_BORDER, lw=1.4, radius_cm=0.35)
    draw_box(2.0, 14.5, 73.0, 2.1, C_BLUE)
    draw_wrapped(2.6, 15.0, 71.8, 1.4, ["Introducción, materiales y métodos"], fn_bold, 23, C_WHITE)

    draw_wrapped(2.6, 17.0, 23.0, 1.0, ["Territorio y objetivo"], fn_bold, 16, C_NAVY)
    draw_wrapped(2.6, 18.0, 23.0, 6.6, ["Evaluar el desempeño económico, la organización espacial, la articulación productiva y el nivel de desarrollo de las 33 comunas de la Región del Biobío (provincias de Concepción, Biobío y Arauco) para fundamentar propuestas de gestión territorial."], fn_reg, 14.8, C_SLATE_DK)

    draw_wrapped(26.8, 17.0, 23.2, 1.0, ["Fuentes de información"], fn_bold, 16, C_NAVY)
    draw_wrapped(26.8, 18.0, 23.2, 6.6, [
        "Servicio de Impuestos Internos (2014-2024): ventas anuales en UF, empresas y trabajadores por rubro y comuna.",
        "INE: resultados comunales de los Censos 2017 y 2024.",
        "SINIM-SUBDERE y MDSF (CASEN-SAE): indicadores municipales de salud, gestión fiscal y pobreza (2017 y 2024).",
    ], fn_reg, 14.2, C_SLATE_DK, bullet=True, para_gap_pt=4)

    draw_wrapped(51.2, 17.0, 23.2, 1.0, ["Metodologías empleadas"], fn_bold, 16, C_NAVY)
    draw_wrapped(51.2, 18.0, 23.2, 6.6, [
        "Análisis regional: cuadrantes de Silva Lira, descomposición MADE, cocientes Qij, Qr, CRr y base exportadora.",
        "Disparidades: convergencia beta y sigma, curva de Lorenz, Gini, Theil y Hannah-Kay (REAT).",
        "Redes, OT y desarrollo: sociometría de Dini (2010), primacía IP4, Rondinelli, aislamiento vial y ponderación CRITIC.",
    ], fn_reg, 14.2, C_SLATE_DK, bullet=True, para_gap_pt=4)

    # 3. Seis tarjetas de unidades (2 columnas x 3 filas)
    col_xs, row_ys = [2.0, 39.4], [26.2, 48.8, 71.4]
    card_w, card_h = 35.6, 21.2
    accent_cols = [C_NAVY, C_BLUE, C_TEAL, C_PURP, C_TEAL, C_NAVY]

    for idx_u, u in enumerate(unidades):
        cx, cy, hdr_c = col_xs[idx_u % 2], row_ys[idx_u // 2], accent_cols[idx_u]
        draw_box(cx, cy, card_w, card_h, C_WHITE, stroke_c=C_BORDER, lw=1.4, radius_cm=0.35)
        draw_box(cx, cy, card_w, 2.9, hdr_c)
        draw_wrapped(cx + 0.5, cy + 0.22, card_w - 1.0, 0.85, [u["num"]], fn_bold, 13.5, C_GOLD)
        draw_wrapped(cx + 0.5, cy + 1.0, card_w - 1.0, 1.85, [u["titulo"]], fn_bold, 15.8, C_WHITE, leading_mult=1.12)

        img_p = rutas_img[u["img_key"]]
        c.drawImage(img_p, (cx + 0.7) * cm, y_top(cy + 3.2, 12.8), width=(card_w - 1.4) * cm, height=12.8 * cm, preserveAspectRatio=True, anchor="c")

        draw_box(cx + 0.6, cy + 16.2, card_w - 1.2, 4.5, C_ICE, stroke_c=C_BORDER, lw=0.8)
        draw_wrapped(cx + 0.85, cy + 16.4, card_w - 1.7, 4.2, u["bullets"], fn_reg, 13.2, C_SLATE_DK, bullet=True, leading_mult=1.18, para_gap_pt=3.2)

    # 4. Conclusiones y recomendaciones
    draw_box(2.0, 94.0, 73.0, 14.0, C_WHITE, stroke_c=C_NAVY, lw=1.8, radius_cm=0.35)
    draw_box(2.0, 94.0, 73.0, 2.2, C_NAVY)
    draw_wrapped(2.6, 94.55, 71.8, 1.4, ["Conclusiones y recomendaciones"], fn_bold, 23, C_WHITE, align="center")

    draw_box(2.8, 96.6, 34.8, 10.8, C_ICE, stroke_c=C_BORDER, lw=0.9)
    draw_wrapped(3.2, 96.95, 34.0, 1.0, ["Principales conclusiones del diagnóstico"], fn_bold, 16, C_NAVY)
    draw_wrapped(3.2, 98.1, 34.0, 9.1, conclusiones, fn_reg, 13.4, C_SLATE_DK, bullet=True, leading_mult=1.20, para_gap_pt=4.5)

    draw_box(38.6, 96.6, 35.6, 10.8, C_GREEN_BG, stroke_c=C_TEAL, lw=0.9)
    draw_wrapped(39.0, 96.95, 34.8, 1.0, ["Recomendaciones y actores territoriales"], fn_bold, 16, C_TEAL)
    draw_wrapped(39.0, 98.1, 34.8, 9.1, recomendaciones, fn_reg, 13.4, C_SLATE_DK, bullet=False, leading_mult=1.20, para_gap_pt=4.5)

    c.showPage()
    c.save()
    return out_path


def main():
    sin_dbx = "--sin-dropbox" in sys.argv
    _, _, logo_img = gp.detectar_plantillas_ulagos(sin_dbx=sin_dbx)
    data = gp.cargar_motores_y_calcular()
    rutas_img = {
        "u1": os.path.join(gp.IMG_DIR, "grafico_1_crecimiento.png"),
        "u2": os.path.join(gp.IMG_DIR, "grafico_2_espacio.png"),
        "u3": os.path.join(gp.IMG_DIR, "grafico_3_convergencia.png"),
        "u4": os.path.join(gp.IMG_DIR, "grafico_4_redes_spl.png"),
        "u5": os.path.join(gp.IMG_DIR, "grafico_5_ordenamiento.png"),
        "u6": os.path.join(gp.IMG_DIR, "grafico_6_desarrollo_critic.png"),
    }
    if not all(os.path.exists(p) for p in rutas_img.values()):
        rutas_img = gp.generar_graficos(data)
    unidades, conclusiones, recomendaciones = gp._textos_naturales(data)
    pdf_path = construir_poster_pdf(rutas_img, unidades, conclusiones, recomendaciones, logo_path=logo_img)

    reader = PdfReader(pdf_path)
    box = reader.pages[0].mediabox
    w_cm = float(box.width) / cm
    h_cm = float(box.height) / cm
    print(f"[OK] {os.path.basename(pdf_path)} | {w_cm:.2f} x {h_cm:.2f} cm | {os.path.getsize(pdf_path)/1024:.1f} KB")

    if not sin_dbx:
        gp.subir_a_dropbox([(pdf_path, os.path.basename(pdf_path))])


if __name__ == "__main__":
    main()
