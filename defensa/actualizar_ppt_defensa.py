#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os, io, math, shutil, subprocess, unicodedata, posixpath, dropbox, openpyxl
import numpy as np
from PIL import Image
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.enum.chart import (
    XL_CHART_TYPE, XL_LEGEND_POSITION, XL_MARKER_STYLE,
    XL_LABEL_POSITION, XL_TICK_LABEL_POSITION
)
from pptx.chart.data import CategoryChartData, XyChartData
from pptx.oxml.ns import qn
from pptx.oxml import parse_xml

CARPETA_DBX = "/POSTER_TERRITORIAL_RA2_2026"
BAK_ORIGINAL = "/tmp/backup_OFICIAL_con_fotos_originales.pptx"

env = dict(
    l.strip().replace('"', "").replace("'", "").split("=", 1)
    for l in open(os.path.expanduser("~/.env"), encoding="utf-8")
    if "=" in l and not l.strip().startswith("#")
)
dbx = dropbox.Dropbox(
    app_key=env["DROPBOX_APP_KEY"],
    app_secret=env["DROPBOX_APP_SECRET"],
    oauth2_refresh_token=env["DROPBOX_REFRESH_TOKEN"],
    timeout=120,
)

def norm(s):
    s = unicodedata.normalize("NFKD", str(s or "").lower())
    return "".join(c for c in s if not unicodedata.combining(c)).strip()

def fnum(v):
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v) if math.isfinite(float(v)) else None
    try:
        s = str(v).strip().replace("%", "").replace(" ", "")
        if "," in s and "." in s:
            s = s.replace(".", "").replace(",", ".")
        elif "," in s:
            s = s.replace(",", ".")
        x = float(s)
        return x if math.isfinite(x) else None
    except Exception:
        return None

def ols_line(xs, ys):
    n = len(xs)
    if n < 2:
        return None
    mx, my = sum(xs) / n, sum(ys) / n
    den = sum((x - mx) ** 2 for x in xs)
    if den <= 0:
        return None
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    b = num / den
    a = my - b * mx
    dy = sum((y - my) ** 2 for y in ys)
    r2 = (num ** 2) / (den * dy) if dy > 0 else 0.0
    x0, x1 = min(xs), max(xs)
    return [(x0, a + b * x0), (x1, a + b * x1)], b, r2

def dash_series(ser, dash="dash"):
    spPr = ser._element.find(qn("c:spPr"))
    if spPr is None:
        return
    ln = spPr.find(qn("a:ln"))
    if ln is None:
        return
    old = ln.find(qn("a:prstDash"))
    if old is not None:
        ln.remove(old)
    ln.append(parse_xml(f'<a:prstDash xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" val="{dash}"/>'))

def style_chart_base(chart, titulo, x_tit="", y_tit="", legend_pos=XL_LEGEND_POSITION.BOTTOM, show_legend=True):
    chart.has_title = True
    tf = chart.chart_title.text_frame
    tf.clear()
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = titulo
    r.font.name = "Calibri"
    r.font.size = Pt(9.0)
    r.font.bold = True
    r.font.color.rgb = RGBColor(15, 41, 74)

    chart.has_legend = show_legend
    if show_legend:
        chart.legend.position = legend_pos
        chart.legend.include_in_layout = False
        chart.legend.font.name = "Calibri"
        chart.legend.font.size = Pt(6.5)

    for ax_name, ax_tit in [("category_axis", x_tit), ("value_axis", y_tit)]:
        try:
            ax = getattr(chart, ax_name)
            ax.tick_labels.font.name = "Calibri"
            ax.tick_labels.font.size = Pt(6.5)
            ax.tick_labels.font.color.rgb = RGBColor(55, 65, 81)
            ax.has_major_gridlines = True
            ax.major_gridlines.format.line.color.rgb = RGBColor(229, 231, 235)
            ax.major_gridlines.format.line.width = Pt(0.5)
            if ax_tit:
                ax.has_title = True
                tf_a = ax.axis_title.text_frame
                tf_a.clear()
                pa = tf_a.paragraphs[0]
                ra = pa.add_run()
                ra.text = ax_tit
                ra.font.name = "Calibri"
                ra.font.size = Pt(7.0)
                ra.font.bold = True
                ra.font.color.rgb = RGBColor(51, 65, 85)
        except Exception:
            pass

def label_points_pos(ser, labels_list, pos_map, size_pt=6.0):
    """pos_map: dict {norm(comuna): XL_LABEL_POSITION}"""
    placed = False
    for i, lbl in enumerate(labels_list):
        k = norm(lbl)
        if k in pos_map:
            try:
                dl = ser.points[i].data_label
                dl.position = pos_map[k]
                tf = dl.text_frame
                tf.word_wrap = False
                tf.clear()
                p = tf.paragraphs[0]
                r = p.add_run()
                r.text = str(lbl)
                r.font.name = "Calibri"
                r.font.size = Pt(size_pt)
                r.font.bold = True
                r.font.color.rgb = RGBColor(15, 23, 42)
                bodyPr = tf._txBody.find(qn("a:bodyPr"))
                if bodyPr is not None:
                    bodyPr.set("wrap", "none")
                placed = True
            except Exception:
                pass
    if placed:
        dLbls = ser._element.find(qn("c:dLbls"))
        if dLbls is not None:
            for tag in ("c:showLegendKey", "c:showVal", "c:showCatName", "c:showSerName", "c:showPercent", "c:showBubbleSize"):
                el = dLbls.find(qn(tag))
                if el is not None:
                    el.set("val", "0")
                else:
                    dLbls.append(parse_xml(f'<{tag} xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" val="0"/>'))

def add_bar_value_labels(ser, fmt_str="0.0", size_pt=6.0, color=RGBColor(30, 41, 59)):
    ser.has_data_labels = True
    dl = ser.data_labels
    dl.show_value = True
    dl.number_format = fmt_str
    dl.position = XL_LABEL_POSITION.OUTSIDE_END
    dl.font.name = "Calibri"
    dl.font.size = Pt(size_pt)
    dl.font.bold = True
    dl.font.color.rgb = color

def crop_clean_half(orig_pic, side):
    im = Image.open(io.BytesIO(orig_pic.image.blob)).convert("RGB")
    arr = np.array(im)
    h, w, _ = arr.shape
    band = arr[int(h * 0.04):int(h * 0.90), :, :]
    is_white = np.mean(band > 245, axis=(0, 2)) > 0.996
    runs, start = [], None
    for x in range(int(w * 0.30), int(w * 0.65)):
        if is_white[x]:
            if start is None:
                start = x
        else:
            if start is not None:
                runs.append((start, x - 1, x - start))
                start = None
    if start is not None:
        runs.append((start, int(w * 0.65) - 1, int(w * 0.65) - start))
    if runs:
        runs.sort(key=lambda t: t[2], reverse=True)
        split_x = (runs[0][0] + runs[0][1]) // 2
    else:
        split_x = w // 2
    row_white = np.mean(arr[:, int(w * 0.05):int(w * 0.95), :] > 245, axis=(1, 2)) > 0.995
    cut_y, seen_text = h, False
    for y in range(h - 1, int(h * 0.80), -1):
        if not row_white[y]:
            seen_text = True
        elif seen_text and row_white[y]:
            cut_y = y
            break
    return im.crop((0, 0, split_x, cut_y)) if side == "left" else im.crop((split_x, 0, w, cut_y))

def add_cropped_half(sl, orig_pic, side, box, link=None, tag=""):
    crop = crop_clean_half(orig_pic, side)
    b = io.BytesIO()
    crop.save(b, format="PNG")
    b.seek(0)
    x, y, w, h = box
    cw, ch = crop.size
    ar = cw / float(ch)
    if (w / float(h)) > ar:
        nw = int(h * ar)
        nx, ny, nh = x + (w - nw) // 2, y, h
    else:
        nh = int(w / ar)
        nx, ny, nw = x, y + (h - nh) // 2, w
    sh = sl.shapes.add_picture(b, nx, ny, nw, nh)
    sh.name = f"NAT_CROP_{tag}"
    if link:
        sh.click_action.hyperlink.address = link
    return sh

def set_box_lines(sl, box_name, nuevas_lineas):
    """Reemplaza texto conservando fuente, tamaño, negrita, color y espaciado exacto del original."""
    sh = next((s for s in sl.shapes if s.name == box_name and s.has_text_frame), None)
    if not sh:
        return
    tf = sh.text_frame
    p0 = tf.paragraphs[0]
    r0 = p0.runs[0] if p0.runs else None
    f_name = (r0.font.name if r0 and r0.font.name else "Calibri")
    f_size = (r0.font.size if r0 and r0.font.size else Pt(10.2))
    f_bold = (r0.font.bold if r0 else False)
    f_rgb = (r0.font.color.rgb if (r0 and r0.font.color and r0.font.color.type) else RGBColor(15, 23, 42))
    sp_after = p0.space_after
    sp_before = p0.space_before
    line_sp = p0.line_spacing

    tf.clear()
    for idx, linea in enumerate(nuevas_lineas):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        if sp_after is not None: p.space_after = sp_after
        if sp_before is not None: p.space_before = sp_before
        if line_sp is not None: p.line_spacing = line_sp
        r = p.add_run()
        r.text = linea
        r.font.name = f_name
        r.font.size = f_size
        r.font.bold = f_bold
        r.font.color.rgb = f_rgb

# 1) Listar Dropbox y descargar insumos
res = dbx.files_list_folder(CARPETA_DBX, recursive=True)
entries = list(res.entries)
while res.has_more:
    res = dbx.files_list_folder_continue(res.cursor)
    entries.extend(res.entries)
files = [e for e in entries if isinstance(e, dropbox.files.FileMetadata) and not e.name.startswith("~$")]

def pick_file(pred):
    cands = [f for f in files if pred(f)]
    if not cands:
        return None
    cands.sort(key=lambda f: (f.path_display.count("/"), -f.server_modified.timestamp()))
    return cands[0]

f_ppt  = pick_file(lambda f: f.name.lower().endswith(".pptx") and "oficial" in f.name.lower())
f_reg  = pick_file(lambda f: f.name.lower().endswith(".xlsx") and any(k in norm(f.name) for k in ("biobio 2014", "analisis_regional")))
f_red  = pick_file(lambda f: f.name.lower().endswith(".xlsx") and "pymemad" in norm(f.name))
f_crit = pick_file(lambda f: f.name.lower().endswith(".xlsx") and "critic" in norm(f.name))

if not f_ppt:
    raise SystemExit("No encontré *OFICIAL*.pptx en " + CARPETA_DBX)

ppt_dir = posixpath.dirname(f_ppt.path_display)
print("PPT objetivo:", f_ppt.path_display)

wbs, excel_info = {}, {}
for key, fm in [("reg", f_reg), ("red", f_red), ("crit", f_crit)]:
    if not fm:
        print(f"  [AVISO] No se encontró Excel '{key}'")
        continue
    rel = posixpath.relpath(fm.path_display, ppt_dir)
    _, r = dbx.files_download(fm.path_lower)
    wb = openpyxl.load_workbook(io.BytesIO(r.content), data_only=True)
    wbs[key] = wb
    excel_info[key] = (rel, list(wb.sheetnames))
    print(f"  [{key.upper()}] {rel} -> {len(wb.sheetnames)} hojas")

def get_ws(key, patrones):
    wb = wbs.get(key)
    if not wb:
        return None
    for pat in patrones:
        pn = norm(pat)
        for h in wb.sheetnames:
            if norm(h) == pn:
                return wb[h]
    for pat in patrones:
        pn = norm(pat)
        for h in wb.sheetnames:
            if pn in norm(h):
                return wb[h]
    return None

def buscar_hoja(key, patrones, celda="A1"):
    if key not in excel_info:
        return None
    rel, hojas = excel_info[key]
    for pat in patrones:
        pn = norm(pat)
        for h in hojas:
            if norm(h) == pn:
                return f"{rel}#'{h}'!{celda}"
    for pat in patrones:
        pn = norm(pat)
        for h in hojas:
            if pn in norm(h):
                return f"{rel}#'{h}'!{celda}"
    return None

_, r_ppt = dbx.files_download(f_ppt.path_lower)
if not os.path.exists(BAK_ORIGINAL):
    open(BAK_ORIGINAL, "wb").write(r_ppt.content)
prs_fotos = Presentation(BAK_ORIGINAL)
prs = Presentation(BAK_ORIGINAL)

def get_orig_pic(num_sl):
    sl_o = prs_fotos.slides[num_sl - 1]
    pics = [sh for sh in sl_o.shapes if sh.shape_type == 13]
    return max(pics, key=lambda s: s.width * s.height) if pics else None

# =========================================================================
# EXTRACTORES DE DATOS
# =========================================================================
def data_silva():
    ws = get_ws("reg", ["cuadrantes silva", "silva"])
    if not ws: return None
    hdr_r = c_com = c_x = c_y = c_cuad = None
    for r in range(1, 10):
        row = [norm(ws.cell(r, c).value) for c in range(1, ws.max_column + 1)]
        if sum(1 for x in row if x) >= 4 and any("comuna" in x for x in row) and any("cuadrante" in x for x in row):
            hdr_r = r
            for c, txt in enumerate(row, 1):
                if "comuna" in txt and not c_com: c_com = c
                if ("per c" in txt or "pc" in txt or "habitante" in txt) and not c_x: c_x = c
                if ("tasa" in txt or "crec" in txt) and not c_y: c_y = c
                if "cuadrante" in txt and not c_cuad: c_cuad = c
            break
    if not (hdr_r and c_com and c_x and c_y and c_cuad): return None
    rows = []
    for r in range(hdr_r + 1, ws.max_row + 1):
        com = ws.cell(r, c_com).value
        if not com or norm(com).startswith(("total", "promedio", "suma", "regi", "clasif", "fuente")): continue
        x, y = fnum(ws.cell(r, c_x).value), fnum(ws.cell(r, c_y).value)
        cuad = str(ws.cell(r, c_cuad).value or "").strip()
        if x is not None and y is not None and cuad:
            rows.append((str(com).strip(), x, y, cuad))
    if len(rows) < 5: return None
    if max(abs(r[2]) for r in rows) <= 1.2:
        rows = [(c, x, y * 100.0, q) for c, x, y, q in rows]
    return rows

def data_made():
    ws = get_ws("reg", ["made"])
    if not ws: return None
    def leer_bloque(kw):
        start_r = next((r for r in range(1, ws.max_row + 1) if kw in norm(ws.cell(r, 1).value) and "2014" in norm(ws.cell(r, 1).value)), None)
        if not start_r:
            start_r = next((r for r in range(1, ws.max_row + 1) if kw in norm(ws.cell(r, 1).value)), None)
        if not start_r: return {}
        h_r = next((r for r in range(start_r + 1, min(start_r + 6, ws.max_row + 1)) if sum(1 for c in range(2, ws.max_column + 1) if ws.cell(r, c).value) >= 10), None)
        if not h_r: return {}
        t_r = next((r for r in range(h_r + 1, min(h_r + 28, ws.max_row + 1)) if norm(ws.cell(r, 1).value).startswith("total") or "suma" in norm(ws.cell(r, 1).value) or (kw in norm(ws.cell(r, 1).value) and r > h_r + 5)), None)
        if not t_r: return {}
        out = {}
        for c in range(2, ws.max_column + 1):
            com = ws.cell(h_r, c).value
            val = fnum(ws.cell(t_r, c).value)
            if com and val is not None:
                out[norm(com)] = (str(com).strip(), val / 1e6)
        return out
    ed, ee = leer_bloque("diferencial"), leer_bloque("estructural")
    if not ed or not ee: return None
    foco = ["Arauco", "Los Ángeles", "San Pedro de la Paz", "Concepción", "Talcahuano", "Coronel"]
    res = [(ee[norm(n)][0], ee[norm(n)][1], ed[norm(n)][1]) for n in foco if norm(n) in ee and norm(n) in ed]
    return res if len(res) >= 3 else None

def data_qr_crr():
    ws = get_ws("reg", ["especializacion", "qr"])
    if not ws: return None
    hdr_r = c_com = c_qr = c_crr = None
    for r in range(1, ws.max_row + 1):
        row = [norm(ws.cell(r, c).value) for c in range(1, ws.max_column + 1)]
        if sum(1 for x in row if x) >= 4 and any("comuna" in x for x in row) and any("qr" in x for x in row) and any("crr" in x or "reestruct" in x for x in row):
            hdr_r = r
            for c, txt in enumerate(row, 1):
                if "comuna" in txt and not c_com: c_com = c
                if "qr" in txt and "2024" in txt: c_qr = c
                if "crr" in txt or "reestruct" in txt: c_crr = c
            if not c_qr:
                for c, txt in enumerate(row, 1):
                    if "qr" in txt: c_qr = c
            break
    if not (hdr_r and c_com and c_qr and c_crr): return None
    out = []
    for r in range(hdr_r + 1, ws.max_row + 1):
        com = ws.cell(r, c_com).value
        if not com or norm(com).startswith(("total", "promedio", "suma", "regi")): continue
        x, y = fnum(ws.cell(r, c_qr).value), fnum(ws.cell(r, c_crr).value)
        if x is not None and y is not None:
            out.append((str(com).strip(), x, y))
    return out if len(out) >= 5 else None

def data_base_totales():
    def leer_base(pat):
        ws = get_ws("reg", [pat])
        if not ws: return {}
        h_r = next((r for r in range(1, 8) if sum(1 for c in range(2, ws.max_column + 1) if ws.cell(r, c).value) >= 15), None)
        if not h_r: return {}
        tot_r = next((r for r in range(h_r + 1, ws.max_row + 1) if norm(ws.cell(r, 1).value).startswith("total")), None)
        out = {}
        for c in range(2, ws.max_column + 1):
            com = ws.cell(h_r, c).value
            if not com or norm(com).startswith(("total", "regi")): continue
            val = fnum(ws.cell(tot_r, c).value) if tot_r else None
            if val is None:
                val = sum(v for r in range(h_r + 1, ws.max_row + 1)
                          if not norm(ws.cell(r, 1).value).startswith("total")
                          for v in [fnum(ws.cell(r, c).value)] if v is not None)
            if val > 0:
                out[norm(com)] = (str(com).strip(), val)
        return out
    b14, b24 = leer_base("base 2014"), leer_base("base 2024")
    comunes = [k for k in b14 if k in b24 and b14[k][1] > 0 and b24[k][1] > 0]
    if len(comunes) < 10: return None
    conv, v14_l, v24_l = [], [], []
    for k in comunes:
        nom, v14 = b14[k]; _, v24 = b24[k]
        conv.append((nom, math.log(v14), (math.log(v24 / v14) / 10.0) * 100.0))
        v14_l.append(v14); v24_l.append(v24)
    def lorenz(vals):
        sv = sorted(vals); tot = sum(sv); n = len(sv)
        pts, ac = [(0.0, 0.0)], 0.0
        for i, v in enumerate(sv, 1):
            ac += v; pts.append((i / n, ac / tot))
        return pts
    return conv, lorenz(v14_l), lorenz(v24_l)

def data_pymemad_centralidad():
    ws = get_ws("red", ["matriz sociometrica", "sociometrica", "matriz"])
    if not ws: return None
    for r in range(1, ws.max_row + 1):
        hdr = []
        for c in range(2, ws.max_column + 1):
            v = ws.cell(r, c).value
            if v and not norm(v).startswith(("total", "grado", "central", "rol", "suma")):
                hdr.append((c, str(v).strip()))
            elif hdr:
                break
        if len(hdr) >= 5:
            actores = []
            for rr in range(r + 1, min(r + 1 + len(hdr) + 2, ws.max_row + 1)):
                nm = ws.cell(rr, 1).value or ws.cell(rr, 2).value
                if not nm or norm(nm).startswith(("total", "densid", "grado", "suma")): continue
                vals = [fnum(ws.cell(rr, cc).value) for cc, _ in hdr]
                if sum(1 for x in vals if x in (0.0, 1.0)) >= len(hdr) - 1:
                    grado = sum(1 for x in vals if x and x > 0)
                    actores.append((str(nm).strip(), round(grado / max(1, len(hdr) - 1) * 100.0, 1)))
            if len(actores) >= 4:
                actores.sort(key=lambda t: t[1], reverse=True)
                return actores
    return None

def data_rondinelli():
    ws = get_ws("reg", ["rondinelli"])
    if not ws: return None
    hdr_r = c_com = c_pob = c_ind = None
    for r in range(1, ws.max_row + 1):
        row = [norm(ws.cell(r, c).value) for c in range(1, ws.max_column + 1)]
        if sum(1 for x in row if x) >= 4 and any("comuna" in x for x in row) and any("rondinelli" in x or "indice funcional" in x for x in row):
            hdr_r = r
            for c, txt in enumerate(row, 1):
                if "comuna" in txt and not c_com: c_com = c
                if "pob" in txt and "%" not in txt and not c_pob: c_pob = c
                if ("rondinelli" in txt or "indice funcional" in txt) and not c_ind: c_ind = c
            break
    if not (hdr_r and c_com and c_pob and c_ind): return None
    out = []
    for r in range(hdr_r + 1, ws.max_row + 1):
        com = ws.cell(r, c_com).value
        if not com or norm(com).startswith(("total", "suma", "peso", "ponder", "fuente", "promedio")): break
        xv, yv = fnum(ws.cell(r, c_pob).value), fnum(ws.cell(r, c_ind).value)
        if xv is not None and yv is not None:
            out.append((str(com).strip(), xv / 1000.0 if xv > 1000 else xv, yv))
    return out if len(out) >= 5 else None

def data_aislamiento():
    ws = get_ws("reg", ["aislamiento"])
    if not ws: return None
    hdr_r = c_com = c_val = None
    for r in range(1, 10):
        row = [norm(ws.cell(r, c).value) for c in range(1, ws.max_column + 1)]
        cc = next((c for c, t in enumerate(row, 1) if "comuna" in t and "matriz" not in t), None)
        cv = next((c for c, t in enumerate(row, 1) if "aislam" in t and ("indice" in t or "%" in t)), None)
        if cc and cv:
            hdr_r, c_com, c_val = r, cc, cv
            break
    if not (hdr_r and c_com and c_val): return None
    rows = []
    for r in range(hdr_r + 1, ws.max_row + 1):
        com = ws.cell(r, c_com).value
        if not com or norm(com).startswith(("total", "promedio", "suma", "fuente")): continue
        v = fnum(ws.cell(r, c_val).value)
        if v is not None:
            rows.append((str(com).strip(), round(v * 100.0 if v <= 1.05 else v, 1)))
    if len(rows) < 6: return None
    rows.sort(key=lambda t: t[1])
    return rows[:4] + rows[-4:]

def data_critic_completo():
    ws17, ws24 = get_ws("crit", ["para_r"]), get_ws("crit", ["para_r_2024"])
    if not (ws17 and ws24): return None
    dims = [str(ws17.cell(1, c).value).replace("_", " ").strip() for c in range(2, 6)]
    coms17, M17, map24 = [], [], {}
    for r in range(2, ws17.max_row + 1):
        nm = ws17.cell(r, 1).value; vs = [fnum(ws17.cell(r, c).value) for c in range(2, 6)]
        if nm and all(v is not None for v in vs): coms17.append(str(nm).strip()); M17.append(vs)
    for r in range(2, ws24.max_row + 1):
        nm = ws24.cell(r, 1).value; vs = [fnum(ws24.cell(r, c).value) for c in range(2, 6)]
        if nm and all(v is not None for v in vs): map24[norm(nm)] = vs
    pairs = [(nm, m17, map24[norm(nm)]) for nm, m17 in zip(coms17, M17) if norm(nm) in map24]
    if len(pairs) < 5: return None
    X17 = np.array([p[1] for p in pairs]) * 100.0
    X24 = np.array([p[2] for p in pairs]) * 100.0
    sd = np.std(X17, axis=0, ddof=1)
    corr = np.corrcoef(X17, rowvar=False)
    C = sd * np.sum(1.0 - corr, axis=0)
    w_cr = C / np.sum(C)
    id17, id24 = X17 @ w_cr, X24 @ w_cr
    conv = [(pairs[i][0], math.log(id17[i]), (math.log(id24[i] / id17[i]) / 7.0) * 100.0) for i in range(len(pairs))]
    return (dims, [round(float(w)*100.0, 1) for w in w_cr], [25.0]*len(dims), [35.0, 25.0, 20.0, 20.0][:len(dims)]), conv

# =========================================================================
# CONSTRUCTORES NATIVOS CON ETIQUETAS ENRIQUECIDAS Y MADE 100% CORREGIDO
# =========================================================================
def build_u1_left(sl, box):
    rows = data_silva()
    if not rows: return False
    grupos = [
        ("Dinámica",     lambda q: "dinam" in norm(q),  RGBColor(22, 163, 74)),
        ("Emergente",    lambda q: "emerg" in norm(q),  RGBColor(37, 99, 235)),
        ("Estancada",    lambda q: "estanc" in norm(q), RGBColor(234, 88, 12)),
        ("En retroceso", lambda q: "retro" in norm(q),  RGBColor(220, 38, 38)),
    ]
    # Leer promedios regionales exactos desde la fila 38 de Cuadrantes Silva (fallback 564.63 y 1.48)
    x_prom, y_prom = 564.63, 1.48
    ws_s = get_ws("reg", ["cuadrantes silva", "silva"])
    if ws_s:
        for rr in range(30, ws_s.max_row + 1):
            if "promedio" in norm(ws_s.cell(rr, 7).value) or "suma total" in norm(ws_s.cell(rr, 1).value):
                yp = fnum(ws_s.cell(rr, 5).value)
                xp = fnum(ws_s.cell(rr, 6).value)
                if xp and xp > 50: x_prom = xp
                if yp is not None: y_prom = yp * 100.0 if abs(yp) <= 1.2 else yp
                break

    cd = XyChartData()
    meta_s = []
    for nom, pred, col in grupos:
        sub = [r for r in rows if pred(r[3])]
        if sub:
            s = cd.add_series(f"{nom} ({len(sub)})")
            for _, x, y, _ in sub: s.add_data_point(x, y)
            meta_s.append((col, [r[0] for r in sub]))

    n_base = len(meta_s)
    # Líneas punteadas de cuadrantes (vertical X=x_prom, horizontal Y=y_prom)
    sv = cd.add_series("_ref_v")
    sv.add_data_point(x_prom, -12.0); sv.add_data_point(x_prom, 30.0)
    sh = cd.add_series("_ref_h")
    sh.add_data_point(0.0, y_prom); sh.add_data_point(3400.0, y_prom)

    # Etiquetas discretas de los 4 cuadrantes
    quads = [
        (2350.0, 27.5,  "I. DINÁMICAS (+,+)"),
        (260.0,  28.0,  "II. EMERGENTES (-,+)"),
        (2350.0, -10.5, "III. ESTANCADAS (+,-)"),
        (260.0,  -10.5, "IV. EN RETROCESO (-,-)"),
    ]
    sq = cd.add_series("_quads")
    for qx, qy, _ in quads:
        sq.add_data_point(qx, qy)

    ch = sl.shapes.add_chart(XL_CHART_TYPE.XY_SCATTER, *box, cd).chart
    style_chart_base(ch, "Tipología de Silva Lira (2014-2024)", "Ventas per cápita 2024 (UF/hab.)", "Crec. anual (%)")
    pos_map = {
        norm("San Rosendo"):        XL_LABEL_POSITION.RIGHT,
        norm("Negrete"):            XL_LABEL_POSITION.RIGHT,
        norm("Alto Biobío"):        XL_LABEL_POSITION.RIGHT,
        norm("Los Ángeles"):        XL_LABEL_POSITION.RIGHT,
        norm("Talcahuano"):         XL_LABEL_POSITION.RIGHT,
        norm("Concepción"):         XL_LABEL_POSITION.RIGHT,
        norm("Coronel"):            XL_LABEL_POSITION.RIGHT,
        norm("Los Álamos"):         XL_LABEL_POSITION.RIGHT,
        norm("San Pedro de la Paz"):XL_LABEL_POSITION.RIGHT,
        norm("Arauco"):             XL_LABEL_POSITION.LEFT,
    }
    for idx_s, (col, lbls) in enumerate(meta_s):
        ser = ch.series[idx_s]
        ser.format.line.fill.background()
        ser.marker.style = XL_MARKER_STYLE.CIRCLE; ser.marker.size = 5
        ser.marker.format.fill.solid(); ser.marker.format.fill.fore_color.rgb = col
        ser.marker.format.line.fill.background()
        label_points_pos(ser, lbls, pos_map, size_pt=5.8)

    # Estilizar las 2 líneas de cuadrantes en rojo punteado
    for idx_ref in (n_base, n_base + 1):
        sr = ch.series[idx_ref]
        sr.marker.style = XL_MARKER_STYLE.NONE
        sr.format.line.color.rgb = RGBColor(185, 28, 28)
        sr.format.line.width = Pt(1.0)
        dash_series(sr, "dash")

    # Estilizar etiquetas de los 4 cuadrantes (sin marcador ni línea)
    ser_q = ch.series[n_base + 2]
    ser_q.format.line.fill.background()
    ser_q.marker.style = XL_MARKER_STYLE.NONE
    for qi, (_, _, qtxt) in enumerate(quads):
        dl = ser_q.points[qi].data_label
        dl.position = XL_LABEL_POSITION.CENTER
        tf = dl.text_frame
        tf.word_wrap = False
        tf.clear()
        pq = tf.paragraphs[0]
        rq = pq.add_run()
        rq.text = qtxt
        rq.font.name = "Calibri"
        rq.font.size = Pt(5.5)
        rq.font.bold = True
        rq.font.color.rgb = RGBColor(100, 116, 139)
        bpr = tf._txBody.find(qn("a:bodyPr"))
        if bpr is not None:
            bpr.set("wrap", "none")
    dLbls_q = ser_q._element.find(qn("c:dLbls"))
    if dLbls_q is not None:
        for tag in ("c:showLegendKey", "c:showVal", "c:showCatName", "c:showSerName", "c:showPercent", "c:showBubbleSize"):
            el = dLbls_q.find(qn(tag))
            if el is not None: el.set("val", "0")
            else: dLbls_q.append(parse_xml(f'<{tag} xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" val="0"/>'))

    # Ocultar las 3 series auxiliares de la leyenda respetando el orden estricto OOXML
    leg = ch.legend._element
    ins_pos = 1 if (len(leg) > 0 and leg[0].tag == qn("c:legendPos")) else 0
    for off, idx_h in enumerate((n_base, n_base + 1, n_base + 2)):
        leg.insert(ins_pos + off, parse_xml(
            f'<c:legendEntry xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart">'
            f'<c:idx val="{idx_h}"/><c:delete val="1"/></c:legendEntry>'
        ))

    try:
        ch.category_axis.minimum_scale = 0.0; ch.category_axis.maximum_scale = 3400.0
        ch.value_axis.minimum_scale = -12.0; ch.value_axis.maximum_scale = 30.0
    except Exception:
        pass
    return True

def build_u1_right(sl, box):
    rows = data_made()
    if not rows: return False
    rows_rev = list(reversed(rows))
    cd = CategoryChartData()
    cd.categories = [r[0] for r in rows_rev]
    cd.add_series("Efecto estructural (EE)", [round(r[1], 1) for r in rows_rev])
    cd.add_series("Efecto diferencial (ED)", [round(r[2], 1) for r in rows_rev])
    ch = sl.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, *box, cd).chart
    style_chart_base(ch, "Descomposición MADE en 6 comunas (2014-2024)", "", "Variación (millones de UF)")
    # FIX 1: nombres de comunas siempre al borde izquierdo (no encima del 0)
    ch.category_axis.tick_label_position = XL_TICK_LABEL_POSITION.LOW
    # FIX 2: barras negativas solidas (NO blancas/huecas) + valores numéricos discretos
    cols = [RGBColor(37, 99, 235), RGBColor(234, 88, 12)]
    for ser, col in zip(ch.series, cols):
        ser.invert_if_negative = False
        ser.format.fill.solid()
        ser.format.fill.fore_color.rgb = col
        ser.format.line.fill.background()
        add_bar_value_labels(ser, fmt_str="0.0", size_pt=5.5)
    try:
        ch.value_axis.minimum_scale = -130.0; ch.value_axis.maximum_scale = 105.0
    except Exception:
        pass
    return True

def build_u2_left(sl, box):
    rows = data_qr_crr()
    if not rows: return False
    cd = XyChartData()
    s = cd.add_series("Comunas (33)")
    for _, x, y in rows: s.add_data_point(x, y)
    ch = sl.shapes.add_chart(XL_CHART_TYPE.XY_SCATTER, *box, cd).chart
    style_chart_base(ch, "Especialización (Qr) y reestructuración (CRr)", "Especialización Qr (2024)", "Reestructuración CRr", show_legend=False)
    ser = ch.series[0]
    ser.format.line.fill.background()
    ser.marker.style = XL_MARKER_STYLE.CIRCLE; ser.marker.size = 5
    ser.marker.format.fill.solid(); ser.marker.format.fill.fore_color.rgb = RGBColor(15, 118, 110)
    ser.marker.format.line.fill.background()
    pos_map = {
        norm("San Pedro de la Paz"): XL_LABEL_POSITION.RIGHT,
        norm("Tucapel"):             XL_LABEL_POSITION.RIGHT,
        norm("Florida"):             XL_LABEL_POSITION.RIGHT,
        norm("Tomé"):                XL_LABEL_POSITION.RIGHT,
        norm("Alto Biobío"):         XL_LABEL_POSITION.ABOVE,
        norm("San Rosendo"):         XL_LABEL_POSITION.LEFT,
        norm("Los Ángeles"):         XL_LABEL_POSITION.RIGHT,
        norm("Concepción"):          XL_LABEL_POSITION.RIGHT,
        norm("Coronel"):             XL_LABEL_POSITION.RIGHT,
        norm("Talcahuano"):          XL_LABEL_POSITION.RIGHT,
        norm("Arauco"):              XL_LABEL_POSITION.LEFT,
    }
    label_points_pos(ser, [r[0] for r in rows], pos_map, size_pt=5.8)
    try:
        ch.category_axis.minimum_scale = 0.15; ch.category_axis.maximum_scale = 0.76
    except Exception:
        pass
    return True

def build_u3_pair(sl, box_l, box_r):
    pack = data_base_totales()
    if not pack: return False, False
    conv, lor14, lor24 = pack

    cd1 = XyChartData()
    s1 = cd1.add_series("Comunas (33)")
    for _, xv, yv in conv: s1.add_data_point(xv, yv)
    ols = ols_line([t[1] for t in conv], [t[2] for t in conv])
    if ols:
        pts_l, b_pct, r2 = ols
        b_dec = b_pct / 100.0
        s2 = cd1.add_series(f"OLS: β = {b_dec:.4f}, R² = {r2:.3f}".replace(".", ","))
        for xv, yv in pts_l: s2.add_data_point(xv, yv)
    ch1 = sl.shapes.add_chart(XL_CHART_TYPE.XY_SCATTER, *box_l, cd1).chart
    style_chart_base(ch1, "Convergencia beta en ventas comunales (2014-2024)", "ln(Ventas UF 2014)", "Crec. anual log (%)")
    ser0 = ch1.series[0]
    ser0.format.line.fill.background()
    ser0.marker.style = XL_MARKER_STYLE.CIRCLE; ser0.marker.size = 5
    ser0.marker.format.fill.solid(); ser0.marker.format.fill.fore_color.rgb = RGBColor(37, 99, 235)
    ser0.marker.format.line.fill.background()
    pos_map = {
        norm("San Rosendo"):         XL_LABEL_POSITION.RIGHT,
        norm("Alto Biobío"):         XL_LABEL_POSITION.RIGHT,
        norm("Negrete"):             XL_LABEL_POSITION.ABOVE,
        norm("Los Ángeles"):         XL_LABEL_POSITION.ABOVE,
        norm("Concepción"):          XL_LABEL_POSITION.LEFT,
        norm("Talcahuano"):          XL_LABEL_POSITION.ABOVE,
        norm("Arauco"):              XL_LABEL_POSITION.LEFT,
        norm("San Pedro de la Paz"): XL_LABEL_POSITION.LEFT,
    }
    label_points_pos(ser0, [t[0] for t in conv], pos_map, size_pt=5.8)
    if len(ch1.series) > 1:
        ser1 = ch1.series[1]
        ser1.marker.style = XL_MARKER_STYLE.NONE
        ser1.format.line.color.rgb = RGBColor(220, 38, 38); ser1.format.line.width = Pt(1.5)
        dash_series(ser1, "dash")
    try:
        ch1.category_axis.minimum_scale = 10.0
        ch1.category_axis.maximum_scale = 20.0
        ch1.category_axis.major_unit = 2.0
    except Exception:
        pass

    cd2 = XyChartData()
    se = cd2.add_series("Equidad perfecta"); se.add_data_point(0.0, 0.0); se.add_data_point(1.0, 1.0)
    s14 = cd2.add_series("2014 (Gini 0,798)")
    for xv, yv in lor14: s14.add_data_point(xv, yv)
    s24 = cd2.add_series("2024 (Gini 0,774)")
    for xv, yv in lor24: s24.add_data_point(xv, yv)
    ch2 = sl.shapes.add_chart(XL_CHART_TYPE.XY_SCATTER_LINES_NO_MARKERS, *box_r, cd2).chart
    style_chart_base(ch2, "Curva de Lorenz y desigualdad (2014 y 2024)", "Proporción acum. comunas", "Proporción acum. ventas")
    ch2.series[0].format.line.color.rgb = RGBColor(107, 114, 128); ch2.series[0].format.line.width = Pt(1.0); dash_series(ch2.series[0], "dash")
    ch2.series[1].format.line.color.rgb = RGBColor(37, 99, 235); ch2.series[1].format.line.width = Pt(1.6)
    ch2.series[2].format.line.color.rgb = RGBColor(220, 38, 38); ch2.series[2].format.line.width = Pt(1.8)
    try:
        ch2.category_axis.minimum_scale = 0.0; ch2.category_axis.maximum_scale = 1.0
        ch2.value_axis.minimum_scale = 0.0; ch2.value_axis.maximum_scale = 1.0
    except Exception:
        pass
    return True, True

def build_u4_right(sl, box):
    rows = data_pymemad_centralidad()
    if not rows: return False
    rows_rev = list(reversed(rows))
    cd = CategoryChartData()
    cd.categories = [r[0][:24] for r in rows_rev]
    cd.add_series("Centralidad (%)", [r[1] for r in rows_rev])
    ch = sl.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, *box, cd).chart
    style_chart_base(ch, "Centralidad de actores en la red (Dini, 2010)", "", "Grado relativo (%)", show_legend=False)
    ser = ch.series[0]
    ser.invert_if_negative = False
    ser.format.fill.solid(); ser.format.fill.fore_color.rgb = RGBColor(15, 41, 74)
    add_bar_value_labels(ser, fmt_str='0.0"%"', size_pt=5.8)
    try:
        ch.value_axis.minimum_scale = 0.0; ch.value_axis.maximum_scale = 100.0
    except Exception:
        pass
    return True

def build_u5_left(sl, box):
    rows = data_rondinelli()
    if not rows: return False
    cd = XyChartData()
    s = cd.add_series("Top 10 comunas")
    for _, xv, yv in rows: s.add_data_point(xv, yv)
    ch = sl.shapes.add_chart(XL_CHART_TYPE.XY_SCATTER, *box, cd).chart
    style_chart_base(ch, "Centralidad de Rondinelli (IP4 2024 = 0,445)", "Población 2024 (miles)", "Índice Rondinelli", show_legend=False)
    ser = ch.series[0]
    ser.format.line.fill.background()
    ser.marker.style = XL_MARKER_STYLE.CIRCLE; ser.marker.size = 6
    ser.marker.format.fill.solid(); ser.marker.format.fill.fore_color.rgb = RGBColor(15, 118, 110)
    ser.marker.format.line.fill.background()
    pos_map = {
        norm("Concepción"):          XL_LABEL_POSITION.ABOVE,
        norm("Los Ángeles"):         XL_LABEL_POSITION.BELOW,
        norm("Talcahuano"):          XL_LABEL_POSITION.RIGHT,
        norm("Coronel"):             XL_LABEL_POSITION.LEFT,
        norm("San Pedro de la Paz"): XL_LABEL_POSITION.RIGHT,
        norm("Chiguayante"):         XL_LABEL_POSITION.RIGHT,
        norm("Tomé"):                XL_LABEL_POSITION.ABOVE,
        norm("Hualpén"):             XL_LABEL_POSITION.RIGHT,
        norm("Penco"):               XL_LABEL_POSITION.BELOW,
        norm("Lota"):                XL_LABEL_POSITION.LEFT,
    }
    label_points_pos(ser, [r[0] for r in rows], pos_map, size_pt=5.8)
    try:
        ch.category_axis.minimum_scale = 0.0; ch.category_axis.maximum_scale = 265.0
        ch.value_axis.minimum_scale = 0.0; ch.value_axis.maximum_scale = 205.0
    except Exception:
        pass
    return True

def build_u5_right(sl, box):
    rows = data_aislamiento()
    if not rows: return False
    rows_rev = list(reversed(rows))
    cd = CategoryChartData()
    cd.categories = [r[0] for r in rows_rev]
    cd.add_series("Aislamiento (%)", [r[1] for r in rows_rev])
    ch = sl.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, *box, cd).chart
    style_chart_base(ch, "Conectividad vial: extremos regionales (33 comunas)", "", "Índice de aislamiento (%)", show_legend=False)
    ser = ch.series[0]
    ser.invert_if_negative = False
    for i, (_, val) in enumerate(rows_rev):
        pt = ser.points[i]
        pt.format.fill.solid()
        pt.format.fill.fore_color.rgb = RGBColor(220, 38, 38) if val >= 90.0 else RGBColor(15, 118, 110)
    add_bar_value_labels(ser, fmt_str='0.0"%"', size_pt=5.8)
    try:
        ch.value_axis.minimum_scale = 50.0; ch.value_axis.maximum_scale = 108.0
    except Exception:
        pass
    return True

def build_u6_pair(sl, box_l, box_r):
    pack = data_critic_completo()
    if not pack: return False, False
    (dims, cr, ig, ju), conv = pack

    tildes_dim = {"Economia": "Economía", "Gestion Fiscal": "Gestión Fiscal"}
    cd1 = CategoryChartData()
    cd1.categories = [tildes_dim.get(d, d) for d in dims]
    cd1.add_series("Pesos iguales", ig)
    cd1.add_series("Pesos justificados", ju)
    cd1.add_series("CRITIC", cr)
    ch1 = sl.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, *box_l, cd1).chart
    style_chart_base(ch1, "Ponderación por dimensión (año base 2017)", "", "Ponderación (%)")
    cols = [RGBColor(148, 163, 184), RGBColor(59, 130, 246), RGBColor(15, 41, 74)]
    lbl_cols = [RGBColor(71, 85, 105), RGBColor(29, 78, 216), RGBColor(15, 41, 74)]
    lbl_fmts = ['0"%"', '0"%"', '0.0"%"']
    for idx_s, (ser, col, lcol, lfmt) in enumerate(zip(ch1.series, cols, lbl_cols, lbl_fmts)):
        ser.invert_if_negative = False
        ser.format.fill.solid(); ser.format.fill.fore_color.rgb = col
        add_bar_value_labels(ser, fmt_str=lfmt, size_pt=5.5, color=lcol)
    try:
        ch1.value_axis.minimum_scale = 0.0; ch1.value_axis.maximum_scale = 49.0
    except Exception:
        pass

    cd2 = XyChartData()
    s1 = cd2.add_series("Comunas (33)")
    for _, xv, yv in conv: s1.add_data_point(xv, yv)
    ols = ols_line([t[1] for t in conv], [t[2] for t in conv])
    if ols:
        pts_l, b_pct, r2 = ols
        b_dec = b_pct / 100.0
        s2 = cd2.add_series(f"OLS: β = {b_dec:.4f}, R² = {r2:.3f}".replace(".", ","))
        for xv, yv in pts_l: s2.add_data_point(xv, yv)
    ch2 = sl.shapes.add_chart(XL_CHART_TYPE.XY_SCATTER, *box_r, cd2).chart
    style_chart_base(ch2, "Convergencia beta del índice CRITIC (2017-2024)", "ln(ID CRITIC 2017)", "Crec. anual (%, T = 7)")
    ser0 = ch2.series[0]
    ser0.format.line.fill.background()
    ser0.marker.style = XL_MARKER_STYLE.CIRCLE; ser0.marker.size = 5
    ser0.marker.format.fill.solid(); ser0.marker.format.fill.fore_color.rgb = RGBColor(37, 99, 235)
    ser0.marker.format.line.fill.background()
    pos_map = {
        norm("Tirúa"):       XL_LABEL_POSITION.RIGHT,
        norm("Lebu"):        XL_LABEL_POSITION.RIGHT,
        norm("Alto Biobío"): XL_LABEL_POSITION.RIGHT,
        norm("Nacimiento"):  XL_LABEL_POSITION.ABOVE,
        norm("Los Ángeles"): XL_LABEL_POSITION.ABOVE,
        norm("Concepción"):  XL_LABEL_POSITION.LEFT,
        norm("Mulchén"):     XL_LABEL_POSITION.LEFT,
    }
    label_points_pos(ser0, [t[0] for t in conv], pos_map, size_pt=5.8)
    if len(ch2.series) > 1:
        ser1 = ch2.series[1]
        ser1.marker.style = XL_MARKER_STYLE.NONE
        ser1.format.line.color.rgb = RGBColor(220, 38, 38); ser1.format.line.width = Pt(1.5)
        dash_series(ser1, "dash")
    try:
        ch2.category_axis.minimum_scale = 2.6; ch2.category_axis.maximum_scale = 4.3
    except Exception:
        pass
    return True, True

# =========================================================================
# REDACCIÓN PULIDA Y NATURAL (MANTENIENDO TODOS LOS DATOS EXACTOS)
# =========================================================================
TEXTOS_PULIDOS = {
    3: {
        "TextBox 7": [
            "• Entre 2014 y 2024 las ventas del Biobío pasaron de 786,1 a 910,8 millones de UF (+15,9%; 1,48% promedio anual).",
            "• Concepción concentra el mayor volumen total, mientras Arauco lidera en ventas per cápita (3.053,6 UF/hab.), aunque con variación negativa.",
            "• La descomposición MADE muestra que el dinamismo fuera del Gran Concepción se explica sobre todo por competitividad local (efecto diferencial).",
        ]
    },
    4: {
        "TextBox 7": [
            "• San Rosendo lidera la especialización relativa en 2024 (Qr = 0,705), mientras San Pedro de la Paz exhibe la mayor reestructuración (CRr = 0,757).",
            "• Los cocientes de localización (Qij > 1) concentran servicios e industria en Concepción y Talcahuano, frente a rubros silvoagropecuarios en Biobío y Arauco.",
            "• Este patrón refleja economías de aglomeración en el polo metropolitano y mayores costos de acceso para las comunas periféricas.",
        ]
    },
    5: {
        "TextBox 7": [
            "• La regresión beta confirma una señal de convergencia en ventas comunales (β = -0,0169; R² = 0,468; p = 0,000).",
            "• Entre 2014 y 2024 la dispersión logarítmica σ bajó de 2,193 a 1,864 y el índice de Gini de 0,798 a 0,774 (Theil = 1,224).",
            "• Pese a ese avance, Hannah-Kay (HK = 6,59) muestra que la actividad de las 33 comunas sigue concentrada en el equivalente a 6,6 polos.",
        ]
    },
    6: {
        "TextBox 7": [
            "• La red forestal PymeMad articula 8 actores y 19 vínculos activos, con una densidad de 67,9% que evidencia cooperación horizontal sostenida.",
            "• Su gradiente de concentración moderado (23,8%) refleja liderazgo compartido entre Gremio PymeMad y Remanufactura/CLT (k = 6), evitando depender de un solo actor.",
            "• El gran desafío es el escalamiento funcional hacia remanufactura, madera estructural (CLT) y abastecimiento conjunto de trozas.",
        ]
    },
    7: {
        "TextBox 2": [
            "Sistema urbano muy disperso (IP4 = 0,445) y aislamiento vial promedio de 89,6%"
        ],
        "TextBox 7": [
            "• La región creció de 1.556.805 habitantes en 2017 a 1.613.059 en 2024, conservando una estructura urbana muy dispersa (IP4 = 0,445; valor 0).",
            "• En servicios a la producción (Rondinelli), Concepción y Los Ángeles operan como los dos polos funcionales del Biobío con 176,9 puntos cada uno.",
            "• En conectividad asfaltada directa, Los Ángeles marca el menor aislamiento (68,8%), frente al rezago extremo de Alto Biobío (96,9%).",
        ]
    },
    8: {
        "TextBox 7": [
            "• Con 4 dimensiones y 10 variables oficiales normalizadas base 2017, el método CRITIC asigna el mayor peso objetivo a Salud (40,52%).",
            "• El puntaje regional promedio avanzó de 34,9 a 49,2 puntos; en 2024 encabeza Concepción (70,1) y cierra Tirúa (32,0).",
            "• Las brechas se redujeron en el periodo: el CV cayó de 0,303 a 0,191, σ de 0,318 a 0,198 y la convergencia beta alcanza β = -0,0773 (p = 0,000).",
        ]
    },
    9: {
        "TextBox 5": [
            "• El Biobío funciona bajo una estructura bicéntrica —Gran Concepción y Los Ángeles— que concentra población, ventas y servicios, mientras Arauco y la cordillera arrastran un aislamiento vial promedio de 89,6%.",
            "• Las ventas siguen muy concentradas en pocas comunas (Gini 0,774 y HK 6,6), pero al mirar el desarrollo multidimensional con CRITIC el promedio regional sube de 34,9 a 49,2 puntos.",
            "• La red PymeMad (densidad 67,9% y gradiente 23,8%) demuestra que la cooperación horizontal ayuda a las pymes a ganar escala sin quedar atadas a un único comprador.",
            "• Las seis unidades convergen en una misma alerta: las comunas con menor competitividad local coinciden con menor conectividad vial y menores puntajes en desarrollo territorial.",
        ]
    },
    10: {
        "TextBox 5": [
            "1. Fomento productivo y diversificación: activar programas de proveedores locales en comunas emergentes y rezagadas fuera del Gran Concepción (GORE Biobío vía FNDR, CORFO, SERCOTEC y municipios).",
            "2. Escalamiento forestal-maderero: impulsar centros de remanufactura, certificación estructural (CLT) y compras conjuntas de trozas para aserraderos pymes (PymeMad, INFOR, universidades regionales y CORFO).",
            "3. Conectividad vial y descentralización vía PROT: priorizar pavimentación y enlaces directos en comunas con aislamiento sobre 90% —como Alto Biobío y Arauco— y fortalecer nodos intermedios (MOP, GORE, SUBDERE y MINVU).",
            "4. Inversión social y fiscal guiada por CRITIC: focalizar recursos en Salud y gestión municipal en comunas rezagadas como Tirúa (32,0 pts), midiendo el cierre de brechas en cada ciclo censal (GORE Biobío, SUBDERE, MDSF y MINSAL).",
        ]
    },
}

BOTONES = {
    3: [("Silva Lira", buscar_hoja("reg", ["cuadrantes silva", "silva"], "A1")),
        ("MADE",       buscar_hoja("reg", ["made"], "A1"))],
    4: [("Qr / CRr",     buscar_hoja("reg", ["especializacion", "qr"], "A54")),
        ("Qij 2024",     buscar_hoja("reg", ["localizacion qij", "qij 2024", "qij"], "A28")),
        ("Prod. Básica", buscar_hoja("reg", ["prod. basica", "basica", "exportadora", "xij"], "A4"))],
    5: [("Convergencia", buscar_hoja("reg", ["convergencia", "lorenz"], "A1")),
        ("Lorenz",       buscar_hoja("reg", ["convergencia", "lorenz"], "E14"))],
    6: [("Red PymeMad", buscar_hoja("red", ["matriz sociometrica", "sociometrica", "matriz"], "A1"))],
    7: [("Primacía",    buscar_hoja("reg", ["primacia y ranking", "primacia"], "A1")),
        ("Rondinelli",  buscar_hoja("reg", ["rondinelli"], "A1")),
        ("Aislamiento", buscar_hoja("reg", ["aislamiento"], "A1"))],
    8: [("Pesos CRITIC",   buscar_hoja("crit", ["ranking - convergencia", "ranking"], "A11")),
        ("Ranking CRITIC", buscar_hoja("crit", ["ranking - convergencia", "ranking"], "A21")),
        ("Norm. 2024",     buscar_hoja("crit", ["normalizado 2024"], "A1"))],
}

w_in = prs.slide_width / 914400
h_in = prs.slide_height / 914400
n_nativos = 0

for num_sl in range(3, 11):
    if num_sl > len(prs.slides):
        continue
    sl = prs.slides[num_sl - 1]

    # Aplicar redacción pulida
    if num_sl in TEXTOS_PULIDOS:
        for bname, lineas in TEXTOS_PULIDOS[num_sl].items():
            set_box_lines(sl, bname, lineas)

    if num_sl > 8:
        continue

    orig_pic = get_orig_pic(num_sl)
    if not orig_pic:
        continue

    for sh in list(sl.shapes):
        if sh.name.startswith(("DEF_HOTSPOT_", "DEF_BTN_", "NAT_CROP_")) or sh.has_chart or sh.shape_type == 13:
            sh._element.getparent().remove(sh._element)

    pl, pt, pw, ph = orig_pic.left, orig_pic.top, orig_pic.width, orig_pic.height
    gap_emu = Inches(0.10)
    half_w = (pw - gap_emu) // 2
    box_l = (pl, pt, half_w, ph)
    box_r = (pl + half_w + gap_emu, pt, pw - half_w - gap_emu, ph)

    ok_l = ok_r = False
    if num_sl == 3:
        ok_l = build_u1_left(sl, box_l)
        ok_r = build_u1_right(sl, box_r)
    elif num_sl == 4:
        ok_l = build_u2_left(sl, box_l)
        add_cropped_half(sl, orig_pic, "right", box_r, buscar_hoja("reg", ["localizacion qij", "qij"], "A28"), "U2R")
        ok_r = "CROP"
    elif num_sl == 5:
        ok_l, ok_r = build_u3_pair(sl, box_l, box_r)
    elif num_sl == 6:
        add_cropped_half(sl, orig_pic, "left", box_l, buscar_hoja("red", ["matriz sociometrica", "matriz"], "A1"), "U4L")
        ok_l = "CROP"
        ok_r = build_u4_right(sl, box_r)
    elif num_sl == 7:
        ok_l = build_u5_left(sl, box_l)
        ok_r = build_u5_right(sl, box_r)
    elif num_sl == 8:
        ok_l, ok_r = build_u6_pair(sl, box_l, box_r)

    if ok_l is False:
        add_cropped_half(sl, orig_pic, "left", box_l, BOTONES[num_sl][0][1], f"S{num_sl}L")
    elif ok_l is True:
        n_nativos += 1
    if ok_r is False:
        add_cropped_half(sl, orig_pic, "right", box_r, BOTONES[num_sl][-1][1], f"S{num_sl}R")
    elif ok_r is True:
        n_nativos += 1

    btns_ok = [(t, d) for t, d in BOTONES[num_sl] if d]
    widths = [max(0.62, len(t) * 0.068 + 0.18) for t, _ in btns_ok]
    btn_h, gap_b = 0.165, 0.055
    tot_w = sum(widths) + gap_b * max(0, len(widths) - 1)
    x_cur = w_in - 0.27 - tot_w
    y_pos = h_in - 0.19

    for i, ((texto, dest), bw) in enumerate(zip(btns_ok, widths)):
        sh = sl.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x_cur), Inches(y_pos), Inches(bw), Inches(btn_h))
        sh.name = f"DEF_BTN_S{num_sl}_{i}"
        sh.fill.solid()
        sh.fill.fore_color.rgb = RGBColor(255, 255, 255)
        sh.line.color.rgb = RGBColor(226, 232, 240)
        sh.line.width = Pt(0.5)
        sh.click_action.hyperlink.address = dest
        tf = sh.text_frame
        tf.margin_left = tf.margin_right = Pt(2)
        tf.margin_top = tf.margin_bottom = Pt(0)
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = texto
        r.font.name = "Calibri"
        r.font.size = Pt(7.0)
        r.font.color.rgb = RGBColor(148, 163, 184)
        r.hyperlink.address = dest
        x_cur += bw + gap_b

    st_l = "NATIVO" if ok_l is True else ("CROP-LIMPIO" if ok_l == "CROP" else "FALLBACK")
    st_r = "NATIVO" if ok_r is True else ("CROP-LIMPIO" if ok_r == "CROP" else "FALLBACK")
    print(f"  [Lámina {num_sl}] Izq: {st_l:<11} | Der: {st_r:<11} | Botones: {len(btns_ok)}")

# Guardar local en VM + subir a Dropbox
out_vm = os.path.expanduser(f"~/poster_dgt_2026/{f_ppt.name}")
prs.save(out_vm)
raw_out = open(out_vm, "rb").read()
dbx.files_upload(raw_out, f_ppt.path_display, mode=dropbox.files.WriteMode.overwrite)
print(f"\n[DROPBOX OK] {f_ppt.path_display} ({n_nativos}/10 nativos, {len(raw_out)/1024:.0f} KB)")

# Sincronizar con repo GitHub (detecta ~/poster_dgt_2026/repo o ~/DESARROLLO-Y-GESTION-TERRITORIAL-2026)
for cand in ("~/poster_dgt_2026/repo", "~/DESARROLLO-Y-GESTION-TERRITORIAL-2026"):
    rp = os.path.expanduser(cand)
    if os.path.isdir(os.path.join(rp, ".git")):
        dst_dir = os.path.join(rp, "defensa")
        os.makedirs(dst_dir, exist_ok=True)
        shutil.copy2(os.path.abspath(__file__), os.path.join(dst_dir, "actualizar_ppt_defensa.py"))
        shutil.copy2(out_vm, os.path.join(dst_dir, f_ppt.name))
        print(f"\n[GITHUB] Sincronizando en {rp} ...")
        subprocess.run(["git", "-C", rp, "pull", "--rebase", "origin", "main"], check=False)
        subprocess.run(["git", "-C", rp, "add", "defensa/actualizar_ppt_defensa.py", f"defensa/{f_ppt.name}"], check=True)
        st = subprocess.run(["git", "-C", rp, "diff", "--cached", "--quiet"])
        if st.returncode != 0:
            subprocess.run(["git", "-C", rp, "commit", "-m", "Defensa Biobio: graficos nativos PPT (MADE corregido, etiquetas y redaccion pulida)"], check=True)
            subprocess.run(["git", "-C", rp, "push", "origin", "main"], check=True)
            print("[GITHUB OK] Commit y push listos en DESARROLLO-Y-GESTION-TERRITORIAL-2026!")
        else:
            print("[GITHUB OK] Sin cambios pendientes.")
        break
else:
    print("[GITHUB AVISO] No se encontró carpeta .git del repo territorial; script y PPT quedaron guardados en ~/poster_dgt_2026/ y Dropbox.")
