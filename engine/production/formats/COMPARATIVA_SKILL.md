# Comparativa de precios entre países: cómo se hace una pieza

Formato pensado para una marca de viajes (público de España + Latinoamérica): **"¿Dónde rinde más tu sueldo?"**. Primera pieza: `v01_sueldo-capitales` (oct-2026), con Madrid, CDMX, Buenos Aires, Santiago, Bogotá y Lima.

## La idea (por qué es mejor que una tabla de precios)

Comparar precios en monedas distintas no dice nada. Aquí se compara **cuántos minutos de trabajo con el salario mínimo legal** cuesta cada cosa en cada país:

```
minutos = precio ÷ (salario mínimo mensual ÷ horas legales al mes) × 60
horas legales al mes = horas semanales × 52 ÷ 12
```

Eso da ganchos fuertes ("un Big Mac te cuesta 43 minutos en Madrid… y casi 3 horas en Bogotá"), y cada país se ve reflejado, así que la gente comenta y discute.

**Gastos mensuales (alquiler): `metrica: pct`.** En minutos saldrían cifras de 9.000 que no se leen, así que se mide el **% del salario mínimo mensual** (precio ÷ salario mensual × 100). El veredicto de la tabla suma, por producto, "cuántas veces lo que cuesta donde más rinde", así que mezclar minutos y % no descuadra nada. Sin el alquiler, "dónde rinde más tu sueldo" no se sostiene: es el gasto más grande y lo primero que dirán en comentarios.

## Datos: reglas

- **Solo fuentes oficiales o primarias.** Salario mínimo y jornada: boletín oficial o ministerio de trabajo. Transporte: el operador o el ayuntamiento. Netflix y Spotify: su web oficial por país (`help.netflix.com/es/node/24926/<cc>`, `spotify.com/<cc>/premium`). Gasolina: el regulador (Geoportal en España, Profeco/CNE en México, CNE en Chile, CREG en Colombia, Secretaría de Energía en Argentina). Big Mac: datos de The Economist en GitHub.
- **Cada dato lleva URL y fecha en el spec** (`fuentes` por país y `fuente`/`nota` por producto). La descripción lista los dominios de las fuentes.
- **Salario mensual equivalente en 12 meses.** España paga 14 pagas, así que el mensual = anual ÷ 12. En México, CONASAMI usa diario × 365/12. En Colombia va sin el auxilio de transporte.
- **Jornada vigente en la fecha del dato.** Varios países la están reduciendo: Chile 42 h desde abr-2026, Colombia 42 h desde jul-2026, México 48 h hasta 2027.
- **Mismo producto en todos los países.** Si un plan no existe en un país (Netflix con anuncios en Chile y Colombia), se compara el que exista en todos y se explica en `nota`.
- **Tipo de cambio** solo para mostrar el precio en euros. Fuente: BCE o banco central, con fecha. En Argentina se usa el oficial y se avisa si se menciona otro.
- **Alquiler:** no hay fuente oficial comparable entre países. Se usa el precio medio de **anuncio** de un piso de **50 m²** de la ciudad entera: estadística oficial si existe (IDECBA en Buenos Aires; el BCRP en Lima solo cubre distritos altos y va con retraso), y si no, el informe mensual del portal líder (idealista, Index Inmuebles24, Zonaprop Index, Urbania Index, agregadores tipo Aptología en Bogotá). Chile no tiene informe de portal reciente: Colliers/Housepricing en UF/m² × UF del día. Contrastar siempre con Numbeo (1 dormitorio, media centro/fuera): mismo método en todas las ciudades. Si el orden coincide, el dato aguanta. Todo anotado en `nota`, porque es precio pedido y no de contrato.
- Para lanzar la investigación: un agente por país en paralelo (**con `model: "sonnet"`**: recopilar cifras con URL y fecha no necesita Opus), con la lista de datos, un formato de respuesta fijo y "solo fuentes oficiales, no inventes, di si algo no es oficial". Las cifras clave las compruebo yo en la fuente antes de meterlas en el spec (los PDF se leen con `pypdf`). Ver la sesión del 20-oct-2026.

## Spec

`brands/<marca>/reviews/pending_scripts/<id>.comparativa.yaml`. Ver `v01_sueldo-capitales.comparativa.yaml` como plantilla: `paises` (cc, ciudad, moneda, decimales, por_eur, salario_mes, horas_semana, fuentes), `items` (clave, nombre, emoji, precios por país, nota, fuente) y `video` (rondas, gancho, voces, cierre, voz/modelo/ajustes).

Revisar los números antes de renderizar:

```
scripts\python-gpu.cmd scripts\run_comparativa.py tabla --spec <spec>
```

## Vídeo (estructura v2: el dato en el fotograma 0)

1. **Gancho, ~3 s:** emoji gigante del producto con más contraste, la ciudad donde más rinde (verde) contra la que menos (rojo), con los minutos contando. La voz dice ese dato desde el primer fotograma.
2. **Rondas (3, ~5 s cada una):** barras de minutos que crecen país a país, con "RINDE MÁS" en verde y "RINDE MENOS" en rojo, el precio local y en euros, y subtítulos arriba sincronizados con la voz.
3. **Cierre:** tabla-mapa de calor con todos los productos (verde → ámbar → rojo) y el veredicto ("Donde más rinde el sueldo mínimo: …"). Es lo que se guarda.

### Mecanismos de retención (aplicar siempre)

- **El dato peor primero** (`gancho.primero: peor`): el fotograma 0 ya muestra la cifra más bestia, nunca contadores a cero. El contraste entra cuando la voz nombra la ciudad (tiempo exacto de Whisper).
- **Voz del gancho ≤ 12 palabras.** Lo que ya se lee en pantalla (la ciudad) no se dice.
- **Promesa de recompensa:** "Al final: dónde rinde más tu sueldo" en pantalla durante el gancho (`gancho.promesa`), sin alargar la voz.
- **Contador de rondas** "2/4" arriba a la derecha.
- **Rondas ordenadas para que vayan a más**, con un giro por el camino (el metro, donde CDMX gana) y el gasto que más duele al final (el alquiler: de minutos a "% del sueldo"). En v01 el giro final es que Madrid tiene el alquiler más caro en euros y aun así es donde menos sueldo se come.
- **Final con llamada a comentar** en grande (`video.cta_final`), porque los comentarios empujan el alcance. Desde el 10-nov-2026 la llamada además se declara: `cta: {tipo, voz, texto}` con el tipo que diga `scripts\python-gpu.cmd scripts\cta.py siguiente <marca>`. Un producto "de bar" como la cerveza provoca debate por país.
- **Loop** (`video.loop: true`): la última frase de la voz acaba nombrando la ciudad del gancho ("Porque en Buenos Aires…"). En ese momento se hace zoom a su celda de la tabla, la celda viaja hasta donde está la cifra en el primer fotograma y se funde con él. Al repetirse, la frase se completa con el arranque ("…cuatro horas y media de trabajo por un Big Mac"). La música no se apaga al final.
- **Legibilidad en el móvil:** precio local a 34 px y en color claro; en la tabla, sin cortes de línea en las cifras.

Render: `scripts\python-gpu.cmd scripts\run_comparativa.py render --spec <spec>`. Sale lo mismo que en el formato infografía (`_FINAL.mp4`, `_SIN_MUSICA.mp4`, `_portada.png`, `carrusel/`, `_PUBLISH.txt`, `_TIKTOK.txt`, `_publicar.json`), y se publica con `scripts/publicar_infografia.py`.

## Ideas para repetir

- **Otros productos:** café, entrada de cine, iPhone, habitación en piso compartido, litro de leche (estadísticas oficiales de precios).
- **Pieza propia de vivienda:** alquiler por barrios o piso vs. habitación, en % del sueldo; responde a los comentarios de v01.
- **Otros países:** Lima, Montevideo, Quito, Ciudad de Panamá, Miami (diáspora).
- **Variantes:** "¿Cuántos días de trabajo cuesta un iPhone?", "Lo que cuesta un finde de viaje en horas de sueldo".
