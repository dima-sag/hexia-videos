# Bloques propios: documentos

Generado por `scripts/referencia_motor.py` a partir del código: no se edita a mano. Índice de todos los temas en docs/MOTOR_REFERENCIA.md; el docstring entero de uno, con `referencia_motor.py --ver documentos.<nombre>`.

`from engine.production.bloques_propios import documentos` (o `B.<nombre>`: bloques los reexporta). Hoja visual: brands/_shared/bloques/propios_documentos.png.

**documentos** — Papeles, tarjetas y carteles (f09, k08m, k07ab-a, x16, m09, f07, x11): carta de baja, multa, pastilla con su fuente, tarjeta de embarque, entrada, sobre, cartel de aviso, sello con papel, panel de salidas y paletas que giran (split-flap, f2…

- `carta_baja(x, y, w=380, h=430, titulo='CARTA DE BAJA', frase='Me voy.', giro=0, banda='var(--acento)', ident=None)` — Carta de papel con filo de tinta (f09): banda de color con `titulo`, `frase` grande en cursiva, cuatro renglones y una firma a mano.
- `multa(x, y, importe='200 €', ley='', titulo='MULTA', giro=-4, w=330, h=222, ident='multa', id_importe='importe')` — Tarjeta de multa (k08m): papel con banda roja «MULTA», el importe grande y la ley debajo en pequeño.
- `pastilla(cx, cy, txt, fuente='', tam=34, color='var(--marino, var(--carcasa, #13254a))', ident=None)` — Pastilla oscura con un rótulo en mayúsculas y, debajo, la fuente en pequeño y en color (k08m: hace de pie de fuente que viaja con el dibujo y no salta en los cortes).
- `tarjeta_embarque(x, y, origen='MAD', destino='NYC', detalle='Salida 09:05 · Puerta B12', s=1.0, giro=0, ident=None)` — Tarjeta de embarque sin aerolínea ni marca (x16): 620x264 a escala 1 desde (x, y), con muescas, línea de corte, ORIGEN ✈ DESTINO y código de barras.
- `billete_precio(x, y, origen='MAD', destino='EDI', precio='14 €', cual='la ida', detalle='', nota='', w=900, giro=0, pref='bp', ident=None)` — Billete de avión con el PRECIO grande (chollos, 31-oct-2026): el dibujo de la tarjeta de embarque a lo ancho, ORIGEN ✈ DESTINO arriba, el precio enorme con `cual` («la ida», «ida y vuelta») al lado, `detalle` (directo, meses) y, abajo, la `…
- `ticket_entrada(cx, cy, titulo='ENTRADA', precio='0 €', giro=-6, s=1.0, ident=None)` — Entrada de papel con muescas a los lados, línea de corte, estrella y `titulo` + `precio` (m09), 270x112 a escala 1 centrada en (cx, cy).
- `sobre(x, y, w=118, h=84, ident=None, sello='var(--acento)')` — Sobre cerrado (f07): papel con filo, solapa en V y un lacre del color de `sello` (None: sin lacre).
- `cartel_aviso(x, y, s=1.0, linea1='ZONA', linea2='VIDEOVIGILADA', dibujo=None, giro=0, ident=None)` — Cartel amarillo de aviso con doble marco negro (x11): dos líneas de texto y un pictograma (por defecto, la cámara de vigilancia; `dibujo` = SVG en coordenadas locales centrado en (0, 0), ~150 px).
- `sello_papel(cx, cy, txt, tam=50, giro=-8, color='var(--rojo, #e2574c)', ident=None)` — Sello de goma con su papel detrás (k07ab-a, k08m «LA TRAMPA»): doble contorno del color, sobre un papel casi opaco, para que se lea encima de un dibujo (bloques.sello va sin papel).
- `panel_salidas(x, y, w=940, filas=None, titulo='SALIDAS', hora='08:52', pref='f_', ident='panel')` — Panel de salidas de aeropuerto (x16): fondo casi negro (es un objeto: oscuro en todos los estilos), avión y `titulo` en color, la hora y una fila por vuelo: (hora, destino, estado, color del estado).
- `paletas_dy(alto=96, relleno=3)` — El `dy` de `mueve` que pasa una fila de paletas a su estado siguiente: −(relleno + 1)·alto.
- `fila_paletas(x, y, estados, cols=12, w=68, h=96, hueco=6, tam=None, ident='pal', relleno=3, semilla=1, color='#f6f1e4', fondo=('#2c3550', '#20283d'))` — Una fila de paletas de aeropuerto (split-flap, f24): `cols` casillas de `w`x`h` con una letra cada una; las letras GIRAN de un estado al siguiente pasando por `relleno` letras al azar.
- `panel_paletas(x, y, filas, cols=12, w=68, h=96, hueco=6, paso=None, titulo='SALIDAS', hora='23:58', pref='pal', relleno=3, margen=28, cabecera=78, ident=None, color='#f6f1e4')` — Panel de salidas de PALETAS (split-flap, f24): marco oscuro con `titulo` y `hora` y una fila_paletas por fila, cuyas letras giran al cambiar de estado.
