# Referencia del motor

Generada por `scripts/referencia_motor.py` a partir del código: no se edita a mano. Cada respuesta relee todo el contexto, así que (14-nov-2026):

1. Lee este archivo entero antes de producir.
2. De «Bloques propios», lee SOLO los anexos docs/motor/<tema>.md de los temas que vaya a usar el vídeo.
3. El detalle de una función o de un gesto: `scripts\python-gpu.cmd scripts\referencia_motor.py --ver ajusta vias.autovia codi.lee` (varios nombres en una orden), nunca grep ni sed al motor.

## Órdenes

- **pieza.py** — Comando único para las piezas de cualquier marca (estructura brands/<marca>/piezas/<id>/).
  - `scripts\\python-gpu.cmd scripts\\pieza.py estado [marca]               # tabla: qué hay, en qué estado y qué falta subir`
  - `scripts\\python-gpu.cmd scripts\\pieza.py previa <marca> <id> [--escenas 1,3]   # fotogramas clave de cada escena en segundos, sin render (explica)`
  - `scripts\\python-gpu.cmd scripts\\pieza.py render <marca> <id>          # renderiza (el formato sale de `formato:` en pieza.yaml)`
  - `scripts\\python-gpu.cmd scripts\\pieza.py rehacer <marca> <id> | --pendientes   # lo editado en el panel (ficha.edicion), sin IA`
  - `scripts\\python-gpu.cmd scripts\\pieza.py textos <marca> <id>          # regenera solo los textos de publicación`
  - `scripts\\python-gpu.cmd scripts\\pieza.py marcar <marca> <id> <canal> <estado> [--url U] [--fecha AAAA-MM-DD] [--via manual|api]`
  - `scripts\\python-gpu.cmd scripts\\pieza.py nueva <marca> <id> --formato explica --titulo "…"   # local: --angulo X (esqueleto del ángulo)`
  - `scripts\\python-gpu.cmd scripts\\pieza.py gestos <marca> [<id>]        # portada: primer gesto de las últimas piezas y los libres`
  - `scripts\\python-gpu.cmd scripts\\pieza.py arranque <marca>            # al empezar una pieza: mascota, voz, mundos, música, CTA, ids`
- **revisar_pieza.py** — Toda la revisión de un vídeo renderizado en UNA orden (el autor, 26-oct-2026: «reducir pasos y tokens con la misma calidad»).
  - `scripts\\python-gpu.cmd scripts\\revisar_pieza.py <marca> <id> [--sin-medir] [--fotos 32]`
- **commons.py** — Fotos de Wikimedia Commons para una pieza: buscar, mirar en una hoja de contacto y elegir (sitios concretos).
  - `scripts\\python-gpu.cmd scripts\\commons.py buscar <marca> <pieza> "Pedra de Lume" --slug pedra_lume [--n 16] [--calidad featured,quality,todas] [--en-titulo] [--min-lado 1000]`
  - `scripts\\python-gpu.cmd scripts\\commons.py elegir <marca> <pieza> --slug pedra_lume --elegir 7,8 [--nombres pedra_lume_1,pedra_lume_2] [--foco 0.5,0.55] [--pisar]`
- **clips.py** — Clips de VÍDEO REAL de bancos libres para el fondo de las escenas (engine/production/fondo_video.py).
  - `scripts\\python-gpu.cmd scripts\\clips.py buscar <marca> <pieza> "toledo spain" [--slug toledo] [--n 8] [--vertical] [--min-alto 1080] [--commons] [--sin-filtro]`
  - `scripts\\python-gpu.cmd scripts\\clips.py bajar <marca> <pieza> --slug toledo --elegir 0,3`
  - `scripts\\python-gpu.cmd scripts\\clips.py encuadre <marca> <pieza> fotos/toledo_1.mp4 [--focos 0,0.25,0.5,0.75,1]`
- **plano_osm.py** — Plano de calles REAL de cualquier sitio, para un vídeo (5-nov-2026).
  - `scripts\\python-gpu.cmd scripts\\plano_osm.py --out <pieza>\\fuentes --ciudad Madrid --sitio "Movistar Arena" --desde metro`
  - `scripts\\python-gpu.cmd scripts\\plano_osm.py --out <pieza>\\fuentes --sitio "Sala X@40.4242,-3.6750" --sitio "Retiro@40.4153,-3.6844" \\`
  - `scripts\\python-gpu.cmd scripts\\plano_osm.py --out <pieza>\\fuentes --ciudad Barcelona --nombre plano \\`
- **captura_fuente.py** — Captura una FUENTE para enseñarla en un vídeo: una sentencia (por ECLI o PDF) o una noticia (por URL), a tamaño legible en móvil y con la frase localizada para subrayarla (4-nov-2026; tipos `caso_real` y `noticia_recorte`, manuales en engin…
  - `scripts\\python-gpu.cmd scripts\\captura_fuente.py --ecli ECLI:ES:APCU:2026:323 --out <pieza>\\fuentes --nombre fallo ^`
  - `scripts\\python-gpu.cmd scripts\\captura_fuente.py --url https://… --out <pieza>\\fuentes --nombre titular ^`
- **captura_boe.py** — Captura un artículo del BOE (texto consolidado) para las piezas legales: «Lo dice la ley» con la frase subrayada.
  - `scripts\\python-gpu.cmd scripts\\captura_boe.py --boe BOE-A-2007-20555 --articulo 102 ^`
- **catalogo_bloques.py** — Hojas de contacto de los bloques SVG → brands/_shared/bloques/.
  - `scripts\\python-gpu.cmd scripts\\catalogo_bloques.py --propios [--tema vias] [--estilo papel] [--carpeta dir]`
- **generar_sfx.py** — Biblioteca de efectos de sonido (ElevenLabs, sound-generation) para el motor de escenas.
  - `scripts\\python-gpu.cmd scripts\\generar_sfx.py            # genera los que falten`
  - `scripts\\python-gpu.cmd scripts\\generar_sfx.py --rehacer pop marcador`

## Animaciones de `explica` (`anim:` de cada escena)

Del docstring de engine/production/formats/explica.py, tal cual:

```
Animaciones (`anim`), cada una sobre un id del SVG:
  dibuja   trazo que se dibuja (stroke-dashoffset)       aparece  fundido + escala suave
  pop      aparece con rebote                              entra_izq/der/arriba/abajo  desliza
  flujo    trazo discontinuo que corre (agua, aire)       gira     rotación continua
  late     pulso continuo (para señalar)                   sale     desaparece                                      subraya  marcador que avanza de izquierda a derecha
  cuenta   número que cuenta hasta su valor (texto del elemento, p. ej. "60 L"); `desde: N` cuenta de N al valor
Movimiento (26-oct-2026: «que siempre se mueva algo»; un efecto de transformación por elemento: para sumar dos,
anídalos en grupos):
  mueve    se desplaza dx,dy (y `escala`, `giro` en grados) en `dur` y se queda (una aguja que baja: `giro`)
  avanza   a vx,vy px/s; `bucle: L` repite; `hasta:` frena
  ruta     recorre el path `ruta: <id>` (`orienta: true`)       rellena  sus hijos entran uno a uno en `dur`
  flota    sube y baja suave (amp, vel)                         balancea oscila girando (amp en grados)
  `curva` (mueve y ruta): sale (por defecto: arranca rápido y frena) | suave | acelera (sale despacio: un coche que
           arranca) | lineal
Un MUNDO que sigue de una escena a otra (26-oct-2026, k08m): el mismo dibujo en varias escenas con `transicion: corte`
(cada escena es una página aparte y cada efecto empieza de cero en ella), y para que no salte en el corte:
  avanza `continua: true`   cuenta desde el principio del VÍDEO, no de la escena (el tráfico sigue igual tras el corte)
  avanza `frena: palabra` + `hasta: palabra`   frena de una palabra a la otra (deceleración uniforme) y se para justo
           en `hasta`; con `para: <px>` se para exactamente a esa distancia de donde está dibujado (la escena
           siguiente lo dibuja ahí: <g transform="translate(…)">); si no da (frenaría hacia atrás) avisa al renderizar
  parpadea luz que se enciende y apaga (`vel` veces por segundo, `fase` 0-1, `min` opacidad; `antes: oculto`):
           sirenas, intermitentes de emergencia
  enciende aparece fundiéndose SIN moverse ni escalar (luces de freno dentro de un grupo que avanza)
  voltea   media vuelta en 3D por el eje vertical en `dur` (27-oct-2026, f15: dar la vuelta al décimo): dos grupos del
           mismo tamaño, uno con `cara: frente` (se pliega en la primera mitad y se queda oculto) y otro con
           `cara: dorso` (oculto hasta la mitad y se despliega); `curva` como en mueve (por defecto suave)
Subtítulos sobre un mundo a pantalla completa: spec `subtitulos: contorno` (blancos con borde marino y la palabra
en oro: se leen sobre asfalto, coches y fondo claro a la vez).
El momento: `en: "palabra"` (primera vez que la voz la dice; `palabra#2` = la segunda) o
`en: 1.2` (segundos desde el inicio de la escena). `dur` opcional.
Cámara opcional por escena: `camara: [{en, x, y, zoom}]` (centro y zoom del lienzo).
```

Efectos que entiende el JS: aparece, avanza, balancea, crece, cuenta, despliega, dibuja, enciende, entra_abajo, entra_arriba, entra_der, entra_izq, escribe, flota, flujo, gira, late, mueve, parpadea, pop, rellena, resalta, ruta, sale, subraya, voltea.

Cada animación puede llevar `sonido: <nombre>` (abajo) y `sonido_db`; `sonido: false` la deja muda.

## Bloques (`from engine.production import bloques as B`)

El índice de engine/production/bloques.py, tal cual (catálogo visual: brands/_shared/bloques/catalogo.png):

```
ÍNDICE  (x, y en px del lienzo; s = escala; ident = id para animar)
Texto y utilidades
  ancho(txt, tam, peso=800, esp=0)                     px que mide un texto en Inter (sin las etiquetas <tspan>)
  ajusta(txt | [líneas], tam, maximo, peso=800, esp=-1) el tamaño más grande ≤ tam con el que cabe en `maximo` px
  t(x, y, tam, txt, color=FUERTE, peso=800, esp=-1, ancla="start", ident=None, extra="")  <text>; txt va tal cual
  tono(txt, color=ACENTO)                              <tspan> de otro color dentro de t() (la palabra clave)
  esc(txt)                                             escapa & < > de un texto libre antes de meterlo en t()
  g(ident, cuerpo, attrs="")                           <g> con id (para animar)
  miles(n, dec=0) · eur(n, dec=0)                      «1.234,5» · «1.234 €» (negativos con «−»)
  antetitulo(x, y, txt, tam=34, color=TENUE, ancla="start", ident, maximo=None, extra="")  MAYÚSCULAS espaciadas
  subrayado(x, y, w, ident, color=ACENTO, grosor=10)   barra bajo una palabra (efecto `subraya`); w con ancho()
  control(nombre, txt, tam, peso, esp, x0, x1)         apunta en AVISOS si el texto no cabe entre x0 y x1
  guardar(carpeta, escenas, limpiar=False)             escribe {nombre: svg} como .svg y saca los AVISOS
  SOMBRA_FOTO                                          style para texto blanco sobre foto (extra=SOMBRA_FOTO)
Iconos y piezas sueltas
  check(cx, cy, r=46, ident, fondo=OK) · cruz(cx, cy, r=46, ident)   círculo con ✓ / círculo rojo con ✗
  equis(cx, cy, r=70, ident, grosor=16)                aspa roja grande (tacha un dibujo)
  tachon(x1, y1, x2, y2, ident, color=ROJO, grosor=14, mano=True)    tacha una línea (a mano = curva suave)
  candado(cx, cy, s=1, ident, abierto=False)           candado con el cuerpo en ACENTO
  renglones(x, y, w, n, paso=36, alto=14, color=LINEA) «texto» de relleno en un papel
  documento(x, y, w, h, contenido="", ident, giro=0, banda=ACENTO, rotulo="")  papel con banda arriba (banda=None: sin)
  calendario(x, y, num, etiqueta, s=1, ident, id_num, tam=160)      hoja de calendario de 290x330 (num: cuenta)
  sello(cx, cy, txt, color=ROJO, tam=72, ident, giro=-6, sub=None, redondo=False)  sello de goma, sin relleno
  estrella(cx, cy, r, color=ACENTO)                    estrella de 5 puntas
  moneda(cx, cy, r=50, txt="€", arriba="", ident, color=ACENTO, tinta="#fff")  moneda (el texto se ajusta)
  movil(x, y, contenido="", s=1, ident)                móvil de 390x770; contenido en coords del móvil (pantalla 22-368)
  flecha(x1, y1, x2, y2, curva=.25, ident, color=ACENTO, grosor=12, discontinua=False)  curva con punta (#punta)
  bandera(cc, x, y, w, ident, sombra=True)             bandera 3:2 dibujada (alto = w·2/3); cc en BANDERAS
  persona(cx, cy, s=1, color=FUERTE, brazo="abajo"|"arriba"|"ambos", gorra=False, extra="", espejo=False, ident)
                                                       pictograma tipo señal (~300 px de alto, centro del tronco)
  tarjeta(x, y, w, h, borde=ACENTO, ident, contenido="", rx=30, grosor=4)  tarjeta dibujada (relleno translúcido)
  ficha(cx, cy, nombre, cc=None, icono="", w=250, h=184, borde=TENUE, ident, tam=40)  tarjeta con bandera y nombre
Bloques de datos
  barras(filas, x0=80, x1=1000, y0=480, paso=126, maximo=None, pref="")   filas [(cc|None, etiqueta, valor, «texto»)]
      ids {pref}r{k} etiqueta, {pref}b{k} barra (subraya), {pref}v{k} valor (cuenta); valor 0: texto en ROJO, sin barra
  linea_tiempo(hitos, x=118, y0=482, paso=108, x_texto=None, destaca=(-1,), pref="")   vertical, hitos [(fecha, texto)]
      ids {pref}n{k} hito, {pref}s{k} tramo que llega al hito k; los de `destaca` en ROJO con aro (p. ej. «HOY»)
  hemiciclo(total=350, si=339, cx=540, cy=1000, r0=150, r1=430, filas=10, grupos=5, color=ACENTO, pref="h")
      escaños; los `si` se encienden de dentro a fuera por grupos ({pref}0…); los que no, al azar: nada de izq./dcha.
  balanza(cx=540, y=640, media=300, caida=240, alto=510, inclina=0, ident)  dos platillos de 280 px de ancho
  platillos(cx, y, media, caida, inclina) → ((xi, yi), (xd, yd))   centro de cada platillo (para ponerles cosas)
  factura(x, y, w, lineas, titulo="FACTURA", total=None, ident="factura", giro=0, tique=False, paso=96)
      lineas [(concepto, importe[, detalle])], «−…» en ROJO; total (concepto, importe); ids {ident}_l{k}, {ident}_total
      alto = 92 + paso·n (+160 con total, +20 si tique)
  tarjetas_ab(a, b, y=620, w=460, h=660, hueco=40, pref="ab")   dos tarjetas enfrentadas (gancho de k02)
      a/b = dict(nombre, valor, arriba, abajo, cc|icono, color, borde); ids {pref}_a/_b, {pref}_va/_vb (cuenta, late)
  medidor(k, n=5, x=80, y=905, etiqueta="", r=14, paso=50, linea=FUERTE, ident="med_k", sombra=False)  n círculos;
      los k-1 primeros llenos y el k-ésimo con `ident` (anima al llegar); sobre foto: linea="#fff", sombra=True
  opciones(a, b, pregunta="¿Qué prefieres?", y=620, w=460, h=660, comenta="COMENTA", pref="op")  cierre «Comenta X o Y»
      a/b = dict(palabra, sub, nombre, cc|icono); ids {pref}_pregunta, _a/_b, _sa/_sb (subraya), _comenta, _flecha
  foto_sangre(href, ident=None, arriba=560, abajo=820, op_arriba=.62, op_abajo=.9)   foto 9:16 a sangre con degradados
      negros arriba (subtítulos) y abajo (texto); href relativo a salida/_escenas/ o URI de escenas.preparar_foto()
Biblioteca PROPIA (engine/production/bloques_propios/, 26-oct-2026): 97 dibujos sacados de las mejores piezas (k08m,
f09, k07ab-a, m08, m09…) y generalizados, re-exportados aquí: bloques.autovia, carril, coche_cenital, ambulancia_cenital,
pasarela, velocimetro, campo, arbol_cenital, casa_noche, ladron, ladron_corre, currante, tubo, cuadricula, billete,
carta_baja, multa, museo_prado, acueducto, ruta_mapa, reloj, semana… (cada uno, documentado en su función).
  Catálogo por tema: brands/_shared/bloques/propios_<tema>.png · lista con etiquetas: docs/ARTE.md (Biblioteca propia)
  Buscar: scripts\python-gpu.cmd scripts\arte.py buscar "ambulancia" "ladrón con saco" --set propio
Arte (docs/ARTE.md): solo el set `propio` (la biblioteca descargada de emoji e iconos está apagada)
  arte("propio:<nombre>", cx, cy, alto=300, ancho=None, ident, espejo, abajo, margen)
      el EJEMPLO del catálogo de ese bloque, escalado y centrado en (cx, cy) (abajo=True: cy es el suelo), con los
      colores del estilo; sus ids de dentro pasan a «<ident>_<id>». Para dibujarlo a medida: llama a la función.
      guardar() apunta los usados en la pieza (arte_usado.json)
  arte_medidas(id, alto=None, ancho=None) → (ancho, alto) en px con los que saldría
```

## Bloques propios (`from engine.production.bloques_propios import <tema>`)

Hojas visuales: brands/_shared/bloques/propios_<tema>.png. Aquí solo los nombres; la firma y la primera frase de cada uno, en el anexo de su tema (léelo solo si el vídeo usa ese tema); el docstring entero, con `referencia_motor.py --ver <tema>.<nombre>`. Todos se usan también como `B.<nombre>`.

### capturas — Fuentes y comentarios en pantalla (4-nov-2026; tipos `caso_real`, `noticia_recorte` y `comentarios`).

cargar_fuente, recorte_geom, recorte_fuente, ficha_noticia_alto, ficha_noticia, capa_fija, anonimo, comentario_alto, comentario, pestana_serie — detalle: docs/motor/capturas.md

### casa — Casa y seguridad (k07ab-a, k07): casa de noche con la ventana encendida, ladrones en pictograma (de pie con pasamontañas, corriendo con el saco, tumbado), esposas y la puerta forzada.

ladron, ladron_corre, lineas_velocidad, ladron_tumbado, casa_noche, esposas, puerta_forzada — detalle: docs/motor/casa.md

### dinero — Dinero, cuentas y compra (f09, f10, f04, f07, d01): el tubo que se llena por bloques, la cuadrícula de años o casillas, billete, pila de monedas, carrito, etiqueta de precio y máquina de vending.

tubo, cuadricula, billete, pila_monedas, carrito, etiqueta_precio, lata, maquina_vending — detalle: docs/motor/dinero.md

### documentos — Papeles, tarjetas y carteles (f09, k08m, k07ab-a, x16, m09, f07, x11): carta de baja, multa, pastilla con su fuente, tarjeta de embarque, entrada, sobre, cartel de aviso, sello con papel, panel de salidas y paletas que giran (split-flap, f2…

carta_baja, multa, pastilla, tarjeta_embarque, billete_precio, ticket_entrada, sobre, cartel_aviso, sello_papel, panel_salidas, paletas_dy, fila_paletas, panel_paletas — detalle: docs/motor/documentos.md

### edificios — Edificios y monumentos (m08, m09, f10, x15): iconos dibujados a mano de museos y monumentos de Madrid y de sus escapadas (planos, con trazo de tinta, como un mapa ilustrado), el edificio oficial genérico y la tienda con toldo.

museo_prado, museo_reina_sofia, museo_thyssen, palacio_real, museo_arqueologico, museo_traje, museo_sorolla, acueducto, muralla_torres, monasterio, palacio_jardin, catedral_rio, universidad, pueblo_pizarra, muralla_rio, cartuja, plaza_porticada, molinos, circulo_bellas_artes, edificio_espana, palacio_cibeles, hotel_terraza, edificio_ascensor, edificio_oficial, tienda — detalle: docs/motor/edificios.md

### gente — Gente y manos (f09, k07ab-a, k08): currante en pictograma, puño, mano abierta y bocadillo de diálogo.

currante, puno, mano_abierta, bocadillo, pujador, paleta_centro, paleta_baja, paleta_puja — detalle: docs/motor/gente.md

### mapa — Mapa y rutas (m08, m06): proyección de lon/lat al lienzo, punto de destino, ruta curva que sale del centro, rótulo con contorno del papel (sin cajas), sierra y río de decorado.

proyector, punto_mapa, ruta_d, ruta_mapa, rotulo_mapa, sierra, rio, plano_fondo, resalta_plano, ruta_plano — detalle: docs/motor/mapa.md

### naturaleza — Campo y cielo: árboles y campo vistos desde arriba (k08m), sombras de nubes, sol, luna, nube de tormenta y la Tierra (x07, x10, k07, x16, n01).

arbol_cenital, campo, sombras_nubes, sol, luna, nube_tormenta, tierra — detalle: docs/motor/naturaleza.md

### objetos — Objetos y relojes (m09, k07ab-a, k08m, x07, x04, x10, x11, x15, x16, k07, n01, f04): reloj con franjas, tira de la semana, mes, cronómetro, flecha gorda, interrogante, maleta, termómetro, camiseta, paquete, portátil, cámara de vigilancia, p…

reloj, semana, mes_calendario, calendario_precios, cronometro, flecha_gorda, interrogante, prohibido, estallido, corazon, maleta, termometro, camiseta, paquete, portatil, camara_cctv, cuchillo, bate, nota_musical, avion_cenital, carta_baraja, dorso_carta, taza, visor_camara, boton_publicar, mazo_subasta — detalle: docs/motor/objetos.md

### redes — Llamadas disimuladas a ENVIAR y GUARDAR (el autor, 29-oct-2026: «mostrar alguna animación que apunte a guardar o reenviar para algún amigo, algo disimulado y que incite a hacerlo»).

pegatina, envio, marcador_guardar — detalle: docs/motor/redes.md

### vias — Vías y tráfico vistos desde arriba (k08m, la que más le gusta al autor; k08, x13): autovía de N carriles con su arcén, coches cenitales con luces de freno e intermitentes animables, ambulancia, bomberos, moto, pasarela, velocímetro, señales…

carriles, autovia, hueco_carril, coche_cenital, coches_carril, carril, ambulancia_cenital, bomberos_cenital, moto_cenital, pasarela, velocimetro, senal_velocidad, peaton_insignia, coche_perfil, radar_fijo, radar_tripode, ondas, tren_cenital, tren_perfil, escalera_mecanica, bus_perfil, marquesina — detalle: docs/motor/vias.md

### vuelos — Vuelos y chollos (31-oct-2026, plantilla de chollo: engine/production/plantillas/chollo.py).

ancho_b, ajusta_b, tc, circulo_d, circulo_mano, captura_geom, captura_vuelo, billete_vuelo, etiqueta_salida, coloca_etiquetas, arco_d, mapa_rutas, ancho_etiqueta, etiqueta_destino, coloca_cerca, muestras_arcos, mapa_destinos, posiciones_destinos, ancho_etiqueta_red, etiqueta_red, muestras_red, posiciones_red, mapa_red, mini_mapa, titular_precio, precio_gigante, rotulo_icono — detalle: docs/motor/vuelos.md

## Mascotas: gestos (`codi:` de cada escena: `expr`, `momentos: [{en: palabra, expr}]`, `pos`)

Cada gesto lleva su sonido solo (mascotas/comun.py y `SONIDOS` de cada muñeco). Hoja visual de cada una en brands/<marca>/marca/mascota/prueba/hoja_<nombre>.png.

Los de todas: neutro, contento, risa, asombro, horror, miedo, exaltado, enfado, asco, triste, llora, pensativo, duda, idea, senala, senalaArriba, senalaIzq, senalaArribaIzq, mira, lupa, alto, facepalm, encoge, nono, niega, asiente, picaro, susurra, aplaude, euros, dolares, desmayo, movil, veredicto, pulgar, saluda, senal.

- **ejemplo** — Pip, la mascota de EJEMPLO del motor, en 2.5D: una bola de vinilo turquesa con antena de bombilla, patitas y brazos de goma con guantes. Además: ninguno.

## Efectos de sonido (`sonido:` en una animación o una escena; brands/_shared/sfx)

aeropuerto, alarma, alas, aplauso, ascensor, asco, asombro, atasco, aterriza, aula, autovia, avion_despega, bar_madrid, barajar, barrido, biblioteca, billetes, bloque_clic, boing, bosque, cabina_avion, cafeteria, caja_fuerte, caja_registradora, calculadora, calle_madrid, calle_noche, camara_vertical, campana_acierto, campana_ring, campanas_iglesia, carta, cartas_salen, celebra, centro_comercial, cerrojo, chimenea, chiringuito, claxon, clin, coche_arranca, coche_pasa, cocina, colegio, comisaria, contador, contador_2, contador_3, copas, corre, correcto, cremallera, cristal, cronometro, cubiertos, cuenta_atras, dado, datafono, desliza, desmayo, disco_raya, discoteca_lejos, drone_suspense, duda, empuja, encoge, enfado, entra, entra_2, entra_3, error, escaner, escudo, escupe, esposas, estacion_autobuses, estadio, fabrica, feria, firma, fluorescente, frenazo, gafas, gimnasio, glitch, grapadora, grillos, guino, hojea, hospital, hucha_sacude, idea, impacto_grave, impresora, juzgado, kaching, latido, lee, libro_abre, libro_cierra, like, llanto, llaves, lluvia, lluvia_ventana, lupa, maleta, mapa, maquina_escribir, marcador, mazo, megafono, mercadillo_navidad, mercado, metro, moneda_sale, moneda_sola, monedas, monedas_hucha, montana, multa, multitud, museo, nieve_viento, notaria, notif_alerta, notif_campana, notif_mensaje, notificacion, obra, obturador, oficina, olas, pajaros, papel, papel_arruga, papel_rasga, parque_ninos, pasos, pasos_rapidos, pausa_clip, persiana, piscina, play_clip, pop, pop_2, pop_3, pueblo, puerta_abre, puerta_cierra, puerto, rascar, rec_movil, reloj, reloj_fichar, restaurante, revelacion, riser, rotulador, sala_espera, saludo, sello, sello_2, sello_3, sello_goma, sello_pasaporte, sigilo, silbato, sirena_ambulancia, sirena_policia, supermercado, tachan, taquilla, teclado, telefono, terraza_bar, tick, tick_2, tick_3, tiembla, tijeras, timbre, timbre_bici, tormenta, trafico_lluvia, tren, trombon, vapor, veredicto, viento, whoosh, whoosh_2, whoosh_3, zas, zumbido_error

Uno que no esté: scripts/generar_sfx.py (no se inventan nombres).

## Música (`musica: {carpeta: brands/<marca>/musica, tono: <tono>}`)

- _shared: alegre, calma, lofi, misterio, tension
