# Bloques propios: redes

Generado por `scripts/referencia_motor.py` a partir del código: no se edita a mano. Índice de todos los temas en docs/MOTOR_REFERENCIA.md; el docstring entero de uno, con `referencia_motor.py --ver redes.<nombre>`.

`from engine.production.bloques_propios import redes` (o `B.<nombre>`: bloques los reexporta). Hoja visual: brands/_shared/bloques/propios_redes.png.

**redes** — Llamadas disimuladas a ENVIAR y GUARDAR (el autor, 29-oct-2026: «mostrar alguna animación que apunte a guardar o reenviar para algún amigo, algo disimulado y que incite a hacerlo»).

- `pegatina(cx, cy, lineas, icono='avion', color='var(--acento)', w_max=720, ident='peg', id_icono=None)` — Pegatina de llamada disimulada: círculo del color con un icono blanco y, a su derecha, una o dos líneas (medidas con ajusta, 24 px de margen) sobre papel, centrada en (cx, cy).
- `envio(cx, cy, lineas, color='var(--acento)', w_max=720, ident='env')` — Pegatina de «envíaselo»: la `pegatina` con el avión de papel (el botón de enviar) y un destinatario concreto.
- `marcador_guardar(cx, cy, s=1.0, color='var(--acento)', texto=None, ident='guar')` — Marcador de «guardar» (el icono de las apps) que se RELLENA: contorno de tinta y, encima, el relleno del color en su propio grupo.
