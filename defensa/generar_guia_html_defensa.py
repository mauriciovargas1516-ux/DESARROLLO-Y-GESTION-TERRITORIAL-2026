#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os, io, shutil, subprocess, dropbox
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN

CARPETA_DBX = "/POSTER_TERRITORIAL_RA2_2026"
PPT_NAME = "Presentacion Biobio - Munoz y Vargas OFICIAL.pptx"
HTML_NAME = "Guia_Defensa_8_Minutos_Biobio.html"

HTML_CONTENT = r"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Guía Oral 8 Minutos — Diagnóstico Biobío (2014-2024)</title>
<style>
  :root{
    --bg:#F8FAFC; --card:#FFFFFF; --text:#0F172A; --muted:#475569; --border:#E2E8F0;
    --navy:#0F294A; --accent:#1D4ED8; --ok:#059669; --warn:#D97706; --over:#DC2626;
    --pill-bg:#EFF6FF; --pill-tx:#1E3A8A; --bridge-bg:#F1F5F9; --fs:17px;
  }
  body.dark{
    --bg:#0B1120; --card:#111827; --text:#F1F5F9; --muted:#94A3B8; --border:#1F2937;
    --navy:#38BDF8; --accent:#60A5FA; --pill-bg:#1E293B; --pill-tx:#93C5FD; --bridge-bg:#0F172A;
  }
  *{box-sizing:border-box;}
  body{
    margin:0; background:var(--bg); color:var(--text);
    font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Calibri,Arial,sans-serif;
    font-size:var(--fs); line-height:1.58; padding-bottom:80px;
    transition:background .2s,color .2s;
  }
  .hud{
    position:sticky; top:0; z-index:100; background:var(--card);
    border-bottom:2px solid var(--border); box-shadow:0 4px 16px rgba(0,0,0,.06);
    padding:10px 16px;
  }
  .hud-in{
    max-width:960px; margin:0 auto; display:flex; flex-wrap:wrap;
    align-items:center; justify-content:space-between; gap:10px;
  }
  .timers{display:flex; align-items:center; gap:14px; flex-wrap:wrap;}
  .clock-box{display:flex; flex-direction:column; line-height:1.1;}
  .clock-lbl{font-size:10px; text-transform:uppercase; letter-spacing:.6px; color:var(--muted); font-weight:700;}
  .clock-val{font-size:26px; font-weight:900; font-variant-numeric:tabular-nums; color:var(--navy);}
  .clock-slide{font-size:22px; font-weight:800; font-variant-numeric:tabular-nums; color:var(--ok);}
  .clock-slide.warn{color:var(--warn);}
  .clock-slide.over{color:var(--over);}
  .status-chip{
    font-size:12px; font-weight:700; padding:4px 10px; border-radius:999px;
    background:#ECFDF5; color:#065F46; border:1px solid #A7F3D0;
  }
  .status-chip.warn{background:#FFFBEB; color:#92400E; border-color:#FDE68A;}
  .status-chip.over{background:#FEF2F2; color:#991B1B; border-color:#FECACA;}
  .ctrls{display:flex; align-items:center; gap:6px; flex-wrap:wrap;}
  .btn{
    border:1px solid var(--border); background:var(--card); color:var(--text);
    padding:7px 12px; border-radius:6px; font-size:13px; font-weight:700; cursor:pointer;
    transition:all .12s;
  }
  .btn:hover{border-color:var(--accent); color:var(--accent);}
  .btn.primary{background:#0F294A; color:#FFF; border-color:#0F294A;}
  .btn.primary:hover{background:#1D4ED8; border-color:#1D4ED8; color:#FFF;}
  body.dark .btn.primary{background:#2563EB; border-color:#2563EB;}
  .bars{max-width:960px; margin:8px auto 0; display:grid; grid-template-columns:2fr 1fr; gap:8px;}
  .bar-track{height:6px; background:var(--border); border-radius:999px; overflow:hidden;}
  .bar-fill{height:100%; width:0%; background:var(--navy); transition:width .25s linear, background .2s;}
  .bar-fill.slide{background:var(--ok);}
  .bar-fill.slide.warn{background:var(--warn);}
  .bar-fill.slide.over{background:var(--over);}

  .nav-pills{
    max-width:960px; margin:14px auto 4px; padding:0 16px;
    display:flex; gap:6px; flex-wrap:wrap; align-items:center;
  }
  .npill{
    padding:4px 10px; border-radius:999px; border:1px solid var(--border);
    background:var(--card); color:var(--muted); font-size:12px; font-weight:700; cursor:pointer;
  }
  .npill.active{background:#0F294A; color:#FFF; border-color:#0F294A;}
  body.dark .npill.active{background:#2563EB; border-color:#2563EB;}
  .npill.done{border-color:#10B981; color:#059669;}

  .wrap{max-width:960px; margin:10px auto 0; padding:0 16px; display:flex; flex-direction:column; gap:14px;}
  .card{
    background:var(--card); border:1px solid var(--border); border-left:5px solid var(--border);
    border-radius:10px; padding:18px 22px; transition:all .22s ease; opacity:.48; cursor:pointer;
  }
  .card:hover{opacity:.82;}
  .card.active{
    opacity:1; border-left-color:#1D4ED8; box-shadow:0 8px 24px rgba(15,41,74,.10);
    transform:translateY(-1px);
  }
  body.dark .card.active{box-shadow:0 8px 24px rgba(0,0,0,.45);}
  .card-hd{display:flex; justify-content:space-between; align-items:center; gap:10px; flex-wrap:wrap; margin-bottom:8px;}
  .sl-tag{font-size:12px; font-weight:800; letter-spacing:.5px; text-transform:uppercase; color:var(--accent);}
  .sl-time{
    font-size:12px; font-weight:700; color:var(--muted); background:var(--bridge-bg);
    padding:3px 9px; border-radius:999px; font-variant-numeric:tabular-nums;
  }
  .sl-title{font-size:1.18em; font-weight:800; margin:0 0 10px; color:var(--text);}
  .idea{
    font-size:.96em; font-weight:700; color:var(--navy); background:var(--pill-bg);
    padding:8px 12px; border-radius:6px; margin-bottom:12px;
  }
  .script p{margin:0 0 9px;}
  .script p:last-child{margin-bottom:0;}
  .num{
    display:inline-block; background:var(--pill-bg); color:var(--pill-tx);
    font-weight:800; padding:0 6px; border-radius:4px; white-space:nowrap;
  }
  .bridge{
    margin-top:12px; padding:8px 12px; border-radius:6px; background:var(--bridge-bg);
    font-size:.9em; color:var(--muted); border-left:3px solid #94A3B8;
  }
  .bridge b{color:var(--text);}

  .qa-box{
    max-width:960px; margin:24px auto 0; padding:0 16px;
  }
  details{
    background:var(--card); border:1px solid var(--border); border-radius:10px; padding:14px 18px;
  }
  summary{font-weight:800; cursor:pointer; color:var(--navy); font-size:1em;}
  .qa-grid{
    margin-top:12px; display:grid; grid-template-columns:repeat(auto-fit,minmax(270px,1fr)); gap:10px;
  }
  .qa-item{
    background:var(--bridge-bg); border:1px solid var(--border); border-radius:8px; padding:10px 12px; font-size:.86em;
  }
  .qa-item h4{margin:0 0 4px; color:var(--accent); font-size:.95em;}
  .hint{max-width:960px; margin:10px auto 0; padding:0 16px; font-size:12px; color:var(--muted);}
</style>
</head>
<body>

<div class="hud">
  <div class="hud-in">
    <div class="timers">
      <div class="clock-box">
        <span class="clock-lbl">Restante (8:00)</span>
        <span class="clock-val" id="t-global">08:00</span>
      </div>
      <div class="clock-box">
        <span class="clock-lbl">Lámina <span id="lbl-sl">1</span>/10</span>
        <span class="clock-slide" id="t-slide">0:15</span>
      </div>
      <span class="status-chip" id="pace-chip">Listo para partir</span>
    </div>
    <div class="ctrls">
      <button class="btn primary" id="btn-play" title="Espacio">▶ Iniciar</button>
      <button class="btn" id="btn-prev" title="Flecha izquierda">◀ Ant.</button>
      <button class="btn" id="btn-next" title="Flecha derecha">Sig. ▶</button>
      <button class="btn" id="btn-reset" title="Tecla R">↺</button>
      <button class="btn" id="btn-fminus">A-</button>
      <button class="btn" id="btn-fplus">A+</button>
      <button class="btn" id="btn-theme">🌙</button>
    </div>
  </div>
  <div class="bars">
    <div class="bar-track" title="Avance total 8 minutos"><div class="bar-fill" id="bar-global"></div></div>
    <div class="bar-track" title="Tiempo de la lámina actual"><div class="bar-fill slide" id="bar-slide"></div></div>
  </div>
</div>

<div class="nav-pills" id="nav-pills"></div>
<div class="hint">Atajos rápidos: <b>Espacio</b> = Iniciar/Pausar · <b>→ / ←</b> = Cambiar lámina · <b>R</b> = Reiniciar · Haz clic en cualquier tarjeta para saltar directo.</div>

<main class="wrap" id="slides-wrap"></main>

<section class="qa-box">
  <details>
    <summary>🛡️ Escudo Rápido: Preguntas probables del profesor (clic para desplegar)</summary>
    <div class="qa-grid">
      <div class="qa-item">
        <h4>¿Qué significa EE &gt; 0 y ED &lt; 0 en MADE (Concepción)?</h4>
        <b>EE positivo</b> indica que la comuna concentra rubros que crecieron rápido a nivel regional (buena mezcla sectorial). <b>ED negativo</b> muestra que, dentro de esos mismos rubros, perdió ritmo relativo frente al promedio regional. Recuerda: <b>ET = EE + ED</b>.
      </div>
      <div class="qa-item">
        <h4>¿Cómo se calcula e interpreta el Multiplicador Básico (Mj)?</h4>
        <b>Mj = Vj / Xj</b> (ventas totales divididas por ventas básicas exportables donde Qij &gt; 1). Si Vj = 80 y Xj = 20, entonces <b>Mj = 4,0</b>: cada 1 UF de base exportadora sostiene 4 UF de actividad total comunal.
      </div>
      <div class="qa-item">
        <h4>¿Por qué usar Theil además de Gini?</h4>
        El <b>Índice de Theil (T)</b> es exactamente <b>descomponible de forma aditiva</b> en desigualdad <i>entre provincias</i> y desigualdad <i>dentro de cada provincia</i>, algo que Gini no hace de manera limpia.
      </div>
      <div class="qa-item">
        <h4>¿Qué indica el signo de Beta (β)?</h4>
        <b>β &lt; 0</b> (pendiente negativa) = <b>convergencia</b> (los rezagados crecen más rápido). <b>β &gt; 0</b> = <b>divergencia</b> (los líderes se escapan). Y ojo: convergencia β es necesaria, pero no garantiza convergencia σ.
      </div>
      <div class="qa-item">
        <h4>¿Diferencia entre SPL vs Clúster y tipos de Upgrading?</h4>
        Un <b>SPL</b> suma institucionalidad, universidades, gremios y gobernanza territorial (no solo empresas juntas). En CEPAL: mejoras técnicas en la misma madera = <b>escalamiento de proceso</b>; pasar a CLT/remanufactura = <b>producto / funcional</b>.
      </div>
      <div class="qa-item">
        <h4>¿Normalización negativa y valores &gt; 1 en CRITIC 2024?</h4>
        En variables negativas (pobreza, dependencia FCM) se usa <b>(Máx − x) / (Máx − Mín)</b>: menor valor da mayor puntaje. Al dejar fija la base 2017 sin recortar, si una comuna supera en 2024 el mejor registro de 2017 obtiene <b>&gt; 1,0</b> (avance real medible).
      </div>
    </div>
  </details>
</section>

<script>
const SLIDES = [
  {
    num: 1, sec: 15, tag: "Lámina 1 · Portada",
    title: "Diagnóstico económico y territorial de la Región del Biobío (2014–2024)",
    idea: "Objetivo: conectar las 6 unidades del semestre para explicar cómo crece, se organiza y se desarrolla el Biobío.",
    paras: [
      "Buenos días profesor y compañeros. Junto a Oliver presentamos nuestro diagnóstico económico y territorial de la <span class='num'>Región del Biobío</span> entre <span class='num'>2014 y 2024</span>, integrando las seis unidades del semestre sobre sus <span class='num'>33 comunas</span>."
    ],
    bridge: "Partimos contextualizando la base de datos y las metodologías que sostienen el diagnóstico."
  },
  {
    num: 2, sec: 45, tag: "Lámina 2 · Materiales y Métodos",
    title: "Territorio analizado, 4 fuentes oficiales y 6 unidades integradas",
    idea: "33 comunas, 3 provincias, 4 fuentes oficiales trazables y 100% de resultados replicados en Excel y R.",
    paras: [
      "Analizamos las <span class='num'>33 comunas</span> de las provincias de Concepción, Biobío y Arauco, cuya población subió de <span class='num'>1.556.805</span> en 2017 a <span class='num'>1.613.059</span> habitantes en 2024.",
      "Trabajamos con cuatro fuentes oficiales: <span class='num'>SII</span> para ventas en UF, empresas y empleo; <span class='num'>INE</span> (Censos 2017 y 2024); <span class='num'>SINIM-SUBDERE y MDSF</span> para salud, gestión fiscal y pobreza; más la red de actores forestales <span class='num'>PymeMad</span>.",
      "Aplicamos la ruta completa del curso: Silva Lira, MADE, Qij, Qr/CRr, convergencia β/σ, Lorenz, Gini, Theil, Hannah-Kay, redes Dini-CEPAL, IP4, Rondinelli, aislamiento vial y el índice multidimensional CRITIC."
    ],
    bridge: "Con esa base metodológica, entramos a la Unidad 1 para ver cómo creció la región en estos diez años."
  },
  {
    num: 3, sec: 50, tag: "Lámina 3 · Unidad 1: Crecimiento Económico",
    title: "Expansión regional de 15,9% con 3 comunas dinámicas y 27 emergentes",
    idea: "Crecimiento moderado en agregado, pero liderado por competitividad local fuera del Gran Concepción.",
    paras: [
      "Entre 2014 y 2024, las ventas del Biobío pasaron de <span class='num'>786,1</span> a <span class='num'>910,8 millones de UF</span>, lo que equivale a <span class='num'>+15,9%</span> acumulado (<span class='num'>1,48%</span> promedio anual).",
      "En la tipología de <b>Silva Lira</b> tenemos solo <span class='num'>3 comunas dinámicas</span> (Concepción, Los Ángeles y Talcahuano), <span class='num'>27 emergentes</span> que crecen rápido desde bases bajas, <span class='num'>1 estancada</span> (Arauco, líder per cápita con <span class='num'>3.053,6 UF/hab.</span> pero con variación negativa) y <span class='num'>2 en retroceso</span> (San Pedro de la Paz y Los Álamos).",
      "Al abrir el crecimiento con <b>MADE</b>, Concepción se explica por su mezcla sectorial (<span class='num'>efecto estructural</span>), mientras que el salto de comunas como Los Ángeles depende fuertemente de competitividad local (<span class='num'>efecto diferencial</span>)."
    ],
    bridge: "Ahora, ¿cómo se distribuyen esos rubros en el espacio? Eso lo muestra la Unidad 2."
  },
  {
    num: 4, sec: 50, tag: "Lámina 4 · Unidad 2: Espacio y Economía",
    title: "Especialización productiva marcada y división centro–periferia",
    idea: "Economías de aglomeración en el Gran Concepción frente a especialización agroforestal en Biobío y Arauco.",
    paras: [
      "En especialización relativa, <span class='num'>San Rosendo</span> lidera en 2024 con <span class='num'>Qr = 0,705</span>, mientras <span class='num'>San Pedro de la Paz</span> registra la mayor reestructuración de la década con <span class='num'>CRr = 0,757</span>.",
      "El mapa de cocientes de localización (<span class='num'>Qij &gt; 1</span>) dibuja con nitidez la geografía productiva: enseñanza (<span class='num'>3,1</span>), comercio y servicios se concentran en Concepción, transporte en Talcahuano (<span class='num'>2,1</span>) y manufactura en Arauco (<span class='num'>2,5</span>), frente a rubros silvoagropecuarios en Biobío y Arauco.",
      "Esto confirma el peso de las <b>economías de aglomeración</b> en el polo metropolitano y mayores costos de acceso para las comunas periféricas."
    ],
    bridge: "La pregunta clave que sigue en la Unidad 3 es si esa concentración está cerrando o ampliando las brechas."
  },
  {
    num: 5, sec: 55, tag: "Lámina 5 · Unidad 3: Disparidades y Convergencia",
    title: "Alta concentración (Gini 0,774) con señal de convergencia beta",
    idea: "Las comunas pequeñas crecen proporcionalmente más rápido, pero el peso económico sigue muy concentrado.",
    paras: [
      "La regresión de <b>convergencia beta</b> sobre ventas comunales entrega una pendiente negativa y significativa: <span class='num'>β = -0,0169</span> (<span class='num'>R² = 0,468</span>; <span class='num'>p = 0,000</span>), indicando que las comunas de menor tamaño inicial crecieron a tasas mayores.",
      "En paralelo, la dispersión logarítmica cayó de <span class='num'>σ = 2,193</span> a <span class='num'>1,864</span> y el coeficiente de Gini bajó levemente de <span class='num'>0,798</span> a <span class='num'>0,774</span> (<span class='num'>Theil = 1,224</span>).",
      "Sin embargo, la curva de Lorenz y el índice de <b>Hannah-Kay</b> (<span class='num'>HK = 6,59</span>) muestran que la actividad de las 33 comunas sigue operando como si existieran solo <span class='num'>6,6 polos</span> equivalentes. Convergencia β es señal positiva, pero el cierre es lento."
    ],
    bridge: "Para entender cómo las pymes fuera del polo pueden ganar escala, pasamos a la Unidad 4 con la red PymeMad."
  },
  {
    num: 6, sec: 55, tag: "Lámina 6 · Unidad 4: Sistemas Productivos Locales",
    title: "Red forestal PymeMad: alta densidad (67,9%) y liderazgo compartido",
    idea: "Cooperación horizontal sólida que reduce vulnerabilidad y abre la puerta al escalamiento hacia CLT.",
    paras: [
      "Modelamos la red forestal-maderera de <b>PymeMad Biobío</b> con <span class='num'>8 actores</span> y <span class='num'>19 vínculos activos</span>, logrando una densidad de <span class='num'>D = 67,9%</span>, señal de cooperación horizontal sostenida.",
      "El gradiente de concentración moderado (<span class='num'>GC = 23,8%</span>) muestra un <b>liderazgo compartido</b> entre el Gremio PymeMad y Remanufactura/CLT (<span class='num'>k = 6</span> cada uno), reduciendo el riesgo de depender de una sola gran empresa ancla.",
      "Desde el enfoque de cadenas de valor de <b>CEPAL</b>, el reto principal es el <b>escalamiento funcional</b>: avanzar desde madera aserrada básica hacia remanufactura, madera estructural <span class='num'>CLT</span> y compras conjuntas de trozas."
    ],
    bridge: "Pero el tejido productivo necesita soporte urbano y vial; por eso revisamos el ordenamiento territorial en la Unidad 5."
  },
  {
    num: 7, sec: 55, tag: "Lámina 7 · Unidad 5: Ordenamiento Territorial",
    title: "Sistema urbano bicéntrico pero con 89,6% de aislamiento vial promedio",
    idea: "Concepción y Los Ángeles lideran servicios productivos, mientras la cordillera y Arauco quedan desconectadas.",
    paras: [
      "Con <span class='num'>1.613.059 habitantes</span> en 2024, el índice de primacía de 4 ciudades (<span class='num'>IP4 = 0,445</span>, valor 0) clasifica al sistema urbano como <b>muy disperso</b>, lejos de una primacía única.",
      "La matriz de <b>Rondinelli</b> en servicios a la producción confirma una clara <b>estructura bicéntrica</b>: <span class='num'>Concepción</span> y <span class='num'>Los Ángeles</span> empatan en la cima con <span class='num'>176,9 puntos</span>, muy por sobre comunas vecinas como Hualpén, Penco o Lota.",
      "Al cruzar con conectividad vial directa asfaltada, el aislamiento promedio llega a <span class='num'>89,6%</span>: Los Ángeles es la mejor conectada (<span class='num'>68,8%</span>), frente al rezago crítico de <span class='num'>Alto Biobío</span> y <span class='num'>Tomé</span> (<span class='num'>96,9%</span>)."
    ],
    bridge: "¿Cómo se traduce todo esto en bienestar integral? Lo medimos en la Unidad 6 con el índice CRITIC."
  },
  {
    num: 8, sec: 60, tag: "Lámina 8 · Unidad 6: Desarrollo Económico (CRITIC)",
    title: "CRITIC (2017–2024): Salud concentra 40,5% del peso y se cierran brechas",
    idea: "Mejora generalizada en desarrollo multidimensional, con fuerte convergencia beta y caída en la dispersión.",
    paras: [
      "Construimos un índice multidimensional con <span class='num'>4 dimensiones</span> y <span class='num'>10 variables oficiales</span> normalizadas Mín–Máx sobre base fija <span class='num'>2017</span> (escala 0 a 100), para medir avances reales en el tiempo.",
      "El método objetivo <b>CRITIC</b> asigna el mayor peso a <span class='num'>Salud (40,52%)</span>, seguida de <span class='num'>Gestión Fiscal (26,07%)</span>, Economía (<span class='num'>18,23%</span>) y Bienestar Social (<span class='num'>15,18%</span>).",
      "El promedio regional saltó de <span class='num'>34,9</span> a <span class='num'>49,2 puntos</span>; en 2024 lidera <span class='num'>Concepción (70,1)</span> y cierra <span class='num'>Tirúa (32,0)</span>. Además, el coeficiente de variación cayó de <span class='num'>0,303</span> a <span class='num'>0,191</span> y la regresión beta confirma convergencia fuerte (<span class='num'>β = -0,0773</span>; <span class='num'>R² = 0,624</span>; <span class='num'>p = 0,000</span>)."
    ],
    bridge: "Con las seis unidades sobre la mesa, resumimos el diagnóstico integrado en cuatro puntos."
  },
  {
    num: 9, sec: 40, tag: "Lámina 9 · Síntesis del Diagnóstico",
    title: "Un mismo diagnóstico: bicentralidad, concentración y brecha vial",
    idea: "Las comunas con menor competitividad local son las mismas que sufren aislamiento vial y menor puntaje CRITIC.",
    paras: [
      "En síntesis, el Biobío opera de forma <b>bicéntrica</b> —Gran Concepción y Los Ángeles— frente a un aislamiento vial de <span class='num'>89,6%</span> en la periferia y cordillera.",
      "Aunque las ventas siguen concentradas (<span class='num'>Gini 0,774</span>; <span class='num'>HK 6,6</span>), el desarrollo multidimensional mejora de forma amplia (<span class='num'>34,9 a 49,2 pts</span>) y la experiencia de <b>PymeMad</b> prueba que la cooperación horizontal da escala a las pymes.",
      "El punto crítico transversal es que rezago productivo, desconexión vial y brechas sociales se superponen en los mismos territorios."
    ],
    bridge: "Por eso cerramos con cuatro propuestas concretas y sus actores responsables."
  },
  {
    num: 10, sec: 55, tag: "Lámina 10 · Propuestas y Cierre",
    title: "Cuatro ejes de intervención con actores públicos y privados",
    idea: "Cada recomendación ataca una brecha medida y asigna responsables claros para su implementación.",
    paras: [
      "<b>1. Fomento productivo y diversificación:</b> programas de proveedores locales en comunas emergentes y rezagadas fuera del Gran Concepción (<span class='num'>GORE/FNDR, CORFO, SERCOTEC y municipios</span>).",
      "<b>2. Escalamiento forestal-maderero:</b> centros de remanufactura, certificación estructural <span class='num'>CLT</span> y compras conjuntas de trozas para aserraderos pymes (<span class='num'>PymeMad, INFOR, universidades y CORFO</span>).",
      "<b>3. Conectividad vial vía PROT:</b> priorizar pavimentación y enlaces directos donde el aislamiento supera <span class='num'>90%</span> (Alto Biobío y Arauco) y descentralizar servicios hacia nodos intermedios (<span class='num'>MOP, GORE, SUBDERE y MINVU</span>).",
      "<b>4. Inversión social y fiscal guiada por CRITIC:</b> focalizar Salud y gestión municipal en comunas rezagadas como <span class='num'>Tirúa (32,0 pts)</span>, evaluando cierre de brechas en cada ciclo censal (<span class='num'>GORE, SUBDERE, MDSF y MINSAL</span>). Muchas gracias, quedamos atentos a sus preguntas."
    ],
    bridge: "Fin de la exposición (8:00). Si el profesor pide un cálculo o tabla, usa los botones blancos de cada lámina para saltar directo al Excel."
  }
];

const TOTAL_SEC = SLIDES.reduce((a, s) => a + s.sec, 0);
let curIdx = 0;
let running = false;
let elapsedGlobal = 0;
let elapsedSlide = 0;
let timerId = null;
let fontSize = 17;

const fmtClock = s => {
  const neg = s < 0;
  const a = Math.abs(Math.round(s));
  const m = Math.floor(a / 60);
  const r = a % 60;
  return (neg ? "-" : "") + String(m).padStart(2, "0") + ":" + String(r).padStart(2, "0");
};

const navEl = document.getElementById("nav-pills");
const wrapEl = document.getElementById("slides-wrap");

let acum = 0;
SLIDES.forEach((s, idx) => {
  const ini = fmtClock(acum).slice(1);
  acum += s.sec;
  const fin = fmtClock(acum).slice(1);

  const np = document.createElement("button");
  np.className = "npill" + (idx === 0 ? " active" : "");
  np.textContent = `L${s.num} (${s.sec}s)`;
  np.onclick = () => goTo(idx, true);
  navEl.appendChild(np);

  const card = document.createElement("article");
  card.className = "card" + (idx === 0 ? " active" : "");
  card.id = "slide-" + idx;
  card.innerHTML = `
    <div class="card-hd">
      <span class="sl-tag">${s.tag}</span>
      <span class="sl-time">⏱ ${s.sec}s · ${ini} – ${fin}</span>
    </div>
    <h2 class="sl-title">${s.title}</h2>
    <div class="idea">💡 ${s.idea}</div>
    <div class="script">${s.paras.map(p => `<p>${p}</p>`).join("")}</div>
    <div class="bridge"><b>Puente →</b> ${s.bridge}</div>
  `;
  card.onclick = () => { if (curIdx !== idx) goTo(idx, false); };
  wrapEl.appendChild(card);
});

function updateUI() {
  const remGlobal = TOTAL_SEC - elapsedGlobal;
  const targetSlide = SLIDES[curIdx].sec;
  const remSlide = targetSlide - elapsedSlide;

  document.getElementById("t-global").textContent = fmtClock(remGlobal);
  document.getElementById("lbl-sl").textContent = SLIDES[curIdx].num;
  const tSl = document.getElementById("t-slide");
  tSl.textContent = fmtClock(remSlide);

  const bGlob = document.getElementById("bar-global");
  bGlob.style.width = Math.min(100, (elapsedGlobal / TOTAL_SEC) * 100) + "%";

  const bSl = document.getElementById("bar-slide");
  bSl.style.width = Math.min(100, (elapsedSlide / targetSlide) * 100) + "%";

  const chip = document.getElementById("pace-chip");
  tSl.className = "clock-slide";
  bSl.className = "bar-fill slide";
  chip.className = "status-chip";

  if (!running && elapsedGlobal === 0) {
    chip.textContent = "Listo para partir (8:00)";
  } else if (remGlobal < 0) {
    tSl.classList.add("over"); bSl.classList.add("over"); chip.classList.add("over");
    chip.textContent = "Tiempo cumplido · Cierra";
  } else if (remSlide < 0) {
    tSl.classList.add("over"); bSl.classList.add("over"); chip.classList.add("over");
    chip.textContent = "Pasa a la siguiente lámina";
  } else if (remSlide <= 10) {
    tSl.classList.add("warn"); bSl.classList.add("warn"); chip.classList.add("warn");
    chip.textContent = "Cierra esta lámina (≤10s)";
  } else {
    chip.textContent = running ? "Ritmo excelente" : "En pausa";
  }

  document.getElementById("btn-play").textContent = running ? "⏸ Pausar" : (elapsedGlobal > 0 ? "▶ Seguir" : "▶ Iniciar");
}

function goTo(idx, scrollNow) {
  curIdx = Math.max(0, Math.min(SLIDES.length - 1, idx));
  elapsedSlide = 0;
  document.querySelectorAll(".card").forEach((c, i) => c.classList.toggle("active", i === curIdx));
  document.querySelectorAll(".npill").forEach((p, i) => {
    p.classList.toggle("active", i === curIdx);
    p.classList.toggle("done", i < curIdx);
  });
  if (scrollNow) {
    const el = document.getElementById("slide-" + curIdx);
    if (el) el.scrollIntoView({ behavior: "smooth", block: "center" });
  }
  updateUI();
}

function togglePlay() {
  running = !running;
  if (running) {
    timerId = setInterval(() => {
      elapsedGlobal += 1;
      elapsedSlide += 1;
      updateUI();
    }, 1000);
  } else {
    clearInterval(timerId);
  }
  updateUI();
}

function resetAll() {
  running = false;
  clearInterval(timerId);
  elapsedGlobal = 0;
  elapsedSlide = 0;
  goTo(0, true);
}

document.getElementById("btn-play").onclick = togglePlay;
document.getElementById("btn-prev").onclick = () => goTo(curIdx - 1, true);
document.getElementById("btn-next").onclick = () => goTo(curIdx + 1, true);
document.getElementById("btn-reset").onclick = resetAll;
document.getElementById("btn-fminus").onclick = () => {
  fontSize = Math.max(13, fontSize - 1);
  document.documentElement.style.setProperty("--fs", fontSize + "px");
};
document.getElementById("btn-fplus").onclick = () => {
  fontSize = Math.min(24, fontSize + 1);
  document.documentElement.style.setProperty("--fs", fontSize + "px");
};
document.getElementById("btn-theme").onclick = () => {
  document.body.classList.toggle("dark");
  document.getElementById("btn-theme").textContent = document.body.classList.contains("dark") ? "☀️" : "🌙";
};

document.addEventListener("keydown", e => {
  if (e.target.tagName === "INPUT" || e.target.tagName === "TEXTAREA") return;
  if (e.code === "Space") { e.preventDefault(); togglePlay(); }
  else if (e.key === "ArrowRight") { e.preventDefault(); goTo(curIdx + 1, true); }
  else if (e.key === "ArrowLeft") { e.preventDefault(); goTo(curIdx - 1, true); }
  else if (e.key.toLowerCase() === "r") { resetAll(); }
});

updateUI();
</script>
</body>
</html>
"""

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

# 1) Guardar HTML local y subir a Dropbox
out_html_vm = os.path.expanduser(f"~/poster_dgt_2026/{HTML_NAME}")
open(out_html_vm, "w", encoding="utf-8").write(HTML_CONTENT)
dbx.files_upload(HTML_CONTENT.encode("utf-8"), f"{CARPETA_DBX}/{HTML_NAME}", mode=dropbox.files.WriteMode.overwrite)
print(f"[1/3 DROPBOX OK] {CARPETA_DBX}/{HTML_NAME} ({len(HTML_CONTENT)/1024:.1f} KB)")

# 2) Cablear el botón discreto 'Guía 8 min' en Portada (L1) y Cierre (L10) directo al HTML
ppt_path_dbx = f"{CARPETA_DBX}/{PPT_NAME}"
_, r = dbx.files_download(ppt_path_dbx)
prs = Presentation(io.BytesIO(r.content))
w_in, h_in = prs.slide_width / 914400, prs.slide_height / 914400

for idx in (0, len(prs.slides) - 1):
    sl = prs.slides[idx]
    for sh in list(sl.shapes):
        if sh.name.startswith("DEF_GUIA_BTN_"):
            sh._element.getparent().remove(sh._element)
    sh = sl.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(w_in - 1.05), Inches(h_in - 0.19), Inches(0.78), Inches(0.165))
    sh.name = f"DEF_GUIA_BTN_{idx}"
    sh.fill.solid(); sh.fill.fore_color.rgb = RGBColor(255, 255, 255)
    sh.line.color.rgb = RGBColor(226, 232, 240); sh.line.width = Pt(0.5)
    sh.click_action.hyperlink.address = HTML_NAME
    tf = sh.text_frame
    tf.margin_left = tf.margin_right = Pt(2); tf.margin_top = tf.margin_bottom = Pt(0)
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    run = p.add_run(); run.text = "Guía 8 min"
    run.font.name = "Calibri"; run.font.size = Pt(7.0); run.font.color.rgb = RGBColor(148, 163, 184)
    run.hyperlink.address = HTML_NAME

out_ppt_vm = os.path.expanduser(f"~/poster_dgt_2026/{PPT_NAME}")
prs.save(out_ppt_vm)
dbx.files_upload(open(out_ppt_vm, "rb").read(), ppt_path_dbx, mode=dropbox.files.WriteMode.overwrite)
print(f"[2/3 PPT OK] Botón 'Guía 8 min' en Portada y Lámina 10 -> {HTML_NAME}")

# 3) Respaldar también en tu repo GitHub
for cand in ("~/poster_dgt_2026/repo", "~/DESARROLLO-Y-GESTION-TERRITORIAL-2026"):
    rp = os.path.expanduser(cand)
    if os.path.isdir(os.path.join(rp, ".git")):
        dst = os.path.join(rp, "defensa")
        os.makedirs(dst, exist_ok=True)
        shutil.copy2(out_html_vm, os.path.join(dst, HTML_NAME))
        shutil.copy2(out_ppt_vm, os.path.join(dst, PPT_NAME))
        shutil.copy2(os.path.abspath(__file__), os.path.join(dst, "generar_guia_html_defensa.py"))
        subprocess.run(["git", "-C", rp, "pull", "--rebase", "origin", "main"], check=False)
        subprocess.run(["git", "-C", rp, "add", f"defensa/{HTML_NAME}", f"defensa/{PPT_NAME}", "defensa/generar_guia_html_defensa.py"], check=True)
        if subprocess.run(["git", "-C", rp, "diff", "--cached", "--quiet"]).returncode != 0:
            subprocess.run(["git", "-C", rp, "commit", "-m", "Defensa Biobio: guia interactiva HTML 8 min con cronometro y enlace directo en PPT"], check=True)
            subprocess.run(["git", "-C", rp, "push", "origin", "main"], check=True)
            print("[3/3 GITHUB OK] Push completado.")
        break
