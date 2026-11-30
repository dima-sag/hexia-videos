# Carrusel de Instagram: cómo se hace uno

1080x1350 (4:5), de 6 a 10 imágenes numeradas y con texto alternativo. **Plantilla**: un `pieza.yaml` pequeño + fotos,
nada de dibujo por pieza (`formats/carrusel.py`). Modelos: madrid/m46 (`lista`), una marca de finanzas/f36 (`datos`), madrid/m47
(`local`). Que **lo guarden**: la chuleta es lo más importante.

## Órdenes
```
scripts\python-gpu.cmd scripts\pieza.py nueva <marca> <id> --formato carrusel --titulo "…"   # solo Instagram en la ficha
scripts\python-gpu.cmd scripts\cta.py siguiente <marca>          # el tipo de llamada que toca
scripts\python-gpu.cmd scripts\fotos_lugares.py lote <marca> <id> --yaml brands/<marca>/piezas/<id>/fotos/lugares.yaml
scripts\python-gpu.cmd scripts\pieza.py previa <marca> <id> [--escenas 1,8]   # a 1x, ~15 s: salida/previa/*.png + hoja
scripts\python-gpu.cmd scripts\pieza.py render <marca> <id>      # 2x → salida/carrusel/<id>_NN.png + <id>_hoja.png
```
Mira CADA diapositiva a tamaño real (`salida/previa/<id>_NN.png`), no solo la hoja.

## Datos
Cada dato abierto en la web oficial, con enlace y cita en `fuentes/datos.md`; lo que no se confirme, fuera. Si sale de
otra pieza, vuelve a abrir las fuentes: horarios y precios caducan.

## Tipos (`tipo:`)
| tipo | diapositivas | para |
|---|---|---|
| `lista` | portada + 1 por elemento + **la chuleta** + cierre | museos gratis, puentes, festivos, planes |
| `datos` | portada + 1 cifra por diapositiva (3-6) + resumen + cierre | una marca de finanzas, una marca de derecho: paro, plazos, cuantías |
| `local` | portada + 3-4 fotos con un hecho + ficha + cierre | un sitio, desde una pieza `local` (`desde:`) |

Más de 10 no caben (API de Instagram): `slide: false` a los menos fuertes; siguen en la chuleta (su cifra = la de portada).

## pieza.yaml (`lista`, m46 resumido)
```yaml
formato: carrusel
tipo: lista
id: "m46_carrusel-museos-gratis"
acento: auto                  # auto = distinto del carrusel anterior de la marca; o "#2f5fd0"
firma: "una web de ciudad"         # la marca pequeña
cuenta: "@una web de ciudad"
palabra_clave: "museos gratis en Madrid"   # tiene que estar en la 1.ª línea del texto
mascota: {nombre: madrono, portada: senalaArribaIzq, cierre: movil}
portada:
  titulo: "Madrid gratis:|*11 museos*|y un palacio"   # ≤7 palabras, con la cifra; *x* = acento; | = salto
  sub: "Qué día y a qué hora entrar sin pagar"     # la promesa
  foto: {foto: fotos/prado_2.jpg, foco: [0.5, 0.4]}
  variante: auto              # abajo | arriba (auto = la contraria del carrusel anterior)
items:
  - nombre: "Museo del Prado"
    corto: "Prado"            # en la chuleta
    dato: "L-S 18-20 h · D 17-19 h"     # la pastilla (≤34 caracteres)
    linea: "Las dos últimas horas, colección permanente."   # el truco o la pega (≤95; *x* = negrita)
    chuleta: "L-S 18-20 · D 17-19"      # el dato en la chuleta (corto: cabe en una línea)
    foto: {foto: fotos/prado_4.jpg}
chuleta:
  titulo: "Cuándo entrar *gratis*"
  orden: [Prado, Reina Sofía, …]   # lista de `corto` en el orden útil (por día de la semana…), o "valor"
  pie: "Webs oficiales · 10-nov-2026"
cta: {tipo: enviar, texto: "Mándaselo a quien dice que en Madrid *no hay nada que hacer.*"}
cierre: {mas: "Más planes gratis en @una web de ciudad"}
caption_texto: |   # palabra clave en la 1.ª línea; un bloque por elemento, llamada, pregunta, créditos; 3-5 #
```
En la ficha (`ficha.cta`): `{tipo, forma: rotulo, texto, origen: declarado, otros: [guardar], post: <tipo>}`.

## `datos` (primero: `una marca de finanzas/f36_carrusel-paro`)
Cada elemento: `cifra` (grande, en acento), `nombre` (qué es), `linea`, `etiqueta`, `fuente_corta` (obligatoria en una marca de finanzas
y una marca de derecho, con palabras enteras: «art. 270 de la Ley General de la Seguridad Social») y `valor` (barra; `maximo: 100`
en porcentajes, si no se compara con el mayor `valor`). `foto` opcional; sin foto, todo más grande y centrado.
`tabla: {cabecera: [a, b], filas: [[a, b], …], destaca: [10]}`: hasta 6 filas, grandes y centradas (máximo según hijos);
más de 6, el bloque sube (los 11 tramos del paro). Fechas (puentes, plazos con días concretos): `calendario: {libre:
[desde, hasta], festivos: {fecha: nombre}, pides: [fechas]}` en vez de tabla, semanas de lunes a domingo con festivo en
rojo, lo que se pide en el acento y leyenda (el autor, 12-nov-2026, a31: «el calendario en vez de tabla»). Sin `portada.foto`: portada de papel con la mascota
grande (`mascota_alto`, 560). Lo que no merece diapositiva va con `slide: false` y sale en la chuleta (`chuleta.orden`).
Datos: en DÍAS o en la unidad de la ley; nada de pasar a meses ni redondear; si la fuente no dice el año, no se pone.
Sin mensaje comercial.

## `local` (primero: `madrid/m47_carrusel-preciados-33`)
```yaml
tipo: local
desde: m42_local-preciados-33-buffet   # sus fotos de Maps y sus datos
portada: {titulo: "Buffet de la carta|por *30 €*", sub: "…", foto: {foto: 16, foco: [0.85, 0.5]}}
items:                                 # 4-5 platos con un dato cada uno: nombre/etiqueta/dato/linea/foto
  - {nombre: "Cocido y *4 arroces*", dato: "Cocido completo", linea: "…", foto: {foto: 2}}
ficha_filas: [["Dónde", "Calle de Preciados, 33"], ["Precio", "*30 €* …|*35 €* …"]]   # a mano, palabras enteras
ficha_foto: {foto: 4, foco: [0.5, 0.3]}   # null = sin foto
ficha_alto_foto: 640                      # 700 por defecto; menos si la ficha tiene muchas filas
ficha_alt: "Ficha de …"                   # «★», «L3», «dom.» no se leen bien: alt escrito
```
`foto: N` = el número de la hoja `salida/<desde>_fotos.jpg` de la pieza de origen. Mira cada foto en grande antes de
ponerle texto (la #1 de m42, «arroz», era una fideuá). Sin `ficha_filas`, la ficha sale de la pieza de origen (con sus
abreviaturas). El precio se vuelve a abrir en la web oficial; créditos de las fotos (`autor` de `_clasif.json`) en el
texto. Con `ficha:` NO: es la del panel (estado, canales).

## Diseño (ya lo hace el formato; esto es lo que no hay que romper)
- Márgenes de 64 px iguales en todas; nada por debajo de 38 px; Bricolage en títulos, Inter en el resto.
- Portada: foto real a sangre con degradado, título que para el dedo, mascota señalándolo, marca pequeña, «Desliza →».
- Elemento: foto arriba (800 px, más de la mitad), número grande, nombre, pastilla con el dato, una línea. Nada de párrafos.
- Chuleta: tabla con todos, una fila por elemento, ordenada para usarla. Es la que se captura. `chuleta.alt` si
  lleva cifras con símbolos o abreviaturas.
- El contador (n/total) cuenta solo las diapositivas de elemento; chuleta, ficha y cierre van sin él.
- Cierre: la mascota con el gesto de la llamada (`CTA_GESTO`: enviar → movil, guardar → entradas, seguir → saluda,
  comentar → susurra; si la mascota no lo tiene, `mascota.cierre`: si la mascota no tiene `entradas`) y «Más … en @cuenta».
- Mascota fija: `mascota_html` pinta el muñeco del motor y lo congela con `.pose(ex(gesto))` (gestos:
  `probar_mascota.py <nombre> hoja`). La portada no repite gesto de las 3 piezas anteriores (`pieza.py gestos <marca>`).

## Fotos
Las de la pieza (`fotos/`, de `fotos_lugares.py`: autor en `fotos/_fotos.json`, crédito en el texto). El render se
PARA si una foto, tal como se ve en su caja, está borrosa (nitidez < 150) o se amplía más de 1,3x, o si tiene una
persona de protagonista (fotos_contenido); avisa si dos son casi iguales. Ajusta el encuadre con `foco: [x, y]` (0-1). Solo fotos de lo que se visita (la casa Sorolla, en obras: m46 lo dejó en la chuleta).

## Salida y publicación
`salida/carrusel/<id>_NN.png`, `<id>_hoja.png`, `<id>_PUBLISH.txt`, `<id>_publicar.json` (`carrusel`, `alt`,
`caption`; sin vídeo: `ver` dice FALTA) y `_carrusel.json` (acento, variante, gestos, alt, nitidez). Con el OK de
el autor: `publicar_infografia.py --donde instagram-carrusel` (JPEG, hasta 10). El `alt` aún no lo manda el publicador.
