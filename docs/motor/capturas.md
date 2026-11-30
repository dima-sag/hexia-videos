# Bloques propios: capturas

Generado por `scripts/referencia_motor.py` a partir del código: no se edita a mano. Índice de todos los temas en docs/MOTOR_REFERENCIA.md; el docstring entero de uno, con `referencia_motor.py --ver capturas.<nombre>`.

`from engine.production.bloques_propios import capturas` (o `B.<nombre>`: bloques los reexporta). Hoja visual: brands/_shared/bloques/propios_capturas.png.

**capturas** — Fuentes y comentarios en pantalla (4-nov-2026; tipos `caso_real`, `noticia_recorte` y `comentarios`).

- `cargar_fuente(carpeta, nombre, ancho_obj=1700)` — Lee la captura de scripts/captura_fuente.py: {href (data: URI), ancho, alto, frases, url, titulo…}.
- `recorte_geom(x, y, w, fuente=None, pad=18, alto_pie=0)` — Medidas de recorte_fuente: {alto, escala, punto(px, py) → (X, Y), rects(frase) → [(X, Y, W, H)]} en el lienzo (sin contar `giro`).
- `recorte_fuente(x, y, w=860, fuente=None, marcadas=(), ocultas=(), pie='', rasgado='abajo', cinta=True, giro=0, foco=False, color='#ffe11a', pref='rec', ident=None, semilla=7)` — Una captura como recorte de papel sobre el mundo (4-nov-2026): rasgada por `rasgado` (abajo, dcha, izq, arriba o combinados; "" = recta), cinta adhesiva arriba, sombra y `pie` (opcional) con la fuente y la fecha.
- `ficha_noticia_alto(w, texto, tam=58, pie='')` — El alto de ficha_noticia(…) con esos datos, para colocarla sin que se salga.
- `ficha_noticia(x, y, w=860, texto='', pie='', marcadas=(), ocultas=(), tam=58, rasgado='abajo', cinta=True, giro=0, color='#ffe11a', pref='fn', ident=None, semilla=7)` — Una noticia de un MEDIO como papel nuestro, sin capturar su página (4-nov-2026): captura de portada, titular y foto es lo de más riesgo (art.
- `capa_fija(cuerpo, subs_y=None)` — Lo que NO se mueve con la cámara (4-nov-2026, k27): `camara` mueve todo el SVG de la escena, y la pestaña de la serie tiene que estar siempre en el mismo sitio.
- `anonimo(nombre, deja=2)` — «@pkmestalkeas» → «@pk•••••»: el nombre de un particular no sale nunca entero (RGPD; empresas y cuentas oficiales que son el tema sí, tal cual).
- `comentario_alto(w, texto, tam=40, imagen=None, alto_imagen=0, pie=True)` — El alto de comentario(…) con esos datos, para apilar tarjetas sin que se pisen.
- `comentario(x, y, w=860, nombre='@us•••••', texto='', red='', cuando='', me_gusta=None, estrellas=None, imagen=None, alto_imagen=0, resalta=(), respuesta=False, empresa=False, oscuro=False, tam=40, giro=0, ident=None)` — Un comentario o reseña como tarjeta nuestra (4-nov-2026), sin el logo ni el diseño de la red: se lee en el móvil y no enseña a nadie.
- `pestana_serie(x=70, y=214, rotulo='CASO', numero=1, color='var(--acento)', tinta='#ffffff', ident=None)` — La pestaña de carpeta «CASO Nº 7» (4-nov-2026): la marca de la serie, en cada vídeo igual y en el mismo sitio, desde el fotograma 0: dice que hay más casos y da motivo para seguir la cuenta.
