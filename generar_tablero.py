#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Genera el HTML del tablero Monitor Escolar a partir de los datos del portal.

Lee datos/mensajes_reales.json, clasifica cada mensaje (tarea/pago/evento/aviso)
y escribe salida/tablero.html.

    python3 generar_tablero.py
"""
import json
import datetime
import html
from pathlib import Path
from clasificar import clasificar, es_accionable, ETIQUETAS

BASE = Path(__file__).resolve().parent
ENTRADA_REAL = BASE / "datos" / "mensajes_reales.json"
ENTRADA_EJEMPLO = BASE / "datos" / "ejemplo.json"
# Usa los datos reales si existen; si no, los de ejemplo (para una demo).
ENTRADA = ENTRADA_REAL if ENTRADA_REAL.exists() else ENTRADA_EJEMPLO
SALIDA = BASE / "salida" / "tablero.html"
HOY = datetime.datetime(2026, 12, 2, 7, 0)


def parse_fecha(f: str) -> datetime.datetime:
    for fmt in ("%d/%m/%Y %H:%M", "%d/%m/%Y"):
        try:
            return datetime.datetime.strptime(f.strip(), fmt)
        except ValueError:
            continue
    return datetime.datetime.min


def dias_desde(f: str) -> int:
    d = parse_fecha(f)
    return (HOY - d).days if d != datetime.datetime.min else 9999


def esc(s):
    return html.escape(s or "", quote=True)


def construir():
    datos = json.loads(ENTRADA.read_text(encoding="utf-8"))
    hijos = datos["hijos"]

    filas = []
    for h in hijos:
        for m in h["mensajes"]:
            cat = clasificar(m["ttl"])
            dd = dias_desde(m["fecha"])
            reciente = dd <= 20
            filas.append({
                "kid": h["kid"],
                "nombre": h["nombre"].split()[0],
                "ttl": m["ttl"],
                "who": m["who"],
                "fecha": m["fecha"].split(" ")[0],
                "cat": cat,
                "catNombre": ETIQUETAS[cat]["nombre"],
                "catIco": ETIQUETAS[cat]["ico"],
                "accionable": es_accionable(cat),
                "reciente": reciente,
                "dias": dd,
                "leido": m.get("leido"),
            })

    filas.sort(key=lambda a: parse_fecha_full(a), reverse=True)

    # Conteos para el resumen
    def cuenta(pred):
        return sum(1 for f in filas if pred(f))

    resumen = {
        "tareas": cuenta(lambda f: f["cat"] == "tarea" and f["reciente"]),
        "pagos": cuenta(lambda f: f["cat"] == "pago" and f["reciente"]),
        "eventos": cuenta(lambda f: f["cat"] == "evento" and f["reciente"]),
        "avisos": cuenta(lambda f: f["cat"] == "aviso" and f["reciente"]),
    }
    por_hijo = {
        "andres": cuenta(lambda f: f["kid"] == "andres" and f["accionable"] and f["reciente"]),
        "lucas": cuenta(lambda f: f["kid"] == "lucas" and f["accionable"] and f["reciente"]),
    }
    accionables_total = por_hijo["andres"] + por_hijo["lucas"]

    datos_js = json.dumps({"filas": filas}, ensure_ascii=False)

    out = PLANTILLA
    out = out.replace("/*__DATOS__*/", datos_js)
    out = out.replace("__FECHA_REV__", HOY.strftime("%d/%m/%Y · %H:%M"))
    out = out.replace("__R_TAREAS__", str(resumen["tareas"]))
    out = out.replace("__R_PAGOS__", str(resumen["pagos"]))
    out = out.replace("__R_EVENTOS__", str(resumen["eventos"]))
    out = out.replace("__R_AVISOS__", str(resumen["avisos"]))
    out = out.replace("__N_ANDRES__", str(por_hijo["andres"]))
    out = out.replace("__N_LUCAS__", str(por_hijo["lucas"]))
    out = out.replace("__N_TODOS__", str(accionables_total))

    SALIDA.write_text(out, encoding="utf-8")
    print(f"Generado: {SALIDA}")
    print(f"  Recientes -> tareas {resumen['tareas']}, pagos {resumen['pagos']}, "
          f"eventos {resumen['eventos']}, avisos {resumen['avisos']}")
    print(f"  Accionables (tarea+pago) -> Andrés {por_hijo['andres']}, Lucas {por_hijo['lucas']}")


# fecha completa para ordenar
def parse_fecha_full(f):
    d = f.get("_full")
    return d


def preparar_orden(filas, datos):
    # Rellena _full con el datetime completo para ordenar
    idx = {}
    for h in datos["hijos"]:
        for m in h["mensajes"]:
            idx[(h["kid"], m["ttl"], m["fecha"].split(" ")[0])] = m["fecha"]
    for f in filas:
        f["_full"] = parse_fecha(idx.get((f["kid"], f["ttl"], f["fecha"]), f["fecha"]))


# Reajuste: necesitamos _full antes de ordenar. Lo hacemos en construir2.
def construir2():
    datos = json.loads(ENTRADA.read_text(encoding="utf-8"))
    filas = []
    for h in datos["hijos"]:
        for m in h["mensajes"]:
            cat = clasificar(m["ttl"])
            dd = dias_desde(m["fecha"])
            filas.append({
                "kid": h["kid"], "nombre": h["nombre"].split()[0],
                "ttl": m["ttl"], "who": m["who"], "fecha": m["fecha"].split(" ")[0],
                "cat": cat, "catNombre": ETIQUETAS[cat]["nombre"], "catIco": ETIQUETAS[cat]["ico"],
                "accionable": es_accionable(cat), "reciente": dd <= 20, "dias": dd,
                "leido": m.get("leido"), "_full": parse_fecha(m["fecha"]),
            })
    filas.sort(key=lambda a: a["_full"], reverse=True)
    for f in filas:
        del f["_full"]

    def cuenta(pred):
        return sum(1 for f in filas if pred(f))
    resumen = {
        "tareas": cuenta(lambda f: f["cat"] == "tarea" and f["reciente"]),
        "pagos": cuenta(lambda f: f["cat"] == "pago" and f["reciente"]),
        "eventos": cuenta(lambda f: f["cat"] == "evento" and f["reciente"]),
        "avisos": cuenta(lambda f: f["cat"] == "aviso" and f["reciente"]),
    }
    por_hijo = {
        "andres": cuenta(lambda f: f["kid"] == "andres" and f["accionable"] and f["reciente"]),
        "lucas": cuenta(lambda f: f["kid"] == "lucas" and f["accionable"] and f["reciente"]),
    }
    datos_js = json.dumps({"filas": filas}, ensure_ascii=False)
    out = PLANTILLA
    out = out.replace("/*__DATOS__*/", datos_js)
    out = out.replace("__FECHA_REV__", HOY.strftime("%d/%m/%Y · %H:%M"))
    out = out.replace("__R_TAREAS__", str(resumen["tareas"]))
    out = out.replace("__R_PAGOS__", str(resumen["pagos"]))
    out = out.replace("__R_EVENTOS__", str(resumen["eventos"]))
    out = out.replace("__R_AVISOS__", str(resumen["avisos"]))
    out = out.replace("__N_ANDRES__", str(por_hijo["andres"]))
    out = out.replace("__N_LUCAS__", str(por_hijo["lucas"]))
    out = out.replace("__N_TODOS__", str(por_hijo["andres"] + por_hijo["lucas"]))
    SALIDA.write_text(out, encoding="utf-8")
    print(f"Generado: {SALIDA}")
    print(f"  Recientes -> tareas {resumen['tareas']}, pagos {resumen['pagos']}, "
          f"eventos {resumen['eventos']}, avisos {resumen['avisos']}")


PLANTILLA = r"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>Monitor Escolar Castilla</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap">
<style>
  :root{
    --bg:#eef4f3;--surface:#fff;--surface-2:#f6faf9;--ink:#1c2b2a;--ink-soft:#5a6b6a;
    --line:#d8e3e1;--brand:#4a9fb0;--brand-deep:#2f7d8d;
    --tarea:#2f7d8d;--tarea-soft:#dceff2;
    --pago:#b4452f;--pago-soft:#fbe4de;
    --evento:#7a5bb0;--evento-soft:#ece4f6;
    --aviso:#5a6b6a;--aviso-soft:#e9efee;
    --nuevo:#e05a2b;
    --font-head:"Space Grotesk",ui-sans-serif,system-ui,sans-serif;
    --font-body:"Inter",ui-sans-serif,system-ui,sans-serif;
  }
  @media (prefers-color-scheme:dark){:root:not([data-theme="light"]){
    --bg:#101b1b;--surface:#182928;--surface-2:#142222;--ink:#e7f0ef;--ink-soft:#9fb3b1;
    --line:#27403e;--brand:#5bb6c7;--brand-deep:#7fcedd;
    --tarea:#5bb6c7;--tarea-soft:#163034;
    --pago:#ec7a5f;--pago-soft:#38201b;
    --evento:#b095d6;--evento-soft:#241a33;
    --aviso:#9fb3b1;--aviso-soft:#1c2b2a;
    --nuevo:#f3794e;color-scheme:dark;
  }}
  :root[data-theme="dark"]{
    --bg:#101b1b;--surface:#182928;--surface-2:#142222;--ink:#e7f0ef;--ink-soft:#9fb3b1;
    --line:#27403e;--brand:#5bb6c7;--brand-deep:#7fcedd;
    --tarea:#5bb6c7;--tarea-soft:#163034;
    --pago:#ec7a5f;--pago-soft:#38201b;
    --evento:#b095d6;--evento-soft:#241a33;
    --aviso:#9fb3b1;--aviso-soft:#1c2b2a;
    --nuevo:#f3794e;color-scheme:dark;
  }
  *{box-sizing:border-box;}
  body{background:var(--bg);color:var(--ink);font-family:var(--font-body);line-height:1.5;margin:0;}
  .wrap{max-width:1080px;margin:0 auto;padding-left:max(16px,env(safe-area-inset-left,0px));
    padding-right:max(16px,env(safe-area-inset-right,0px));padding-block:0 3rem;}
  header.top{position:sticky;top:0;z-index:11;background:var(--brand-deep);color:#fff;}
  .top-inner{max-width:1080px;margin:0 auto;padding-left:max(16px,env(safe-area-inset-left,0px));
    padding-right:max(16px,env(safe-area-inset-right,0px));padding-block:.85rem;display:flex;
    align-items:center;gap:.75rem;flex-wrap:wrap;}
  .logo-dot{width:34px;height:34px;border-radius:10px;background:#fff;color:var(--brand-deep);
    display:grid;place-items:center;font-family:var(--font-head);font-weight:700;font-size:1.1rem;flex:none;}
  .top h1{font-family:var(--font-head);font-size:1.15rem;font-weight:600;margin:0;}
  .top .sub{font-size:.78rem;opacity:.82;margin:0;}
  .top .spacer{flex:1 1 auto;}
  .revisado{font-size:.72rem;opacity:.85;text-align:right;display:flex;flex-direction:column;gap:1px;}
  .revisado b{font-size:.8rem;font-weight:600;}
  .proto-banner{background:var(--tarea-soft);color:var(--tarea);border-bottom:1px solid var(--line);font-size:.76rem;font-weight:500;}
  .proto-banner .top-inner{padding-block:.5rem;}

  /* resumen por categoría */
  .resumen{display:grid;grid-template-columns:repeat(4,1fr);gap:.7rem;margin-top:1.4rem;}
  .tile{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:.85rem .95rem;
    display:flex;flex-direction:column;gap:.1rem;position:relative;overflow:hidden;}
  .tile::before{content:"";position:absolute;left:0;top:0;bottom:0;width:4px;}
  .tile.t-tarea::before{background:var(--tarea);} .tile.t-pago::before{background:var(--pago);}
  .tile.t-evento::before{background:var(--evento);} .tile.t-aviso::before{background:var(--aviso);}
  .tile .n{font-family:var(--font-head);font-size:1.8rem;font-weight:700;line-height:1;font-variant-numeric:tabular-nums;}
  .tile.t-tarea .n{color:var(--tarea);} .tile.t-pago .n{color:var(--pago);}
  .tile.t-evento .n{color:var(--evento);} .tile.t-aviso .n{color:var(--aviso);}
  .tile .l{font-size:.73rem;color:var(--ink-soft);display:flex;align-items:center;gap:.25rem;}

  .kids{display:flex;gap:.5rem;margin-top:1.4rem;flex-wrap:wrap;}
  .kid-btn{flex:1 1 200px;display:flex;align-items:center;gap:.7rem;background:var(--surface);
    border:1.5px solid var(--line);border-radius:14px;padding:.7rem .9rem;cursor:pointer;
    font-family:inherit;color:var(--ink);text-align:left;transition:border-color .15s,background .15s;}
  .kid-btn:hover{border-color:var(--brand);}
  .kid-btn[aria-pressed="true"]{border-color:var(--brand);background:var(--surface-2);box-shadow:inset 0 0 0 1px var(--brand);}
  .kid-btn .ava{width:38px;height:38px;border-radius:50%;display:grid;place-items:center;flex:none;
    font-family:var(--font-head);font-weight:700;color:#fff;}
  .kid-btn .ava.a{background:#4a9fb0;} .kid-btn .ava.l{background:#c08a3e;}
  .kid-btn .nm{font-weight:600;font-size:.9rem;} .kid-btn .gr{font-size:.73rem;color:var(--ink-soft);}
  .kid-btn .count{margin-left:auto;flex:none;background:var(--nuevo);color:#fff;font-size:.72rem;
    font-weight:700;border-radius:999px;padding:.1rem .5rem;font-variant-numeric:tabular-nums;}
  .kid-btn .count.zero{background:var(--line);color:var(--ink-soft);}

  /* filtros por categoría */
  .filtros{display:flex;gap:.4rem;margin-top:1.4rem;flex-wrap:wrap;}
  .chip-f{font-size:.78rem;font-weight:600;border:1px solid var(--line);background:var(--surface);
    color:var(--ink-soft);border-radius:999px;padding:.3rem .75rem;cursor:pointer;font-family:inherit;
    display:inline-flex;align-items:center;gap:.3rem;transition:.12s;}
  .chip-f[aria-pressed="true"]{background:var(--brand-deep);color:#fff;border-color:var(--brand-deep);}

  section.block{margin-top:1.6rem;}
  .block h2{font-family:var(--font-head);font-size:1rem;font-weight:600;margin:0 0 .7rem;
    display:flex;align-items:center;gap:.5rem;}
  .block h2 .tag{font-size:.68rem;font-weight:600;color:var(--ink-soft);background:var(--surface);
    border:1px solid var(--line);border-radius:999px;padding:.05rem .5rem;}

  .list{display:flex;flex-direction:column;gap:.55rem;}
  .item{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:.75rem .9rem;
    display:grid;grid-template-columns:4px 1fr auto;gap:.8rem;align-items:start;}
  .item .stripe{grid-row:1/-1;border-radius:999px;align-self:stretch;background:var(--line);}
  .item.c-tarea .stripe{background:var(--tarea);} .item.c-pago .stripe{background:var(--pago);}
  .item.c-evento .stripe{background:var(--evento);} .item.c-aviso .stripe{background:var(--aviso);}
  .item .body{min-width:0;}
  .item .ttl{font-weight:600;font-size:.94rem;display:flex;align-items:center;gap:.45rem;flex-wrap:wrap;}
  .item .meta{font-size:.77rem;color:var(--ink-soft);margin-top:.2rem;display:flex;gap:.4rem .9rem;flex-wrap:wrap;}
  .item .meta .who{color:var(--brand-deep);font-weight:500;}
  .cat-chip{font-size:.65rem;font-weight:700;letter-spacing:.02em;border-radius:999px;padding:.12rem .5rem;flex:none;
    display:inline-flex;align-items:center;gap:.25rem;}
  .cat-chip.tarea{background:var(--tarea-soft);color:var(--tarea);}
  .cat-chip.pago{background:var(--pago-soft);color:var(--pago);}
  .cat-chip.evento{background:var(--evento-soft);color:var(--evento);}
  .cat-chip.aviso{background:var(--aviso-soft);color:var(--aviso);}
  .nuevo-dot{width:7px;height:7px;border-radius:50%;background:var(--nuevo);flex:none;}
  .when{text-align:right;font-size:.75rem;color:var(--ink-soft);white-space:nowrap;font-variant-numeric:tabular-nums;}
  .when b{display:block;color:var(--ink);font-size:.82rem;}
  .empty{background:var(--surface-2);border:1px dashed var(--line);border-radius:14px;padding:1.1rem;
    text-align:center;color:var(--ink-soft);font-size:.85rem;}
  .foot-note{margin-top:1.5rem;text-align:center;font-size:.72rem;color:var(--ink-soft);}
  @media (max-width:640px){
    .resumen{grid-template-columns:repeat(2,1fr);}
    .item{grid-template-columns:4px 1fr;}
    .when{grid-column:2;text-align:left;margin-top:.3rem;}
  }
</style>
</head>
<body>
<header class="top">
  <div class="top-inner">
    <div class="logo-dot">LC</div>
    <div><h1>Monitor Escolar · Liceo Castilla</h1><p class="sub">Tareas, pagos, eventos y avisos</p></div>
    <div class="spacer"></div>
    <div class="revisado"><span>Última lectura del portal</span><b>__FECHA_REV__</b></div>
  </div>
</header>
<div class="proto-banner"><div class="top-inner">
  Datos reales del portal, clasificados automáticamente. Lo que requiere acción (tareas y pagos) aparece primero.
</div></div>

<main class="wrap">
  <div class="resumen">
    <div class="tile t-tarea"><span class="n">__R_TAREAS__</span><span class="l">📘 Tareas / actividades</span></div>
    <div class="tile t-pago"><span class="n">__R_PAGOS__</span><span class="l">💳 Pagos pendientes</span></div>
    <div class="tile t-evento"><span class="n">__R_EVENTOS__</span><span class="l">📅 Eventos próximos</span></div>
    <div class="tile t-aviso"><span class="n">__R_AVISOS__</span><span class="l">✉️ Avisos</span></div>
  </div>

  <div class="kids" role="group" aria-label="Seleccionar hijo">
    <button class="kid-btn" data-kid="todos" aria-pressed="true">
      <span class="ava" style="background:var(--brand-deep)">★</span>
      <span><span class="nm">Ambos hijos</span><span class="gr">Vista combinada</span></span>
      <span class="count">__N_TODOS__</span>
    </button>
    <button class="kid-btn" data-kid="andres" aria-pressed="false">
      <span class="ava a">A</span>
      <span><span class="nm">Andrés Sebastián</span><span class="gr">Primer Grado A</span></span>
      <span class="count">__N_ANDRES__</span>
    </button>
    <button class="kid-btn" data-kid="lucas" aria-pressed="false">
      <span class="ava l">L</span>
      <span><span class="nm">Lucas Edenilson</span><span class="gr">Parvularia 4 B</span></span>
      <span class="count">__N_LUCAS__</span>
    </button>
  </div>

  <div class="filtros" role="group" aria-label="Filtrar por tipo">
    <button class="chip-f" data-cat="todas" aria-pressed="true">Todo</button>
    <button class="chip-f" data-cat="tarea" aria-pressed="false">📘 Tareas</button>
    <button class="chip-f" data-cat="pago" aria-pressed="false">💳 Pagos</button>
    <button class="chip-f" data-cat="evento" aria-pressed="false">📅 Eventos</button>
    <button class="chip-f" data-cat="aviso" aria-pressed="false">✉️ Avisos</button>
  </div>

  <section class="block" id="sec-accion">
    <h2>Requiere tu acción <span class="tag">tareas y pagos</span></h2>
    <div class="list" id="list-accion"></div>
  </section>

  <section class="block">
    <h2>Todo lo reciente</h2>
    <div class="list" id="list-todo"></div>
  </section>

  <p class="foot-note">Clasificación automática por el título. Se afinará al leer el contenido y los adjuntos de cada mensaje.</p>
</main>

<script>
  const DATA = /*__DATOS__*/;
  let kidSel = "todos", catSel = "todas";

  function catChip(f){
    return `<span class="cat-chip ${f.cat}">${f.catIco} ${f.catNombre}</span>`;
  }
  function fila(f){
    const dot = f.reciente ? '<span class="nuevo-dot" title="Reciente"></span>' : '';
    return `<div class="item c-${f.cat}">
      <span class="stripe"></span>
      <div class="body">
        <div class="ttl">${dot}${f.ttl} ${catChip(f)}</div>
        <div class="meta"><span class="who">${f.who}</span><span>${f.nombre}</span></div>
      </div>
      <div class="when"><span>Recibido</span><b>${f.fecha}</b></div>
    </div>`;
  }
  function visibles(){
    return DATA.filas.filter(f =>
      (kidSel==="todos"||f.kid===kidSel) &&
      (catSel==="todas"||f.cat===catSel));
  }
  function render(){
    const v = visibles();
    const accion = v.filter(f=>f.accionable && f.reciente);
    pinta("list-accion", accion);
    document.getElementById("sec-accion").style.display =
      (catSel==="todas"||catSel==="tarea"||catSel==="pago") && accion.length ? "" : "none";
    pinta("list-todo", v.slice(0,20));
  }
  function pinta(id, arr){
    const b=document.getElementById(id);
    b.innerHTML = arr.length ? arr.map(fila).join("") : '<div class="empty">Sin elementos en esta vista.</div>';
  }

  document.querySelectorAll(".kid-btn").forEach(x=>x.addEventListener("click",()=>{
    document.querySelectorAll(".kid-btn").forEach(y=>y.setAttribute("aria-pressed","false"));
    x.setAttribute("aria-pressed","true"); kidSel=x.dataset.kid; render();
  }));
  document.querySelectorAll(".chip-f").forEach(x=>x.addEventListener("click",()=>{
    document.querySelectorAll(".chip-f").forEach(y=>y.setAttribute("aria-pressed","false"));
    x.setAttribute("aria-pressed","true"); catSel=x.dataset.cat; render();
  }));
  render();
</script>
</body>
</html>
"""

if __name__ == "__main__":
    construir2()
