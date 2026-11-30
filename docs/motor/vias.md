# Bloques propios: vias

Generado por `scripts/referencia_motor.py` a partir del código: no se edita a mano. Índice de todos los temas en docs/MOTOR_REFERENCIA.md; el docstring entero de uno, con `referencia_motor.py --ver vias.<nombre>`.

`from engine.production.bloques_propios import vias` (o `B.<nombre>`: bloques los reexporta). Hoja visual: brands/_shared/bloques/propios_vias.png.

**vias** — Vías y tráfico vistos desde arriba (k08m, la que más le gusta al autor; k08, x13): autovía de N carriles con su arcén, coches cenitales con luces de freno e intermitentes animables, ambulancia, bomberos, moto, pasarela, velocímetro, señales…

- `carriles(x0, n=3, w=190)` — x del centro de cada carril de una autovía que empieza en x0 (para poner coches en su sitio).
- `autovia(x0=236, n=3, w=190, y0=-300, y1=2200, arcen=100, arcen_izq=36, biondas=True, rodadas=True, ident=None)` — Autovía vista desde arriba (k08m): n carriles de `w` px desde x0, arcén derecho de `arcen` px (más claro) e izquierdo de `arcen_izq`, líneas continuas en los bordes, discontinuas entre carriles, rodadas gastadas y biondas con postes a los d…
- `hueco_carril(x0, x1, y0, y1, color='var(--ok, #2e9e6b)', ident=None, oculto=False)` — Franja translúcida con bordes discontinuos que marca un hueco o un carril (el carril de emergencia, k08m).
- `coche_cenital(cx, cy, color='var(--oro, var(--acento))', tipo='turismo', s=1.0, giro=0, ident=None, freno=None, intermitentes=None, luces=False, sombra_defs=True)` — Coche visto desde arriba, mirando hacia arriba (k08m), dibujado a mano: sombra, ruedas, carrocería con brillo, capó, lunas con reflejo, techo, retrovisores, faros y pilotos.
- `coches_carril(cx, y0, y1, semilla=1, reserva=(), colores=None, hueco=(34, 74), tipos=(5, 3, 3, 1.4))` — Datos de un carril en retención: [(x, y, color, tipo)] de y0 a y1 con huecos de `hueco` px.
- `carril(cx, y0, y1, semilla=1, ident=None, freno=None, intermitentes=None, luces=False, reserva=(), desvio=0, colores=None, extra='')` — Un carril de coches en retención (k08m): coches de y0 a y1 en un <g id=ident> (para `avanza`/`frena`), con los halos de freno de todos en `freno` (debajo: `enciende`) y los intermitentes en `intermitentes` (encima: `parpadea`).
- `ambulancia_cenital(cx, cy, luces=('az1', 'az2'), s=1.0, giro=0, ident=None)` — Ambulancia vista desde arriba (k08m), 104x224, mira arriba: cabina con luna, caja blanca con cruz roja en el techo, franjas reflectantes amarillas y rojas y barra de luces con dos destellos azules.
- `bomberos_cenital(cx, cy, luces=('bf1', 'bf2'), s=1.0, giro=0, ident=None)` — Camión de bomberos visto desde arriba (k08m), 112x300, mira arriba: cabina roja con luna, escalera blanca encima y barra de luces.
- `moto_cenital(cx, cy, color='var(--rojo, #e2574c)', chaqueta='#6f86b8', s=1.0, giro=0, ident=None)` — Moto vista desde arriba con su piloto (k08), ~52x112, mira arriba: ruedas, depósito de `color`, manillar, chaqueta y casco sin rasgos.
- `pasarela(y0=1340, y1=1480, x0=-1900, x1=2100, ident=None)` — Pasarela horizontal vista desde arriba (k08m), de x0 a x1 y de y0 a y1: sombra debajo, losas, bordillos y barandillas (postes oscuros y pasamanos de color).
- `velocimetro(cx, cy, r=116, kmh=50, maximo=120, zona=(0, 12), ident=None, id_aguja='aguja', id_valor='vel', valor=None, unidad='km/h')` — Velocímetro de 0 a `maximo` (k08m): esfera de papel con aro oscuro, marcas cada 10 (número cada 40), una zona de color (`zona`, p.
- `senal_velocidad(cx, cy, num=30, r=66, ident=None)` — Señal de límite de velocidad: disco blanco con aro rojo y la cifra negra (se ajusta al disco).
- `peaton_insignia(cx, cy, r=42, color='var(--oro, var(--acento))', ident=None)` — Insignia redonda con un peatón andando (pictograma sin rasgos), de k08m («a paso de peatón»).
- `coche_perfil(cx, suelo, s=1.0, color='var(--acento)', espejo=False, radar=False, ident=None)` — Coche de perfil con las lunas tintadas (no se ve a nadie), de x13: 446x202 a escala 1, centrado en cx con las ruedas en `suelo`.
- `radar_fijo(x, y, s=1.0, poste=530, ident=None)` — Radar fijo (cinemómetro) de x13: carcasa clara con visera, cristal oscuro, lente, flash y luz roja, sobre un poste de `poste` px.
- `radar_tripode(x, y, s=1.0, ident=None)` — Radar estático de trípode (x13): caja con cristal y lente sobre un trípode.
- `ondas(cx, cy, radios=(70, 125, 180), apertura=32, giro=0, grosor=12, color='var(--acento)', discontinua=True, desvanece=False, ident=None)` — Ondas: arcos abiertos hacia la derecha (girados `giro` grados) desde (cx, cy).
- `tren_cenital(cx=0, cy=0, s=1.0, color='var(--rojo, #e2574c)', giro=0, ident=None)` — Tren visto desde arriba (m11), 80x20 a escala 1, mirando a la derecha (+x): techo blanco con la franja del color, morro con la luna y la junta entre coches.
- `tren_perfil(cx=0, suelo=0, s=1.0, franja='var(--rojo, #e2574c)', espejo=False, ident=None)` — Tren de alta velocidad de perfil (m11), genérico y sin logos: dos coches blancos (el de cabeza con el morro largo), banda de ventanas, franja del color, bogies y pantógrafo.
- `escalera_mecanica(x0, y0, x1, y1, pref='em', ancho=1.0, persona=True, color_persona='var(--rojo, #e2574c)')` — Escalera mecánica de lado (m11, las de Safont en Toledo) que sube de (x0, y0) a (x1, y1): costado gris, peldaños claros, cristal de la barandilla y pasamanos; `ancho` escala el grosor.
- `bus_perfil(cx, suelo, s=1.0, color='#1f5fae', letreros=('001',), pref='bus', espejo=False, ident=None)` — Autobús urbano eléctrico de perfil (m18), genérico y sin logos: carrocería blanca con faldón y franja del color, banda de ventanas, dos puertas de cristal, baterías en el techo, rayo de «eléctrico» y letrero LED de destino en el costado.
- `marquesina(cx, suelo, s=1.0, panel=('001', '7 min'), pref='mq', ident=None)` — Marquesina de autobús (m18): tejadillo, cristal trasero translúcido, banco, poste con la señal de parada y el panel LED de espera colgado del techo con la línea y los minutos.
