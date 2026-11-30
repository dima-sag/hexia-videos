"""Formato EXPLICA (motor `escenas`): "¿Para qué sirve…? / ¿Por qué…?" con ilustración vectorial animada.

Es el género que está arrasando en español (nolosabia.ia, 1cell1lifee, 1volt1amp…: 100-160 mil
me gusta por pieza): una ilustración limpia por escena, el texto de la voz arriba palabra a
palabra con la palabra clave en negrita, y las piezas del dibujo que se mueven justo cuando
la voz las nombra (flechas, gotas, una lupa que amplía un detalle, contadores).

Las ilustraciones son SVG escritos en el spec (los compone el LLM: se pueden dibujar trazo a
trazo, recolorear con variables y no dependen de bancos de imágenes ni de IA de imagen). Cada
escena = un SVG de 1080x1920 + una lista de animaciones atadas a palabras de la voz.

Animaciones (`anim`), cada una sobre un id del SVG:
  dibuja   trazo que se dibuja (stroke-dashoffset)       aparece  fundido + escala suave
  pop      aparece con rebote                              entra_izq/der/arriba/abajo  desliza
  flujo    trazo discontinuo que corre (agua, aire)       gira     rotación continua
  late     pulso continuo (para señalar)                   sale     desaparece                                      subraya  marcador que avanza de izquierda a derecha
  cuenta   número que cuenta hasta su valor (texto del elemento, p. ej. "60 L"); `desde: N` cuenta de N al valor
Movimiento (26-oct-2026: «que siempre se mueva algo»; un efecto de transformación por elemento: para sumar dos,
anídalos en grupos):
  mueve    se desplaza dx,dy (y `escala`, `giro` en grados) en `dur` y se queda (una aguja que baja: `giro`)
  avanza   a vx,vy px/s; `bucle: L` repite; `hasta:` frena
  ruta     recorre el path `ruta: <id>` (`orienta: true`)       rellena  sus hijos entran uno a uno en `dur`
  flota    sube y baja suave (amp, vel)                         balancea oscila girando (amp en grados)
  `curva` (mueve y ruta): sale (por defecto: arranca rápido y frena) | suave | acelera (sale despacio: un coche que
           arranca) | lineal
Un MUNDO que sigue de una escena a otra (26-oct-2026, k08m): el mismo dibujo en varias escenas con `transicion: corte`
(cada escena es una página aparte y cada efecto empieza de cero en ella), y para que no salte en el corte:
  avanza `continua: true`   cuenta desde el principio del VÍDEO, no de la escena (el tráfico sigue igual tras el corte)
  avanza `frena: palabra` + `hasta: palabra`   frena de una palabra a la otra (deceleración uniforme) y se para justo
           en `hasta`; con `para: <px>` se para exactamente a esa distancia de donde está dibujado (la escena
           siguiente lo dibuja ahí: <g transform="translate(…)">); si no da (frenaría hacia atrás) avisa al renderizar
  parpadea luz que se enciende y apaga (`vel` veces por segundo, `fase` 0-1, `min` opacidad; `antes: oculto`):
           sirenas, intermitentes de emergencia
  enciende aparece fundiéndose SIN moverse ni escalar (luces de freno dentro de un grupo que avanza)
  voltea   media vuelta en 3D por el eje vertical en `dur` (27-oct-2026, f15: dar la vuelta al décimo): dos grupos del
           mismo tamaño, uno con `cara: frente` (se pliega en la primera mitad y se queda oculto) y otro con
           `cara: dorso` (oculto hasta la mitad y se despliega); `curva` como en mueve (por defecto suave)
Subtítulos sobre un mundo a pantalla completa: spec `subtitulos: contorno` (blancos con borde marino y la palabra
en oro: se leen sobre asfalto, coches y fondo claro a la vez).
El momento: `en: "palabra"` (primera vez que la voz la dice; `palabra#2` = la segunda) o
`en: 1.2` (segundos desde el inicio de la escena). `dur` opcional.
Cámara opcional por escena: `camara: [{en, x, y, zoom}]` (centro y zoom del lienzo).

Spec (YAML, `<id>.explica.yaml`):
    id, tema, titulo, firma, estilo: noche|papel|pizarra|pop|legal|legal_claro|madrid|madrid_crema
         o uno de la marca (`estilos_explica:` en su config/production.yaml)
    pie: {marca: una marca de derecho|<texto>, logo: <png relativo al repo>, fuente: "Art. … · Ley …"}
         (opcional; por escena `pie: false` o `fuente:`; con `logo` se pone el logo real en vez del texto)
         `fuente`, solo si es la norma de la que va el vídeo: artículo, BOE, sentencia (ESCENAS_SKILL.md, 5-nov-2026)
    fondo: {imagen, modo: textura|foto, …}  (opcional; por escena `fondo:` otro o `fondo: false`): imagen real
         detrás del dibujo (textura difuminada, p. ej. el BOE; o foto a sangre con textos en blanco). En modo foto,
         Ken Burns opcional: `kenburns: true` (1,0 → 1,08), `zoom: [z0, z1]`, `mueve: [dx, dy]` px (27-oct-2026)
    fondo: {video: fotos/x.mp4, desde, velocidad, zoom, foco}  o  {videos: [clip | {video, en: palabra, …}], cada: 2.0}
         VÍDEO REAL a sangre debajo del dibujo (27-oct-2026): la escena se pinta transparente y se pone encima de los
         clips, con velo arriba/abajo (`velo: 0-1`) y textos en blanco. Detalle en engine/production/fondo_video.py;
         clips de Pexels/Pixabay/Commons con scripts/clips.py
    Los SVG pueden usar los colores del estilo como variables CSS: var(--acento), var(--papel), var(--tenue)…
    una marca de derecho: el artículo real del BOE se captura con scripts/captura_boe.py (frase a subrayar incluida).
    escenas: [{voz, svg: "<g>…</g>", anim: [{id, efecto, en, dur}], camara, transicion}]
         `subtitulo: "…"` (opcional, 18-nov-2026): el texto que se LEE cuando no es el que se dice (cifras en número
         mientras la voz las dice en letra; un nombre que la voz dice como suena). Las `en: palabra` se buscan en él.
         «5 %», «60 $»: la unidad va pegada a su número (espacio duro)
         `voz_recorte: 0.15` (opcional, 21-nov-2026): segundos que se quitan al principio de la voz de esa escena,
         sin ElevenLabs (el suspiro que deja [excited] delante de la primera palabra y retrasa el arranque)
         o {clip: {desde, hasta, congela, reacciones}}: un trozo de vídeo AJENO con su audio en una pantalla, que se
         congela y la mascota comenta (16-nov-2026; `fuente_clip:` obligatorio; formats/COMENTADO_SKILL.md y
         engine/production/clip_comentado.py); en una escena de comentario, `clip_quieto: true` pone el congelado pequeño
    estudio: {fondo, acento, delante}  + `plano:` por escena (partida | invertida | presentador | pantalla): pantalla
         partida con el presentador sobre un fondo de estudio y subtítulos en la costura (17-nov-2026; solo si la pieza
         trae `estudio:`; detalle en engine/production/estudio.py); en el estudio, `captura: {imagen, datos, pastilla,
         pasos: [{en, ver, zoom, subraya}]}` recorre una captura larga y subraya la frase
    cta: "…"   (rótulo final), caption_texto, hashtags, musica
    cta: {tipo, voz, texto}   (10-nov-2026, docs/CTA.md) la llamada declarada: `tipo` de formats/ctas.yaml (el que diga
         `scripts/cta.py siguiente <marca>`), `voz` = la frase de la última escena que la dice (no se añade sola: va
         en la voz de esa escena), `texto` = rótulo final opcional (sin él, no se pinta nada)
"""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from pathlib import Path
from typing import Any

import yaml

from engine.core.paths import brand_root, repo_root, salida_pieza
from engine.production import escenas as es
from engine.production.formats.infografia_temas import tema_de

ESTILOS = {
    "noche": {"fondo": "radial-gradient(ellipse 120% 80% at 50% 35%, #3a3f4a 0%, #1d2027 60%, #121418 100%)",
              "texto": "#e9edf2", "fuerte": "#ffffff", "acento": "#ffb347"},
    # una marca de finanzas (elegido por el autor el 21-oct-2026: «papel y naranja»)
    "papel": {"fondo": "radial-gradient(ellipse 120% 90% at 50% 40%, #fbf6ea 0%, #f1e8d4 70%, #e6dbc2 100%)",
              "texto": "#3b3226", "fuerte": "#1d160e", "acento": "#d9480f",
              "vars": {"carcasa": "#2a2420", "pant1": "#ffffff", "pant2": "#efe9de", "panel": "#e9dcc4", "linea": "#c9bda8",
                       "ok": "#2e7d5b", "papel": "#ffffff", "tinta-papel": "#1d160e", "tenue": "#7a6a55", "rojo": "#c0392b"}},
    # una marca de derecho (elegido por el autor el 21-oct-2026: «marino y oro»)
    "legal": {"fondo": "radial-gradient(ellipse 120% 85% at 50% 38%, #1d3766 0%, #11234a 58%, #0a1631 100%)",
              "texto": "#e9eef7", "fuerte": "#ffffff", "acento": "#d8b15a",
              "vars": {"carcasa": "#0a1226", "pant1": "#f5f7fb", "pant2": "#dfe5ef", "panel": "#e8edf6", "linea": "#b9c3d6",
                       "ok": "#2e7d5b", "papel": "#f8f4ea", "tinta-papel": "#13254a", "tenue": "#a7b4cb", "rojo": "#e2574c"}},
    # una marca de derecho en claro (prueba pedida por el autor el 26-oct-2026: el marino oscuro con el BOE de fondo «apaga» los vídeos
    # frente a los de una marca de finanzas): los mismos marino y oro, pero de tinta sobre un fondo gris azulado muy claro; el oro se
    # oscurece para que se lea sobre claro
    "legal_claro": {"fondo": "radial-gradient(ellipse 120% 90% at 50% 40%, #f7f9fc 0%, #eaeff7 62%, #dbe3ef 100%)",
                    "texto": "#24365c", "fuerte": "#0b1a3a", "acento": "#b07a1c",
                    "vars": {"carcasa": "#13254a", "pant1": "#ffffff", "pant2": "#eef2f8", "panel": "#e1e8f3",
                             "linea": "#c3cddd", "ok": "#2e7d5b", "papel": "#ffffff", "tinta-papel": "#13254a",
                             "tenue": "#5f6f8d", "rojo": "#c8343c", "marino": "#13254a", "oro": "#d8b15a"}},
    # Madrid (propuesto el 21-oct-2026, pendiente del visto bueno del autor): noche urbana y rojo Madrid; casi todo
    # va sobre foto real a sangre con el texto en blanco
    "madrid": {"fondo": "radial-gradient(ellipse 120% 85% at 50% 38%, #2b2b33 0%, #18181e 60%, #0e0e12 100%)",
               "texto": "#f1f1f4", "fuerte": "#ffffff", "acento": "#ef3340",
               "vars": {"carcasa": "#0e0e12", "pant1": "#f6f6f8", "pant2": "#e2e2e8", "panel": "#ececf1", "linea": "#bdbdc8",
                        "ok": "#2e9e6b", "papel": "#f7f5f0", "tinta-papel": "#18181e", "tenue": "#a9a9b6", "rojo": "#ef3340"}},
    # Madrid en crema (la paleta de fondo_marca, propuesta C del autor, 23-oct-2026) para las piezas dibujadas sin foto
    # a sangre (mapas ilustrados): crema, tinta y rojo
    "madrid_crema": {"fondo": "radial-gradient(ellipse 120% 90% at 50% 40%, #fbf7ef 0%, #f6efe4 62%, #ece2d2 100%)",
                     "texto": "#3d3946", "fuerte": "#1d1b2e", "acento": "#ef3340",
                     "vars": {"carcasa": "#1d1b2e", "pant1": "#ffffff", "pant2": "#efe8dc", "panel": "#ebe1d0",
                              "linea": "#d6cab6", "ok": "#2e9e6b", "papel": "#fffdf8", "tinta-papel": "#1d1b2e",
                              "tenue": "#8b8494", "rojo": "#ef3340"}},
    "pizarra": {"fondo": "radial-gradient(ellipse 120% 90% at 50% 40%, #2f4a3c 0%, #213528 70%, #18261d 100%)",
                "texto": "#e8efe6", "fuerte": "#ffffff", "acento": "#ffd166"},
    "pop": {"fondo": "linear-gradient(170deg, #ffe066 0%, #ffd43b 55%, #fcc419 100%)",
            "texto": "#1f1f1f", "fuerte": "#000000", "acento": "#e8590c"},
}


def rotulo_cta(spec: dict) -> str | None:
    """El rótulo final: `cta` si es texto (piezas de antes) o el `texto` de la llamada declarada `{tipo, voz, texto}`."""
    c = spec.get("cta")
    if isinstance(c, dict) and c.get("forma") == "etiqueta":   # estudio: su texto va en la etiqueta, no en un rótulo
        return None
    return (c.get("texto") or None) if isinstance(c, dict) else (c or None)


def _trozos_de(palabras: list[dict]) -> list[dict]:
    """Trozos de subtítulo (karaoke) de unas palabras con tiempos (los subtítulos propios del clip comentado)."""
    from engine.production.formats.infografia_video import _trozos
    return _trozos(palabras) if palabras else []


def _norm(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn").strip(",.:;…¿?¡!\"'")


def _tiempo(en: Any, palabras: list[dict], off: float) -> float:
    """`en` en segundos de escena: número, o palabra de la voz ("agujero", "capa#2")."""
    if isinstance(en, (int, float)):
        return float(en)
    txt, _, n = str(en).partition("#")
    objetivo, n = _norm(txt), int(n or 1)
    # primero la palabra EXACTA y, si no está (o no tantas veces), la que empieza así («agujero» → «agujeros»).
    # 26-nov-2026: en i42 «Code.» caía en «Codex,», que se dice antes, y VS Code salía en 2.º lugar en vez de el último
    for igual in (lambda p: p == objetivo, lambda p: p.startswith(objetivo)):
        vistas = 0
        for w in palabras:
            if igual(_norm(w["text"])):
                vistas += 1
                if vistas == n:
                    return w["start"] + off
    from engine.production.mascotas import comun
    if comun.ANCLAS_PERDIDAS is not None:   # frase cambiada en el editor del panel: sin su palabra, al empezar la frase
        comun.ANCLAS_PERDIDAS.append(str(en))
        return off
    raise ValueError(f"la palabra '{en}' no aparece en la voz de la escena")


JS_ANIM = r"""
const LEN = {};
function prepara() {
  for (const a of ANIM) {
    const el = document.getElementById(a.id); if (!el) continue;
    if (a.efecto === 'dibuja') {
      el.querySelectorAll('path,line,polyline,polygon,circle,rect,ellipse').forEach((p, i) => {
        const L = p.getTotalLength ? p.getTotalLength() : 1000;
        p.style.strokeDasharray = L; p.dataset.len = L; });
      if (el.getTotalLength) { const L = el.getTotalLength(); el.style.strokeDasharray = L; el.dataset.len = L; }
    }
    if (['aparece','pop','entra_izq','entra_der','entra_arriba','entra_abajo','cuenta','subraya','enciende','escribe','crece'].includes(a.efecto)) el.style.opacity = 0;
    // cuenta sobre un <g> (cifra_grande pone el id en el grupo): cuenta su <text>, no borra el dibujo (26-nov-2026)
    if (a.efecto === 'cuenta') { a._txt = el.tagName === 'text' ? el : (el.querySelector('text') || el);
      a._txt.dataset.fin = a._txt.textContent; }
    // escribe (26-nov-2026): el texto se va escribiendo letra a letra mientras se dice (todos los <text> del grupo, en orden)
    if (a.efecto === 'escribe') { a._t = [...(el.tagName === 'text' ? [el] : el.querySelectorAll('text'))].map(x => {
        const hoja = x.querySelector('tspan') ? [...x.querySelectorAll('tspan')] : [x];
        return hoja.map(h => { const f = h.textContent; return {h, f}; }); }).flat();
      a._n = a._t.reduce((s, x) => s + x.f.length, 0) || 1; a._t.forEach(x => { x.h.textContent = ''; }); }
    // despliega (26-nov-2026): como `rellena`, pero cada hijo sube y se funde, escalonado a lo largo de `dur`/`hasta`
    if (a.efecto === 'despliega') { const hs = [...el.children]; (a.orden === 'inverso' ? hs.reverse() : hs).forEach((h, i) => {
        h.style.opacity = 0; h.dataset.i = i; }); el.dataset.n = hs.length; }
    if (a.efecto === 'rellena') {   // cada hijo se oculta y entra por orden (bloques de un tubo, casillas, monedas…)
      const hs = [...el.children]; (a.orden === 'inverso' ? hs.reverse() : hs).forEach((h, i) => {
        h.style.opacity = 0; h.dataset.i = i; h.style.transformBox = 'fill-box'; h.style.transformOrigin = 'center'; });
      el.dataset.n = hs.length; }
    if (a.efecto === 'ruta') { const p = document.getElementById(a.ruta); if (p && p.getTotalLength) { a._p = p; a._L = p.getTotalLength(); } }
    const bb = el.getBBox ? el.getBBox() : {x:0,y:0,width:0,height:0};
    el.dataset.cx = bb.x + bb.width / 2; el.dataset.cy = bb.y + bb.height / 2;
    el.style.transformBox = 'fill-box';
    el.style.transformOrigin = a.efecto === 'subraya' ? 'left center' : a.efecto === 'crece' ? 'center bottom' : 'center';
  }
}
let listo = false;
function anima(t) {
  if (!listo) { prepara(); listo = true; }
  for (const a of ANIM) {
    const el = document.getElementById(a.id); if (!el) continue;
    const u = (t - a.t) / a.dur;
    switch (a.efecto) {
      case 'dibuja': {
        const k = ease(u);
        const ps = el.querySelectorAll('path,line,polyline,polygon,circle,rect,ellipse');
        (ps.length ? ps : [el]).forEach(p => { const L = +p.dataset.len || 1000; p.style.strokeDashoffset = L * (1 - k); });
        break; }
      case 'aparece': el.style.opacity = clamp(u); el.style.transform = `scale(${0.94 + 0.06 * ease(u)})`; break;
      case 'pop': el.style.opacity = clamp(u * 3); el.style.transform = `scale(${0.4 + 0.6 * rebote(u)})`; break;
      case 'entra_izq': el.style.opacity = clamp(u * 2); el.style.transform = `translateX(${-(1 - ease(u)) * 260}px)`; break;
      case 'entra_der': el.style.opacity = clamp(u * 2); el.style.transform = `translateX(${(1 - ease(u)) * 260}px)`; break;
      case 'entra_arriba': el.style.opacity = clamp(u * 2); el.style.transform = `translateY(${-(1 - ease(u)) * 220}px)`; break;
      case 'entra_abajo': el.style.opacity = clamp(u * 2); el.style.transform = `translateY(${(1 - ease(u)) * 220}px)`; break;
      case 'sale': if (t >= a.t) { el.style.opacity = clamp(1 - u); } break;
      case 'subraya': el.style.opacity = t >= a.t ? 1 : 0; el.style.transform = `scaleX(${ease(u)})`; break;
      case 'flujo': el.style.strokeDashoffset = t >= a.t ? -(t - a.t) * (a.vel || 120) : 0;
                    el.style.opacity = t >= a.t ? clamp(u * 3) : (a.antes === 'oculto' ? 0 : 1); break;
      case 'gira': if (t >= a.t) el.style.transform = `rotate(${(t - a.t) * (a.vel || 180)}deg)`; break;
      // late: solo se funde al entrar si estaba oculto (si ya se veía, el fundido desde 0 parpadeaba)
      case 'late': if (t >= a.t) { const s = 1 + 0.08 * Math.sin((t - a.t) * 7); el.style.transform = `scale(${s})`;
                    if (a.antes === 'oculto') el.style.opacity = clamp(u * 3); } else if (a.antes === 'oculto') el.style.opacity = 0; break;
      case 'cuenta': { el.style.opacity = a.desde != null && t < a.t ? 1 : clamp(u * 3);
        const tx = a._txt || el, m = (tx.dataset.fin || '').match(/^(\D*)([\d.,]+)(.*)$/);
        if (m) { const v = parseFloat(m[2].replace(/\./g, '').replace(',', '.')); const dec = (m[2].split(',')[1] || '').length;
          const v0 = +(a.desde || 0); tx.textContent = m[1] + num(v0 + (v - v0) * ease(u), dec) + m[3]; } break; }
      // --- movimiento (26-oct-2026, el autor: «que haya movimiento, que vayan pasando cosas») ---
      // mueve: de donde está dibujado a +dx,+dy (y escala `a`), con suavizado; se queda allí
      case 'mueve': { const k = curva(a.curva, u); el.style.transform =
        `translate(${(a.dx || 0) * k}px, ${(a.dy || 0) * k}px) scale(${1 + ((a.escala || 1) - 1) * k}) rotate(${(a.giro || 0) * k}deg)`; break; }
      // avanza: sin parar a vx,vy px/s desde `en` (tráfico, cinta, nubes); con `bucle: L` vuelve a empezar cada L px
      // (dibuja el patrón repetido para que el salto no se note). `continua`: desde el principio del vídeo (T0)
      case 'avanza': { const fin = a.t_fin != null ? a.t_fin : Infinity;   // `hasta`: se para ahí (frenando 0,5 s)
        const t0 = a.continua ? -T0 : a.t;
        let s;   // «segundos a toda velocidad» recorridos (distancia / velocidad)
        if (a.t_frena != null && a.t_fin != null) {   // `frena` → `hasta`: frena entre las dos (y queda en `para` px)
          const tf = Math.min(a.t_frena, fin), Tb = Math.max(0.05, fin - tf), sf = Math.max(0, tf - t0);
          const D = a.para != null ? Math.abs(a.para) / (Math.hypot(a.vx || 0, a.vy || 0) || 1) - sf : Tb / 2;
          if (t <= tf) s = Math.max(0, t - t0);
          else { const w = clamp((t - tf) / Tb); s = sf + Tb * (w * w * w - 2 * w * w + w) + D * (3 * w * w - 2 * w * w * w); }
        } else s = t <= fin ? Math.max(0, t - t0) : Math.max(0, fin - t0) + 0.25 * (1 - Math.pow(1 - clamp((t - fin) / 0.5), 2));
        let ox = s * (a.vx || 0), oy = s * (a.vy || 0);
        if (a.bucle) { const L = +a.bucle; if (a.vx) ox = ((ox % L) + L) % L * Math.sign(a.vx); if (a.vy) oy = ((oy % L) + L) % L * Math.sign(a.vy); }
        el.style.transform = `translate(${ox}px, ${oy}px)`; break; }
      // ruta: recorre el trazado del path `ruta` (su id) en `dur`; `orienta: true` gira el objeto con la curva
      case 'ruta': { if (!a._p) break; const k = curva(a.curva, u), P = a._p.getPointAtLength(a._L * k);
        let ang = 0; if (a.orienta) { const Q = a._p.getPointAtLength(Math.min(a._L, a._L * k + 1)); ang = Math.atan2(Q.y - P.y, Q.x - P.x) * 180 / Math.PI; }
        el.style.transform = `translate(${P.x - el.dataset.cx}px, ${P.y - el.dataset.cy}px) rotate(${ang + (a.giro || 0)}deg)`; break; }
      // rellena: los hijos entran uno a uno en `dur` (un tubo que se llena, casillas que se marcan, coches que llegan)
      case 'rellena': { const n = +el.dataset.n || 1; [...el.children].forEach(h => { const i = +h.dataset.i;
        const v = clamp((u * n - i) * 1.6); h.style.opacity = v; h.style.transform = `scale(${0.6 + 0.4 * rebote(v)})`; }); break; }
      // --- 26-nov-2026 (el autor, i47: «todo muy lento… que se vaya desplegando, alineado con la voz») ---
      // escribe: letra a letra en `dur` (o hasta `hasta`); el grupo se ve desde `en`
      case 'escribe': { el.style.opacity = t >= a.t ? 1 : 0; if (!a._t) break;
        let quedan = Math.round(clamp(u) * a._n); a._t.forEach(x => { const k = Math.min(x.f.length, Math.max(0, quedan));
          x.h.textContent = x.f.slice(0, k); quedan -= x.f.length; }); break; }
      // resalta: un latido con brillo del acento al decir su palabra (no se oculta antes: ya estaba)
      case 'resalta': { if (t < a.t) break; const k = clamp(u), b = Math.sin(Math.PI * k);
        el.style.transform = `scale(${1 + 0.12 * b})`;
        el.style.filter = b > 0.01 ? `drop-shadow(0 0 ${Math.round(26 * b)}px var(--acento, #FFD60A))` : 'none'; break; }
      // crece: de abajo arriba (barras, columnas, montones); lo horizontal es `subraya`
      case 'crece': el.style.opacity = t >= a.t ? 1 : 0; el.style.transform = `scaleY(${Math.max(0.001, ease(u))})`; break;
      // despliega: los hijos entran uno a uno subiendo 40 px (listas, cuadrículas, pasos) a lo largo de `dur`
      case 'despliega': { const n = +el.dataset.n || 1; [...el.children].forEach(h => { const i = +h.dataset.i;
        const v = clamp((u * n - i) * 1.4); h.style.opacity = v; h.style.transform = `translateY(${(1 - ease(v)) * 40}px)`; }); break; }
      // flota / balancea: vida en reposo para que nada quede muerto (desde `en`, por defecto 0)
      case 'flota': { const s = Math.max(0, t - a.t); el.style.transform =
        `translateY(${Math.sin(s * (a.vel || 2.2) + (a.fase || 0)) * (a.amp || 10)}px)`; break; }
      case 'balancea': { const s = Math.max(0, t - a.t); el.style.transform =
        `rotate(${Math.sin(s * (a.vel || 2.4) + (a.fase || 0)) * (a.amp || 4)}deg)`; break; }
      // luces: parpadea (sirena, intermitentes; sin transform, se suma a lo que haga su grupo) y enciende (fundido quieto)
      case 'parpadea': if (t >= a.t) { const f = (t - a.t) * (a.vel || 2) + (a.fase || 0), m = a.min || 0;
          el.style.opacity = m + (1 - m) * clamp(0.5 + 2.5 * Math.sin(f * 2 * Math.PI)); }
        else if (a.antes === 'oculto') el.style.opacity = 0; break;
      case 'enciende': el.style.opacity = clamp(u); break;
      // voltea: media vuelta por el eje vertical (scaleX = cos) con un leve acercamiento a mitad de giro; `cara`
      // frente (visible hasta la mitad) o dorso (visible desde la mitad). Antes de `en`, frente visible y dorso oculto
      case 'voltea': { const k = (CURVAS[a.curva] || suave)(clamp(u)), c = Math.cos(Math.PI * k), dorso = a.cara === 'dorso';
        const sx = Math.max(0.001, dorso ? -c : c), z = 1 + 0.05 * Math.sin(Math.PI * k);
        el.style.opacity = (dorso ? c < 0 : c >= 0) ? 1 : 0; el.style.transform = `scale(${sx * z}, ${z})`; break; }
    }
  }
}
const CURVAS = {sale: ease, suave: suave, lineal: x => clamp(x), acelera: x => clamp(x) * clamp(x)};
function curva(nombre, u) { return (CURVAS[nombre] || ease)(u); }
function camara(t) {
  const g = document.getElementById('lienzo'); if (!g || !CAM.length) return;
  let a = CAM[0], b = CAM[0];
  for (let i = 0; i < CAM.length; i++) { if (t >= CAM[i].t) { a = CAM[i]; b = CAM[i + 1] || CAM[i]; } }
  const u = b === a ? 1 : suave((t - a.t) / Math.max(0.01, (b.t - a.t)));
  const z = lerp(a.zoom, b.zoom, u), x = lerp(a.x, b.x, u), y = lerp(a.y, b.y, u);
  g.setAttribute('transform', `translate(${540 - x * z} ${1060 - y * z}) scale(${z})`);
}
"""


_BALANZA = """<g transform="translate(372 1772)" fill="none" stroke="var(--acento)" stroke-width="5" stroke-linecap="round"
stroke-linejoin="round"><line x1="34" y1="-6" x2="34" y2="44"/><line x1="18" y1="44" x2="50" y2="44"/><line x1="2" y1="4" x2="66" y2="4"/>
<path d="M2 4 L-10 30 Q2 40 14 30 Z"/><path d="M66 4 L54 30 Q66 40 78 30 Z"/></g>
<text x="470" y="1818" font-size="44" fill="var(--fuerte)" letter-spacing="-1">una marca de derecho</text>"""


PIE_Y = 1440   # línea base de la fuente (antes 1658: quedaba debajo de la descripción de Reels/TikTok/Shorts)


def _pie(spec: dict, esc: dict, cx: float = 540, maximo: float = 1000) -> str:
    """Pie fijo de marca (spec `pie: {marca, fuente}`): la fuente o el aviso bajo una línea de acento y la
    marca. Sin cajas detrás (regla del autor). Una escena lo quita con `pie: false` o cambia la fuente con `fuente:`.
    `cx`: centro del pie (con presentador en una esquina, el pie se aparta al lado contrario); `maximo`: ancho libre
    (la fuente se achica hasta caber, para que no se meta debajo de la mascota)."""
    pie = spec.get("pie") or {}
    if not pie or esc.get("pie") is False:
        return ""
    if spec.get("presentador"):   # con mascota la marca es ella: ni logo ni nombre, solo la fuente (el autor, 22-oct-2026)
        pie = {k: v for k, v in pie.items() if k not in ("logo", "marca")}
    from html import escape
    partes = []
    fuente = esc.get("fuente", pie.get("fuente"))
    if fuente:
        from engine.production.bloques import ajusta
        tam = ajusta(fuente, pie.get("fuente_tam", 33), maximo, peso=600, esp=0, minimo=22)
        # a la altura de los pies de la mascota: más abajo lo tapa la descripción de la app (zona segura, 22-oct-2026)
        partes.append(f'<line x1="{cx - 120}" y1="{PIE_Y - 50}" x2="{cx + 120}" y2="{PIE_Y - 50}" stroke="var(--acento)" stroke-width="3"/>'
                      f'<text x="{cx}" y="{PIE_Y}" text-anchor="middle" font-size="{tam}" '
                      f'fill="var(--tenue)" style="font-weight:600">{escape(fuente)}</text>')
    marca = pie.get("marca")
    if pie.get("logo"):  # logo real de la marca (PNG relativo al repo), centrado abajo
        import base64
        png = repo_root() / pie["logo"]
        from PIL import Image
        w = float(pie.get("logo_ancho", 380))
        h = w * (lambda s: s[1] / s[0])(Image.open(png).size)
        datos = base64.b64encode(png.read_bytes()).decode()
        partes.append(f'<image href="data:image/png;base64,{datos}" x="{cx - w / 2:.0f}" y="{1800 - h / 2:.0f}" '
                      f'width="{w:.0f}" height="{h:.0f}"/>')
    elif marca == "una marca de derecho":
        partes.append(_BALANZA)
    elif marca:
        partes.append(f'<text x="540" y="1818" text-anchor="middle" font-size="50" fill="var(--fuerte)" '
                      f'letter-spacing="-1">{escape(marca)}</text>')
    return ('<svg class="ilu" viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg">' + "".join(partes) + "</svg>"
            if partes else "")


# Efecto de sonido que acompaña a cada animación (biblioteca brands/_shared/sfx, scripts/generar_sfx.py).
# Por animación: `sonido: <nombre>` o `sonido: false`; por escena: `sonido:` (el de entrada, por defecto whoosh)
# o `sonido: false`; por pieza: `sonidos: false`.
SONIDO_POR_EFECTO = {"pop": "pop", "entra_izq": "entra", "entra_der": "entra", "entra_arriba": "entra",
                     "entra_abajo": "entra", "dibuja": "rotulador", "subraya": "marcador", "cuenta": "contador",
                     "rellena": "bloque_clic", "ruta": "barrido", "mueve": "desliza",   # 26-oct: los de movimiento
                     # 26-nov-2026 (el autor, i47: «gráfica, sonidos… que no se quede parado»): `aparece` ya no es mudo y
                     # los efectos nuevos traen el suyo
                     "aparece": "whoosh", "escribe": "teclado", "resalta": "tick", "crece": "desliza",
                     "despliega": "cartas_salen"}
# las de por defecto rotan entre sus variantes (antes, diez «pop» idénticos seguidos)
VARIANTES_SONIDO = {"pop": ("pop", "pop_2", "pop_3"), "entra": ("entra", "entra_2", "entra_3"),
                    "whoosh": ("whoosh_2", "whoosh_3", "whoosh"), "tick": ("tick", "tick_2", "tick_3")}
DUR_POR_EFECTO = {"escribe": 1.2, "despliega": 0.9, "crece": 0.8, "resalta": 0.5}
CASCADA_S = 0.12   # lo que entra con la misma palabra, uno detrás de otro (no de golpe)
_ENTRADAS = ("pop", "aparece", "entra_izq", "entra_der", "entra_arriba", "entra_abajo", "escribe", "crece", "dibuja")


def _cascada(pedidas: list[dict], anims: list[dict]) -> None:
    """26-nov-2026 (i47: las siete rondas entraban de golpe con «100»): las entradas atadas a la MISMA palabra (o al mismo
    segundo) y sin `retraso` propio entran en cascada, CASCADA_S una detrás de otra, en el orden en que están escritas.
    `junto: true` en una animación la deja entrar a la vez que la anterior."""
    grupos: dict = {}
    for p, a in zip(pedidas, anims):
        if a.get("efecto") in _ENTRADAS and "retraso" not in p and not p.get("junto"):
            grupos.setdefault(str(p.get("en", 0.0)), []).append(a)
    for g in grupos.values():
        for i, a in enumerate(g[1:], 1):
            a["t"] = round(a["t"] + i * CASCADA_S, 3)
            a["_cascada"] = True


# textos en blanco sobre foto o vídeo a sangre (la fuente del pie, en crema claro)
_TEXTO_SOBRE_FOTO = ("#subs{color:#fff!important;text-shadow:0 3px 14px rgba(0,0,0,.7)!important}#subs b{color:#fff!important}"
                     ".cta{text-shadow:0 3px 14px rgba(0,0,0,.6)}:root{--fuerte:#ffffff;--tenue:#f1e7d8}")


def _kenburns(f: dict) -> tuple[str, str]:
    """Zoom o desplazamiento lento de la foto de fondo (27-oct-2026), opcional: `kenburns: true` (1,0 → 1,08),
    `zoom: [1.0, 1.1]` (o [1.1, 1.0] para alejarse) y `mueve: [dx, dy]` en px a lo largo de la escena (nunca deja ver
    el borde: se limita a lo que da el zoom). Devuelve (css extra, js); vacío si no se pide nada."""
    z = f.get("zoom")
    if not (f.get("kenburns") or isinstance(z, (list, tuple)) or f.get("mueve")):
        return "", ""
    z0, z1 = (float(z[0]), float(z[1])) if isinstance(z, (list, tuple)) else (1.0, float(z or 1.08))
    dx, dy = (float(v) for v in (f.get("mueve") or (0, 0)))
    if dx or dy:   # para desplazarse hace falta margen todo el rato: el zoom no baja de lo que pide el desplazamiento
        minimo = 1 + max(abs(dx) / 540, abs(dy) / 960) + 0.005
        z0, z1 = max(z0, minimo), max(z1, minimo)
    css = f".fondo img{{transform-origin:{f.get('foco', '50% 50%')};will-change:transform}}"
    js = (f"\nconst KB = {json.dumps({'z0': z0, 'z1': z1, 'dx': dx, 'dy': dy})};\n"
          "const _escenaSinKB = escena;\n"
          "escena = t => { _escenaSinKB(t); const im = document.querySelector('.fondo img'); if (!im) return;\n"
          "  const u = suave(t / DUR), z = lerp(KB.z0, KB.z1, u), mx = (z - 1) * 540, my = (z - 1) * 960;\n"
          "  im.style.transform = `translate(${clamp(KB.dx * u, -mx, mx)}px, ${clamp(KB.dy * u, -my, my)}px) scale(${z})`; };\n")
    return css, js


def _fondo(base: Path, f: dict | None) -> tuple[str, ...]:
    """Fondo real detrás de la ilustración (para que no todo sea dibujo sobre color liso, que «parece IA»).
    `modo: textura` → la imagen difuminada, en gris y casi transparente (p. ej. el propio BOE en una marca de derecho);
    `modo: foto` → foto a sangre con degradados arriba/abajo y textos en blanco (p. ej. el gancho de una marca de finanzas); con
    Ken Burns opcional (`kenburns`, `zoom: [z0, z1]`, `mueve: [dx, dy]`);
    `video:` / `videos:` → VÍDEO REAL a sangre (27-oct-2026, engine/production/fondo_video.py): aquí solo va el velo de
    arriba y abajo y la página queda transparente; los clips los pone `escenas.render` debajo.
    `imagen` es relativa al spec. Devuelve (html, css) o (html, css, js)."""
    if not f:
        return "", ""
    from engine.production import fondo_video
    if fondo_video.es_video(f):
        v = f.get("velo", 1.0)
        v = 0.0 if v is False else float(v)
        velo = (f".velo{{position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,{0.55 * v:.3f}) 0%,"
                f"rgba(0,0,0,0) 28%,rgba(0,0,0,0) 62%,rgba(0,0,0,{0.7 * v:.3f}) 100%)}}") if v > 0 else ""
        return (('<div class="velo"></div>' if velo else ""),
                "html,body{background:transparent!important}#fondo{display:none}" + velo + _TEXTO_SOBRE_FOTO)
    import base64
    ruta = (base / f["imagen"]) if not Path(f["imagen"]).is_absolute() else Path(f["imagen"])
    tipo = "jpeg" if ruta.suffix.lower() in (".jpg", ".jpeg") else "png"
    src = f"data:image/{tipo};base64," + base64.b64encode(ruta.read_bytes()).decode()
    if f.get("modo", "textura") == "foto":
        css = (f".fondo{{position:absolute;inset:0}}.fondo img{{width:100%;height:100%;object-fit:cover;"
               f"object-position:{f.get('foco', '50% 50%')}}}"
               ".fondo:after{content:'';position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,.55) 0%,"
               "rgba(0,0,0,0) 28%,rgba(0,0,0,0) 62%,rgba(0,0,0,.7) 100%)}" + _TEXTO_SOBRE_FOTO)
        kb_css, kb_js = _kenburns(f)
        if kb_js:
            return f'<div class="fondo"><img src="{src}"></div>', css + kb_css, kb_js
    else:
        css = (".fondo{position:absolute;inset:0;overflow:hidden}.fondo img{position:absolute;left:-40%;top:-5%;height:115%;"
               f"filter:blur({f.get('desenfoque', 5)}px) grayscale(1);opacity:{f.get('opacidad', 0.13)};"
               f"transform:rotate({f.get('giro', -8)}deg)}}")
    return f'<div class="fondo"><img src="{src}"></div>', css


def html_escena(t_estilo: dict, t: dict, esc: dict, anims: list[dict], cam: list[dict], subs: list, dur: float,
                cta: str | None, t_cta: float, pie: str = "", fondo: tuple[str, ...] = ("", ""), t0: float = 0.0,
                contorno: bool = False) -> str:
    """`t0`: cuándo empieza la escena en el vídeo (para `avanza` con `continua`); `contorno`: subtítulos blancos con
    borde (spec `subtitulos: contorno`). `fondo`: lo que da `_fondo` (html, css[, js del Ken Burns])."""
    # colores del estilo como variables CSS para los SVG (var(--fuerte), var(--tenue)…)
    variables = ";".join(f"--{k}:{v}" for k, v in {"fuerte": t_estilo["fuerte"], "texto": t_estilo["texto"],
                                                    **(t_estilo.get("vars") or {})}.items())
    css = f"""
:root{{{variables}}}
body{{background:{t_estilo['fondo']}}}
svg.ilu{{position:absolute;left:0;top:0;width:1080px;height:1920px}}
svg.ilu text{{font-family:'Inter';font-weight:800}}
#subs{{font-family:'Inter';font-weight:500;font-size:66px;color:{t_estilo['texto']};-webkit-text-stroke:0;text-shadow:none;
letter-spacing:-.01em;line-height:1.1}}
#subs b{{color:{t_estilo['fuerte']};font-weight:800}}
.cta{{position:absolute;left:60px;right:60px;top:1440px;text-align:center;font-family:'Bricolage';font-weight:800;font-size:62px;
color:{t_estilo['acento']};opacity:0}}
"""
    if contorno:   # sobre un mundo a pantalla completa (asfalto oscuro, coches y fondo claro): blanco con borde marino
        css += ("#subs{color:#fff!important;-webkit-text-stroke:11px var(--carcasa,#13254a)!important;paint-order:stroke fill;"
                "text-shadow:0 5px 18px rgba(10,20,40,.35)!important;font-weight:700!important}"
                "#subs b{color:var(--oro,#ffd166)!important;font-weight:800}")
    css += fondo[1]
    cuerpo = (fondo[0] + f'<svg class="ilu" viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg"><g id="lienzo">{esc["svg"]}</g></svg>'
              + pie + (f'<div class="cta">{cta}</div>' if cta else ""))
    js = (f"const ANIM = {json.dumps(anims)}; const CAM = {json.dumps(cam)}; const TCTA = {t_cta:.3f}; "
          f"const T0 = {t0:.4f};\n" + JS_ANIM +
          f"""
function escena(t) {{ anima(t); camara(t);
  const c = document.querySelector('.cta'); if (c) {{ const u = clamp((t - TCTA) / 0.35); c.style.opacity = u;
    c.style.transform = `scale(${{0.85 + 0.15 * rebote(u)}})`; }} }}
""")
    if len(fondo) > 2 and fondo[2]:   # Ken Burns de la foto de fondo (solo si se pide: el resto, igual que antes)
        js += f"const DUR = {dur:.3f};" + fondo[2]
    return es.pagina(t, cuerpo, css=css, js=js, subs=subs, subs_y=230)


def _estilo(nombre: str, brand: str) -> dict:
    """Un estilo del motor o, si no lo es, uno de la marca (`estilos_explica:` en su config/production.yaml, 5-nov-2026:
    las marcas nuevas traen el suyo sin que el motor tenga que conocerlas)."""
    if nombre in ESTILOS:
        return ESTILOS[nombre]
    p = brand_root(brand) / "config" / "production.yaml"
    propios = ((yaml.safe_load(p.read_text(encoding="utf-8")) or {}).get("estilos_explica") or {}) if p.exists() else {}
    if nombre not in propios:
        raise ValueError(f"estilo '{nombre}': ni del motor ({', '.join(ESTILOS)}) ni de {brand} ({', '.join(propios) or 'ninguno'})")
    return propios[nombre]


def _con_edicion(spec: dict) -> tuple[list[dict], list[int]]:
    """Las escenas con lo que el autor cambió en el editor del panel, sin IA (`ficha.edicion`, 6-nov-2026), encima del guion:
    `orden` (números de escena desde 1, en el orden nuevo; las que faltan, quitadas), `voz` ({n: frase nueva}) y
    `velocidad`. Devuelve (escenas, su número en `escenas:`). Con edición, una animación o un gesto cuya palabra ya no se
    dice sale al empezar su frase (mascotas/comun.ANCLAS_PERDIDAS) en vez de parar el render. Quien rehaga la pieza con
    IA mete esto en `escenas:` y borra `ficha.edicion`."""
    from engine.production.mascotas import comun
    ed = (spec.get("ficha") or {}).get("edicion") or {}
    escs = spec["escenas"]
    comun.ANCLAS_PERDIDAS = [] if ed else None
    if not ed:
        return escs, list(range(1, len(escs) + 1))
    voces = {int(k): str(v).strip() for k, v in (ed.get("voz") or {}).items() if str(v).strip()}
    orden = [int(n) for n in (ed.get("orden") or range(1, len(escs) + 1)) if 1 <= int(n) <= len(escs)]
    if not orden:
        raise ValueError("la edición del panel deja el vídeo sin escenas")
    if ed.get("velocidad"):
        spec["video"] = {**(spec.get("video") or {}), "velocidad": float(ed["velocidad"])}
    spec["escenas"] = [{**escs[n - 1], **({"voz": voces[n]} if n in voces else {})} for n in orden]
    return spec["escenas"], orden


def producir(spec_path: Path, *, brand: str = "ejemplo", log: Any = None, previa: Any = None) -> Path:
    """`previa`: función que recibe las escenas ya montadas (las mismas páginas que irían al render) y hace la vista
    previa en vez del vídeo (engine/production/previa.py, `pieza.py previa`)."""
    spec = yaml.safe_load(Path(spec_path).read_text(encoding="utf-8"))
    vid = spec["id"]
    out_dir = salida_pieza(brand, vid)
    out_dir.mkdir(parents=True, exist_ok=True)
    t = tema_de(spec)
    estilo = _estilo(spec.get("estilo", "noche"), brand)
    t = {**t, "acento": estilo["acento"]}
    escs, numeros = _con_edicion(spec)
    # bucle (video.loop): la última frase enlaza con la primera y el último fotograma se funde con el primero, para que
    # el vídeo «siga» al repetirse (el autor, 21-oct-2026: nada de cierre con logo, que la gente se va; que repitan)
    bucle = bool((spec.get("video") or {}).get("loop", False))
    for e in escs:  # el SVG puede ir en un archivo aparte (más cómodo de editar): svg_archivo relativo al spec
        if e.get("svg_archivo"):
            e["svg"] = (Path(spec_path).parent / e["svg_archivo"]).read_text(encoding="utf-8")
    from engine.production import clip_comentado as cc
    # clip comentado (16-nov-2026, engine/production/clip_comentado.py): las escenas `clip:` no llevan voz nuestra; suena
    # el trozo del vídeo ajeno, nivelado a la voz de la mascota
    hay_clip = any(cc.es_clip(e) for e in escs)
    # puesta en escena «estudio» (17-nov-2026, engine/production/estudio.py): solo si la pieza trae `estudio:`
    # (import solo con `estudio:`: las copias del motor sin el estudio, como los kits, hacen explica igual; 30-nov-2026)
    est = None
    if spec.get("estudio"):
        from engine.production import estudio as est_mod
        est = est_mod.activo(spec)
    if est and hay_clip:
        raise ValueError("estudio: el clip comentado todavía no va dentro del estudio (quita `estudio:` o las escenas `clip:`)")
    capas_est: list[dict] = []
    # `subtitulo:` por escena (18-nov-2026): lo que se LEE si no es lo que se dice («5,5 puntos» mientras la voz dice
    # «cinco puntos y medio»; un nombre que la voz dice como suena); sin él, el subtítulo es la voz, como siempre
    subs_txt = [e.get("subtitulo") for e in escs if not cc.es_clip(e)]
    # `voz_recorte:` por escena (21-nov-2026): segundos que se quitan al principio de su voz (escenas.voces)
    recs = [e.get("voz_recorte") for e in escs if not cc.es_clip(e)]
    vz_voz = es.voces([e["voz"] for e in escs if not cc.es_clip(e)], spec, brand, out_dir,
                      **({"subtitulos": subs_txt} if any(subs_txt) else {}),
                      **({"recortes": recs} if any(recs) else {}))
    vz = []
    if hay_clip:
        f_clip = cc.fuente(spec, Path(spec_path).parent)
        objetivo = cc.nivel_voz([v["clip"] for v in vz_voz])
        it = iter(vz_voz)
        for k, e in enumerate(escs):
            if not cc.es_clip(e):
                vz.append(next(it))
                continue
            c = cc._cfg(spec, e["clip"])
            desde, hasta = float(c["desde"]), float(c["hasta"])
            if hasta <= desde:
                raise ValueError(f"clip comentado, escena {k + 1}: `hasta` ({hasta}) no es mayor que `desde` ({desde})")
            audio, gan = cc.audio_trozo(f_clip["_video"], desde, hasta, objetivo, out_dir / "_clip")
            pal = cc.palabras(f_clip, desde, hasta)
            print(f"clip comentado: escena {k + 1}, {desde:g}-{hasta:g} s, audio a {objetivo:.1f} LUFS "
                  f"(la voz de la mascota; {gan:+.1f} dB)")
            vz.append({"texto": " ".join(w["text"] for w in pal), "clip": audio, "dur": hasta - desde,
                       "palabras": pal, "trozos": [], "_clip": c})
    else:
        vz = vz_voz
    from engine.production import fondo_video
    clips_usados: list[str] = []
    tramos_clip: list[tuple[float, float]] = []
    ultimo_quieto: Path | None = None
    off = 0.12
    escenas, inicios, comienzos, acum, efectos, cuadros = [], [], [], 0.0, [], 0
    n_sonido, golpes = 0, []   # rotación de las variantes de sonido; guion de golpes (_golpes.json, 26-nov-2026)
    # presentador (mascota en una esquina, mascotas/presentador.py; aquí cada escena lleva su `codi:`): el pie de cada
    # escena se aparta al lado contrario
    from engine.production.mascotas.presentador import POS, x_pos
    pres = spec.get("presentador")
    xs, abiertos, xp, ab = [], [], x_pos((pres or {}).get("pos", "dcha"), POS["dcha"]), False
    for e in escs:
        cd = e.get("codi") or {}
        xp = x_pos(cd.get("pos"), xp)
        marcas = [cd, *(cd.get("momentos") or [])]
        # libro abierto en algún momento de la escena: ocupa ~190 px más hacia el centro (el pie tiene que apartarse más)
        abiertos.append((ab and not cd.get("cierra")) or any(m.get("abre") for m in marcas))
        for m in marcas:
            ab = True if m.get("abre") else False if m.get("cierra") else ab
        xs.append(xp)
    for k, (e, v) in enumerate(zip(escs, vz)):
        ultima = k == len(escs) - 1
        if v.get("_clip") is not None:   # escena de clip comentado (clip_comentado.py)
            c = v["_clip"]
            desde, hasta, L = float(c["desde"]), float(c["hasta"]), v["dur"]
            sigue_comentario = not ultima and not cc.es_clip(escs[k + 1])
            congela = float(c.get("congela", cc.CONGELA if sigue_comentario else 0.0))
            d = round(L + congela, 3)
            m = cc.marco(c)
            foco, foco_y = float(c.get("foco", 0.5)), float(c.get("foco_y", 0.42))
            reanuda = k > 0 and not cc.es_clip(escs[k - 1])
            svg, anims = cc.overlay(c, f_clip, m, L, congela, reanuda, estilo)
            propios = str(c.get("subtitulos", "ninguno")) == "propios"
            subs = es.subs_de(_trozos_de(v["palabras"]), 0.0, original=True) if propios else []
            fondo_cc = cc.capas_html(estilo, t, m, m["y"] + m["alto"] - 200 if propios else None)
            t0_esc = cuadros / es.FPS
            html = html_escena(estilo, t, {"svg": svg}, [{**a, "t": a["en"]} for a in anims], [], subs, d, None, 0.0,
                               fondo=fondo_cc, t0=t0_esc)
            fv = cc.plan_video(f_clip, m, desde, hasta, congela, foco, foco_y)
            # reacciones de la mascota: en segundos del vídeo ajeno o por palabra; boca cerrada (habla el otro)
            cd = dict(e.get("codi") or {})
            cd.setdefault("expr", "mira")
            momentos = list(cd.get("momentos") or [])
            for r in c.get("reacciones") or []:
                tr = cc._tiempo(r["en"], v["palabras"], desde, L, f"escena {k + 1}")
                momentos.append({**{x: y for x, y in r.items() if x not in ("en", "gesto")}, "en": tr,
                                 "expr": r.get("gesto") or r.get("expr")})
            cd["momentos"] = momentos
            e = {**e, "codi": cd}
            escs[k] = e
            if reanuda:
                efectos.append(("play_clip", acum, 0.0))
            if congela > 0:
                efectos.append(("pausa_clip", acum + L, 0.0))
            tramos_clip.append((acum, acum + L))
            clips_usados.append(str(f_clip["_video"]))
            quieto = None
            if congela > 0 or not ultima:   # el último fotograma, para la miniatura «congelada» del comentario
                st = f_clip["_video"].stat()
                clave = hashlib.sha1(f"{f_clip['_video']}|{st.st_mtime_ns}|{hasta}|{m}|{foco}|{foco_y}".encode()).hexdigest()[:10]
                quieto = cc.fotograma(f_clip["_video"], hasta - 0.04, m, foco, foco_y, out_dir / "_clip" / f"quieto_{clave}.jpg")
                ultimo_quieto = quieto
            medio = cc.fotograma(f_clip["_video"], desde + min(L / 2, 1.0), m, foco, foco_y,
                                 out_dir / "_clip" / f"medio_{hashlib.sha1(f'{desde}|{m}|{foco}|{foco_y}'.encode()).hexdigest()[:10]}.jpg")
            escenas.append({"html": html, "dur": d, "transicion": e.get("transicion", "fundido" if k else "corte"),
                            "fondo_video": fv,
                            "previa": {"t0": t0_esc, "voz": f"[clip {desde:g}-{hasta:g} s] {v['texto']}",
                                       "momentos": sorted({mm["en"] for mm in momentos} | {L + 0.3} | {0.6}),
                                       "palabras": [(w["start"], w["text"]) for w in v["palabras"]],
                                       "fondo_quieto": {"foto": str(medio), "marco": m}}})
            inicios.append(acum)
            comienzos.append(acum)
            acum += d
            cuadros += int(round(d * es.FPS))
            continue
        if e.get("clip_quieto") and ultimo_quieto is not None:   # el fotograma congelado, pequeño, en una esquina
            e = {**e, "svg": cc.con_quieto(e["svg"], ultimo_quieto, e["clip_quieto"], f_clip)}
        # en bucle no hay pausa final: enlaza con el principio. `video.cierre` (opcional) acorta el hueco entre escenas,
        # que con 0,35 suma ~0,6 s con la cola de la voz y la entrada de la siguiente (medido en un vídeo de 40 s con 8
        # escenas: 10 pausas, el 15 % del vídeo)
        cierre = 1.6 if ultima and not bucle else float((spec.get("video") or {}).get("cierre", 0.35))
        d = round(v["dur"] + off + cierre + float(e.get("pausa", 0.0)), 3)  # `pausa`: deja leer el dato
        anims = []
        t0_esc = cuadros / es.FPS          # inicio exacto de la escena en el vídeo (fotogramas enteros, como render)
        for a in e.get("anim", []):
            ti = _tiempo(a.get("en", 0.0), v["palabras"], off) + float(a.get("retraso", 0.0))
            extra = {"t_fin": round(_tiempo(a["hasta"], v["palabras"], off), 3)} if a.get("hasta") is not None else {}
            if a.get("frena") is not None and extra:
                extra["t_frena"] = round(_tiempo(a["frena"], v["palabras"], off), 3)
                if a.get("para") is not None:   # ¿llega a pararse en `para` px sin ir hacia atrás ni pegar un acelerón?
                    vm = (float(a.get("vx", 0)) ** 2 + float(a.get("vy", 0)) ** 2) ** 0.5 or 1.0
                    tf = min(extra["t_frena"], extra["t_fin"])
                    sf = max(0.0, tf + t0_esc if a.get("continua") else tf - ti)
                    queda, tb = abs(float(a["para"])) / vm - sf, max(0.05, extra["t_fin"] - tf)
                    # frenada «de Hermite» desde la velocidad de crucero: con menos de tb/3 por recorrer acabaría
                    # yendo hacia atrás y con más de tb aceleraría antes de frenar (parejo: tb/2)
                    if not tb / 3 <= queda <= tb:
                        print(f"AVISO explica: escena {k + 1}, '{a['id']}' no puede pararse en {a['para']} px "
                              f"(al frenar ya lleva {sf * vm:.0f} px; para frenar parejo, para ≈ {(sf + tb / 2) * vm:.0f})")
            dur = float(a.get("dur", DUR_POR_EFECTO.get(a.get("efecto"), 0.6)))
            if a.get("efecto") in ("escribe", "despliega", "crece") and extra.get("t_fin") is not None:
                dur = max(0.2, extra["t_fin"] - ti)   # con `hasta: palabra`, dura justo lo que tarda en decirse
            anims.append({**a, "t": round(ti, 3), "dur": dur, **extra})
        _cascada(e.get("anim", []), anims)
        cam = [{"t": round(_tiempo(c.get("en", 0.0), v["palabras"], off), 3), "x": c.get("x", 540), "y": c.get("y", 1060),
                "zoom": c.get("zoom", 1.0)} for c in e.get("camara", [])]
        # guion de golpes (26-nov-2026): qué se dice y qué entra en cada segundo de la escena; `estudio.py montar` lo
        # cruza con lo que se mueve de verdad en el vídeo y deja la hoja revision/golpes.md
        golpes.append({"escena": k + 1, "t0": round(acum, 3), "dur": d,
                       "palabras": [[round(w["start"] + off, 2), w["text"]] for w in v["palabras"]],
                       "anims": [[a["t"], a.get("id"), a["efecto"]] for a in anims]})
        (out_dir / "_golpes.json").write_text(json.dumps(golpes, ensure_ascii=False), encoding="utf-8")
        if k > 0 and e.get("sonido", "whoosh"):           # entrada de escena
            efectos.append((e.get("sonido", "whoosh"), acum - 0.05, 0.0))
        for a in anims:                                     # cada animación con su sonido
            son = a.get("sonido", SONIDO_POR_EFECTO.get(a["efecto"]))
            if son and "sonido" not in a and k > 0 and a["t"] < 0.2 and e.get("sonido", "whoosh"):
                son = None   # lo que entra con la escena ya suena con el whoosh del corte: no se dobla
            if son:
                if "sonido" not in a and son in VARIANTES_SONIDO:   # el de por defecto, rotando sus variantes
                    son = VARIANTES_SONIDO[son][n_sonido % len(VARIANTES_SONIDO[son])]
                    n_sonido += 1
                efectos.append((son, acum + a["t"], float(a.get("sonido_db", -2.0 if a.get("_cascada") else 0.0))))
        fondo = e["fondo"] if "fondo" in e else spec.get("fondo")  # por escena: otro fondo, o `fondo: false`
        if est:   # en el estudio el fondo de la escena va en su panel (y el de la pieza no se hereda)
            fondo = e.get("fondo")
        # vídeo real de fondo (27-oct-2026): los cortes con `en: palabra` se resuelven con la voz de la escena
        fv = (fondo_video.plan(fondo, Path(spec_path).parent, d, lambda en, v=v: _tiempo(en, v["palabras"], off))
              if fondo_video.es_video(fondo) else None)
        if fv:
            clips_usados += [s["ruta"] for s in fv["segmentos"]]
        # centro y ancho libre del pie, en el lado contrario a la mascota (y más aún con el libro abierto), sin llegar
        # a la franja de los botones de la app (x > ~930)
        if not pres or xs[k] == 540:
            cx_pie, hueco = 540, 860
        elif xs[k] > 540:
            cx_pie, hueco = (275, 430) if abiertos[k] else (365, 600)
        else:
            cx_pie, hueco = (715, 410) if abiertos[k] else (625, 580)
        if est:   # estudio: el contenido en su panel; subtítulos y `delante`, en la capa de encima del presentador
            base_e = Path(spec_path).parent
            subs_e = es.subs_de(v["trozos"], off, original=True)
            if previa:   # la previa no tiene gráfica: el presentador, de maqueta, en la misma página
                from engine.production.mascotas.avatar_video import _dir_cache
                pres_maq = est_mod.previa_presentador(spec, est, e, _dir_cache(out_dir / "_video.mp4"))
            else:
                pres_maq = ""
            pe = est_mod.escena(est, e, base_e, previa_pres=pres_maq, previa=bool(previa), dur=d,
                                tiempo=lambda en, v=v: _tiempo(en, v["palabras"], off))
            if spec.get("sonidos", True) is not False:   # captura con recorrido: el rotulador al subrayar
                efectos += [(son, acum + ts, db) for son, ts, db in pe["sonidos"]]
            mom_est = pe["momentos"]
            if fv:
                fv = est_mod.panel_video(fv, pe["contenido"] or (0, 0, 1080, 1920))
            if e.get("transicion", "corte") != "corte":
                print(f"AVISO estudio: escena {k + 1} con `transicion: {e['transicion']}`: en el estudio todo va a corte "
                      "(el presentador y los subtítulos no se funden)")
            # escena completa en el plano `presentador`: llena la pantalla y taparía el dibujo (el rótulo), así que el
            # dibujo y sus animaciones pasan a la capa de encima del presentador (23-nov-2026); en la previa, como siempre
            dib = None
            if not previa and (pe["svg"] or "").strip() and est_mod.dibujo_arriba(spec, e):
                variables = ";".join(f"--{kk}:{vv}" for kk, vv in {"fuerte": estilo["fuerte"], "texto": estilo["texto"],
                                                                 **(estilo.get("vars") or {})}.items())
                dib = {"html": '<svg class="ilu" viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg">'
                               f'<g id="lienzo">{pe["svg"]}</g></svg>',
                       "css": f":root{{{variables}}}svg.ilu{{position:absolute;left:0;top:0;width:1080px;height:1920px}}"
                              "svg.ilu text{font-family:'Inter';font-weight:800}",
                       "js": f"const ANIM = {json.dumps(anims)}; const CAM = {json.dumps(cam)}; const T0 = {t0_esc:.4f};"
                             + "\n" + JS_ANIM}
            html = html_escena(estilo, t, {**e, "svg": "" if dib else pe["svg"]}, [] if dib else anims, [] if dib else cam,
                               subs_e if previa else [], d,
                               rotulo_cta(spec) if ultima else None, v["dur"] + off - 0.2, pie="",
                               fondo=pe["fondo"], t0=t0_esc)
            capas_est.append({"html": est_mod.capa_superior(est, t, e, base_e, subs_e, dibujo=dib), "dur": d,
                              "_etq": (e, base_e, subs_e, acum), "_dib": dib})   # por si le toca la etiqueta del final
            e = {**e, "transicion": "corte"}
        else:
            mom_est = []
            html = html_escena(estilo, t, e, anims, cam, es.subs_de(v["trozos"], off, original=True), d,
                               rotulo_cta(spec) if ultima else None, v["dur"] + off - 0.2, pie=_pie(spec, e, cx_pie, hueco),
                               fondo=_fondo(Path(spec_path).parent, fondo), t0=t0_esc,
                               contorno=spec.get("subtitulos") == "contorno")
        escenas.append({"html": html, "dur": d, "transicion": e.get("transicion", "fundido" if k else "corte"),
                        **({"fondo_video": fv} if fv else {}),
                        # para la vista previa (el render no lo mira): cuándo pasa algo y qué se dice en cada momento
                        "previa": {"t0": t0_esc, "voz": v["texto"],
                                   "momentos": sorted({a["t"] + min(a["dur"], 0.6) for a in anims} | {c["t"] for c in cam}
                                                      | set(mom_est)),
                                   "palabras": [(w["start"] + off, w["text"]) for w in v["palabras"]]}})
        inicios.append(acum + off)
        comienzos.append(acum)
        acum += d
        cuadros += int(round(d * es.FPS))
    # tramos del presentador: el de cada escena empieza con la escena y su voz `off` después
    # (en las del clip comentado la voz es la del otro: sin palabras ni audio para la boca, que se queda cerrada; las
    # reacciones ya van en segundos de la escena)
    fines = comienzos[1:] + [acum]                  # dónde acaba la escena de cada frase
    trans = [x["transicion"] for x in escenas]
    lineas = [{"t0": c0, "t1": c1, "corte_in": trans[k] == "corte",
               "corte_out": k + 1 >= len(trans) or trans[k + 1] == "corte",
               "tv": c0 if v.get("_clip") is not None else c0 + off, "dur": v["dur"],
               "palabras": [] if v.get("_clip") is not None else v["palabras"], "codi": e.get("codi"),
               "clip": None if v.get("_clip") is not None else v["clip"],
               # presentador.avatar: esta frase la dice en pantalla (`avatar: true` o `avatar: {alto, pos, y}`)
               **({"avatar": e["avatar"]} if e.get("avatar") else {})}
              for k, (e, v, c0, c1) in enumerate(zip(escs, vz, comienzos, fines))] if pres else None
    if est and lineas:   # estudio: el plano de cada frase (dónde va el presentador)
        for ln, e in zip(lineas, escs):
            ln["plano"] = est_mod.plano(e)
        # PLANOS DE REACCIÓN (25-nov-2026, el autor: «ok a todo»): en una escena de clip ajeno con `reaccion: asiente` (o
        # escucha, mira_pantalla, sorpresa, sonrie) y plano `ventana`/`partida`, él sale escuchando mientras suena el clip:
        # el avatar se genera con un audio en SILENCIO de lo que dura la escena y el gesto en el texto. El silencio de una
        # duración dada es siempre el mismo archivo, así que la reacción se reutiliza entre piezas (caché por audio).
        for ln, e, (k, v) in zip(lineas, escs, enumerate(vz)):
            if e.get("reaccion") and v.get("_clip") is not None and ln.get("plano") != "pantalla":
                dur = round(max(1.0, float(ln["t1"]) - float(ln["t0"])), 1)
                sil = out_dir / "_reaccion" / f"silencio_{dur:.1f}.wav"
                if not sil.exists():
                    import subprocess
                    from engine.production.assembler import ffmpeg_bin
                    sil.parent.mkdir(parents=True, exist_ok=True)
                    subprocess.run([ffmpeg_bin(), "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono",
                                    "-t", f"{dur:.1f}", "-c:a", "pcm_s16le", "-fflags", "+bitexact", "-flags:a", "+bitexact",
                                    "-map_metadata", "-1", str(sil)], check=True, capture_output=True, stdin=subprocess.DEVNULL)
                ln.update({"clip": str(sil), "palabras": [], "tv": float(ln["t0"]), "dur": dur,
                           "avatar": {**(e["avatar"] if isinstance(e.get("avatar"), dict) else {}),
                                      "gesto": str(e["reaccion"]), "camara_virtual": False}})
    # estudio: la etiqueta de la llamada (`cta: {forma: etiqueta}`), los últimos segundos y sin voz (19-nov-2026); si
    # la última escena es más corta que eso, entra en la anterior y sigue puesta
    etq = est_mod.etiqueta_de(spec) if est else None
    if etq and not previa:
        t_etq = max(0.0, acum - etq["antes"])
        # la tarjeta de «Comenta X» (22-nov-2026) entra CON la última escena, que es la que lo dice en off, y no a medias
        # de la anterior (cambia de sitio según el plano y saltaría), si esa escena dura lo bastante para leerla
        if etq.get("estilo") == "tarjeta" and capas_est and acum - capas_est[-1]["_etq"][3] >= 2.0:
            t_etq = capas_est[-1]["_etq"][3] + 0.12
        for c in capas_est:
            e0, base0, subs0, c0 = c["_etq"]
            if c0 + c["dur"] > t_etq + 0.05:
                c["html"] = est_mod.capa_superior(est, t, e0, base0, subs0, etiqueta={**etq, "t0": round(t_etq - c0, 3)},
                                                  dibujo=c.get("_dib"))
        if etq.get("sonido") and spec.get("sonidos", True) is not False:
            efectos.append((str(etq["sonido"]), t_etq, -8.0))
    if hay_clip:   # proporción, fragmentos largos, fuente (COMENTADO_SKILL.md); avisan, no paran
        for x in cc.avisos(spec, Path(spec_path).parent, acum):
            print(f"AVISO {x}")
    if previa:
        return previa(escenas, lineas, spec, out_dir)
    video = out_dir / "_video.mp4"
    frame0 = es.render(escenas, video, acento=estilo["acento"], loop=bucle, barra=False, log=log)
    portada = out_dir / f"{vid}_portada.png"
    frame0.save(portada)
    cfg_cc = spec.get("comentado") or {}   # `rampa_musica`: s que tarda la música en irse y volver (f47: 0,6)
    baja = cc.musica_baja(tramos_clip, float(cfg_cc.get("musica_clip", 0.0)),
                          float(cfg_cc.get("rampa_musica", 0.25))) if tramos_clip else None
    spec_montar = spec
    if est:   # estudio: presentador recortado a su panel y capa de subtítulos encima, antes del audio
        efectos += est_mod.componer(spec, est, video, lineas, acum, capas_est, out_dir, log=log)
        from engine.production.assembler import ffmpeg_bin
        import subprocess
        subprocess.run([ffmpeg_bin(), "-y", "-v", "error", "-i", str(video), "-frames:v", "1", str(portada)],
                       capture_output=True, timeout=60, stdin=subprocess.DEVNULL)   # la portada, ya compuesta
        spec_montar = {k: v for k, v in spec.items() if k != "presentador"}   # el presentador ya está puesto
    # MASCOTA 3D (26-nov-2026, engine/production/mascotas/m3d): el vídeo SIN la mascota 2D se guarda antes de que
    # `montar` la pinte; luego se encola la toma 3D en Colab y el FINAL sigue siendo el 2D hasta que vuelva
    cfg3d, sin_mascota = None, None
    if pres and not est:
        try:
            from engine.production.mascotas import m3d
            cfg3d = m3d.activo(spec, brand)
            if cfg3d:
                sin_mascota = out_dir / "_3d" / "_video_sin_mascota.mp4"
                sin_mascota.parent.mkdir(parents=True, exist_ok=True)
                import shutil as _sh
                _sh.copy2(video, sin_mascota)
        except ImportError:   # copias del motor sin la mascota 3D (los kits): sale como siempre, sin avisar
            cfg3d = None
        except Exception as ex:  # noqa: BLE001 (el 3D nunca para la pieza: sale en 2D)
            print(f"AVISO mascota 3D: no se prepara ({str(ex)[:200]}); sale en 2D")
            cfg3d = None
    final, _, musica = es.montar(video, [(x["clip"], s) for x, s in zip(vz, inicios)], spec_montar, acum, out_dir,
                                 loop=bucle, **({"musica_baja": baja} if baja else {}),
                                 efectos=efectos, lineas_presentador=None if est else lineas, log=log)
    video.unlink(missing_ok=True)
    if cfg3d and sin_mascota and sin_mascota.exists():
        try:
            import subprocess as _sp
            from engine.production.assembler import ffmpeg_bin
            from engine.production.mascotas import m3d
            sin_final = out_dir / f"{vid}_SIN_MASCOTA.mp4"     # el vídeo sin mascota con el audio de la pieza
            _sp.run([ffmpeg_bin(), "-v", "error", "-y", "-i", str(sin_mascota), "-i", str(out_dir / "_audio.m4a"),
                     "-map", "0:v", "-map", "1:a", "-c", "copy", "-shortest", str(sin_final)],
                    check=True, capture_output=True, stdin=_sp.DEVNULL)
            sin_mascota.unlink(missing_ok=True)
            m3d.encolar(spec, brand, out_dir, lineas or [], xs, sin_final, out_dir / "_audio_voz.m4a", acum, cfg3d, log=log)
        except Exception as ex:  # noqa: BLE001
            print(f"AVISO mascota 3D: no se ha encolado ({str(ex)[:300]}); sale en 2D")
    # crédito de los clips de vídeo (autor y banco, de fotos/_clips.json); sin clips, nada (como antes)
    es.publicacion(spec, out_dir, spec.get("caption_texto", spec.get("titulo", vid)), musica, portada=portada,
                   creditos_fotos="\n".join(x for x in (
                       fondo_video.creditos([c for c in clips_usados if not hay_clip or c != str(f_clip["_video"])]),
                       cc.credito_post(f_clip) if hay_clip else "") if x))   # clip comentado: el original y su enlace
    # una miniatura por escena, con su número en `escenas:` (el editor del panel las enseña; 6-nov-2026)
    from engine.production.previa import miniaturas
    miniaturas(final, [(n, c0 + e["dur"] / 2) for n, c0, e in zip(numeros, comienzos, escenas)], out_dir / "miniaturas")
    from engine.production.mascotas import comun
    if comun.ANCLAS_PERDIDAS:
        print(f"AVISO edición: sin su palabra, salen al empezar la frase: {', '.join(sorted(set(comun.ANCLAS_PERDIDAS)))}")
    if log:
        log.info("explica_ok", extra={"id": vid, "duracion_s": round(acum, 1)})
    return final
