# Anexo de ESCENAS_SKILL.md: Vídeo real en escenas y clips de bancos (el autor, 27-oct-2026)

Sección movida tal cual desde engine/production/formats/ESCENAS_SKILL.md (14-nov-2026), que deja en su sitio
el título y cuándo leerla.

## Vídeo real en escenas y clips de bancos (el autor, 27-oct-2026)

el autor: vídeos de lugares «con imágenes y vídeos de calidad combinados con ilustraciones: imágenes de los sitios e
ilustraciones de calidad de cómo llegar». Referencia: `brands/_shared/referencias/Ddvhz0WgHA2/` (un clip real de cada
sitio cada ~2 s, tarjetas tipo polaroid con el tren y el precio, un mapa con la ruta y marcadores numerados).

- **Qué va con qué:**
  - **vídeo real** para enseñar el sitio (vistas, calles, monumentos): el clip ya se mueve solo y se corta cada ~2 s;
  - **foto** (Commons, Maps) si no hay un clip bueno de ese sitio concreto, con Ken Burns para que no esté quieta: entra
    en la misma lista que los clips con `imagen:` y el motor la convierte en clip (abajo);
  - **dibujo propio** para lo que se explica: mapas, rutas y «cómo llegar», precios, horarios, contadores. Va encima del
    vídeo (tarjetas, marcadores, la ruta que se dibuja) o en su propia escena ilustrada. El dibujo sigue siendo la base:
    el vídeo no sustituye al mapa.
- **Sintaxis** (formato `explica`; `fondo:` por escena o para todas):
  ```yaml
  fondo: {video: fotos/toledo_1.mp4, desde: 0.3, velocidad: 0.8, foco: 0.42}      # un clip
  fondo:                                                                           # varios, cortados en la misma escena
    videos:
      - {video: fotos/toledo_2.mp4, desde: 1.0, foco: 0.2}                         # el primero empieza con la escena
      - {video: fotos/segovia_1.mp4, en: "Segovia", foco: 0.45}                    # corta cuando la voz dice «Segovia»
      - {video: fotos/avila_1.mp4, en: "ochenta", velocidad: 0.8}                  # (o `en: 4.2`, en segundos)
      - {imagen: fotos/debod_1.jpg, en: "Debod"}                                   # FOTO: zoom lento 1,03 → 1,15
      - {imagen: fotos/circulo_1.jpg, foco: 0.27, zoom: [1.0, 1.05], mueve: [520, 0]}   # panorámica: barrido
      - {imagen: fotos/callao_1.jpg, zoom: [1.4, 1.62], }                                   # el neón con su marca se queda: NO se difumina (14-nov-2026)
    cada: 2.0          # sin `en`: un corte cada 2 s dando la vuelta a la lista; sin `en` ni `cada`, a partes iguales
    velo: 1.0          # oscurecido de arriba y abajo para leer los textos (0: sin velo)
    interpolar: auto   # auto | movimiento | mezcla | no (cámara lenta, abajo)
  fondo: {imagen: fotos/x.jpg, modo: foto, kenburns: true}                         # foto con zoom lento 1,0 → 1,08
  fondo: {imagen: fotos/x.jpg, modo: foto, zoom: [1.16, 1.08], mueve: [-40, 0]}    # se aleja y va 40 px a la izquierda
  ```
  - Ken Burns: el desplazamiento (`mueve`, px a lo largo de la escena) pide zoom para no enseñar el borde: 40 px a lo
    ancho, ≥1,08. Si no llega, el motor sube el zoom solo.
  - **Fotos en la lista de clips** (28-oct-2026; `fondo_video.foto_a_clip`): `{imagen: …}` se convierte en un clip de
    1080x1920 con zoom y desplazamiento lentos y corta con la voz como un vídeo más. Ya no se copia ningún
    `ilustraciones/_kenburns.py` (los de m10, m11, m13 y c02 eran eso, a mano).
    - `zoom: [z0, z1]` (alternar acercarse y alejarse entre fotos), `mueve: [dx, dy]` px de pantalla a lo largo del
      clip, `foco`/`foco_y` (por defecto el de `fotos/_fotos.json` de fotos_lugares.py), `difumina`: cajas en px de la
      FOTO, SOLO para caras reconocibles o matrículas, nunca para marcas (el autor, 14-nov-2026, m52 y b30: «si hay alguna
      pancarta de alguna marca, no pasa nada… queda mal taparlo»: carteles, neones, pantallas y patrocinadores de una
      imagen real se dejan, y no se descarta una foto icónica por llevarlos), `dur` para alargar el clip (por defecto dura lo que sale en pantalla, mínimo 4 s: así
      va lento, como en m10-m13).
    - Se guarda en `fotos/_kb/` (fuera de git) y no se rehace si no cambia nada: ~6 s por foto la primera vez.
    - Avisa si el borde se come el `mueve` (más zoom o menos desplazamiento) o si la foto se verá blanda.
    - El autor de las fotos de Maps sale solo en el texto del post («📷 Fotos: autor (Google Maps)»), igual que el de
      los clips; el de una foto de Commons también, si se eligió con `scripts/commons.py` (sin ficha en `_fotos.json`,
      va a mano: el render lo avisa).
  - `foco` (0-1): centro horizontal del recorte 9:16 (`foco_y`, el vertical); `zoom` ≥ 1 recorta más (un 4K horizontal
    aguanta ~1,1). Para elegir el foco a ojo: `clips.py encuadre`. `desde`: segundo del clip; `velocidad` < 1, cámara lenta.
  - El SVG de la escena va encima del vídeo con todo lo animado de siempre; la mascota (`codi:`) y los subtítulos,
    encima de todo, igual que siempre. Textos en blanco con sombra (`<filter><feDropShadow …/></filter>`), sin cajas
    detrás. Tarjeta polaroid: un grupo con el marco blanco con sombra, el dibujo dentro (con `clip-path`) y el rótulo
    abajo; `pop` en el grupo de fuera y `balancea` en uno de dentro.
  - Ojo con la zona segura y con lo que tapa: el título va donde el clip tiene cielo o suelo, no encima del monumento.
  - **Si el dibujo tapa todo el fondo en parte de la escena** (m23, plano que se abre con un iris): Chromium alterna PNG
    opacos y con alfa, y FFmpeg se para con «mjpeg … Invalid argument». Basta `opacity=".996"` en la capa que tapa.
- **Cómo va por dentro** (engine/production/fondo_video.py): la página de la escena se captura transparente (PNG con
  alfa) y FFmpeg la pone encima de los clips, recortados a 9:16 alrededor del `foco`, escalados, sin audio y a 30 fps.
  Las escenas sin vídeo no cambian (comprobado el 27-oct: m09 sale igual fotograma a fotograma).
- **Fluidez** (medida fotograma a fotograma, 27-oct): nunca repite un fotograma.
  - Clip de 24/25 fps sin `velocidad`: va a su ritmo (×1,25 / ×1,2), un fotograma suyo por cada uno del vídeo. A
    velocidad 1 exacta repetía uno cada 0,2 s y en un vuelo de dron se notaba el tirón.
  - Cámara lenta: gratis con clips de 50-60 fps (aguantan 0,5). Con 24-30 fps se inventan fotogramas por movimiento:
    ~1 s de CPU por fotograma, en paralelo (1,8 s de cámara lenta ≈ 30 s más de render). `interpolar: mezcla` es casi
    gratis pero deja algo de estela.
  - Clip más corto que su trozo: se ralentiza hasta 0,5 y, si aun así no llega, va y vuelve (avisa: mejor otro clip).
- **Clips de bancos libres** (`scripts/clips.py`):
  ```
  scripts\python-gpu.cmd scripts\clips.py buscar <marca> <pieza> "toledo spain" --slug toledo [--n 8] [--vertical] [--min-alto 1080] [--commons]
  scripts\python-gpu.cmd scripts\clips.py bajar <marca> <pieza> --slug toledo --elegir 0,3
  scripts\python-gpu.cmd scripts\clips.py encuadre <marca> <pieza> fotos/toledo_1.mp4
  ```
  - `buscar`: Pexels y Pixabay (y Wikimedia Commons con `--commons`). Hoja `fotos/_clips_<slug>.jpg`: tres fotogramas
    de cada candidato con el recorte 9:16 en blanco, duración, resolución, fps, alto útil en 9:16, fuente y autor.
  - Avisos de la hoja:
    - gente en primer plano: detector de personas en un fotograma por segundo, con los umbrales de las fotos de lugares;
    - marcas de agua o texto (OCR);
    - el mismo clip subido a dos bancos;
    - lo que se verá blando: un 1920x1080 horizontal da 1080 px de alto en 9:16 y se amplía 1,8x.
    Los que Pixabay marca como hechos con IA, fuera.
  - `bajar`: el archivo más grande hasta 4K, sin audio, a `fotos/<slug>_N.mp4` (fuera de git), con su ficha en
    `fotos/_clips.json` (fuente, página, autor y licencia). El formato añade «🎥 Vídeos: autor (Pexels) · …» al texto
    del post (también `pieza.py textos`).
  - Se elige a ojo, siempre: 4K horizontal (2160 px de alto) o vertical; 50-60 fps si va a ir a cámara lenta; sin gente
    en primer plano; y que se vea el sitio que dice la voz.
- **Licencias:** Pexels License y Pixabay Content License permiten uso comercial sin atribución obligatoria; se guarda el
  autor y se acredita en el post igualmente. Commons: la de cada archivo (CC BY y BY-SA obligan a citar).
- **Qué hay (búsqueda del 27-oct):**
  - Toledo, Segovia y Ávila tienen varios 4K de dron en Pexels: el Alcázar de Toledo a 60 fps, el de Segovia, las
    murallas de Ávila, también en vertical. Casi todo son vistas aéreas; calles, interiores y detalles, poco.
  - Monumentos concretos de Madrid y alrededores (Debod, Almudena, El Escorial, Aranjuez): ninguno con el nombre en
    el título. Los títulos de Pexels son genéricos («aerial view on palace in city» era Toledo): hay que mirar la hoja.
  - Pixabay trae poco de sitios concretos y mezcla homónimos (una Segovia de Nicaragua). Commons: vídeos largos de
    ≤1080p y con gente; casi nunca sirve.
  - Si no hay clip del sitio, foto (Commons o Maps) con Ken Burns.
