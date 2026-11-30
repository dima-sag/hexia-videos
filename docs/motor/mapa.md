# Bloques propios: mapa

Generado por `scripts/referencia_motor.py` a partir del código: no se edita a mano. Índice de todos los temas en docs/MOTOR_REFERENCIA.md; el docstring entero de uno, con `referencia_motor.py --ver mapa.<nombre>`.

`from engine.production.bloques_propios import mapa` (o `B.<nombre>`: bloques los reexporta). Hoja visual: brands/_shared/bloques/propios_mapa.png.

**mapa** — Mapa y rutas (m08, m06): proyección de lon/lat al lienzo, punto de destino, ruta curva que sale del centro, rótulo con contorno del papel (sin cajas), sierra y río de decorado.

- `proyector(lon0=-3.7038, lat0=40.4168, k=415, centro=(620, 944))` — Función P(lon, lat) → (x, y) en px del lienzo, con escala uniforme (lon × cos lat0) y `k` px por grado de latitud, y (lon0, lat0) en `centro` (m08: Madrid en (620, 944), 1° = 415 px ≈ 3,7 px/km).
- `punto_mapa(x, y, color='var(--rojo, #e2574c)', r=9, nombre=None, grande=False, ident=None)` — Punto de mapa (m08): círculo del color con aro de papel.
- `ruta_d(x0, y0, x1, y1, curva=0.16, salida=20)` — El path de ruta_mapa (por si se quiere usar con `ruta` del motor: un coche que la recorre).
- `ruta_mapa(x0, y0, x1, y1, color='var(--rojo, #e2574c)', curva=0.16, salida=20, grosor=6.5, ident=None, id_flujo=None)` — Ruta curva de (x0, y0) a (x1, y1) (m08): trazo del color sobre un halo de papel, curvada hacia la izquierda del sentido de la marcha (`curva`: fracción del largo; negativa, a la derecha) y saliendo a `salida` px del origen (del borde del pu…
- `rotulo_mapa(x, y, nombre, sub=None, color_sub='var(--rojo, #e2574c)', ancla='start', tam=29, tam_sub=27, ident=None)` — Rótulo de mapa (m08): el nombre en tinta y debajo `sub` (el tiempo, la distancia) en color, con contorno del color del papel en vez de caja (se lee sobre rutas y montes).
- `sierra(puntos, rotulo=None, por_tramo=2, ident=None)` — Sierra de decorado para un mapa (m08): montes triangulares con la cima nevada a lo largo de la línea `puntos` [(x, y)…] y, si se da, su nombre en pequeño y espaciado a lo largo del primer tramo.
- `rio(puntos, nombre=None, grosor=7, ident=None)` — Río de decorado para un mapa (m08): curva suave por `puntos` [(x, y)…] en azul agua y su nombre en cursiva debajo del punto del medio.
- `plano_fondo(D, href='../../fuentes/plano.jpg')` — El plano de calles real de scripts/plano_osm.py (5-nov-2026), con el papel de su color alrededor para que la cámara no se salga.
- `resalta_plano(d, color='var(--rojo, #e2574c)', ident=None)` — El edificio o recinto del sitio (`D["sitios"][0]["contorno"]`), relleno y con borde.
- `ruta_plano(d, color='var(--rojo, #e2574c)', grosor=10, halo='var(--papel, #f7f5f0)', ident=None)` — El camino a pie de plano_osm.py (`D["ruta"]["d"]`) por sus calles, sobre un halo.
