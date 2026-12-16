#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
motor_entrenador_visual.py — MOTOR REUTILIZABLE DE ENTRENADOR VISUAL HTML PARA TODOS LOS REPOS ULAGOS
"""

import base64
import io
import json
import os
import zipfile
from PIL import Image


def imagen_a_b64(src, max_w=1100):
    if src is None:
        return ""
    if isinstance(src, str):
        if src.startswith("data:image/"):
            return src
        if not os.path.exists(src):
            return ""
        im = Image.open(src).convert("RGB")
    elif isinstance(src, (bytes, bytearray)):
        im = Image.open(io.BytesIO(src)).convert("RGB")
    else:
        im = src.convert("RGB")
    if im.width > max_w:
        nh = int(round(im.height * (max_w / im.width)))
        im = im.resize((max_w, nh), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=84, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def extraer_imagenes_pptx(ruta_pptx_o_zip, max_w=1100):
    imgs = {}
    if not ruta_pptx_o_zip or not os.path.exists(ruta_pptx_o_zip):
        return imgs
    try:
        from pptx import Presentation
        if ruta_pptx_o_zip.lower().endswith(".zip"):
            with zipfile.ZipFile(ruta_pptx_o_zip, "r") as zf:
                pn = next((n for n in zf.namelist() if n.lower().endswith(".pptx")), None)
                if not pn:
                    return imgs
                prs = Presentation(io.BytesIO(zf.read(pn)))
        else:
            prs = Presentation(ruta_pptx_o_zip)
        for idx, sl in enumerate(prs.slides, 1):
            for sh in sl.shapes:
                if sh.shape_type == 13:
                    imgs[idx] = imagen_a_b64(sh.image.blob, max_w=max_w)
                    break
    except Exception:
        pass
    return imgs


def subir_a_dropbox(ruta_local, ruta_dbx):
    env_p = os.path.expanduser("~/.env")
    if not os.path.exists(env_p) or not os.path.exists(ruta_local):
        return False
    try:
        import dropbox
        env = dict(
            l.strip().replace('"', "").split("=", 1)
            for l in open(env_p, encoding="utf-8")
            if "=" in l and not l.strip().startswith("#")
        )
        dbx = dropbox.Dropbox(
            app_key=env["DROPBOX_APP_KEY"],
            app_secret=env["DROPBOX_APP_SECRET"],
            oauth2_refresh_token=env["DROPBOX_REFRESH_TOKEN"],
            timeout=60,
        )
        dbx.files_upload(open(ruta_local, "rb").read(), ruta_dbx, mode=dropbox.files.WriteMode.overwrite)
        print(f"  [DROPBOX OK] {ruta_dbx}")
        return True
    except Exception as exc:
        print(f"  [AVISO DROPBOX] {exc}")
        return False


def compilar_html_entrenador(
    ruta_salida,
    titulo,
    subtitulo,
    duracion_seg,
    expositores,
    slides_data,
    qa_data,
    flashcards_data,
    resumen_cards,
    storage_key="ulagos_def_v1",
    aviso_intermedio_seg=None,
    tab5_extra_html="",
    tab5_extra_js="",
    tab5_label="5. Resumen 1 Vista",
):
    sl_json = json.dumps(slides_data, ensure_ascii=False)
    qa_json = json.dumps(qa_data, ensure_ascii=False)
    fc_json = json.dumps(flashcards_data, ensure_ascii=False)
    exp_json = json.dumps(expositores, ensure_ascii=False)

    cats = []
    for q in qa_data:
        if q.get("cat") and q["cat"] not in cats:
            cats.append(q["cat"])
    cat_btns = '<button class="btn bp" onclick="fQ(\'Todas\',this)">Todas (' + str(len(qa_data)) + ')</button>' + "".join(
        f'<button class="btn" onclick="fQ({json.dumps(c, ensure_ascii=False)},this)">{c}</button>' for c in cats
    )

    colores_borde = ["var(--blue)", "var(--teal)", "var(--amb)", "#7C3AED"]
    resumen_html = '<div class="g2">' + "".join(
        f'<div class="sum" style="border-top-color:{colores_borde[i % len(colores_borde)]}"><h3>{c["titulo"]}</h3>'
        + "".join(f'<div class="sr"><span>{k}</span><span class="sv">{v}</span></div>' for k, v in c["filas"])
        + "</div>"
        for i, c in enumerate(resumen_cards)
    ) + "</div>" + tab5_extra_html

    mm = str(duracion_seg // 60).zfill(2)
    ss = str(duracion_seg % 60).zfill(2)
    av_js = "null" if aviso_intermedio_seg is None else str(int(aviso_intermedio_seg))

    html = """<!DOCTYPE html>
<html lang="es"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>__TITULO__</title>
<style>
:root{--navy:#0F294A;--blue:#00549F;--bl:#EFF6FF;--teal:#0F766E;--tl:#F0FDF4;--amb:#D97706;--al:#FFFBEB;--red:#DC2626;--sd:#0F172A;--sm:#475569;--bd:#CBD5E1;--bg:#F1F5F9;--wh:#FFF}
*{box-sizing:border-box;margin:0;padding:0}body{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Calibri,Arial,sans-serif;background:var(--bg);color:var(--sd);line-height:1.58;padding-bottom:50px}
.top{background:linear-gradient(135deg,var(--navy),var(--blue));color:#fff;padding:14px 16px;border-bottom:4px solid var(--amb);position:sticky;top:0;z-index:60;box-shadow:0 3px 12px rgba(15,41,74,.2)}
.top-in{max-width:1120px;margin:0 auto;display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:10px}
.top h1{font-size:1.06rem;font-weight:800}.top-sub{font-size:.78rem;color:#DBEAFE}
.tmr-pill{display:flex;align-items:center;gap:8px;background:rgba(255,255,255,.13);border:1px solid rgba(255,255,255,.28);padding:5px 11px;border-radius:999px}
.tmr-num{font-family:Consolas,monospace;font-size:1.25rem;font-weight:900;color:#FEF08A;min-width:58px;text-align:center}.tmr-num.w{color:#FDBA74}.tmr-num.d{color:#FCA5A5}
.tbtn{border:none;background:rgba(255,255,255,.2);color:#fff;padding:4px 9px;border-radius:999px;font-size:.74rem;font-weight:800;cursor:pointer}.tbtn:hover{background:rgba(255,255,255,.35)}
.wrap{max-width:1120px;margin:14px auto 0;padding:0 12px}
.tabs{display:grid;grid-template-columns:repeat(5,1fr);gap:6px;margin-bottom:14px}@media(max-width:760px){.tabs{grid-template-columns:repeat(2,1fr)}}
.tab{border:1.5px solid var(--bd);background:#fff;color:var(--sd);padding:9px 8px;border-radius:9px;font-size:.8rem;font-weight:800;cursor:pointer}.tab.on{background:var(--navy);color:#fff;border-color:var(--navy)}
.pan{display:none}.pan.on{display:block}
.stage-bar{background:#fff;border:1px solid var(--bd);border-radius:10px;padding:10px 14px;margin-bottom:12px;display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:8px}
.nav-pills{display:flex;gap:5px;flex-wrap:wrap;align-items:center}
.dot{width:28px;height:28px;border-radius:7px;border:1px solid var(--bd);background:#F8FAFC;font-size:.76rem;font-weight:800;cursor:pointer;color:var(--sd)}.dot.cur{background:var(--blue);color:#fff;border-color:var(--blue)}.dot.ok{background:#DCFCE7;border-color:#10B981;color:#065F46}.dot.cur.ok{background:var(--teal);color:#fff;border-color:var(--teal)}
.stage{display:grid;grid-template-columns:1.12fr 1fr;gap:14px;align-items:start}@media(max-width:880px){.stage{grid-template-columns:1fr}}
.vis-card{background:#fff;border:1.5px solid var(--bd);border-radius:12px;overflow:hidden;box-shadow:0 2px 8px rgba(15,23,42,.05)}
.vis-head{background:#F8FAFC;padding:10px 14px;border-bottom:1px solid #E2E8F0;display:flex;justify-content:space-between;align-items:center;gap:8px}
.vis-etq{font-size:.76rem;font-weight:800;color:var(--blue);text-transform:uppercase}.vis-tit{font-size:1rem;font-weight:800;color:var(--navy);margin-top:2px}
.vis-img-wrap{padding:10px;background:#fff;text-align:center;border-bottom:1px solid #E2E8F0}.vis-img{max-width:100%;height:auto;border-radius:6px;cursor:zoom-in;border:1px solid #E2E8F0}
.senala-box{background:var(--al);border-top:1px solid #FDE68A;padding:10px 14px;font-size:.86rem;color:#78350F}.senala-box b{color:#92400E}
.mini-grid{display:grid;gap:8px;padding:14px;background:#F8FAFC}.mini-grid.g1{grid-template-columns:1fr}.mini-grid.g2{grid-template-columns:repeat(2,1fr)}.mini-grid.g3{grid-template-columns:repeat(3,1fr)}@media(max-width:600px){.mini-grid.g2,.mini-grid.g3{grid-template-columns:1fr}}
.mbox{background:#fff;border:1.5px solid var(--bd);border-top:4px solid var(--blue);border-radius:8px;padding:10px;font-size:.82rem;text-align:left}.mbox.accent{border-top-color:var(--teal);background:var(--tl)}
.speak-card{background:#fff;border:1.5px solid var(--bd);border-radius:12px;padding:16px;box-shadow:0 2px 8px rgba(15,23,42,.05)}
.speak-hdr{display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;flex-wrap:wrap;gap:6px}
.sec-tag{background:var(--bl);color:var(--blue);font-family:Consolas,monospace;font-size:.78rem;font-weight:800;padding:3px 10px;border-radius:999px;border:1px solid #BFDBFE}
.who-tag{background:#F3E8FF;color:#6B21A8;font-size:.74rem;font-weight:800;padding:2px 8px;border-radius:999px;border:1px solid #D8B4FE;margin-left:5px}
.hablado p{font-size:1.01rem;color:var(--sd);margin-bottom:11px;padding-left:11px;border-left:3.5px solid var(--blue)}.hablado p b{color:var(--navy)}
.blind-on .hablado{filter:blur(6px);cursor:pointer;user-select:none}.blind-on .hablado.pk{filter:none}
.puente{background:var(--tl);border:1px solid #A7F3D0;border-radius:8px;padding:9px 12px;font-size:.86rem;color:#065F46;margin-top:6px}
.btn{border:1px solid var(--bd);background:#fff;color:var(--sd);padding:7px 13px;border-radius:8px;font-size:.8rem;font-weight:800;cursor:pointer}.bp{background:var(--blue);color:#fff;border-color:var(--blue)}.bt{background:var(--teal);color:#fff;border-color:var(--teal)}.ba{background:var(--amb);color:#fff;border-color:var(--amb)}
.list-item{background:#fff;border:1.5px solid var(--bd);border-radius:11px;padding:14px;margin-bottom:12px;display:grid;grid-template-columns:280px 1fr;gap:14px;align-items:start}@media(max-width:740px){.list-item{grid-template-columns:1fr}}
.list-thumb{width:100%;border-radius:7px;border:1px solid #E2E8F0;cursor:zoom-in}
.rbox{background:linear-gradient(135deg,#0F294A,#1E3A8A);color:#fff;border-radius:11px;padding:16px;margin-bottom:14px;text-align:center}.rnm{font-size:1.45rem;font-weight:900;color:#FDE047;margin:8px 0;min-height:34px}
.qc{background:#fff;border:1.5px solid var(--bd);border-left:4px solid var(--teal);border-radius:10px;padding:12px 14px;margin-bottom:10px}.qt{display:inline-block;font-size:.72rem;font-weight:800;text-transform:uppercase;color:var(--blue);background:var(--bl);padding:2px 8px;border-radius:99px;margin-bottom:5px}.qq{font-size:.94rem;font-weight:800;color:var(--navy);margin-bottom:8px}.qa{display:none;margin-top:8px;padding:10px 12px;background:var(--tl);border:1px solid #A7F3D0;border-radius:7px;font-size:.88rem;color:#064E3B}.qa.op{display:block}
.fg{display:grid;grid-template-columns:repeat(auto-fill,minmax(265px,1fr));gap:10px}.fc{background:#fff;border:1.5px solid var(--bd);border-top:4px solid var(--blue);border-radius:10px;padding:14px;cursor:pointer;min-height:126px;display:flex;flex-direction:column;justify-content:space-between}.fc.fl{background:var(--navy);color:#fff;border-top-color:var(--amb)}.ff{font-size:.9rem;font-weight:800;color:var(--navy)}.fc.fl .ff{display:none}.fb{display:none;font-size:.88rem}.fc.fl .fb{display:block}.fh{font-size:.72rem;color:var(--sm);margin-top:10px;font-weight:700}.fc.fl .fh{color:#FDE047}
.g2{display:grid;grid-template-columns:repeat(2,1fr);gap:10px;margin-bottom:12px}@media(max-width:720px){.g2{grid-template-columns:1fr}}.sum{background:#fff;border:1px solid var(--bd);border-top:4px solid var(--navy);border-radius:10px;padding:12px 14px;font-size:.85rem}.sum h3{font-size:.94rem;color:var(--navy);margin-bottom:8px}.sr{display:flex;justify-content:space-between;gap:8px;padding:4px 0;border-bottom:1px dashed #E2E8F0}.sr:last-child{border-bottom:none}.sv{font-family:Consolas,monospace;font-weight:800;color:var(--blue);text-align:right}
.sim-box{background:#fff;border:1.5px solid var(--bd);border-radius:10px;padding:14px;margin-top:12px}.sg{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-bottom:10px}@media(max-width:720px){.sg{grid-template-columns:1fr}}
.ig label{display:block;font-size:.75rem;font-weight:800;color:var(--sm);margin-bottom:3px}.ig input,.ig select{width:100%;padding:7px 9px;border:1.3px solid var(--bd);border-radius:7px;font-family:Consolas,monospace;font-size:.86rem;font-weight:700}
table.cmp-tbl{width:100%;border-collapse:collapse;font-size:.82rem;margin-top:6px}table.cmp-tbl th,table.cmp-tbl td{padding:7px 8px;border:1px solid #E2E8F0;text-align:right}table.cmp-tbl th{background:var(--navy);color:#fff;text-align:center}table.cmp-tbl td:first-child{text-align:left;font-weight:800;color:var(--navy)}tr.best td{background:#DCFCE7!important;font-weight:800;color:#065F46}
.modal{display:none;position:fixed;inset:0;background:rgba(15,23,42,.88);z-index:200;align-items:center;justify-content:center;padding:16px;cursor:zoom-out}.modal.op{display:flex}.modal img{max-width:96vw;max-height:92vh;border-radius:8px;background:#fff}
</style></head><body>
<div class="top"><div class="top-in"><div><h1>__TITULO__</h1><div class="top-sub">__SUBTITULO__</div></div>
<div class="tmr-pill"><span id="tmr" class="tmr-num">__MM__:__SS__</span><button class="tbtn" onclick="sT()">▶</button><button class="tbtn" onclick="pT()">⏸</button><button class="tbtn" onclick="rT()">↺</button><button id="bb" class="tbtn" onclick="tB()">👁️ Ciego: OFF</button></div></div></div>
<div class="wrap">
<div class="tabs">
<button class="tab on" onclick="oT('p-pres',this)">1. Ensayo Visual (1 a 1)</button>
<button class="tab" onclick="oT('p-list',this)">2. Guion Completo (__NSL__)</button>
<button class="tab" onclick="oT('p-qa',this)">3. Sorteo + Preguntas</button>
<button class="tab" onclick="oT('p-fc',this)">4. Flashcards Cifras</button>
<button class="tab" onclick="oT('p-map',this)">__TAB5_LABEL__</button>
</div>
<div id="p-pres" class="pan on"><div class="stage-bar"><div class="nav-pills" id="dots"></div><div class="nav-pills"><button class="btn" onclick="go(-1)">◀ Anterior</button><button class="btn bp" onclick="go(1)">Siguiente ▶</button></div></div><div id="stage" class="stage"></div></div>
<div id="p-list" class="pan"><div id="full-list"></div></div>
<div id="p-qa" class="pan"><div class="rbox"><div style="font-size:.8rem;color:#DBEAFE;font-weight:700;">SIMULADOR DE SALA — SORTEO DE EXPOSITOR Y PREGUNTAS DE COMISIÓN</div><div id="ro" class="rnm">Presiona para sortear</div><div class="nav-pills" style="justify-content:center;"><button class="btn ba" onclick="spin()">🎲 Sortear Expositor</button><button class="btn bt" onclick="rq()">🎯 Sortear 1 Pregunta</button></div></div><div id="rqs"></div><div class="nav-pills" style="margin-bottom:10px;">__CAT_BTNS__</div><div id="qc"></div></div>
<div id="p-fc" class="pan"><div id="fc" class="fg"></div></div>
<div id="p-map" class="pan">__RESUMEN_HTML__</div>
</div>
<div id="modal" class="modal" onclick="this.classList.remove('op')"><img id="mimg" src=""></div>
<script>
const SL = __SL_JSON__;
const QA = __QA_JSON__;
const FC = __FC_JSON__;
const EXPS = __EXP_JSON__;
const DUR = __DUR__;
const AV_MID = __AV_MID__;
const SKEY = "__SKEY__";
let cur=0,dn=new Set(JSON.parse(localStorage.getItem(SKEY)||"[]")),bl=false,sec=DUR,iv=null;
function zoomImg(s){document.getElementById("mimg").src=s;document.getElementById("modal").classList.add("op");}
function renderDots(){document.getElementById("dots").innerHTML=SL.map((s,i)=>`<button class="dot ${i===cur?'cur':''} ${dn.has(s.n)?'ok':''}" onclick="jump(${i})" title="${s.etq}">${s.n}</button>`).join("");}
function renderStage(){const s=SL[cur],ok=dn.has(s.n);const vis=s.img?`<div class="vis-img-wrap"><img class="vis-img" src="${s.img}" onclick="zoomImg(this.src)" title="Toca para agrandar"></div>`:(s.mini_html||"");const who=s.who?`<span class="who-tag">${s.who}</span>`:"";document.getElementById("stage").innerHTML=`<div class="vis-card"><div class="vis-head"><div><div class="vis-etq">${s.etq}${who}</div><div class="vis-tit">${s.tit}</div></div><span class="sec-tag">⏱ ${s.sec}s</span></div>${vis}<div class="senala-box"><b>👉 Qué señalar en pantalla:</b> ${s.senala}</div></div><div class="speak-card ${bl?'blind-on':''}"><div class="speak-hdr"><strong style="color:var(--navy);font-size:.95rem;">🎤 Qué decir en voz alta (fluido)</strong><button class="btn ${ok?'bt':''}" onclick="tD(${s.n})">${ok?'✓ Dominada':'Marcar dominada'}</button></div><div class="hablado" onclick="this.classList.toggle('pk')">${s.hablado.map(p=>`<p>${p}</p>`).join("")}</div><div class="puente"><b>➡ Enlace a la siguiente:</b> ${s.puente}</div></div>`;renderDots();}
function renderList(){document.getElementById("full-list").innerHTML=SL.map(s=>{const who=s.who?`<span class="who-tag">${s.who}</span>`:"";return `<div class="list-item"><div><div class="vis-etq">${s.etq} · ⏱ ${s.sec}s${who}</div><div style="font-weight:800;color:var(--navy);margin:3px 0 8px;font-size:.9rem;">${s.tit}</div>${s.img?`<img class="list-thumb" src="${s.img}" onclick="zoomImg(this.src)">`:(s.mini_html||"")}</div><div><div class="senala-box" style="border-radius:7px;margin-bottom:9px;"><b>👉 En pantalla:</b> ${s.senala}</div><div class="hablado">${s.hablado.map(p=>`<p style="font-size:.92rem;">${p}</p>`).join("")}</div><div class="puente"><b>➡ Siguiente:</b> ${s.puente}</div></div></div>`;}).join("");}
function jump(i){cur=Math.max(0,Math.min(SL.length-1,i));renderStage();}function go(d){jump(cur+d);}
function tD(n){dn.has(n)?dn.delete(n):dn.add(n);localStorage.setItem(SKEY,JSON.stringify([...dn]));renderStage();}
function tB(){bl=!bl;document.getElementById("bb").textContent=bl?"👁️ Ciego: ON":"👁️ Ciego: OFF";renderStage();}
document.addEventListener("keydown",e=>{if(!document.getElementById("p-pres").classList.contains("on"))return;if(e.key==="ArrowRight")go(1);if(e.key==="ArrowLeft")go(-1);});
function rQ(c="Todas"){const l=c==="Todas"?QA:QA.filter(x=>x.cat===c);document.getElementById("qc").innerHTML=l.map((q,i)=>`<div class="qc"><span class="qt">${q.cat}</span><div class="qq">${q.q}</div><button class="btn bt" onclick="tA('a${i}',this)">Ver respuesta (20 seg)</button><div id="a${i}" class="qa">${q.a}</div></div>`).join("");}
function fQ(c,b){b.parentElement.querySelectorAll(".btn").forEach(x=>x.classList.remove("bp"));b.classList.add("bp");rQ(c);}
function tA(id,b){const o=document.getElementById(id).classList.toggle("op");b.textContent=o?"Ocultar":"Ver respuesta (20 seg)";}
function spin(){const o=document.getElementById("ro");let k=0,si=setInterval(()=>{o.textContent="🎲 "+EXPS[k%EXPS.length]+"...";if(++k>12){clearInterval(si);o.textContent="🎤 PRESENTA: "+EXPS[Math.floor(Math.random()*EXPS.length)].toUpperCase();}},70);}
function rq(){const q=QA[Math.floor(Math.random()*QA.length)];document.getElementById("rqs").innerHTML=`<div class="qc" style="border-left-color:var(--amb);background:var(--al)"><span class="qt">${q.cat}</span><div class="qq">${q.q}</div><button class="btn ba" onclick="tA('ar',this)">Revelar respuesta</button><div id="ar" class="qa">${q.a}</div></div>`;}
function rF(){document.getElementById("fc").innerHTML=FC.map((f,i)=>`<div class="fc" onclick="this.classList.toggle('fl')"><div class="ff">${i+1}. ${f[0]}</div><div class="fb"><b>Respuesta exacta:</b><br>${f[1]}</div><div class="fh">Toca para voltear ↻</div></div>`).join("");}
function oT(id,b){document.querySelectorAll(".pan").forEach(p=>p.classList.remove("on"));document.querySelectorAll(".tab").forEach(x=>x.classList.remove("on"));document.getElementById(id).classList.add("on");b.classList.add("on");}
function beep(f=880){try{const c=new(window.AudioContext||window.webkitAudioContext)(),o=c.createOscillator();o.frequency.value=f;o.connect(c.destination);o.start();setTimeout(()=>{o.stop();c.close();},300);}catch(e){}}
function pTm(){const el=document.getElementById("tmr");el.textContent=`${String(Math.floor(sec/60)).padStart(2,"0")}:${String(sec%60).padStart(2,"0")}`;el.className="tmr-num"+(sec<=60?" d":sec<=120?" w":"");}
function sT(){if(iv)return;iv=setInterval(()=>{if(sec>0){sec--;pTm();if(AV_MID&&sec===AV_MID)beep(700);if(sec===60)beep(820);if(sec===0){beep(980);pT();}}},1000);}
function pT(){clearInterval(iv);iv=null;}function rT(){pT();sec=DUR;pTm();}
renderStage();renderList();rQ();rF();pTm();
__TAB5_EXTRA_JS__
</script></body></html>"""

    for k, v in {
        "__TITULO__": titulo, "__SUBTITULO__": subtitulo, "__MM__": mm, "__SS__": ss,
        "__NSL__": str(len(slides_data)), "__TAB5_LABEL__": tab5_label, "__CAT_BTNS__": cat_btns,
        "__RESUMEN_HTML__": resumen_html, "__SL_JSON__": sl_json, "__QA_JSON__": qa_json,
        "__FC_JSON__": fc_json, "__EXP_JSON__": exp_json, "__DUR__": str(int(duracion_seg)),
        "__AV_MID__": av_js, "__SKEY__": storage_key, "__TAB5_EXTRA_JS__": tab5_extra_js,
    }.items():
        html = html.replace(k, v)

    os.makedirs(os.path.dirname(os.path.abspath(ruta_salida)), exist_ok=True)
    open(ruta_salida, "w", encoding="utf-8").write(html)
    print(f"  [OK] Entrenador visual: {ruta_salida} ({os.path.getsize(ruta_salida)/1024:.1f} KB)")
    return ruta_salida
