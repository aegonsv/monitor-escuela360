#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Runner principal del Monitor Escolar.

Hace todo el ciclo:
  1. Login en el portal (portal.py).
  2. Lee la mensajería de cada hijo.
  3. Clasifica cada mensaje (clasificar.py).
  4. Compara con la última revisión guardada (salida/estado.json) para detectar
     SOLO lo nuevo.
  5. Si hay novedades, envía un correo con el resumen (correo.py).
  6. Guarda el nuevo estado.

Diseñado para correr en GitHub Actions (o en cualquier lado) en el horario que
la persona elija. No necesita que haya un equipo encendido.

Variables de entorno (GitHub Secrets o .env):
  ESC_USUARIO, ESC_CLAVE        -> acceso al portal
  MAIL_USUARIO, MAIL_CLAVE, ...  -> envío de correo (ver correo.py)
  MONITOR_SIN_CORREO=1           -> opcional: no envía correo, solo imprime
"""
import os
import json
import datetime
from pathlib import Path

import portal
import clasificar
import correo

BASE = Path(__file__).resolve().parent
ESTADO = BASE / "salida" / "estado.json"


def clave_mensaje(kid, m):
    return f"{kid}|{m['ttl']}|{m['fecha']}"


def cargar_estado():
    if ESTADO.exists():
        try:
            return set(json.loads(ESTADO.read_text(encoding="utf-8")).get("vistos", []))
        except Exception:
            return set()
    return set()


def guardar_estado(vistos):
    ESTADO.parent.mkdir(parents=True, exist_ok=True)
    ESTADO.write_text(json.dumps({
        "actualizado": datetime.datetime.now().isoformat(timespec="seconds"),
        "vistos": sorted(vistos),
    }, ensure_ascii=False, indent=2), encoding="utf-8")


def leer_portal():
    """Login + lectura de ambos hijos. Devuelve lista de hijos con mensajes."""
    usuario, clave = portal.cargar_env()
    cli = portal.Cliente()
    ok, _, url_final = portal.login(cli, usuario, clave)
    if not ok:
        raise SystemExit(f"No se pudo iniciar sesión (terminó en {url_final}).")
    hijos = []
    for h in portal.HIJOS:
        portal.seleccionar_hijo(cli, h["nom"])
        cuerpo, _ = cli.get(portal.MENSAJERIA_URL)
        msgs = portal.leer_mensajes(cuerpo)
        hijos.append({**h, "mensajes": msgs})
    return hijos


def armar_correo(novedades):
    """novedades: lista de dicts con kid, nombre, ttl, who, fecha, cat."""
    por_hijo = {}
    for n in novedades:
        por_hijo.setdefault(n["nombre"], []).append(n)

    total = len(novedades)
    resumen_hijos = ", ".join(f"{nom} {len(items)}" for nom, items in por_hijo.items())
    asunto = f"Escuela Castilla · {total} novedad(es) ({resumen_hijos})"

    # Texto plano
    lineas = [f"Nuevas novedades en el portal ({total}):", ""]
    # HTML simple
    htmlp = [f"<h2 style='font-family:sans-serif'>Nuevas novedades ({total})</h2>"]
    for nom, items in por_hijo.items():
        lineas.append(f"== {nom} ==")
        htmlp.append(f"<h3 style='font-family:sans-serif;color:#2f7d8d'>{nom}</h3><ul style='font-family:sans-serif'>")
        for it in items:
            etq = clasificar.ETIQUETAS[it["cat"]]
            lineas.append(f"  [{etq['nombre']}] {it['ttl']}  ({it['fecha']}, {it['who']})")
            htmlp.append(
                f"<li><b>{etq['ico']} {etq['nombre']}:</b> {it['ttl']} "
                f"<span style='color:#888'>— {it['fecha']}, {it['who']}</span></li>"
            )
        lineas.append("")
        htmlp.append("</ul>")
    htmlp.append("<p style='font-family:sans-serif;color:#888;font-size:12px'>"
                 "Monitor Escolar · generado automáticamente.</p>")
    return asunto, "\n".join(lineas), "\n".join(htmlp)


def main():
    sin_correo = os.environ.get("MONITOR_SIN_CORREO") == "1"
    vistos = cargar_estado()
    primera_vez = not vistos

    print("Leyendo el portal…")
    hijos = leer_portal()

    nuevos = []
    todos_actual = set()
    for h in hijos:
        for m in h["mensajes"]:
            k = clave_mensaje(h["kid"], m)
            todos_actual.add(k)
            if k not in vistos:
                nuevos.append({
                    "kid": h["kid"], "nombre": h["nombre"].split()[0],
                    "ttl": m["ttl"], "who": m["who"], "fecha": m["fecha"],
                    "cat": clasificar.clasificar(m["ttl"]),
                })

    print(f"Mensajes totales ahora: {len(todos_actual)}. Nuevos: {len(nuevos)}.")

    # En la primera corrida NO mandamos correo con todo el historial:
    # solo registramos lo que ya existe, para avisar de aquí en adelante.
    if primera_vez:
        guardar_estado(todos_actual)
        print("Primera corrida: se registró el estado actual sin enviar correo. "
              "A partir de ahora avisará solo lo nuevo.")
        return

    if not nuevos:
        print("Sin novedades. No se envía correo.")
        guardar_estado(todos_actual)
        return

    asunto, texto, html = armar_correo(nuevos)
    if sin_correo or not correo.hay_config():
        print("--- CORREO (no enviado) ---")
        print(asunto)
        print(texto)
    else:
        ok, msg = correo.enviar(asunto, texto, html)
        print(msg)

    guardar_estado(todos_actual)


if __name__ == "__main__":
    main()
