"""Fuentes y comentarios en pantalla (4-nov-2026; tipos `caso_real`, `noticia_recorte` y `comentarios`). el autor: «la captura
de la sentencia para darle autoridad», «el recorte de la noticia al comienzo», «comentarios de otras redes». La captura
sale de scripts/captura_fuente.py (imagen + dónde está cada frase):
  cargar_fuente    lee <nombre>.png y <nombre>.json de la captura (para pasarlos a recorte_fuente)
  recorte_fuente   la captura como recorte de papel: rasgado, cinta adhesiva, sombra, pie con la fuente, frases con
                   rotulador fluorescente, frases TAPADAS con barra negra que se destapan (el gancho) y foco que oscurece
  recorte_geom     dónde cae en el lienzo cada frase de la captura (para la cámara, flechas y la mascota)
  ficha_noticia    la noticia de un medio como papel nuestro, con su dato: sin capturar su página
  ficha_noticia_alto  lo que mide esa ficha antes de dibujarla
  comentario       comentario o reseña como tarjeta propia, sin el logo ni el diseño de la red: nombre anonimizado, avatar
                   sin cara, texto medido, me gusta, estrellas (reseñas) y foto adjunta si no sale nadie
  comentario_alto  lo que mide esa tarjeta antes de dibujarla (para apilar y para que la respuesta caiga encima)
  anonimo          «@pkmestalkeas» → «@pk•••••» (nada de nombres de particulares; RGPD)
  pestana_serie    la pestaña de carpeta «CASO Nº 7»: la marca de la serie, siempre en el mismo sitio (para que sigan)
  capa_fija        lo que no se mueve con la cámara (la pestaña, si la escena lleva `camara`), y baja los subtítulos
Colores de «papel de verdad» (blanco, negro, fluorescente): van encima de cualquier mundo. Son objetos dibujados, así que
no rompen la regla de «sin cajas detrás del texto». Reglas de uso: CASO_REAL_SKILL.md, NOTICIA_RECORTE_SKILL.md y
COMENTARIOS_SKILL.md en engine/production/formats/.
"""
from __future__ import annotations

import base64
import io
import json
import random
from pathlib import Path

from ._comun import ACENTO, ajusta, ancho, bloque, esc, f, gi, t, uid

BLANCO, TEXTO_PAPEL, GRIS_PAPEL, LINEA_PAPEL = "#ffffff", "#14171f", "#6a7282", "#dfe3ea"
FLUOR, FLUOR_ROSA = "#ffe11a", "#ff8ad4"
NEGRO = "#0d0f14"
AVATARES = ("#5b7cfa", "#e0705a", "#3fa58a", "#b06fd8", "#d9a441", "#4aa3c9", "#8a8f9c")


def cargar_fuente(carpeta: str | Path, nombre: str, ancho_obj: float = 1700) -> dict:
    """Lee la captura de scripts/captura_fuente.py: {href (data: URI), ancho, alto, frases, url, titulo…}. Las medidas y
    los rectángulos quedan en px de la imagen original aunque se amplíe para que se lea con zoom."""
    from PIL import Image, ImageFilter
    carpeta = Path(carpeta)
    info = json.loads((carpeta / f"{nombre}.json").read_text(encoding="utf-8"))
    im = Image.open(carpeta / f"{nombre}.png").convert("RGB")
    if im.width < ancho_obj:
        k = ancho_obj / im.width
        im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
        im = im.filter(ImageFilter.UnsharpMask(radius=1.4, percent=60, threshold=2))
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    info["href"] = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()
    return info


_FICTICIA = {"ancho": 1200, "alto": 520, "href": None, "frases": {"FALLO": [{"x": 80, "y": 90, "w": 620, "h": 54}],
                                                                  "TAPA": [{"x": 80, "y": 190, "w": 840, "h": 54}]}}


def recorte_geom(x: float, y: float, w: float, fuente: dict | None = None, pad: float = 18, alto_pie: float = 0) -> dict:
    """Medidas de recorte_fuente: {alto, escala, punto(px, py) → (X, Y), rects(frase) → [(X, Y, W, H)]} en el lienzo (sin
    contar `giro`). Para la cámara: el centro del primer rect de la frase, con zoom."""
    fu = fuente or _FICTICIA
    s = (w - 2 * pad) / max(1, fu["ancho"])
    alto = fu["alto"] * s + 2 * pad + alto_pie

    def punto(px: float, py: float) -> tuple[float, float]:
        return x + pad + px * s, y + pad + py * s

    def rects(frase: str) -> list[tuple[float, float, float, float]]:
        out = []
        for r in (fu.get("frases") or {}).get(frase, []):
            X, Y = punto(r["x"], r["y"])
            out.append((X, Y, r["w"] * s, r["h"] * s))
        return out
    return {"alto": alto, "escala": s, "punto": punto, "rects": rects}


def _borde_rasgado(x: float, y: float, w: float, h: float, lados: str, semilla: int) -> str:
    """El contorno del papel: recto o rasgado (dientes irregulares pequeños) en el lado o lados de `lados`."""
    rnd = random.Random(semilla)

    def dientes(x0, y0, x1, y1):
        out, n = [], max(6, int(max(abs(x1 - x0), abs(y1 - y0)) / 26))
        for i in range(1, n):
            k = i / n
            dx, dy = (0, rnd.uniform(-9, 9)) if y0 == y1 else (rnd.uniform(-9, 9), 0)
            out.append(f"L{f(x0 + (x1 - x0) * k + dx)},{f(y0 + (y1 - y0) * k + dy)}")
        return " ".join(out)
    d = f"M{f(x)},{f(y)} "
    if "arriba" in lados:
        d += dientes(x, y, x + w, y) + " "
    d += f"L{f(x + w)},{f(y)} "
    if "dcha" in lados:
        d += dientes(x + w, y, x + w, y + h) + " "
    d += f"L{f(x + w)},{f(y + h)} "
    if "abajo" in lados:
        d += dientes(x + w, y + h, x, y + h) + " "
    d += f"L{f(x)},{f(y + h)} "
    if "izq" in lados:
        d += dientes(x, y + h, x, y) + " "
    return d + "Z"


@bloque("capturas", "recorte de periódico, captura de sentencia, noticia, titular tapado con barra negra, documento censurado, subrayado fluorescente",
        "newspaper clipping, court ruling screenshot, news headline, redacted bar, highlighter",
        lambda: recorte_fuente(110, 620, 860, None, marcadas=["FALLO"], ocultas=["TAPA"], pie="poderjudicial.es · 3 nov 2026", giro=-2, pref="rf"),
        celda=(2, 1), origen="plantillas de fuentes (4-nov)")
def recorte_fuente(x: float, y: float, w: float = 860, fuente: dict | None = None, marcadas: list[str] | tuple = (),
                   ocultas: list[str] | tuple = (), pie: str = "", rasgado: str = "abajo", cinta: bool = True, giro: float = 0,
                   foco: bool = False, color: str = FLUOR, pref: str = "rec", ident=None, semilla: int = 7) -> str:
    """Una captura como recorte de papel sobre el mundo (4-nov-2026): rasgada por `rasgado` (abajo, dcha, izq, arriba o
    combinados; "" = recta), cinta adhesiva arriba, sombra y `pie` (opcional) con la fuente y la fecha. `fuente`: cargar_fuente(…);
    None = papel ficticio del catálogo. `marcadas`: frases de la captura con rotulador `color`. `ocultas`: frases TAPADAS
    con barra negra desde el principio, que se destapan con `sale`: es el gancho («¿qué pone debajo?»), nunca para
    esconder lo que tiene que salir tapado de verdad (eso se tapa en la captura, con --tapa). `foco=True`: lo que no es
    la primera marcada se oscurece. (x, y) = esquina de arriba a la izquierda; el alto, con recorte_geom(…, alto_pie).
    Ids: `ident` (todo) → `pop`/`entra_*`; `{pref}m{k}` cada trozo de marcador, en orden → `subraya`; `{pref}o{k}` cada
    barra → `sale`; `{pref}foco` → `enciende`. Los de marcador y barra se numeran seguidos entre todas las frases."""
    fu = fuente or _FICTICIA
    alto_pie = 62 if pie else 0
    G = recorte_geom(x, y, w, fu, 18, alto_pie)
    alto = G["alto"]
    clip = uid("bprec")
    contorno = _borde_rasgado(x, y, w, alto, rasgado, semilla)
    cuerpo = (f'<defs><clipPath id="{clip}"><path d="{contorno}"/></clipPath></defs>'
              f'<g filter="url(#sombra)"><path d="{contorno}" fill="{BLANCO}"/></g><g clip-path="url(#{clip})">')
    X, Y = G["punto"](0, 0)
    W, H = fu["ancho"] * G["escala"], fu["alto"] * G["escala"]
    if fu.get("href"):
        cuerpo += (f'<image href="{fu["href"]}" x="{f(X)}" y="{f(Y)}" width="{f(W)}" height="{f(H)}" '
                   'preserveAspectRatio="none"/>')
    else:   # catálogo: renglones
        for k in range(5):
            cuerpo += f'<rect x="{f(X + 40)}" y="{f(Y + 40 + k * 52)}" width="{f(W - 80 - (k % 3) * 60)}" height="22" rx="6" fill="{LINEA_PAPEL}"/>'
    k = 0
    for fr in marcadas:
        for (rx, ry, rw, rh) in G["rects"](fr):
            # la mezcla, en el grupo: `subraya` le pone un transform, que aísla a sus hijos, y con la mezcla en el <rect> el
            # rotulador taparía la frase en vez de teñirla
            cuerpo += gi(f"{pref}m{k}" if pref else None,
                         f'<rect x="{f(rx - 4)}" y="{f(ry - 1)}" width="{f(rw + 8)}" height="{f(rh + 2)}" rx="4" fill="{color}"/>',
                         'style="mix-blend-mode:multiply"')
            k += 1
    k = 0
    for fr in ocultas:
        for (rx, ry, rw, rh) in G["rects"](fr):
            cuerpo += gi(f"{pref}o{k}" if pref else None,
                         f'<rect x="{f(rx - 5)}" y="{f(ry - 2)}" width="{f(rw + 10)}" height="{f(rh + 4)}" rx="3" fill="{NEGRO}"/>')
            k += 1
    if foco and marcadas and G["rects"](marcadas[0]):
        r0 = G["rects"](marcadas[0])
        hx, hy = min(r[0] for r in r0) - 16, min(r[1] for r in r0) - 14
        hw, hh = max(r[0] + r[2] for r in r0) + 16 - hx, max(r[1] + r[3] for r in r0) + 14 - hy
        cuerpo += gi(f"{pref}foco" if pref else None,
                     f'<path d="M{f(x)},{f(y)} H{f(x + w)} V{f(y + alto)} H{f(x)} Z M{f(hx)},{f(hy)} H{f(hx + hw)} V{f(hy + hh)} '
                     f'H{f(hx)} Z" fill="{NEGRO}" fill-opacity=".6" fill-rule="evenodd"/>')
    if pie:
        ypie = y + alto - alto_pie
        cuerpo += (f'<line x1="{f(x + 26)}" y1="{f(ypie + 4)}" x2="{f(x + w - 26)}" y2="{f(ypie + 4)}" stroke="{LINEA_PAPEL}" stroke-width="2"/>'
                   + t(x + 30, ypie + 42, ajusta(esc(pie), 30, w - 60, 700, 0), esc(pie), GRIS_PAPEL, 700, 0))
    cuerpo += "</g>"
    if cinta:
        cuerpo += (f'<rect x="{f(x + w / 2 - 90)}" y="{f(y - 24)}" width="180" height="50" fill="#f3e6a6" fill-opacity=".82" '
                   f'transform="rotate(-3 {f(x + w / 2)} {f(y)})"/>')
    cx, cy = x + w / 2, y + alto / 2
    rot = f' transform="rotate({giro:g} {f(cx)} {f(cy)})"' if giro else ""
    return gi(ident, f'<g{rot}>{cuerpo}</g>')


def ficha_noticia_alto(w: float, texto: str, tam: float = 58, pie: str = "") -> float:
    """El alto de ficha_noticia(…) con esos datos, para colocarla sin que se salga."""
    return 34 + len(_lineas(texto, w - 88, tam, 800)) * tam * 1.2 + 30 + (62 if pie else 0)


@bloque("capturas", "ficha de noticia, dato de una noticia, titular escrito por nosotros, según el periódico, noticia sin captura",
        "own news card, news fact, headline written by us, according to the newspaper",
        lambda: ficha_noticia(110, 640, 860, "El metro cierra tres estaciones todo el verano", marcadas=["tres estaciones"], ocultas=["todo el verano"], pref="fn"),
        celda=(2, 1), origen="plantillas de fuentes (4-nov)")
def ficha_noticia(x: float, y: float, w: float = 860, texto: str = "", pie: str = "", marcadas: list[str] | tuple = (),
                  ocultas: list[str] | tuple = (), tam: float = 58, rasgado: str = "abajo", cinta: bool = True, giro: float = 0,
                  color: str = FLUOR, pref: str = "fn", ident=None, semilla: int = 7) -> str:
    """Una noticia de un MEDIO como papel nuestro, sin capturar su página (4-nov-2026): captura de portada, titular y foto
    es lo de más riesgo (art. 129 bis LPI; Instagram no la cuenta como original), y esto es el dato con nuestras palabras y
    la fuente en la voz y el post. `texto`: nunca el titular copiado. `pie`: vacío por defecto; «Según X · fecha» solo en
    noticias delicadas (5-nov-2026, ESCENAS_SKILL.md, «Fuentes en pantalla»). `marcadas` y `ocultas` como en
    recorte_fuente, con los mismos ids: `{pref}m{k}` → `subraya`; `{pref}o{k}` → `sale`; `ident` (todo) → `pop`/`entra_*`.
    Las notas oficiales sí se capturan: recorte_fuente. (x, y) = esquina de arriba a la izquierda; el alto, ficha_noticia_alto(…)."""
    alto_pie = 62 if pie else 0
    alto = ficha_noticia_alto(w, texto, tam, pie)
    clip = uid("bpfic")
    contorno = _borde_rasgado(x, y, w, alto, rasgado, semilla)
    cuerpo = (f'<defs><clipPath id="{clip}"><path d="{contorno}"/></clipPath></defs>'
              f'<g filter="url(#sombra)"><path d="{contorno}" fill="{BLANCO}"/></g><g clip-path="url(#{clip})">')
    lineas = _lineas(texto, w - 88, tam, 800)
    salto = tam * 1.2
    base = [y + 34 + (k + 1) * salto - tam * .24 for k in range(len(lineas))]

    def rects(frase: str) -> list[tuple[float, float, float]]:
        """(x, y de la línea, ancho) de cada trozo de la frase, que puede partirse entre líneas."""
        palabras = [(k, n) for k, li in enumerate(lineas) for n in range(len(li.split()))]
        todas = [lineas[k].split()[n] for k, n in palabras]
        buscada = frase.split()
        for i in range(len(todas) - len(buscada) + 1):
            if todas[i:i + len(buscada)] == buscada:
                out = []
                for k in sorted({palabras[j][0] for j in range(i, i + len(buscada))}):
                    ns = [palabras[j][1] for j in range(i, i + len(buscada)) if palabras[j][0] == k]
                    trozos = lineas[k].split()
                    antes = " ".join(trozos[:ns[0]]) + (" " if ns[0] else "")
                    out.append((x + 44 + ancho(antes, tam, 800, 0), base[k], ancho(" ".join(trozos[ns[0]:ns[-1] + 1]), tam, 800, 0)))
                return out
        return []

    k = 0
    for fr in marcadas:   # debajo del texto: `subraya` no lo tapa
        for (rx, ry, rw) in rects(fr):
            cuerpo += gi(f"{pref}m{k}" if pref else None, f'<rect x="{f(rx - 6)}" y="{f(ry - tam * .82)}" width="{f(rw + 12)}" height="{f(tam * 1.04)}" rx="4" fill="{color}"/>')
            k += 1
    for li, yb in zip(lineas, base):
        cuerpo += t(x + 44, yb, tam, esc(li), TEXTO_PAPEL, 800, 0)
    k = 0
    for fr in ocultas:
        for (rx, ry, rw) in rects(fr):
            cuerpo += gi(f"{pref}o{k}" if pref else None, f'<rect x="{f(rx - 6)}" y="{f(ry - tam * .84)}" width="{f(rw + 12)}" height="{f(tam * 1.08)}" rx="3" fill="{NEGRO}"/>')
            k += 1
    if pie:
        ypie = y + alto - alto_pie
        cuerpo += (f'<line x1="{f(x + 26)}" y1="{f(ypie + 4)}" x2="{f(x + w - 26)}" y2="{f(ypie + 4)}" stroke="{LINEA_PAPEL}" stroke-width="2"/>'
                   + t(x + 30, ypie + 42, ajusta(esc(pie), 30, w - 60, 700, 0), esc(pie), GRIS_PAPEL, 700, 0))
    cuerpo += "</g>"
    if cinta:
        cuerpo += (f'<rect x="{f(x + w / 2 - 90)}" y="{f(y - 24)}" width="180" height="50" fill="#f3e6a6" fill-opacity=".82" '
                   f'transform="rotate(-3 {f(x + w / 2)} {f(y)})"/>')
    cx, cy = x + w / 2, y + alto / 2
    rot = f' transform="rotate({giro:g} {f(cx)} {f(cy)})"' if giro else ""
    return gi(ident, f'<g{rot}>{cuerpo}</g>')


def capa_fija(cuerpo: str, subs_y: int | None = None) -> str:
    """Lo que NO se mueve con la cámara (4-nov-2026, k27): `camara` mueve todo el SVG de la escena, y la pestaña de la serie
    tiene que estar siempre en el mismo sitio. Va lo ÚLTIMO del SVG de la escena: un script saca `cuerpo` del lienzo de la
    cámara a una capa propia, encima del dibujo y debajo del pie y los subtítulos. Se puede animar por id como lo demás.
    `subs_y`: baja los subtítulos a esa y (la pestaña ocupa y 214-292 y los subtítulos de `explica` empiezan en 230: con 300
    no se pisan). revisar_textos no mide esta capa (lleva display="none" hasta que corre el script)."""
    estilo = f"<style>#subs{{top:{subs_y}px!important}}</style>" if subs_y else ""
    return (f'{estilo}<g id="capa_fija" display="none">{cuerpo}</g>'
            '<script>(function () { var g = document.getElementById("capa_fija"), '
            's = document.createElementNS("http://www.w3.org/2000/svg", "svg"); s.setAttribute("class", "ilu"); '
            's.setAttribute("viewBox", "0 0 1080 1920"); g.removeAttribute("display"); s.appendChild(g); '
            'document.body.appendChild(s); })();</script>')


def anonimo(nombre: str, deja: int = 2) -> str:
    """«@pkmestalkeas» → «@pk•••••»: el nombre de un particular no sale nunca entero (RGPD; empresas y cuentas oficiales
    que son el tema sí, tal cual)."""
    n = (nombre or "").strip()
    arroba = "@" if n.startswith("@") else ""
    cuerpo = n.lstrip("@")
    return arroba + cuerpo[:deja] + "•" * 5


def _lineas(texto: str, maximo: float, tam: float, peso: int = 500) -> list[str]:
    """Parte el texto en líneas medidas con la fuente de verdad, respetando los saltos que traiga."""
    out = []
    for parrafo in texto.split("\n"):
        linea = ""
        for p in parrafo.split():
            prueba = (linea + " " + p).strip()
            if ancho(prueba, tam, peso, 0) > maximo and linea:
                out.append(linea)
                linea = p
            else:
                linea = prueba
        out.append(linea)
    return out


def comentario_alto(w: float, texto: str, tam: float = 40, imagen: dict | None = None, alto_imagen: float = 0,
                    pie: bool = True) -> float:
    """El alto de comentario(…) con esos datos, para apilar tarjetas sin que se pisen."""
    pad = 30
    alto = pad + 76 + 16 + len(_lineas(texto, w - 2 * pad, tam)) * tam * 1.28 + pad
    if imagen:
        alto += (alto_imagen or (w - 2 * pad) * imagen["alto"] / imagen["ancho"]) + 18
    return alto + (54 if pie else 0)


def _avatar(cx: float, cy: float, r: float, nombre: str, letra: bool) -> str:
    color = AVATARES[sum(map(ord, nombre or "?")) % len(AVATARES)]
    circulo = f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r)}" fill="{color}"/>'
    if letra:   # una empresa: su inicial, nunca su logo
        ini = (nombre or "?").lstrip("@")[:1].upper()
        return circulo + t(cx, cy + r * .38, r * 1.05, esc(ini), BLANCO, 800, 0, "middle")
    return (circulo + f'<circle cx="{f(cx)}" cy="{f(cy - r * .22)}" r="{f(r * .34)}" fill="{BLANCO}" fill-opacity=".9"/>'
            f'<path d="M{f(cx - r * .6)},{f(cy + r * .62)} a{f(r * .6)},{f(r * .56)} 0 0 1 {f(r * 1.2)},0 Z" fill="{BLANCO}" fill-opacity=".9"/>')


def _corazon(x: float, y: float, s: float, color: str) -> str:
    return (f'<path transform="translate({f(x)} {f(y)}) scale({s:g})" d="M12 21 C5 15 2 12 2 8 a5 5 0 0 1 10 -2 a5 5 0 0 1 10 2 '
            f'C22 12 19 15 12 21 Z" fill="none" stroke="{color}" stroke-width="2.2"/>')


@bloque("capturas", "comentario de redes, tuit, reseña de Google, respuesta de una marca, comentario gracioso, queja de cliente",
        "social media comment, tweet, google review, brand reply, funny comment",
        lambda: comentario(110, 640, 860, "@ma•••••", "¿Esto qué es, un avión o un autobús con alas?", cuando="hace 3 d", me_gusta="11,4 mil", resalta=["autobús con alas"], ident="cm")
        + comentario(190, 860, 780, "Ryanair", "Genial, así ves lo poco que nos importa", cuando="10 h", respuesta=True, empresa=True, giro=-2, ident="cr"),
        celda=(2, 1), origen="plantillas de fuentes (4-nov)")
def comentario(x: float, y: float, w: float = 860, nombre: str = "@us•••••", texto: str = "", red: str = "", cuando: str = "",
               me_gusta: str | None = None, estrellas: int | None = None, imagen: dict | None = None, alto_imagen: float = 0,
               resalta: list[str] | tuple = (), respuesta: bool = False, empresa: bool = False, oscuro: bool = False,
               tam: float = 40, giro: float = 0, ident=None) -> str:
    """Un comentario o reseña como tarjeta nuestra (4-nov-2026), sin el logo ni el diseño de la red: se lee en el móvil y
    no enseña a nadie. `nombre`: pasa los de particulares por anonimo(); `empresa=True`: el nombre tal cual e inicial en
    vez de logo (la cuenta que es el tema). `red`: rótulo pequeño («en X», «reseña de Google»). `me_gusta`: el número tal
    cual se ve, nada inventado (None = sin pie). `estrellas`: 1-5, reseña. `imagen`: {href, ancho, alto} (lo que adjuntó,
    SOLO si no sale nadie). `respuesta=True`: borde de acento, para que caiga encima del comentario al que contesta
    (`pop`). `resalta`: palabras del texto en color. (x, y) = esquina de arriba a la izquierda; el alto, comentario_alto(…).
    Ids: `ident` → `pop`/`entra_*`."""
    pad = 30
    fondo, tinta, gris = (("#15181f", "#f4f6fa", "#98a0ae") if oscuro else (BLANCO, TEXTO_PAPEL, GRIS_PAPEL))
    pie_si = me_gusta is not None
    h = comentario_alto(w, texto, tam, imagen, alto_imagen, pie_si)
    borde = (f' stroke="{ACENTO}" stroke-width="6"' if respuesta else f' stroke="{LINEA_PAPEL}" stroke-width="2"' if not oscuro else "")
    cuerpo = f'<g filter="url(#sombra)"><rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" rx="30" fill="{fondo}"{borde}/></g>'
    cuerpo += _avatar(x + pad + 36, y + pad + 36, 36, nombre, empresa)
    nx = x + pad + 86
    max_nombre = w - pad - 86 - pad
    sub = " · ".join(v for v in (red, cuando) if v)
    cuerpo += t(nx, y + pad + 30, ajusta(esc(nombre), 34, max_nombre, 800, 0), esc(nombre), tinta, 800, 0)
    if estrellas is not None:
        cuerpo += t(nx, y + pad + 70, 30, "★" * estrellas + "☆" * (5 - estrellas), "#f2a81d", 800, 2)
        if sub:
            cuerpo += t(nx + 190, y + pad + 68, ajusta(esc(sub), 26, max_nombre - 190, 500, 0), esc(sub), gris, 500, 0)
    elif sub:
        cuerpo += t(nx, y + pad + 68, ajusta(esc(sub), 27, max_nombre, 500, 0), esc(sub), gris, 500, 0)
    yy = y + pad + 76 + 16
    for li in _lineas(texto, w - 2 * pad, tam):
        txt = esc(li)
        for r in resalta:
            txt = txt.replace(esc(r), f'<tspan fill="#d6336c" font-weight="800">{esc(r)}</tspan>')
        yy += tam * 1.28
        cuerpo += t(x + pad, yy - tam * .28, tam, txt, tinta, 500, 0)
    if imagen:
        ih = alto_imagen or (w - 2 * pad) * imagen["alto"] / imagen["ancho"]
        clip = uid("bpcom")
        cuerpo += (f'<defs><clipPath id="{clip}"><rect x="{f(x + pad)}" y="{f(yy + 14)}" width="{f(w - 2 * pad)}" height="{f(ih)}" rx="20"/></clipPath></defs>'
                   f'<image href="{imagen["href"]}" x="{f(x + pad)}" y="{f(yy + 14)}" width="{f(w - 2 * pad)}" height="{f(ih)}" '
                   f'preserveAspectRatio="xMidYMid slice" clip-path="url(#{clip})"/>')
        yy += ih + 18
    if pie_si:
        cuerpo += _corazon(x + pad, yy + 16, 1.45, gris) + t(x + pad + 46, yy + 42, 30, esc(me_gusta), gris, 700, 0)
    cx, cy = x + w / 2, y + h / 2
    rot = f' transform="rotate({giro:g} {f(cx)} {f(cy)})"' if giro else ""
    return gi(ident, f'<g{rot}>{cuerpo}</g>')


@bloque("capturas", "pestaña de carpeta, número de caso, expediente, marca de serie, capítulo de una serie",
        "folder tab, case number, series label, episode number",
        lambda: pestana_serie(110, 700, "CASO", 7, ident="ps"), celda=(1, 1), origen="plantillas de fuentes (4-nov)")
def pestana_serie(x: float = 70, y: float = 214, rotulo: str = "CASO", numero: int | str = 1, color: str = ACENTO,
                  tinta: str = BLANCO, ident=None) -> str:
    """La pestaña de carpeta «CASO Nº 7» (4-nov-2026): la marca de la serie, en cada vídeo igual y en el mismo sitio, desde
    el fotograma 0: dice que hay más casos y da motivo para seguir la cuenta. Por encima de y=214 lo tapa la app. Ids:
    `ident` → `pop`/`entra_*`. Alto: 78 px."""
    txt = f"{rotulo} Nº {numero}"
    w = ancho(txt, 38, 800, 1) + 70
    cuerpo = (f'<g filter="url(#sombra)"><path d="M{f(x)},{f(y + 78)} V{f(y + 16)} a16,16 0 0 1 16,-16 H{f(x + w - 24)} '
              f'a16,16 0 0 1 14,9 L{f(x + w + 12)},{f(y + 78)} Z" fill="{color}"/></g>'
              + t(x + 30, y + 54, 38, esc(txt), tinta, 800, 1))
    return gi(ident, cuerpo)

