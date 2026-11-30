# Bloques propios: dinero

Generado por `scripts/referencia_motor.py` a partir del código: no se edita a mano. Índice de todos los temas en docs/MOTOR_REFERENCIA.md; el docstring entero de uno, con `referencia_motor.py --ver dinero.<nombre>`.

`from engine.production.bloques_propios import dinero` (o `B.<nombre>`: bloques los reexporta). Hoja visual: brands/_shared/bloques/propios_dinero.png.

**dinero** — Dinero, cuentas y compra (f09, f10, f04, f07, d01): el tubo que se llena por bloques, la cuadrícula de años o casillas, billete, pila de monedas, carrito, etiqueta de precio y máquina de vending.

- `tubo(x, y, w=150, filas=12, columnas=2, llenas=None, paso=28, alto=22, pad=8, gap=6, color='var(--acento)', pref='t', ident=None)` — Tubo de papel con `filas` x `columnas` huecos (f09: 24 meses = 12 filas de 2) y las `llenas` filas de abajo llenas de celdas de color con filo de tinta.
- `cuadricula(x, y, n=30, columnas=6, w=118, h=72, hueco=16, numeros=True, desde=1, estados=None, tam=None, pref='c', ident=None)` — Cuadrícula de n fichas (f09: 30 años cotizados en 6 x 5; f07: casillas) de w x h con `hueco` entre ellas, desde (x, y).
- `billete(x, y, w=420, h=230, texto='€', giro=0, ident=None)` — Billete genérico (f10), sin caras ni escudos: papel del acento muy claro con filo de tinta, marco interior punteado, óvalo central con `texto` grande y el «€» en dos esquinas.
- `pila_monedas(cx, base, n=8, rx=78, ry=24, paso=30, color='var(--acento)', ident=None)` — Pila de n monedas vistas de lado (f04): cada una, canto y cara con filo, desde la de abajo (en `base`).
- `carrito(x, y, s=1.0, ident=None, cajas=True)` — Carrito de la compra con tres cajas dentro (f10), sin marcas: ~420x320 a escala 1 desde (x, y) (arriba a la izquierda).
- `etiqueta_precio(x, y, w=300, h=130, texto='', giro=8, tam=None, color=None, ident=None, contenido='')` — Etiqueta de precio de cartón (f10) con agujero y punta a la izquierda; (x, y) = esquina de arriba a la izquierda.
- `lata(x, yb, color='var(--acento)', s=1.0, ident=None)` — Lata de refresco (d01), 74x120 a escala 1: (x, yb) = esquina de arriba a la izquierda del cuerpo.
- `maquina_vending(x, y, s=1.0, ident=None, color_producto='var(--acento)')` — Máquina de vending (d01), 150x230 a escala 1 desde (x, y) (arriba a la izquierda): carcasa oscura, cristal con 4 x 3 productos, botonera y cajón de salida.
