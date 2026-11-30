# Bloques propios: edificios

Generado por `scripts/referencia_motor.py` a partir del código: no se edita a mano. Índice de todos los temas en docs/MOTOR_REFERENCIA.md; el docstring entero de uno, con `referencia_motor.py --ver edificios.<nombre>`.

`from engine.production.bloques_propios import edificios` (o `B.<nombre>`: bloques los reexporta). Hoja visual: brands/_shared/bloques/propios_edificios.png.

**edificios** — Edificios y monumentos (m08, m09, f10, x15): iconos dibujados a mano de museos y monumentos de Madrid y de sus escapadas (planos, con trazo de tinta, como un mapa ilustrado), el edificio oficial genérico y la tienda con toldo.

- `museo_prado(cx, suelo, s=1.0, ident=None, sombra=True)` — Museo del Prado (m09): edificio Villanueva de ladrillo con el pórtico de columnas de piedra en el centro.
- `museo_reina_sofia(cx, suelo, s=1.0, ident=None, sombra=True)` — Museo Reina Sofía (m09): el antiguo hospital (bloque de piedra con ventanas en rejilla) y sus dos torres de ascensores de cristal.
- `museo_thyssen(cx, suelo, s=1.0, ident=None, sombra=True)` — Museo Thyssen (m09): el palacio de Villahermosa, fachada salmón con dos plantas de balcones y la puerta.
- `palacio_real(cx, suelo, s=1.0, ident=None, sombra=True)` — Palacio Real (m09): blanco y largo, con pilastras, balaustrada arriba y el cuerpo central más alto.
- `museo_arqueologico(cx, suelo, s=1.0, ident=None, sombra=True)` — Museo Arqueológico Nacional (m09): escalinata, columnas y frontón (vale para cualquier edificio neoclásico).
- `museo_traje(cx, suelo, s=1.0, ident=None, sombra=True)` — Museo del Traje (m09): edificio moderno de los 70, losas horizontales, banda de cristal y pilotes, con un árbol.
- `museo_sorolla(cx, suelo, s=1.0, ident=None, sombra=True)` — Museo Sorolla (m09): la casa con tejado de teja, el jardín delante y una paleta de pintor.
- `acueducto(cx, suelo, s=1.0, ident=None, sombra=True)` — Acueducto (Segovia, m08): dos pisos de arcos de piedra.
- `muralla_torres(cx, suelo, s=1.0, pref=None, ident=None, sombra=True)` — Muralla con almenas y cinco torres (Ávila, m08): lienzo almenado, cuatro cubos redondos y la torre de la puerta.
- `monasterio(cx, suelo, s=1.0, ident=None, sombra=True)` — Monasterio (El Escorial, m08): bloque de piedra con tejado de pizarra, cuatro torres con chapitel y la cúpula.
- `palacio_jardin(cx, suelo, s=1.0, ident=None, sombra=True)` — Palacio con jardín (Aranjuez, m08): palacio rosado con tejado de teja y frontón, parterre con fuente y árboles.
- `catedral_rio(cx, suelo, s=1.0, ident=None, sombra=True)` — Catedral junto al río (Toledo, m08): naves, torres pequeñas, la torre alta con chapitel y el río por delante.
- `universidad(cx, suelo, s=1.0, ident=None, sombra=True)` — Universidad (Alcalá, m08): fachada de piedra con tejado de teja, cuerpo central rematado y la puerta.
- `pueblo_pizarra(cx, suelo, s=1.0, ident=None, sombra=True)` — Pueblo de pizarra (Patones, m08): tres casitas oscuras con tejado a dos aguas sobre una loma.
- `muralla_rio(cx, suelo, s=1.0, ident=None, sombra=True)` — Muralla junto al río (Buitrago, m08): lienzo inclinado con tres torres almenadas y el río abajo.
- `cartuja(cx, suelo, s=1.0, ident=None, sombra=True)` — Cartuja en la sierra (El Paular, Rascafría, m08): montes nevados detrás, el monasterio con su torre y arcos.
- `plaza_porticada(cx, suelo, s=1.0, ident=None, sombra=True)` — Plaza porticada (Chinchón, m08): casas de dos pisos con balconadas verdes corridas y soportales abajo.
- `molinos(cx, suelo, s=1.0, ident=None, sombra=True, pref=None)` — Tres molinos de viento sobre un cerro (Consuegra, m08).
- `circulo_bellas_artes(cx, suelo, s=1.0, ident=None, sombra=True, pref=None)` — Círculo de Bellas Artes (m10): el bloque de piedra de Palacios, la torre de arcos y la Minerva de bronce con su lanza en lo alto (~76x195 a s=1).
- `edificio_espana(cx, suelo, s=1.0, ident=None, sombra=True, pref=None, balcon=True)` — Edificio España (m10): ladrillo rosado con bandas de piedra, alas bajas y la torre central escalonada con sus pináculos (~124x182 a s=1).
- `palacio_cibeles(cx, suelo, s=1.0, ident=None, sombra=True)` — Palacio de Cibeles (m10): palacio blanco con arcos abajo, torres en las esquinas con chapitel de pizarra y la torre central alta del mirador, con sus pináculos (~128x150 a s=1).
- `hotel_terraza(cx, suelo, s=1.0, ident=None, sombra=True, pref=None)` — Hotel moderno con terraza en la azotea (m10, el Ginkgo): torre clara con bandas de cristal, barandilla de cristal arriba y dos sombrillas (~80x160 a s=1).
- `edificio_ascensor(cx, suelo, s=1.0, ident=None, sombra=True, plantas=9, pref=None)` — Edificio visto en corte con sus plantas y el hueco del ascensor (m10, la última planta de Callao): ~110 de ancho y 16 por planta.
- `edificio_oficial(cx, suelo, s=1.0, ident=None, rotulo='', bandera=False)` — Edificio oficial genérico (f10; x15 con mástil): frontón, cornisa, cuatro columnas estriadas y escalinata, de papel con filo de tinta; sin escudo ni logo.
- `tienda(x, y, w=430, h=250, ident=None, color='var(--acento)')` — Tienda o pequeña empresa (f10; x04): fachada de papel con filo, toldo de rayas del acento con borde de ondas, escaparate con reflejo y puerta.
