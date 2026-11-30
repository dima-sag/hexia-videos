# Mascotas presentadoras: cómo funcionan y cómo crear la tuya

Una mascota es un muñeco animado que comenta el vídeo desde una esquina: reacciona, señala lo que pasa arriba, habla
con la boca al ritmo de la voz, cruza de un lado a otro andando y cada gesto suena. Con un gancho fuerte desde el
fotograma 0, es lo que más sube la retención.

El kit trae una de ejemplo, **Pip** (una bola turquesa con antena y bombilla), hecha en **2.5D**: tiene volumen
(luces, sombras, brillos), la cara rueda sobre la bola al girar, brazos y patas con articulaciones de verdad, muelles
(la antena rebota, las manos tienen inercia) y la boca se abre más cuanto más fuerte suena la voz.
Archivos: `engine/production/mascotas/ejemplo.py` + `ejemplo.js`.

Pruébala: `scripts\python-gpu.cmd scripts\probar_mascota.py ejemplo hoja` (todas sus expresiones) y `… ejemplo video`
(un vídeo de movimiento con la zona que tapa la app marcada en rojo), en `salida/mascotas/ejemplo/`.

## 1. Usarla en una pieza
En cualquier formato de escenas (explica, lista, ranking, meses, puentes, elige…), en `pieza.yaml`:

```yaml
presentador:
  mascota: ejemplo          # el nombre del módulo: engine/production/mascotas/<nombre>.py
  pos: dcha                 # dcha (x 800) | izda (x 200) | centro | un número
  escala: 0.62              # 0,6-0,7 en la esquina
  y: 1430                   # pies (el motor no deja bajar más: debajo está la descripción de la app)
  lineas:                   # una por frase de la voz, en el orden en que suenan
    - {expr: asombro, momentos: [{en: apunta, expr: picaro}]}   # reacción fuerte desde el fotograma 0
    - {expr: senalaArribaIzq}                                     # señala hacia el vídeo
    - {pos: izda, expr: contento}                                 # cambia de lado: cruza andando al empezar la frase
    - {expr: duda, sello: {texto: MITO, sub: "falso", en: mito}}  # sello de goma que cae y golpea
```
- `expr`: expresión al empezar la frase. `momentos`: cambia justo cuando la voz dice esa palabra.
- `extra: {…}`: ajustes sueltos de la pose (p. ej. `{inclina: 6}`); `d`: segundos de transición (0,25).
- `sonidos_auto: false` apaga el sonido automático del gesto en esa frase.
- En el formato explica cada escena lleva su `codi:` (misma sintaxis; el nombre es histórico) en vez de `lineas`.

**Expresiones que esperan las piezas** (mantén estos nombres en la tuya; añade los propios): neutro, contento, risa,
asombro, horror, miedo, exaltado, enfado, asco, triste, llora, pensativo, duda, idea, senala, senalaArriba, senalaIzq,
senalaArribaIzq, mira, lupa, alto, facepalm, encoge, nono, niega, asiente, picaro, susurra, aplaude, euros, dolares,
desmayo, movil, veredicto, pulgar, saluda. Pip tiene además `senal` (la antena capta señal), de ejemplo de gesto propio.
`senalaIzq`/`senalaArribaIzq` señalan hacia el vídeo cuando está en la esquina derecha; `senala`, desde la izquierda.

## 2. De qué está hecha (2.5D sobre el rig común)
Todo sale del segundo `t`: nada de relojes, CSS animado ni estado entre fotogramas (el render captura fotogramas
sueltos en paralelo).

**`ejemplo.py`: el dibujo (SVG), de atrás adelante** (clases con el prefijo `pp-`; el tuyo, otro)
| clase | qué es |
|---|---|
| `<defs>` | degradados (luz arriba a la izquierda), filtro de sombra ligera (sin borde blanco: pinta mucho más rápido) y recortes |
| `pp-mundo` › `pp-sombra*` | sombra de suelo y una por pie (se encogen al saltar) |
| `pp-root` | gira entero (`inclina`, `vaiven`) y lleva el filtro |
| `pp-pataL/R` | pata (IK) + pie; cada miembro con relleno, sombra, luz y contorno |
| `pp-cuerpo` | se aplasta y estira desde la base; dentro, la sombra de contacto, los brazos de detrás y la esfera |
| `pp-esfera` | la bola: relleno, el rojo de la rabia (sube como un termómetro), barriga, luz de rebote, brillos, contorno |
| `pp-cabeza` | gira con `ladeo`: gorro de Navidad, antena (bombilla, halo, rayos, ondas) y la cara |
| `pp-cara` | mofletes, ojos (abierto, arco, X, €/$, párpados), cejas, lágrimas y boca (fondo, dientes, lengua, trazo) |
| `pp-brazos-delante` | brazos (IK) con su guante; el guante se cambia solo cuando cambia el gesto |
| `pp-efectos` | signos, sudor, vapor, «?», estrellas, brillo |

Además: `SONIDOS = {expresión: efecto}` (efectos de `brands/_shared/sfx/<efecto>.mp3`) y `SIN_SONIDO = {…}` (estados
que no suenan, como neutro o mira).

**`ejemplo.js`: el movimiento** (va después de `rig.js`)
- **Constantes `PP_*`**: centro y radio de la esfera, dónde van ojos, boca, hombros y antena, largos de brazos y
  patas, escala de guantes y boca. Es lo primero que se cambia con otro personaje.
- **La cara sobre la bola**: una función proyecta cada punto de la superficie; ojos, boca, barriga y antena se colocan
  con ella, así que al girar la cara rueda y se estrecha.
- **`MASCOTA_BASE`** (pose por defecto), **`EXPR`** (cada expresión, solo con lo que cambia) y **`NEUTRO`** (el reposo
  de todo lo que tocan las expresiones, para pasar de una a otra sin arrastrar restos). Una línea por expresión que
  empiece `  nombre: {` (la portada lee los nombres así).
- **`bakeMascota(...)`**: el motor la llama una vez antes del render y calcula los muelles (giro, aplastamiento con
  rebote al cambiar de expresión, antena, inercia de las manos, la boca según la energía de la voz).
- **`crearMascota(root)` → `{pose(p, horneado, audio), el}`**: coloca las piezas en cada fotograma con `setAttribute`.

**Lo que trae `rig.js`** (úsalo, no lo copies)
| función | para qué |
|---|---|
| `rigSolveIK2(S, T, L1, L2, codo, estira)` | brazo o pata de dos segmentos del hombro a la mano; si no llega, se estira sin romperse |
| `rigTaperedLimb(...)` | la malla ahusada de ese miembro (relleno, sombra, luz de borde, contorno) |
| `rigSpringStep(...)` | muelle; con poca amortiguación, rebota |
| `rigEvalAudio(audio, t)` | energía de la voz en ese instante (volumen, si habla, acento) |
| `rigParpadeo(t)` | parpadeos naturales; `rigNavidad(root, p)`: el gorro con `navidad: 1` |
| `rigAislarDefs(root, prefijo)` | ids propios por muñeco (varias mascotas en una hoja) |
| `linea`, `andar`, `ex`, `vis_en` | keyframes con transición, andar al cruzar, expresión lista, boca con la voz |

**Coordenadas:** el suelo, entre los pies, es (0,0); hacia arriba la y es negativa. Las manos (`mL`/`mR`) se dan en
esas coordenadas, a 230 como mucho de su hombro.

## 3. Crear la tuya, paso a paso
Claude lo hace contigo con la skill **/mascota**:
1. **Concepto.** Qué es (un objeto o un animal ligado a tu tema), personalidad, su gesto propio y su accesorio.
   **Nombre** corto, fácil de decir y que no signifique nada feo en los países de tu público.
2. **Bocetos.** 3-6 variantes estáticas en SVG, ya con volumen (degradado con luz arriba a la izquierda, brillo,
   contorno), en una hoja para elegir sin animar nada. Iterar la elegida hasta que guste.
3. **Módulo.** Copia `ejemplo.py` + `ejemplo.js` como `<nombre>.py` + `<nombre>.js`, cambia el prefijo `pp-`/`PP_`
   por el tuyo, dibuja en el SVG respetando las clases, y ajusta las constantes del JS a su forma. Si no es una bola,
   cambia la proyección de la cara por la de su forma (o pon la cara plana si es un objeto plano).
4. **Expresiones.** Recoloca las manos de cada una a su geometría y añade las del nicho como Pip añade `senal`: una
   propiedad en `MASCOTA_BASE` y `NEUTRO`, su dibujo, su animación en `pose()` y su sonido.
5. **Hoja:** `scripts\python-gpu.cmd scripts\probar_mascota.py <nombre> hoja` (avisa de errores y de gestos sin sonido).
6. **Movimiento:** `… probar_mascota.py <nombre> video`: que ande bien, que la boca se lea a tamaño de esquina (mira un
   recorte ampliado) y que nada caiga en la zona roja. Revísala sobre fondo claro y oscuro.
7. **Sonidos:** cada gesto nuevo con un efecto que exista en `brands/_shared/sfx/` (hay ~200). Generar efectos nuevos
   (`scripts/generar_sfx.py`) necesita un plan de pago de ElevenLabs.
8. **Voz:** `scripts\python-gpu.cmd scripts\disenar_voz.py --marca <m> --nombre <Nombre> --descripcion "…" --texto "…" --guardar`
   da 3 candidatas (diseño de voces; mira si tu plan de ElevenLabs lo incluye). O elige una de la biblioteca de
   ElevenLabs. Sácalas leyendo una frase con etiquetas (`[excited]`, `[laughs]`, `[whispers]`) y elige de oído.
9. **Primera pieza:** copia `brands/ejemplo/piezas/e01_puentes-2027` a tu marca con tu `presentador:`.

## 4. Lo aprendido (evita repetir errores)
- **Zona segura:** pies en y ≤ 1430 y x entre 180 y 810. En la esquina derecha (x 800, escala 0,62) nada debe pasar de
  unas 240 unidades a la derecha (ahí están los botones): mídelo, no lo supongas.
- **La boca, grande:** en la esquina se ve pequeña (en Pip va a escala 1,65). Revísala en un recorte al tamaño real.
- **Contorno y contraste** con el fondo de tus vídeos.
- **Gancho:** que reaccione fuerte desde el fotograma 0 (asombro, horror, exaltado).
- **Objetos que lleva** (una cola, una maleta): en el mismo plano que el muñeco, nunca atravesándolo, y orientados hacia
  el centro de la pantalla.
- **Ningún gesto mudo** y nada «muy IA»: dibujo limpio con volumen, no realista.

## 5. Lo que hay que decidir para cada mascota
| dato | ejemplo |
|---|---|
| qué es y para qué marca | una calculadora con patas para una cuenta de finanzas |
| nombre (comprobado en tus países) | «Cuentitas» |
| personalidad y forma de hablar | pícaro, cuenta cuánto deja cada negocio, chistes de ahorrar |
| colores (2-3) y accesorio | verde y crema; un lápiz en la oreja |
| gestos propios (3-6) | teclea, saca el ticket, se le funde la pantalla, hace cuentas |
| voz (descripción para ElevenLabs) | «hombre joven, castellano de España, rápido, gracioso, algo nasal» |
