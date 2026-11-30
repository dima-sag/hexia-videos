---
name: mascota
description: Crea con el usuario su mascota presentadora animada en 2.5D (el personaje que comenta los vídeos desde una esquina) - concepto, nombre, bocetos para elegir, módulo animado sobre el rig común copiando a Pip, expresiones, sonidos, voz y primera pieza. Úsalo cuando quiera un muñeco propio para su cuenta o cambiar el que tiene.
---

# /mascota: crear tu mascota presentadora

Guía técnica: `MASCOTAS.md` (léela antes, sobre todo el apartado 2). Plantilla: **Pip**,
`engine/production/mascotas/ejemplo.py` + `ejemplo.js` (2.5D). Lanzador: Windows `scripts\python-gpu.cmd`, Mac
`scripts/python-gpu`. Reglas: no animes nada hasta que el usuario elija el diseño en bocetos; un paso cada vez, con
propuestas concretas; antes de generar voces (cuestan créditos) pide OK.

## 1. Concepto (preguntas, de una en una)
1. ¿Para qué cuenta y de qué tema? Si ya tiene marca, lee su `brands/<slug>/config/brand.yaml`.
2. ¿Qué es? Propón 3-4 conceptos ligados al tema (un objeto con cara, un animal típico, algo de su ciudad) con una
   línea de por qué funcionaría. Que elija o proponga otro.
3. Personalidad y forma de hablar (pícaro, sabelotodo, despistado, gruñón tierno…).
4. Nombre: 3-5 propuestas cortas; comprueba que no signifique nada malo en los países de su público.
5. Colores (2-3) que contrasten con el fondo de sus vídeos, y su accesorio.
6. 3-6 gestos propios del tema (lo que solo hace él).

## 2. Bocetos
Dibuja 3-6 variantes estáticas en SVG **ya con volumen** (degradado con la luz arriba a la izquierda, brillo,
sombra de contacto, contorno oscuro, sin borde blanco), con el mismo nivel que Pip (mira
`salida/mascotas/ejemplo/hoja_ejemplo.png`; si no existe, genérala con `probar_mascota.py ejemplo hoja`). Ponlas en una
hoja HTML → PNG con Playwright, en `brands/<slug>/marca/mascota/bocetos/`. Enséñasela y que elija; itera cara,
proporciones y colores hasta que guste. Nada «muy IA» ni realista.

## 3. Módulo animado (copiando a Pip)
1. Copia `ejemplo.py` → `<nombre>.py` y `ejemplo.js` → `<nombre>.js` (minúsculas, sin tildes).
2. Cambia el prefijo de clases e ids (`pp-`, `PP_`) por el suyo en los dos archivos.
3. Dibuja el elegido en el SVG respetando el orden y las clases (tabla de `MASCOTAS.md` §2): mundo y sombras, patas,
   cuerpo, cabeza y cara, brazos delante y efectos.
4. Ajusta las constantes del JS: centro y tamaño del cuerpo, ojos, boca, hombros, largo de brazos y patas, escala de
   guantes y de boca. Si no es una bola, adapta la proyección de la cara a su forma (o cara plana si es plano).
5. Adapta **todas** las expresiones de Pip (mismos nombres: las piezas los usan), sobre todo dónde quedan las manos, y
   añade sus gestos propios como `senal` en Pip (propiedad en `MASCOTA_BASE` y `NEUTRO`, dibujo, animación en `pose()`).
6. Cada gesto nuevo, su sonido en `SONIDOS` (efectos de `brands/_shared/sfx/`) o en `SIN_SONIDO` si es un estado.

## 4. Probar (hasta que dé el OK)
- `probar_mascota.py <nombre> hoja` → revisa cada expresión con él (y que no haya errores ni gestos mudos).
- `probar_mascota.py <nombre> video` → que ande bien, que la boca se lea a tamaño de esquina (mira un recorte
  ampliado), que nada caiga en la zona roja y que se vea bien en fondo claro y oscuro.
- En la esquina derecha (x 800, escala 0,62) nada debe pasar de ~240 unidades a la derecha: mídelo.

## 5. Voz
Dos caminos, que elija:
- **Biblioteca de ElevenLabs** (elevenlabs.io → Voices → Explore): filtra por idioma y acento, escucha, añádela a
  «My Voices» y copia su ID. Con la cuenta gratis valen sobre todo las voces de serie.
- **Diseñada a medida:** `disenar_voz.py --marca <m> --nombre <Nombre> --descripcion "…" --texto "…" --guardar`
  (edad, acento, timbre, energía, personaje; 3 candidatas). Mira antes si su plan incluye el diseño de voces.
Saca una muestra leyendo una frase suya con etiquetas (`[excited]`, `[laughs]`, `[whispers]`) y elige de oído. Apunta
`voice_id` y `model` en `brands/<slug>/config/production.yaml`.

## 6. Primera pieza
Copia `brands/ejemplo/piezas/e01_puentes-2027` a su marca (o haz una con **/video**) con
`presentador: {mascota: <nombre>, …}` y una expresión por frase (gancho con reacción fuerte desde el fotograma 0).
Vista previa (`pieza.py previa`), render y `revisar_pieza.py`.

Guarda en la memoria del proyecto lo decidido (nombre, personalidad, voz y modelo, colores, gestos).
