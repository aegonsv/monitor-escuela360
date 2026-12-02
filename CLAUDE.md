# Monitor Escolar — contexto para Claude Code

Este proyecto vigila el portal escolar **Escuela360** de los hijos de la persona
y le envía por correo las novedades (tareas, pagos, eventos, avisos), sin que
tenga que abrir el portal. Corre gratis en **GitHub Actions**.

## Si la persona pide instalarlo o configurarlo
Seguí la guía paso a paso en **INSTALAR.md**. Está pensada para alguien NO técnico:
acompañá en español, un paso a la vez, confirmando antes de cada acción.

## Reglas de seguridad (importantes)
- NUNCA tecleés, muestres ni guardes en archivos versionados la contraseña de la
  persona. Que ella misma la pegue en `gh secret set` o en la web de GitHub.
- El archivo `.env` real nunca se sube (está en `.gitignore`).
- Recomendá siempre repositorio privado.

## Estructura
- `portal.py` — login (HTTP) y lectura de la mensajería. La lista `HIJOS` se
  edita con los nombres reales de los hijos de la persona.
- `clasificar.py` — clasifica mensajes en tarea/pago/evento/aviso.
- `extraer.py` / `resumir.py` — leen y resumen adjuntos sin API (opcional).
- `correo.py` — envío por SMTP (Gmail con contraseña de aplicación).
- `monitor.py` — runner: login → leer → detectar lo nuevo → correo.
- `generar_tablero.py` — tablero HTML (vista local, opcional).
- `.github/workflows/monitor.yml` — ejecución automática; el horario se edita ahí.

## Credenciales (variables de entorno / GitHub Secrets)
ESC_USUARIO, ESC_CLAVE (portal) · MAIL_USUARIO, MAIL_CLAVE, MAIL_PARA (correo).
El núcleo usa solo la librería estándar de Python; no requiere instalar nada.
