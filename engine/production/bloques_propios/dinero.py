"""Dinero, cuentas y compra (f09, f10, f04, f07, d01): el tubo que se llena por bloques, la cuadrícula de años o
casillas, billete, pila de monedas, carrito, etiqueta de precio y máquina de vending.

Estilo «papel recortado» de una marca de finanzas (f09, n01): filo de tinta (TINTA) y sombra suave; en legal_claro y madrid_crema
queda igual de bien (TINTA es el marino y la tinta de cada estilo)."""
from __future__ import annotations

from ._comun import (ACENTO, BRILLO_ACENTO, CARCASA, CASCO, HUECO, LINEA, PANEL, PAPEL, TENUE, TINTA, ajusta, bloque,
                     defs, en, esc, f, g, gi, mezcla, t)

APAGADO_TXT = mezcla(LINEA, TINTA, 80)


def _celda(x, y, w, h, color=ACENTO, brillo=BRILLO_ACENTO):
    return (f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" rx="5" fill="{color}" stroke="{TINTA}" stroke-width="3"/>'
            f'<path d="M{f(x + 7)} {f(y + 6)} H{f(x + w * .55)}" stroke="{brillo}" stroke-width="3.2" stroke-linecap="round"/>')


@bloque("dinero", "tubo, barra que se llena, bloques, meses, progreso, acumular, contador, depósito, termómetro de datos",
        "fill bar, tube filling up, blocks, progress bar, months, stacked blocks, gauge",
        lambda: (tubo(330, 640, 150, llenas=12, pref="ta", ident="tuboA")
                 + tubo(560, 640, 150, llenas=6, pref="tb", ident="tuboB")), origen="f09")
def tubo(x: float, y: float, w: float = 150, filas: int = 12, columnas: int = 2, llenas: int | None = None,
         paso: float = 28, alto: float = 22, pad: float = 8, gap: float = 6, color=ACENTO, pref: str | None = "t",
         ident=None) -> str:
    """Tubo de papel con `filas` x `columnas` huecos (f09: 24 meses = 12 filas de 2) y las `llenas` filas de abajo
    llenas de celdas de color con filo de tinta. (x, y) = esquina de arriba a la izquierda; ancho w; alto =
    2·pad + filas·paso − (paso − alto) (12 filas por defecto: 330 px).
    Ids: cada fila llena en un <g id="{pref}{r}"> (r = 0 abajo) → `pop`/`aparece` una a una; y todas juntas en
    `ident` → `rellena` (entran de abajo arriba en `dur`). Para saber dónde cae la fila r:
    y_fila = y + h − pad − alto − r·paso."""
    llenas = filas if llenas is None else llenas
    cw = (w - 2 * pad - gap * (columnas - 1)) / columnas
    h = pad * 2 + filas * paso - (paso - alto)

    def fila_y(r):
        return y + h - pad - alto - r * paso
    huecos = "".join(f'<rect x="{f(x + pad + c * (cw + gap))}" y="{f(fila_y(r))}" width="{f(cw)}" height="{f(alto)}" rx="5" '
                     f'fill="{HUECO}"/>' for r in range(filas) for c in range(columnas))
    marco = (f'<g filter="url(#sombra2)"><rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" rx="16" fill="{PAPEL}" '
             f'stroke="{TINTA}" stroke-width="4.5"/></g>{huecos}')
    filas_svg = "".join(gi(f"{pref}{r}" if pref else None,
                           "".join(_celda(x + pad + c * (cw + gap), fila_y(r), cw, alto, color) for c in range(columnas)))
                        for r in range(llenas))
    return marco + g(ident, filas_svg)


def _ficha(x, y, w, h, num, modo, tam):
    if modo == "acento":
        fondo, filo, color = ACENTO, TINTA, PAPEL
    elif modo == "apagado":
        fondo, filo, color = "url(#bp_trama) " + PANEL, LINEA, APAGADO_TXT
    else:
        fondo, filo, color = PAPEL, TINTA, TINTA
    brillo = (f'<path d="M{f(x + 10)} {f(y + 9)} H{f(x + w * .45)}" stroke="{BRILLO_ACENTO}" stroke-width="4" '
              'stroke-linecap="round"/>' if modo == "acento" else "")
    txt = t(x + w / 2, y + h / 2 + tam * .36, tam, esc(num), color, 800, -1, "middle") if num != "" else ""
    return (f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" rx="12" fill="{fondo}" stroke="{filo}" '
            f'stroke-width="{3.5 if modo != "apagado" else 3}"/>{brillo}{txt}')


@bloque("dinero", "cuadrícula, casillas, años, fichas, rejilla, calendario de años, cotizados, contar, recuento",
        "grid, boxes, tiles, years grid, squares, count, tally",
        lambda: cuadricula(250, 600, 30, 6, estados={k: ("apagado" if k < 24 else "acento") for k in range(30)},
                           pref="c"), celda=(2, 1), origen="f09, f07")
def cuadricula(x: float, y: float, n: int = 30, columnas: int = 6, w: float = 118, h: float = 72, hueco: float = 16,
               numeros=True, desde: int = 1, estados=None, tam: int | None = None, pref: str | None = "c",
               ident=None) -> str:
    """Cuadrícula de n fichas (f09: 30 años cotizados en 6 x 5; f07: casillas) de w x h con `hueco` entre ellas,
    desde (x, y). `numeros`: True (desde, desde+1…), una lista de textos o False (casillas lisas). `estados`: por
    ficha (lista o {índice: modo}) normal | acento | apagado (trama: «no cuenta»).
    Ids: cada ficha que NO es normal va además en un <g id="{pref}{k}"> ENCIMA de su versión normal (para que se
    apague o se encienda al nombrarla: `aparece`/`pop`); todas las de encima, en `ident` → `rellena`."""
    tam = tam or round(min(h * .47, w * .3))
    base, encima = [], []
    est = (lambda k: estados.get(k, "normal")) if isinstance(estados, dict) else \
        (lambda k: estados[k] if estados and k < len(estados) else "normal")
    for k in range(n):
        fila, col = divmod(k, columnas)
        x0, y0 = x + col * (w + hueco), y + fila * (h + hueco)
        num = (str(desde + k) if numeros is True else (numeros[k] if numeros else ""))
        base.append(_ficha(x0, y0, w, h, num, "normal", tam))
        if est(k) != "normal":
            encima.append(gi(f"{pref}{k}" if pref else None, _ficha(x0, y0, w, h, num, est(k), tam)))
    return defs("trama") + f'<g filter="url(#sombra2)">{"".join(base)}</g>' + g(ident, "".join(encima))


@bloque("dinero", "billete, dinero, euros, efectivo, salario, sueldo, pago, papel moneda",
        "banknote, bill, money, cash, euros, salary, payment, paper money",
        lambda: billete(330, 760, 420, 230, "50"), origen="f10")
def billete(x: float, y: float, w: float = 420, h: float = 230, texto: str = "€", giro: float = 0, ident=None) -> str:
    """Billete genérico (f10), sin caras ni escudos: papel del acento muy claro con filo de tinta, marco interior
    punteado, óvalo central con `texto` grande y el «€» en dos esquinas. (x, y) = esquina de arriba a la izquierda."""
    claro, ovalo = mezcla(ACENTO, "#ffffff", 22), mezcla(ACENTO, "#ffffff", 12)
    esq = "".join(f'<circle cx="{f(cx)}" cy="{f(cy)}" r="22" fill="none" stroke="{ACENTO}" stroke-width="4"/>'
                  + t(cx, cy + 10, 28, "€", ACENTO, 800, 0, "middle")
                  for cx, cy in ((x + 46, y + 46), (x + w - 46, y + h - 46)))
    tam = ajusta(texto, round(h * .47), w * .5, 800, 2)
    return gi(ident, f'<g transform="rotate({giro:g} {f(x + w / 2)} {f(y + h / 2)})">'
                     f'<g filter="url(#sombra2)"><rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" rx="16" fill="{claro}" '
                     f'stroke="{TINTA}" stroke-width="5"/></g>'
                     f'<rect x="{f(x + 16)}" y="{f(y + 16)}" width="{f(w - 32)}" height="{f(h - 32)}" rx="10" fill="none" '
                     f'stroke="{ACENTO}" stroke-width="3" stroke-dasharray="2 9" stroke-linecap="round"/>'
                     f'<ellipse cx="{f(x + w / 2)}" cy="{f(y + h / 2)}" rx="{f(w * .3)}" ry="{f(h * .36)}" fill="{ovalo}" '
                     f'stroke="{ACENTO}" stroke-width="3"/>{esq}'
                     + t(x + w / 2, y + h / 2 + tam * .36, tam, esc(texto), TINTA, 800, 2, "middle") + '</g>')


@bloque("dinero", "pila de monedas, monedas, ahorro, interés compuesto, crecer, dinero acumulado, montón",
        "stack of coins, coins, savings, compound interest, growing money, pile of coins",
        lambda: pila_monedas(420, 1100, 6, ident="pila1") + pila_monedas(640, 1100, 12, ident="pila2"), origen="f04")
def pila_monedas(cx: float, base: float, n: int = 8, rx: float = 78, ry: float = 24, paso: float = 30, color=ACENTO,
                 ident=None) -> str:
    """Pila de n monedas vistas de lado (f04): cada una, canto y cara con filo, desde la de abajo (en `base`).
    Ids: `ident` (la pila) → `rellena` (las monedas caen una a una, de abajo arriba)."""
    canto = mezcla(color, "#000000", 78)
    monedas = []
    for k in range(n):
        cy = base - ry - k * paso
        monedas.append(f'<g><path d="M{f(cx - rx)} {f(cy)} v{f(paso * .62)} a{f(rx)} {f(ry)} 0 0 0 {f(2 * rx)} 0 v{f(-paso * .62)} Z" '
                       f'fill="{canto}" stroke="{TINTA}" stroke-width="3"/>'
                       f'<ellipse cx="{f(cx)}" cy="{f(cy)}" rx="{f(rx)}" ry="{f(ry)}" fill="{color}" stroke="{TINTA}" stroke-width="3"/>'
                       f'<ellipse cx="{f(cx)}" cy="{f(cy)}" rx="{f(rx * .7)}" ry="{f(ry * .62)}" fill="none" stroke="#fff" '
                       'stroke-opacity=".5" stroke-width="3"/></g>')
    return g(ident, "".join(monedas), 'filter="url(#sombra2)"')


@bloque("dinero", "carrito de la compra, compra, supermercado, precios, cesta, consumo, IPC, inflación",
        "shopping cart, shopping trolley, supermarket, groceries, prices, inflation",
        lambda: carrito(330, 760, 1.0, "carrito1"), origen="f10")
def carrito(x: float, y: float, s: float = 1.0, ident=None, cajas: bool = True) -> str:
    """Carrito de la compra con tres cajas dentro (f10), sin marcas: ~420x320 a escala 1 desde (x, y) (arriba a la
    izquierda). `cajas=False`: vacío."""
    cj = (f'<rect x="70" y="30" width="110" height="90" rx="8" fill="{ACENTO}" stroke="{TINTA}" stroke-width="4"/>'
          f'<rect x="190" y="10" width="80" height="110" rx="8" fill="{mezcla(ACENTO, "#ffffff", 30)}" stroke="{TINTA}" stroke-width="4"/>'
          f'<rect x="280" y="50" width="100" height="70" rx="8" fill="{CASCO}" stroke="{TINTA}" stroke-width="4"/>') if cajas else ""
    cesta = (f'<path d="M0 70 H40 L80 250 H380 L420 110 H52" fill="none" stroke="{TINTA}" stroke-width="12" '
             'stroke-linejoin="round" stroke-linecap="round"/>'
             f'<path d="M60 160 H400 M70 205 H390" stroke="{TINTA}" stroke-width="5"/>'
             + "".join(f'<path d="M{120 + k * 70} 110 V250" stroke="{TINTA}" stroke-width="5"/>' for k in range(4)))
    ruedas = "".join(f'<circle cx="{cx}" cy="292" r="22" fill="{PAPEL}" stroke="{TINTA}" stroke-width="7"/>' for cx in (120, 350))
    return gi(ident, f'<g filter="url(#sombra2)">' + en(x, y, s, cj + cesta + f'<path d="M80 250 L100 270 H380" fill="none" '
                                                         f'stroke="{TINTA}" stroke-width="8"/>' + ruedas) + '</g>')


@bloque("dinero", "etiqueta de precio, precio, oferta, rebajas, cuánto cuesta, coste, cartón",
        "price tag, price, label, sale, discount, cost",
        lambda: etiqueta_precio(360, 800, 360, 150, "1,99 €"), origen="f10")
def etiqueta_precio(x: float, y: float, w: float = 300, h: float = 130, texto: str = "", giro: float = 8, tam=None,
                    color=None, ident=None, contenido: str = "") -> str:
    """Etiqueta de precio de cartón (f10) con agujero y punta a la izquierda; (x, y) = esquina de arriba a la izquierda.
    `texto` (el precio) centrado en la parte ancha (o `contenido`: SVG libre)."""
    tam = tam or ajusta(texto or "0", round(h * .5), w - 90, 800, -1)
    txt = t(x + 50 + (w - 50) / 2, y + h / 2 + tam * .36, tam, esc(texto), color or TINTA, 800, -1, "middle") if texto else ""
    return gi(ident, f'<g filter="url(#sombra2)"><g transform="rotate({giro:g} {f(x + w / 2)} {f(y + h / 2)})">'
                     f'<path d="M{f(x + 50)} {f(y)} H{f(x + w - 14)} a14 14 0 0 1 14 14 V{f(y + h - 14)} a14 14 0 0 1 -14 14 '
                     f'H{f(x + 50)} L{f(x)} {f(y + h / 2)} Z" fill="{PAPEL}" stroke="{TINTA}" stroke-width="5" stroke-linejoin="round"/>'
                     f'<circle cx="{f(x + 42)}" cy="{f(y + h / 2)}" r="11" fill="{PANEL}" stroke="{TINTA}" stroke-width="4"/>'
                     f'{txt}{contenido}</g></g>')


@bloque("dinero", "lata, refresco, bebida, lata de refresco, producto",
        "can, soda can, drink, beverage, tin",
        lambda: lata(470, 860, ACENTO) + lata(560, 860, "#2f5fa8") + lata(650, 860, "#2e7d5b"), origen="d01")
def lata(x: float, yb: float, color=ACENTO, s: float = 1.0, ident=None) -> str:
    """Lata de refresco (d01), 74x120 a escala 1: (x, yb) = esquina de arriba a la izquierda del cuerpo."""
    return gi(ident, en(x, yb, s, f'<rect x="14" y="-8" width="46" height="12" rx="6" fill="{mezcla(color, "#ffffff", 70)}" '
                                  f'stroke="{TINTA}" stroke-width="2.5"/>'
                                  f'<rect x="0" y="0" width="74" height="112" rx="16" fill="{color}" stroke="{TINTA}" stroke-width="3"/>'
                                  '<rect x="8" y="34" width="58" height="34" rx="6" fill="#fff" opacity=".45"/>'
                                  '<rect x="10" y="10" width="8" height="90" rx="4" fill="#fff" opacity=".25"/>'))


@bloque("dinero", "máquina de vending, máquina expendedora, refrescos, negocio, máquina de bebidas",
        "vending machine, snack machine, drinks machine, small business",
        lambda: maquina_vending(390, 640, 1.8, "maquina"), origen="d01")
def maquina_vending(x: float, y: float, s: float = 1.0, ident=None, color_producto=ACENTO) -> str:
    """Máquina de vending (d01), 150x230 a escala 1 desde (x, y) (arriba a la izquierda): carcasa oscura, cristal con
    4 x 3 productos, botonera y cajón de salida."""
    huecos = "".join(f'<rect x="{20 + c * 30}" y="{24 + fi * 34}" width="22" height="24" rx="4" fill="{color_producto}" '
                     f'opacity="{.95 - fi * .15:.2f}"/>' for fi in range(4) for c in range(3))
    return gi(ident, f'<g filter="url(#sombra2)">' + en(x, y, s,
              f'<rect width="150" height="230" rx="18" fill="{CARCASA}"/>'
              f'<rect x="12" y="14" width="104" height="150" rx="8" fill="{mezcla(PAPEL, PANEL, 60)}"/>{huecos}'
              '<path d="M18 20 L60 20 L28 150 L18 150 Z" fill="#fff" opacity=".18"/>'
              f'<rect x="124" y="30" width="16" height="40" rx="4" fill="{TENUE}"/>'
              + "".join(f'<circle cx="132" cy="{86 + k * 14}" r="4" fill="{PANEL}"/>' for k in range(4))
              + f'<rect x="18" y="184" width="92" height="26" rx="6" fill="{PANEL}"/>') + '</g>')
