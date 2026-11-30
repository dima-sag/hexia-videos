"""Vuelos y chollos (31-oct-2026, plantilla de chollo: engine/production/plantillas/chollo.py). Valen para cualquier
vídeo de vuelos baratos:
  captura_vuelo     la captura del buscador como tarjeta: trozos recortados (la barra «Mejor opción» y la tarjeta del
                    vuelo, sin el anuncio de en medio), esquinas redondas, sombra, cabecera de navegador, el precio con
                    foco (lo demás se oscurece) y rodeado a mano
  captura_geom      dónde cae en el lienzo un punto de la captura (para la cámara y las flechas)
  circulo_mano      círculo hecho a mano, con la vuelta que se pasa (efecto `dibuja`)
  billete_vuelo     tarjeta de embarque con códigos, ciudades, horas, fecha, aerolínea y el precio grande
  etiqueta_salida   etiqueta de una salida con su fecha y su precio (la más barata, en amarillo con su cinta)
  mapa_rutas        mapa de las salidas al destino: tierra (path ya proyectado), arcos discontinuos que se dibujan,
                    aviones que los recorren, puntos, etiquetas en columna con su línea y el destino con su nombre
  coloca_etiquetas  reparte etiquetas en vertical sin que se pisen (el mapa lo usa solo)
  mapa_destinos     el contrario (1-nov): UN origen → varios destinos, arcos que salen a la vez, cada destino con su
                    etiqueta pegada (precio y fecha, la más barata en amarillo) colocada sin pisarse ni pisar lo prohibido
  mapa_red          varias salidas → varios destinos (1-nov): todos los aviones salen casi a la vez, cada uno con su
                    precio encima, y cada destino (etiqueta_red, sin caja) y cada salida con su nombre, sin pisarse
  etiqueta_destino  etiqueta compacta de un destino (nombre, fecha y precio) para mapa_destinos
  coloca_cerca      coloca etiquetas junto a su punto sin pisarse ni pisar zonas prohibidas (mapa_destinos la usa)
  mini_mapa         mapa redondo pequeño con la ruta origen → destino y el avión que llega (tramos de la lista)
  titular_precio    rótulo de gancho «DESDE MADRID» + «desde 31 €» ENORME + «ida y vuelta», con su caja
  precio_gigante    el precio ENORME con contorno para poner sobre vídeo («DESDE», número, €, «la ida»)
  rotulo_icono      icono + texto con contorno sobre vídeo (avión, calendario, reloj, pin, maleta, check)
Sobre vídeo, los textos van en blanco o amarillo con contorno marino (como a11), nunca con caja detrás; las tarjetas,
billetes y etiquetas son objetos dibujados (como el billete de bloques.billete_precio). Colores fijos de «vuelo de
noche» (marino, amarillo, coral, papel) porque van encima de vídeo real, no del fondo del estilo.
"""
from __future__ import annotations

import math
from functools import lru_cache
from pathlib import Path

from ._comun import bloque, esc, f, g, gi, t, uid
from .objetos import avion_cenital

NAVY, AMARILLO, BLANCO, CORAL = "#0b2236", "#ffd166", "#ffffff", "#ff5a3c"
PAPEL_V, TINTA_V, GRIS_V, LINEA_V = "#fffdf8", "#13254a", "#6b7a93", "#d9dee8"
BRICO = "font-family:Bricolage"
SOMBRA_TXT = "filter:drop-shadow(0 6px 16px rgba(0,0,0,.45))"
_FB = Path(__file__).resolve().parents[3] / "brands" / "_shared" / "fonts" / "BricolageGrotesque-Variable.ttf"


# ------------------------------------------------------------------------------------------------ texto Bricolage
@lru_cache(maxsize=64)
def _fuente_b(tam: int):
    from PIL import ImageFont
    fo = ImageFont.truetype(str(_FB), int(tam))
    try:   # como lo pinta Chromium: peso 800, tamaño óptico = tamaño en px, ancho normal
        ejes = []
        for a in fo.get_variation_axes():
            n = str(a.get("name", ""))
            lo, hi = a.get("minimum", 0), a.get("maximum", 0)
            ejes.append(800 if "eight" in n else min(max(tam, lo), hi) if "ptic" in n else
                        min(max(100, lo), hi) if "idth" in n else a.get("default", lo))
        fo.set_variation_by_axes(ejes)
    except Exception:  # noqa: BLE001
        pass
    return fo


def ancho_b(txt: str, tam: float, esp: float = 0.0) -> float:
    """px que mide un texto en Bricolage 800 (el de los rótulos sobre vídeo)."""
    return _fuente_b(int(tam)).getlength(str(txt)) + esp * max(0, len(str(txt)) - 1)


def ajusta_b(txt: str | list[str], tam: float, maximo: float, esp: float = -1.0, minimo: float = 24) -> int:
    lineas = [txt] if isinstance(txt, str) else list(txt)
    tam = int(tam)
    while tam > minimo and max(ancho_b(x, tam, esp) for x in lineas) * 1.03 > maximo:
        tam -= 2
    return tam


def tc(x: float, y: float, tam: float, txt: str, color: str = BLANCO, ancla: str = "start", esp: float = -1.0,
       ident=None, borde: str = NAVY, grosor: float | None = None, sombra: bool = True) -> str:
    """Texto en Bricolage con contorno marino (sobre vídeo: se lee sin caja detrás)."""
    cuerpo = t(x, y, round(tam), txt, color, 800, esp, ancla, extra=BRICO,
               contorno=(borde, round(grosor if grosor is not None else max(6, tam * .13))))
    return gi(ident, f'<g style="{SOMBRA_TXT}">{cuerpo}</g>' if sombra else cuerpo)


# ------------------------------------------------------------------------------------------------ círculo a mano
def circulo_d(cx: float, cy: float, rx: float, ry: float, vuelta: float = 1.16, giro: float = -6,
              semilla: int = 0) -> str:
    """El trazo del círculo a mano: empieza abajo a la izquierda, da `vuelta` vueltas y se pasa un poco hacia fuera."""
    n = 64
    a0 = math.radians(205 + semilla * 17 % 40)
    gr = math.radians(giro)
    pts = []
    for i in range(n + 1):
        u = i / n
        a = a0 - u * vuelta * 2 * math.pi          # sentido de las agujas del reloj en pantalla
        k = 1 + 0.045 * math.sin(3 * a + semilla) + 0.07 * u
        x, y = rx * k * math.cos(a), ry * k * math.sin(a)
        pts.append((cx + x * math.cos(gr) - y * math.sin(gr), cy + x * math.sin(gr) + y * math.cos(gr)))
    d = f"M{f(pts[0][0])},{f(pts[0][1])}"
    for (x1, y1), (x2, y2) in zip(pts[1:-1], pts[2:]):
        d += f" Q{f(x1)},{f(y1)} {f((x1 + x2) / 2)},{f((y1 + y2) / 2)}"
    return d + f" L{f(pts[-1][0])},{f(pts[-1][1])}"


@bloque("vuelos", "círculo a mano, rodear, marcar el precio, destacar, redondear, marcador",
        "hand-drawn circle, circle the price, highlight, mark, scribble circle",
        lambda: circulo_mano(540, 900, 230, 110, ident="circ"), origen="chollos (31-oct)")
def circulo_mano(cx: float, cy: float, rx: float, ry: float, ident=None, color: str = CORAL, grosor: float = 10,
                 giro: float = -6, vuelta: float = 1.16, semilla: int = 0) -> str:
    """Círculo hecho a mano alrededor de algo (el precio en una captura): una vuelta y un poco más, que se pasa hacia
    fuera, con sombra suave. Centro (cx, cy), radios rx/ry. Ids: `ident` → `dibuja` (se traza)."""
    d = circulo_d(cx, cy, rx, ry, vuelta, giro, semilla)
    return gi(ident, f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{f(grosor)}" stroke-linecap="round" '
                     f'stroke-linejoin="round" style="filter:drop-shadow(0 3px 5px rgba(0,0,0,.35))"/>')


# ------------------------------------------------------------------------------------------------ captura
_CAB = 66   # alto de la cabecera de navegador de la tarjeta


def captura_geom(x: float, y: float, w: float, trozos: list[dict], cabecera: bool = True, pad: float = 16,
                 hueco: float = 14, giro: float = 0) -> dict:
    """Medidas de captura_vuelo: {alto, trozos: [(X, Y, W, H, escala)], punto(k, px, py) → (X, Y) en el lienzo}.
    `trozos`: [{href, ancho, alto, caja: (x0, y0, x1, y1)}] en px de su imagen; todos salen al mismo ancho."""
    yy = y + (_CAB if cabecera else 0) + pad
    out = []
    for tr in trozos:
        x0, y0, x1, y1 = tr["caja"]
        s = (w - 2 * pad) / max(1, x1 - x0)
        h = (y1 - y0) * s
        out.append((x + pad, yy, w - 2 * pad, h, s))
        yy += h + hueco
    alto = yy - hueco + pad - y
    cx, cy = x + w / 2, y + alto / 2
    gr = math.radians(giro)

    def punto(k: int, px: float, py: float) -> tuple[float, float]:
        X, Y, _, _, s = out[k]
        x0, y0 = trozos[k]["caja"][:2]
        lx, ly = X + (px - x0) * s - cx, Y + (py - y0) * s - cy
        return cx + lx * math.cos(gr) - ly * math.sin(gr), cy + lx * math.sin(gr) + ly * math.cos(gr)
    return {"alto": alto, "trozos": out, "punto": punto, "centro": (cx, cy)}


def _cabecera(x: float, y: float, w: float, url: str, ruta: str, rx: float) -> str:
    """Barra de navegador (tres puntos, candado y la dirección) y, a la derecha, la ruta y la fecha de la búsqueda."""
    pill_w = min(330, 120 + len(url) * 13)
    cab = (f'<path d="M{f(x)},{f(y + _CAB)} V{f(y + rx)} a{f(rx)},{f(rx)} 0 0 1 {f(rx)},{f(-rx)} H{f(x + w - rx)} '
           f'a{f(rx)},{f(rx)} 0 0 1 {f(rx)},{f(rx)} V{f(y + _CAB)} Z" fill="#ffffff"/>'
           f'<line x1="{f(x)}" y1="{f(y + _CAB)}" x2="{f(x + w)}" y2="{f(y + _CAB)}" stroke="{LINEA_V}" stroke-width="2"/>')
    for i, c in enumerate(("#ff5f57", "#febc2e", "#28c840")):
        cab += f'<circle cx="{f(x + 32 + i * 26)}" cy="{f(y + _CAB / 2)}" r="8" fill="{c}"/>'
    px0 = x + 118
    cab += (f'<rect x="{f(px0)}" y="{f(y + 15)}" width="{f(pill_w)}" height="36" rx="18" fill="#eef1f6"/>'
            f'<g transform="translate({f(px0 + 22)} {f(y + 33)})" fill="none" stroke="{GRIS_V}" stroke-width="2.6">'
            f'<rect x="-7" y="-3" width="14" height="11" rx="2" fill="{GRIS_V}" stroke="none"/>'
            f'<path d="M-4.5,-3 v-4 a4.5,4.5 0 0 1 9,0 v4"/></g>'
            + t(px0 + 40, y + 42, 22, esc(url), GRIS_V, 600, 0))
    if ruta:
        cab += t(x + w - 26, y + 43, 25, esc(ruta), TINTA_V, 800, 0, "end")
    return cab


def _ficticia(x: float, y: float, w: float, h: float) -> str:
    """Resultado de búsqueda dibujado (solo para el catálogo, sin imagen): barra de opciones y una tarjeta de vuelo."""
    return (f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h * .3)}" rx="12" fill="#fff"/>'
            f'<rect x="{f(x)}" y="{f(y)}" width="{f(w * .27)}" height="{f(h * .3)}" rx="12" fill="{NAVY}"/>'
            + t(x + 18, y + h * .2, 30, "13 €", "#fff", 800, 0)
            + f'<rect x="{f(x)}" y="{f(y + h * .36)}" width="{f(w)}" height="{f(h * .64)}" rx="12" fill="#fff"/>'
            + t(x + w * .2, y + h * .72, 34, "17:05", TINTA_V, 600, 0) + t(x + w * .52, y + h * .72, 34, "21:45", TINTA_V, 600, 0)
            + t(x + w * .74, y + h * .66, 40, "13 €", TINTA_V, 800, 0)
            + f'<rect x="{f(x + w * .72)}" y="{f(y + h * .76)}" width="{f(w * .25)}" height="{f(h * .17)}" rx="8" fill="{NAVY}"/>')


@bloque("vuelos", "captura de skyscanner, captura del buscador, pantallazo, prueba del precio, precio rodeado, buscador de vuelos",
        "flight search screenshot, price proof, screenshot card, circled price, browser card",
        lambda: captura_vuelo(120, 700, 840, None, ruta="FUE → EDI · 24 dic", giro=-2, pref="cap"), celda=(2, 1),
        origen="chollos (31-oct)")
def captura_vuelo(x: float, y: float, w: float = 840, trozos: list[dict] | None = None,
                  precio: tuple[int, tuple[float, float, float, float]] | None = None, url: str = "skyscanner.es",
                  ruta: str = "", giro: float = 0, fondo: str = "#eff3f8", cabecera: bool = True, foco: bool = True,
                  color: str = CORAL, pref: str = "cap", ident=None, circulo: bool = True) -> str:
    """Captura del buscador como tarjeta (chollos, 31-oct-2026): los `trozos` de la(s) imagen(es) apilados al mismo
    ancho (p. ej. la barra «Mejor opción / Opción más barata» y la tarjeta del vuelo más barato, sin el anuncio de en
    medio), sobre el gris de la página (`fondo`), con esquinas redondas, sombra y una cabecera de navegador con `url` y
    la `ruta` («MAD → EDI · 12 dic»). `trozos`: [{href (data: URI o ruta), ancho, alto, caja: (x0, y0, x1, y1)}] en px
    de su imagen; sin trozos, un resultado dibujado (catálogo). `precio`: (k, (x0, y0, x1, y1)) = trozo y caja del
    precio en px de su imagen → foco y círculo. (x, y) = esquina de arriba a la izquierda; alto: captura_geom(...)["alto"].
    Ids: `ident` (la tarjeta) → `pop`/`entra_*`; `{pref}t{k}` (cada trozo) → `aparece`; `{pref}foco` (lo demás se
    oscurece) → `enciende`; `{pref}circ` (el círculo) → `dibuja`. `circulo=False`: el foco sin el círculo."""
    if not trozos:   # catálogo: un resultado dibujado
        trozos = [{"href": None, "ancho": 800, "alto": 300, "caja": (0, 0, 800, 300)}]
        precio = None
    G = captura_geom(x, y, w, trozos, cabecera, giro=0)
    alto, rx = G["alto"], 30
    cx, cy = G["centro"]
    clip = uid("bpcap")
    cuerpo = (f'<defs><clipPath id="{clip}"><rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(alto)}" rx="{rx}"/>'
              f'</clipPath></defs>'
              f'<g filter="url(#sombra)"><rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(alto)}" rx="{rx}" '
              f'fill="{fondo}"/></g><g clip-path="url(#{clip})">')
    for k, (tr, (X, Y, W, H, s)) in enumerate(zip(trozos, G["trozos"])):
        x0, y0, x1, y1 = tr["caja"]
        if tr.get("href"):
            img = (f'<svg x="{f(X)}" y="{f(Y)}" width="{f(W)}" height="{f(H)}" viewBox="{f(x0)} {f(y0)} {f(x1 - x0)} '
                   f'{f(y1 - y0)}" preserveAspectRatio="none"><image href="{tr["href"]}" x="0" y="0" '
                   f'width="{f(tr["ancho"])}" height="{f(tr["alto"])}" preserveAspectRatio="none"/></svg>')
        else:
            img = _ficticia(X, Y, W, H)
        cuerpo += gi(f"{pref}t{k}" if pref else None, img)
    if cabecera:
        cuerpo += _cabecera(x, y, w, url, ruta, rx)
    if precio:
        k, (px0, py0, px1, py1) = precio
        X0, Y0 = captura_geom(x, y, w, trozos, cabecera)["punto"](k, px0, py0)
        X1, Y1 = captura_geom(x, y, w, trozos, cabecera)["punto"](k, px1, py1)
        m = 22
        if foco:   # todo oscuro menos el precio (el agujero, con la regla evenodd)
            hx, hy, hw, hh = X0 - m, Y0 - m, X1 - X0 + 2 * m, Y1 - Y0 + 2 * m
            agujero = (f"M{f(hx + 14)},{f(hy)} H{f(hx + hw - 14)} a14,14 0 0 1 14,14 V{f(hy + hh - 14)} "
                       f"a14,14 0 0 1 -14,14 H{f(hx + 14)} a14,14 0 0 1 -14,-14 V{f(hy + 14)} a14,14 0 0 1 14,-14 Z")
            cuerpo += gi(f"{pref}foco" if pref else None,
                         f'<path d="M{f(x)},{f(y)} H{f(x + w)} V{f(y + alto)} H{f(x)} Z {agujero}" fill="{NAVY}" '
                         f'fill-opacity=".52" fill-rule="evenodd"/>')
        cuerpo += "</g>"
        pc_x, pc_y = (X0 + X1) / 2, (Y0 + Y1) / 2
        cuerpo += "" if not circulo else circulo_mano(pc_x, pc_y, (X1 - X0) / 2 + 40, (Y1 - Y0) / 2 + 30, f"{pref}circ" if pref else None, color,
                               9, -5)
    else:
        cuerpo += "</g>"
    rot = f' transform="rotate({giro:g} {f(cx)} {f(cy)})"' if giro else ""
    return gi(ident, f'<g{rot}>{cuerpo}</g>')


# ------------------------------------------------------------------------------------------------ billete
def _barras(x: float, y: float, w: float, h: float, color: str) -> str:
    out, xx, i = [], x, 0
    while xx < x + w:
        gw = (3, 6, 2, 4, 8, 3)[i % 6]
        out.append(f'<rect x="{f(xx)}" y="{f(y)}" width="{gw}" height="{f(h)}" fill="{color}"/>')
        xx += gw + (4, 3, 5, 3)[i % 4]
        i += 1
    return "".join(out)


@bloque("vuelos", "billete de avión, tarjeta de embarque con precio, vuelo barato, chollo, horario del vuelo, una salida",
        "boarding pass with price, flight ticket, cheap flight, flight times, deal ticket",
        lambda: billete_vuelo(90, 600, 900, "MAD", "EDI", "Madrid", "Edimburgo", "20:00", "21:55", "SÁB 12 DIC", "Ryanair",
                              "16 €", "la ida", True, giro=-2, pref="bv"), celda=(2, 1), origen="chollos (31-oct)")
def billete_vuelo(x: float, y: float, w: float = 900, origen: str = "MAD", destino: str = "EDI", ciudad_o: str = "",
                  ciudad_d: str = "", sale: str = "", llega: str = "", fecha: str = "", aerolinea: str = "",
                  precio: str = "16 €", cual: str = "la ida", directo: bool | None = True, giro: float = 0,
                  color_precio: str = CORAL, pref: str | None = "bv", ident=None) -> str:
    """Tarjeta de embarque de UNA salida con todo lo comprobado (chollos, 31-oct-2026): banda marina con «VUELO DIRECTO ·
    SOLO IDA» y la aerolínea, los códigos grandes con la línea discontinua y el avión, las ciudades, las horas de salida
    y llegada (tal cual las da la captura: hora local de cada aeropuerto), la fecha, código de barras y el PRECIO enorme
    con `cual` debajo. Lo que no se pase no sale (nada inventado). Alto = 0,711·w; (x, y) = esquina de arriba a la
    izquierda. Ids: `ident` → `pop`/`entra_*`; `{pref}linea` (la línea, máscara) → `dibuja`; `{pref}avion` → `ruta` con
    `ruta: {pref}lp`; `{pref}precio` → `late`."""
    s = w / 900
    W, H, hp, r = 900, 640, 408, 34
    p = pref or uid("bv")
    cab = " · ".join(x for x in ("VUELO DIRECTO" if directo else "VUELO", {"la ida": "SOLO IDA"}.get(cual, cual.upper()))
                     if x)
    forma = (f"M{r},0 H{W - r} a{r},{r} 0 0 1 {r},{r} V{hp - 26} a26,26 0 0 0 0,52 V{H - r} a{r},{r} 0 0 1 -{r},{r} "
             f"H{r} a{r},{r} 0 0 1 -{r},-{r} V{hp + 26} a26,26 0 0 0 0,-52 V{r} a{r},{r} 0 0 1 {r},-{r} Z")
    banda = f"M0,{r} a{r},{r} 0 0 1 {r},-{r} H{W - r} a{r},{r} 0 0 1 {r},{r} V100 H0 Z"
    tam_c = min(124, int(min((W - 330) / 2 / max(1, len(origen) * .62), (W - 330) / 2 / max(1, len(destino) * .62))))
    wo, wd = ancho_b(origen, tam_c, -3), ancho_b(destino, tam_c, -3)
    lx0, lx1, ly = 48 + wo + 34, W - 48 - wd - 34, 192
    linea_d = f"M{f(lx0)},{ly} H{f(lx1)}"
    mk = uid("bvm")
    cuerpo = (f'<path d="{forma}" fill="{PAPEL_V}"/><path d="{banda}" fill="{TINTA_V}"/>'
              + t(48, 64, 28, esc(cab), BLANCO, 800, 3)
              + (t(W - 48, 64, 28, esc(aerolinea.upper()), AMARILLO, 800, 3, "end") if aerolinea else "")
              + t(48, 240, tam_c, esc(origen), TINTA_V, 800, -3, extra=BRICO)
              + t(W - 48, 240, tam_c, esc(destino), TINTA_V, 800, -3, "end", extra=BRICO)
              + f'<defs><mask id="{mk}" maskUnits="userSpaceOnUse" x="-50" y="-50" width="{W + 100}" height="{H + 100}">'
              + f'<path id="{p}linea" d="{linea_d}" stroke="#fff" stroke-width="20" fill="none"/></mask></defs>'
              + f'<path d="{linea_d}" stroke="{GRIS_V}" stroke-width="5" stroke-dasharray="12 12" stroke-linecap="round" '
              f'fill="none" mask="url(#{mk})"/>'
              + f'<path id="{p}lp" d="M{f(lx0)},{ly} H{f(lx1 - 20)}" fill="none" stroke="none"/>'
              + gi(f"{p}avion", avion_cenital((lx0 + lx1) / 2, ly, .34, color=CORAL))
              + (t(48, 286, 30, esc(ciudad_o), GRIS_V, 700, 0) if ciudad_o else "")
              + (t(W - 48, 286, 30, esc(ciudad_d), GRIS_V, 700, 0, "end") if ciudad_d else "")
              + (t(48, 360, 60, esc(sale), TINTA_V, 800, -1) if sale else "")
              + (t(W - 48, 360, 60, esc(llega), TINTA_V, 800, -1, "end") if llega else "")
              + (t(W / 2, 352, 24, "SALIDA → LLEGADA", GRIS_V, 800, 2, "middle") if sale and llega else "")
              + f'<line x1="44" y1="{hp}" x2="{W - 44}" y2="{hp}" stroke="{LINEA_V}" stroke-width="4" stroke-dasharray="14 12"/>'
              + (t(48, 470, 24, "FECHA" if "→" not in fecha else "IDA → VUELTA", GRIS_V, 800, 3)
                 + t(48, 530, min(54, int(54 * 400 / max(400, ancho_b(fecha, 54, -1)))), esc(fecha), TINTA_V, 800, -1)
                 if fecha else "")
              + _barras(48, 562, 250, 44, TINTA_V))
    tam_p = min(190, int(190 * 470 / max(470, ancho_b(precio, 190, -6))))
    cuerpo += gi(f"{p}precio", t(W - 44, 560, tam_p, esc(precio), color_precio, 800, -6, "end", extra=BRICO)
                 + (t(W - 50, 610, 34, esc(cual), TINTA_V, 800, 0, "end") if cual else ""))
    return gi(ident, f'<g filter="url(#sombra)"><g transform="translate({f(x)} {f(y)}) rotate({giro:g} {W / 2 * s:g} '
                     f'{H / 2 * s:g}) scale({s:g})">{cuerpo}</g></g>')


# ------------------------------------------------------------------------------------------------ etiqueta de salida
ETQ_W, ETQ_H = 310, 112


@bloque("vuelos", "etiqueta de precio de vuelo, salida, aeropuerto de salida, precio por ciudad, el más barato",
        "departure price tag, price per city, origin airport label, cheapest flight label",
        lambda: etiqueta_salida(230, 760, "Fuerteventura", "13 €", "mié 24 dic", True)
        + etiqueta_salida(560, 760, "Madrid", "16 €", "sáb 12 dic"), origen="chollos (31-oct)")
def etiqueta_salida(x: float, y: float, nombre: str, precio: str, fecha: str = "", barato: bool = False,
                    w: float = ETQ_W, ident=None) -> str:
    """Etiqueta de una salida (310x112): la ciudad, su fecha y su precio; la más barata en amarillo con la cinta «EL MÁS
    BARATO». (x, y) = esquina de arriba a la izquierda. Ids: `ident` → `pop`/`late`."""
    h = ETQ_H
    fondo = AMARILLO if barato else PAPEL_V
    tam_p = min(54, int(54 * 120 / max(120, ancho_b(precio, 54, -2))))
    wp = ancho_b(precio, tam_p, -2)
    tam_n = 34
    while tam_n > 22 and ancho_b(nombre, tam_n, -1) > w - wp - 62:
        tam_n -= 2
    cuerpo = (f'<g filter="url(#sombra2)"><rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{h}" rx="22" fill="{fondo}"/></g>'
              f'<rect x="{f(x + 14)}" y="{f(y + 18)}" width="7" height="{h - 36}" rx="3.5" fill="{TINTA_V if barato else CORAL}"/>'
              + t(x + 36, y + (50 if fecha else 66), tam_n, esc(nombre), TINTA_V, 800, -1, extra=BRICO)
              + (t(x + 36, y + 88, 24, esc(fecha), TINTA_V if barato else GRIS_V, 700, 0) if fecha else "")
              + t(x + w - 20, y + 72, tam_p, esc(precio), TINTA_V, 800, -2, "end", extra=BRICO))
    if barato:
        txt = "EL MÁS BARATO"
        cw = 30 + len(txt) * 12.5
        cuerpo += (f'<rect x="{f(x + 24)}" y="{f(y - 17)}" width="{f(cw)}" height="34" rx="17" fill="{TINTA_V}"/>'
                   + t(x + 24 + cw / 2, y + 7, 19, txt, AMARILLO, 800, 2, "middle"))
    return gi(ident, cuerpo)


def coloca_etiquetas(ys: list[float], y_min: float, y_max: float, alto: float = ETQ_H, hueco: float = 26) -> list[float]:
    """y de arriba de cada etiqueta para que queden lo más cerca posible de su punto (`ys`: el centro deseado) sin
    pisarse y dentro de [y_min, y_max]."""
    orden = sorted(range(len(ys)), key=lambda i: ys[i])
    n = len(ys)
    paso = alto + hueco
    if n > 1 and (n - 1) * paso + alto > y_max - y_min:   # no caben con su hueco: más juntas
        paso = (y_max - y_min - alto) / (n - 1)
    pos = [ys[i] - alto / 2 for i in orden]
    for _ in range(40):   # separa las que se pisan, repartiendo el empujón entre las dos
        for j in range(1, n):
            if pos[j] < pos[j - 1] + paso:
                d = (pos[j - 1] + paso - pos[j]) / 2
                pos[j - 1] -= d
                pos[j] += d
    pos[0] = max(pos[0], y_min)                            # y dentro de [y_min, y_max] sin volver a pisarse
    for j in range(1, n):
        pos[j] = max(pos[j], pos[j - 1] + paso)
    pos[-1] = min(pos[-1], y_max - alto)
    for j in range(n - 2, -1, -1):
        pos[j] = min(pos[j], pos[j + 1] - paso)
    out = [0.0] * n
    for j, i in enumerate(orden):
        out[i] = pos[j]
    return out


# ------------------------------------------------------------------------------------------------ mapa de rutas
TEMAS_MAPA = {
    "noche": {"mar": ("#123a5e", "#0a2038"), "tierra": "#21507a", "borde": "#3d77a6", "reticula": "#ffffff",
              "arco": "#ffffff", "punto": "#ffffff", "texto": BLANCO, "contorno": NAVY},
    "dia": {"mar": ("#a8d8ec", "#7fc0de"), "tierra": "#f4ecd6", "borde": "#cdbf99", "reticula": "#1b4b6e",
            "arco": NAVY, "punto": NAVY, "texto": BLANCO, "contorno": NAVY},
    # carbón (1-nov, estilo `madrid`: noche urbana y rojo Madrid): gris casi negro y el origen en rojo
    "carbon": {"mar": ("#24242c", "#111116"), "tierra": "#3a3a46", "borde": "#5c5c6c", "reticula": "#ffffff",
               "arco": "#ffffff", "punto": "#ffffff", "texto": BLANCO, "contorno": NAVY, "origen": "#ef3340"},
}


def arco_d(x0: float, y0: float, x1: float, y1: float, curva: float = .2) -> str:
    """Arco de vuelo (cuadrática) de (x0, y0) a (x1, y1); `curva` > 0 lo comba a la izquierda del sentido de la marcha."""
    dx, dy = x1 - x0, y1 - y0
    cx, cy = (x0 + x1) / 2 + dy * curva, (y0 + y1) / 2 - dx * curva
    return f"M{f(x0)},{f(y0)} Q{f(cx)},{f(cy)} {f(x1)},{f(y1)}"


def _pin(x: float, y: float, color: str = AMARILLO, s: float = 1.0) -> str:
    """Chincheta de destino con la punta en (x, y)."""
    return (f'<g transform="translate({f(x)} {f(y)}) scale({s:g})" style="filter:drop-shadow(0 6px 10px rgba(0,0,0,.45))">'
            f'<path d="M0,0 C-10,-22 -34,-40 -34,-66 a34,34 0 1 1 68,0 C34,-40 10,-22 0,0 Z" fill="{color}" '
            f'stroke="{NAVY}" stroke-width="5"/><circle cx="0" cy="-66" r="13" fill="{NAVY}"/></g>')


def _ejemplo_mapa() -> str:
    sal = [{"nombre": "Madrid", "x": 470, "y": 1000, "precio": "16 €", "fecha": "sáb 12 dic"},
           {"nombre": "Sevilla", "x": 430, "y": 1110, "precio": "15 €", "fecha": "dom 14 dic"},
           {"nombre": "Fuerteventura", "x": 300, "y": 1360, "precio": "13 €", "fecha": "mié 24 dic", "barato": True}]
    return mapa_rutas({"nombre": "EDIMBURGO", "x": 640, "y": 560}, sal, pref="mr", etiquetas_x=40)


@bloque("vuelos", "mapa de rutas, vuelos desde varias ciudades, salidas, rutas de avión, arcos de vuelo, chollo, destino",
        "flight route map, departures, flight arcs, multiple origins, destination map, cheap flights",
        _ejemplo_mapa, celda=(1, 2), origen="chollos (31-oct)")
def mapa_rutas(destino: dict, salidas: list[dict], tierra: str = "", reticula: str = "", tema: str = "noche",
               etiquetas_x: float | None = None, y_min: float = 600, y_max: float = 1420, curva: float = .18,
               fondo: bool = True, pref: str = "mr", red: bool = False, aviones: bool = True) -> str:
    """Mapa de las salidas al destino (chollos, 31-oct-2026), en px del lienzo: `destino` = {nombre, x, y}; `salidas` =
    [{nombre, x, y, precio, fecha, barato}]; `tierra`/`reticula`: paths YA proyectados (la plantilla los saca de Natural
    Earth; sin ellos, solo mar y arcos). `tema`: noche | dia (TEMAS_MAPA). Etiquetas en columna en `etiquetas_x`
    (por defecto a la izquierda), cada una con su línea al punto, repartidas entre y_min e y_max sin pisarse.
    `fondo`: el mar a pantalla completa (sin él, va encima de lo que haya). `red` (1-nov): arcos, líneas y puntos en
    `{pref}red` y las etiquetas en `{pref}etq`, para quitarlos de golpe (`sale`) al final de un bucle; `aviones=False`,
    sin aviones.
    Ids: `{pref}a{k}` (máscara del arco) → `dibuja`; `{pref}p{k}` (su trazado) para `ruta`; `{pref}av{k}` (avión) →
    `ruta`, dentro de `{pref}avg{k}` → `aparece`/`sale`; `{pref}o{k}` (punto de salida) → `pop`; `{pref}l{k}` (línea a la
    etiqueta) → `dibuja`; `{pref}t{k}` (etiqueta) → `entra_izq`/`pop`; `{pref}d` (chincheta y nombre del destino) →
    `pop`; `{pref}dl` (aro del destino) → `late`."""
    T = TEMAS_MAPA.get(tema, TEMAS_MAPA["noche"])
    gid = uid("bpmar")
    out = [f'<defs><linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{T["mar"][0]}"/>'
           f'<stop offset="1" stop-color="{T["mar"][1]}"/></linearGradient></defs>']
    if fondo:
        out.append(f'<rect x="-400" y="-400" width="1880" height="2720" fill="url(#{gid})"/>')
    if reticula:
        out.append(f'<path d="{reticula}" fill="none" stroke="{T["reticula"]}" stroke-opacity=".08" stroke-width="2"/>')
    if tierra:
        out.append(f'<path d="{tierra}" fill="{T["tierra"]}" stroke="{T["borde"]}" stroke-width="2" stroke-linejoin="round"/>')
    dx, dy = destino["x"], destino["y"]
    mx = sum(s["x"] for s in salidas) / max(1, len(salidas))
    masc, arcos, aviones_s, puntos = [], [], [], []
    for k, s in enumerate(salidas):
        # se comban hacia fuera del grupo (abanico); con una sola salida, hacia el oeste
        lado = 1 if (s["x"] < mx or (len(salidas) == 1 and s["x"] <= dx)) else -1
        if s["y"] < dy:
            lado = -lado
        d = arco_d(s["x"], s["y"], dx, dy + 6, curva * lado)
        mk = uid("bpmrm")
        masc.append(f'<mask id="{mk}" maskUnits="userSpaceOnUse" x="-500" y="-500" width="2080" height="2920">'
                    f'<path id="{pref}a{k}" d="{d}" stroke="#fff" stroke-width="26" fill="none" stroke-linecap="round"/></mask>')
        arcos.append(f'<path d="{d}" fill="none" stroke="{T["arco"]}" stroke-width="6" stroke-dasharray="3 15" '
                     f'stroke-linecap="round" mask="url(#{mk})" style="filter:drop-shadow(0 2px 3px rgba(0,0,0,.35))"/>'
                     f'<path id="{pref}p{k}" d="{d}" fill="none" stroke="none"/>')
        aviones_s.append(g(f"{pref}avg{k}", gi(f"{pref}av{k}", avion_cenital(s["x"], s["y"], .3, color=AMARILLO))))
        puntos.append(gi(f"{pref}o{k}", f'<circle cx="{f(s["x"])}" cy="{f(s["y"])}" r="12" fill="{T["punto"]}" '
                                        f'stroke="{NAVY if T["punto"] != NAVY else BLANCO}" stroke-width="5"/>'))
    if red:
        out.append(f'<g id="{pref}red">')
    out.append("<defs>" + "".join(masc) + "</defs>" + "".join(arcos))
    # etiquetas en columna, con su línea al punto
    ex = 50 if etiquetas_x is None else etiquetas_x
    # todas del mismo ancho: el que pida la ciudad más larga (30-34 px) con su precio, entre 300 y 380
    ancho_etq = min(380, max(ETQ_W, max(ancho_b(s["nombre"], 32, -1) + ancho_b(s.get("precio", ""), 54, -2) + 92
                                        for s in salidas)))
    if etiquetas_x is not None and ex > 540:
        ex = min(ex, 940 - ancho_etq)
    ys = coloca_etiquetas([s["y"] for s in salidas], y_min, y_max)
    for k, (s, ty) in enumerate(zip(salidas, ys)):
        izq = ex + ancho_etq < s["x"]
        ax = ex + ancho_etq if izq else ex
        out.append(gi(f"{pref}l{k}", f'<path d="M{f(ax)},{f(ty + ETQ_H / 2)} L{f(s["x"])},{f(s["y"])}" fill="none" '
                                     f'stroke="{T["arco"]}" stroke-opacity=".75" stroke-width="3"/>'))
    out += puntos
    if red:
        out.append("</g>")
    # destino: aro que late, chincheta y nombre
    out.append(gi(f"{pref}dl", f'<circle cx="{f(dx)}" cy="{f(dy)}" r="34" fill="{AMARILLO}" fill-opacity=".22" '
                               f'stroke="{AMARILLO}" stroke-width="4"/>'))
    nom = destino.get("nombre", "")
    tam = ajusta_b(nom, 76, 520)
    der = dx < 560
    rot = tc(dx + 58 if der else dx - 58, dy - 30, tam, esc(nom), BLANCO, "start" if der else "end")
    out.append(gi(f"{pref}d", _pin(dx, dy + 4, AMARILLO, 1.05) + rot))
    if aviones:
        out += aviones_s
    if red:
        out.append(f'<g id="{pref}etq">')
    for k, (s, ty) in enumerate(zip(salidas, ys)):
        out.append(etiqueta_salida(ex, ty, s["nombre"], s.get("precio", ""), s.get("fecha", ""), bool(s.get("barato")),
                                   w=ancho_etq, ident=f"{pref}t{k}"))
    if red:
        out.append("</g>")
    return "".join(out)


# ------------------------------------------------------------------------------------------------ un origen → varios destinos
ETD_H = 96      # alto de etiqueta_destino con fecha; sin fecha (compacta), ETD_HC
ETD_HC = 64
ETD_CINTA = 18  # la del más barato lleva además su cinta, ETD_CINTA px por encima


def ancho_etiqueta(nombre: str, precio: str, fecha: str = "") -> float:
    """Ancho de etiqueta_destino para ese nombre y ese precio (con fecha, entre 236 y 400; compacta, desde 190)."""
    if fecha:
        return min(400.0, max(236.0, ancho_b(nombre, 31, -1) + ancho_b(precio, 50, -2) + 86))
    return min(380.0, max(190.0, ancho_b(nombre, 30, -1) + ancho_b(precio, 42, -2) + 74))


@bloque("vuelos", "etiqueta de destino, precio por destino, destino barato, ciudad y precio, el más barato",
        "destination price tag, price per destination, cheapest destination label",
        lambda: etiqueta_destino(200, 760, "Bolonia", "31 €", "vie 12 dic", True)
        + etiqueta_destino(560, 760, "Lisboa", "38 €", "sáb 13 dic"), origen="chollos (1-nov)")
def etiqueta_destino(x: float, y: float, nombre: str, precio: str, fecha: str = "", barato: bool = False,
                     w: float | None = None, ident=None) -> str:
    """Etiqueta de un destino: el nombre y el precio grande a la derecha y, si hay `fecha`, la fecha debajo del nombre
    (alto ETD_H = 96; sin fecha, compacta: ETD_HC = 64); la más barata en amarillo con la cinta «EL MÁS BARATO»
    (ETD_CINTA px por encima). (x, y) = esquina de arriba a la izquierda; `w` por defecto = ancho_etiqueta().
    Ids: `ident` → `pop`/`late`."""
    w = w or ancho_etiqueta(nombre, precio, fecha)
    h = ETD_H if fecha else ETD_HC
    fondo = AMARILLO if barato else PAPEL_V
    tam_p = 50 if fecha else 42
    wp = ancho_b(precio, tam_p, -2)
    tam_n = 31 if fecha else 30
    while tam_n > 20 and ancho_b(nombre, tam_n, -1) > w - wp - (64 if fecha else 56):
        tam_n -= 1
    cuerpo = (f'<g filter="url(#sombra2)"><rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{h}" rx="{20 if fecha else 18}" '
              f'fill="{fondo}"/></g>'
              f'<rect x="{f(x + 13)}" y="{f(y + (17 if fecha else 14))}" width="7" height="{h - (34 if fecha else 28)}" '
              f'rx="3.5" fill="{TINTA_V if barato else CORAL}"/>'
              + t(x + 32, y + (44 if fecha else 43), tam_n, esc(nombre), TINTA_V, 800, -1, extra=BRICO)
              + (t(x + 32, y + 77, 21, esc(fecha), TINTA_V if barato else GRIS_V, 700, 0) if fecha else "")
              + t(x + w - 16, y + (66 if fecha else 47), tam_p, esc(precio), TINTA_V, 800, -2, "end", extra=BRICO))
    if barato:
        txt = "EL MÁS BARATO"
        cw = 28 + len(txt) * 11.5
        cuerpo += (f'<rect x="{f(x + 22)}" y="{f(y - ETD_CINTA)}" width="{f(cw)}" height="32" rx="16" fill="{TINTA_V}"/>'
                   + t(x + 22 + cw / 2, y + 4, 17, txt, AMARILLO, 800, 2, "middle"))
    return gi(ident, cuerpo)


def _solapa(a, b, m: float = 0.0) -> bool:
    return a[0] < b[2] + m and b[0] < a[2] + m and a[1] < b[3] + m and b[1] < a[3] + m


def coloca_cerca(puntos: list[tuple[float, float]], tams: list[tuple[float, float, float]],
                 caja: tuple[float, float, float, float], prohibidas: list | tuple = (), muestras: list | tuple = (),
                 seps: tuple[float, ...] = (26, 78, 140, 210), hueco: float = 12, max_nodos: int = 80000):
    """Dónde va la etiqueta de cada punto para quedar pegada a él sin pisar otra etiqueta (con `hueco`), ni las zonas
    `prohibidas` [(x0, y0, x1, y1)] (titular, mascota, el rótulo del origen), ni otro punto, y sin salirse de `caja`.
    `tams`: (ancho, alto, lo que sobresale por arriba) de cada etiqueta; `muestras`: puntos de los arcos (pisarlos cuesta
    un poco). Prueba 8 lados a varias distancias (`seps`; las lejanas, con su línea al punto, para ciudades muy juntas
    como Nápoles, Bolonia y Catania) y se queda con la combinación más barata (búsqueda con poda).
    Devuelve [(x, y)] (esquina de arriba a la izquierda) o None si no hay forma."""
    lados = (("E", 0.0), ("W", .5), ("NE", .9), ("SE", .9), ("NW", 1.2), ("SW", 1.2), ("N", 1.0), ("S", 1.0))
    cands: list[list] = []
    for k, ((px, py), (w, h, sobre)) in enumerate(zip(puntos, tams)):
        lista = []
        for j, sep in enumerate(seps):
            d = sep * .7
            for lado, coste in lados:
                x, y = {"E": (px + sep, py - h / 2), "W": (px - sep - w, py - h / 2), "N": (px - w / 2, py - sep - h),
                        "S": (px - w / 2, py + sep + sobre), "NE": (px + d, py - d - h), "NW": (px - d - w, py - d - h),
                        "SE": (px + d, py + d + sobre), "SW": (px - d - w, py + d + sobre)}[lado]
                r = (x, y - sobre, x + w, y + h)
                if r[0] < caja[0] or r[1] < caja[1] or r[2] > caja[2] or r[3] > caja[3]:
                    continue
                if any(_solapa(r, z) for z in prohibidas):
                    continue
                if any(i != k and _solapa(r, (qx - 16, qy - 16, qx + 16, qy + 16)) for i, (qx, qy) in enumerate(puntos)):
                    continue
                pisa = sum(1 for mx, my in muestras if r[0] - 4 <= mx <= r[2] + 4 and r[1] - 4 <= my <= r[3] + 4)
                lista.append((coste + 2.2 * j + .3 * pisa, (x, y), r))
        lista.sort(key=lambda c: c[0])
        cands.append(lista)
    if any(not c for c in cands):
        return None
    n = len(puntos)
    orden = sorted(range(n), key=lambda i: len(cands[i]))
    mejor: list = [math.inf, None]
    puesto: list = [None] * n
    nodos = [0]

    def busca(i: int, coste: float) -> None:
        if nodos[0] > max_nodos:
            return
        if i == n:
            mejor[0], mejor[1] = coste, [p[0] for p in puesto]
            return
        k = orden[i]
        for c, pos, r in cands[k]:
            nodos[0] += 1
            if coste + c >= mejor[0]:
                break
            if any(p is not None and _solapa(r, p[1], hueco) for p in puesto):
                continue
            puesto[k] = (pos, r)
            busca(i + 1, coste + c)
            puesto[k] = None
    busca(0, 0.0)
    return mejor[1]


def _rotulo_origen(ox: float, oy: float, nombre: str, dirs: list[tuple[float, float]], caja, prohibidas,
                   tam: float = 46) -> tuple[float, float, str, tuple]:
    """Dónde va el nombre del origen: en el lado contrario a donde salen los vuelos. (x, y, ancla, caja)."""
    mx = sum(d[0] for d in dirs) / max(1, len(dirs))
    my = sum(d[1] for d in dirs) / max(1, len(dirs))
    w = ancho_b(nombre, tam, -1)
    hh = tam * .8
    opciones = [(-1, 0, (ox - 30, oy + hh / 2, "end")), (1, 0, (ox + 30, oy + hh / 2, "start")),
                (0, 1, (ox, oy + 38 + hh, "middle")), (0, -1, (ox, oy - 34, "middle"))]
    mejor = None
    for ux, uy, (x, y, an) in opciones:
        x0 = x - w if an == "end" else x - w / 2 if an == "middle" else x
        r = (x0 - 8, y - hh - 6, x0 + w + 8, y + 12)
        fuera = r[0] < caja[0] or r[1] < caja[1] or r[2] > caja[2] or r[3] > caja[3]
        coste = ux * mx + uy * my + (1e5 if fuera else 0) + (1e4 if any(_solapa(r, z) for z in prohibidas) else 0)
        coste += 1e3 * sum(1 for dx, dy in dirs if r[0] <= ox + dx <= r[2] and r[1] <= oy + dy <= r[3])
        if mejor is None or coste < mejor[0]:
            mejor = (coste, (x, y, an, r))
    return mejor[1]


def _arco_lista(ox: float, oy: float, dx: float, dy: float, curva: float) -> str:
    """Arco de origen a destino que se comba hacia el norte (como las rutas largas en un mapa plano)."""
    return arco_d(ox, oy, dx, dy, curva if dx >= ox else -curva)


def muestras_arcos(origen: dict, destinos: list[dict], curva: float = .16, n: int = 18) -> list[tuple[float, float]]:
    """Puntos de los arcos de mapa_destinos (para que las etiquetas no los pisen)."""
    out = []
    ox, oy = origen["x"], origen["y"]
    for d in destinos:
        ddx, ddy = d["x"] - ox, d["y"] - oy
        c = curva if d["x"] >= ox else -curva
        cx, cy = (ox + d["x"]) / 2 + ddy * c, (oy + d["y"]) / 2 - ddx * c
        for i in range(2, n - 1):
            u = i / n
            out.append(((1 - u) ** 2 * ox + 2 * u * (1 - u) * cx + u * u * d["x"],
                        (1 - u) ** 2 * oy + 2 * u * (1 - u) * cy + u * u * d["y"]))
    return out


def _ejemplo_destinos() -> str:
    dest = [{"nombre": "Lisboa", "x": 250, "y": 1080, "precio": "38 €", "fecha": "sáb 13 dic"},
            {"nombre": "Bolonia", "x": 760, "y": 760, "precio": "31 €", "fecha": "vie 12 dic", "barato": True},
            {"nombre": "Londres", "x": 470, "y": 520, "precio": "42 €", "fecha": "jue 11 dic"}]
    return mapa_destinos({"nombre": "MADRID", "x": 420, "y": 1100}, dest, caja=(40, 420, 1040, 1400), pref="md")


@bloque("vuelos", "mapa de destinos, vuelos desde una ciudad, escapadas, varios destinos, arcos de vuelo, chollos",
        "destinations map, flights from one city, getaways, multiple destinations, flight arcs",
        _ejemplo_destinos, celda=(1, 2), origen="chollos (1-nov)")
def mapa_destinos(origen: dict, destinos: list[dict], tierra: str = "", reticula: str = "", tema: str = "noche",
                  caja: tuple[float, float, float, float] = (40, 480, 940, 1415), prohibidas: list | tuple = (),
                  curva: float = .16, fondo: bool = True, aviones: bool = True, pref: str = "md",
                  posiciones: list[tuple[float, float]] | None = None) -> str:
    """Mapa de UN origen a varios destinos (chollos en lista, 1-nov-2026), en px del lienzo: `origen` = {nombre, x, y};
    `destinos` = [{nombre, x, y, precio, fecha, barato}]; `tierra`/`reticula` ya proyectados (sin ellos, mar y arcos).
    `tema`: noche | dia | carbon. Arcos que salen todos del origen combados hacia el norte; cada destino con su punto y su
    etiqueta_destino PEGADA (coloca_cerca: sin pisarse, dentro de `caja` y fuera de las `prohibidas`, p. ej. el titular
    y la mascota; `posiciones` las da ya hechas). ValueError si las etiquetas no caben.
    Ids: `{pref}red` (arcos, líneas y puntos) y `{pref}etq` (etiquetas) → `sale` (fin del bucle); `{pref}a{k}` (máscara
    del arco) → `dibuja`; `{pref}p{k}` (trazado) para `ruta`; `{pref}av{k}` (avión) → `ruta`, dentro de `{pref}avg{k}`
    → `aparece`/`sale`, todos en `{pref}avs`; `{pref}o{k}` (punto) → `pop`; `{pref}l{k}` (línea) → `dibuja`;
    `{pref}t{k}` (etiqueta) → `pop`/`late`; `{pref}O` (origen) y `{pref}Ol` (su aro) → `late`."""
    T = TEMAS_MAPA.get(tema, TEMAS_MAPA["noche"])
    gid = uid("bpmar")
    ox, oy = origen["x"], origen["y"]
    col_o = T.get("origen", AMARILLO)
    if posiciones is None:
        posiciones = posiciones_destinos(origen, destinos, caja, prohibidas, curva)
        if posiciones is None:
            raise ValueError("mapa_destinos: las etiquetas no caben sin pisarse (achica el mapa o quita prohibidas)")
    rx, ry, ran, _ = _rotulo_origen(ox, oy, origen.get("nombre", ""), [(d["x"] - ox, d["y"] - oy) for d in destinos],
                                    caja, prohibidas)
    out = [f'<defs><linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{T["mar"][0]}"/>'
           f'<stop offset="1" stop-color="{T["mar"][1]}"/></linearGradient>'
           f'<radialGradient id="{gid}h"><stop offset="0" stop-color="{col_o}" stop-opacity=".55"/>'
           f'<stop offset="1" stop-color="{col_o}" stop-opacity="0"/></radialGradient></defs>']
    if fondo:
        out.append(f'<rect x="-400" y="-400" width="1880" height="2720" fill="url(#{gid})"/>')
    if reticula:
        out.append(f'<path d="{reticula}" fill="none" stroke="{T["reticula"]}" stroke-opacity=".08" stroke-width="2"/>')
    if tierra:
        out.append(f'<path d="{tierra}" fill="{T["tierra"]}" stroke="{T["borde"]}" stroke-width="2" stroke-linejoin="round"/>')
    out.append(f'<circle cx="{f(ox)}" cy="{f(oy)}" r="120" fill="url(#{gid}h)"/>')
    masc, arcos, aviones_s, puntos, lineas, etqs = [], [], [], [], [], []
    for k, d in enumerate(destinos):
        dd = _arco_lista(ox, oy, d["x"], d["y"], curva)
        mk = uid("bpmdm")
        masc.append(f'<mask id="{mk}" maskUnits="userSpaceOnUse" x="-500" y="-500" width="2080" height="2920">'
                    f'<path id="{pref}a{k}" d="{dd}" stroke="#fff" stroke-width="26" fill="none" stroke-linecap="round"/></mask>')
        arcos.append(f'<path d="{dd}" fill="none" stroke="{T["arco"]}" stroke-width="6" stroke-dasharray="3 15" '
                     f'stroke-linecap="round" mask="url(#{mk})" style="filter:drop-shadow(0 2px 3px rgba(0,0,0,.35))"/>'
                     f'<path id="{pref}p{k}" d="{dd}" fill="none" stroke="none"/>')
        aviones_s.append(g(f"{pref}avg{k}", gi(f"{pref}av{k}", avion_cenital(ox, oy, .3, color=AMARILLO))))
        barato = bool(d.get("barato"))
        puntos.append(gi(f"{pref}o{k}", f'<circle cx="{f(d["x"])}" cy="{f(d["y"])}" r="12" '
                                        f'fill="{AMARILLO if barato else T["punto"]}" '
                                        f'stroke="{NAVY if T["punto"] != NAVY or barato else BLANCO}" stroke-width="5"/>'))
        w = ancho_etiqueta(d["nombre"], d.get("precio", ""), d.get("fecha", ""))
        x, y = posiciones[k]
        # la línea va del punto al borde más cercano de la etiqueta
        lx = min(max(d["x"], x), x + w)
        ly = min(max(d["y"], y), y + (ETD_H if d.get("fecha") else ETD_HC))
        if math.hypot(lx - d["x"], ly - d["y"]) > 14:
            lineas.append(gi(f"{pref}l{k}", f'<path d="M{f(d["x"])},{f(d["y"])} L{f(lx)},{f(ly)}" fill="none" '
                                            f'stroke="{T["arco"]}" stroke-opacity=".8" stroke-width="3"/>'))
        else:
            lineas.append(g(f"{pref}l{k}", ""))
        etqs.append(etiqueta_destino(x, y, d["nombre"], d.get("precio", ""), d.get("fecha", ""), barato, w,
                                     ident=f"{pref}t{k}"))
    out.append(f'<g id="{pref}red"><defs>' + "".join(masc) + "</defs>" + "".join(arcos) + "".join(lineas)
               + "".join(puntos) + "</g>")
    if aviones:
        out.append(g(f"{pref}avs", "".join(aviones_s)))
    out.append(g(f"{pref}etq", "".join(etqs)))
    # el origen encima de todo: aro que late, punto y nombre
    out.append(g(f"{pref}O", gi(f"{pref}Ol", f'<circle cx="{f(ox)}" cy="{f(oy)}" r="30" fill="{col_o}" fill-opacity=".25" '
                                               f'stroke="{col_o}" stroke-width="5"/>')
                 + f'<circle cx="{f(ox)}" cy="{f(oy)}" r="15" fill="{col_o}" stroke="{NAVY}" stroke-width="5"/>'
                 + tc(rx, ry, 46, esc(origen.get("nombre", "")), BLANCO, ran, -1)))
    return "".join(out)


def posiciones_destinos(origen: dict, destinos: list[dict], caja=(40, 480, 940, 1415), prohibidas=(),
                        curva: float = .16) -> list[tuple[float, float]] | None:
    """Las posiciones de las etiquetas de mapa_destinos (None si no caben): para probar encuadres antes de dibujar."""
    ox, oy = origen["x"], origen["y"]
    _, _, _, r_o = _rotulo_origen(ox, oy, origen.get("nombre", ""), [(d["x"] - ox, d["y"] - oy) for d in destinos],
                                  caja, prohibidas)
    tams = [(ancho_etiqueta(d["nombre"], d.get("precio", ""), d.get("fecha", "")),
             ETD_H if d.get("fecha") else ETD_HC, ETD_CINTA if d.get("barato") else 0)
            for d in destinos]
    prohib = list(prohibidas) + [r_o, (ox - 34, oy - 34, ox + 34, oy + 34)]
    return coloca_cerca([(d["x"], d["y"]) for d in destinos], tams, caja, prohib,
                        muestras_arcos(origen, destinos, curva))


# ------------------------------------------------------------------------------------------------ varias salidas → varios destinos
NOM_O = 30      # alto de letra del nombre de cada salida en mapa_red
C_SUBE = 40     # el precio de cada ruta vuela tantos px por encima de su avión


def _alto_nombre() -> float:
    return NOM_O * .78 + 8


ER_N, ER_P, ER_D = 30, 40, 22    # etiqueta_red: nombre, precio y «desde»
ER_H = round(ER_N * .78 + 10 + ER_P * .78 + 8)


def ancho_etiqueta_red(nombre: str, precio: str, desde: bool = False) -> float:
    return max(ancho_b(nombre, ER_N, -1), (ancho_b("desde", ER_D) + 8 if desde else 0) + ancho_b(precio, ER_P, -2)) + 10


def etiqueta_red(x: float, y: float, nombre: str, precio: str, desde: bool = False, barato: bool = False,
                 ident=None) -> str:
    """Etiqueta de un destino en mapa_red, sin caja (cabe más en un mapa lleno): el nombre en blanco y debajo «desde» y
    el precio en amarillo, con contorno; la más barata, todo en amarillo. (x, y) = arriba a la izquierda; alto ER_H."""
    yn = y + ER_N * .78 + 4
    yp = yn + 10 + ER_P * .78
    cuerpo = tc(x + 4, yn, ER_N, esc(nombre), AMARILLO if barato else BLANCO, "start", -1, grosor=7)
    xp = x + 4
    if desde:
        cuerpo += tc(xp, yp - 2, ER_D, "desde", BLANCO, "start", 0, grosor=5)
        xp += ancho_b("desde", ER_D) + 8
    cuerpo += tc(xp, yp, ER_P, esc(precio), AMARILLO, "start", -2, grosor=8)
    return gi(ident, cuerpo)


def muestras_red(origenes: list[dict], destinos: list[dict], rutas: list[dict], curva: float = .16,
                 n: int = 14) -> list[tuple[float, float]]:
    """Puntos de los arcos de mapa_red (para que las etiquetas no los pisen)."""
    out: list[tuple[float, float]] = []
    for r in rutas:
        out += muestras_arcos(origenes[r["o"]], [destinos[r["d"]]], curva, n)
    return out


def posiciones_red(origenes: list[dict], destinos: list[dict], rutas: list[dict], caja=(40, 480, 940, 1415),
                   prohibidas=(), curva: float = .16, max_nodos: int = 60000) -> list[tuple[float, float]] | None:
    """Dónde van las etiquetas de mapa_red: primero las de los destinos y detrás los nombres de las salidas, sin
    pisarse (coloca_cerca). Los nombres van PEGADOS a su punto (no llevan línea: lejos, despistan) y se colocan antes;
    las etiquetas de los destinos pueden irse más lejos, con su línea. None si no caben."""
    muestras = muestras_red(origenes, destinos, rutas, curva)
    caja_p = lambda x, y: (x - 16, y - 16, x + 16, y + 16)  # noqa: E731
    p_o = coloca_cerca([(o["x"], o["y"]) for o in origenes],
                       [(ancho_b(o["nombre"], NOM_O, -1) + 8, _alto_nombre(), 0) for o in origenes], caja,
                       list(prohibidas) + [caja_p(d["x"], d["y"]) for d in destinos], muestras, seps=(24, 36, 52),
                       hueco=6, max_nodos=max_nodos)
    if p_o is None:
        return None
    nombres = [(x, y, x + ancho_b(o["nombre"], NOM_O, -1) + 8, y + _alto_nombre()) for o, (x, y) in zip(origenes, p_o)]
    p_d = coloca_cerca([(d["x"], d["y"]) for d in destinos],
                       [(ancho_etiqueta_red(d["nombre"], d.get("precio", ""), bool(d.get("desde"))), ER_H, 0)
                        for d in destinos], caja,
                       list(prohibidas) + nombres + [caja_p(o["x"], o["y"]) for o in origenes], muestras,
                       seps=(22, 70, 130, 200), max_nodos=max_nodos)
    return None if p_d is None else p_d + p_o


def _ejemplo_red() -> str:
    org = [{"nombre": "Madrid", "x": 330, "y": 1180}, {"nombre": "Barcelona", "x": 520, "y": 1110},
           {"nombre": "Sevilla", "x": 230, "y": 1300}]
    dst = [{"nombre": "Bristol", "x": 280, "y": 640, "precio": "30 €", "barato": True, "desde": True},
           {"nombre": "Nápoles", "x": 860, "y": 1120, "precio": "38 €", "desde": True},
           {"nombre": "Marsella", "x": 610, "y": 960, "precio": "40 €"}]
    rut = [{"o": 0, "d": 0, "precio": "44 €"}, {"o": 1, "d": 0, "precio": "30 €"}, {"o": 0, "d": 1, "precio": "38 €"},
           {"o": 1, "d": 1, "precio": "42 €"}, {"o": 2, "d": 2, "precio": "40 €"}, {"o": 2, "d": 1, "precio": "47 €"}]
    return mapa_red(org, dst, rut, caja=(40, 420, 1040, 1400), pref="mn")


@bloque("vuelos", "red de vuelos, varias ciudades a varios destinos, chollos desde toda España, aviones a la vez con precio, "
        "mapa de rutas múltiple", "flight network map, many origins to many destinations, planes with prices, cheap flights "
        "from every city", _ejemplo_red, celda=(1, 2), origen="chollos (1-nov)")
def mapa_red(origenes: list[dict], destinos: list[dict], rutas: list[dict], tierra: str = "", reticula: str = "",
             tema: str = "noche", caja: tuple[float, float, float, float] = (40, 480, 940, 1415),
             prohibidas: list | tuple = (), curva: float = .16, fondo: bool = True, aviones: bool = True,
             precios: bool = True, pref: str = "mn", posiciones: list[tuple[float, float]] | None = None) -> str:
    """Mapa de VARIAS salidas a VARIOS destinos (chollos «desde toda España», 1-nov-2026; el autor: «varios aviones saliendo
    al mismo tiempo con los precios en el mapa»), en px del lienzo: `origenes` = [{nombre, x, y}]; `destinos` =
    [{nombre, x, y, precio, barato, desde}]; `rutas` = [{o, d, precio}] (índices en las dos listas). Cada ruta, su arco
    combado al norte, su avión y, con `precios`, su precio volando C_SUBE px por encima del avión. Cada destino con su
    etiqueta_red pegada y cada salida con su nombre, colocados sin pisarse (posiciones_red; `posiciones` = las de
    los destinos y detrás las de las salidas, ya hechas). ValueError si no caben.
    Ids: `{pref}red` (arcos, líneas y puntos de destino) y `{pref}etq` (etiquetas) → `sale` (fin del bucle); por ruta r:
    `{pref}a{r}` (máscara del arco) → `dibuja`, `{pref}p{r}` (trazado) y `{pref}q{r}` (el del precio) para `ruta`,
    `{pref}av{r}` (avión) → `ruta` dentro de `{pref}avg{r}` → `aparece`/`sale`, `{pref}c{r}` (precio) → `ruta` dentro de
    `{pref}cg{r}` → `aparece`/`sale`; por destino k: `{pref}o{k}` (punto) → `pop`, `{pref}l{k}` (línea) → `dibuja`,
    `{pref}t{k}` (etiqueta) → `pop`/`late`; por salida i: `{pref}Ol{i}` (aro) → `late`; los nombres, en `{pref}nom`."""
    T = TEMAS_MAPA.get(tema, TEMAS_MAPA["noche"])
    gid = uid("bpmar")
    col_o = T.get("origen", AMARILLO)
    if posiciones is None:
        posiciones = posiciones_red(origenes, destinos, rutas, caja, prohibidas, curva)
        if posiciones is None:
            raise ValueError("mapa_red: las etiquetas no caben sin pisarse (achica el mapa o quita destinos)")
    nd = len(destinos)
    pos_d, pos_o = posiciones[:nd], posiciones[nd:]
    out = [f'<defs><linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{T["mar"][0]}"/>'
           f'<stop offset="1" stop-color="{T["mar"][1]}"/></linearGradient>'
           f'<radialGradient id="{gid}h"><stop offset="0" stop-color="{col_o}" stop-opacity=".45"/>'
           f'<stop offset="1" stop-color="{col_o}" stop-opacity="0"/></radialGradient></defs>']
    if fondo:
        out.append(f'<rect x="-400" y="-400" width="1880" height="2720" fill="url(#{gid})"/>')
    if reticula:
        out.append(f'<path d="{reticula}" fill="none" stroke="{T["reticula"]}" stroke-opacity=".08" stroke-width="2"/>')
    if tierra:
        out.append(f'<path d="{tierra}" fill="{T["tierra"]}" stroke="{T["borde"]}" stroke-width="2" stroke-linejoin="round"/>')
    out += [f'<circle cx="{f(o["x"])}" cy="{f(o["y"])}" r="62" fill="url(#{gid}h)"/>' for o in origenes]
    masc, arcos, avs, chips = [], [], [], []
    for r, ru in enumerate(rutas):
        o, d = origenes[ru["o"]], destinos[ru["d"]]
        dd = _arco_lista(o["x"], o["y"], d["x"], d["y"], curva)
        mk = uid("bpmnm")
        masc.append(f'<mask id="{mk}" maskUnits="userSpaceOnUse" x="-500" y="-500" width="2080" height="2920">'
                    f'<path id="{pref}a{r}" d="{dd}" stroke="#fff" stroke-width="22" fill="none" stroke-linecap="round"/></mask>')
        arcos.append(f'<path d="{dd}" fill="none" stroke="{T["arco"]}" stroke-width="5" stroke-dasharray="3 13" '
                     f'stroke-linecap="round" stroke-opacity=".85" mask="url(#{mk})" '
                     f'style="filter:drop-shadow(0 2px 3px rgba(0,0,0,.35))"/><path id="{pref}p{r}" d="{dd}" fill="none" stroke="none"/>')
        avs.append(g(f"{pref}avg{r}", gi(f"{pref}av{r}", avion_cenital(o["x"], o["y"], .24, color=AMARILLO))))
        if precios and ru.get("precio"):
            qq = _arco_lista(o["x"], o["y"] - C_SUBE, d["x"], d["y"] - C_SUBE, curva)
            arcos.append(f'<path id="{pref}q{r}" d="{qq}" fill="none" stroke="none"/>')
            chips.append(g(f"{pref}cg{r}", gi(f"{pref}c{r}", tc(o["x"], o["y"] - C_SUBE + 11, 32, esc(ru["precio"]),
                                                                  AMARILLO, "middle", -1, grosor=7))))
    puntos, lineas, etqs = [], [], []
    for k, (d, (x, y)) in enumerate(zip(destinos, pos_d)):
        barato = bool(d.get("barato"))
        puntos.append(gi(f"{pref}o{k}", f'<circle cx="{f(d["x"])}" cy="{f(d["y"])}" r="11" '
                                        f'fill="{AMARILLO if barato else T["punto"]}" '
                                        f'stroke="{NAVY if T["punto"] != NAVY or barato else BLANCO}" stroke-width="5"/>'))
        w = ancho_etiqueta_red(d["nombre"], d.get("precio", ""), bool(d.get("desde")))
        lx, ly = min(max(d["x"], x), x + w), min(max(d["y"], y), y + ER_H)
        if math.hypot(lx - d["x"], ly - d["y"]) > 30:
            lineas.append(gi(f"{pref}l{k}", f'<path d="M{f(d["x"])},{f(d["y"])} L{f(lx)},{f(ly)}" fill="none" '
                                            f'stroke="{T["arco"]}" stroke-opacity=".8" stroke-width="3"/>'))
        else:
            lineas.append(g(f"{pref}l{k}", ""))
        etqs.append(etiqueta_red(x, y, d["nombre"], d.get("precio", ""), bool(d.get("desde")), barato,
                                 ident=f"{pref}t{k}"))
    out.append(f'<g id="{pref}red"><defs>' + "".join(masc) + "</defs>" + "".join(arcos) + "".join(lineas)
               + "".join(puntos) + "</g>")
    if aviones:
        out.append(g(f"{pref}avs", "".join(avs)) + g(f"{pref}cs", "".join(chips)))
    out.append(g(f"{pref}etq", "".join(etqs)))
    # las salidas encima de todo: aro que late, punto y nombre (pegado al punto, sin pisar nada)
    marcas, nombres = [], []
    for i, (o, (x, y)) in enumerate(zip(origenes, pos_o)):
        marcas.append(gi(f"{pref}Ol{i}", f'<circle cx="{f(o["x"])}" cy="{f(o["y"])}" r="22" fill="{col_o}" '
                                         f'fill-opacity=".25" stroke="{col_o}" stroke-width="4"/>')
                      + f'<circle cx="{f(o["x"])}" cy="{f(o["y"])}" r="11" fill="{col_o}" stroke="{NAVY}" stroke-width="4"/>')
        nombres.append(tc(x + 4, y + NOM_O * .78 + 4, NOM_O, esc(o["nombre"]), BLANCO, "start", -1, grosor=7))
    out.append(g(f"{pref}O", "".join(marcas)) + g(f"{pref}nom", "".join(nombres)))
    return "".join(out)


# ------------------------------------------------------------------------------------------------ mini mapa
def _ejemplo_mini() -> str:
    return mini_mapa(540, 900, 200, (420, 1020), (660, 780), origen="MAD", destino="BLQ", pref="mm")


@bloque("vuelos", "mini mapa, mapa redondo, ruta de avión, avión que llega, origen y destino, lupa de mapa",
        "mini map, round map inset, flight route, plane arriving, origin and destination",
        _ejemplo_mini, origen="chollos (1-nov)")
def mini_mapa(cx: float, cy: float, r: float, o: tuple[float, float], d: tuple[float, float], tierra: str = "",
              tema: str = "noche", origen: str = "", destino: str = "", curva: float = .2, pref: str = "mm") -> str:
    """Mapa redondo pequeño (chollos en lista, 1-nov-2026): la ruta de `o` a `d` (px del lienzo, dentro del círculo) con
    su arco discontinuo, el avión que llega y los códigos (`origen`, `destino`: «MAD», «BLQ»); `tierra` ya proyectada
    (se recorta al círculo). Aro blanco y sombra. Ids: `{pref}` (todo) → `pop`; `{pref}a` (máscara del arco) →
    `dibuja`; `{pref}p` (trazado) para `ruta`; `{pref}av` (avión) → `ruta`; `{pref}d` (chincheta) → `pop`."""
    T = TEMAS_MAPA.get(tema, TEMAS_MAPA["noche"])
    clip, gid, mk = uid("bpmmc"), uid("bpmmg"), uid("bpmmm")
    dd = _arco_lista(o[0], o[1], d[0], d[1], curva)
    col_o = T.get("origen", AMARILLO)
    cuerpo = (f'<defs><clipPath id="{clip}"><circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r)}"/></clipPath>'
              f'<linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{T["mar"][0]}"/>'
              f'<stop offset="1" stop-color="{T["mar"][1]}"/></linearGradient>'
              f'<mask id="{mk}" maskUnits="userSpaceOnUse" x="-500" y="-500" width="2080" height="2920">'
              f'<path id="{pref}a" d="{dd}" stroke="#fff" stroke-width="18" fill="none" stroke-linecap="round"/></mask></defs>'
              f'<g filter="url(#sombra2)"><circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r)}" fill="url(#{gid})"/></g>'
              f'<g clip-path="url(#{clip})">'
              + (f'<path d="{tierra}" fill="{T["tierra"]}" stroke="{T["borde"]}" stroke-width="2" stroke-linejoin="round"/>'
                 if tierra else "")
              + f'<path d="{dd}" fill="none" stroke="{T["arco"]}" stroke-width="5" stroke-dasharray="2 11" '
              f'stroke-linecap="round" mask="url(#{mk})"/><path id="{pref}p" d="{dd}" fill="none" stroke="none"/>'
              f'<circle cx="{f(o[0])}" cy="{f(o[1])}" r="10" fill="{col_o}" stroke="{NAVY}" stroke-width="4"/>'
              + gi(f"{pref}d", _pin(d[0], d[1] + 3, AMARILLO, .55))
              + gi(f"{pref}av", avion_cenital(o[0], o[1], .22, color=AMARILLO))
              + "</g>"
              + f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r)}" fill="none" stroke="#ffffff" stroke-width="7"/>')
    # los códigos, por dentro del aro, al lado de su punto (sin pisar el arco)
    for (x, y), cod, abajo in ((o, origen, True), (d, destino, False)):
        if cod:
            yy = y + 40 if abajo else y - 52
            yy = min(max(yy, cy - r + 34), cy + r - 14)
            xx = min(max(x, cx - r + 44), cx + r - 44)
            cuerpo += tc(xx, yy, 26, esc(cod), BLANCO, "middle", 1, grosor=6, sombra=False)
    return g(pref, cuerpo)


# ------------------------------------------------------------------------------------------------ titular del gancho
def titular_precio(x: float, y: float, linea: str, numero: str, cual: str = "", desde: bool = True,
                   tam: float = 230, ancla: str = "start", maximo: float = 860, tam_linea: float = 66,
                   color: str = AMARILLO, ident=None) -> tuple[str, tuple[float, float, float, float]]:
    """El rótulo del gancho de un chollo (1-nov-2026): `linea` arriba («DESDE MADRID», «EDIMBURGO»), debajo el precio
    ENORME con «desde» pequeño delante (si `desde`) y el €, y `cual` («ida y vuelta») debajo. Sin caja detrás, con
    contorno marino. (x, y) = línea base del número; `ancla` start | middle | end. Devuelve (svg, caja que ocupa) para
    que el mapa no ponga nada debajo. Ids: `ident` → `late`/`aparece`."""
    tam = float(tam)
    w_d = ancho_b("desde", tam * .22) + 18 if desde else 0

    def total(tm: float) -> float:
        return (ancho_b("desde", tm * .22) + 18 if desde else 0) + ancho_b(numero, tm, -tm * .04) + 14 + ancho_b("€", tm * .5)
    while tam > 90 and total(tam) > maximo:
        tam -= 6
    w_d = ancho_b("desde", tam * .22) + 18 if desde else 0
    wn = ancho_b(numero, tam, -tam * .04)
    tot = total(tam)
    tl = ajusta_b(linea, tam_linea, maximo)
    wl = ancho_b(linea, tl, -1)
    x0 = x - tot / 2 if ancla == "middle" else x - tot if ancla == "end" else x
    gr = max(10, tam * .075)
    partes = []
    if desde:
        partes.append(tc(x0 + 4, y - tam * .05, tam * .22, "desde", BLANCO, "start", 0, grosor=gr * .55))
    partes += [tc(x0 + w_d, y, tam, esc(numero), color, "start", -tam * .04, grosor=gr),
               tc(x0 + w_d + wn + 14, y - tam * .36, tam * .5, "€", color, "start", 0, grosor=gr * .7)]
    y_l = y - tam * .76 - 14
    partes.insert(0, tc(x, y_l, tl, esc(linea), BLANCO, ancla, -1))
    y_c = y + tam * .2 + 22
    if cual:
        partes.append(tc(x, y_c, tam * .19, esc(cual), BLANCO, ancla, 0, grosor=gr * .6))
    xl0 = x - wl / 2 if ancla == "middle" else x - wl if ancla == "end" else x
    caja = (min(x0, xl0) - 10, y_l - tl * .8 - 10, max(x0 + tot, xl0 + wl) + 10, (y_c if cual else y + 10) + 14)
    return gi(ident, "".join(partes)), caja


# ------------------------------------------------------------------------------------------------ rótulos sobre vídeo
@bloque("vuelos", "precio enorme, precio grande, chollo, cuánto cuesta, desde X euros, precio sobre vídeo, gancho",
        "huge price, big price, deal price, from X euros, price over video, hook",
        lambda: precio_gigante(540, 1000, "13", "€", "la ida", True, ident="pg"), origen="chollos (31-oct)")
def precio_gigante(x: float, y: float, numero: str = "13", moneda: str = "€", cual: str = "la ida", desde: bool = False,
                   tam: float = 330, ancla: str = "middle", color: str = AMARILLO, maximo: float = 880, ident=None,
                   pref: str | None = None) -> str:
    """El precio ENORME para poner encima de vídeo (gancho de un chollo): «DESDE» pequeño encima (si `desde`), el número
    en Bricolage con contorno marino, el símbolo de la moneda a la mitad de alto, y `cual` («la ida», «ida y vuelta»)
    debajo en blanco. (x, y) = línea base del número; `ancla` start | middle | end. Sin caja detrás.
    Ids: `ident` (todo) → `late`/`pop`; `{pref}cual` → `aparece`."""
    tam = float(tam)
    while tam > 80 and ancho_b(numero, tam, -tam * .04) + 14 + ancho_b(moneda, tam * .5) > maximo:
        tam -= 6
    wn = ancho_b(numero, tam, -tam * .04)
    total = wn + 14 + ancho_b(moneda, tam * .5)
    x0 = x - total / 2 if ancla == "middle" else x - total if ancla == "end" else x
    gr = max(10, tam * .075)
    partes = [tc(x0, y, tam, esc(numero), color, "start", -tam * .04, grosor=gr),
              tc(x0 + wn + 14, y - tam * .36, tam * .5, esc(moneda), color, "start", 0, grosor=gr * .7)]
    if desde:
        partes.insert(0, tc(x0 + 8, y - tam * .74, tam * .15, "DESDE", BLANCO, "start", tam * .02, grosor=gr * .55))
    if cual:
        xc = {"middle": x0 + total / 2, "end": x0 + total}.get(ancla, x0 + 8)
        partes.append(gi(f"{pref}cual" if pref else None,
                         tc(xc, y + tam * .3, tam * .2, esc(cual), BLANCO, ancla, 0, grosor=gr * .6)))
    return gi(ident, "".join(partes))


def _icono(nombre: str, cx: float, cy: float, s: float, color: str) -> str:
    """Iconos sencillos con borde marino (sobre vídeo), unos 64 px a escala 1."""
    b = f'stroke="{NAVY}" stroke-width="{f(5 / max(s, .3))}" stroke-linejoin="round"'
    cuerpos = {
        "calendario": (f'<rect x="-28" y="-24" width="56" height="52" rx="9" fill="{color}" {b}/>'
                       f'<path d="M-28,-8 H28" stroke="{NAVY}" stroke-width="5"/><rect x="-16" y="-34" width="7" height="18" '
                       f'rx="3" fill="{NAVY}"/><rect x="9" y="-34" width="7" height="18" rx="3" fill="{NAVY}"/>'
                       f'<rect x="-14" y="2" width="10" height="9" rx="2" fill="{NAVY}"/>'),
        "reloj": (f'<circle r="29" fill="{color}" {b}/><path d="M0,-17 V0 L12,9" fill="none" stroke="{NAVY}" '
                  f'stroke-width="5" stroke-linecap="round"/>'),
        "pin": (f'<path d="M0,30 C-8,14 -24,2 -24,-12 a24,24 0 1 1 48,0 C24,2 8,14 0,30 Z" fill="{color}" {b}/>'
                f'<circle cx="0" cy="-12" r="8" fill="{NAVY}"/>'),
        "maleta": (f'<rect x="-30" y="-18" width="60" height="44" rx="9" fill="{color}" {b}/>'
                   f'<path d="M-11,-18 v-9 h22 v9" fill="none" stroke="{NAVY}" stroke-width="5"/>'),
        "check": (f'<circle r="29" fill="{color}" {b}/><path d="M-13,1 L-3,11 L15,-10" fill="none" stroke="{NAVY}" '
                  f'stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>'),
    }
    if nombre == "avion":
        return f'<g style="filter:drop-shadow(0 3px 0 {NAVY})">{avion_cenital(cx, cy, .36 * s, -30, color=color)}</g>'
    return f'<g transform="translate({f(cx)} {f(cy)}) scale({s:g})">{cuerpos.get(nombre, cuerpos["check"])}</g>'


@bloque("vuelos", "rótulo con icono, etiqueta sobre vídeo, vuelo directo, fecha, mes, dato con icono",
        "icon label over video, direct flight label, date label, icon caption",
        lambda: rotulo_icono(120, 860, "avion", "VUELO DIRECTO") + rotulo_icono(120, 960, "calendario", "DICIEMBRE"),
        origen="chollos (31-oct)")
def rotulo_icono(x: float, y: float, icono: str, texto: str, tam: float = 52, color: str = BLANCO,
                 color_icono: str = AMARILLO, ancla: str = "start", ident=None) -> str:
    """Icono (avion, calendario, reloj, pin, maleta, check) y texto con contorno, para poner sobre vídeo sin caja.
    (x, y) = línea base del texto; el icono va a su izquierda (ancla start) o a su derecha (end). Ids: `ident` →
    `entra_izq`/`pop`."""
    s = tam / 52
    w = ancho_b(texto, tam, -1)
    if ancla == "end":
        ix, tx = x - w - 46 * s, x
    else:
        ix, tx = x + 32 * s, x + 80 * s
    return gi(ident, _icono(icono, ix, y - tam * .36, s, color_icono) + tc(tx, y, tam, esc(texto), color, ancla, -1))
