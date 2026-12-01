---
name: plantilla
description: Crea una plantilla propia de la marca a partir de uno o varios vídeos que funcionan (reels, shorts, TikToks) - los baja y los mide, saca su estructura (gancho, tramos, ritmo, texto en pantalla, papel de la mascota, música, final), la mejora y la guarda como plantilla reutilizable; luego hace el primer vídeo con ella, que queda como modelo. Úsalo cuando diga «quiero una plantilla como la de este vídeo», «quiero hacer vídeos así», «imita este formato» o pegue varios vídeos del mismo estilo.
---

# /plantilla: de vídeos que funcionan a una plantilla tuya

Una réplica (/video con una URL) hace **un** vídeo. Una plantilla guarda **cómo está hecho** para repetirlo con otros
temas: la estructura por tramos, el ritmo, lo que se ve en cada momento y lo que mejoramos del original. Queda en
`brands/<marca>/plantillas/<id>/plantilla.yaml`, sale en el panel (Ideas → Plantilla, con ★) y /video la usa cuando se
pide.

Lanzador: Windows `scripts\python-gpu.cmd`, Mac `scripts/python-gpu`. Marca: la activa (`brands/_activa.txt`; si no,
`ejemplo`). Reglas:
- **Se copia la estructura, nunca el arte, los textos literales, la música ni el vídeo** del original. Sus cifras no se
  usan: cada vídeo comprueba las suyas.
- Con 2-3 vídeos del mismo estilo sale mejor: lo que se repite en todos es la plantilla; lo que cambia, el contenido.
- Habla con el usuario en cada decisión, con propuestas concretas.

## 1. Bajar y medir
Para cada enlace, en una sola orden si son varios:
`scripts\python-gpu.cmd scripts\analizar_referencia.py <url> --nombre <slug> --modelo small` (1-3 min cada uno; queda en
`brands/_shared/referencias/<slug>/`). Si uno no baja (privado, pide sesión), sigue con los demás o pide otro.

## 2. Leer cómo está hecho
De cada uno, `gancho.png`, `segundos.png` y `analisis.md` (procedimiento: `docs/ANALISIS_REFERENCIAS.md`). Saca:
- **tramos** con sus segundos y su función: gancho, contexto, dato, pasos o lista, giro, final que enlaza con el
  principio;
- **qué se ve** en cada tramo (un número enorme, una lista que se va llenando, dos cosas enfrentadas, un mapa, una
  captura…), cada cuánto cambia la imagen y qué texto hay en pantalla;
- **la voz:** palabras por segundo, pausas, tono (y si habla un personaje, qué papel tendría nuestra mascota);
- **el audio:** tipo de música (para elegir el tono del kit) y efectos en los golpes;
- **por qué funciona y qué falla** (relleno, pausas, gancho flojo, final sin bucle, texto ilegible…), con nota 0-2 en
  gancho, relleno, pausas, ritmo, texto en pantalla y bucle.
Escribe `lectura.md` junto a cada análisis.

## 3. Proponer la plantilla
Enséñale en 6-8 líneas: el nombre (corto: «Tres errores», «Antes y después», «El dato que nadie cuenta»), para qué
temas sirve, los tramos en una línea cada uno, el ritmo y qué mejora respecto al original. Que la apruebe o la retoque.
Elige el **formato del motor** que la soporta: casi siempre `explica` (dibujos a medida por escena); `lista`, `ranking`
o `comparativa` si la estructura es exactamente esa.

## 4. Guardarla
`brands/<marca>/plantillas/<id>/plantilla.yaml` (`id` en minúsculas, sin tildes ni espacios):
```yaml
nombre: "Tres errores"
desc: "Tres errores de menos a más grave, con el peor al final; para dinero, trámites y trucos"
basada_en: [https://…, https://…]        # solo de dónde sale la estructura
formato: explica
duracion: 25-35 s
ritmo: {palabras_s: 3.2, cambio_cada_s: 2.5}
musica: {tono: tension}                   # alegre | calma | lofi | misterio | tension | false
estructura:
  - {tramo: gancho, s: "0-2", voz: "pregunta directa con la palabra clave", pantalla: "la palabra clave enorme", mascota: "reacción fuerte"}
  - {tramo: error 1, s: "2-8", voz: "…", pantalla: "…", mascota: "…"}
  - …
  - {tramo: bucle, s: "…", voz: "frase que enlaza con la primera", pantalla: "igual que el fotograma 0"}
reglas: ["el peor error, siempre el último", "cada error con su cifra y su fuente"]
mejoras: ["sin la intro de 3 s del original", "texto en pantalla desde el fotograma 0"]
modelo: ""                                # la primera pieza hecha con ella (paso 5)
```

## 5. Primer vídeo con la plantilla
Sigue **/video** (`.claude/skills/video/SKILL.md`), pasos D a F, con el tema que haya dicho (o propón 3 de su marca),
siguiendo la plantilla tramo a tramo. En `pieza.yaml` pon `plantilla: <id>`. Cuando el vídeo esté bien, apunta en
`plantilla.yaml` `modelo: brands/<marca>/piezas/<pieza>` y añade a `mejoras` lo que hayas aprendido haciéndolo.

## 6. Cierre
Dile que la plantilla ya está en el panel (Ideas → Plantilla, con ★) y que para usarla basta con «/video … con la
plantilla <nombre>». Y que para el siguiente vídeo, mejor una conversación nueva (`/clear`): todo está en la carpeta.
