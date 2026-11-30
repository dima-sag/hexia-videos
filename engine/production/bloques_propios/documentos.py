"""Papeles, tarjetas y carteles (f09, k08m, k07ab-a, x16, m09, f07, x11): carta de baja, multa, pastilla con su
fuente, tarjeta de embarque, entrada, sobre, cartel de aviso, sello con papel, panel de salidas y paletas que
giran (split-flap, f24).
(El papel con banda, la factura, el calendario y el sello sin papel ya están en bloques.py.)"""
from __future__ import annotations

from ._comun import (ACENTO, LINEA, MARINO, ORO, PAPEL, ROJO, SUAVE_PAPEL, TENUE, TINTA, ajusta, ancho, bloque, mezcla,
                     en, esc, f, g, gi, t)
from .objetos import avion_cenital


@bloque("documentos", "carta de baja, dimisión, me voy, renuncia, baja voluntaria, carta, despedida del trabajo",
        "resignation letter, quitting, I quit, letter, voluntary leave, resign",
        lambda: carta_baja(340, 640, giro=-3, ident="carta"), origen="f09")
def carta_baja(x: float, y: float, w: float = 380, h: float = 430, titulo: str = "CARTA DE BAJA", frase: str = "Me voy.",
               giro: float = 0, banda=ACENTO, ident=None) -> str:
    """Carta de papel con filo de tinta (f09): banda de color con `titulo`, `frase` grande en cursiva, cuatro
    renglones y una firma a mano. (x, y) = esquina de arriba a la izquierda. Ids: `ident` → `entra_*`, `pop`."""
    tam_f = ajusta(frase, 70, w - 64, 800, -2)
    renglones = "".join(f'<rect x="{f(x + 32)}" y="{f(y + 210 + k * 40)}" width="{f((w - 80) * a)}" height="12" rx="6" '
                        f'fill="{LINEA}"/>' for k, a in enumerate((1, .87, .95, .6)))
    firma = (f'<path d="M{f(x + w - 180)} {f(y + 388)} c20 -40 34 10 50 -12 s22 -30 30 4 s24 -8 46 -18" fill="none" '
             f'stroke="{TINTA}" stroke-width="5" stroke-linecap="round"/>')
    cab = (f'<path d="M{f(x)} {f(y + 22)} a22 22 0 0 1 22 -22 h{f(w - 44)} a22 22 0 0 1 22 22 v54 h{f(-w)} z" fill="{banda}"/>'
           + t(x + w / 2, y + 50, ajusta(titulo, 28, w - 40, 800, 3), esc(titulo), PAPEL, 800, 3, "middle"))
    return gi(ident, f'<g filter="url(#sombra2)"><g transform="rotate({giro:g} {f(x + w / 2)} {f(y + h / 2)})">'
                     f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" rx="22" fill="{PAPEL}" stroke="{TINTA}" stroke-width="4.5"/>'
                     f'{cab}<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" rx="22" fill="none" stroke="{TINTA}" stroke-width="4.5"/>'
                     + t(x + 32, y + 160, tam_f, esc(frase), TINTA, 800, -2, extra="font-style:italic")
                     + renglones + firma + '</g></g>')


@bloque("documentos", "multa, sanción, denuncia, importe, 200 euros, papel de multa, tráfico",
        "fine, penalty, traffic ticket, ticket, fee, sanction",
        lambda: multa(375, 800, "200 €"), origen="k08m")
def multa(x: float, y: float, importe: str = "200 €", ley: str = "", titulo: str = "MULTA", giro: float = -4,
          w: float = 330, h: float = 222, ident="multa", id_importe="importe") -> str:
    """Tarjeta de multa (k08m): papel con banda roja «MULTA», el importe grande y la ley debajo en pequeño.
    (x, y) = esquina de arriba a la izquierda. Ids: `ident` → `pop`/`entra_*`; `id_importe` (en el propio <text>) →
    `cuenta` (de 0 al importe)."""
    tam = ajusta(importe, 96, w - 40, 800, -3)
    return gi(ident, f'<g transform="rotate({giro:g} {f(x + w / 2)} {f(y + h / 2)})"><g filter="url(#sombra)">'
                     f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" rx="22" fill="{PAPEL}"/></g>'
                     f'<path d="M{f(x)} {f(y + 22)} a22 22 0 0 1 22 -22 h{f(w - 44)} a22 22 0 0 1 22 22 v38 h{f(-w)} z" fill="{ROJO}"/>'
                     + t(x + w / 2, y + 42, 30, esc(titulo), "#ffffff", 800, 6, "middle")
                     + t(x + w / 2, y + 160, tam, esc(importe), MARINO, 800, -3, "middle", ident=id_importe)
                     + (t(x + w / 2, y + 200, ajusta(ley, 19, w - 30, 700, .5), esc(ley), TENUE, 700, .5, "middle") if ley else "")
                     + '</g>')


@bloque("documentos", "pastilla, etiqueta, rótulo, chip, título pequeño, fuente, cita legal, artículo",
        "pill label, tag, chip, caption, source label, legal citation",
        lambda: pastilla(540, 880, "2 CARRILES", "Reglamento de Circulación · art. 32"), origen="k08m")
def pastilla(cx: float, cy: float, txt: str, fuente: str = "", tam: int = 34, color=MARINO, ident=None) -> str:
    """Pastilla oscura con un rótulo en mayúsculas y, debajo, la fuente en pequeño y en color (k08m: hace de pie de
    fuente que viaja con el dibujo y no salta en los cortes). Centrada en (cx, cy)."""
    w = max(ancho(txt, tam, 800, 2), ancho(fuente, 19, 700, .5) if fuente else 0) + 56
    h = 92 if fuente else 64
    return gi(ident, f'<g filter="url(#sombra2)"><rect x="{f(cx - w / 2)}" y="{f(cy - 32)}" width="{f(w)}" height="{h}" rx="30" '
                     f'fill="{color}"/></g>' + t(cx, cy + tam * .36, tam, esc(txt), "#ffffff", 800, 2, "middle")
              + (t(cx, cy + 44, 19, esc(fuente), ORO, 700, .5, "middle") if fuente else ""))


@bloque("documentos", "tarjeta de embarque, billete de avión, vuelo, viaje, aeropuerto, pasaje",
        "boarding pass, plane ticket, flight, airport, travel ticket",
        lambda: tarjeta_embarque(230, 780, "MAD", "NYC", giro=-4), celda=(2, 1), origen="x16")
def tarjeta_embarque(x: float, y: float, origen: str = "MAD", destino: str = "NYC",
                     detalle: str = "Salida 09:05 · Puerta B12", s: float = 1.0, giro: float = 0, ident=None) -> str:
    """Tarjeta de embarque sin aerolínea ni marca (x16): 620x264 a escala 1 desde (x, y), con muescas, línea de corte,
    ORIGEN ✈ DESTINO y código de barras."""
    tam = ajusta([origen, destino], 72, 185, 800, -2)
    x_av = 40 + ancho(origen, tam, 800, -2) + 48
    barras = "".join(f'<rect x="{512 + i * 9}" y="{60 + (i % 3) * 4}" width="{4 if i % 2 else 6}" height="{150 - (i % 3) * 8}" '
                     f'fill="{TINTA}" opacity=".8"/>' for i in range(10))
    cuerpo = ('<path d="M24 0 h572 a24 24 0 0 1 24 24 v86 a22 22 0 0 0 0 44 v86 a24 24 0 0 1 -24 24 h-572 a24 24 0 0 1 -24 -24 '
              f'v-86 a22 22 0 0 0 0 -44 v-86 a24 24 0 0 1 24 -24 z" fill="{PAPEL}" stroke="{LINEA}" stroke-width="3"/>'
              f'<line x1="488" y1="22" x2="488" y2="242" stroke="{LINEA}" stroke-width="4" stroke-dasharray="10 10"/>'
              + t(40, 58, 24, "TARJETA DE EMBARQUE", SUAVE_PAPEL, 800, 3)
              + t(40, 156, tam, esc(origen), TINTA, 800, -2)
              + avion_cenital(x_av, 130, .3, color=ACENTO)
              + t(x_av + 44, 156, tam, esc(destino), TINTA, 800, -2)
              + t(40, 222, ajusta(detalle, 28, 430, 700, 0), esc(detalle), SUAVE_PAPEL, 700, 0) + barras)
    return gi(ident, f'<g filter="url(#sombra)"><g transform="translate({f(x)} {f(y)}) rotate({giro:g}) scale({s:g})">{cuerpo}</g></g>')


@bloque("documentos", "precio del vuelo, chollo, billete barato, oferta de vuelo, precio con tasas, tarjeta de precio",
        "flight price card, cheap flight, flight deal, fare with taxes, deal ticket",
        lambda: billete_precio(90, 640, "MAD", "EDI", "14 €", "la ida", "Directo · diciembre",
                               "Visto en Skyscanner el 10-nov, con tasas", giro=-3, pref="bp"), origen="chollos (31-oct)")
def billete_precio(x: float, y: float, origen: str = "MAD", destino: str = "EDI", precio: str = "14 €", cual: str = "la ida",
                   detalle: str = "", nota: str = "", w: float = 900, giro: float = 0, pref: str | None = "bp",
                   ident=None) -> str:
    """Billete de avión con el PRECIO grande (chollos, 31-oct-2026): el dibujo de la tarjeta de embarque a lo ancho,
    ORIGEN ✈ DESTINO arriba, el precio enorme con `cual` («la ida», «ida y vuelta») al lado, `detalle` (directo, meses)
    y, abajo, la `nota` de dónde y cuándo se vio («Visto en Skyscanner el 10-nov, con tasas»; obligatoria en un chollo:
    el precio final y la fecha de la comprobación). Talón con código de barras a la derecha. Alto 660; (x, y) = esquina
    de arriba a la izquierda. Ids: `ident` (el billete) → `pop`/`entra_*`; `{pref}precio` (el precio y `cual`) → `late`;
    `{pref}nota` → `aparece`."""
    h, talon = 660, 190
    util = w - talon - 96                      # ancho para el texto, a la izquierda del talón
    tam_ruta = ajusta([origen, destino], 96, (util - 110) / 2, 800, -2)
    x_av = 56 + ancho(origen, tam_ruta, 800, -2) + 64
    tam_p = ajusta(precio, 270, util, 800, -6)
    y_p = 170 + tam_p * .74
    barras = "".join(f'<rect x="{f(w - talon + 40 + i * 10)}" y="{90 + (i % 3) * 6}" width="{4 if i % 2 else 7}" '
                     f'height="{250 - (i % 3) * 12}" fill="{TINTA}" opacity=".8"/>' for i in range(11))
    cuerpo = (f'<path d="M30 0 h{f(w - 60)} a30 30 0 0 1 30 30 v{f(h / 2 - 60)} a30 30 0 0 0 0 60 v{f(h / 2 - 60)} '
              f'a30 30 0 0 1 -30 30 h-{f(w - 60)} a30 30 0 0 1 -30 -30 v-{f(h / 2 - 60)} a30 30 0 0 0 0 -60 '
              f'v-{f(h / 2 - 60)} a30 30 0 0 1 30 -30 z" fill="{PAPEL}" stroke="{LINEA}" stroke-width="3"/>'
              f'<line x1="{f(w - talon)}" y1="30" x2="{f(w - talon)}" y2="{f(h - 150)}" stroke="{LINEA}" stroke-width="4" stroke-dasharray="12 12"/>'
              f'<line x1="44" y1="{f(h - 118)}" x2="{f(w - 44)}" y2="{f(h - 118)}" stroke="{LINEA}" stroke-width="4" stroke-dasharray="12 12"/>'
              + barras
              + t(56, 130, tam_ruta, esc(origen), TINTA, 800, -2)
              + avion_cenital(x_av, 96, .42, color=ACENTO)
              + t(x_av + 64, 130, tam_ruta, esc(destino), TINTA, 800, -2)
              + gi(f"{pref}precio" if pref else None,
                   t(50, y_p, tam_p, esc(precio), ACENTO, 800, -6)
                   + (t(56, y_p + 72, ajusta(cual, 54, util, 800, 0), esc(cual), TINTA, 800, 0) if cual else ""))
              + (t(56, h - 150, ajusta(detalle, 40, util, 700, 0), esc(detalle), SUAVE_PAPEL, 700, 0) if detalle else "")
              + (gi(f"{pref}nota" if pref else None,
                    t(w / 2, h - 46, ajusta(nota, 34, w - 112, 700, 0), esc(nota), TINTA, 700, 0, "middle")) if nota else ""))
    return gi(ident, f'<g filter="url(#sombra)"><g transform="translate({f(x)} {f(y)}) rotate({giro:g})">{cuerpo}</g></g>')


@bloque("documentos", "entrada, ticket, entrada gratis, museo, concierto, cine, taquilla",
        "ticket, admission ticket, free entry, museum ticket, concert ticket",
        lambda: ticket_entrada(540, 900, ident="tick"), origen="m09")
def ticket_entrada(cx: float, cy: float, titulo: str = "ENTRADA", precio: str = "0 €", giro: float = -6, s: float = 1.0,
                   ident=None) -> str:
    """Entrada de papel con muescas a los lados, línea de corte, estrella y `titulo` + `precio` (m09), 270x112 a
    escala 1 centrada en (cx, cy)."""
    w, h = 270, 112
    x0, y0 = -w / 2, -h / 2
    d = (f"M{x0},{y0} H{x0 + w} V-16 A16,16 0 0 0 {x0 + w},16 V{y0 + h} H{x0} V16 A16,16 0 0 0 {x0},-16 Z")
    cuerpo = (f'<path d="{d}" fill="{PAPEL}" stroke="{TINTA}" stroke-width="4" stroke-linejoin="round"/>'
              f'<line x1="{x0 + 74}" y1="{y0 + 10}" x2="{x0 + 74}" y2="{y0 + h - 10}" stroke="{TENUE}" stroke-width="3" '
              'stroke-dasharray="6 7"/>'
              + t(x0 + 37, 12, 34, "★", ROJO, 900, 0, "middle")
              + t(x0 + 172, -8, ajusta(titulo, 30, 170, 800, 2), esc(titulo), TINTA, 800, 2, "middle")
              + t(x0 + 172, 34, ajusta(precio, 40, 170, 900, 0), esc(precio), ROJO, 900, 0, "middle"))
    return gi(ident, f'<g filter="url(#sombra2)">' + en(cx, cy, s, cuerpo, giro) + '</g>')


@bloque("documentos", "sobre, carta, correo, nómina, notificación, mensaje, envío",
        "envelope, letter, mail, post, message, payslip envelope",
        lambda: sobre(380, 820, 320, 220, "sobre1"), origen="f07")
def sobre(x: float, y: float, w: float = 118, h: float = 84, ident=None, sello=ACENTO) -> str:
    """Sobre cerrado (f07): papel con filo, solapa en V y un lacre del color de `sello` (None: sin lacre)."""
    k = max(1.0, w / 118)
    return gi(ident, f'<g filter="url(#sombra2)"><rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" rx="{f(8 * k)}" '
                     f'fill="{PAPEL}" stroke="{TINTA}" stroke-width="{f(3 * k)}"/>'
                     f'<polyline points="{f(x + 4 * k)},{f(y + 4 * k)} {f(x + w / 2)},{f(y + h * .56)} {f(x + w - 4 * k)},{f(y + 4 * k)}" '
                     f'fill="none" stroke="{TINTA}" stroke-width="{f(3 * k)}" stroke-linejoin="round"/>'
                     + (f'<circle cx="{f(x + w / 2)}" cy="{f(y + h * .56)}" r="{f(11 * k)}" fill="{sello}"/>' if sello else "")
                     + '</g>')


def _picto_camara(color):
    return (f'<g transform="rotate(-18)"><rect x="-58" y="-24" width="96" height="48" rx="10" fill="{color}"/>'
            f'<rect x="-74" y="-16" width="20" height="32" rx="5" fill="{color}"/></g>'
            f'<path d="M22 4 L46 34 H66" fill="none" stroke="{color}" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<rect x="62" y="16" width="12" height="40" rx="4" fill="{color}"/>')


@bloque("documentos", "cartel de aviso, zona videovigilada, cámara, señal amarilla, advertencia, letrero",
        "warning sign, CCTV sign, video surveillance sign, yellow sign, notice board",
        lambda: cartel_aviso(420, 700, 1.0), origen="x11")
def cartel_aviso(x: float, y: float, s: float = 1.0, linea1: str = "ZONA", linea2: str = "VIDEOVIGILADA", dibujo=None,
                 giro: float = 0, ident=None) -> str:
    """Cartel amarillo de aviso con doble marco negro (x11): dos líneas de texto y un pictograma (por defecto, la
    cámara de vigilancia; `dibujo` = SVG en coordenadas locales centrado en (0, 0), ~150 px). 240x270 a escala 1
    desde (x, y)."""
    negro = "#1b1b1b"
    dib = dibujo if dibujo is not None else _picto_camara(negro)
    cuerpo = ('<rect x="0" y="0" width="240" height="270" rx="18" fill="#f2c230"/>'
              f'<rect x="12" y="12" width="216" height="246" rx="10" fill="none" stroke="{negro}" stroke-width="5"/>'
              + t(120, 66, ajusta(linea1, 34, 190, 800, 1), esc(linea1), negro, 800, 1, "middle")
              + t(120, 98, ajusta(linea2, 21, 190, 800, 1), esc(linea2), negro, 800, 1, "middle")
              + f'<g transform="translate(112 172) scale(1.05)">{dib}</g>'
              f'<rect x="40" y="226" width="160" height="10" rx="5" fill="{negro}" opacity=".35"/>')
    return gi(ident, f'<g filter="url(#sombra)"><g transform="translate({f(x)} {f(y)}) rotate({giro:g}) scale({s:g})">{cuerpo}</g></g>')


@bloque("documentos", "sello, sello de goma, sello con papel, aprobado, denegado, condenado, la trampa, estampado",
        "rubber stamp, stamp on paper, approved, denied, verdict stamp",
        lambda: sello_papel(540, 880, "CONDENADO", 60, ident="sello1"), origen="k07ab-a, k08m")
def sello_papel(cx: float, cy: float, txt: str, tam: int = 50, giro: float = -8, color=ROJO, ident=None) -> str:
    """Sello de goma con su papel detrás (k07ab-a, k08m «LA TRAMPA»): doble contorno del color, sobre un papel
    casi opaco, para que se lea encima de un dibujo (bloques.sello va sin papel). Ids: `ident` → `pop`."""
    w = ancho(txt, tam, 800, 4) + 80
    h = tam * 1.6
    return gi(ident, f'<g transform="rotate({giro:g} {f(cx)} {f(cy)})" filter="url(#sombra2)">'
                     f'<rect x="{f(cx - w / 2)}" y="{f(cy - h / 2)}" width="{f(w)}" height="{f(h)}" rx="16" '
                     f'fill="{PAPEL}" fill-opacity=".94" stroke="{color}" stroke-width="10"/>'
                     f'<rect x="{f(cx - w / 2 + 14)}" y="{f(cy - h / 2 + 14)}" width="{f(w - 28)}" height="{f(h - 28)}" '
                     f'rx="8" fill="none" stroke="{color}" stroke-width="4"/>'
                     + t(cx, cy + tam * .36, tam, esc(txt), color, 800, 4, "middle") + '</g>')


@bloque("documentos", "panel de salidas, aeropuerto, vuelos, cancelado, retrasado, horarios, tablero",
        "departures board, airport board, flights, cancelled, delayed, timetable",
        lambda: panel_salidas(70, 640), celda=(2, 1), origen="x16")
def panel_salidas(x: float, y: float, w: float = 940, filas=None, titulo: str = "SALIDAS", hora: str = "08:52",
                  pref: str = "f_", ident="panel") -> str:
    """Panel de salidas de aeropuerto (x16): fondo casi negro (es un objeto: oscuro en todos los estilos), avión y
    `titulo` en color, la hora y una fila por vuelo: (hora, destino, estado, color del estado). Alto = 120 + 92·filas.
    Ids: `ident` (el panel); cada fila en <g id="{pref}{k}"> y su estado en <text id="{pref}e{k}"> → `late`, `pop`."""
    filas = filas or [("08:15", "LONDRES", "A TIEMPO", "#58c48f"), ("08:40", "PARÍS", "EMBARCANDO", "var(--oro, #f2b53a)"),
                      ("09:05", "NUEVA YORK", "CANCELADO", ROJO), ("09:30", "ROMA", "A TIEMPO", "#58c48f")]
    h = 120 + 92 * len(filas)
    out = [f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" rx="30" fill="#060d1d" stroke="#22365f" stroke-width="3"/>',
           avion_cenital(x + 70, y + 65, .36, -20, color=ORO),
           t(x + 120, y + 83, 50, esc(titulo), ORO, 800, 6),
           t(x + w - 50, y + 83, 40, esc(hora), "#8ea0c4", 600, 0, "end"),
           f'<line x1="{f(x + 30)}" y1="{f(y + 120)}" x2="{f(x + w - 30)}" y2="{f(y + 120)}" stroke="#22365f" stroke-width="3"/>']
    for k, (hh, dest, est, col) in enumerate(filas):
        yb = y + 195 + k * 92
        out.append(g(f"{pref}{k}" if pref else None,
                     t(x + 40, yb, 44, esc(hh), ORO, 700, -1)
                     + t(x + 192, yb, ajusta(dest, 44, w * .45, 700, -1), esc(dest), "#eef2f9", 700, -1)
                     + t(x + w - 40, yb, 44, esc(est), col, 800, -1, "end", ident=f"{pref}e{k}" if pref else None)))
        if k < len(filas) - 1:
            out.append(f'<line x1="{f(x + 30)}" y1="{f(yb + 34)}" x2="{f(x + w - 30)}" y2="{f(yb + 34)}" stroke="#16264a" stroke-width="2"/>')
    return g(ident, "".join(out), 'filter="url(#sombra)"')




# ------------------------------------------------------------------------------------------------ paletas (split-flap)
_PALETAS_RUIDO = "ABCDEFGHIJKLMNOPRSTUVZ0123456789"


def paletas_dy(alto: float = 96, relleno: int = 3) -> float:
    """El `dy` de `mueve` que pasa una fila de paletas a su estado siguiente: −(relleno + 1)·alto."""
    return -(relleno + 1) * alto


@bloque("documentos", "paletas, split-flap, letras que giran, rótulo que cambia, fila de letras, marcador de aeropuerto, "
        "cartel de estación, destino",
        "split-flap, flip letters, changing sign, letter row, airport display, station board, destination",
        lambda: fila_paletas(150, 860, ["TU PAÍS", "AQUÍ"], ident="fp_demo"), origen="f24")
def fila_paletas(x: float, y: float, estados, cols: int = 12, w: float = 68, h: float = 96, hueco: float = 6,
                 tam: float | None = None, ident: str = "pal", relleno: int = 3, semilla: int = 1, color="#f6f1e4",
                 fondo=("#2c3550", "#20283d")) -> str:
    """Una fila de paletas de aeropuerto (split-flap, f24): `cols` casillas de `w`x`h` con una letra cada una; las letras
    GIRAN de un estado al siguiente pasando por `relleno` letras al azar. (x, y) = esquina de arriba a la izquierda.
    `estados`: textos (o (texto, color)) en orden; el primero es el que se ve al empezar; los espacios, casilla vacía.
    Ids: «{ident}_1», «{ident}_2»… (uno por cambio): `mueve` con dy = paletas_dy(h, relleno) (−(relleno+1)·h),
    `curva: lineal`, dur 0,4-0,6; suena bien con `sonido: barajar`. Ancho = cols·w + (cols−1)·hueco."""
    import random as _r
    rnd = _r.Random(semilla)
    est = [(e, color) if isinstance(e, str) else (e[0], e[1]) for e in estados]
    tam = tam or min(int(h * .62), ajusta("M", 200, w - 14, 800, 0))
    paso = relleno + 1
    xs = [x + k * (w + hueco) for k in range(cols)]
    cid = f"{ident}_c"
    # la casilla entera es UN rect (revisar_textos mide la letra contra ella) y la mitad de arriba, un path encima
    casillas = "".join(f'<rect x="{f(cx)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" rx="6" fill="{fondo[1]}"/>'
                       f'<path d="M{f(cx)} {f(y + h / 2)} V{f(y + 6)} Q{f(cx)} {f(y)} {f(cx + 6)} {f(y)} '
                       f'H{f(cx + w - 6)} Q{f(cx + w)} {f(y)} {f(cx + w)} {f(y + 6)} V{f(y + h / 2)}" '
                       f'fill="{fondo[0]}"/>'
                       for cx in xs)
    clip = f'<clipPath id="{cid}">' + "".join(f'<rect x="{f(cx)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" rx="6"/>'
                                              for cx in xs) + "</clipPath>"
    base = y + h / 2 + tam * .36

    def letras(txt, col, dy):
        txt = (txt or "")[:cols].ljust(cols)
        return "".join(t(cx + w / 2, base + dy, tam, esc(c), col, 800, 0, "middle") for cx, c in zip(xs, txt) if c != " ")

    tira = ""
    for i, (txt, col) in enumerate(est):
        tira += letras(txt, col, i * paso * h)
        if i < len(est) - 1:
            for j in range(1, paso):
                ruido = "".join(rnd.choice(_PALETAS_RUIDO) for _ in range(cols))
                tira += letras(ruido, mezcla(col, "#20283d", 70), (i * paso + j) * h)
    for i in range(len(est) - 1, 0, -1):
        tira = g(f"{ident}_{i}", tira)
    bisagras = "".join(f'<line x1="{f(cx)}" y1="{f(y + h / 2)}" x2="{f(cx + w)}" y2="{f(y + h / 2)}" stroke="#0d1220" '
                       f'stroke-width="3"/>' for cx in xs)
    return f'{clip}{casillas}<g clip-path="url(#{cid})">{tira}</g>{bisagras}'


@bloque("documentos", "panel de paletas, split-flap, panel de salidas que gira, letras que giran, aeropuerto, estación, "
        "rótulo gigante, cartel que cambia",
        "split-flap board, flip board, departures board, flipping letters, airport, station, giant sign",
        lambda: panel_paletas(70, 640, [["TODO TU PARO", "TU PAÍS"], ["DE GOLPE"], [""]], pref="pp_demo"),
        celda=(2, 1), origen="f24")
def panel_paletas(x: float, y: float, filas, cols: int = 12, w: float = 68, h: float = 96, hueco: float = 6,
                  paso: float | None = None, titulo: str = "SALIDAS", hora: str = "23:58", pref: str = "pal",
                  relleno: int = 3, margen: float = 28, cabecera: float = 78, ident=None, color="#f6f1e4") -> str:
    """Panel de salidas de PALETAS (split-flap, f24): marco oscuro con `titulo` y `hora` y una fila_paletas por fila,
    cuyas letras giran al cambiar de estado. `filas`: [[estado0, estado1, …], …] (texto o (texto, color)).
    Ids: fila k → «{pref}{k}_1», «{pref}{k}_2»… (`mueve` dy = paletas_dy(h, relleno), `curva: lineal`, dur ~0,5,
    `sonido: barajar`). Ancho = 2·margen + cols·w + (cols−1)·hueco; alto = cabecera + n·paso + margen − (paso − h)."""
    paso = paso or h + 14
    ancho_p = 2 * margen + cols * w + (cols - 1) * hueco
    alto_p = cabecera + len(filas) * paso - (paso - h) + margen
    tam_t = ajusta(titulo, 44, ancho_p - 2 * margen - 260, 800, 6)
    out = [f'<rect x="{f(x)}" y="{f(y)}" width="{f(ancho_p)}" height="{f(alto_p)}" rx="22" fill="#121829" '
           f'stroke="#33405f" stroke-width="4"/>',
           avion_cenital(x + margen + 30, y + cabecera / 2, .3, -20, color=ORO),
           t(x + margen + 70, y + cabecera / 2 + tam_t * .36, tam_t, esc(titulo), ORO, 800, 6),
           t(x + ancho_p - margen, y + cabecera / 2 + 14, 38, esc(hora), "#8ea0c4", 700, 0, "end")]
    for k, est in enumerate(filas):
        out.append(fila_paletas(x + margen, y + cabecera + k * paso, est, cols, w, h, hueco, ident=f"{pref}{k}",
                                relleno=relleno, semilla=k + 1, color=color))
    return gi(ident, "".join(out), 'filter="url(#sombra)"')
