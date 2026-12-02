---
name: empezar
description: Instala y deja listo el kit de vídeos la primera vez - comprueba e instala Python 3.12, FFmpeg, el entorno .venv con sus paquetes y Chromium; guarda la clave de ElevenLabs en .env sin que pase por el chat; renderiza el vídeo de prueba de la mascota Pip y pregunta por la primera idea o URL. Úsalo justo después de clonar el repo, cuando no exista .venv o .env, o cuando el usuario diga «empezar», «instalar» o «configurar».
---

# /empezar: del repo recién clonado a tu primer vídeo

Vas a dejar el kit funcionando con el usuario, que probablemente no es programador. Reglas:
- **Habla claro y corto.** Antes de cada paso, una frase de qué vas a hacer y por qué; al acabarlo, qué ha quedado.
- **Instalar, con su OK.** Antes de instalar programas, di qué y cuánto ocupa, y espera el sí. Lo de dentro de la
  carpeta (`.venv`, paquetes, Chromium) se puede hacer seguido tras un solo OK.
- **La clave nunca por el chat.** Si el usuario la pega en el chat, dile que la borre en ElevenLabs y cree otra, y no la
  uses. Nunca imprimas `.env`.
- Si algo falla, lee el error, arréglalo y sigue; no te saltes pasos en silencio.
- Trabaja siempre dentro de la carpeta del kit (la raíz del repo).

## 0. Sistema
Mira qué sistema es (Windows o Mac) y úsalo en todo lo que sigue:
- **Windows:** lanzador `scripts\python-gpu.cmd`; instalador de programas `winget`.
- **Mac:** lanzador `scripts/python-gpu`; instalador `brew` (Homebrew). Avisa una vez: «en Mac el kit no está probado;
  si algo falla lo arreglamos sobre la marcha».

## 1. Comprobar qué hay (sin instalar nada)
En una sola orden, mira y enseña en una tabla qué hay y qué falta:
- Python 3.12 (también vale 3.11 o 3.13).
  - Windows: `py -3.12 --version`; si no hay `py`, `python --version`.
  - Mac: `python3.12 --version` o `python3 --version`.
- FFmpeg: `ffmpeg -version`.
- Git: `git --version` (si el repo se ha clonado, ya está).
- Mac: Homebrew, `brew --version`.

## 2. Instalar lo que falte (con su OK)
**Windows** (winget viene con Windows 10/11; si pide aceptar términos, ya van los flags):
- Python: `winget install -e --id Python.Python.3.12 --scope user --accept-source-agreements --accept-package-agreements`
- FFmpeg: `winget install -e --id Gyan.FFmpeg --accept-source-agreements --accept-package-agreements`
- Lo recién instalado no está aún en el PATH de esta terminal: usa `py -3.12` (el lanzador `py` sí se ve), o la ruta
  `%LOCALAPPDATA%\Programs\Python\Python312\python.exe`. FFmpeg lo encuentra solo `comprobar_kit.py` (paso 4).

**Mac:**
- Si no hay Homebrew, no lo instales tú (pide la contraseña del Mac y tu terminal no puede escribirla): dile que abra
  la app Terminal, pegue la orden de https://brew.sh, pulse Enter, escriba su contraseña (no se ve mientras la escribe,
  es normal) y Enter, y que te avise al acabar. Si al final Homebrew le pide añadirlo al PATH («Next steps»), que pegue
  también esas dos líneas.
- `brew install python@3.12 ffmpeg`

## 3. Entorno del kit (un solo OK, ~5-10 min; ~1,5 GB)
Windows:
```
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install --upgrade pip
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m playwright install chromium
```
Mac: lo mismo con `python3.12 -m venv .venv` y `.venv/bin/python`.
Lanza la instalación de paquetes y la de Chromium en segundo plano si tu herramienta lo permite (tardan), y mientras
tanto sigue con el paso 5 (la cuenta de ElevenLabs).

## 4. Comprobar
`scripts\python-gpu.cmd scripts\comprobar_kit.py` (Mac: `scripts/python-gpu scripts/comprobar_kit.py`). Si FFmpeg está
instalado pero fuera del PATH, el script apunta su ruta en `.env` solo. Arregla cada «NO».

## 4b. Abrir su panel
En cuanto el paso 4 dé OK, lanza el panel **en segundo plano** (no se para; si tu herramienta no puede dejar algo en
marcha, dile que haga doble clic en `panel.cmd` de la carpeta, o `panel.command` en Mac):
`.venv\Scripts\python.exe scripts\panel.py` (Mac: `.venv/bin/python scripts/panel.py`).
Abre solo su navegador en `http://127.0.0.1:8790` (si ese puerto está ocupado, el siguiente: míralo en la salida).
Dile en dos líneas: «este es tu panel, solo funciona en tu ordenador; aquí pondrás la clave ahora, verás tus vídeos y
elegirás colores, voz y música. Déjalo abierto».

## 5. Clave de ElevenLabs (recomendada, no obligatoria)
Explica en dos frases: ElevenLabs pone la voz buena a los vídeos; la cuenta gratis vale para probar (unos 10 minutos de
voz al mes, sin uso comercial; para publicar en una cuenta que gane dinero hace falta el plan Starter).
**Si no tiene cuenta, no quiere hacerla ahora o algo falla, no te pares:** sin clave el kit usa una voz gratuita de
prueba (Microsoft Edge, sin cuenta; si no hay internet, la del sistema). Dile que suena peor, que no entiende
`[excited]` ni `[whispers]` y que es para practicar; la clave la puede poner luego con este mismo paso. Sigue al 6.
1. Si no tiene cuenta: https://elevenlabs.io/app/sign-up (con Google es un clic).
2. Que vaya a https://elevenlabs.io/app/settings/api-keys → **Create API key**, le ponga un nombre (p. ej. «vídeos»),
   deje los permisos por defecto (o al menos Text to Speech y Voices) y pulse crear. Que la **copie** con el botón de
   copiar (ElevenLabs solo la enseña una vez). Que no la pegue en el chat.
3. **En el panel** (paso 4b): pestaña Mi marca → bloque Voz → que la pegue en el campo de la clave (sale con
   asteriscos) y pulse guardar. El panel la comprueba con ElevenLabs y la guarda en `.env`; si no vale, lo dice ahí.
   Cuando te diga «guardada», compruébalo tú con `scripts\python-gpu.cmd scripts\clave_elevenlabs.py --comprobar`
   (enseña solo el principio y el final) y dile cuántos créditos le quedan.
4. Sin panel, por el portapapeles: con la clave copiada, lanza `scripts\python-gpu.cmd scripts\clave_elevenlabs.py`
   (la lee, la comprueba y la guarda igual). Si dice que no hay clave en el portapapeles, que la copie otra vez.

## 6. Primera prueba: Pip sin gastar nada
`scripts\python-gpu.cmd scripts\probar_mascota.py ejemplo hoja` → enséñale la hoja de expresiones de **Pip**
(`salida/mascotas/ejemplo/`) y explica que es la mascota de ejemplo y que con /mascota se crea la suya.

## 7. Vídeo de prueba (con clave, gasta ~700 créditos de ElevenLabs; sin clave, gratis con la voz de prueba)
Pide OK y lanza en una sola orden el render y la revisión:
`scripts\python-gpu.cmd scripts\pieza.py render ejemplo e01_puentes-2027` y después
`scripts\python-gpu.cmd scripts\revisar_pieza.py ejemplo e01_puentes-2027`.
- Tarda unos minutos (la primera vez baja además el modelo de Whisper, ~150 MB). Si el portátil va justo de memoria,
  pon `CE_HILOS_RENDER=3` en `.env` antes.
- Ábrele el vídeo: `brands/ejemplo/piezas/e01_puentes-2027/salida/e01_puentes-2027_FINAL.mp4` (Windows: `start ""
  "<ruta>"`; Mac: `open "<ruta>"`).
- Mira tú `salida/revision/hoja_contacto.png` y, si algo se ve o suena mal, arréglalo antes de seguir.
- Con clave, la voz es una de serie de ElevenLabs (Jessica): puede cambiarla por otra de la biblioteca o diseñar la de
  su mascota más adelante. Sin clave, es la voz de prueba de Edge (se cambia en `.env`: `CE_VOZ_EDGE`, `CE_VOZ_EDGE_TONO`).

## 8. Cierre
Resume en 3-4 líneas qué ha quedado instalado y dónde está el vídeo. Dile que en su **panel** (el que ya tiene abierto,
pestaña Mis vídeos) ya sale Pip para verlo y descargarlo, y que en Mi marca puede elegir ya colores, música y voz con
clics. Otro día lo abre con doble clic en `panel.cmd` de la carpeta del kit (Mac: `panel.command`).

Lo normal es que haya clonado el kit en la misma carpeta donde abrió Claude Code (la frase dice «en esta misma
carpeta»): entonces, la próxima vez, que abra Claude Code en esa misma carpeta y ya. Si la carpeta no estaba vacía y lo
clonaste en una subcarpeta `hexia-videos`, dile que **la próxima vez abra Claude Code directamente en esa subcarpeta** (app de escritorio: elegir esa carpeta
al empezar; terminal: `cd` a ella y `claude`), para que cargue las instrucciones del kit y las órdenes /video y
/mascota. En esta sesión, sigue tú los archivos de las skills (`.claude/skills/<nombre>/SKILL.md`) y lee `AGENTS.md`.

Después pregunta, tal cual:

**«¿Me das una idea o la URL de un reel, un short o una noticia? Lo hacemos con Pip. O, si prefieres, montamos antes tu
marca (/marca).»**

Con una idea o una URL, sigue la skill **/video** (`.claude/skills/video/SKILL.md`) con la marca `ejemplo`. Si quiere
su marca, sigue **/marca** (`.claude/skills/marca/SKILL.md`). En los dos casos, recuérdale que la instalación ya ha
gastado bastante conversación: le irá mejor empezar una nueva (`/clear` en Claude Code) y pedirlo ahí.
