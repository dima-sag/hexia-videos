# Bloques propios: gente

Generado por `scripts/referencia_motor.py` a partir del código: no se edita a mano. Índice de todos los temas en docs/MOTOR_REFERENCIA.md; el docstring entero de uno, con `referencia_motor.py --ver gente.<nombre>`.

`from engine.production.bloques_propios import gente` (o `B.<nombre>`: bloques los reexporta). Hoja visual: brands/_shared/bloques/propios_gente.png.

**gente** — Gente y manos (f09, k07ab-a, k08): currante en pictograma, puño, mano abierta y bocadillo de diálogo.

- `currante(cx, pie, s=1.0, chaleco='var(--acento)', casco='#efbf45', ident=None)` — Currante en pictograma sin rasgos (f09): casco amarillo, chaleco con dos bandas reflectantes, piernas, brazos y cabeza de tinta, con filo de tinta y sombra.
- `puno(cx, cy, s=1.0, giro=0, color='var(--acento)', borde='var(--tinta-papel, #1b1b22)', ident=None)` — Puño cerrado de frente (k07ab-a), pictograma: cuatro nudillos, pulgar cruzado y muñeca; ~120x140 a escala 1 centrado en (cx, cy).
- `mano_abierta(cx, cy, s=1.0, giro=0, color='var(--papel, #f7f5f0)', borde='var(--tinta-papel, #1b1b22)', ident=None)` — Mano abierta enseñando la palma (k07ab-a), pictograma sin rasgos: cuatro dedos, pulgar, palma y muñeca; ~150x180 a escala 1 centrada en (cx, cy).
- `bocadillo(x0, y0, x1, y1, cola=None, r=40, color='var(--papel, #f7f5f0)', borde=None, contenido='', ident=None)` — Bocadillo de diálogo redondeado de (x0, y0) a (x1, y1) con la cola en el borde de abajo: cola = (x_base_izq, x_base_dcha, (x_punta, y_punta)); None = sin cola.
- `pujador(cx, base, s=1.0, color='var(--marino, var(--carcasa, #13254a))', butaca='#8c2a35', silueta=None, ident=None)` — Pictograma sentado visto DE ESPALDAS (f30, la sala de subastas): cabeza y tronco sin rasgos y el respaldo de la butaca de terciopelo con su filo dorado.
- `paleta_centro(cx, base, s=1.0, lado=1)` — Centro de la caja de `paleta_puja` (el que usa el motor para girar con `mueve`).
- `paleta_baja(cx, base, s=1.0, lado=1)` — El `mueve` que BAJA la paleta (cae, se encoge y se ladea hacia dentro hasta quedar escondida tras el tronco y el respaldo) y el transform SVG del mismo estado final, para dibujarla ya bajada en las escenas siguientes: {'dy', 'escala', 'giro…
- `paleta_puja(cx, base, s=1.0, lado=1, color='var(--acento)', texto='€', brazo='var(--marino, var(--carcasa, #13254a))', ident=None)` — Brazo en alto con la paleta de puja redonda (f30), para un `pujador` sentado en (cx, base); `lado` 1 = mano derecha, -1 = izquierda.
