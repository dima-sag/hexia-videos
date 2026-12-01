# Manual de los formatos de escenas (sobre todo `explica`)

Cada escena es un dibujo SVG de 1080 × 1920 con animaciones atadas a las palabras de la voz. Chromium lo pinta
fotograma a fotograma (30 fps), la mascota se pinta encima y FFmpeg lo junta con la voz, la música y los efectos.
Este manual va de `explica`, el formato más versátil; al final, lo que cambia en los demás.

**Antes de dibujar**, en este orden:
1. `scripts\python-gpu.cmd scripts\pieza.py arranque <marca>`: voz, mascota, música e ids libres, en una orden.
2. `docs/MOTOR_REFERENCIA.md`: bloques de dibujo, efectos, gestos y sonidos, sacado del código. El detalle de uno:
   `scripts\python-gpu.cmd scripts\referencia_motor.py --ver ajusta sello`. Catálogo visual de los bloques en
   `brands/_shared/bloques/` (si no está: `scripts\python-gpu.cmd scripts\catalogo_bloques.py`).
3. **El modelo a copiar: `brands/ejemplo/piezas/e02_prompt-viaje/`** (`pieza.yaml`, `ilustraciones/_generar.py`,
   `fuentes/datos.md`). Un mundo que sigue de escena en escena (el chat de una IA dentro de un móvil gigante), la
   mascota que cruza y reacciona en cada dato, y un final que vuelve al principio.

En Mac, `scripts/python-gpu` en vez de `scripts\python-gpu.cmd`. `run_escenas.py`, `reviews/pending_scripts` y
`data/assets` son de una versión antigua: no los uses. Todo va por `pieza.py`.

## 1. Esqueleto de la pieza
`scripts\python-gpu.cmd scripts\pieza.py nueva <marca> <id> --formato explica --titulo "…"` crea
`brands/<marca>/piezas/<id>/pieza.yaml`. Se completa así (recortado del e02):

```yaml
formato: explica
id: "e02_prompt-viaje"
titulo: "El prompt para que la IA te planee el viaje"
estilo: noche
video:                  # UN solo bloque video: (con dos, el render se para)
  cierre: -0.03         # hueco entre escenas: casi nada
  pausa_max: 0.2        # acorta los silencios de dentro de la frase
  velocidad: 1.08
  loop: true            # bucle: el final enlaza con el principio
presentador: {mascota: ejemplo, pos: izda, escala: 0.66, y: 1430}
musica: {carpeta: brands/_shared/musica, tono: alegre}
escenas:
  - voz: "[excited] Le pides el viaje a la IA y te manda a un museo cerrado."
    svg_archivo: ilustraciones/e1.svg
    transicion: corte
    codi: {pos: izda, expr: senalaArriba, momentos: [{en: museo, expr: mira}, {en: cerrado, expr: horror}]}
    anim:
      - {id: puntos, efecto: flota, en: 0, amp: 8, vel: 2.5}
      - {id: cerrado, efecto: pop, en: cerrado, sonido: sello_goma}
caption_texto: |
  El PROMPT para que la IA te planee el VIAJE ✈️ ¿Qué te falló a ti? 👇
```

| clave de la escena | qué hace |
|---|---|
| `voz` | la frase. Lo que va entre corchetes (`[excited]`, `[whispers]`) se interpreta: ni se lee ni sale en el subtítulo |
| `svg_archivo` | el dibujo, ruta relativa a `pieza.yaml`. Sin ella, la escena sale vacía |
| `anim` | animaciones sobre los ids del SVG (§3) |
| `codi` | la mascota en esa escena. **El nombre es histórico: vale para cualquier mascota, también Pip.** `pos` (izda, dcha, centro o una x), `expr` (gesto de partida) y `momentos: [{en: palabra, expr}]` |
| `transicion` | con la escena anterior: `fundido` (por defecto), `empuje` o `corte`. Si el mundo sigue, `corte` |
| `pausa` | segundos de más al final para dejar leer un dato; solo a propósito |
| `subtitulo` | lo que se lee si no es lo que se dice (la voz dice «cinco por ciento», se lee «5 %»). Las `en:` se buscan en él |
| `camara` | recorrido por el dibujo (§4) |
| `sonido` | el de entrada de la escena (un whoosh por defecto; `false`, mudo) |
| `voz_recorte` | segundos que se quitan al principio de la voz (el suspiro que deja `[excited]`) |
| `fondo` | foto o vídeo real detrás del dibujo: anexo `formats/escenas/VIDEO_REAL.md` |

De la pieza, además: `subtitulos: contorno` (subtítulos blancos con borde, para un mundo con mucho detalle detrás),
`musica` (§7), `cta` (§8) y `caption_texto` (§9). Cada cifra del guion, con su fuente en `fuentes/datos.md`.

**Estilo** (`estilo:`, los `ESTILOS` de `formats/explica.py` o la paleta propia de la marca, `estilos_explica` en su
`production.yaml`, que deja /marca): el de la marca ya viene en la pieza (`pieza_base`); úsalo en toda la cuenta, para
que se reconozca.
- `noche`: gris oscuro y acento naranja; va con casi todo (el del ejemplo).
- `papel`: crema y naranja tostado; dinero, trámites, casa.
- `pizarra`: verde pizarra y tiza amarilla; aprender algo paso a paso.
- `pop`: amarillo intenso; listas rápidas y humor.
- `legal` y `legal_claro`: marino y oro, en oscuro o en claro; normas y papeles oficiales.
- Uno tuyo: `estilos_explica: {nombre: {fondo, texto, fuerte, acento}}` en `brands/<marca>/config/production.yaml`.
En el SVG puedes usar sus colores: `var(--acento)`, `var(--texto)`, `var(--fuerte)`, `var(--tenue)`.

## 2. `_generar.py`: un SVG por escena
```python
"""Ilustraciones de <id>: el mundo es …; la mascota a la izquierda (x 200) salvo en e3 (x 800)."""
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[5]   # ilustraciones > <id> > piezas > <marca> > brands > raíz del kit
sys.path.insert(0, str(RAIZ))                # sin esto, «import engine» falla
from engine.production import bloques as B  # noqa: E402

AQUI = Path(__file__).resolve().parent

def mundo():                                 # el decorado común: el mismo en cada escena
    return '<rect x="70" y="380" width="940" height="1700" rx="72" fill="#0d0f13"/>'

escenas = {}
escenas["e1"] = (B.DEFS + mundo()            # B.DEFS en CADA SVG: sombras, degradados y flechas de los bloques
                 + B.t(560, 1000, 120, "PALABRA", "#ffb347", 900, -2, ident="clave", contorno=("#1b1b22", 10))
                 + B.sello(675, 1170, "CERRADO", color="#e2574c", tam=74, ident="cerrado"))
B.guardar(AQUI, escenas, limpiar=True)       # escribe e1.svg… y avisa de los textos que no caben
```
- Se lanza con `scripts\python-gpu.cmd brands\<marca>\piezas\<id>\ilustraciones\_generar.py`. Después, `previa` y
  `render` lo vuelven a lanzar solos si es más nuevo que sus SVG.
- Lo que se anima va en un grupo con id (`B.g("d0", …)`, o `ident=` en `B.t`), único en el SVG. **Un id que no existe
  no da error: no se mueve nada.** Una palabra de `en:` que no está en la voz, sí: el render se para.
- Texto que venga de fuera, con `B.esc()` (los `&` y `<` rompen el SVG).
- Si un bloque de `MOTOR_REFERENCIA.md` encaja, úsalo; si el vídeo pide otra cosa, dibújala a medida.

## 3. Animaciones (`anim:`)
`{id, efecto, en, dur, retraso, sonido, sonido_db}`. `en`: una palabra de la voz (la primera vez que se dice;
`palabra#2`, la segunda; da igual la tilde y la mayúscula) o segundos desde que empieza la escena.
- **Entradas** (el elemento está invisible hasta su momento): `pop`, `aparece`, `entra_izq|der|arriba|abajo`, `dibuja`
  (trazo), `escribe`, `crece`, `subraya`, `enciende`, `cuenta` (cuenta hasta el número del texto; `desde: N`).
- **Siempre en marcha:** `flota` (amp, vel), `balancea` (amp en grados), `gira`, `late`, `flujo` (trazo discontinuo
  que corre), `avanza` (vx, vy en px/s; `bucle: L`), `parpadea`.
- **Al ritmo de la voz:** `mueve` (dx, dy, `escala`, `giro`; `curva: suave|acelera|lineal`), `ruta` (recorre el
  `<path>` de `ruta: <id>`; `orienta: true`), `rellena` y `despliega` (los hijos de un grupo entran uno a uno),
  `voltea`, `resalta`, `sale`.
- Lo que entra con la misma palabra entra en cascada (0,12 s uno tras otro); `junto: true` lo deja a la vez.
- Un efecto de movimiento por elemento: para sumar dos (`mueve` y `flota`), anida dos grupos.

## 4. Composición y movimiento
- **Un mundo a pantalla completa**, sacado del tema (dónde pasa de verdad lo que cuentas): el dibujo ocupa al menos
  dos tercios del ancho y del alto útil. Lo decorativo puede seguir por la zona que tapa la app; lo importante, no.
- **El mismo mundo de escena en escena** con `transicion: corte`, y encima lo que cambia. En el e02 todo pasa dentro
  del chat: cambian las burbujas, la tarjeta, el mapa.
- **Algo se mueve siempre:** cada escena, al menos un movimiento continuo además de las entradas.
- **Un cambio cada 2-3 s:** algo entra, se mueve o cuenta cuando la voz lo nombra. Ni escenas quietas ni todo de golpe.
- **Sin título fijo en cada escena:** la frase ya está en el subtítulo; en pantalla, la palabra clave, la cifra, el objeto.
- **Cámara:** `camara: [{en: 0, x: 540, y: 1060, zoom: 1}, {en: barrios, x: 540, y: 700, zoom: 1.4}]` pone el punto
  (x, y) del dibujo en el centro de la pantalla y viaja suave de uno al siguiente. Sirve para recorrer un mundo más
  grande que la pantalla (un edificio planta a planta, un mapa). La mascota y los subtítulos no se mueven con ella.
- **La mascota narra:** un gesto en cada dato (`momentos`), cruza de lado al menos una vez (`pos`) y nunca se esconde.
  Al cruzar anda por delante de todo durante ~0,9 s: que no pase por encima de la cifra que se está leyendo (en el
  e02 tapa un instante el «6» de la escena 3; mejor cruzar en una escena con el centro libre).
- **Gestos de Pip** (`expr`): neutro, contento, risa, asombro, horror, miedo, exaltado, enfado, asco, triste, llora,
  pensativo, duda, idea, senala, senalaArriba, senalaIzq, senalaArribaIzq, mira, lupa, alto, facepalm, encoge, nono,
  niega, asiente, picaro, susurra, aplaude, euros, dolares, desmayo, movil, veredicto, pulgar, saluda, senal. Cada uno
  suena solo. Con tu mascota propia, su lista sale en `MOTOR_REFERENCIA.md`.

## 5. Rótulos que se leen
1. **Texto dentro de algo** (tarjeta, etiqueta, pantalla): mídelo. `tam = B.ajusta(txt, 64, ancho_caja - 2 * 24, 800)`
   da el tamaño que cabe; mejor aún, dibuja la caja a partir del texto: `w = B.ancho(txt, tam, 800) + 2 * 32`. Si
   `ajusta` baja de ~60 % del tamaño pensado, parte en dos líneas (`ajusta` acepta una lista) o acorta.
2. **Márgenes:** 24 px como mínimo por lado dentro de cualquier caja, también en las etiquetas giradas; nada cortado
   por el borde de la pantalla.
3. **Tamaño:** lo que hay que leer, a 30 px o más; las cifras clave, enormes (100-300 px).
4. **Sin cajas ni fondos detrás** de títulos, palabras clave ni subtítulos: contraste con el color y con
   `contorno=(color, grosor)` en `B.t`. Lo que es parte del mundo (una burbuja de chat, un cartel, un ticket) sí lleva
   su forma. Sobre un dibujo con detalle, deja limpio el hueco del texto.
5. **La banda de los subtítulos** (y ≈ 220-320, hasta ~380 si ocupan dos líneas): ahí no va ningún rótulo. Con
   cámara, que nada del mundo pase por ahí mientras hay voz.
6. **Dos textos en el mismo sitio:** el que se va (`sale`) termina antes de que entre el nuevo (`retraso`). Si es la
   misma cifra que cambia, `cuenta` sobre el mismo elemento.
7. Los números se leen en pantalla mejor que se oyen: frases cortas y la cifra grande.
`B.guardar` y `revisar_pieza.py` avisan de los textos que no caben, pequeños o en la banda de subtítulos.

## 6. Zona segura y hueco de la mascota
- La app tapa **abajo** (y > 1450: descripción, nombre, audio), la **franja derecha** (x > 950, de y 850 a 1700:
  botones) y **arriba** (y < 200). Ahí, nada importante.
- La mascota va con los pies en y = 1430, a la izquierda (x 200) o a la derecha (x 800). El dibujo le deja libre su
  hueco: unos 330 × 480 px por encima de y = 1430, en su lado. Lo demás, en el lado contrario o más arriba.
- Compruébalo en `salida/revision/zona_segura.png` (pinta en rojo lo tapado) o con
  `scripts\python-gpu.cmd scripts\hoja_zona_segura.py <video> <hoja.png> 2 8 15`.

## 7. Sonido y música
- Cada animación suena sola según su efecto (`pop`, `dibuja` → rotulador, `cuenta` → contador, `mueve` → desliza…) y
  cada gesto de la mascota también. Cambia uno con `sonido: <nombre>`, bájalo con `sonido_db: -6` o cállalo con
  `sonido: false`. Los nombres, de `brands/_shared/sfx/` (lista en `MOTOR_REFERENCIA.md`): no te los inventes.
- **Golpes** para el gancho y los datos: `impacto_grave`, `revelacion`, `glitch`, `disco_raya` (un mito que se rompe),
  `sello_goma`, `correcto`, `error`, `notif_alerta`, `kaching`. `riser` sube durante ~1,9 s: ponlo con `retraso`
  para que acabe justo en el golpe.
- **Ambientes** de 8 s debajo de una escena (`oficina`, `aula`, `hospital`, `supermercado`, `cafeteria`,
  `aeropuerto`, `metro`, `lluvia`, `olas`, `bosque`, `multitud`…): en una animación que empiece con la escena,
  `sonido: oficina` y `sonido_db: -8`. Suena una vez 8 s (aunque cambie la escena); para más, repítelo ~8 s después.
- **Música:** por el tono del vídeo, `musica: {carpeta: brands/_shared/musica, tono: alegre}`. Hay `alegre`, `calma`,
  `lofi`, `misterio` y `tension` (lista al día: `pieza.py arranque`), y el motor elige una pista de ese tono. Para una
  concreta, `musica: {archivo: brands/_shared/musica/lofi_1.mp3}`. Las de la marca van en `brands/<marca>/musica/` y
  se piden con `musica: {carpeta: brands/<marca>/musica, tono: …}`. **Sin música**, `musica: false`: es lo mejor si la
  vas a poner al subirlo, con un audio de moda de Instagram o TikTok. Las pistas del kit son propias, no llevan crédito.

## 8. Gancho, bucle y llamada
- **Gancho en el fotograma 0** (que además es la portada): la palabra clave en pantalla y en la voz, un dato que choque
  o una pregunta directa, y la mascota reaccionando fuerte. Lo que tiene que verse en el fotograma 0 va sin animación
  de entrada: lo que lleva `pop` o `aparece` empieza invisible.
- **Bucle** (`video.loop: true`): la última frase enlaza con la primera («Porque si no…» → «Le pides el viaje a la
  IA…») y la última escena dibuja lo mismo que el primer fotograma (en el e02, `e7` es el gancho sin el sello).
- **Llamada (CTA): una como mucho, y opcional.** Dicha como consejo dentro de una de las últimas frases («Mándaselo a
  quien siempre organiza el viaje») o como un detalle pequeño del dibujo. Nada de «sígueme», «dale a like» ni
  «comparte» al final: rompe el bucle y las plataformas lo castigan. `pieza.py nueva` deja un bloque
  `cta: {tipo, voz, texto}`: `voz` es esa frase (no se añade sola: tiene que estar en la `voz` de su escena) y `texto`,
  un rótulo final que mejor dejar vacío. Sin llamada, borra el bloque; `revisar_pieza.py` avisará y puedes ignorarlo.

## 9. El texto del post
En `explica` solo cuenta **`caption_texto`** (si falta, sale el título a secas); `caption_linea1`, `pregunta` y
`hashtags` los usan los demás formatos, no este. Primera línea con la palabra clave y una pregunta para comentar;
después lo útil (el prompt para copiar, la lista); al final 2-3 hashtags. El crédito de la música no lo escribas: se
añade solo. Si lo cambias con el vídeo ya hecho, `scripts\python-gpu.cmd scripts\pieza.py textos <marca> <id>` rehace
`salida/<id>_PUBLISH.txt` (con el crédito) y `<id>_TIKTOK.txt` (sin él, para subir el vídeo sin música) sin renderizar.

## 10. Vista previa, render y revisión
1. `scripts\python-gpu.cmd scripts\pieza.py previa <marca> <id> [--escenas 2,3]`: unos fotogramas de cada escena en
   `salida/previa/escenas.png` (y `escena_NN.png`, más grandes), iguales a los del vídeo. La primera genera la voz
   (gasta ElevenLabs); las siguientes, solo las frases que cambies. Repite hasta que esté bien: es lo barato.
2. `pieza.py render <marca> <id>` y, en la misma orden, `scripts\python-gpu.cmd scripts\revisar_pieza.py <marca> <id>`.
3. Todo queda en `brands/<marca>/piezas/<id>/salida/`: `<id>_FINAL.mp4`, `<id>_SIN_MUSICA.mp4`, `<id>_portada.png`,
   los textos del post y `revision/` (`primeros.png`: los 2 primeros segundos; `hoja_contacto.png`; `zona_segura.png`;
   `primero_ultimo.png`: el bucle).
4. Mira el gancho, textos que se salen o se pisan, la mascota tapando algo, nada importante en rojo, último fotograma
   igual al primero y pausas. Arregla en `_generar.py` o en `pieza.yaml`, previa de esa escena y, como mucho, un
   segundo render. No re-renderices entero por un detalle.

## 11. Los demás formatos de escenas
| formato | para qué | sus claves |
|---|---|---|
| `lista` | un ítem por escena, foto a sangre y cifra que cuenta | docstring de `formats/lista_fotos.py` |
| `ranking` | clasificación que se revela de abajo arriba | `formats/ranking.py` |
| `meses` | mapa de calor de cosas × meses | `formats/meses.py` |
| `puentes` | el año en un calendario y zoom a cada puente | `formats/puentes.py`; ejemplo `brands/ejemplo/piezas/e01_puentes-2027` |
| `comparativa` | lo que cuesta cada cosa en cada país | `COMPARATIVA_SKILL.md` |
| noticia con recorte | `explica` con el recorte real de la noticia al principio | `NOTICIA_RECORTE_SKILL.md` |

Todos admiten `presentador:`, `musica:` y `video:`, y siguen las reglas de rótulos, zona segura, sonido y revisión de
este manual. La vista previa (`pieza.py previa`) de momento solo va en `explica`.
