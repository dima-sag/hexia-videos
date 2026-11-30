# Bloques propios: casa

Generado por `scripts/referencia_motor.py` a partir del código: no se edita a mano. Índice de todos los temas en docs/MOTOR_REFERENCIA.md; el docstring entero de uno, con `referencia_motor.py --ver casa.<nombre>`.

`from engine.production.bloques_propios import casa` (o `B.<nombre>`: bloques los reexporta). Hoja visual: brands/_shared/bloques/propios_casa.png.

**casa** — Casa y seguridad (k07ab-a, k07): casa de noche con la ventana encendida, ladrones en pictograma (de pie con pasamontañas, corriendo con el saco, tumbado), esposas y la puerta forzada.

- `ladron(cx, cy, s=1.0, brazo='abajo', giro=0, espejo=False, jersey='color-mix(in srgb, var(--carcasa, #101216) 52%, #ffffff)', pompon=True, ident=None)` — Ladrón de pie en pictograma sin rasgos (k07ab-a): bloques.persona con jersey a rayas y pasamontañas oscuro con la franja clara de los ojos (y pompón).
- `ladron_corre(cx, cy, s=1.0, ident=None, espejo=False, saco=True, color='var(--fuerte)', detalle='var(--tenue, #9aa3b2)')` — Ladrón corriendo hacia la derecha con el saco al hombro (k07), pictograma sin cara: gorro y antifaz (`detalle`).
- `lineas_velocidad(x0, x1, ys=(0,), ident=None, color='var(--fuerte)', grosor=9)` — Líneas de velocidad discontinuas de x0 a x1 en cada y de `ys` (detrás de algo que corre).
- `ladron_tumbado(cx, cy, s=1.0, jersey='color-mix(in srgb, var(--carcasa, #101216) 52%, #ffffff)', ident=None)` — El ladrón de ladron() tumbado boca arriba en el suelo, quieto (k07ab-a): cuerpo de lado y la cabeza con el pasamontañas a la izquierda.
- `casa_noche(cx, suelo, s=1.0, ventana=True, dueno=True, puerta='ladron', id_ventana=None, id_dueno=None, id_ladron=None, id_puerta=None, ident=None)` — Casa de noche (k07ab-a), ~600x630 a escala 1, centrada en cx con el suelo en `suelo`: tejado con alero de color, chimenea, muro, ventana encendida con su resplandor y la silueta del dueño a contraluz con un bate en alto (`dueno`), y la puer…
- `esposas(cx, cy, s=1.0, ident=None, giro=-12)` — Esposas de acero (k07): dos aros con su cierre y la cadena, ~320x140 a escala 1, centradas en (cx, cy).
- `puerta_forzada(cx, suelo, s=1.0, rotulo=None, ident=None, id_luz=None)` — Trozo de fachada con la puerta abierta hacia dentro, luz cálida dentro y el marco astillado a la altura de la cerradura (k07), ~380x660 a escala 1, centrado en cx con el suelo en `suelo`.
