# HexIA Vídeos — kit de vídeos cortos con mascota

Kit para hacer Reels, Shorts y TikToks *faceless* hablando con una IA (Claude Code, Gemini en Antigravity o Codex): ilustraciones
animadas fotograma a fotograma en Chromium, voz de ElevenLabs con la boca de la mascota sincronizada, música y efectos,
subtítulos y datos comprobados. **Solo genera los vídeos** (un MP4 en tu PC): publicarlos es cosa tuya, a mano.

Este archivo vale para cualquier agente: Claude Code lo carga desde `CLAUDE.md`; Antigravity y Codex lo leen tal cual.
Si tu herramienta no tiene las órdenes /video, /marca… como comandos, cada una es un archivo de instrucciones: síguelo. Las
skills están en `.claude/skills/` (Claude Code) y repetidas en `.agents/skills/` (Antigravity).

## Lo primero
- Si no existe `.venv/` o `.env`, **la instalación está sin hacer**: propón **/empezar**
  (`.claude/skills/empezar/SKILL.md`). Instala lo que falta, guarda la clave de ElevenLabs y renderiza el vídeo de
  prueba de Pip.
- Para hacer un vídeo desde una idea, desde la URL de un reel/short/TikTok que ha funcionado o desde la URL de una
  noticia: **/video**.
- Para crear la marca propia (de qué va la cuenta, a quién habla, tono, colores, voz, mascota, música): **/marca**.
- Para guardar el estilo de unos vídeos que funcionan como plantilla propia y repetirlo con otros temas: **/plantilla**
  (queda en `brands/<marca>/plantillas/<id>/plantilla.yaml`; /video la usa cuando se pide).
- **El panel** (`panel.cmd`, o `scripts\python-gpu.cmd scripts\panel.py`; Mac: `panel.command`) deja al usuario
  cambiar su marca sin chat (paleta entre 10, mascota, música, voz), ver y descargar sus vídeos y apuntar ideas. Escribe
  en los mismos archivos que /marca. Si lo pide, lánzalo en segundo plano; no hace falta pararlo.
- Para crear la mascota propia: **/mascota** (guía técnica en `MASCOTAS.md`). Mientras, se usa **Pip**
  (`mascota: ejemplo`).

## La marca con la que se trabaja
- **La marca activa** es la que pone `brands/_activa.txt` (una línea con su slug; la escribe /marca). Si no existe,
  `ejemplo` (con Pip). Todo vídeo nuevo es de la marca activa salvo que el usuario diga otra.
- Lo que una marca quiere en todas sus piezas está en `brands/<marca>/config/production.yaml`, en `pieza_base:`
  (estilo, mascota, música, voz…): `pieza.py nueva` ya lo copia en cada pieza nueva. Si el usuario cambia de idea
  («ahora sin música», «otro color»), se cambia ahí y vale para los vídeos siguientes.
- Quién es la marca (tema, público, tono, temas sí y no, reglas propias) está en `config/brand.yaml`: léelo antes de
  proponer ideas o escribir un guion, y respétalo.

## Windows y Mac
Probado en Windows 10/11. En Mac debería funcionar igual, pero no está probado: si algo falla, lee el error y
arréglalo.
- **Python del motor:** en Windows `scripts\python-gpu.cmd …`; en Mac `scripts/python-gpu …` (el mismo comando con `/`).
  En la documentación del motor sale la forma de Windows: en Mac, cámbiala.
- No uses el Python del sistema: siempre el lanzador, que usa `.venv`.

## Carpetas
- `engine/`: el motor (formatos, render por escenas, voz, mascotas). Genérico: no metas nada de una marca aquí.
- `brands/<marca>/`: lo de cada marca: `config/` (identidad, voz), `ideas/ideas.yaml`, `piezas/<id>/` (`pieza.yaml`,
  `ilustraciones/`, `fuentes/` y `salida/`, que es donde sale el vídeo).
- `brands/ejemplo/`: marca de prueba (Pip) con las piezas `e01_puentes-2027` y `e02_prompt-viaje`.
  `brands/_plantilla/`: la base que copia /marca para una marca nueva.
- `brands/_shared/`: fuentes, efectos de sonido (`sfx/`) y música propia del kit por tono (`musica/`: alegre, calma,
  lofi, misterio, tension; sin crédito).
- `brands/_shared/referencias/<nombre>/`: los vídeos de otros que analizas (no se suben a ningún sitio).

## Receta: una pieza de principio a fin
1. **Idea:** apúntala en `brands/<marca>/ideas/ideas.yaml`. Solo se produce lo que el usuario aprueba.
2. **Datos:** cada cifra, abierta en una fuente oficial o con autor, con enlace y cita, en
   `piezas/<id>/fuentes/datos.md`. Nada inventado: si no hay dato fiable, la cifra se cae.
3. **Crear la pieza:** `scripts\python-gpu.cmd scripts\pieza.py nueva <marca> <id> --formato explica --titulo "…"`.
   Antes, `scripts\python-gpu.cmd scripts\pieza.py arranque <marca>` (voz, mascota, música, ids libres) en una orden.
4. **Guion** (voz por escena o por frase en `pieza.yaml`):
   - **gancho fuerte en los 2 primeros segundos**: una pregunta directa, un dato que choque o un conflicto; nunca
     «hoy te explico». La mascota reacciona fuerte desde el fotograma 0;
   - palabra clave en pantalla y en la voz desde el fotograma 0;
   - bucle: la última frase enlaza con la primera y el último fotograma es igual al primero; sin cierre ni logo;
   - frases cortas, sin muchos «…» ni «:» (la voz se para en cada uno); 20-45 s;
   - sin pausas muertas: `pieza.py nueva` ya trae `video: {cierre: -0.03, pausa_max: 0.2}`. La voz, el modelo y el
     bucle van en ese mismo bloque `video:` (con dos, el render se para).
5. **Ilustraciones:** `ilustraciones/_generar.py` escribe un SVG por escena (`ilustraciones/e1.svg`…) y cada escena
   de `pieza.yaml` lo carga con `svg_archivo:`; `anim:` lo anima por palabras de la voz y `codi:` mueve a la mascota en
   esa escena (el nombre de la clave es histórico: vale para cualquier mascota). **Modelo a copiar:**
   `brands/ejemplo/piezas/e02_prompt-viaje` (pieza explica completa: `pieza.yaml`, `ilustraciones/_generar.py`,
   `fuentes/datos.md`). Manual: `engine/production/formats/ESCENAS_SKILL.md`.
   - Antes de dibujar, `docs/MOTOR_REFERENCIA.md` (todos los bloques, efectos, gestos, sonidos y órdenes, sacado del
     código) y, de los anexos `docs/motor/<tema>.md`, solo los temas que uses. El detalle de una función o un gesto:
     `scripts\python-gpu.cmd scripts\referencia_motor.py --ver <nombre>`. No busques en el motor con grep lo que ya está ahí.
     Los dibujos de cada bloque, en `brands/_shared/bloques/catalogo.png` y `propios_<tema>.png`. Si la ficha cita
     algo que el kit no trae (`arte.py`, `docs/ARTE.md`, `pieza.py rehacer|marcar`, plantilla de chollos), ignóralo.
   - Si un bloque encaja, se usa; si el vídeo pide otra cosa, se dibuja a medida.
   - **Zona segura:** la app tapa abajo (y > 1450), la franja derecha (x > 950) y arriba (y < 200). Ahí nada importante.
   - La mascota va con los pies en y=1430, a la izquierda (x 200) o a la derecha (x 800); el dibujo le deja su hueco
     (unos 330 x 480 px por encima de y=1430, en su lado).
6. **Vista previa y render:**
   - `scripts\python-gpu.cmd scripts\pieza.py previa <marca> <id> [--escenas 2,3]`: unos fotogramas de cada escena en
     ~1 min, iguales a los del vídeo. **La primera vista previa ya genera la voz** (gasta ElevenLabs); las siguientes
     solo regeneran las frases que cambies. Se repite hasta que esté bien: es mucho más barato que renderizar.
   - `scripts\python-gpu.cmd scripts\pieza.py render <marca> <id>` y, en la misma orden,
     `scripts\python-gpu.cmd scripts\revisar_pieza.py <marca> <id>` (gancho, hoja de contacto, zona segura, bucle,
     volumen y pausas; mira `salida/revision/primeros.png` y `hoja_contacto.png`).
   - El vídeo queda en `brands/<marca>/piezas/<id>/salida/<id>_FINAL.mp4`. Ábreselo al usuario.
   - No re-renderices entero por un detalle; como mucho un segundo render.
7. **Publicar:** el kit no publica. El usuario sube el MP4 a mano (Instagram, TikTok, YouTube). El texto del post va
   en `caption_texto` de `pieza.yaml` (palabra clave y pregunta en la 1.ª línea y 2-3 hashtags al final);
   `scripts\python-gpu.cmd scripts\pieza.py textos <marca> <id>` lo deja listo en `salida/<id>_PUBLISH.txt`.
   Si la pieza va con `musica: false`, recuérdale que ponga él la música al subirlo.

## Formatos (`formato:` en pieza.yaml; catálogo en `engine/production/formats/catalogo.yaml`)
- **De escenas:** explica (el más versátil), lista, ranking, meses, puentes. Manual: `ESCENAS_SKILL.md`.
- **comparativa** (`COMPARATIVA_SKILL.md`) y **noticia con recorte** (`NOTICIA_RECORTE_SKILL.md`).
- **En desarrollo** (funcionan, pero sin pulir): elige (quiz) y **carrusel** de Instagram (`CARRUSEL_SKILL.md`).
- **Presentador:** la mascota en una esquina que comenta, en cualquiera de ellos, con `presentador:` en la pieza.
- **Imagen real:** clips de bancos libres (`scripts/clips.py`, necesita clave de Pexels o Pixabay), fotos de Wikimedia
  Commons (`scripts/commons.py`), capturas de fuentes (`scripts/captura_fuente.py`) y plano de calles
  (`scripts/plano_osm.py`).
- **Analizar un vídeo de otro:** `scripts/analizar_referencia.py <url>` (procedimiento en `docs/ANALISIS_REFERENCIAS.md`).
- **Audio propio:** `scripts/disenar_voz.py` (voz a medida), `generar_sfx.py` y `generar_musica.py` (efectos y música:
  con la cuenta gratis de ElevenLabs no funcionan; el kit ya trae efectos y música).

## Reglas de estilo que funcionan (cámbialas si el usuario decide otras)
- **Texto:** sin cajas ni fondos detrás de subtítulos y títulos; palabra clave en pantalla desde el fotograma 0.
- **Imagen:** nada «muy IA» ni cutre; sin personas reconocibles que no sean figuras públicas (valen pictogramas y la
  mascota); un cambio visual cada 2-3 s como mucho; fotos solo con licencia libre leída en su página o propias.
- **Mascota:** ningún gesto mudo (cada expresión con su sonido) y siempre dentro de la zona segura.
- **Post:** palabra clave en la 1.ª línea, una pregunta para comentar o guardar y 2-3 hashtags.
- **Copiar de otros:** se copian el tema y la estructura que funcionan; nunca su arte, sus textos literales, su música
  ni su vídeo. Sus cifras se comprueban desde cero.

## Gastar lo justo
- **ElevenLabs cuesta:** la voz se guarda en caché por frase; cambiar una frase solo regenera esa. No regeneres sin motivo.
  Con la cuenta gratis hay ~10 minutos de voz al mes y el audio no se puede usar con fines comerciales.
- **Sin clave de ElevenLabs no se para nada:** el motor usa una voz gratuita de prueba (Microsoft Edge; sin internet, la
  del sistema) y lo avisa al renderizar. No entiende `[excited]` ni `[whispers]` (se quitan solas) y es para practicar.
  La voz se elige en `.env` (`CE_VOZ_EDGE`, `CE_VOZ_EDGE_TONO`, `CE_VOZ_EDGE_RITMO`). Al poner la clave, las frases se
  regeneran con ElevenLabs.
- **Una conversación por vídeo.** Cada mensaje relee toda la conversación, así que una larga gasta mucho más plan.
  Al acabar un vídeo, propón empezar de cero para el siguiente (en Claude Code, `/clear`; en Antigravity, una
  conversación nueva). No se pierde nada: la marca, las ideas y las piezas están en archivos.
- **Tu plan de Claude o de Gemini:** una pieza completa (y más una réplica) gasta bastante. Lee índices y docstrings, no
  archivos enteros; junta varias órdenes en una llamada; usa la vista previa antes que el render.
- **Render:** por CPU, con varios Chromium en paralelo (`CE_HILOS_RENDER` en `.env`, 6 por defecto; en un portátil,
  3-4). Un render a la vez.
- **Claves:** nunca en el chat ni en git. `.env` está en `.gitignore`.

## Cambiar el kit (es suyo: que lo adapte)
El usuario puede pedirte funciones nuevas o cambios en el código del kit. Hazlos, con estas reglas:
- **Lo nuevo, en archivos nuevos** siempre que se pueda (un script propio en `scripts/`, una mascota, un formato, un
  bloque), tocando lo mínimo de los archivos que trae el kit: así las actualizaciones no chocan con lo suyo.
- **Apunta cada cambio en `MIS_CAMBIOS.md`** (en la raíz; créalo si no existe): fecha, archivos, qué hace y por qué.
  Es lo que te permite volver a aplicarlo si una actualización trae otra versión de esos archivos.
- Después de cambiar algo, `scripts\python-gpu.cmd scripts\comprobar_kit.py` y una vista previa de una pieza.
- **Nunca `git push` ni commits a este repositorio**: es del autor del kit y no tiene permiso. Si quiere copia de lo
  suyo en internet, que haga un *fork* en su cuenta de GitHub o que copie la carpeta.

## Actualizar el kit
Solo cuando el usuario lo pide (el panel avisa si hay versión nueva; `CE_KIT_SIN_AVISOS=1` en `.env` lo apaga). Si
pide «actualiza el kit»: `scripts\python-gpu.cmd scripts\actualizar.py --comprobar` y cuéntale qué trae. Si ha cambiado
código del kit (mira `MIS_CAMBIOS.md` y `git status`), explícale que en lo que choque se quedará la versión nueva y la
suya irá a `.copias/` para reaplicarla; con su OK, `scripts\python-gpu.cmd scripts\actualizar.py --si`.
- En sus datos (marcas, configuración, textos) gana lo suyo; en el código, la versión nueva. Sus marcas, piezas,
  ideas, archivos nuevos y `.env` no se tocan.
- Si deja `REAPLICAR.md` en `.copias/<fecha>/`, vuelve a aplicar sus cambios sobre la versión nueva (con
  `MIS_CAMBIOS.md` sabes qué hacía cada uno) y comprueba el kit.
- Para volver a como estaba: `scripts\python-gpu.cmd scripts\actualizar.py --deshacer`.
- Si sale «NO», lee el error y ayúdale; nunca borres nada suyo para resolverlo.

## Política de YouTube
YouTube desmonetiza los canales con contenido «mass-produced or repetitive»: nada de plantillas idénticas entre vídeos
ni pases de fotos con voz; comentario y datos propios en cada pieza. La etiqueta de contenido sintético solo hace falta
si algo parece real (imagen o vídeo realista hecho con IA, una voz que imita a alguien); una mascota animada no la lleva.
