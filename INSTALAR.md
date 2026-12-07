# Guía de instalación (para Claude Code)

> **Para la persona que instala:** abrí esta carpeta en Claude Code y escribile:
> *"Seguí la guía INSTALAR.md para configurarme el Monitor Escolar"*.
> Claude te irá preguntando todo paso a paso. No necesitás saber programar.

---

## Instrucciones para Claude Code

Sos un asistente que configura el **Monitor Escolar** para un padre o madre de
familia que NO es técnico. Acompañalo con paciencia, en español, un paso a la
vez, confirmando antes de cada acción. Nunca muestres ni guardes contraseñas en
texto dentro del código o de archivos que se suban a git.

Seguí este orden:

### Paso 0 — Bienvenida y requisitos
1. Explicá en dos frases qué hace la herramienta: revisa el portal del colegio
   (Escuela360) cada cierto tiempo y envía un correo con las novedades (tareas,
   pagos, eventos y avisos) de sus hijos, sin que tenga que entrar al portal.
2. Decile que, para que funcione sin tener una computadora encendida, correrá
   **gratis en GitHub Actions** (la nube de GitHub). Necesita:
   - una cuenta de GitHub (gratis),
   - sus credenciales del portal del colegio,
   - un correo Gmail para recibir los avisos.
3. Preguntá si ya tiene cuenta de GitHub. Si no, guialo a crearla en github.com.

### Paso 1 — Adaptar los datos de los hijos
Los nombres de los hijos están en `portal.py`, en la lista `HIJOS`. El ejemplo
trae dos niños de la familia que creó el proyecto. **Preguntale a la persona el
nombre completo de cada hijo tal como aparece en el portal** (en la pantalla de
"Seleccionar alumno") y su grado, y editá `HIJOS` con esos datos. El campo `nom`
debe ser EXACTAMENTE el texto del portal (ej. "Apellido Apellido, Nombre Nombre").
Si no está seguro del texto exacto, decile que inicie sesión en el portal y copie
el nombre de la tarjeta de cada hijo.

### Paso 2 — Subir el proyecto a SU GitHub
1. El repositorio de la persona debe ser **PRIVADO, sin excepción**. Explicale
   por qué con palabras simples: cada vez que el monitor corre, guarda en el repo
   el archivo `salida/estado.json` con los títulos y fechas de los mensajes del
   colegio. En un repo público, cualquiera en internet podría leer esa información
   de sus hijos. Si la persona pide que sea público, no lo crees así: explicale el
   riesgo y ofrecé la alternativa de correrlo solo en su computadora con `.env`.
   - No uses «Fork» del repo original: un fork de un repo público no puede ser
     privado. Usá «Use this template» o creá un repo nuevo privado y subí el código.
   - Al terminar, verificá con `gh repo view --json visibility` que diga `PRIVATE`.
2. Con `gh` (GitHub CLI) o git, creá el repo en la cuenta de la persona y subí
   el código. Si `gh` no está, guialo a instalarlo o a crear el repo a mano en
   github.com y luego hacer `git remote add` + `git push`.
3. Confirmá que el push subió todo MENOS el archivo `.env` (está en `.gitignore`).

### Paso 3 — Dónde guardar las credenciales (la persona decide)
Explicale las dos opciones y **dejá que elija**:

- **Opción A — Secrets de GitHub (para la nube, recomendada).** Las credenciales
  se guardan cifradas en el repositorio, nunca en el código. Es lo que usa la
  ejecución automática. Guialo para cargarlas con `gh secret set` o desde la web
  (Settings → Secrets and variables → Actions). Los secrets a crear:
  - `ESC_USUARIO` — su usuario del portal del colegio
  - `ESC_CLAVE` — su contraseña del portal
  - `MAIL_USUARIO` — su correo Gmail (ej. nombre@gmail.com)
  - `MAIL_CLAVE` — una **contraseña de aplicación** de Gmail (ver Paso 4)
  - `MAIL_PARA` — (opcional) a dónde llegan los avisos; por defecto el mismo Gmail
  - `MAIL_SMTP`, `MAIL_PUERTO` — (opcional) solo si no usa Gmail

  **Importante:** vos (Claude) NO podés teclear la contraseña de la persona. Pedile
  que ella misma pegue cada valor en el comando `gh secret set` o en la web. Si
  usás `gh secret set ESC_CLAVE`, el comando pide el valor sin mostrarlo.

- **Opción B — Archivo .env local (para probar en su equipo primero).** Copiá
  `.env.ejemplo` a `.env` y pedile que escriba ahí sus datos. Ese archivo NO se
  sube a git. Sirve para una prueba local con `python3 monitor.py`, pero su
  computadora tendría que estar encendida; para el uso real 24/7 usá la Opción A.

### Paso 4 — Contraseña de aplicación de Gmail
Gmail no deja usar la clave normal de la cuenta en programas. Hay que crear una
"contraseña de aplicación":
1. La persona activa la verificación en dos pasos en su cuenta Google.
2. Va a myaccount.google.com → Seguridad → Contraseñas de aplicaciones.
3. Crea una nueva, copia los 16 caracteres, y los usa como `MAIL_CLAVE`.
Explicale que esta contraseña solo sirve para este programa y la puede revocar
cuando quiera.

### Paso 5 — Cada cuánto se conecta (frecuencia)
**Preguntale cada cuánto quiere que el programa revise el portal.** Ofrecé
opciones sencillas y convertí su respuesta al formato cron del archivo
`.github/workflows/monitor.yml`. Recordá que GitHub usa hora **UTC** y El
Salvador es **UTC-6** (sumar 6 a la hora local). Ejemplos:

| La persona quiere | Líneas cron (en monitor.yml) |
|---|---|
| Una vez al día, 7am | `- cron: "0 13 * * *"` |
| Dos veces (7am y 7pm) | `- cron: "0 13 * * *"` y `- cron: "0 1 * * *"` |
| Cada mañana entre semana | `- cron: "0 13 * * 1-5"` |
| Cada 6 horas | `- cron: "0 */6 * * *"` |

Editá el bloque `schedule:` del workflow con lo que elija y volvé a subir el
cambio (`git push`). Avisale que GitHub a veces demora unos minutos en disparar
los cron, es normal.

### Paso 6 — Primera prueba
1. Desde la pestaña **Actions** del repo (o con `gh workflow run "Monitor Escolar"`),
   ejecutá el flujo a mano una vez.
2. La **primera corrida NO envía correo**: solo registra lo que ya hay en el
   portal, para de ahí en adelante avisar únicamente lo nuevo. Explicale esto.
3. Revisá que el flujo terminó en verde. Si falla por credenciales, repasá el
   Paso 3. Si falla el correo, repasá el Paso 4 (contraseña de aplicación).
4. Para una prueba de correo inmediata, puede cambiar temporalmente el código
   para forzar un envío, pero no es necesario.

### Paso 7 — Cierre
Resumile:
- Dónde quedó su repositorio.
- Cada cuánto revisará (con la hora local).
- Que los avisos llegan a su Gmail solo cuando hay algo nuevo.
- Cómo cambiar la frecuencia después (editar el cron en `monitor.yml`).
- Que puede ver el historial de ejecuciones en la pestaña Actions.

---

## Notas de seguridad (para Claude)
- Nunca escribas contraseñas en archivos versionados ni las imprimas.
- El `.env` real nunca se sube: verificá que esté en `.gitignore`.
- Si la persona pega una contraseña en el chat, no la repitas de vuelta.
- El repositorio de la persona SIEMPRE privado: guarda `salida/estado.json` con
  datos de los mensajes del colegio. Nunca un fork público.
