# Bloques propios: naturaleza

Generado por `scripts/referencia_motor.py` a partir del código: no se edita a mano. Índice de todos los temas en docs/MOTOR_REFERENCIA.md; el docstring entero de uno, con `referencia_motor.py --ver naturaleza.<nombre>`.

`from engine.production.bloques_propios import naturaleza` (o `B.<nombre>`: bloques los reexporta). Hoja visual: brands/_shared/bloques/propios_naturaleza.png.

**naturaleza** — Campo y cielo: árboles y campo vistos desde arriba (k08m), sombras de nubes, sol, luna, nube de tormenta y la Tierra (x07, x10, k07, x16, n01).

- `arbol_cenital(cx, cy, r=70, semilla=1, verdes=('#86a998', '#a7c4b4', '#c4d9cc'), ident=None)` — Árbol visto desde arriba (k08m): copa de cinco lóbulos con borde, luz arriba a la izquierda y sombra proyectada abajo a la derecha.
- `campo(x0, y0, x1, y1, semilla=31, manchas=True, matas=True, flores=True, arboles=True, sin_arboles=(), paso_arboles=(170, 290), suelo=True, recorte=True, ident=None)` — Campo visto desde arriba (k08m) en el rectángulo (x0, y0)-(x1, y1): suelo del color de la marca, manchas de hierba más clara, matas de tres trazos, flores del color de acento y árboles en filas sueltas (`sin_arboles`: tramos (ya, yb) de y s…
- `sombras_nubes(x0, y0, x1, y1, n=9, semilla=5, ident='nubes')` — Sombras de nubes vistas desde arriba (k08m): elipses difuminadas que, con `avanza` (vx≈20, `continua`), cruzan despacio el mundo sin saltar en los cortes.
- `sol(cx, cy, r=62, ident='sol', color='var(--oro, #f2b53a)', filo=False)` — Sol de ocho rayos redondeados con un círculo de luz dentro (x07).
- `luna(cx, cy, r=60, ident=None, estrellas=True, color='var(--oro, #f7d774)', filo=False, lado='izq')` — Media luna con dos destellos (k07, x10, x15).
- `nube_tormenta(cx, cy, s=1.0, ident=None, id_rayo=None, lluvia=True)` — Nube de tormenta con dos gotas y un rayo (x16), ~260x260 a escala 1 centrada en (cx, cy).
- `tierra(cx, cy, r=80, ident=None)` — La Tierra en plano (n01): mar azul, continentes de trazo libre, brillo y filo de tinta, centrada en (cx, cy).
