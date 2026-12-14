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
    --pill-bg:#EFF6FF; --pill-tx:#1E3A8A; --bridge-bg:#F1F5F9;
    --gl-bg:#EFF6FF; --gl-tx:#1D4ED8; --gr-bg:#ECFEFF; --gr-tx:#0F766E;
    --simple-bg:#FFFBEB; --simple-bd:#FDE68A; --simple-tx:#78350F;
    --fs:17px;
  }
  body.dark{
    --bg:#0B1120; --card:#111827; --text:#F1F5F9; --muted:#94A3B8; --border:#1F2937;
    --navy:#38BDF8; --accent:#60A5FA; --pill-bg:#1E293B; --pill-tx:#93C5FD; --bridge-bg:#0F172A;
    --gl-bg:#1E293B; --gl-tx:#60A5FA; --gr-bg:#134E4A; --gr-tx:#5EEAD4;
    --simple-bg:#1E1B12; --simple-bd:#78350F; --simple-tx:#FDE68A;
  }
  *{box-sizing:border-box;}
  body{
    margin:0; background:var(--bg); color:var(--text);
    font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Calibri,Arial,sans-serif;
    font-size:var(--fs); line-height:1.62; padding-bottom:84px;
    transition:background .2s,color .2s;
  }
  body.hide-simple .simple-box{display:none;}

  .hud{
    position:sticky; top:0; z-index:100; background:var(--card);
    border-bottom:2px solid var(--border); box-shadow:0 4px 16px rgba(0,0,0,.06);
    padding:10px 16px;
  }
  .hud-in{
    max-width:980px; margin:0 auto; display:flex; flex-wrap:wrap;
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
    padding:7px 11px; border-radius:6px; font-size:12.5px; font-weight:700; cursor:pointer;
    transition:all .12s;
  }
  .btn:hover{border-color:var(--accent); color:var(--accent);}
  .btn.primary{background:#0F294A; color:#FFF; border-color:#0F294A;}
  .btn.primary:hover{background:#1D4ED8; border-color:#1D4ED8; color:#FFF;}
  .btn.on{background:#FEF3C7; border-color:#F59E0B; color:#92400E;}
  body.dark .btn.primary{background:#2563EB; border-color:#2563EB;}
  body.dark .btn.on{background:#451A03; border-color:#D97706; color:#FDE68A;}

  .bars{max-width:980px; margin:8px auto 0; display:grid; grid-template-columns:2fr 1fr; gap:8px;}
  .bar-track{height:6px; background:var(--border); border-radius:999px; overflow:hidden;}
  .bar-fill{height:100%; width:0%; background:var(--navy); transition:width .25s linear, background .2s;}
  .bar-fill.slide{background:var(--ok);}
  .bar-fill.slide.warn{background:var(--warn);}
  .bar-fill.slide.over{background:var(--over);}

  .nav-pills{
    max-width:980px; margin:14px auto 4px; padding:0 16px;
    display:flex; gap:6px; flex-wrap:wrap; align-items:center;
  }
  .npill{
    padding:4px 10px; border-radius:999px; border:1px solid var(--border);
    background:var(--card); color:var(--muted); font-size:12px; font-weight:700; cursor:pointer;
  }
  .npill.active{background:#0F294A; color:#FFF; border-color:#0F294A;}
  body.dark .npill.active{background:#2563EB; border-color:#2563EB;}
  .npill.done{border-color:#10B981; color:#059669;}

  .wrap{max-width:980px; margin:10px auto 0; padding:0 16px; display:flex; flex-direction:column; gap:14px;}
  .card{
    background:var(--card); border:1px solid var(--border); border-left:5px solid var(--border);
    border-radius:10px; padding:18px 22px; transition:all .22s ease; opacity:.46; cursor:pointer;
  }
  .card:hover{opacity:.82;}
  .card.active{
    opacity:1; border-left-color:#1D4ED8; box-shadow:0 8px 24px rgba(15,41,74,.10);
    transform:translateY(-1px);
  }
  body.dark .card.active{box-shadow:0 8px 24px rgba(0,0,0,.45);}
  .card-hd{display:flex; justify-content:space-between; align-items:center; gap:10px; flex-wrap:wrap; margin-bottom:6px;}
  .sl-tag{font-size:12px; font-weight:800; letter-spacing:.5px; text-transform:uppercase; color:var(--accent);}
  .sl-time{
    font-size:12px; font-weight:700; color:var(--muted); background:var(--bridge-bg);
    padding:3px 9px; border-radius:999px; font-variant-numeric:tabular-nums;
  }
  .sl-title{font-size:1.15em; font-weight:800; margin:0 0 10px; color:var(--text);}

  .script p{margin:0 0 11px;}
  .script p:last-child{margin-bottom:0;}
  .cue{
    display:inline-block; font-size:.72em; font-weight:800; letter-spacing:.4px;
    text-transform:uppercase; padding:2px 7px; border-radius:4px; margin-right:6px;
    vertical-align:middle;
  }
  .cue.left{background:var(--gl-bg); color:var(--gl-tx); border:1px solid rgba(29,78,216,.25);}
  .cue.right{background:var(--gr-bg); color:var(--gr-tx); border:1px solid rgba(15,118,110,.25);}
  .cue.intro{background:var(--bridge-bg); color:var(--muted); border:1px solid var(--border);}
  .num{
    display:inline-block; background:var(--pill-bg); color:var(--pill-tx);
    font-weight:800; padding:0 6px; border-radius:4px; white-space:nowrap;
  }

  .simple-box{
    margin-top:12px; padding:10px 13px; border-radius:8px;
    background:var(--simple-bg); border:1px solid var(--simple-bd); font-size:.86em;
  }
  .simple-hd{
    font-size:.82em; font-weight:800; text-transform:uppercase; letter-spacing:.4px;
    color:var(--simple-tx); margin-bottom:6px;
  }
  .simple-list{display:flex; flex-direction:column; gap:4px;}
  .simple-item b{color:var(--simple-tx);}

  .bridge{
    margin-top:11px; padding:8px 12px; border-radius:6px; background:var(--bridge-bg);
    font-size:.88em; color:var(--muted); border-left:3px solid #94A3B8;
  }
  .bridge b{color:var(--text);}

  .qa-box{max-width:980px; margin:24px auto 0; padding:0 16px;}
  details{
    background:var(--card); border:1px solid var(--border); border-radius:10px; padding:14px 18px;
  }
  summary{font-weight:800; cursor:pointer; color:var(--navy); font-size:1em;}
  .qa-grid{
    margin-top:12px; display:grid; grid-template-columns:repeat(auto-fit,minmax(280px,1fr)); gap:10px;
  }
  .qa-item{
    background:var(--bridge-bg); border:1px solid var(--border); border-radius:8px; padding:10px 12px; font-size:.86em;
  }
  .qa-item h4{margin:0 0 4px; color:var(--accent); font-size:.95em;}
  .hint{max-width:980px; margin:10px auto 0; padding:0 16px; font-size:12px; color:var(--muted);}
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
      <button class="btn on" id="btn-simple" title="Mostrar u ocultar tarjetas 'En simple'">💡 Conceptos</button>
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
<div class="hint">Atajos: <b>Espacio</b> = Iniciar/Pausar · <b>→ / ←</b> = Cambiar lámina · <b>R</b> = Reiniciar · <b>💡 Conceptos</b> = prender/apagar definiciones rápidas.</div>

<main class="wrap" id="slides-wrap"></main>

<section class="qa-box">
  <details>
    <summary>🛡️ Escudo Rápido: Preguntas típicas del profe (explicadas en fácil)</summary>
    <div class="qa-grid">
      <div class="qa-item">
        <h4>¿Qué significa EE &gt; 0 y ED &lt; 0 en MADE (Concepción)?</h4>
        <b>EE positivo</b> = «estás en buenos rubros»: la comuna concentra sectores que crecieron rápido en la región. <b>ED negativo</b> = dentro de esos mismos rubros, la comuna perdió ritmo frente al promedio regional. Siempre se cumple <b>ET = EE + ED</b>.
      </div>
      <div class="qa-item">
        <h4>¿Cómo se calcula y lee el Multiplicador Básico (Mj)?</h4>
        <b>Mj = Vj / Xj</b> (ventas totales divididas por la base exportadora donde Qij &gt; 1). Ejemplo: si Vj = 80 y Xj = 20, entonces <b>Mj = 4,0</b> — cada 1 UF exportada sostiene 4 UF de actividad total en la comuna.
      </div>
      <div class="qa-item">
        <h4>¿Por qué mirar Theil además de Gini?</h4>
        Porque el <b>Índice de Theil (T)</b> se puede <b>sumar y separar exactamente</b> en cuánta desigualdad existe <i>entre provincias</i> y cuánta existe <i>dentro de cada provincia</i>. Gini no tiene esa descomposición aditiva exacta.
      </div>
      <div class="qa-item">
        <h4>¿Cómo leo el signo de Beta (β)?</h4>
        <b>β negativo (&lt; 0)</b> = <b>convergencia</b> (los más chicos crecen porcentualmente más rápido). <b>β positivo (&gt; 0)</b> = <b>divergencia</b> (los grandes se escapan). Y ojo: que haya convergencia β no garantiza por sí sola que baje la dispersión σ.
      </div>
      <div class="qa-item">
        <h4>¿Diferencia entre Clúster y SPL (Dini 2010)?</h4>
        Un <b>Clúster</b> agrupa empresas del mismo rubro en un territorio. Un <b>SPL (Sistema Productivo Local)</b> va más allá: suma instituciones públicas, universidades, gremios y gobernanza territorial trabajando juntos.
      </div>
      <div class="qa-item">
        <h4>¿Escalamiento de proceso vs. funcional (CEPAL)?</h4>
        Si un aserradero compra mejores secadores o sierras para producir la <i>misma</i> madera más barata y con menos merma, eso es <b>escalamiento de proceso</b>. Si da el salto a remanufactura o madera estructural CLT, eso es <b>escalamiento de producto / funcional</b>.
      </div>
      <div class="qa-item">
        <h4>¿Qué hago en Rondinelli si un servicio está en las 10 comunas?</h4>
        Si algo como «Farmacia» aparece en todas (frecuencia = 10/10), no distingue jerarquía entre ciudades. Según Guttman, se <b>reemplaza por un servicio más especializado</b> que sí diferencie polos grandes de comunas chicas.
      </div>
      <div class="qa-item">
        <h4>¿Normalización negativa y puntajes &gt; 1 en CRITIC 2024?</h4>
        En variables donde «menos es mejor» (pobreza o dependencia del FCM) se invierte la fórmula: <b>(Máx − x) / (Máx − Mín)</b>. Y como dejamos fijos el mínimo y máximo de 2017 sin recortar, si una comuna supera en 2024 la mejor marca de 2017 obtiene <b>&gt; 1,0</b> (mejora real medible).
      </div>
    </div>
  </details>
</section>

<script>
const SLIDES = [
  {
    num: 1, sec: 15, tag: "Lámina 1 · Portada",
    title: "Diagnóstico económico y territorial de la Región del Biobío (2014–2024)",
    paras: [
      "Hola, buenos días profesor y compañeros. Con Oliver vamos a presentar nuestro diagnóstico económico y territorial de la <span class='num'>Región del Biobío</span> entre <span class='num'>2014 y 2024</span>, conectando las seis unidades del semestre sobre sus <span class='num'>33 comunas</span>."
    ],
    simple: [
      ["Hilo conductor", "No son 6 temas sueltos: vamos a contar una sola historia — cómo crece, se concentra, se conecta y se desarrolla el Biobío."]
    ],
    bridge: "Partimos contextualizando el territorio, las fuentes y las herramientas que usamos."
  },
  {
    num: 2, sec: 45, tag: "Lámina 2 · Materiales y Métodos",
    title: "Territorio analizado, 4 fuentes oficiales y hoja de ruta",
    paras: [
      "<span class='cue intro'>Columna 1</span> Partiendo por el contexto: a la izquierda está el territorio, las <span class='num'>33 comunas</span> de Concepción, Biobío y Arauco, que crecieron de <span class='num'>1.556.805</span> a <span class='num'>1.613.059 habitantes</span> entre 2017 y 2024.",
      "<span class='cue intro'>Columna 2</span> Al centro están nuestras cuatro fuentes oficiales: <span class='num'>SII</span> en ventas y empleo, <span class='num'>Censos INE</span>, <span class='num'>SINIM-SUBDERE y MDSF</span> en salud, finanzas y pobreza, más la red forestal <span class='num'>PymeMad</span>.",
      "<span class='cue intro'>Columna 3</span> Y a la derecha la hoja de ruta: iremos desde crecimiento y especialización hasta disparidades, redes productivas, ordenamiento territorial y desarrollo multidimensional."
    ],
    simple: [
      ["Por qué importa esta lámina", "Demuestra trazabilidad: todos los gráficos salen de bases oficiales replicadas en Excel y R (nada inventado)."]
    ],
    bridge: "Con esa base lista, entramos a la Unidad 1 para ver cuánto y cómo creció la región."
  },
  {
    num: 3, sec: 50, tag: "Lámina 3 · Unidad 1: Crecimiento Económico",
    title: "Expansión regional de 15,9% con 3 comunas dinámicas y 27 emergentes",
    paras: [
      "En la Unidad 1, las ventas del Biobío crecieron <span class='num'>15,9%</span> en diez años —de <span class='num'>786,1</span> a <span class='num'>910,8 millones de UF</span>—, a un ritmo de <span class='num'>1,48% anual</span>.",
      "<span class='cue left'>◀ Gráfica izq.</span> En la gráfica de la izquierda, <b>Silva Lira</b> cruza cuánto vende cada comuna por habitante contra qué tan rápido crece: solo <span class='num'>3 son dinámicas</span> (Concepción, Los Ángeles y Talcahuano), <span class='num'>27 son emergentes</span>, <b>Arauco</b> queda estancada pese a liderar per cápita (<span class='num'>3.053,6 UF</span>) y <span class='num'>2 están en retroceso</span> (San Pedro de la Paz y Los Álamos).",
      "<span class='cue right'>▶ Gráfica der.</span> Si saltamos a la derecha, el <b>MADE</b> explica por qué: la barra azul (<b>efecto estructural</b>) muestra si sus rubros crecieron bien en la región, como en Concepción; la naranja (<b>efecto diferencial</b>) mide competitividad local, que es justo lo que dispara a Los Ángeles."
    ],
    simple: [
      ["Silva Lira (2×2)", "Cruza nivel de ventas/hab. (eje X, corte 564,6 UF) vs. crecimiento (eje Y, corte 1,48%): Dinámica (+,+), Emergente (-,+), Estancada (+,-), Retroceso (-,-)."],
      ["MADE (EE vs. ED)", "Efecto Estructural (azul) = ventaja por tener buenos rubros. Efecto Diferencial (naranjo) = desempeño propio/competitividad de la comuna."]
    ],
    bridge: "Ahora, ¿en qué rubros se especializa cada comuna? Pasemos a la Unidad 2."
  },
  {
    num: 4, sec: 50, tag: "Lámina 4 · Unidad 2: Espacio y Economía",
    title: "Especialización productiva marcada y división centro–periferia",
    paras: [
      "<span class='cue left'>◀ Gráfica izq.</span> Ahora miramos cómo se reparte la actividad en el espacio. A la izquierda cruzamos <b>Qr</b> abajo —qué tan concentrada está una comuna en pocos rubros, donde lidera <span class='num'>San Rosendo (0,705)</span>— con <b>CRr</b> arriba —cuánto cambió su mezcla productiva en la década, encabezado por <span class='num'>San Pedro de la Paz (0,757)</span>.",
      "<span class='cue right'>▶ Gráfica der.</span> Al pasar al mapa de calor de la derecha vemos el cociente <b>Qij</b>: cada cuadro sobre <span class='num'>1</span> indica especialización local. En rojo oscuro destacan enseñanza (<span class='num'>3,1</span>) y servicios en Concepción, transporte en Talcahuano (<span class='num'>2,1</span>) e industria en Arauco (<span class='num'>2,5</span>), frente al perfil agroforestal del interior, mostrando <b>economías de aglomeración</b> en el centro y costos de acceso en la periferia."
    ],
    simple: [
      ["Qr (Especialización)", "Va de 0 a 1: cerca de 0 = comuna diversificada parecida a la región; cerca de 1 = depende mucho de pocos rubros."],
      ["CRr (Reestructuración)", "Mide cuánto se movió la composición de rubros entre 2014 y 2024 (más alto = mayor cambio sectorial)."],
      ["Qij > 1 (Localización)", "Significa que ese rubro pesa más en la comuna que en el promedio regional → genera base exportadora."]
    ],
    bridge: "Con esa concentración a la vista, la pregunta lógica en la Unidad 3 es si las brechas se están cerrando."
  },
  {
    num: 5, sec: 55, tag: "Lámina 5 · Unidad 3: Disparidades y Convergencia",
    title: "Alta concentración (Gini 0,774) con señal de convergencia beta",
    paras: [
      "Con esa concentración a la vista, la Unidad 3 pregunta si las brechas se cierran.",
      "<span class='cue left'>◀ Gráfica izq.</span> A la izquierda vemos la <b>convergencia beta</b>: cruza el tamaño inicial en 2014 contra la tasa de crecimiento. La línea roja cae hacia la derecha (<span class='num'>β = -0,0169</span>; <span class='num'>p = 0,000</span>); ese signo negativo indica que las comunas más chicas crecieron porcentualmente más rápido, bajando además la dispersión <span class='num'>σ de 2,193 a 1,864</span>.",
      "<span class='cue right'>▶ Gráfica der.</span> Pero al saltar a la <b>Curva de Lorenz</b> a la derecha vemos la otra cara: cuanto más se curva lejos de la diagonal punteada, mayor desigualdad hay. El <b>Gini</b> bajó apenas de <span class='num'>0,798 a 0,774</span> (<span class='num'>Theil 1,224</span>) y <b>Hannah-Kay</b> (<span class='num'>6,59</span>) muestra que todo sigue operando como unos <span class='num'>6,6 polos</span>."
    ],
    simple: [
      ["Convergencia β vs. σ", "β negativo = las comunas más pequeñas crecen más rápido. σ bajando = la brecha real entre comunas se achica."],
      ["Gini y Lorenz", "Gini 0 = igualdad perfecta (diagonal); Gini 1 = una sola comuna tiene todo. 0,774 sigue siendo alta concentración."],
      ["Hannah-Kay (HK = 6,59)", "Traduce la concentración a 'número equivalente de polos': de 33 comunas, el peso económico equivale a 6,6 polos."]
    ],
    bridge: "¿Cómo pueden ganar escala las pymes fuera de esos 6 polos? La Unidad 4 lo analiza en terreno."
  },
  {
    num: 6, sec: 55, tag: "Lámina 6 · Unidad 4: Sistemas Productivos Locales",
    title: "Red forestal PymeMad: alta densidad (67,9%) y liderazgo compartido",
    paras: [
      "¿Cómo ganan escala las pymes fuera de esos polos? La Unidad 4 lo muestra en la red forestal <b>PymeMad</b>.",
      "<span class='cue left'>◀ Gráfica izq.</span> En el grafo de la izquierda vemos <span class='num'>8 actores</span> unidos por <span class='num'>19 vínculos activos</span>. Eso da una <b>densidad de 67,9%</b>: casi 7 de cada 10 conexiones posibles existen de verdad, reflejando cooperación horizontal sostenida.",
      "<span class='cue right'>▶ Gráfica der.</span> Si pasamos a las barras de <b>centralidad</b> a la derecha, el <b>gradiente de concentración</b> es moderado (<span class='num'>23,8%</span>): el liderazgo se reparte entre el Gremio PymeMad y Remanufactura/CLT (<span class='num'>6 vínculos</span> cada uno), sin depender de una sola gran empresa ancla. Según <b>CEPAL</b>, el reto es <b>escalamiento funcional</b> hacia remanufactura y madera estructural <span class='num'>CLT</span>."
    ],
    simple: [
      ["Densidad (D = 67,9%)", "Vínculos existentes divididos por todos los vínculos posibles: mientras más alta, mayor tejido y confianza en la red."],
      ["Gradiente de Concentración (23,8%)", "Mide si un solo actor acapara todo el poder. 23,8% es sano: liderazgo compartido y menos vulnerabilidad."],
      ["Escalamiento funcional (CEPAL)", "Dejar de vender solo madera aserrada básica para pasar a mayor valor agregado (remanufactura y CLT)."]
    ],
    bridge: "Pero el tejido productivo necesita ciudades y caminos que lo sostengan; eso revisamos en la Unidad 5."
  },
  {
    num: 7, sec: 55, tag: "Lámina 7 · Unidad 5: Ordenamiento Territorial",
    title: "Sistema urbano bicéntrico pero con 89,6% de aislamiento vial promedio",
    paras: [
      "En la Unidad 5 evaluamos el soporte urbano y vial. El índice de primacía <span class='num'>IP4 da 0,445</span>, clasificando al sistema urbano como <b>muy disperso</b>: no manda una sola ciudad.",
      "<span class='cue left'>◀ Gráfica izq.</span> A la izquierda, la matriz de <b>Rondinelli</b> mide cuántos servicios productivos clave —bancos, SII, Sercotec, CORFO— reúne cada ciudad. Arriba a la derecha empatan dos polos: <span class='num'>Concepción y Los Ángeles</span> con <span class='num'>176,9 puntos</span>, muy lejos del resto.",
      "<span class='cue right'>▶ Gráfica der.</span> Y al saltar a las barras de la derecha vemos el <b>aislamiento vial</b>: el porcentaje de comunas sin ruta pavimentada directa. El promedio llega a <span class='num'>89,6%</span>: arriba en verde lidera <span class='num'>Los Ángeles (68,8%)</span>, mientras abajo en rojo <span class='num'>Alto Biobío y Tomé</span> alcanzan <span class='num'>96,9%</span>."
    ],
    simple: [
      ["Primacía IP4 (0,445)", "Compara la población de la ciudad #1 contra la suma de #2 + #3 + #4. Al ser bajo (0,445), no hay macrocefalia única."],
      ["Rondinelli (176,9 pts)", "Pondera servicios raros con más puntaje: mide jerarquía funcional real y confirma el Biobío bicéntrico."],
      ["Aislamiento vial (89,6%)", "Porcentaje de pares comunales sin conexión directa asfaltada (0 = conectado, 1 = desconectado)."]
    ],
    bridge: "¿Cómo se refleja toda esta foto económica y vial en el bienestar real de las personas? Lo mide la Unidad 6."
  },
  {
    num: 8, sec: 60, tag: "Lámina 8 · Unidad 6: Desarrollo Económico (CRITIC)",
    title: "CRITIC (2017–2024): Salud concentra 40,5% del peso y se cierran brechas",
    paras: [
      "Finalmente, la Unidad 6 integra <span class='num'>4 dimensiones</span> y <span class='num'>10 variables oficiales</span> en el índice <b>CRITIC</b>, normalizado sobre base fija <span class='num'>2017</span> para medir avances reales.",
      "<span class='cue left'>◀ Gráfica izq.</span> En las columnas de la izquierda comparamos tres ponderaciones. <b>CRITIC</b> asigna pesos objetivos dando más importancia a las dimensiones con mayor variabilidad y menor redundancia: por eso <span class='num'>Salud</span> concentra <span class='num'>40,5%</span> del peso y <span class='num'>Gestión Fiscal 26,1%</span>.",
      "<span class='cue right'>▶ Gráfica der.</span> Al pasar a la gráfica de la derecha vemos su <b>convergencia beta</b>: el promedio regional saltó de <span class='num'>34,9 a 49,2 puntos</span> —lidera <span class='num'>Concepción (70,1)</span> y cierra <span class='num'>Tirúa (32,0)</span>—. La recta roja cae con fuerza (<span class='num'>β = -0,0773</span>; <span class='num'>R² = 0,624</span>) y el CV bajó de <span class='num'>0,303 a 0,191</span>: aquí las brechas sí se están cerrando."
    ],
    simple: [
      ["Método CRITIC", "Pondera sin sesgo humano: una dimensión pesa más si tiene mucha dispersión entre comunas y aporta información distinta (baja correlación)."],
      ["Base fija 2017 (0–100)", "Fijar los mínimos/máximos de 2017 permite comparar 2017 vs. 2024 con la misma regla y ver progreso absoluto real."],
      ["CV cayendo (0,303 → 0,191)", "Coeficiente de variación menor = comunas más parejas en desarrollo multidimensional."]
    ],
    bridge: "Con las seis unidades conectadas, cerramos el diagnóstico en tres ideas clave."
  },
  {
    num: 9, sec: 40, tag: "Lámina 9 · Síntesis del Diagnóstico",
    title: "Un mismo diagnóstico: bicentralidad, concentración y brecha vial",
    paras: [
      "Juntando las seis unidades, el diagnóstico converge en una sola idea: el Biobío es <b>bicéntrico</b> —Gran Concepción y Los Ángeles— frente a casi <span class='num'>90% de aislamiento vial</span> en la periferia y cordillera.",
      "Las ventas siguen concentradas (<span class='num'>Gini 0,774</span> y <span class='num'>6,6 polos</span>), pero el desarrollo multidimensional mejora ampliamente en <b>CRITIC</b> (<span class='num'>34,9 a 49,2 pts</span>) y <b>PymeMad</b> prueba que asociarse permite competir mejor.",
      "La alerta central es que las comunas con menor competitividad local coinciden exactamente con mayor aislamiento vial y menores puntajes en salud y gestión fiscal."
    ],
    simple: [
      ["Clímax de la exposición", "Aquí demuestras integración: las 6 unidades no se contradicen, se refuerzan apuntando a los mismos territorios rezagados."]
    ],
    bridge: "Y frente a ese diagnóstico integrado, proponemos cuatro líneas concretas de acción."
  },
  {
    num: 10, sec: 55, tag: "Lámina 10 · Propuestas y Cierre",
    title: "Cuatro ejes de intervención con actores públicos y privados",
    paras: [
      "Para cerrar, proponemos cuatro ejes concretos con responsables claros:",
      "<b>Primero</b>, fomento productivo y proveedores locales para las <span class='num'>27 comunas emergentes</span> y las rezagadas, con <span class='num'>GORE Biobío (FNDR), CORFO, SERCOTEC y municipios</span>.",
      "<b>Segundo</b>, escalamiento forestal hacia remanufactura, certificación <span class='num'>CLT</span> y compras conjuntas de trozas, articulando a <span class='num'>PymeMad, INFOR, universidades y CORFO</span>.",
      "<b>Tercero</b>, usar el <b>PROT</b> para pavimentar rutas donde el aislamiento supera el <span class='num'>90%</span> —como Alto Biobío y Arauco— y descentralizar servicios, junto a <span class='num'>MOP, GORE, SUBDERE y MINVU</span>.",
      "<b>Y cuarto</b>, focalizar inversión en Salud y gestión municipal donde CRITIC marca mayor rezago, como <span class='num'>Tirúa (32,0 puntos)</span>, midiendo avances en cada censo con <span class='num'>GORE, SUBDERE, MDSF y MINSAL</span>. Muchas gracias, quedamos atentos a sus preguntas."
    ],
    simple: [
      ["Cierre impecable", "Cada propuesta responde a una unidad específica (U1-U2 → Fomento; U4 → CLT; U5 → PROT vial; U6 → CRITIC en Tirúa) y nombra al actor que financia y ejecuta."]
    ],
    bridge: "Listo (8:00). Si el profesor pregunta por un dato o fórmula, usa los botones blancos al pie de cada lámina para abrir la pestaña exacta en Excel."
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

  const simpleHtml = (s.simple && s.simple.length) ? `
    <div class="simple-box">
      <div class="simple-hd">💡 En simple, ¿qué significa cada cosa aquí?</div>
      <div class="simple-list">
        ${s.simple.map(([k, v]) => `<div class="simple-item"><b>${k}:</b> ${v}</div>`).join("")}
      </div>
    </div>` : "";

  const card = document.createElement("article");
  card.className = "card" + (idx === 0 ? " active" : "");
  card.id = "slide-" + idx;
  card.innerHTML = `
    <div class="card-hd">
      <span class="sl-tag">${s.tag}</span>
      <span class="sl-time">⏱ ${s.sec}s · ${ini} – ${fin}</span>
    </div>
    <h2 class="sl-title">${s.title}</h2>
    <div class="script">${s.paras.map(p => `<p>${p}</p>`).join("")}</div>
    ${simpleHtml}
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

  document.getElementById("bar-global").style.width = Math.min(100, (elapsedGlobal / TOTAL_SEC) * 100) + "%";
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
document.getElementById("btn-simple").onclick = () => {
  document.body.classList.toggle("hide-simple");
  document.getElementById("btn-simple").classList.toggle("on", !document.body.classList.contains("hide-simple"));
};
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

# 2) Asegurar botón 'Guía 8 min' en Portada (L1) y Cierre (L10) apuntando al HTML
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

# 3) Respaldar en GitHub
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
            subprocess.run(["git", "-C", rp, "commit", "-m", "Defensa Biobio: guia HTML natural y explicativa con saltos entre graficas y conceptos simples"], check=True)
            subprocess.run(["git", "-C", rp, "push", "origin", "main"], check=True)
            print("[3/3 GITHUB OK] Push completado.")
        break
