# Anexo de ESCENAS_SKILL.md: Actualidad en vivo: lo que se sabe a esta hora (el autor, 28-oct-2026)

Sección movida tal cual desde engine/production/formats/ESCENAS_SKILL.md (14-nov-2026), que deja en su sitio
el título y cuándo leerla.

## Actualidad en vivo: lo que se sabe a esta hora (el autor, 28-oct-2026)

el autor, con el accidente de trenes de Urda (Toledo) del 28-oct: «una noticia ilustrativa de lo que ha pasado, lo que
dicen los medios y cómo está la cosa a esta hora», y un tipo para comentar noticias en todas las marcas. Tipo
`actualidad` del catálogo; formato `explica`. Primera pieza: madrid/m14.

- **Para qué marca:** Madrid (lo que pasa en la ciudad o afecta a quien vive en ella), Planifica (huelgas, cortes,
  cambios de viaje), una marca de finanzas (tipos, precios, ayudas que cambian), una marca de derecho (una norma o sentencia nueva, los derechos
  de los afectados). El ángulo es siempre **qué significa para ti**, no la noticia sola.
- **Datos, siempre nivel 2** (subagente `sonnet` con WebSearch en modo extended: es de hoy). Cada dato con fuente y hora,
  guardado en `brands/<marca>/investigacion/<tema>-<fecha>.md` con tres niveles:
  - **oficial** (organismo, operador, juzgado, 112): se dice tal cual, con quién lo dice: «según el Ministerio de
    Transportes, a las 13:00…»;
  - **medios** (agencias y medios de referencia): siempre citados por su nombre, «según RTVE…». Aquí, y solo aquí, se
    nombran medios en pantalla y en el post: son la fuente de la noticia (sin logos);
  - **no confirmado** (cifras que da un solo medio, redes, hipótesis): no se da como hecho. Si una cifra circula y la
    gente la busca, se dice que no es oficial: «circulan cifras sin confirmar; el balance oficial es…».
  - **Causas:** solo lo que digan las autoridades o la comisión que investiga. Nada de «fallo humano» o «falta de
    inversión»: los comentarios de estas noticias se llenan de política y no entramos.
- **«Lo que se sabe hasta ahora», sin reloj** (el autor, 28-oct-2026, en m14: «que diga todo lo que se sabe hasta ahora»,
  para que el vídeo sirva más tarde). La hora va solo pegada al dato que cambia («balance de las 13:05», en la tarjeta
  y en su fuente) y en el post. Justo antes de publicar se vuelven a mirar las cifras; si han cambiado, se cambia la
  frase y se renderiza otra vez (la voz solo de las frases que cambian).
- **Estructura (25-40 s):**
  1. Gancho: qué y dónde, con el mapa del sitio dibujándose («Choque de dos trenes en Toledo. Esto es todo lo que se
     sabe hasta ahora»).
  2. Qué ha pasado: solo lo confirmado (qué trenes, cuándo, qué ha ocurrido).
  3. El balance oficial con su fuente y su hora; si hay otras cifras, que no son oficiales.
  4. Lo que dicen los medios (una o dos cosas, citadas).
  5. Qué cambia para ti: cortes y desde cuándo, qué hacen con los billetes, teléfono de atención a familiares.
  6. Lo que no se sabe todavía (la causa, la investigación) y «lo que se sabe hasta ahora» otra vez.
- **Lo que se ve:** dibujo propio, sobrio: mapa esquemático con la línea y el punto, cronología con horas, tarjetas
  con la cifra y su fuente, el panel de salidas con lo cortado. Fotos reales solo de lugares (la estación, la línea),
  de Commons o Maps. **Nunca:** imágenes del suceso de televisiones o agencias (son suyas), imágenes «realistas»
  hechas con IA (la referencia las usa: parecen fotos y no lo son), heridos ni víctimas, ni la escena recreada.
- **Tono con víctimas (modo sobrio):**
  - la mascota narra, pero pequeña, seria y quieta (`neutro`; `triste` como mucho en la frase de las víctimas), sin
    andar ni gestos;
  - `musica: false` (solo voz) y `sonidos: false` (sin efectos ni sonidos de gesto); transiciones `fundido`;
  - colores apagados, sin rebotes (`pop`) ni elementos de humor; nada de bucle forzado ni gancho de «la última te
    sorprenderá»;
  - el post no pide comentar ni etiquetar: «Comparte para que lo sepa quien viaja hoy», si hay cortes o servicios.
  - Sin víctimas (una huelga, un precio que sube, una norma nueva), tono normal de la marca, con su música y su mascota.
- **Rapidez:** la noticia vale lo que tarda en salir. Datos (~10 min), guion y dibujo (~30 min), render y revisión
  (~20 min); el autor da el visto bueno y se publica. Si a la tarde hay datos nuevos importantes, una segunda pieza con la
  hora nueva, no se edita la publicada.
