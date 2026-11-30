# Bloques propios: objetos

Generado por `scripts/referencia_motor.py` a partir del código: no se edita a mano. Índice de todos los temas en docs/MOTOR_REFERENCIA.md; el docstring entero de uno, con `referencia_motor.py --ver objetos.<nombre>`.

`from engine.production.bloques_propios import objetos` (o `B.<nombre>`: bloques los reexporta). Hoja visual: brands/_shared/bloques/propios_objetos.png.

**objetos** — Objetos y relojes (m09, k07ab-a, k08m, x07, x04, x10, x11, x15, x16, k07, n01, f04): reloj con franjas, tira de la semana, mes, cronómetro, flecha gorda, interrogante, maleta, termómetro, camiseta, paquete, portátil, cámara de vigilancia, p…

- `reloj(cx, cy, r=148, franjas=(), agujas=((10, 10, None),), numeros=True, pref='arc', ident=None)` — Reloj de pared (m09): esfera de papel con filo de tinta, marcas, 12-3-6-9 y franjas de color por dentro del borde (`franjas` = [(hora_ini, hora_fin, color)], cada una en <g id="{pref}{k}"> → `dibuja`/`aparece`).
- `semana(x0, y, encendidos='LMXJV', cerrados='', paso=60, r=22, color='var(--rojo, #e2574c)', ids=None, tam=None, ident=None)` — Tira de días L M X J V S D (m09): encendido = círculo lleno del color con la letra en blanco; apagado = solo el contorno; cerrado = tachado en rojo.
- `mes_calendario(x, y, dias=31, primero=0, marcados=(), cw=72, ch=64, hueco=10, cabecera=True, pref='d', ident=None)` — Mes en cuadrícula de 7 columnas (x07): cabecera L M X J V S D, un papel por día y los `marcados` (números de día) en color de acento.
- `calendario_precios(x, y, anio, mes, precios, baratos=5, cw=128, ch=112, hueco=8, titulo=None, moneda='€', pref='cp', ident=None)` — Mes con el precio de cada día (chollos, 31-oct-2026): cabecera con el mes y el año, L M X J V S D, y en cada día su número pequeño arriba y el precio abajo; sin dato, la celda apagada.
- `cronometro(cx, cy, r=92, id_aguja='aguja', ident=None, giro_aguja=0)` — Cronómetro (k07ab-a): esfera de papel con aro oscuro, corona y botón arriba, marcas cada 30° y la aguja en `giro_aguja` grados.
- `flecha_gorda(cx, cy, dir='der', largo=120, s=1.0, color='var(--oro, var(--acento))', borde='var(--marino, var(--carcasa, #13254a))', ident=None)` — Flecha gorda de color con borde oscuro (k08m): se lee sobre asfalto, coches o fondo claro.
- `interrogante(cx, cy, r=44, ident=None, color='var(--oro, var(--acento))', borde='var(--marino, var(--carcasa, #13254a))')` — Círculo de color con borde oscuro y un «?» (k08m).
- `prohibido(cx, cy, dibujo='', r=84, ident=None)` — Señal de prohibido (x11): círculo de papel con un dibujo dentro (`dibujo`, en coordenadas del lienzo o puesto con un transform) y encima el aro y la barra rojos.
- `estallido(cx, cy, r=120, ident=None, color='var(--acento)', centro='#efbf45')` — Estallido de cómic (n01): estrella de 12 puntas del acento y otra de 8 dentro, con filo de tinta.
- `corazon(cx, cy, s=1.0, ident=None, latido=True, color='var(--rojo, #e2574c)')` — Corazón (k07) con la línea de un latido en blanco (`latido`), ~160x125 a escala 1.
- `maleta(x, y, s=1.0, ident=None, color='#c8553d')` — Maleta de viaje (x07): asa, dos correas, pegatinas del acento y ruedas; 240x360 a escala 1 desde (x, y).
- `termometro(x, y, s=1.0, ident=None, nivel=0.75)` — Termómetro de cristal con la columna roja (x07; `nivel` 0-1), 104x316 a escala 1 desde (x, y).
- `camiseta(x, y, color='var(--acento)', s=1.0, ident=None)` — Camiseta plana (x04), ~190x190 a escala 1: (x, y) = el centro del cuello.
- `paquete(x, y, s=1.0, ident=None)` — Caja de cartón en perspectiva isométrica con su cinta (x04), 330x360 a escala 1 desde (x, y).
- `portatil(cx, cy, s=1.0, pantalla='', ident=None)` — Portátil de frente (x10): (cx, cy) = centro del borde de la base; pantalla de 272x172 (de x −136 a 136 y de y −188 a −16 en coordenadas locales) para meter `pantalla`.
- `camara_cctv(x, y, ang=-20, s=1.0, ident=None)` — Cámara de vigilancia de pared (x11): soporte hacia la derecha (la pared) y el objetivo a la izquierda, girada `ang` grados.
- `cuchillo(cx, cy, s=1.0, giro=0, ident=None)` — Cuchillo de cocina tumbado, hoja a la derecha (k07ab-a), ~270x34 a escala 1 centrado en (cx, cy).
- `bate(cx, cy, s=1.0, giro=0, ident=None)` — Bate de madera tumbado, punta gorda a la derecha (k07ab-a), ~265x56 a escala 1 centrado en (cx, cy).
- `nota_musical(x, y, k=1.0, giro=-10, color='var(--acento)', ident=None)` — Corchea (x15): cabeza, plica y bandera; (x, y) = centro de la cabeza; ~70x100 a escala 1.
- `avion_cenital(x, y, s=1.0, rot=0, ident=None, color='var(--marino, var(--carcasa, #13254a))')` — Avión visto desde arriba, morro a la derecha (x16), ~195x156 a escala 1 centrado en (x, y); `rot` grados.
- `carta_baraja(cx, cy, rango='A', palo='corazon', w=150, giro=0, ident=None, sombra=True)` — Carta de la baraja francesa de cara (n01): blanca con filo de tinta, índice (valor + palo) arriba a la izquierda y abajo a la derecha girado, y el palo grande en el centro (J, Q, K: la letra).
- `dorso_carta(cx, cy, w=150, giro=0, ident=None, simbolo='')` — Dorso de carta (n01): del color de acento con celosía, filo claro y un medallón en el centro (`simbolo`: SVG en coordenadas del medallón, radio ~31·w/150; vacío = un rombo).
- `taza(x, y, s=1.0, ident=None, id_vapor=None, vapor=True, color='var(--papel, #f7f5f0)')` — Taza de café con vapor (f04), ~250x250 a escala 1 desde (x, y) (el borde de arriba de la taza; el vapor sube 160 px por encima).
- `visor_camara(x0, y0, x1, y1, id_rec=None, id_tc=None, id_foco=None, tc='0:10', foco=None, id_barra=None, barra_y=1430, zoom='1x')` — Visor de la cámara del móvil (k16): esquinas de encuadre en (x0, y0)-(x1, y1), punto rojo REC con su texto y el contador de tiempo arriba a la izquierda, `foco=(cx, cy, lado)` el cuadro de enfoque amarillo y, debajo de `barra_y`, la barra d…
- `boton_publicar(cx, cy, w=620, ident=None, id_barra=None, id_vistas=None, texto='PUBLICAR', vistas='', color='var(--oro, var(--acento))', tinta='#0b1226', id_rojo=None)` — Botón de publicar de una red genérica (k16): pastilla del color `color` con «PUBLICAR» y una flecha de subida, debajo la barra de subida (vacía, gris; la llena `id_barra` → `subraya` en su `dur`) y, si `vistas`, el contador de vistas con un…
- `mazo_subasta(px, py, s=1.0, ident=None)` — Mazo de madera del subastador (f30), EN ALTO, con la mano en (px, py) y la cabeza arriba a la izquierda.
