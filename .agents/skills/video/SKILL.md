---
name: video
description: Hace un vídeo corto con la mascota a partir de una IDEA, de la URL de un reel, short o TikTok que ha funcionado (lo baja, lo mide, explica por qué funcionó y hace una versión propia mejor) o de la URL de una NOTICIA (la enseña al empezar y la mascota la explica). Úsalo cuando el usuario dé una idea de vídeo, pegue un enlace de Instagram, YouTube, TikTok o de una noticia, o diga «replica este vídeo», «comenta esta noticia», «hazme un vídeo de…».
---

# /video: de una idea o una URL a un MP4

Lanzador de Python: Windows `scripts\python-gpu.cmd`, Mac `scripts/python-gpu` (abajo sale la forma de Windows).
Marca: la activa (`brands/_activa.txt`; si no existe, `ejemplo`, con Pip). Lee antes `AGENTS.md` (la receta) y el
`config/brand.yaml` de la marca (tema, público, tono, temas sí y no): el vídeo tiene que encajar ahí. Si la idea no
encaja con su marca, díselo antes de seguir.

Reglas que no se saltan:
- **Nada se publica.** Acaba en un MP4 que el usuario revisa y sube él.
- **Datos comprobados desde cero**, con su fuente, en `fuentes/datos.md`. Nada inventado; si un dato no se sostiene, se
  reformula o se cae. No se copian las cifras de la referencia: se comprueban.
- **De una referencia se copian el tema y la estructura**, nunca su arte, sus textos literales, su música ni su vídeo.
- **ElevenLabs y el plan de IA cuestan:** usa la vista previa antes del render, junta órdenes y no regeneres voces sin
  motivo. **La primera vista previa ya genera la voz:** antes, di cuántos segundos de voz va a gastar (≈ los segundos
  del vídeo; la cuenta gratis da unos 10 minutos al mes). Sin clave no gasta: usa la voz gratuita de prueba (Edge) y
  sigue igual; quita tú las etiquetas `[…]` del guion si quieres, o déjalas (se quitan solas con esa voz).
- Habla con el usuario en cada decisión importante (formato, guion, mascota), con propuestas concretas.

**¿Qué URL es?** Instagram, TikTok o YouTube → réplica (A). Un periódico, una web oficial, una nota de prensa o un
BOE → noticia (A2).

## A. Si te da la URL de un vídeo (réplica)
1. **Bajar y medir** (Instagram, TikTok o YouTube; tarda 1-3 min):
   `scripts\python-gpu.cmd scripts\analizar_referencia.py <url> --nombre <slug> --modelo small`
   - `slug`: corto, sin espacios (el código del enlace vale). Queda en `brands/_shared/referencias/<slug>/`.
   - Si no se puede bajar (privado, borrado, pide sesión), díselo y pídele otro enlace o que te cuente la idea.
   - Si es una foto o un carrusel, el análisis lo dice: la versión propia es un vídeo `explica` que construye la imagen
     por partes (o un `carrusel`).
2. **Mirar:** `gancho.png` (los 2 primeros segundos), `segundos.png` (cada segundo) y `analisis.md` (guion con tiempos,
   ritmo en palabras/s, pausas, audio y cifras). Procedimiento completo: `docs/ANALISIS_REFERENCIAS.md`.
3. **Escribir `lectura.md`** junto al análisis, corta: por qué ha funcionado, qué falla (relleno, pausas, ritmo lento,
   gancho flojo), qué copiamos y qué hacemos mejor. Puntúa 0-2 el gancho, el relleno, las pausas, el ritmo, el texto en
   pantalla y el final en bucle.
4. **Enséñale en 5-6 líneas** por qué funcionó y qué vas a mejorar, y propón el formato (paso C). Sigue con su OK.

## A2. Si te da la URL de una noticia
Formato `explica`, tipo noticia con recorte. Manual: `engine/production/formats/NOTICIA_RECORTE_SKILL.md`, apartados
1-5 y 7. El 6 es de otra herramienta: ignóralo, igual que lo que cite `docs/REPLICAR_REFERENCIA.md` o `dossier_noticia`,
que no vienen en el kit.
1. **Leer la noticia** y buscar la **fuente original**: la nota oficial, el BOE, el estudio o la web del organismo.
   El dato va a esa fuente, no al medio. Con víctimas o tragedias, no se hace: díselo.
2. **Contárselo en 4-5 líneas:** qué ha pasado, el dato clave con su fuente, a quién le toca y por qué, y el giro de la
   mascota. Si la noticia no se sostiene (no hay fuente o la fuente dice otra cosa), díselo y para.
3. **Captura** de la fuente con el dato marcado:
   `scripts\python-gpu.cmd scripts\captura_fuente.py --url <url> --out <pieza>\fuentes --nombre titular --frase "<texto exacto del dato>"`.
   Lo que se enseña depende de quién lo publica (apartado 2 del manual): una nota oficial va en captura; un medio, en
   una ficha propia con «Según X», sin copiar su página.
4. **Guion de 35-50 s:** el titular en pantalla desde el fotograma 0 y, a los 3 s, por qué le toca a quien lo ve. Luego
   la mascota lo explica con un giro y qué hacer. Sigue en C con el formato ya decidido (explica) y en D con los datos.

## B. Si te da una idea
1. Afínala con él en 2-3 preguntas como mucho: a quién va, qué dato o giro sorprende, qué tiene que quedarle a quien lo
   ve. Propón 2-3 ganchos (pregunta directa, dato que choca o conflicto) y que elija.
2. Apunta la idea en `brands/<marca>/ideas/ideas.yaml`.

## C. Elegir el formato (`engine/production/formats/catalogo.yaml`, solo los `listo`)
- **explica** (ilustrado con la mascota): curiosidades, cuentas, pasos, «¿sabías que…?». El más versátil.
- **lista** (cosas o sitios con foto) · **ranking** (cuenta atrás) · **meses** o **puentes** (calendario) ·
  **comparativa** (dos o más cosas frente a frente) · **noticia_recorte** (una noticia con su captura).
- Si nada encaja, explica a medida dentro de `explica` (dibujos propios por escena).
- **Plantillas de la marca** (`brands/<marca>/plantillas/*/plantilla.yaml`, las crea /plantilla desde vídeos que
  funcionan): si la orden pide una («Plantilla de mi marca: X») o la idea encaja con una, léela con su pieza `modelo` y
  síguela tramo a tramo (estructura, ritmo, música), con `plantilla: <id>` en `pieza.yaml`. Van antes que el catálogo.
- Si la orden trae «Plantilla: X (tipo `x` del catálogo)», usa esa. Si dice que la elijas tú, elige y di por qué en
  una línea.
- Si quiere repetir el estilo de un vídeo en muchos vídeos (no solo copiar uno), propón **/plantilla**.

## D. Datos
Haz una lista de las afirmaciones del guion y su nivel:
- **estable** (definiciones, leyes vigentes, historia): de tu conocimiento, con la norma o la fuente citada;
- **cambia con el tiempo** (precios, cuantías, horarios, fechas): una lectura de la fuente oficial por dato, con fecha;
- **dudoso o lista larga**: un subagente de búsqueda (modelo barato) con la lista.
Todo en `brands/<marca>/piezas/<id>/fuentes/datos.md` (fuente, enlace, cita corta). Si la idea central resulta falsa,
díselo y para: un vídeo falso no vale.

## E. Producir
1. `scripts\python-gpu.cmd scripts\pieza.py arranque <marca>` (voz, mascota, música, id libre) y
   `scripts\python-gpu.cmd scripts\pieza.py nueva <marca> <id> --formato <f> --titulo "…"` en una orden.
   - La plantilla ya trae `video: {cierre, pausa_max}`; añade ahí la voz si no la coge de la marca. Un solo bloque `video:`.
   - Con mascota: `presentador: {mascota: ejemplo, …}` (o la suya), una expresión por frase y gestos en las palabras clave.
2. **Guion** (enséñaselo antes de seguir): gancho en los 2 primeros segundos con voz, texto y movimiento desde el
   fotograma 0; sin relleno; 25-40 s; frases cortas; final que enlaza con el principio (bucle); una pregunta abierta para
   el post. Si es réplica, que mejore cada punto de «qué falla».
3. **Ilustraciones** (`ilustraciones/_generar.py`): copia la estructura de la pieza modelo
   `brands/ejemplo/piezas/e02_prompt-viaje` (un SVG por escena, `svg_archivo:`, `anim:` por palabras, `codi:` para la
   mascota). Antes de dibujar, lee `docs/MOTOR_REFERENCIA.md` (bloques, efectos, gestos y
   sonidos) y los anexos `docs/motor/<tema>.md` que toquen. Un mundo a pantalla completa por vídeo, algo moviéndose
   siempre, un cambio cada 2-3 s, rótulos medidos con `bloques.ajusta()`, nada en la banda de subtítulos y nada
   importante en la zona que tapa la app. Manual: `engine/production/formats/ESCENAS_SKILL.md`.
4. **Música:** si la marca la fija en `pieza_base`, ya va en la pieza. Si no, por el tono del vídeo:
   `musica: {carpeta: brands/_shared/musica, tono: alegre|calma|lofi|misterio|tension}`. Sin música (la pone él al
   subirlo): `musica: false`.
5. **Vista previa:** `scripts\python-gpu.cmd scripts\pieza.py previa <marca> <id>` → mira `salida/previa/escenas.png`,
   arregla y repite solo las escenas tocadas (`--escenas 2,3`). No renderices para colocar cosas.
6. **Render y revisión en una orden:** `pieza.py render <marca> <id>` y `revisar_pieza.py <marca> <id>`. Mira
   `salida/revision/primeros.png` y `hoja_contacto.png`, y los avisos (pausas > 5 %, voz que no empieza en 0, ritmo
   lento, volumen, bucle roto). Arregla sin re-renderizar entero por un detalle; como mucho un segundo render.
7. Si era una réplica, `revisar_pieza.py` ya mide tu vídeo en `brands/_shared/referencias/<id>_nuestro/analisis.md`:
   compáralo con el de la referencia y añade a `lectura.md` «Nuestra versión» (duración, pausas, ritmo).

## F. Entregar
Ábrele el MP4 (`salida/<id>_FINAL.mp4`) y dale, listo para copiar, el texto del post (`caption_texto` en la pieza;
`pieza.py textos <marca> <id>` lo deja en `salida/<id>_PUBLISH.txt`): palabra clave y pregunta en la 1.ª línea, 2-3
hashtags. Si va sin música, recuérdale que la ponga al subirlo.
Pregunta qué cambiaría; cada cambio, con la vista previa primero.

Cuando el vídeo esté terminado, dile que para el siguiente es mejor empezar una conversación nueva (`/clear` en Claude
Code): gasta mucho menos plan y no se pierde nada, porque la marca, las ideas y las piezas están en la carpeta. Si aún
trabaja con `ejemplo` (Pip), propón montar su marca con **/marca** antes del siguiente.
