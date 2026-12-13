# -*- coding: utf-8 -*-
"""
Base reutilizable de documentos Word con formato institucional ULagos.
Se puede copiar junto con plantilla_hoja_carta_institucional_BLANCO.docx
a cualquier repositorio de asignatura.
"""

import io
import os
import re

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


NOMBRE_PLANTILLA = "plantilla_hoja_carta_institucional_BLANCO.docx"


def limpiar_texto(texto) -> str:
    if texto is None:
        return ""
    s = str(texto)
    reemplazos = {
        "«": "\"", "»": "\"", "“": "\"", "”": "\"",
        "‘": ", ’: ", "—": " - ", "–": "-",
        "\u00a0": " ", "\u200b": "",
    }
    for viejo, nuevo in reemplazos.items():
        s = s.replace(viejo, nuevo)
    return re.sub(r" {2,}", " ", s).strip()


def _aplicar_arial(run, size_pt=10.5, bold=False, italic=False, color=(0, 0, 0)):
    run.font.name = "Arial"
    run.font.size = Pt(size_pt)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = RGBColor(*color)
    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    for attr in ("ascii", "hAnsi", "cs"):
        rFonts.set(qn(f"w:{attr}"), "Arial")
    lang = rPr.find(qn("w:lang"))
    if lang is None:
        lang = OxmlElement("w:lang")
        rPr.append(lang)
    lang.set(qn("w:val"), "es-CL")


def _buscar_plantilla(ruta_plantilla=None):
    base_dir = os.path.dirname(os.path.abspath(__file__))
    candidatos = [
        ruta_plantilla,
        os.path.join(base_dir, NOMBRE_PLANTILLA),
        os.path.join(os.getcwd(), NOMBRE_PLANTILLA),
    ]
    for c in candidatos:
        if c and os.path.exists(c):
            return c
    return None


def _preparar_documento(ruta_plantilla=None):
    ruta = _buscar_plantilla(ruta_plantilla)
    if ruta:
        doc = Document(ruta)
        usa_plantilla = True

        for anchor in doc.element.iter(qn("wp:anchor")):
            anchor.set("behindDoc", "1")
            anchor.set("layoutInCell", "1")
            reemplazado = False
            for tag in ("wp:wrapSquare", "wp:wrapTight", "wp:wrapThrough", "wp:wrapTopAndBottom"):
                for w_el in list(anchor.findall(qn(tag))):
                    idx = list(anchor).index(w_el)
                    anchor.remove(w_el)
                    if not reemplazado and anchor.find(qn("wp:wrapNone")) is None:
                        anchor.insert(idx, OxmlElement("wp:wrapNone"))
                        reemplazado = True

        dibujos = []
        for p in list(doc.paragraphs):
            tiene_dib = (
                any(True for _ in p._p.iter(qn("w:drawing")))
                or any(True for _ in p._p.iter(qn("w:pict")))
            )
            if tiene_dib:
                dibujos.append(p)
            else:
                p._element.getparent().remove(p._element)

        if dibujos:
            p0 = dibujos[0]
            p0.paragraph_format.space_before = Pt(0)
            p0.paragraph_format.space_after = Pt(0)
            p0.paragraph_format.line_spacing = 1.0
            for p_extra in dibujos[1:]:
                for r in list(p_extra._p.findall(qn("w:r"))):
                    p0._p.append(r)
                p_extra._element.getparent().remove(p_extra._element)

        sec0 = doc.sections[0]
        sec0.top_margin = Inches(0.85)
        sec0.bottom_margin = Inches(0.85)
        sec0.left_margin = Inches(0.85)
        sec0.right_margin = Inches(0.85)
    else:
        doc = Document()
        usa_plantilla = False
        sec0 = doc.sections[0]
        sec0.page_width = Inches(8.5)
        sec0.page_height = Inches(11.0)
        sec0.top_margin = Inches(0.95)
        sec0.bottom_margin = Inches(0.9)
        sec0.left_margin = Inches(0.9)
        sec0.right_margin = Inches(0.9)
        sec0.different_first_page_header_footer = True

    return doc, usa_plantilla


def crear_documento_ulagos(
    titulo: str,
    asignatura: str,
    docente: str,
    integrantes: list,
    subtitulo: str = "",
    carrera: str = "Ingeniería Comercial - Campus Osorno",
    departamento: str = "Departamento de Ciencias Administrativas y Económicas",
    ciudad_fecha: str = "Osorno, diciembre de 2026",
    ruta_plantilla=None,
):
    """Crea un documento Word con portada institucional ULagos y sección de cuerpo lista."""
    doc, usa_plantilla = _preparar_documento(ruta_plantilla)

    ind_izq = Inches(2.15) if usa_plantilla else Inches(0.5)
    ind_der = Inches(0.20) if usa_plantilla else Inches(0.5)

    def _p_portada(txt, size=10.5, bold=False, italic=False, before=0, after=4):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.left_indent = ind_izq
        p.paragraph_format.right_indent = ind_der
        p.paragraph_format.space_before = Pt(before)
        p.paragraph_format.space_after = Pt(after)
        _aplicar_arial(p.add_run(limpiar_texto(txt)), size_pt=size, bold=bold, italic=italic)
        return p

    _p_portada("", size=10, before=130 if usa_plantilla else 24, after=0)
    _p_portada(departamento.upper(), size=10.5, bold=True, after=2)
    _p_portada(carrera.upper(), size=10.0, bold=True, after=18)
    _p_portada(titulo, size=13.5, bold=True, after=8)
    if subtitulo:
        _p_portada(subtitulo, size=10.0, italic=True, after=18)

    _p_portada("ASIGNATURA:", size=9.5, bold=True, before=10, after=1)
    _p_portada(asignatura, size=10.0, after=10)

    _p_portada("DOCENTE:", size=9.5, bold=True, after=1)
    _p_portada(docente, size=10.0, after=10)

    _p_portada("INTEGRANTES:", size=9.5, bold=True, after=3)
    for persona in integrantes:
        if str(persona).strip():
            _p_portada(f"- {str(persona).strip()}", size=9.5, bold=True, after=2)

    _p_portada("CIUDAD Y FECHA:", size=9.5, bold=True, before=10, after=1)
    _p_portada(ciudad_fecha, size=10.0, after=4)

    sec_cuerpo = doc.add_section(WD_SECTION.NEW_PAGE)
    sec_cuerpo.different_first_page_header_footer = False
    sec_cuerpo.header.is_linked_to_previous = True
    sec_cuerpo.footer.is_linked_to_previous = True
    sec_cuerpo.top_margin = Inches(1.18)
    sec_cuerpo.bottom_margin = Inches(0.85)
    sec_cuerpo.left_margin = Inches(0.9)
    sec_cuerpo.right_margin = Inches(0.9)

    return doc, usa_plantilla


def agregar_titulo(doc, texto: str, nivel: int = 1):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(11 if nivel == 1 else 8)
    p.paragraph_format.space_after = Pt(5 if nivel == 1 else 4)
    p.paragraph_format.keep_with_next = True
    pPr = p._p.get_or_add_pPr()
    ol = OxmlElement("w:outlineLvl")
    ol.set(qn("w:val"), str(max(0, nivel - 1)))
    pPr.append(ol)
    _aplicar_arial(p.add_run(limpiar_texto(texto)), size_pt=12.0 if nivel == 1 else 10.5, bold=True)
    return p


def agregar_parrafo(doc, texto: str, negrita_inicio: str = None):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(5.5)
    p.paragraph_format.line_spacing = 1.15
    if negrita_inicio:
        _aplicar_arial(p.add_run(limpiar_texto(negrita_inicio) + " "), size_pt=10.5, bold=True)
    _aplicar_arial(p.add_run(limpiar_texto(texto)), size_pt=10.5, bold=False)
    return p


def agregar_vinetas(doc, items: list):
    for item in items:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.left_indent = Inches(0.28)
        p.paragraph_format.first_line_indent = Inches(-0.14)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.15
        _aplicar_arial(p.add_run(f"- {limpiar_texto(item)}"), size_pt=10.0)


def agregar_imagen(doc, ruta_img: str, ancho_pulgadas: float = 6.2, pie: str = None):
    if not ruta_img or not os.path.exists(ruta_img):
        return
    p_im = doc.add_paragraph()
    p_im.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_im.paragraph_format.space_before = Pt(4)
    p_im.paragraph_format.space_after = Pt(2)
    p_im.add_run().add_picture(ruta_img, width=Inches(ancho_pulgadas))
    if pie:
        p_pie = doc.add_paragraph()
        p_pie.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_pie.paragraph_format.space_before = Pt(0)
        p_pie.paragraph_format.space_after = Pt(6)
        _aplicar_arial(p_pie.add_run(limpiar_texto(pie)), size_pt=8.5, italic=True)


def _sombrear(celda, color_hex: str):
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color_hex)
    celda._tc.get_or_add_tcPr().append(shd)


def _bordes(celda, encabezado: bool = False):
    tcPr = celda._tc.get_or_add_tcPr()
    tcB = tcPr.first_child_found_in("w:tcBorders")
    if tcB is None:
        tcB = OxmlElement("w:tcBorders")
        tcPr.append(tcB)
    for lado in ("top", "bottom", "left", "right"):
        el = OxmlElement(f"w:{lado}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "6" if encabezado and lado in ("top", "bottom") else "4")
        el.set(qn("w:color"), "000000" if encabezado else "64748B")
        tcB.append(el)


def agregar_tabla(doc, encabezados: list, filas: list, col_izq=(0,), fuente_pt: float = 8.5):
    tabla = doc.add_table(rows=len(filas) + 1, cols=len(encabezados))
    tabla.alignment = WD_TABLE_ALIGNMENT.CENTER
    trPr = tabla.rows[0]._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))
    trPr.append(OxmlElement("w:cantSplit"))

    for c_i, h in enumerate(encabezados):
        cel = tabla.rows[0].cells[c_i]
        _sombrear(cel, "D9E2F3")
        _bordes(cel, encabezado=True)
        cel.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = cel.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT if c_i in col_izq else WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(2.5)
        p.paragraph_format.space_after = Pt(2.5)
        _aplicar_arial(p.add_run(limpiar_texto(h)), size_pt=fuente_pt, bold=True)

    for r_i, fila in enumerate(filas):
        row = tabla.rows[r_i + 1]
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        for c_i, val in enumerate(fila):
            cel = row.cells[c_i]
            _sombrear(cel, "FFFFFF")
            _bordes(cel, encabezado=False)
            cel.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = cel.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if c_i in col_izq else WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
            _aplicar_arial(p.add_run(limpiar_texto(val)), size_pt=fuente_pt, bold=(c_i == 0))

    p_sp = doc.add_paragraph()
    p_sp.paragraph_format.space_before = Pt(2)
    p_sp.paragraph_format.space_after = Pt(4)
    return tabla


def agregar_bibliografia_apa(doc, referencias: list):
    """Recibe una lista de tuplas (autor_anio, titulo_cursiva, cierre) en formato APA 7."""
    agregar_titulo(doc, "Referencias", nivel=1)
    for autor, cursiva, cierre in referencias:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.left_indent = Inches(0.5)
        p.paragraph_format.first_line_indent = Inches(-0.5)
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(5)
        p.paragraph_format.line_spacing = 1.15
        _aplicar_arial(p.add_run(limpiar_texto(autor)), size_pt=10.5)
        _aplicar_arial(p.add_run(limpiar_texto(cursiva)), size_pt=10.5, italic=True)
        _aplicar_arial(p.add_run(limpiar_texto(cierre)), size_pt=10.5)


def exportar_docx_bytes(doc, autor: str = "", titulo: str = "") -> bytes:
    cp = doc.core_properties
    cp.author = autor
    cp.last_modified_by = autor
    cp.title = titulo
    cp.comments = ""
    cp.keywords = ""
    cp.category = ""
    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf.getvalue()
