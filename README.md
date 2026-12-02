<p align="center"><a href="https://hexia.es"><img src="docs/hexia-videos.png" alt="hexia.es Vídeos" width="640"></a></p>

# hexia.es Vídeos: vídeos cortos con mascota, hechos con IA

Un kit de **[hexia.es](https://hexia.es)**.

Haz Reels, Shorts y TikToks con una **mascota animada que habla**, ilustraciones que se mueven al ritmo de la voz,
subtítulos, música y efectos, **hablando con Claude Code** (o con Gemini en Antigravity, o con Codex de ChatGPT). Le das una idea, o el enlace
de un vídeo que ha funcionado, y te prepara el guion, comprueba los datos, dibuja y renderiza. El resultado es un MP4
en tu ordenador; lo subes tú a tus redes.

## Paso a paso
Cada paso es una frase que pegas en Claude Code. Entre paso y paso escribe **`/clear`**: empieza una conversación limpia
(gasta menos plan) y no pierdes nada, todo queda en la carpeta. En Antigravity o Codex, abre una conversación nueva.

### Paso 1 · Instalar (una vez, 15-20 min)
1. Crea una carpeta **vacía** para tus vídeos, por ejemplo `Documentos\hexia-videos` (sin tildes ni espacios).
2. Abre **Claude Code** en esa carpeta: en la app de escritorio, pestaña Code y elige la carpeta; en la terminal, `cd` a
   ella y `claude`. (O Antigravity o Codex con esa carpeta abierta.)
3. Pega esto:

> Clona https://github.com/dima-sag/hexia-videos en esta misma carpeta y sigue las instrucciones de .claude/skills/empezar/SKILL.md

Comprueba qué tienes e instala lo que falta (Python, FFmpeg, paquetes): **di que sí a cada permiso**. Al acabar de
instalar se abre **tu panel** en el navegador: ahí pegas la clave de ElevenLabs (sin que pase por el chat). Luego hace
solo el vídeo de prueba con **Pip**, la mascota de ejemplo, y lo ves en el panel, en «Mis vídeos».

### Paso 2 · Tu marca (10-15 min)
> /marca

Te pregunta de qué va tu cuenta (personal o de un tema), a quién hablas y en qué tono. Eliges paleta de colores, voz y
música, y te deja 5 ideas. Desde aquí, cada vídeo sale con tu marca. (También se cambia en el panel, más abajo.)

### Paso 3 · Tu primer vídeo
> /video un vídeo de 3 trucos para ahorrar en el súper

Con tu idea: comprueba los datos, escribe el guion, dibuja, te enseña una vista previa y, con tu OK, saca el MP4.
El texto del post queda listo para copiar.

### Paso 4 · Replicar un vídeo que ha funcionado
> /video replica este reel: https://www.instagram.com/reel/…

Lo baja, lo mide (gancho, ritmo, pausas, audio), te explica por qué funcionó y hace una versión tuya mejor, con tus
datos comprobados. Vale de Instagram, TikTok o YouTube Shorts.

### Paso 5 · Comentar una noticia
> /video comenta esta noticia: https://…

Pone la noticia en pantalla nada más empezar y la mascota la explica.

### Paso 6 · Tu plantilla
> /plantilla https://… https://…

Con 1-3 vídeos del mismo estilo saca cómo están hechos (gancho, tramos, ritmo, texto, música), lo mejora y lo guarda
como plantilla tuya. Luego: «/video con mi plantilla X sobre …».

### Paso 7 · Tu mascota (tu avatar)
> /mascota

Concepto, bocetos para elegir, animación 2.5D y voz. Lleva su rato: hazlo con calma. Hasta entonces, tus vídeos salen
con Pip.

### Si no tienes nada instalado
Python, FFmpeg y lo demás lo instala la IA en el paso 1. Solo dos cosas van antes:
- **Git**, para clonar. En Windows, Claude Code ya lo pide al instalarse. Si te dice que no encuentra `git`, contesta
  «instala Git con winget y sigue»: Windows te preguntará si permites cambios, dile que sí.
- **En Mac, Homebrew**, porque pide la contraseña del Mac y eso no lo puede escribir la IA. Abre la app **Terminal**,
  pega la orden que sale en [brew.sh](https://brew.sh), pulsa Enter, escribe tu contraseña (no se ve mientras la
  escribes, es normal) y Enter otra vez. Tarda unos minutos y de paso instala Git. Si al final pone «Next steps»,
  pega también esas líneas. Después, el paso 1.

Hace falta Claude Code (o Antigravity, o Codex): instala programas y crea archivos en tu ordenador. El chat normal
(claude.ai, la pestaña Chat de la app, ChatGPT o Gemini) no puede. Abre siempre Claude Code en la carpeta del kit.

## Qué necesitas
- **Windows 10 u 11** (probado). En **Mac** debería funcionar, pero no está probado: antes, Homebrew (arriba).
- **Claude Code** con tu suscripción de Claude (Pro o superior). Probado con él. También deberían servir
  **Antigravity** (con tu cuenta de Google) y **Codex** de OpenAI (con ChatGPT Plus o superior), aunque no están
  probados: si no reconocen `/video` como orden, dile «sigue `.claude/skills/video/SKILL.md` con esta idea: …».
  Ojo: cada vídeo, y sobre todo cada réplica de un vídeo de otro, gasta bastante plan.
- Recomendado: una cuenta de **ElevenLabs** (elevenlabs.io) para la voz buena. La gratis vale para probar: unos 10
  minutos de voz al mes, sin uso comercial; para publicar en una cuenta que gane dinero, el plan Starter. **Sin ella
  también funciona:** el kit usa una voz gratuita de prueba (Microsoft Edge), peor pero suficiente para practicar.
- 5 GB libres y conexión a internet.

## El panel (sin chat)
Doble clic en **`panel.cmd`** (en Mac, `panel.command`): se abre en tu navegador un panel que no sale de tu ordenador.
- **Mi marca:** 10 paletas de colores pintadas con tu mascota, la mascota y su lado, la música (con las pistas para
  escuchar) y la voz: la clave de ElevenLabs (se pega en un campo oculto y se guarda solo en tu ordenador), la voz de
  tu cuenta (lo que cuenta es su ID; el nombre es para ti) y la gratuita, con botón de escuchar.
- **Mis vídeos:** verlos, descargarlos y copiar el texto del post.
- **Ideas:** una idea, el enlace de un vídeo para replicar o el de una noticia, con la plantilla que quieras (o
  automática); al apuntarla se copia la orden para pegarla en el chat. Y crear plantillas nuevas desde vídeos.

Lo que guardas vale para los vídeos nuevos. El guion, los datos y los dibujos se hacen en el chat.

## Actualizar
El kit es tuyo: pídele a la IA las funciones que te falten y adáptalo a lo que necesites (las apunta en
`MIS_CAMBIOS.md`). Nada se actualiza solo. Cuando haya mejoras, el panel lo avisa y tú decides: doble clic en
**`actualizar.cmd`** (Mac: `actualizar.command`) o «actualiza el kit» a la IA.
- Tus marcas, vídeos, ideas, archivos nuevos y tu clave no se tocan.
- Si cambiaste archivos del kit, antes se guarda una copia en `.copias/`. Si la versión nueva cambió esas mismas
  líneas, en tus datos gana lo tuyo y en el código la versión nueva; tu IA puede volver a aplicar tus cambios.
- Si has tocado código, te pregunta antes. Y si algo no te convence, `actualizar.py --deshacer` te devuelve a como
  estabas. ¿No quieres ni el aviso? `CE_KIT_SIN_AVISOS=1` en `.env`.

## Estructura
```
engine/                el motor: formatos, render por escenas, voz, mascotas (rig 2.5D)
scripts/               órdenes: pieza.py (crear, previa, render), analizar_referencia.py, voz, comprobar_kit.py…
brands/ejemplo/        marca de prueba (Pip) con las piezas e01_puentes-2027 y e02_prompt-viaje
brands/_plantilla/     la base de tu marca (la copia /marca)
brands/_shared/        fuentes, efectos de sonido y música del kit
AGENTS.md / CLAUDE.md  instrucciones para la IA (la receta de una pieza y las reglas)
MASCOTAS.md            cómo funcionan y cómo se crean las mascotas
panel.cmd              el panel: tu marca, tus vídeos y tus ideas (panel.command en Mac)
```

## Licencias de lo que trae
- Fuentes de `brands/_shared/fonts/`: Google Fonts (licencia OFL).
- Música de `brands/_shared/musica/`: pistas instrumentales generadas con Eleven Music para este kit; úsalas en tus
  vídeos, sin crédito. Si prefieres poner la música al subir el vídeo (un audio de moda de Instagram o TikTok), haz la
  pieza sin música (`musica: false`; /marca te lo pregunta).
- Efectos de `brands/_shared/sfx/`: generados con ElevenLabs para este kit; úsalos en tus vídeos.

## Más
Guías de IA paso a paso y en español (Claude, Claude Code, ChatGPT, Gemini), cada dato con su fuente, en **[hexia.es](https://hexia.es)**.
