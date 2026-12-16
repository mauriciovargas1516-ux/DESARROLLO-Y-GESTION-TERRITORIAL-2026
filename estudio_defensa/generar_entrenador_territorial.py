#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import motor_entrenador_visual as mev


def cargar_graficos_biobio():
    gdir = os.path.join(BASE_DIR, "poster_ra2", "graficos")
    mapa_arch = {
        3: "grafico_1_crecimiento.png",
        4: "grafico_2_espacio.png",
        5: "grafico_3_convergencia.png",
        6: "grafico_4_redes_spl.png",
        7: "grafico_5_ordenamiento.png",
        8: "grafico_6_desarrollo_critic.png",
    }
    imgs = {}
    for idx, fn in mapa_arch.items():
        fp = os.path.join(gdir, fn)
        if os.path.exists(fp):
            imgs[idx] = mev.imagen_a_b64(fp)
    if len(imgs) < 6:
        ppt_p = os.path.join(BASE_DIR, "poster_ra2", "Exposicion_RA2_Biobio_8min.pptx")
        for k, v in mev.extraer_imagenes_pptx(ppt_p).items():
            imgs.setdefault(k, v)
    return imgs


def main():
    imgs = cargar_graficos_biobio()
    print(f"  [OK] Graficos Biobio incrustados: {len(imgs)}")

    slides = [
      {"n":1,"who":"Oliver / Mauricio","sec":20,"img":"","etq":"Lámina 1 · Portada","tit":"Región del Biobío (2014–2024): Diagnóstico Territorial Integrado",
       "mini_html":"<div class='mini-grid g1'><div class='mbox accent'><b>Desarrollo y Gestión Territorial — ULagos</b><br>Región del Biobío · 33 comunas · 6 Unidades Empíricas (2014–2024)<br>Oliver Muñoz y Mauricio Vargas | Prof. Claudio Mancilla</div></div>",
       "senala":"Mira a la comisión y presenta el territorio (33 comunas del Biobío), el período (2014–2024) y el enfoque cuantitativo.",
       "hablado":["Buenos días profesor y comisión. Presentamos nuestro diagnóstico territorial integrado de la <b>Región del Biobío entre 2014 y 2024</b>, cubriendo sus <b>33 comunas</b>.","Recorreremos seis dimensiones: crecimiento económico, estructura espacial, disparidades y convergencia, redes PymeMad, ordenamiento urbano-vial e índice CRITIC."],
       "puente":"Partamos brevemente con las fuentes y métodos usados."},
      {"n":2,"who":"Oliver / Mauricio","sec":45,"img":"","etq":"Lámina 2 · Fuentes y Métodos","tit":"Cuatro fuentes oficiales y seis técnicas cuantitativas",
       "mini_html":"<div class='mini-grid g2'><div class='mbox'><b>Fuentes Oficiales</b><br>SII (ventas 2014–2024 en UF) · INE · SINIM-SUBDERE · MDSF.</div><div class='mbox accent'><b>Técnicas Aplicadas</b><br>MADE · Qij / Qr / CRr · Gini, Theil, HK y β-convergencia · ARS PymeMad · Rondinelli / IP4 · CRITIC.</div></div>",
       "senala":"Señala las dos cajas: fuentes oficiales a la izquierda y técnicas de las 6 unidades a la derecha.",
       "hablado":["Trabajamos con datos oficiales de <b>SII, INE, SINIM-SUBDERE y MDSF</b>.","Aplicamos seis bloques cuantitativos: <b>MADE</b>, especialización <b>Qr/CRr</b>, disparidades y <b>convergencia beta</b>, análisis de redes en <b>PymeMad</b>, ordenamiento con <b>Rondinelli</b> y ponderación objetiva <b>CRITIC</b>."],
       "puente":"Veamos los resultados de crecimiento en la Unidad 1."},
      {"n":3,"who":"Oliver / Mauricio","sec":50,"img":imgs.get(3,""),"etq":"Lámina 3 · Unidad 1","tit":"Crecimiento económico: +15,9% regional (786,1 a 910,8 MM UF)",
       "senala":"Apunta al crecimiento regional (+15,9%, 1,48% anual), volumen líder de Concepción, per cápita líder de Arauco (3.053,6 UF/hab) y peso del Efecto Diferencial en MADE.",
       "hablado":["Entre 2014 y 2024 las ventas regionales subieron <b>15,9%</b>, de <b>786,1 a 910,8 millones de UF</b> (1,48% anual), con <b>3 comunas dinámicas y 27 emergentes</b>.","<b>Concepción</b> lidera en volumen y <b>Arauco</b> en ventas per cápita con <b>3.053,6 UF/hab</b>. En <b>MADE</b>, el dinamismo fuera del Gran Concepción depende fuertemente del <b>efecto diferencial</b>."],
       "puente":"Ahora veamos cómo se distribuye esta actividad en el espacio."},
      {"n":4,"who":"Oliver / Mauricio","sec":50,"img":imgs.get(4,""),"etq":"Lámina 4 · Unidad 2","tit":"Espacio y economía: especialización (Qr 0,705) y aglomeración",
       "senala":"Señala San Rosendo (Qr = 0,705), San Pedro de la Paz (CRr = 0,757) y el contraste Qij > 1 entre servicios/industria en Concepción-Talcahuano vs. silvoagropecuario en Biobío y Arauco.",
       "hablado":["En 2024 <b>San Rosendo</b> muestra la mayor especialización (<b>Qr = 0,705</b>) y <b>San Pedro de la Paz</b> el mayor cambio estructural (<b>CRr = 0,757</b>).","Los <b>Qij > 1</b> confirman concentración de servicios e industria en Concepción y Talcahuano frente a rubros silvoagropecuarios en Biobío y Arauco, reflejando fuertes economías de aglomeración."],
       "puente":"Con esta aglomeración, veamos si las brechas crecen o convergen."},
      {"n":5,"who":"Oliver / Mauricio","sec":55,"img":imgs.get(5,""),"etq":"Lámina 5 · Unidad 3","tit":"Disparidades altas (Gini 0,774) con convergencia β (-0,0169)",
       "senala":"Apunta a la pendiente negativa β = -0,0169 (R² 0,468, p=0,000), caída de σ (2,193→1,864) y Gini (0,798→0,774), más HK = 6,59 polos equivalentes.",
       "hablado":["La concentración sigue alta: <b>Gini de 0,774</b>, Theil <b>1,224</b> y <b>Hannah-Kay de 6,59</b>, es decir, las 33 comunas operan como menos de 7 polos equivalentes.","Pero sí hay cierre de brechas: la <b>regresión beta</b> da pendiente negativa de <b>-0,0169 (p = 0,000)</b> y la dispersión sigma bajó de <b>2,193 a 1,864</b>."],
       "puente":"Para ver cómo articulan competitividad las pymes, analizamos la red forestal PymeMad."},
      {"n":6,"who":"Oliver / Mauricio","sec":55,"img":imgs.get(6,""),"etq":"Lámina 6 · Unidad 4","tit":"Red forestal PymeMad: densidad 67,9% y liderazgo compartido",
       "senala":"Apunta a los dos nodos centrales (Gremio PymeMad y Remanufactura/CLT con k = 6), densidad 67,9% (19 vínculos entre 8 actores) y GC moderado (23,8%).",
       "hablado":["La red <b>PymeMad Biobío</b> reúne <b>8 actores y 19 vínculos</b>, con una <b>densidad alta del 67,9%</b> y gradiente de concentración moderado (<b>23,8%</b>).","El liderazgo es compartido entre el gremio y el nodo de <b>Remanufactura y CLT (k = 6)</b>, reduciendo el riesgo de depender de una sola empresa ancla. El desafío es escalar hacia madera estructural CLT."],
       "puente":"Pasemos a la estructura urbana y conectividad vial en la Unidad 5."},
      {"n":7,"who":"Oliver / Mauricio","sec":55,"img":imgs.get(7,""),"etq":"Lámina 7 · Unidad 5","tit":"Ordenamiento territorial: bicentralidad y aislamiento vial (89,6%)",
       "senala":"Destaca IP4 = 0,445 (dispersa), Rondinelli empatado en 176,9 pts (Concepción y Los Ángeles) y el contraste de aislamiento vial: Los Ángeles (68,8%) vs. Alto Biobío (96,9%).",
       "hablado":["La población subió a <b>1,61 millones en 2024</b> en un sistema urbano muy disperso (<b>IP4 = 0,445</b>).","<b>Rondinelli</b> confirma una clara <b>bicentralidad funcional</b>: <b>Concepción y Los Ángeles</b> empatan con <b>176,9 puntos</b>. En conectividad asfaltada directa, el aislamiento promedio llega al <b>89,6%</b>, con <b>Alto Biobío en 96,9%</b>."],
       "puente":"Por último, revisemos el índice multidimensional CRITIC."},
      {"n":8,"who":"Oliver / Mauricio","sec":60,"img":imgs.get(8,""),"etq":"Lámina 8 · Unidad 6","tit":"Índice CRITIC (2017–2024): Salud pesa 40,5% y converge (β = -0,0773)",
       "senala":"Señala el salto del promedio (34,9 → 49,2 pts), Concepción (70,1) vs. Tirúa (32,0), peso de Salud (40,52%) y convergencia β = -0,0773 (p = 0,000).",
       "hablado":["Con <b>4 dimensiones y 10 variables reales</b> normalizadas respecto a 2017, el método objetivo <b>CRITIC</b> asigna el mayor peso a <b>Salud (40,52%)</b>.","El promedio regional subió de <b>34,9 a 49,2 puntos</b> (lidera Concepción con 70,1; cierra Tirúa con 32,0) y hay fuerte <b>convergencia multidimensional</b>: CV bajó de 0,303 a 0,191 y <b>β = -0,0773 (p = 0,000)</b>."],
       "puente":"Con las seis unidades completas, resumimos nuestras conclusiones."},
      {"n":9,"who":"Oliver / Mauricio","sec":45,"img":"","etq":"Lámina 9 · Conclusiones","tit":"Bicentralidad consolidada, convergencia activa y brechas viales",
       "mini_html":"<div class='mini-grid g2'><div class='mbox accent'><b>Avances Empíricos</b><br>+15,9% ventas · Convergencia β económica (-0,0169) y CRITIC (-0,0773) · Red PymeMad 67,9%.</div><div class='mbox'><b>Brechas Persistentes</b><br>Gini 0,774 (HK 6,59 polos) · Aislamiento vial 89,6% · Rezago Tirúa (32,0).</div></div>",
       "senala":"Contrasta avances medidos (verde) con las brechas estructurales pendientes (azul).",
       "hablado":["El Biobío muestra <b>convergencia real tanto económica como multidimensional</b> sobre dos grandes polos funcionales y redes pyme cohesionadas.","Pero persisten una concentración económica alta (<b>Gini 0,774</b>) y un fuerte <b>aislamiento vial del 89,6%</b> en Arauco y cordillera."],
       "puente":"Y cerramos con cuatro recomendaciones concretas."},
      {"n":10,"who":"Oliver / Mauricio","sec":45,"img":"","etq":"Lámina 10 · Recomendaciones","tit":"Cuatro líneas de acción vinculadas a actores regionales",
       "mini_html":"<div class='mini-grid g2'><div class='mbox'><b>1. GORE / MOP:</b> Conectividad vial asfaltada en Arauco y Alto Biobío.<br><b>2. CORFO / PymeMad:</b> Escalamiento a remanufactura y CLT.</div><div class='mbox accent'><b>3. SUBDERE / Salud:</b> Foco en Salud (40,5% CRITIC) en comunas como Tirúa.<br><b>4. Municipios:</b> Potenciar Efecto Diferencial en 27 comunas emergentes.</div></div>",
       "senala":"Nombra cada actor (GORE/MOP, CORFO/PymeMad, SUBDERE y Municipios) y agradece a la comisión.",
       "hablado":["Recomendamos cuatro focos: conectividad vial con <b>GORE y MOP</b> en Arauco y Alto Biobío; escalamiento hacia CLT con <b>CORFO y PymeMad</b>; inversión en <b>Salud</b> (40,5% del CRITIC) en comunas rezagadas como Tirúa; y fomento local para sostener el efecto diferencial en las 27 comunas emergentes. Muchas gracias."],
       "puente":"Fin de los 8:00 minutos — atentos a sus preguntas."}
    ]

    qa = [
      {"cat":"Crecimiento y Espacio","q":"1. ¿Diferencia entre efecto estructural (EE) y diferencial (ED) en MADE?","a":"EE mide si la comuna participa en rubros de rápido crecimiento regional; ED mide competitividad propia local. Fuera del Gran Concepción prima el ED."},
      {"cat":"Crecimiento y Espacio","q":"2. ¿Qué indican Qr = 0,705 en San Rosendo y CRr = 0,757 en San Pedro?","a":"Qr alto refleja fuerte especialización relativa frente al promedio regional; CRr alto muestra reconfiguración sectorial intensa entre 2014 y 2024."},
      {"cat":"Disparidades y Redes","q":"3. ¿Cómo coexisten Gini alto (0,774) y convergencia beta (-0,0169)?","a":"Gini es la foto del nivel de concentración; beta es la película de cambio: las comunas pequeñas crecieron más rápido proporcionalmente, achicando brechas aunque la concentración base sigue alta."},
      {"cat":"Disparidades y Redes","q":"4. ¿Qué significa Hannah-Kay HK = 6,59 sobre 33 comunas?","a":"Que la actividad económica regional se concentra como si operaran solo cerca de 6,6 polos equivalentes."},
      {"cat":"Disparidades y Redes","q":"5. ¿Por qué es positivo GC = 23,8% en la red PymeMad?","a":"Indica liderazgo compartido (Gremio + Remanufactura/CLT, k = 6), reduciendo dependencia de una sola empresa ancla."},
      {"cat":"Ordenamiento y CRITIC","q":"6. ¿Qué muestran IP4 = 0,445 y Rondinelli = 176,9?","a":"Estructura urbana muy dispersa con bicentralidad funcional liderada por Concepción y Los Ángeles empatados en 176,9 pts."},
      {"cat":"Ordenamiento y CRITIC","q":"7. ¿Por qué Salud pondera 40,52% en CRITIC?","a":"Porque CRITIC pondera objetivamente por variabilidad y baja correlación con las demás dimensiones, evitando pesos subjetivos."},
      {"cat":"Ordenamiento y CRITIC","q":"8. ¿Qué prueba β = -0,0773 (p = 0,000) en CRITIC?","a":"Fuerte convergencia multidimensional 2017–2024: el CV cayó de 0,303 a 0,191 porque las comunas rezagadas avanzaron proporcionalmente más rápido."}
    ]

    fc = [
      ["Ventas Biobío 2014–2024","786,1 → 910,8 MM UF (+15,9% · 1,48% anual) · 3 dinámicas y 27 emergentes."],
      ["Líderes U1","Volumen: Concepción · Per cápita: Arauco (3.053,6 UF/hab) · Clave: ED."],
      ["Especialización U2","San Rosendo Qr = 0,705 · San Pedro CRr = 0,757 · Qij > 1 Concepción-Talcahuano."],
      ["Convergencia U3","β = -0,0169 (R² 0,468, p=0,000) · σ: 2,193 → 1,864 · Gini: 0,798 → 0,774."],
      ["Hannah-Kay y Theil U3","HK = 6,59 polos equivalentes (de 33 comunas) · Theil = 1,224."],
      ["Red PymeMad U4","8 actores · 19 vínculos · Densidad 67,9% · GC = 23,8% · k = 6 (CLT)."],
      ["Ordenamiento U5","Pob. 1,61M · IP4 = 0,445 · Rondinelli bicentral: Concepción y Los Ángeles (176,9)."],
      ["Aislamiento Vial U5","Promedio 89,6% · Mejor: Los Ángeles (68,8%) · Peor: Alto Biobío (96,9%)."],
      ["Índice CRITIC U6","Salud 40,52% · Promedio 34,9 → 49,2 · Concepción 70,1 / Tirúa 32,0."],
      ["Convergencia CRITIC","CV: 0,303 → 0,191 · σ: 0,318 → 0,198 · β = -0,0773 (p = 0,000)."]
    ]

    res = [
      {"titulo":"1. Crecimiento y Espacio (U1–U2)","filas":[("Ventas 2014–2024","786,1 → 910,8 MM UF (+15,9%)"),("Arauco per cápita","3.053,6 UF/hab"),("Qr / CRr máx.","S. Rosendo 0,705 / S. Pedro 0,757"),("Dinámicas / Emerg.","3 / 27 comunas")]},
      {"titulo":"2. Disparidades y Redes (U3–U4)","filas":[("Gini / Theil / HK","0,774 / 1,224 / 6,59 polos"),("β-convergencia","-0,0169 (R² 0,468, p=0,000)"),("Densidad PymeMad","67,9% (8 actores, 19 vínc.)"),("Liderazgo","GC 23,8% · k = 6 (CLT)")]},
      {"titulo":"3. Ordenamiento (U5)","filas":[("Población 2024","1.613.059 habitantes"),("Primacía IP4","0,445 (muy dispersa)"),("Rondinelli","Concepción y Los Ángeles 176,9"),("Aislamiento vial","89,6% (L.Á. 68,8% / A.B. 96,9%)")]},
      {"titulo":"4. Desarrollo CRITIC (U6)","filas":[("Peso dominante","Salud = 40,52%"),("Índice 2017 → 2024","34,9 → 49,2 pts"),("Extremos 2024","Concepción 70,1 / Tirúa 32,0"),("β CRITIC / CV","-0,0773 (p=0,000) / 0,191")]}
    ]

    out_html = os.path.join(HERE, "Defensa_8min_Biobio_Territorial.html")
    mev.compilar_html_entrenador(
        ruta_salida=out_html,
        titulo="Biobío 2014–2024 — Entrenador Visual Territorial (8:00)",
        subtitulo="Oliver Muñoz y Mauricio Vargas | Desarrollo y Gestión Territorial (Prof. Claudio Mancilla) | Flechas ← →",
        duracion_seg=480,
        expositores=["Oliver Muñoz", "Mauricio Vargas"],
        slides_data=slides,
        qa_data=qa,
        flashcards_data=fc,
        resumen_cards=res,
        storage_key="terr_biobio_vis_v1",
        aviso_intermedio_seg=240,
    )
    mev.subir_a_dropbox(out_html, "/ESTUDIO_DEFENSA_TERRITORIAL_2026/Defensa_8min_Biobio_Territorial.html")


if __name__ == "__main__":
    main()
