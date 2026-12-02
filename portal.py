#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Login automático y lectura del portal Escuela360 (evalc) por HTTP directo.

No usa navegador: habla con el portal ASP.NET manejando VIEWSTATE,
EVENTVALIDATION y cookies de sesión con la librería estándar (urllib).

La clave se lee de un archivo .env local (no se sube a git). El programa
nunca imprime la contraseña.

Uso:
    1) cp .env.ejemplo .env   y editá .env con tu usuario y clave
    2) python3 portal.py           # hace login y lista la mensajería de los 2 hijos
       python3 portal.py --probar  # solo prueba el login y dice si entró

Salida: datos/mensajes_reales.json (lo que consume generar_tablero.py).
"""
import sys
import os
import json
import re
import urllib.request
import urllib.parse
import http.cookiejar
from html.parser import HTMLParser
from pathlib import Path

BASE = Path(__file__).resolve().parent
ENV = BASE / ".env"
SALIDA = BASE / "datos" / "mensajes_reales.json"

HOST = "https://evalc.escuela360.net"
LOGIN_URL = f"{HOST}/login.aspx"
SELECCION_URL = f"{HOST}/SeleccionarAlumno.aspx"
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) "
      "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36")


# ---------- credenciales ----------
def _leer_env_file():
    """Lee pares K=V del .env local, si existe. No pisa variables ya definidas."""
    datos = {}
    if ENV.exists():
        for linea in ENV.read_text(encoding="utf-8").splitlines():
            linea = linea.strip()
            if not linea or linea.startswith("#") or "=" not in linea:
                continue
            k, v = linea.split("=", 1)
            datos[k.strip()] = v.strip()
    return datos


def credencial(nombre, archivo):
    """Primero variable de entorno (GitHub Secrets), luego .env local."""
    return os.environ.get(nombre) or archivo.get(nombre, "")


def cargar_env():
    """Devuelve (usuario, clave). Funciona con GitHub Secrets o con .env local."""
    archivo = _leer_env_file()
    usuario = credencial("ESC_USUARIO", archivo)
    clave = credencial("ESC_CLAVE", archivo)
    if not usuario or not clave or clave == "tu_clave_aqui":
        sys.exit(
            "Faltan credenciales. Definí ESC_USUARIO y ESC_CLAVE como variables "
            "de entorno (GitHub Secrets) o en el archivo .env local."
        )
    return usuario, clave


# ---------- cliente HTTP con cookies ----------
class Cliente:
    def __init__(self):
        self.cj = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self.cj)
        )
        self.opener.addheaders = [("User-Agent", UA)]

    def get(self, url):
        with self.opener.open(url, timeout=30) as r:
            return r.read().decode("utf-8", "replace"), r.geturl()

    def post(self, url, campos):
        data = urllib.parse.urlencode(campos).encode("utf-8")
        req = urllib.request.Request(url, data=data, method="POST")
        req.add_header("Content-Type", "application/x-www-form-urlencoded")
        with self.opener.open(req, timeout=30) as r:
            return r.read().decode("utf-8", "replace"), r.geturl()


# ---------- extracción de campos ASP.NET ----------
def campos_ocultos(html_txt):
    """Devuelve dict con TODOS los <input type=hidden> (VIEWSTATE, etc.)."""
    campos = {}
    for m in re.finditer(
        r'<input[^>]*type="hidden"[^>]*>', html_txt, re.I
    ):
        tag = m.group(0)
        name = re.search(r'name="([^"]*)"', tag)
        value = re.search(r'value="([^"]*)"', tag)
        if name:
            campos[name.group(1)] = value.group(1) if value else ""
    return campos


# ---------- login ----------
def login(cli, usuario, clave):
    html_login, _ = cli.get(LOGIN_URL)
    campos = campos_ocultos(html_login)
    # Campos del formulario de login (vistos en el HTML real)
    campos["UsuarioTextBox"] = usuario
    campos["ClaveTextBox"] = clave
    campos["btnAcceso"] = "ENTRAR"
    cuerpo, url_final = cli.post(LOGIN_URL, campos)
    # Tras login correcto el portal redirige a SeleccionarAlumno.aspx
    ok = ("SeleccionarAlumno" in url_final
          or "SeleccionarAlumno" in cuerpo
          or "Cerrar sesión" in cuerpo or "Cerrar sesion" in cuerpo)
    return ok, cuerpo, url_final


# ---------- parser de la tabla de mensajería ----------
class TablaMensajes(HTMLParser):
    """Extrae filas (Título, Fecha, Remitente) de 'Mensajes Recibidos'."""
    def __init__(self):
        super().__init__()
        self.en_tabla = False
        self.celda = []
        self.fila = []
        self.filas = []
        self._en_td = False

    def handle_starttag(self, tag, attrs):
        if tag == "td":
            self._en_td = True
            self.celda = []
        elif tag == "tr":
            self.fila = []

    def handle_endtag(self, tag):
        if tag == "td":
            self._en_td = False
            self.fila.append(" ".join("".join(self.celda).split()))
        elif tag == "tr" and self.fila:
            self.filas.append(self.fila)
            self.fila = []

    def handle_data(self, data):
        if self._en_td:
            self.celda.append(data)


FECHA_RE = re.compile(r"\d{2}/\d{2}/\d{4}\s+\d{2}:\d{2}")

def leer_mensajes(cuerpo):
    """Devuelve lista de {ttl, fecha, who} de la bandeja de recibidos."""
    p = TablaMensajes()
    p.feed(cuerpo)
    msgs = []
    for fila in p.filas:
        # Fila típica: [Título, "dd/mm/aaaa hh:mm", Remitente, (acciones...)]
        fecha_idx = next((i for i, c in enumerate(fila) if FECHA_RE.search(c)), None)
        if fecha_idx is None or fecha_idx == 0:
            continue
        ttl = fila[fecha_idx - 1].strip()
        fecha = FECHA_RE.search(fila[fecha_idx]).group(0)
        who = fila[fecha_idx + 1].strip() if fecha_idx + 1 < len(fila) else ""
        # Descartar la fila de encabezado y las de enviados
        if not ttl or ttl.lower() == "título" or who.lower() == "destinatario":
            continue
        msgs.append({"ttl": ttl, "fecha": fecha, "who": who, "leido": None})
    return msgs


# ---------- flujo principal ----------
# IDs de hijo: se descubren en SeleccionarAlumno.aspx. Por ahora recorremos
# por nombre via el parámetro ?nom= de default.aspx que vimos en el portal.
HIJOS = [
    {"kid": "andres", "nombre": "Andrés Sebastián", "grado": "Primer Grado A",
     "nom": "Callejas Abrego, Andrés Sebastián"},
    {"kid": "lucas", "nombre": "Lucas Edenilson", "grado": "Parvularia 4 B",
     "nom": "Callejas Abrego, Lucas Edenilson"},
]
MENSAJERIA_URL = f"{HOST}/Usuario/Mensajeria/RedireccionarMensajeria.aspx?NombreTipo=Mensajer%C3%ADa"


def seleccionar_hijo(cli, nom):
    url = f"{HOST}/default.aspx?nom={urllib.parse.quote(nom)}"
    cli.get(url)


def main():
    solo_probar = "--probar" in sys.argv
    usuario, clave = cargar_env()
    cli = Cliente()

    print("Iniciando sesión en el portal…")
    ok, cuerpo, url_final = login(cli, usuario, clave)
    if not ok:
        print("❌ No se pudo iniciar sesión. Revisá usuario/clave en .env.")
        print(f"   (terminó en: {url_final})")
        sys.exit(1)
    print("✅ Sesión iniciada correctamente.")

    if solo_probar:
        return

    hijos_out = []
    for h in HIJOS:
        print(f"Leyendo mensajería de {h['nombre']}…")
        seleccionar_hijo(cli, h["nom"])
        cuerpo_msg, _ = cli.get(MENSAJERIA_URL)
        msgs = leer_mensajes(cuerpo_msg)
        print(f"   {len(msgs)} mensajes leídos.")
        hijos_out.append({
            "kid": h["kid"], "nombre": h["nombre"],
            "grado": h["grado"], "mensajes": msgs,
        })

    salida = {
        "_nota": "Generado por portal.py (login automático HTTP).",
        "generado": __import__("datetime").date.today().isoformat(),
        "hijos": hijos_out,
    }
    SALIDA.write_text(json.dumps(salida, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"✅ Guardado: {SALIDA}")
    print("   Ahora corré:  python3 generar_tablero.py")


if __name__ == "__main__":
    main()
