# Analizar un vídeo de otro (referencia) y hacer uno mejor

Procedimiento para estudiar un reel, short o TikTok que ha funcionado: primero se mide todo (vídeo, audio y cifras),
después se escribe la lectura, y de ahí sale una pieza propia mejorada. La skill `/video` lo sigue paso a paso.

## 1. Bajar y medir (una orden)
```
scripts\python-gpu.cmd scripts\analizar_referencia.py <url> --nombre <slug> --modelo small
```
- Sirve para **Instagram, TikTok y YouTube** (usa yt-dlp; el vídeo se baja con su audio).
- `--modelo small` transcribe rápido en un portátil; `medium` (por defecto) es más fino con música debajo, pero baja un
  modelo de ~1,5 GB y tarda bastante más.
- Deja en `brands/_shared/referencias/<slug>/`:
  - `video.mp4` e `info.json` (texto del post, me gusta, comentarios, vistas si las da, cuenta, fecha);
  - `transcripcion.json` (Whisper, por CPU);
  - tres hojas: `gancho.png` (0-3 s a 10 fotogramas/s), `segundos.png` (1 por segundo) y `hoja.png` (tras cada corte);
  - `analisis.md` con las métricas.
- **El vídeo ajeno se queda en tu PC y no se republica nunca.** En git (si usas git) solo los `.md`.
- Rehacer el análisis sin volver a bajarlo: `--sin-bajar`.

## 2. Cifras: de dónde sale cada número
| red | yt-dlp da | se mira en el navegador y se apunta con `--…` |
|---|---|---|
| Instagram | me gusta, comentarios, texto, fecha | **vistas:** en la cuadrícula de Reels del perfil → `--vistas`; **seguidores** → `--seguidores` |
| TikTok | vistas, me gusta, comentarios, compartidos | **guardados:** el número del marcador en la página del vídeo → `--guardados` |
| YouTube | vistas, me gusta, comentarios, suscriptores | — |

- Lo que no se ve (compartidos y guardados de Instagram) se deja «—»: no se estima.
- **Contexto:** mira las vistas de los últimos 5-10 vídeos de la cuenta. Si este va muy por encima (10 veces lo
  normal), lo que funciona es el tema y el gancho, no la cuenta. Si todos van igual, es la cuenta.
- **Comentarios:** lee los 15 primeros. ¿Discuten un dato? ¿Contestan a lo que pide el texto? ¿Lo mandan a alguien?

## 3. Mirar y escuchar
- **`gancho.png`:** ¿qué se ve, se lee y se oye en los 2 primeros segundos? ¿Hay voz, texto y movimiento desde el
  fotograma 0? ¿Qué promete o qué pregunta deja abierta?
- **`segundos.png`:** cada escena, cuándo cambia lo que se ve y si hay algún tramo de más de 3 s sin cambios.
- **`analisis.md`:**
  - **ritmo:** palabras/s de cada frase (por debajo de ~2,5/s se hace lento);
  - **pausas:** cuántas, cuánto suman y si las tapan con efectos;
  - **audio:** volumen, música debajo de la voz, efectos y tono de la voz;
  - **guion con tiempos:** busca las frases de relleno, las que no dan información.

## 4. Escribir la lectura (`lectura.md`, junto al análisis)
Apartados: datos · cómo está hecho · por qué ha funcionado · qué falla · qué copiamos · qué hacemos mejor · qué medir
cuando se publique. Y una nota de 0 a 2 en cada punto:
- **Gancho (0-2 s):** voz, texto y movimiento desde el fotograma 0, con una promesa o un choque. Sin «hoy te explico».
- **Relleno:** frases sin información, sobre todo entre los segundos 3 y 12.
- **Pausas:** que no sumen más del 5 % del vídeo.
- **Ritmo:** unas 3,5 palabras/s o más mientras habla, y un cambio visual cada 2-3 s.
- **Texto en pantalla:** se lee en el móvil, la palabra clave resaltada, sin cajas detrás.
- **Final:** en bucle, sin «sígueme» ni pantalla de cierre.
- **Que lo compartan sin pedirlo:** nada de «compártelo», «etiqueta a…» ni «comenta SÍ» (las redes castigan pedir
  interacción). El «para quién» va dentro del contenido: una situación concreta y el mito que casi todos creen,
  corregido. Una sola pregunta abierta en la 1.ª línea del post.
- **Rigor:** cada dato se puede comprobar; las afirmaciones absolutas, matizadas sin perder fuerza.
- **Audio:** unos -14 LUFS y la música 15-20 dB por debajo de la voz.

## 5. Pasarlo a una pieza propia
1. **Idea** en `brands/<marca>/ideas/ideas.yaml`, con el enlace a la referencia.
2. **Datos:** se verifican desde cero con fuentes. No se copian sus cifras.
3. **Guion:** se arregla cada punto de «qué falla». Se copian el tema y la estructura que funcionan; nunca su arte, sus
   textos literales ni su música.
4. **Render y revisión:** compara tu hoja de contacto con su `segundos.png`, y tu análisis con el suyo (el analizador
   acepta un mp4 local: `analizar_referencia.py brands\<marca>\piezas\<id>\salida\<id>_FINAL.mp4 --nombre <id>_nuestro`).
5. **Después de publicar:** apunta las cifras a las 24 h y a los 7 días al final de su `lectura.md`, y pasa lo aprendido
   a las reglas (`AGENTS.md`).

## 6. Imágenes y carruseles
`analisis.md` empieza diciendo qué es (**Tipo de publicación**).
- **Imagen fija puesta como reel** (una infografía o lista quieta con música): el analizador guarda `imagen.jpg`.
  Funciona porque se para a leer y se guarda. Tu versión: un vídeo `explica` con la mascota que **construye la imagen
  por partes** (gancho con lo más sorprendente, cada bloque con su dato) y acaba en la imagen completa, la que se guarda.
- **Foto o carrusel de imágenes:** baja cada diapositiva (`diapositiva_NN.jpg`), hace `diapositivas.png` y saca el texto
  de cada una. Muchas son imágenes generadas por IA: se copian la idea y el orden, nunca sus imágenes. Tu versión: un
  vídeo que recorre las diapositivas o un `carrusel` (manual `engine/production/formats/CARRUSEL_SKILL.md`).
