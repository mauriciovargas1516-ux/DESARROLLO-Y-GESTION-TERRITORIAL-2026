# -*- coding: utf-8 -*-
"""
Vista de apoyo para el poster, exposicion de 8 minutos, defensa oral (65%)
e informe en formato ULagos de la Region del Biobio (2014-2024).
"""

import os
import random
import streamlit as st
import streamlit.components.v1 as components


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CARPETA_POSTER = os.path.join(BASE_DIR, "poster_ra2")
CARPETA_GRAFICOS = os.path.join(CARPETA_POSTER, "graficos")
RUTA_APUNTE = os.path.join(CARPETA_POSTER, "Apunte Defensa Oral - Biobio.txt")


GUION_EXPOSICION = [
    ("1. Portada", "15 seg", "Presentar el territorio (Region del Biobio, 33 comunas) y el proposito del estudio."),
    ("2. Introduccion y metodos", "45 seg", "Resumir las 4 fuentes oficiales (SII, INE, SINIM-SUBDERE, MDSF) y las tecnicas aplicadas."),
    ("3. Unidad 1: Crecimiento", "50 seg", "Expansion de 15,9% en ventas (786,1 a 910,8 MM UF), 3 dinamicas, 27 emergentes y rol del efecto diferencial."),
    ("4. Unidad 2: Espacio y economia", "50 seg", "Especializacion (San Rosendo Qr 0,705), cambio estructural (San Pedro CRr 0,757) y Qij > 1."),
    ("5. Unidad 3: Disparidades", "55 seg", "Concentracion alta (Gini 0,774; HK 6,59 polos) junto con senal de convergencia beta (-0,0169, p=0,000)."),
    ("6. Unidad 4: Redes y SPL", "55 seg", "Red forestal PymeMad: densidad 67,9%, liderazgo compartido (GC 23,8%) y desafio de escalamiento funcional (CLT)."),
    ("7. Unidad 5: Ordenamiento", "55 seg", "Estructura urbana muy dispersa (IP4 0,445), bicentralidad Concepcion-Los Angeles (176,9 pts) y aislamiento vial 89,6%."),
    ("8. Unidad 6: Indice CRITIC", "60 seg", "4 dimensiones, 10 variables reales, Salud 40,52%, promedio sube de 34,9 a 49,2 y convergencia beta (-0,0773)."),
    ("9. Conclusiones", "40 seg", "Integrar bicentralidad urbana, brechas de conectividad en Arauco/cordillera y mejora multidimensional."),
    ("10. Recomendaciones", "40 seg", "Cuatro propuestas concretas vinculadas a actores territoriales (GORE, CORFO, PymeMad, MOP, SUBDERE)."),
]


def _leer_apunte_defensa():
    unidades = []
    preguntas = []
    if not os.path.exists(RUTA_APUNTE):
        return unidades, preguntas

    lineas = open(RUTA_APUNTE, "r", encoding="utf-8").read().splitlines()
    seccion = None
    unidad_actual = None
    preg_actual = None

    for raw in lineas:
        s = raw.strip()
        if not s:
            continue
        if s.startswith("1. RESUMEN DE RESULTADOS"):
            seccion = "u"
            continue
        if s.startswith("2. PREGUNTAS FRECUENTES"):
            seccion = "q"
            continue

        if seccion == "u":
            if s.startswith("Unidad "):
                unidad_actual = {"titulo": s, "puntos": []}
                unidades.append(unidad_actual)
            elif s.startswith("-") and unidad_actual is not None:
                unidad_actual["puntos"].append(s.lstrip("- ").strip())
        elif seccion == "q":
            if len(s) > 2 and s[0].isdigit() and s[1] == ")":
                preg_actual = {"pregunta": s, "respuesta": ""}
                preguntas.append(preg_actual)
            elif preg_actual is not None:
                prev = preg_actual["respuesta"]
                preg_actual["respuesta"] = f"{prev} {s}".strip()

    return unidades, preguntas


def _generar_informe_word_biobio(unidades):
    import formato_ulagos as fu

    doc, usa_tpl = fu.crear_documento_ulagos(
        titulo="Diagnóstico económico y territorial de la Región del Biobío (2014-2024)",
        subtitulo="Síntesis integrada de las seis unidades del semestre y propuestas de desarrollo territorial",
        asignatura="Desarrollo y Gestión Territorial",
        docente="Claudio Mancilla",
        integrantes=["Oliver Muñoz", "Mauricio Vargas"],
        ciudad_fecha="Osorno, diciembre de 2026",
    )

    fu.agregar_titulo(doc, "1. Introducción, materiales y métodos", nivel=1)
    fu.agregar_parrafo(
        doc,
        "Este informe sintetiza el diagnóstico económico y territorial de las 33 comunas de la Región del Biobío "
        "(provincias de Concepción, Biobío y Arauco), integrando información oficial del Servicio de Impuestos Internos "
        "(2014-2024), censos de población 2017 y 2024 del INE, registros municipales SINIM-SUBDERE y estimaciones de "
        "pobreza multidimensional del MDSF."
    )

    fu.agregar_titulo(doc, "2. Principales resultados por unidad", nivel=1)
    graficos = [
        "grafico_1_crecimiento.png",
        "grafico_2_espacio.png",
        "grafico_3_convergencia.png",
        "grafico_4_redes_spl.png",
        "grafico_5_ordenamiento.png",
        "grafico_6_desarrollo_critic.png",
    ]
    for idx, u in enumerate(unidades):
        fu.agregar_titulo(doc, u["titulo"], nivel=2)
        fu.agregar_vinetas(doc, u["puntos"])
        if idx < len(graficos):
            ruta_g = os.path.join(CARPETA_GRAFICOS, graficos[idx])
            if os.path.exists(ruta_g):
                fu.agregar_imagen(doc, ruta_g, ancho_pulgadas=6.1, pie=f"Figura {idx + 1}. {u['titulo']}.")

    fu.agregar_titulo(doc, "3. Conclusiones y recomendaciones", nivel=1)
    fu.agregar_vinetas(
        doc,
        [
            "La Región del Biobío opera con una estructura bicéntrica encabezada por el Gran Concepción y Los Ángeles, "
            "mientras que comunas de Arauco y la cordillera registran mayores niveles de aislamiento vial.",
            "Aunque la actividad económica mantiene alta concentración (Gini de 0,774 y HK de 6,59), el índice "
            "multidimensional CRITIC muestra mejora general del promedio regional (34,9 a 49,2 puntos) y convergencia beta.",
            "Se recomienda focalizar instrumentos FNDR y CORFO en comunas emergentes y rezagadas, impulsar escalamiento "
            "funcional forestal (remanufactura y CLT) junto a PymeMad y priorizar conectividad vial pavimentada mediante el PROT.",
        ],
    )

    fu.agregar_bibliografia_apa(
        doc,
        [
            ("Dini, M. (2010). ", "Competitividad, redes de empresas y cooperación empresarial", ". CEPAL, Serie Gestión Pública N° 72."),
            ("Figueroa, L., & Herrero, V. (2003). ", "Convergencia económica en las comunas de Chile", ". Investigaciones Regionales, (3), 41-63."),
            ("Instituto Nacional de Estadísticas [INE]. (2025). ", "Resultados comunales Censos de Población y Vivienda 2017 y 2024", ". Gobierno de Chile."),
            ("Lira, L., & Quiroga, B. (2009). ", "Técnicas de análisis regional", ". ILPES-CEPAL, Serie Manuales N° 59."),
            ("Servicio de Impuestos Internos [SII]. (2025). ", "Estadísticas de empresas por rubro económico y comuna 2014-2024", ". Gobierno de Chile."),
            ("Silva Lira, I. (2005). ", "Desarrollo económico local y competitividad territorial en América Latina", ". Revista de la CEPAL, (85), 81-100."),
        ],
    )

    data_bytes = fu.exportar_docx_bytes(
        doc,
        autor="Oliver Muñoz y Mauricio Vargas",
        titulo="Diagnóstico económico y territorial de la Región del Biobío (2014-2024)",
    )
    return data_bytes, usa_tpl


def renderizar_vista_poster_defensa():
    st.markdown(
        "<div class='sec-header'>PÓSTER, EXPOSICIÓN (8 MIN) Y DEFENSA ORAL — REGIÓN DEL BIOBÍO</div>",
        unsafe_allow_html=True,
    )
    st.caption(
        "Ponderación evaluación de producto: Póster 15% | Exposición 8 min 20% | Preguntas y defensa oral 65%."
    )

    unidades, preguntas = _leer_apunte_defensa()

    t1, t2, t3, t4 = st.tabs([
        "1. Póster y archivos",
        "2. Ensayo de 8 minutos",
        "3. Defensa oral (65%)",
        "4. Informe en formato ULagos",
    ])

    with t1:
        c_chk, c_dl = st.columns([1.2, 1.0])
        with c_chk:
            st.markdown("**Recordatorios clave de la pauta**")
            st.checkbox("Entrega digital en UlagosVirtual (lunes 14 hasta las 9:59 hrs)", value=True, key="chk_ent_dig")
            st.checkbox("Revisar punto 14: subir boceto original si corresponde", value=False, key="chk_ent_boc")
            st.checkbox("Imprimir en 77 x 110 cm y colgar en Pabellón F al día siguiente (obligatorio)", value=False, key="chk_ent_pap")
        with c_dl:
            st.markdown("**Archivos disponibles en el repositorio**")
            archivos_desc = [
                ("Poster Biobio - Munoz y Vargas.pdf", "application/pdf"),
                ("Poster Biobio - Munoz y Vargas.pptx", "application/vnd.openxmlformats-officedocument.presentationml.presentation"),
                ("Presentacion Biobio - Munoz y Vargas.pptx", "application/vnd.openxmlformats-officedocument.presentationml.presentation"),
                ("Apunte Defensa Oral - Biobio.txt", "text/plain"),
            ]
            encontrados = 0
            for nombre, mime in archivos_desc:
                ruta = os.path.join(CARPETA_POSTER, nombre)
                if os.path.exists(ruta):
                    encontrados += 1
                    st.download_button(
                        label=f"Descargar {nombre}",
                        data=open(ruta, "rb").read(),
                        file_name=nombre,
                        mime=mime,
                        use_container_width=True,
                        key=f"dl_p_{nombre}",
                    )
            if encontrados == 0:
                st.info("Coloca los archivos generados dentro de `poster_ra2/` para descargarlos desde aquí.")

        if os.path.isdir(CARPETA_GRAFICOS):
            imgs = sorted(f for f in os.listdir(CARPETA_GRAFICOS) if f.lower().endswith(".png"))
            if imgs:
                st.markdown("---")
                st.markdown("**Gráficos de las 6 unidades (300 dpi)**")
                for i in range(0, len(imgs), 2):
                    cols = st.columns(2)
                    for j in range(2):
                        if i + j < len(imgs):
                            fname = imgs[i + j]
                            cols[j].image(os.path.join(CARPETA_GRAFICOS, fname), caption=fname.replace("_", " ").replace(".png", ""), use_container_width=True)

    with t2:
        st.markdown("**Cronómetro de ensayo (máximo 8:00 con alarma)**")
        components.html(
            """
            <div style="font-family:Arial,sans-serif;background:#FFFFFF;border:1px solid #CBD5E1;border-radius:8px;padding:12px 16px;display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:12px;">
              <div>
                <div style="font-size:11px;font-weight:700;color:#475569;text-transform:uppercase;">Tiempo restante de exposición</div>
                <div id="tmr" style="font-size:32px;font-weight:800;color:#0F172A;font-family:Consolas,monospace;">08:00</div>
              </div>
              <div style="display:flex;gap:8px;">
                <button onclick="iniciar()" style="background:#1D4ED8;color:#fff;border:none;padding:8px 14px;border-radius:6px;font-weight:700;cursor:pointer;">Iniciar</button>
                <button onclick="pausar()" style="background:#475569;color:#fff;border:none;padding:8px 14px;border-radius:6px;font-weight:700;cursor:pointer;">Pausar</button>
                <button onclick="reiniciar()" style="background:#E2E8F0;color:#0F172A;border:1px solid #CBD5E1;padding:8px 14px;border-radius:6px;font-weight:700;cursor:pointer;">Reiniciar</button>
              </div>
            </div>
            <script>
              let seg = 480, iv = null;
              function beep() {
                try {
                  const ctx = new (window.AudioContext || window.webkitAudioContext)();
                  const o = ctx.createOscillator();
                  o.type = "sine"; o.frequency.value = 880;
                  o.connect(ctx.destination); o.start();
                  setTimeout(() => { o.stop(); ctx.close(); }, 350);
                } catch(e) {}
              }
              function pintar() {
                const m = String(Math.floor(seg / 60)).padStart(2, "0");
                const s = String(seg % 60).padStart(2, "0");
                const el = document.getElementById("tmr");
                el.textContent = m + ":" + s;
                el.style.color = seg <= 60 ? "#DC2626" : (seg <= 120 ? "#D97706" : "#0F172A");
              }
              function iniciar() {
                if (iv) return;
                iv = setInterval(() => {
                  if (seg > 0) { seg--; pintar(); if (seg === 0) { beep(); pausar(); } }
                }, 1000);
              }
              function pausar() { if (iv) { clearInterval(iv); iv = null; } }
              function reiniciar() { pausar(); seg = 480; pintar(); }
              pintar();
            </script>
            """,
            height=96,
        )

        st.markdown("**Distribución de tiempos (7 min 45 seg totales, 15 seg de margen)**")
        st.dataframe(
            [{"Lámina": lam, "Tiempo sugerido": t, "Qué decir": msg} for lam, t, msg in GUION_EXPOSICION],
            use_container_width=True,
            hide_index=True,
        )

    with t3:
        st.markdown("**Práctica de preguntas orales (65% — sorteo al azar)**")
        if preguntas:
            if "idx_preg_oral" not in st.session_state:
                st.session_state.idx_preg_oral = 0

            c_b1, c_b2 = st.columns([1.0, 2.2])
            if c_b1.button("Sortear pregunta al azar", use_container_width=True):
                st.session_state.idx_preg_oral = random.randrange(len(preguntas))

            idx_sel = c_b2.selectbox(
                "O elige una pregunta específica:",
                options=list(range(len(preguntas))),
                index=st.session_state.idx_preg_oral,
                format_func=lambda i: preguntas[i]["pregunta"],
                key="sel_preg_oral",
            )
            st.session_state.idx_preg_oral = idx_sel

            st.info(preguntas[idx_sel]["pregunta"])
            with st.expander("Ver respuesta sugerida (intenta responder primero en voz alta)"):
                st.write(preguntas[idx_sel]["respuesta"])

            st.markdown("---")
            st.markdown("**Resumen rápido de cifras clave por unidad**")
            for u in unidades:
                with st.expander(u["titulo"]):
                    for pt in u["puntos"]:
                        st.markdown(f"- {pt}")
        else:
            st.warning("No se encontró `poster_ra2/Apunte Defensa Oral - Biobio.txt`.")

    with t4:
        st.markdown("**Generar informe escrito en formato institucional ULagos (.docx)**")
        st.write(
            "Usa la misma plantilla institucional de la Universidad de Los Lagos y el módulo reutilizable "
            "`formato_ulagos.py` para compilar el diagnóstico del Biobío con portada limpia, gráficos y referencias APA 7."
        )
        if st.button("Preparar Informe Biobio - Munoz y Vargas.docx", use_container_width=True):
            try:
                docx_bytes, usa_tpl = _generar_informe_word_biobio(unidades)
                st.session_state["informe_biobio_docx"] = docx_bytes
                st.session_state["informe_biobio_tpl"] = usa_tpl
            except Exception as exc:
                st.error(f"No se pudo generar el documento Word: {exc}")

        if "informe_biobio_docx" in st.session_state:
            msg_tpl = (
                "Documento generado sobre la plantilla institucional oficial ULagos."
                if st.session_state.get("informe_biobio_tpl")
                else "Documento generado en formato Carta Arial (coloca la plantilla .docx en la raíz para portada oficial)."
            )
            st.success(msg_tpl)
            st.download_button(
                label="Descargar Informe Biobio - Munoz y Vargas.docx",
                data=st.session_state["informe_biobio_docx"],
                file_name="Informe Biobio - Munoz y Vargas.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                use_container_width=True,
                key="dl_informe_biobio_ulagos",
            )
