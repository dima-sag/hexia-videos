---
name: marca
description: Crea con el usuario su marca para los vídeos (o cambia la que tiene) - le pregunta de qué va la cuenta, si es personal o de un tema, a quién habla y con qué tono; propone paletas de colores y se las enseña pintadas para elegir; fija estilo, mascota, voz y música; apunta las primeras ideas y la deja como marca activa, de modo que cada vídeo nuevo sale ya con ella. Úsalo cuando diga «mi marca», «crear marca», «configurar mi cuenta», «cambiar los colores/la voz/la música de mi marca» o después del primer vídeo con Pip.
---

# /marca: tu marca, configurada una vez

Al acabar, `brands/<slug>/` tiene quién es la marca (`config/brand.yaml`), cómo se ve y suena
(`config/production.yaml`: voz, paleta y `pieza_base`) y sus primeras ideas, y `brands/_activa.txt` la deja como la de
todos los vídeos. Desde ahí, `pieza.py nueva` mete solo en cada pieza el estilo, la mascota, la música y la velocidad de
la voz.

Lo mismo se puede tocar sin chat en el **panel** (`panel.cmd`): 10 paletas listas (`brands/_shared/paletas.yaml`),
mascota, música y voz. Aquí, en el chat, está lo que el panel no hace: proponer nombre, tono, temas e ideas, y una
paleta a medida con sus colores. Si solo quiere elegir entre las listas, mándale al panel.

Lanzador: Windows `scripts\python-gpu.cmd`, Mac `scripts/python-gpu`. Reglas:
- **Una cosa cada vez**, con propuestas concretas para elegir (3 opciones y la recomendada primero), no preguntas
  abiertas. Si no sabe algo, propón tú y sigue.
- **Nada de publicar ni de redes:** las cuentas se apuntan solo para saber dónde sube los vídeos (a mano).
- Antes de gastar créditos de ElevenLabs (muestras de voz), pide OK.
- Si ya hay una marca activa (`brands/_activa.txt`), pregunta primero: ¿cambiar algo de esa o crear otra?

## 1. De qué va (preguntas, en este orden)
1. **¿Es una marca personal o la cuenta de un tema?**
   - **Personal** (eres tú, con tu nombre o tu apodo): el kit no graba a nadie ni hace avatares humanos. Opciones:
     una mascota que es tu *alter ego* (la creas con /mascota; mientras, Pip), o sin mascota, solo ilustraciones y voz.
     La voz puede ser la tuya, clonada en ElevenLabs («Instant Voice Clone», necesita el plan Starter), o una de su
     biblioteca.
   - **De un tema:** la mascota es el presentador de la cuenta (Pip hasta que haga la suya).
2. **Tema** y qué la hace distinta de otras cuentas del mismo tema (en una frase).
3. **A quién habla:** edad, situación, qué problema le resuelve. **País e idioma del público** (`primary_market`,
   `language`): cambian la voz, la moneda, los festivos y los ejemplos.
4. **Tono:** propón 3 (p. ej. «colega que sabe», «experto sin rollo», «gamberro con datos») y que elija.
5. **Temas sí** (3-5 líneas de contenido) y **temas no**. **Reglas propias** si las tiene.
6. **Nombre y slug:** si no tiene nombre, propón 3-5 cortos y fáciles de decir. El slug, en minúsculas, sin tildes ni
   espacios (la carpeta `brands/<slug>/`). Comprueba que no exista ya.
7. **Dónde sube los vídeos** (Instagram, TikTok, YouTube) y web si tiene. Solo se apunta.

Crea la marca: copia `brands/_plantilla/` a `brands/<slug>/` y rellena `config/brand.yaml` con lo de arriba.

## 2. Colores (paleta)
1. Si ya tiene colores de marca (en hex o «verde botella y crema»), parte de ellos. Si no, mira las 10 de
   `brands/_shared/paletas.yaml` y propón las 3 que mejor casen con el tema y el tono (o retócalas), cada una con un
   nombre corto.
2. Escríbelas en `config/production.yaml`, en `estilos_explica:` (nombre → estilo). Cada estilo lleva:
   - `fondo` (un degradado `radial-gradient(ellipse 120% 85% at 50% 38%, A 0%, B 60%, C 100%)`), `texto`, `fuerte`
     (títulos) y `acento` (la palabra clave);
   - `vars`: `carcasa`, `pant1`, `pant2`, `panel`, `linea`, `ok`, `papel`, `tinta-papel`, `tenue`, `rojo`.
   Copia la forma de un estilo del motor: `scripts\python-gpu.cmd scripts\referencia_motor.py --ver ESTILOS`
   (o los `ESTILOS` de `engine/production/formats/explica.py`).
   Que se lea: `texto` y `fuerte` con contraste alto sobre el fondo (≥ 4,5:1), el `acento` distinto del `rojo` y del
   `ok`, y nada fosforito puro.
3. Píntalas con un título de su tema (la palabra clave entre asteriscos):
   `scripts\python-gpu.cmd scripts\muestra_marca.py <slug> --titulo "Cómo *ahorrar* 300 € al mes" --frase "…"`.
   Enséñale `brands/<slug>/marca/paletas/paletas.png` y que elija; si quiere retoques («más cálido», «otro verde»),
   cambia el estilo y repite. Puedes añadir un estilo del motor para comparar: `--estilos su_a,su_b,noche`.
4. Deja en `estilos_explica` la elegida (y, como mucho, una alternativa).

## 3. Mascota
- Pip (`mascota: ejemplo`) hasta que tenga la suya; con **/mascota** la crea cuando quiera (mejor en otra conversación).
- Lado: izquierda (`pos: izda`) o derecha (`pos: dcha`). Sin mascota (marca personal sin alter ego): sin `presentador`.

## 4. Voz
- **Con clave de ElevenLabs** (`scripts\python-gpu.cmd scripts\voces.py edge actual` dice si la hay):
  1. `scripts\python-gpu.cmd scripts\voces.py eleven lista` (las de su cuenta). Para más, que busque en
     elevenlabs.io → Voices → Explore por idioma y acento y la añada a «My voices».
  2. Propón 2-3 que encajen con el tono y el país, y con su OK saca una muestra de cada una con una frase de su tema
     (`voces.py eleven muestra <voice_id> "…"`, ~100 créditos cada una). Que elija de oído.
  3. Guarda `voice_id`, `voice_name` y `model` en `config/production.yaml` (`voice:`).
- **Sin clave (o además):** la voz gratuita. `voces.py edge lista --idioma es-ES` (o `es-MX`, `es-AR`, `es-CO`…
  según su público), propón 2-3, saca muestras (gratis) con `voces.py edge muestra <voz> "…" --tono +10Hz --ritmo +5%`
  y fija la elegida con `voces.py edge fija <voz> --tono … --ritmo …`. Para una mascota, el tono algo subido
  (`+8Hz` a `+15Hz`) le da personaje. Esta voz es una por ordenador (va en `.env`), no por marca.
- **Velocidad** de la voz en los vídeos: 1.0 (pausada) a 1.1 (rápida); 1.05-1.08 suele ir bien en reels.

## 5. Música
Propón según el tono, con una línea de por qué:
- la del kit por tono: `musica: {carpeta: brands/_shared/musica, tono: alegre}` (también `calma`, `lofi`,
  `misterio` y `tension`; el tono se puede cambiar en cada vídeo);
- **sin música** (`musica: false`): la pone él al subirlo, con un audio de moda de Instagram o TikTok. Suele dar más
  alcance, pero es un paso más cada vez;
- la suya propia, con `scripts/generar_musica.py` (prompts en su `CATALOGO`; necesita un plan de pago de ElevenLabs).
  Queda en `brands/<slug>/musica/` y se pide con `musica: {carpeta: brands/<slug>/musica, tono: …}`.

## 6. Dejarla fijada
1. En `config/production.yaml`, `pieza_base:` con lo elegido, por ejemplo:
   ```yaml
   pieza_base:
     estilo: <la paleta elegida>
     video: {velocidad: 1.06, loop: true}
     presentador: {mascota: ejemplo, pos: izda, escala: 0.66, y: 1430}
     musica: {carpeta: brands/_shared/musica, tono: alegre}
   ```
   Y `hashtags:` con 2-3 fijos de la marca.
2. `brands/_activa.txt`: una línea con el slug. Desde ahí, /video trabaja con esta marca.
3. **5 ideas** para empezar en `brands/<slug>/ideas/ideas.yaml` (`estado: propuesta`), cada una con su gancho de los
   2 primeros segundos (pregunta directa, dato que choca o conflicto) y el dato que habría que comprobar. Que marque las
   que le gusten como `aprobada`.
4. Comprueba que todo está bien con `scripts\python-gpu.cmd scripts\pieza.py arranque <slug>`: tiene que salir la
   `pieza_base`. Repite la muestra con la paleta elegida (`muestra_marca.py <slug> --estilos <elegida>`) y enséñasela.

## 7. Cierre
Resume en una tabla corta: nombre, tipo, público, tono, paleta, mascota, voz y música. Dile:
- que cada vídeo nuevo sale ya con su marca y que, para cambiar algo, basta con pedirlo («ponle otra música a mi
  marca») o volver a /marca;
- que si tiene varias cuentas puede crear otra marca y cambiar de una a otra («trabaja con la marca X»);
- que **para el primer vídeo es mejor empezar una conversación nueva** (`/clear` en Claude Code): esta ya es larga y
  cada mensaje la relee entera. No se pierde nada: todo está en `brands/<slug>/`. Luego, `/video` y una de sus ideas.
