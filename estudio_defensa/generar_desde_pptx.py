#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
generar_desde_pptx.py — GENERADOR UNIVERSAL DE ENTRENADOR VISUAL PARA CUALQUIER REPO
Uso: python3 estudio_defensa/generar_desde_pptx.py [ruta_opcional.pptx]
"""

import glob
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import motor_entrenador_visual as mev


def detectar_pptx():
    if len(sys.argv) > 1 and os.path.exists(sys.argv[1]):
        return sys.argv[1]
    for pat in ("*.pptx", "*/*.pptx", "*/*/*.pptx"):
        cands = [
            p for p in sorted(glob.glob(os.path.join(BASE_DIR, pat)))
            if "plantilla" not in os.path.basename(p).lower() and "blanco" not in os.path.basename(p).lower()
        ]
        if cands:
            return cands[0]
    return None


def main():
    repo_name = os.path.basename(BASE_DIR)
    pptx_p = detectar_pptx()
    slides = []

    if pptx_p:
        from pptx import Presentation
        prs = Presentation(pptx_p)
        imgs = mev.extraer_imagenes_pptx(pptx_p)
        n_sl = max(1, len(prs.slides))
        sec_c = max(25, round(480 / n_sl))
        for idx, sl in enumerate(prs.slides, 1):
            txts = [sh.text_frame.text.strip() for sh in sl.shapes if sh.has_text_frame and sh.text_frame.text.strip()]
            tit = txts[0].splitlines()[0][:95] if txts else f"Lámina {idx}"
            cuerpo = [t.replace("\n", " ") for t in txts[1:4]] or ["Explicar la idea central y la cifra clave de esta lámina."]
            nota = ""
            try:
                nota = sl.notes_slide.notes_text_frame.text.strip()
            except Exception:
                pass
            slides.append({
                "n": idx, "sec": sec_c, "img": imgs.get(idx, ""),
                "etq": f"Lámina {idx}", "tit": tit,
                "senala": nota or "Señala el título y el dato más relevante del gráfico o tabla en pantalla.",
                "mini_html": f"<div class='mini-grid g1'><div class='mbox accent'><b>{tit}</b></div></div>" if not imgs.get(idx) else "",
                "hablado": cuerpo,
                "puente": f"Con esto pasamos a la lámina {idx+1}." if idx < n_sl else "Cierre de la presentación y ronda de preguntas.",
            })
        dur = sum(s["sec"] for s in slides)
    else:
        pngs = sorted(glob.glob(os.path.join(BASE_DIR, "**", "*.png"), recursive=True))[:12]
        for idx, fp in enumerate(pngs, 1):
            nom = os.path.splitext(os.path.basename(fp))[0].replace("_", " ").title()
            slides.append({
                "n": idx, "sec": 45, "img": mev.imagen_a_b64(fp),
                "etq": f"Gráfico {idx}", "tit": nom,
                "senala": f"Explica los ejes, tendencia y valor extremo de {nom}.",
                "hablado": [f"En esta vista presentamos <b>{nom}</b>, destacando su comportamiento principal y su implicancia práctica."],
                "puente": "Pasemos al siguiente resultado.",
            })
        if not slides:
            slides = [{
                "n": 1, "sec": 60, "img": "",
                "etq": "Plantilla Lista", "tit": f"Entrenador Visual listo para {repo_name}",
                "mini_html": f"<div class='mini-grid g1'><div class='mbox accent'><b>{repo_name}</b><br>Guarda tu .pptx en el repo y corre <code>python3 estudio_defensa/generar_desde_pptx.py</code>.</div></div>",
                "senala": "Estructura visual instalada y lista para incrustar tus láminas automáticamente.",
                "hablado": ["Apenas guardes tu PowerPoint en este repositorio y ejecutes el generador, el sistema incrustará tus gráficos reales en este entrenador 1-a-1."],
                "puente": "Listo para tu próxima defensa."
            }]
        dur = max(480, sum(s["sec"] for s in slides))

    out_html = os.path.join(HERE, f"Entrenador_Visual_{repo_name}.html")
    mev.compilar_html_entrenador(
        ruta_salida=out_html,
        titulo=f"{repo_name} — Entrenador Visual de Defensa",
        subtitulo="Mauricio Vargas | Universidad de Los Lagos | Modo 1-a-1 (← →) + Modo Ciego + Cronómetro",
        duracion_seg=dur,
        expositores=["Mauricio Vargas", "Equipo Formulador"],
        slides_data=slides,
        qa_data=[{"cat": "Defensa", "q": "1. ¿Cuál es el hallazgo principal y su impacto práctico?", "a": "Resumir el objetivo del trabajo, la cifra central obtenida y la recomendación concreta."}],
        flashcards_data=[[f"Repo {repo_name}", f"{len(slides)} láminas cargadas desde {os.path.basename(pptx_p) if pptx_p else 'plantilla base'}."]],
        resumen_cards=[{"titulo": f"Resumen {repo_name}", "filas": [("Láminas", str(len(slides))), ("Fuente", os.path.basename(pptx_p) if pptx_p else "Base")]}],
        storage_key=f"vis_{repo_name.lower()}_v1",
    )
    mev.subir_a_dropbox(out_html, f"/ESTUDIO_DEFENSA_{repo_name}/Entrenador_Visual_{repo_name}.html")


if __name__ == "__main__":
    main()
