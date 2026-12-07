# Monitor Escolar Castilla

Herramienta personal que vigila el portal escolar **Escuela360** de tus hijos y
te avisa por correo las novedades (**tareas, pagos, eventos y avisos**), sin que
tengas que entrar al portal a revisarlas una por una.

Corre **gratis en GitHub Actions** (la nube de GitHub), así que **no necesita que
tengas una computadora encendida**. Tú eliges cada cuánto se conecta.

El portal es ASP.NET (Hermes Interactiva) y **no tiene API**: la herramienta
inicia sesión y lo lee por HTTP directo.

---

## ¿Eres un papá/mamá que quiere instalarlo?

1. Crea una cuenta gratis en [github.com](https://github.com) si no tienes.
2. Sube este proyecto a tu propia cuenta de GitHub en un repositorio **PRIVADO**
   (botón «Use this template», no «Fork»). ⚠️ El monitor guarda en el repo los
   títulos de los mensajes del colegio: en un repo público cualquiera podría
   leer esa información de tus hijos.
3. Ábrelo en **Claude Code** y escribe:
   *"Seguí la guía INSTALAR.md para configurarme el Monitor Escolar"*.

Claude te irá preguntando todo: los nombres de tus hijos, tus credenciales del
colegio, tu correo, y **cada cuánto quieres que revise**. No necesitas programar.

La guía completa está en **[INSTALAR.md](INSTALAR.md)**.

---

## Cómo funciona (resumen técnico)

| Archivo | Qué hace |
|---|---|
| `monitor.py` | Runner principal: login → leer → detectar lo nuevo → enviar correo. |
| `portal.py` | Login automático (HTTP, sin navegador) y lectura de la mensajería. |
| `clasificar.py` | Clasifica cada mensaje en **tarea / pago / evento / aviso**. |
| `correo.py` | Envío por SMTP (Gmail con contraseña de aplicación). |
| `extraer.py` | Lee el texto de un adjunto **sin API**: PDF, DOCX, imagen (OCR). |
| `resumir.py` | Resume el texto en viñetas **sin IA** (reglas de fecha/acción/materiales). |
| `generar_tablero.py` | Tablero HTML para ver todo de un vistazo (opcional, local). |
| `.github/workflows/monitor.yml` | Ejecución automática en la nube; el horario se edita aquí. |

El núcleo usa **solo la librería estándar de Python**: no instala nada para
funcionar en GitHub Actions.

### Credenciales (nunca van en el código)

Se guardan como **Secrets de GitHub** (cifrados) o en un `.env` local para pruebas:

| Secret | Para qué |
|---|---|
| `ESC_USUARIO`, `ESC_CLAVE` | Acceso al portal del colegio |
| `MAIL_USUARIO`, `MAIL_CLAVE` | Correo Gmail + contraseña de aplicación |
| `MAIL_PARA` | (opcional) a dónde llegan los avisos |
| `MAIL_SMTP`, `MAIL_PUERTO` | (opcional) si no usas Gmail |

### Cada cuánto se conecta

Lo defines en el bloque `schedule:` de `.github/workflows/monitor.yml`. Los
horarios de GitHub están en UTC; El Salvador es UTC-6 (suma 6 a tu hora local).
La guía de instalación trae ejemplos ya calculados.

---

## Prueba local (opcional)

```bash
cp .env.ejemplo .env     # pon tus datos; .env no se sube a git
python3 monitor.py       # una corrida; la primera solo registra, no envía correo
python3 generar_tablero.py   # genera salida/tablero.html
```

## Extracción de documentos sin API

Por capas, de gratis a con costo: PDF con texto → `pypdf`; DOCX → lectura del ZIP
interno; imagen o PDF escaneado → **Tesseract** (OCR local, español). El resumen
es por reglas, sin IA, para no gastar.
