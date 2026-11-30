"""Bloques SVG para las ilustraciones del formato `explica` (lienzo 1080x1920; formats/explica.py los anima por id).

La biblioteca ayuda pero NUNCA condiciona: si un bloque encaja se usa; si el vídeo pide otra cosa se dibuja a medida en
la pieza y, si sale bien y es reutilizable, se añade aquí.

Antes de dibujar, mirar el catálogo: brands/_shared/bloques/catalogo.png y propios_<tema>.png (la biblioteca propia,
abajo); los regenera scripts/catalogo_bloques.py (--propios).
Sacado de los _generar.py de k02, x04-x16, m01-m06, f04-f07, d02 y e01 (copiado y generalizado; esos no se tocan).
Reglas del autor que ya cumplen: sin cajas ni fondos detrás del texto (tarjetas y papeles son objetos dibujados), nada
«muy IA», sin personas reconocibles (pictogramas sin rasgos), banderas dibujadas (los emojis de bandera no salen en
Chromium/Windows). Colores = variables del estilo (ACENTO FUERTE TENUE ROJO OK PAPEL TINTA LINEA PANEL CARCASA), con
respaldo para los estilos sin `vars` (noche, pizarra, pop): la misma pieza vale en legal, papel, madrid, noche…
Uso: cada escena empieza por DEFS (sombras, punta de flecha, degradados). Todo devuelve un str SVG en px del lienzo;
`ident`/`pref` = ids para animar desde el spec. Los ids animados van en un <g> SIN transform (el motor pisa el transform
del elemento animado); `cuenta` necesita el id en el propio <text> (los bloques ya lo ponen así).
Zonas: subtítulos arriba (y < ~480), dibujo entre ~480 y ~1540, pie (fuente/logo) desde y≈1560.

ÍNDICE  (x, y en px del lienzo; s = escala; ident = id para animar)
Texto y utilidades
  ancho(txt, tam, peso=800, esp=0)                     px que mide un texto en Inter (sin las etiquetas <tspan>)
  ajusta(txt | [líneas], tam, maximo, peso=800, esp=-1) el tamaño más grande ≤ tam con el que cabe en `maximo` px
  t(x, y, tam, txt, color=FUERTE, peso=800, esp=-1, ancla="start", ident=None, extra="")  <text>; txt va tal cual
  tono(txt, color=ACENTO)                              <tspan> de otro color dentro de t() (la palabra clave)
  esc(txt)                                             escapa & < > de un texto libre antes de meterlo en t()
  g(ident, cuerpo, attrs="")                           <g> con id (para animar)
  miles(n, dec=0) · eur(n, dec=0)                      «1.234,5» · «1.234 €» (negativos con «−»)
  antetitulo(x, y, txt, tam=34, color=TENUE, ancla="start", ident, maximo=None, extra="")  MAYÚSCULAS espaciadas
  subrayado(x, y, w, ident, color=ACENTO, grosor=10)   barra bajo una palabra (efecto `subraya`); w con ancho()
  control(nombre, txt, tam, peso, esp, x0, x1)         apunta en AVISOS si el texto no cabe entre x0 y x1
  guardar(carpeta, escenas, limpiar=False)             escribe {nombre: svg} como .svg y saca los AVISOS
  SOMBRA_FOTO                                          style para texto blanco sobre foto (extra=SOMBRA_FOTO)
Iconos y piezas sueltas
  check(cx, cy, r=46, ident, fondo=OK) · cruz(cx, cy, r=46, ident)   círculo con ✓ / círculo rojo con ✗
  equis(cx, cy, r=70, ident, grosor=16)                aspa roja grande (tacha un dibujo)
  tachon(x1, y1, x2, y2, ident, color=ROJO, grosor=14, mano=True)    tacha una línea (a mano = curva suave)
  candado(cx, cy, s=1, ident, abierto=False)           candado con el cuerpo en ACENTO
  renglones(x, y, w, n, paso=36, alto=14, color=LINEA) «texto» de relleno en un papel
  documento(x, y, w, h, contenido="", ident, giro=0, banda=ACENTO, rotulo="")  papel con banda arriba (banda=None: sin)
  calendario(x, y, num, etiqueta, s=1, ident, id_num, tam=160)      hoja de calendario de 290x330 (num: cuenta)
  sello(cx, cy, txt, color=ROJO, tam=72, ident, giro=-6, sub=None, redondo=False)  sello de goma, sin relleno
  estrella(cx, cy, r, color=ACENTO)                    estrella de 5 puntas
  moneda(cx, cy, r=50, txt="€", arriba="", ident, color=ACENTO, tinta="#fff")  moneda (el texto se ajusta)
  movil(x, y, contenido="", s=1, ident)                móvil de 390x770; contenido en coords del móvil (pantalla 22-368)
  flecha(x1, y1, x2, y2, curva=.25, ident, color=ACENTO, grosor=12, discontinua=False)  curva con punta (#punta)
  bandera(cc, x, y, w, ident, sombra=True)             bandera 3:2 dibujada (alto = w·2/3); cc en BANDERAS
  persona(cx, cy, s=1, color=FUERTE, brazo="abajo"|"arriba"|"ambos", gorra=False, extra="", espejo=False, ident)
                                                       pictograma tipo señal (~300 px de alto, centro del tronco)
  tarjeta(x, y, w, h, borde=ACENTO, ident, contenido="", rx=30, grosor=4)  tarjeta dibujada (relleno translúcido)
  ficha(cx, cy, nombre, cc=None, icono="", w=250, h=184, borde=TENUE, ident, tam=40)  tarjeta con bandera y nombre
Bloques de datos
  barras(filas, x0=80, x1=1000, y0=480, paso=126, maximo=None, pref="")   filas [(cc|None, etiqueta, valor, «texto»)]
      ids {pref}r{k} etiqueta, {pref}b{k} barra (subraya), {pref}v{k} valor (cuenta); valor 0: texto en ROJO, sin barra
  linea_tiempo(hitos, x=118, y0=482, paso=108, x_texto=None, destaca=(-1,), pref="")   vertical, hitos [(fecha, texto)]
      ids {pref}n{k} hito, {pref}s{k} tramo que llega al hito k; los de `destaca` en ROJO con aro (p. ej. «HOY»)
  hemiciclo(total=350, si=339, cx=540, cy=1000, r0=150, r1=430, filas=10, grupos=5, color=ACENTO, pref="h")
      escaños; los `si` se encienden de dentro a fuera por grupos ({pref}0…); los que no, al azar: nada de izq./dcha.
  balanza(cx=540, y=640, media=300, caida=240, alto=510, inclina=0, ident)  dos platillos de 280 px de ancho
  platillos(cx, y, media, caida, inclina) → ((xi, yi), (xd, yd))   centro de cada platillo (para ponerles cosas)
  factura(x, y, w, lineas, titulo="FACTURA", total=None, ident="factura", giro=0, tique=False, paso=96)
      lineas [(concepto, importe[, detalle])], «−…» en ROJO; total (concepto, importe); ids {ident}_l{k}, {ident}_total
      alto = 92 + paso·n (+160 con total, +20 si tique)
  tarjetas_ab(a, b, y=620, w=460, h=660, hueco=40, pref="ab")   dos tarjetas enfrentadas (gancho de k02)
      a/b = dict(nombre, valor, arriba, abajo, cc|icono, color, borde); ids {pref}_a/_b, {pref}_va/_vb (cuenta, late)
  medidor(k, n=5, x=80, y=905, etiqueta="", r=14, paso=50, linea=FUERTE, ident="med_k", sombra=False)  n círculos;
      los k-1 primeros llenos y el k-ésimo con `ident` (anima al llegar); sobre foto: linea="#fff", sombra=True
  opciones(a, b, pregunta="¿Qué prefieres?", y=620, w=460, h=660, comenta="COMENTA", pref="op")  cierre «Comenta X o Y»
      a/b = dict(palabra, sub, nombre, cc|icono); ids {pref}_pregunta, _a/_b, _sa/_sb (subraya), _comenta, _flecha
  foto_sangre(href, ident=None, arriba=560, abajo=820, op_arriba=.62, op_abajo=.9)   foto 9:16 a sangre con degradados
      negros arriba (subtítulos) y abajo (texto); href relativo a salida/_escenas/ o URI de escenas.preparar_foto()
Biblioteca PROPIA (engine/production/bloques_propios/, 26-oct-2026): 97 dibujos sacados de las mejores piezas (k08m,
f09, k07ab-a, m08, m09…) y generalizados, re-exportados aquí: bloques.autovia, carril, coche_cenital, ambulancia_cenital,
pasarela, velocimetro, campo, arbol_cenital, casa_noche, ladron, ladron_corre, currante, tubo, cuadricula, billete,
carta_baja, multa, museo_prado, acueducto, ruta_mapa, reloj, semana… (cada uno, documentado en su función).
  Catálogo por tema: brands/_shared/bloques/propios_<tema>.png · lista con etiquetas: docs/ARTE.md (Biblioteca propia)
  Buscar: scripts\\python-gpu.cmd scripts\\arte.py buscar "ambulancia" "ladrón con saco" --set propio
Arte (docs/ARTE.md): solo el set `propio` (la biblioteca descargada de emoji e iconos está apagada)
  arte("propio:<nombre>", cx, cy, alto=300, ancho=None, ident, espejo, abajo, margen)
      el EJEMPLO del catálogo de ese bloque, escalado y centrado en (cx, cy) (abajo=True: cy es el suelo), con los
      colores del estilo; sus ids de dentro pasan a «<ident>_<id>». Para dibujarlo a medida: llama a la función.
      guardar() apunta los usados en la pieza (arte_usado.json)
  arte_medidas(id, alto=None, ancho=None) → (ancho, alto) en px con los que saldría
"""
from __future__ import annotations

import itertools
import math
import random
import re
import sys
from html import escape, unescape
from pathlib import Path

from PIL import ImageFont

FUENTE = Path(__file__).resolve().parents[2] / "brands" / "_shared" / "fonts" / "Inter-Variable.ttf"

# colores del estilo (formats/explica.py, ESTILOS); el respaldo es para los estilos que no definen `vars`
# tenue y rojo con respaldo: los estilos sin `vars` (noche, pizarra, pop) no las definen y salían sin color (30-nov-2026)
ACENTO, FUERTE, TENUE, ROJO = "var(--acento)", "var(--fuerte)", "var(--tenue, #9aa3b2)", "var(--rojo, #e2574c)"
OK = "var(--ok, #2e9e6b)"
PAPEL, TINTA = "var(--papel, #f7f5f0)", "var(--tinta-papel, #1b1b22)"
LINEA, PANEL, CARCASA = "var(--linea, #bdbdc8)", "var(--panel, #e6e9f0)", "var(--carcasa, #101216)"
SOMBRA_FOTO = "filter:drop-shadow(0 4px 18px rgba(0,0,0,.8)) drop-shadow(0 2px 4px rgba(0,0,0,.65))"
AVISOS: list[str] = []
ARTE_USADO: list[str] = []   # ids de arte() en esta ejecución: guardar() los apunta en la pieza

# la tarjeta es FUERTE translúcido: más clara que el fondo en los estilos oscuros y más oscura en papel, y el texto
# FUERTE de dentro se lee en todos
DEFS = """<defs>
<filter id="sombra" x="-30%" y="-30%" width="160%" height="160%"><feDropShadow dx="0" dy="22" stdDeviation="26" flood-color="#000" flood-opacity=".32"/></filter>
<filter id="sombra2" x="-30%" y="-30%" width="160%" height="160%"><feDropShadow dx="0" dy="10" stdDeviation="12" flood-color="#000" flood-opacity=".25"/></filter>
<linearGradient id="pantalla" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="var(--pant1, #f6f6f8)"/><stop offset="1" stop-color="var(--pant2, #e2e2e8)"/></linearGradient>
<linearGradient id="tarjeta" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="var(--fuerte)" stop-opacity=".14"/><stop offset="1" stop-color="var(--fuerte)" stop-opacity=".05"/></linearGradient>
<marker id="punta" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="4.2" markerHeight="4.2" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" fill="var(--acento)"/></marker>
</defs>"""

_ids = itertools.count()   # ids internos únicos (recortes de bandera, degradados de foto)


# ---------- texto ----------
_FUENTES: dict = {}


def _fuente(tam, peso):
    clave = (int(tam), int(peso))
    if clave not in _FUENTES:
        f = ImageFont.truetype(str(FUENTE), int(tam))
        try:   # Inter variable: eje de peso al que toque y tamaño óptico de titular (32)
            f.set_variation_by_axes([peso if "eight" in str(a.get("name", "")) else
                                     min(max(32, a.get("minimum", 0)), a.get("maximum", 32)) for a in f.get_variation_axes()])
        except Exception:  # noqa: BLE001
            pass
        _FUENTES[clave] = f
    return _FUENTES[clave]


def ancho(txt, tam, peso=800, esp=0.0) -> float:
    limpio = unescape(re.sub(r"<[^>]+>", "", str(txt)))
    return _fuente(tam, peso).getlength(limpio) + esp * max(0, len(limpio) - 1)


def ajusta(txt, tam, maximo, peso=800, esp=-1.0, minimo=24) -> int:
    """El tamaño más grande (≤ tam) con el que `txt` (o todas las líneas de la lista) cabe en `maximo` px (3 % de margen)."""
    lineas = [txt] if isinstance(txt, str) else list(txt)
    while tam > minimo and max(ancho(l, tam, peso, esp) for l in lineas) * 1.03 > maximo:
        tam -= 2
    return tam


def esc(txt) -> str:
    return escape(str(txt), quote=False)


def t(x, y, tam, txt, color=FUERTE, peso=800, esp=-1.0, ancla="start", ident=None, extra="", contorno=None) -> str:
    """Texto. `contorno=(color, ancho)`: borde por fuera de las letras, en una capa debajo del relleno. No lo hagas con
    stroke/paint-order en `extra` (va dentro de style=""): el borde queda encima y la fuente variable enseña sus
    contornos solapados por dentro de la R o la A (a06, 26-oct-2026: «el título de GRATIS se ve mal las letras»)."""
    i = f' id="{ident}"' if ident else ""
    if contorno:
        c, ancho = contorno
        base = (f'x="{x:.0f}" y="{y:.0f}" font-size="{tam}" letter-spacing="{esp}" text-anchor="{ancla}" '
                f'style="font-weight:{peso}{";" + extra if extra else ""}"')
        return (f'<g{i}><text {base} fill="{c}" stroke="{c}" stroke-width="{ancho}" stroke-linejoin="round">{txt}</text>'
                f'<text {base} fill="{color}">{txt}</text></g>')
    return (f'<text{i} x="{x:.0f}" y="{y:.0f}" font-size="{tam}" fill="{color}" letter-spacing="{esp}" '
            f'text-anchor="{ancla}" style="font-weight:{peso}{";" + extra if extra else ""}">{txt}</text>')


def tono(txt, color=ACENTO) -> str:
    return f'<tspan fill="{color}">{txt}</tspan>'


def g(ident, cuerpo, attrs="") -> str:
    i = f' id="{ident}"' if ident else ""
    return f"<g{i}{' ' + attrs if attrs else ''}>{cuerpo}</g>"


def miles(n, dec=0) -> str:
    s = f"{abs(n):,.{dec}f}".replace(",", " ").replace(".", ",").replace(" ", ".")
    return ("−" if n < 0 else "") + s


def eur(n, dec=0) -> str:
    return f"{miles(n, dec)} €"


def antetitulo(x, y, txt, tam=34, color=TENUE, ancla="start", ident=None, maximo=None, extra="", esp=4) -> str:
    txt = str(txt).upper()
    if maximo:
        tam = ajusta(txt, tam, maximo, 800, esp)
    return t(x, y, tam, esc(txt), color, 800, esp, ancla, ident, extra)


def subrayado(x, y, w, ident=None, color=ACENTO, grosor=10) -> str:
    return g(ident, f'<rect x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" height="{grosor}" rx="{grosor / 2}" fill="{color}"/>')


def control(nombre, txt, tam, peso, esp, x0, x1) -> bool:
    """Apunta en AVISOS (se imprimen al guardar) si un texto se sale de [x0, x1]."""
    w = ancho(txt, tam, peso, esp)
    if w > x1 - x0:
        AVISOS.append(f"{nombre}: «{txt}» mide {w:.0f} px y caben {x1 - x0:.0f}")
        return False
    return True


def guardar(carpeta, escenas: dict, limpiar=False) -> None:
    """Escribe cada escena como <nombre>.svg. `limpiar` borra antes los .svg de la carpeta (ojo si hay SVG a mano)."""
    carpeta = Path(carpeta)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if limpiar:
        for viejo in carpeta.glob("*.svg"):
            viejo.unlink()
    for nombre, svg in escenas.items():
        (carpeta / f"{nombre}.svg").write_text(svg.strip() + "\n", encoding="utf-8")
    print("ok", list(escenas))
    for a in AVISOS:
        print("AVISO", a)
    if ARTE_USADO:   # registro de uso de la biblioteca de arte (para no repetir dibujos en la marca)
        try:
            from engine.production import arte as _arte
            dest = _arte.registrar_uso(carpeta, ARTE_USADO)
            if dest:
                print("arte usado →", dest)
        except Exception as e:  # noqa: BLE001
            print("AVISO registro de arte:", e)


# ---------- iconos y piezas sueltas ----------
def check(cx, cy, r=46, ident=None, fondo=OK, color="#fff") -> str:
    return g(ident, f'<g filter="url(#sombra2)"><circle cx="{cx}" cy="{cy}" r="{r}" fill="{fondo}"/>'
                    f'<path transform="translate({cx} {cy}) scale({r / 46:.3f})" d="M-20 0 l13 13 l27 -29" fill="none" '
                    f'stroke="{color}" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/></g>')


def cruz(cx, cy, r=46, ident=None, fondo=ROJO) -> str:
    d = r * 0.36
    return g(ident, f'<g filter="url(#sombra2)"><circle cx="{cx}" cy="{cy}" r="{r}" fill="{fondo}"/>'
                    f'<path d="M{cx - d:.1f} {cy - d:.1f} L{cx + d:.1f} {cy + d:.1f} M{cx + d:.1f} {cy - d:.1f} '
                    f'L{cx - d:.1f} {cy + d:.1f}" stroke="#fff" stroke-width="{r * 0.22:.1f}" stroke-linecap="round"/></g>')


def equis(cx, cy, r=70, ident=None, grosor=16, color=ROJO) -> str:
    return g(ident, f'<path d="M{cx - r} {cy - r} L{cx + r} {cy + r} M{cx + r} {cy - r} L{cx - r} {cy + r}" '
                    f'stroke="{color}" stroke-width="{grosor}" stroke-linecap="round"/>')


def tachon(x1, y1, x2, y2, ident=None, color=ROJO, grosor=14, mano=True) -> str:
    if not mano:
        d = f"M{x1} {y1} L{x2} {y2}"
    else:   # trazo a mano (k02): una S muy suave en vez de una línea de regla
        lx, ly = x2 - x1, y2 - y1
        L = math.hypot(lx, ly) or 1
        nx, ny = -ly / L, lx / L
        c1 = (x1 + lx * 0.27 - nx * 12, y1 + ly * 0.27 - ny * 12)
        m = (x1 + lx * 0.5 + nx * 3, y1 + ly * 0.5 + ny * 3)
        d = f"M{x1} {y1} Q {c1[0]:.0f} {c1[1]:.0f} {m[0]:.0f} {m[1]:.0f} T {x2} {y2}"
    return g(ident, f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{grosor}" stroke-linecap="round"/>')


def candado(cx, cy, s=1.0, ident=None, abierto=False) -> str:
    sube = 30 if abierto else 0
    return g(ident, f'<g filter="url(#sombra2)"><g transform="translate({cx} {cy}) scale({s})">'
                    f'<path d="M-34 {-6 - sube} v-38 a34 34 0 0 1 68 0 v{14 if abierto else 38}" fill="none" stroke="{TENUE}" '
                    'stroke-width="16" stroke-linecap="round"/>'
                    f'<rect x="-58" y="-10" width="116" height="96" rx="18" fill="{ACENTO}"/>'
                    f'<circle cx="0" cy="28" r="13" fill="{CARCASA}"/><rect x="-5" y="30" width="10" height="28" rx="4" fill="{CARCASA}"/>'
                    '</g></g>')


def renglones(x, y, w, n, paso=36, alto=14, color=LINEA) -> str:
    anchos = (1.0, 0.86, 0.94, 0.7, 0.9, 0.6)
    return "".join(f'<rect x="{x}" y="{y + k * paso}" width="{w * anchos[k % len(anchos)]:.0f}" height="{alto}" '
                   f'rx="{alto / 2}" fill="{color}" opacity="{0.9 if k % 2 == 0 else 0.65}"/>' for k in range(n))


def documento(x, y, w, h, contenido="", ident=None, giro=0, banda=ACENTO, rotulo="") -> str:
    """Papel (x11/x15). `banda`: color de la franja de arriba (58 px) o None; `rotulo`: texto blanco en la banda."""
    b = (f'<path d="M{x} {y + 24} a24 24 0 0 1 24 -24 h{w - 48} a24 24 0 0 1 24 24 v34 h-{w} z" fill="{banda}"/>'
         if banda else "")
    if rotulo:
        b += t(x + w / 2, y + 42, 30, esc(rotulo), "#fff", 800, 3, "middle")
    return g(ident, f'<g filter="url(#sombra)"><g transform="rotate({giro} {x + w / 2} {y + h / 2})">'
                    f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="24" fill="{PAPEL}"/>{b}{contenido}</g></g>')


def calendario(x, y, num, etiqueta, s=1.0, ident=None, id_num=None, tam=160) -> str:
    """Hoja de calendario (x04/x07/x16) de 290x330 a escala 1, esquina arriba a la izquierda en (x, y)."""
    return g(ident, f'<g filter="url(#sombra)"><g transform="translate({x} {y}) scale({s})">'
                    f'<rect width="290" height="330" rx="34" fill="{PAPEL}"/>'
                    f'<path d="M0 34 a34 34 0 0 1 34 -34 h222 a34 34 0 0 1 34 34 v62 h-290 z" fill="{ACENTO}"/>'
                    f'<circle cx="68" cy="0" r="14" fill="{CARCASA}"/><circle cx="222" cy="0" r="14" fill="{CARCASA}"/>'
                    + t(145, 262, ajusta(str(num), tam, 260, 800, -6), esc(num), TINTA, 800, -6, "middle", ident=id_num)
                    + t(145, 308, ajusta(etiqueta, 36, 260, 700, 0), esc(etiqueta), TINTA, 700, 0, "middle")
                    + '</g></g>')


def sello(cx, cy, txt, color=ROJO, tam=72, ident=None, giro=-6, sub=None, redondo=False) -> str:
    """Sello de goma dibujado (contorno doble, sin relleno detrás del texto): rectangular (k02) o redondo (x15)."""
    if redondo:
        r = max(ancho(txt, tam, 800, 2) / 2 + 34, tam * 1.2)
        forma = (f'<circle cx="{cx}" cy="{cy}" r="{r:.0f}" fill="none" stroke="{color}" stroke-width="10"/>'
                 f'<circle cx="{cx}" cy="{cy}" r="{r - 20:.0f}" fill="none" stroke="{color}" stroke-width="4"/>')
        texto = t(cx, cy + tam * 0.36 - (14 if sub else 0), tam, esc(txt), color, 800, 2, "middle")
        if sub:
            texto += t(cx, cy + tam * 0.36 + 26, ajusta(sub, 26, r * 1.4, 800, 2), esc(sub), color, 800, 2, "middle")
    else:
        w = ancho(txt, tam, 800, 4) + 90
        h = tam * 1.55 + (44 if sub else 0)   # aire entre las letras y el contorno interior
        forma = (f'<rect x="{cx - w / 2:.0f}" y="{cy - h / 2:.0f}" width="{w:.0f}" height="{h:.0f}" rx="20" fill="none" '
                 f'stroke="{color}" stroke-width="11"/><rect x="{cx - w / 2 + 16:.0f}" y="{cy - h / 2 + 16:.0f}" '
                 f'width="{w - 32:.0f}" height="{h - 32:.0f}" rx="10" fill="none" stroke="{color}" stroke-width="4"/>')
        texto = t(cx, cy + tam * 0.36 - (20 if sub else 0), tam, esc(txt), color, 800, 4, "middle")
        if sub:
            texto += t(cx, cy + h / 2 - 34, 34, esc(sub), color, 800, 3, "middle")
    return g(ident, f'<g transform="rotate({giro} {cx} {cy})">{forma}{texto}</g>')


def estrella(cx, cy, r, color=ACENTO) -> str:
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.382
        pts.append(f"{cx + rr * math.cos(a):.1f},{cy + rr * math.sin(a):.1f}")
    return f'<polygon points="{" ".join(pts)}" fill="{color}"/>'


def moneda(cx, cy, r=50, txt="€", arriba="", ident=None, color=ACENTO, tinta="#fff") -> str:
    """Moneda (x15/x16/f04): «€» o una cifra («600 €», se ajusta al hueco) y un rótulo pequeño encima («HASTA»)."""
    tam = ajusta(txt, round(r * (1.05 if len(txt) <= 2 else 0.6)), r * 1.5, 800, -2)
    arr = (t(0, -r * 0.36, round(r * 0.2), esc(arriba), tinta, 800, 4, "middle") if arriba else "")
    return g(ident, f'<g filter="url(#sombra2)"><g transform="translate({cx} {cy})"><circle r="{r}" fill="{color}"/>'
                    f'<circle r="{r * 0.82:.0f}" fill="none" stroke="#fff" stroke-opacity=".45" stroke-width="{max(3, r / 20):.0f}"/>'
                    f'{arr}{t(0, tam * 0.36 + (r * 0.12 if arriba else 0), tam, esc(txt), tinta, 800, -2, "middle")}</g></g>')


def movil(x, y, contenido="", s=1.0, ident=None) -> str:
    """Móvil de 390x770 (x04/x10); `contenido` en coordenadas del móvil (pantalla de 22 a 368 x de 22 a 748)."""
    return g(ident, f'<g filter="url(#sombra)"><g transform="translate({x} {y}) scale({s})">'
                    f'<rect width="390" height="770" rx="58" fill="{CARCASA}"/>'
                    '<rect x="22" y="22" width="346" height="726" rx="42" fill="url(#pantalla)"/>'
                    f'<rect x="150" y="42" width="90" height="20" rx="10" fill="{CARCASA}"/>{contenido}</g></g>')


def flecha(x1, y1, x2, y2, curva=0.25, ident=None, color=ACENTO, grosor=12, discontinua=False) -> str:
    """Flecha curva (la punta es el marcador #punta de DEFS, siempre en ACENTO). curva: fracción del largo; 0 = recta."""
    lx, ly = x2 - x1, y2 - y1
    L = math.hypot(lx, ly) or 1
    qx, qy = (x1 + x2) / 2 - ly / L * curva * L, (y1 + y2) / 2 + lx / L * curva * L
    raya = ' stroke-dasharray="26 20"' if discontinua else ""
    return g(ident, f'<path d="M{x1} {y1} Q{qx:.0f} {qy:.0f} {x2} {y2}" fill="none" stroke="{color}" stroke-width="{grosor}" '
                    f'stroke-linecap="round"{raya} marker-end="url(#punta)"/>')


# ---------- banderas (dibujadas: los emojis de bandera no salen en Chromium/Windows) ----------
BANDERAS = ("es", "it", "pt", "fr", "de", "eu", "gb", "us", "mx", "ar", "co", "pe", "cl")
_BL = "#f4f5f0"


def bandera(cc, x, y, w, ident=None, sombra=True) -> str:
    """Bandera plana 3:2 con esquinas redondeadas (simplificada: sin escudos)."""
    h = w * 2 / 3

    def r(x0, y0, ww, hh, c):
        return f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{ww:.1f}" height="{hh:.1f}" fill="{c}"/>'

    def vert(*cs):    # franjas verticales (1 px de solape para que no se vea la junta)
        n = len(cs)
        return "".join(r(x + i * w / n, y, w / n + (1 if i < n - 1 else 0), h, c) for i, c in enumerate(cs))

    def horiz(cs, pesos=None):
        pesos = pesos or [1] * len(cs)
        out, y0 = [], y
        for i, (c, p) in enumerate(zip(cs, pesos)):
            hh = h * p / sum(pesos)
            out.append(r(x, y0, w, hh + (1 if i < len(cs) - 1 else 0), c))
            y0 += hh
        return "".join(out)
    cx, cy = x + w / 2, y + h / 2
    if cc == "es":
        c = horiz(("#c60b1e", "#ffc400", "#c60b1e"), (1, 2, 1))
    elif cc == "it":
        c = vert("#009246", _BL, "#ce2b37")
    elif cc == "fr":
        c = vert("#0055a4", _BL, "#ef4135")
    elif cc == "pe":
        c = vert("#d91023", _BL, "#d91023")
    elif cc == "de":
        c = horiz(("#111111", "#dd0000", "#ffce00"))
    elif cc == "co":
        c = horiz(("#fcd116", "#003893", "#ce1126"), (2, 1, 1))
    elif cc == "ar":
        c = horiz(("#74acdf", _BL, "#74acdf")) + (f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{h * 0.1:.1f}" fill="#f6b40e" '
                                                  f'stroke="#85340a" stroke-width="{h * 0.015:.1f}"/>')
    elif cc == "mx":   # escudo simplificado: un aro verde (la rama) y el centro pardo
        c = vert("#006847", _BL, "#ce1126") + (
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{h * 0.13:.1f}" fill="none" stroke="#5c8a3a" stroke-width="{h * 0.035:.1f}"/>'
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{h * 0.08:.1f}" fill="#8a5a2b"/>')
    elif cc == "cl":
        c = (r(x, y, w, h / 2 + 1, _BL) + r(x, y + h / 2, w, h / 2, "#d52b1e") + r(x, y, h / 2, h / 2, "#0039a6")
             + estrella(x + h / 4, y + h / 4, h * 0.13, _BL))
    elif cc == "pt":
        ex, ey = x + 0.4 * w, y + h / 2
        c = (r(x, y, 0.4 * w, h, "#046a38") + r(x + 0.4 * w, y, 0.6 * w, h, "#da291c")
             + f'<circle cx="{ex:.1f}" cy="{ey:.1f}" r="{0.2 * h:.1f}" fill="none" stroke="#ffe000" stroke-width="{0.05 * h:.1f}"/>'
             + f'<path d="M{ex - 0.11 * h:.1f} {ey - 0.13 * h:.1f} h{0.22 * h:.1f} v{0.15 * h:.1f} a{0.11 * h:.1f} {0.11 * h:.1f} 0 0 1 '
               f'-{0.22 * h:.1f} 0 z" fill="{_BL}" stroke="#da291c" stroke-width="{0.03 * h:.1f}"/>')
    elif cc == "eu":
        c = r(x, y, w, h, "#003399") + "".join(
            estrella(cx + h / 3 * math.cos(2 * math.pi * k / 12), cy + h / 3 * math.sin(2 * math.pi * k / 12), h / 16, "#ffcc00")
            for k in range(12))
    elif cc == "gb":   # aspas y cruz (la roja de las aspas, centrada: a este tamaño no se nota)
        aspas = f"M{x:.1f} {y:.1f} L{x + w:.1f} {y + h:.1f} M{x + w:.1f} {y:.1f} L{x:.1f} {y + h:.1f}"
        c = (r(x, y, w, h, "#012169") + f'<path d="{aspas}" stroke="{_BL}" stroke-width="{h * 0.2:.1f}"/>'
             + f'<path d="{aspas}" stroke="#c8102e" stroke-width="{h * 0.067:.1f}"/>'
             + r(x, y + h / 3, w, h / 3, _BL) + r(cx - h / 6, y, h / 3, h, _BL)
             + r(x, y + h * 0.4, w, h * 0.2, "#c8102e") + r(cx - h * 0.1, y, h * 0.2, h, "#c8102e"))
    elif cc == "us":
        cw, ch = w * 0.4, h * 7 / 13
        est = "".join(estrella(x + cw * (2 * j + (1 if f % 2 == 0 else 2)) / 12, y + ch * (f + 1) / 10, ch * 0.045, _BL)
                      for f in range(9) for j in range(6 if f % 2 == 0 else 5))
        c = ("".join(r(x, y + i * h / 13, w, h / 13 + 0.5, "#b22234" if i % 2 == 0 else _BL) for i in range(13))
             + r(x, y, cw, ch, "#3c3b6e") + est)
    else:
        raise ValueError(f"bandera '{cc}' no dibujada; hay: {', '.join(BANDERAS)}")
    rx, cid = w * 0.07, f"cb{next(_ids)}"
    f = ' filter="url(#sombra2)"' if sombra else ""
    return g(ident, f'<clipPath id="{cid}"><rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx:.1f}"/></clipPath>'
                    f'<g clip-path="url(#{cid})"{f}>{c}</g><rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" '
                    f'rx="{rx:.1f}" fill="none" stroke="rgba(255,255,255,.28)" stroke-width="2"/>')


# ---------- persona, tarjeta, ficha ----------
def persona(cx, cy, s=1.0, color=FUERTE, brazo="abajo", gorra=False, extra="", espejo=False, ident=None) -> str:
    """Pictograma de persona tipo señal (el pintor de k02 sin el rodillo): cabeza, tronco, brazos y piernas, sin rasgos.
    (cx, cy) = centro del tronco; de la cabeza (y-132) a los pies (y+138). brazo: abajo | arriba (el derecho, mano en
    (84, -80) en coords locales) | ambos. `extra`: objeto en coords locales, detrás de los brazos (p. ej. un rodillo)."""
    e = -1 if espejo else 1
    pinta = f'stroke="{color}" stroke-width="24" stroke-linecap="round"'
    der = "M36 -42 L50 30" if brazo == "abajo" else "M36 -42 L84 -80"
    izq = "M-36 -42 L-84 -80" if brazo == "ambos" else "M-36 -42 L-50 30"
    gor = (f'<path d="M-33 -106 a33 33 0 0 1 66 0 z" fill="{ACENTO}"/><rect x="-4" y="-112" width="56" height="11" rx="5" '
           f'fill="{ACENTO}"/>' if gorra else "")
    return g(ident, f'<g transform="translate({cx} {cy}) scale({e * s} {s})">{extra}'
                    f'<path d="{der}" {pinta}/><path d="{izq}" {pinta}/>'
                    f'<rect x="-44" y="-60" width="88" height="124" rx="22" fill="{color}"/>'
                    f'<rect x="-38" y="48" width="32" height="90" rx="14" fill="{color}"/>'
                    f'<rect x="6" y="48" width="32" height="90" rx="14" fill="{color}"/>'
                    f'<circle cx="0" cy="-100" r="32" fill="{color}"/>{gor}</g>')


def tarjeta(x, y, w, h, borde=ACENTO, ident=None, contenido="", rx=30, grosor=4) -> str:
    return g(ident, f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="url(#tarjeta)" stroke="{borde}" '
                    f'stroke-width="{grosor}" filter="url(#sombra)"/>' + contenido)


def ficha(cx, cy, nombre, cc=None, icono="", w=250, h=184, borde=TENUE, ident=None, tam=40) -> str:
    """Tarjeta pequeña con bandera (o `icono`, SVG centrado en 0,0) arriba y el nombre debajo (k02 escena 6)."""
    arriba = (bandera(cc, cx - 63, cy - h / 2 + 26, 126, sombra=False) if cc else
              f'<g transform="translate({cx} {cy - h / 2 + 68})">{icono}</g>' if icono else "")
    tam = ajusta(nombre, tam, w - 30, 800, 1)
    return tarjeta(cx - w / 2, cy - h / 2, w, h, borde, ident, arriba + t(cx, cy + h / 2 - 28, tam, esc(nombre), FUERTE, 800, 1,
                                                                        "middle"), rx=24, grosor=3)


# ---------- bloques de datos ----------
def barras(filas, x0=80, x1=1000, y0=480, paso=126, maximo=None, pref="", color=ACENTO, tam=46) -> str:
    """Barras horizontales (k02 escena 3): por fila, bandera + etiqueta arriba a la izquierda, valor arriba a la derecha y
    la barra debajo sobre su pista. filas = [(cc|None, etiqueta, valor, texto_valor)]; la etiqueta admite <tspan>."""
    maximo = maximo or max(f[2] for f in filas) or 1
    pistas, partes = [], []
    for k, (cc, etiqueta, v, txt) in enumerate(filas):
        y = y0 + k * paso
        pistas.append(f'<rect x="{x0}" y="{y + 66}" width="{x1 - x0}" height="26" rx="13" fill="{FUERTE}" fill-opacity=".08"/>')
        xe = x0 + (86 if cc else 0)
        partes.append(g(f"{pref}r{k}", (bandera(cc, x0, y, 66, sombra=False) if cc else "") + t(xe, y + 40, tam, etiqueta)))
        if v:
            partes.append(g(f"{pref}b{k}", f'<rect x="{x0}" y="{y + 66}" width="{max(26, (x1 - x0) * v / maximo):.0f}" '
                                            f'height="26" rx="13" fill="{color}"/>'))
            partes.append(t(x1, y + 42, tam + 2, esc(txt), color, 800, -1, "end", ident=f"{pref}v{k}"))
        else:   # el cero se ve más (rojo y algo más grande): suele ser el remate
            partes.append(t(x1, y + 46, tam + 14, esc(txt), ROJO, 800, -1, "end", ident=f"{pref}v{k}"))
        if ancho(etiqueta, tam) + ancho(txt, tam + 14) + 30 > x1 - xe:
            AVISOS.append(f"barras {k}: «{etiqueta}» y «{txt}» se pisan")
    return "".join(pistas) + "".join(partes)


def linea_tiempo(hitos, x=118, y0=482, paso=108, x_texto=None, destaca=(-1,), pref="", color=ACENTO, tam=40) -> str:
    """Línea de tiempo vertical (k02 escena 7): punto + fecha en `color` y el texto a la derecha (desde x_texto; None =
    justo tras la fecha más larga). La línea va a tramos: el tramo k aparece con el hito k."""
    n = len(hitos)
    dest = {d % n for d in destaca}
    if x_texto is None:
        x_texto = x + 44 + max(ancho(f, tam, 800, -0.5) for f, _ in hitos) + 36
    tramos = "".join(g(f"{pref}s{k}", f'<line x1="{x}" y1="{y0 + paso * (k - 1) + 16}" x2="{x}" y2="{y0 + paso * k - 16}" '
                                      f'stroke="{color}" stroke-opacity=".55" stroke-width="5" stroke-linecap="round"/>')
                     for k in range(1, n))
    nodos = []
    for k, (fecha, txt) in enumerate(hitos):
        y, d = y0 + k * paso, k in dest
        col = ROJO if d else color
        nodos.append(g(f"{pref}n{k}", f'<circle cx="{x}" cy="{y}" r="{16 if d else 13}" fill="{col}"/>'
                       + (f'<circle cx="{x}" cy="{y}" r="26" fill="none" stroke="{ROJO}" stroke-width="4"/>' if d else "")
                       + t(x + 44, y + 14, tam, esc(fecha), col, 800, -0.5)
                       + t(x_texto, y + 14, tam + 2, esc(txt), ROJO if d else FUERTE, 800, -1)))
        control(f"linea_tiempo {k}", txt, tam + 2, 800, -1, x_texto, 1030)
    return tramos + "".join(nodos)


def hemiciclo(total=350, si=339, cx=540, cy=1000, r0=150, r1=430, filas=10, grupos=5, color=ACENTO, r_punto=11,
              semilla=285, pref="h") -> str:
    """Hemiciclo de escaños (k02 escena 8), neutral en política: base apagada y encima los `si` en `color`, en `grupos`
    que van de dentro a fuera; los que no votan sí van repartidos al azar (`semilla`), nunca en un bloque de un lado."""
    radios = [r0 + (r1 - r0) * i / max(1, filas - 1) for i in range(filas)]
    cuota = [total * r / sum(radios) for r in radios]
    n = [int(c) for c in cuota]
    for i in sorted(range(filas), key=lambda i: cuota[i] - n[i], reverse=True)[:total - sum(n)]:
        n[i] += 1
    escanos = []
    for f, (r, m) in enumerate(zip(radios, n)):
        for j in range(m):
            a = math.pi * (1 - j / max(1, m - 1))
            escanos.append((f, cx + r * math.cos(a), cy - r * math.sin(a)))
    apagados = set(random.Random(semilla).sample(range(total), total - si))
    base = "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r_punto}" fill="{FUERTE}" fill-opacity=".16"/>' for _, x, y in escanos)
    capas = "".join(g(f"{pref}{k}", "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r_punto}" fill="{color}"/>'
                                            for i, (f, x, y) in enumerate(escanos) if f * grupos // filas == k and i not in apagados))
                    for k in range(grupos))
    return base + capas


def platillos(cx=540, y=640, media=300, caida=240, inclina=0):
    """Centro (borde de arriba) de los dos platillos de balanza(): ((x_izq, y_izq), (x_dcha, y_dcha))."""
    a = math.radians(inclina)
    dx, dy = media * math.cos(a), media * math.sin(a)
    return (cx - dx, y - dy + caida), (cx + dx, y + dy + caida)


def balanza(cx=540, y=640, media=300, caida=240, alto=510, inclina=0, ident=None, color=ACENTO) -> str:
    """Balanza de dos platillos (k02 escena 5): brazo en y, pie en y+alto; `inclina` grados (+ = baja la derecha).
    Lo que va en los platillos se dibuja aparte (platillos() da dónde) para que pueda caer al nombrarlo."""
    a = math.radians(inclina)
    ex = ((cx - media * math.cos(a), y - media * math.sin(a)), (cx + media * math.cos(a), y + media * math.sin(a)))
    cuerpo = (f'<line x1="{cx}" y1="{y}" x2="{cx}" y2="{y + alto}" stroke="{color}" stroke-width="16" stroke-linecap="round"/>'
              f'<path d="M{cx - 100} {y + alto + 26} h200 l-26 -34 h-148 z" fill="{color}"/>'
              f'<line x1="{ex[0][0]:.1f}" y1="{ex[0][1]:.1f}" x2="{ex[1][0]:.1f}" y2="{ex[1][1]:.1f}" stroke="{color}" '
              'stroke-width="16" stroke-linecap="round"/>'
              f'<circle cx="{cx}" cy="{y - 4}" r="22" fill="{color}"/>')
    for px, py in ex:
        pan = py + caida
        cuerpo += (f'<circle cx="{px:.1f}" cy="{py:.1f}" r="13" fill="{color}"/>'
                   f'<path d="M{px:.1f} {py + 12:.1f} L{px - 118:.1f} {pan:.1f} M{px:.1f} {py + 12:.1f} L{px + 118:.1f} {pan:.1f}" '
                   f'stroke="{color}" stroke-width="4" stroke-opacity=".8" fill="none"/>'
                   f'<path d="M{px - 140:.1f} {pan:.1f} h280 a140 50 0 0 1 -280 0 z" fill="{color}"/>'
                   f'<ellipse cx="{px:.1f}" cy="{pan:.1f}" rx="140" ry="12" fill="{color}"/>'
                   f'<ellipse cx="{px:.1f}" cy="{pan:.1f}" rx="140" ry="12" fill="#fff" fill-opacity=".35"/>')
    return g(ident, cuerpo)


def factura(x, y, w, lineas, titulo="FACTURA", total=None, ident="factura", giro=0, tique=False, paso=96, tam=40) -> str:
    """Factura (k02: papel con cabecera de color) o tique (f05/f07/d02: borde de sierra abajo, `tique=True`).
    lineas = [(concepto, importe[, detalle])]: los importes que empiezan por «−»/«-» van en ROJO; el detalle, pequeño
    debajo del concepto. total = (concepto, importe): grande en ACENTO tras una raya. Alto = 92 + paso·n (+160, +20)."""
    xi, xd = x + 40, x + w - 40
    yt = y + 92 + paso * len(lineas) - 30            # donde acaban las líneas
    alto = yt - y + 30 + (160 if total else 0) + (20 if tique else 0)
    suave = "fill-opacity:.6"                          # texto secundario sobre papel (TENUE es para el fondo)
    if tique:
        dientes = " ".join(f"L{x + w - i * w / 26:.0f} {y + alto if i % 2 == 0 else y + alto - 22}" for i in range(1, 27))
        papel = f'<path d="M{x} {y} H{x + w} V{y + alto} {dientes} L{x} {y + alto} Z" fill="{PAPEL}"/>'
        cab = t(x + w / 2, y + 50, 30, esc(titulo.upper()), TINTA, 700, 5, "middle", extra=suave)
    else:
        papel = f'<rect x="{x}" y="{y}" width="{w}" height="{alto}" rx="22" fill="{PAPEL}"/>'
        cab = (f'<path d="M{x} {y + 22} a22 22 0 0 1 22 -22 h{w - 44} a22 22 0 0 1 22 22 v40 h-{w} z" fill="{ACENTO}"/>'
               + t(xi, y + 45, 32, esc(titulo.upper()), "#fff", 800, 6))
    filas = []
    for k, linea in enumerate(lineas):
        concepto, importe, detalle = (list(linea) + [""])[:3]
        yb = y + 122 + k * paso
        neg = str(importe).lstrip().startswith(("−", "-"))
        filas.append(g(f"{ident}_l{k}", t(xi, yb, tam, esc(concepto), TINTA, 700, -0.5)
                       + t(xd, yb + 2, tam + 4, esc(importe), ROJO if neg else TINTA, 800, -1, "end")
                       + (t(xi, yb + 36, 26, esc(detalle), TINTA, 600, 0, extra=suave) if detalle else "")))
        if ancho(concepto, tam, 700) + ancho(importe, tam + 4) + 30 > xd - xi:
            AVISOS.append(f"factura {k}: «{concepto}» y «{importe}» se pisan")
    if total:
        tam_t = ajusta(total[1], 84, (xd - xi) * 0.6, 800, -2)
        filas.append(f'<line x1="{xi}" y1="{yt + 10}" x2="{xd}" y2="{yt + 10}" stroke="{LINEA}" stroke-width="4" '
                     'stroke-dasharray="14 10"/>'
                     + g(f"{ident}_total", t(xi, yt + 100, 46, esc(total[0]), TINTA, 800, -1)
                         + t(xd, yt + 108, tam_t, esc(total[1]), ACENTO, 800, -2, "end")))
    return g(ident, f'<g filter="url(#sombra)"><g transform="rotate({giro} {x + w / 2} {y + alto / 2})">{papel}{cab}'
                    f'{"".join(filas)}</g></g>')


def _cara(x, y, w, h, nombre, cc, icono, borde, ident, extra) -> str:
    """Tarjeta grande de k02: bandera (o icono, SVG centrado en 0,0) arriba, NOMBRE y una raya; `extra` debajo."""
    cx = x + w / 2
    fw = min(180, w * 0.4)
    tope = (bandera(cc, cx - fw / 2, y + 0.073 * h, fw) if cc else
            f'<g transform="translate({cx:.0f} {y + 0.17 * h:.0f})">{icono}</g>' if icono else "")
    nom = (t(cx, y + 0.38 * h, ajusta(nombre, 54, w - 60, 800, 6), esc(nombre), FUERTE, 800, 6, "middle")
           + f'<line x1="{cx - 120:.0f}" y1="{y + 0.44 * h:.0f}" x2="{cx + 120:.0f}" y2="{y + 0.44 * h:.0f}" '
             f'stroke="{FUERTE}" stroke-opacity=".18" stroke-width="3"/>') if nombre else ""
    return tarjeta(x, y, w, h, borde, ident, tope + nom + extra)


def tarjetas_ab(a: dict, b: dict, y=620, w=460, h=660, hueco=40, pref="ab") -> str:
    """Dos tarjetas enfrentadas, centradas en el lienzo (el gancho de k02: ITALIA 85.000 € frente a ESPAÑA 0 €).
    a/b = dict(nombre, valor, arriba="", abajo="", cc=None, icono="", color=ACENTO, borde=color, tam=200)."""
    out = []
    for lado, x, d in (("a", 540 - hueco / 2 - w, a), ("b", 540 + hueco / 2, b)):
        cx, col = x + w / 2, d.get("color", ACENTO)
        tam_v = ajusta(d["valor"], d.get("tam", 200), w - 60, 800, -2)
        cuerpo = ((t(cx, y + 0.565 * h, 40, esc(d["arriba"]), TENUE, 700, 0, "middle") if d.get("arriba") else "")
                  + t(cx, y + 0.70 * h + tam_v * 0.25, tam_v, esc(d["valor"]), col, 800, -2, "middle", ident=f"{pref}_v{lado}")
                  + (t(cx, y + 0.87 * h, ajusta(d["abajo"], 38, w - 50, 700, 0), esc(d["abajo"]), TENUE, 700, 0, "middle")
                     if d.get("abajo") else ""))
        out.append(_cara(x, y, w, h, d.get("nombre", ""), d.get("cc"), d.get("icono", ""), d.get("borde", col),
                         f"{pref}_{lado}", cuerpo))
    return "".join(out)


def medidor(k, n=5, x=80, y=905, etiqueta="", r=14, paso=50, color=ACENTO, linea=FUERTE, ident="med_k", sombra=False) -> str:
    """Medidor de círculos (m05, «MIEDO ●●○○○»): los k-1 primeros llenos, el k-ésimo con `ident` (se anima al llegar)
    y el resto vacíos. Es un bucle abierto hecho dibujo («la quinta es la peor»). sombra=True para ir sobre foto."""
    partes = [t(x, y + 13, 34, esc(etiqueta), linea, 800, 7)] if etiqueta else []
    x0 = x + (ancho(etiqueta, 34, 800, 7) + 34 if etiqueta else r)
    for i in range(1, n + 1):
        c = x0 + (i - 1) * paso
        vacio = f'<circle cx="{c:.0f}" cy="{y}" r="{r}" fill="none" stroke="{linea}" stroke-width="4"/>'
        if i < k:
            partes.append(f'<circle cx="{c:.0f}" cy="{y}" r="{r}" fill="{color}"/>')
        elif i == k:
            partes.append(vacio + g(ident, f'<circle cx="{c:.0f}" cy="{y}" r="{r + 3}" fill="{color}"/>'))
        else:
            partes.append(vacio)
    return g(None, "".join(partes), f'style="{SOMBRA_FOTO}"' if sombra else "")


def opciones(a: dict, b: dict, pregunta="¿Qué prefieres?", y=620, w=460, h=660, hueco=40, comenta="COMENTA", pref="op") -> str:
    """Cierre «Comenta X o Y» (k02 escena 9): la pregunta encima, dos tarjetas con la PALABRA a comentar (subrayada) y una
    línea que la explica, y «COMENTA ↓» al pie. a/b = dict(palabra, sub="", nombre="", cc=None, icono="", borde)."""
    tam_p = ajusta([a["palabra"], b["palabra"]], 96, w - 60, 800, 1)
    out = [g(f"{pref}_pregunta", t(540, y - 72, ajusta(pregunta, 80, 960, 800, -2), esc(pregunta), FUERTE, 800, -2, "middle"))]
    for lado, x, d in (("a", 540 - hueco / 2 - w, a), ("b", 540 + hueco / 2, b)):
        cx = x + w / 2
        wp = ancho(d["palabra"], tam_p, 800, 1)
        extra = (t(cx, y + 0.655 * h, tam_p, esc(d["palabra"]), ACENTO, 800, 1, "middle")
                 + subrayado(cx - wp / 2, y + 0.69 * h, wp, f"{pref}_s{lado}", FUERTE)
                 + (t(cx, y + 0.82 * h, ajusta(d["sub"], 40, w - 40, 700, -0.5), esc(d["sub"]), FUERTE, 700, -0.5, "middle")
                    if d.get("sub") else ""))
        out.append(_cara(x, y, w, h, d.get("nombre", ""), d.get("cc"), d.get("icono", ""), d.get("borde", ACENTO),
                         f"{pref}_{lado}", extra))
    yc = y + h + 112
    out.append(g(f"{pref}_comenta", t(540, yc, 62, esc(comenta), FUERTE, 800, 8, "middle")))
    out.append(g(f"{pref}_flecha", f'<path d="M510 {yc + 32} L540 {yc + 64} L570 {yc + 32}" fill="none" stroke="{ACENTO}" '
                                   'stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/>'))
    return "".join(out)


def foto_sangre(href, ident=None, arriba=560, abajo=820, op_arriba=0.62, op_abajo=0.9) -> str:
    """Foto real a sangre (m01-m06): la <image> va en el SVG para que la `camara` del spec la mueva; degradado negro
    arriba (hasta y=`arriba`, para los subtítulos) y abajo (desde y=`abajo`, para el texto), a todo el ancho: sin cajas.
    Con `ident` se funde encima de otra foto (efecto `flujo` + antes: oculto). Texto encima: blanco con SOMBRA_FOTO."""
    n = next(_ids)
    return g(ident, f'<defs><linearGradient id="fs_a{n}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#000" '
                    f'stop-opacity="{op_arriba}"/><stop offset="1" stop-color="#000" stop-opacity="0"/></linearGradient>'
                    f'<linearGradient id="fs_b{n}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#000" stop-opacity="0"/>'
                    f'<stop offset=".4" stop-color="#000" stop-opacity="{op_abajo * 0.66:.2f}"/><stop offset="1" stop-color="#000" '
                    f'stop-opacity="{op_abajo}"/></linearGradient></defs>'
                    f'<image href="{href}" x="0" y="0" width="1080" height="1920" preserveAspectRatio="xMidYMid slice"/>'
                    f'<rect x="-120" y="-120" width="1320" height="{arriba + 120}" fill="url(#fs_a{n})"/>'
                    f'<rect x="-120" y="{abajo}" width="1320" height="{2040 - abajo}" fill="url(#fs_b{n})"/>')


# ---------- arte de la biblioteca abierta (engine/production/arte.py, docs/ARTE.md) ----------
def arte(id_arte, cx=540, cy=960, alto=300, ancho=None, paleta=None, recolor=True, color=None, ident=None,
         espejo=False, abajo=False, margen=0.0, grosor=None, opacidad=None) -> str:
    """Un dibujo de la biblioteca local (brands/_shared/arte/: emoji Fluent/Noto, IconPark, Tabler, Phosphor, Lucide,
    Open Peeps, Open Doodles, Humaaans), listo para pegar en la escena.

    id_arte  «set:nombre» (lo da scripts/arte.py buscar)    cx, cy  centro (abajo=True: cy es la línea de los pies)
    alto / ancho  tamaño del DIBUJO (sin márgenes); con los dos, cabe en esa caja
    paleta   marca (brands/_shared/arte_marcas.yaml) o estilo de explica (legal, papel, madrid_crema…); sin ella,
             los colores originales
    recolor  True/"tono" (al tono de marca más cercano, con sus luces y sombras) | "cercano" (al color plano más
             cercano de la paleta) | "mono" (todo de `color`) | False
    color    color de los iconos de línea (tabler, ph, lucide) y del modo mono; por defecto ACENTO
    ident    id del <g> exterior, sin transform: se anima con pop, late, aparece, entra_*, sale…
    espejo   lo voltea en horizontal · margen  aire alrededor (fracción) · grosor  multiplica el trazo de los iconos
    """
    # APAGADA (el autor, 26-oct-2026: «lamentable, lo que dibujábamos nosotros era mil veces mejor»): los sets descargados no
    # entran en ningún vídeo. Solo se podrán usar los dibujos propios cuando exista la biblioteca propia (set «propio»).
    if not str(id_arte).startswith("propio:"):
        raise RuntimeError(f"arte({id_arte!r}): la biblioteca descargada está apagada (docs/ARTE.md); dibuja a mano o "
                           "usa los bloques propios")
    from engine.production import arte as _arte
    ARTE_USADO.append(id_arte)
    return _arte.inline(id_arte, cx, cy, alto, ancho, paleta_=paleta, recolor=recolor, color=color, id_g=ident,
                        espejo=espejo, abajo=abajo, margen=margen, grosor=grosor, opacidad=opacidad)


def arte_medidas(id_arte, alto=None, ancho=None) -> tuple[float, float]:
    """(ancho, alto) en px con los que saldría arte(id_arte, alto=…, ancho=…): para maquetar alrededor."""
    from engine.production import arte as _arte
    return _arte.medidas(id_arte, alto, ancho)


from engine.production.bloques_propios import *  # noqa: E402,F401,F403  biblioteca propia: bloques.autovia(…), bloques.casa_noche(…)…
