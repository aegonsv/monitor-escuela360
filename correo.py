#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Envío de correo por SMTP, sin librerías externas (usa smtplib de la stdlib).

Pensado para Gmail con "contraseña de aplicación", pero sirve para cualquier
SMTP. La configuración viene de variables de entorno (GitHub Secrets) o del .env:

  MAIL_SMTP     servidor SMTP (por defecto smtp.gmail.com)
  MAIL_PUERTO   puerto (por defecto 587, STARTTLS)
  MAIL_USUARIO  correo que envía (ej. tucorreo@gmail.com)
  MAIL_CLAVE    contraseña de aplicación (NO la clave normal de la cuenta)
  MAIL_PARA     destino del aviso (por defecto, el mismo MAIL_USUARIO)

El módulo nunca imprime la contraseña.
"""
import os
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formatdate


def _cfg(nombre, defecto=""):
    return os.environ.get(nombre, defecto)


def hay_config():
    return bool(_cfg("MAIL_USUARIO") and _cfg("MAIL_CLAVE"))


def enviar(asunto, cuerpo_texto, cuerpo_html=None):
    """Envía un correo. Devuelve (ok, mensaje)."""
    servidor = _cfg("MAIL_SMTP", "smtp.gmail.com")
    puerto = int(_cfg("MAIL_PUERTO", "587"))
    usuario = _cfg("MAIL_USUARIO")
    clave = _cfg("MAIL_CLAVE")
    para = _cfg("MAIL_PARA") or usuario

    if not usuario or not clave:
        return False, "Faltan MAIL_USUARIO y MAIL_CLAVE."

    msg = EmailMessage()
    msg["Subject"] = asunto
    msg["From"] = usuario
    msg["To"] = para
    msg["Date"] = formatdate(localtime=True)
    msg.set_content(cuerpo_texto)
    if cuerpo_html:
        msg.add_alternative(cuerpo_html, subtype="html")

    try:
        ctx = ssl.create_default_context()
        if puerto == 465:
            with smtplib.SMTP_SSL(servidor, puerto, context=ctx, timeout=30) as s:
                s.login(usuario, clave)
                s.send_message(msg)
        else:
            with smtplib.SMTP(servidor, puerto, timeout=30) as s:
                s.starttls(context=ctx)
                s.login(usuario, clave)
                s.send_message(msg)
        return True, f"Correo enviado a {para}."
    except smtplib.SMTPAuthenticationError:
        return False, ("Error de autenticación. En Gmail usá una 'contraseña de "
                       "aplicación', no la clave normal de la cuenta.")
    except Exception as e:
        return False, f"No se pudo enviar el correo: {e}"


if __name__ == "__main__":
    # Prueba manual: envía un correo de verificación con la config actual.
    if not hay_config():
        print("Sin configuración de correo (MAIL_USUARIO / MAIL_CLAVE).")
    else:
        ok, m = enviar("Prueba Monitor Escolar",
                       "Si lees esto, el envío de correo funciona.")
        print(m)
