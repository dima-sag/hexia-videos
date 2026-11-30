"""Gente y manos (f09, k07ab-a, k08): currante en pictograma, puño, mano abierta y bocadillo de diálogo.
(La persona tipo señal básica es bloques.persona; los ladrones, en casa.py.)"""
from __future__ import annotations

from ._comun import ACENTO, CASCO, MARINO, PAPEL, TINTA, bloque, en, f, g, gi


@bloque("gente", "currante, trabajador, obrero, empleado, casco, chaleco, construcción, paro, asalariado",
        "worker, laborer, employee, hard hat, safety vest, construction worker, blue collar",
        lambda: currante(400, 1080, .9) + currante(660, 1080, .9, "#2f5d8a"), origen="f09")
def currante(cx: float, pie: float, s: float = 1.0, chaleco=ACENTO, casco=CASCO, ident=None) -> str:
    """Currante en pictograma sin rasgos (f09): casco amarillo, chaleco con dos bandas reflectantes, piernas, brazos y
    cabeza de tinta, con filo de tinta y sombra. Pies en (cx, pie); a escala 1 mide ~325 px de alto y ~125 de ancho."""
    k = (f'<rect x="-36" y="-128" width="30" height="128" rx="13" fill="{TINTA}"/>'
         f'<rect x="6" y="-128" width="30" height="128" rx="13" fill="{TINTA}"/>'
         f'<path d="M-40 -6 h38 v6 h-38 z M2 -6 h40 v6 h-40 z" fill="{TINTA}"/>'
         f'<path d="M-44 -224 L-62 -118" stroke="{TINTA}" stroke-width="24" stroke-linecap="round"/>'
         f'<path d="M44 -224 L62 -118" stroke="{TINTA}" stroke-width="24" stroke-linecap="round"/>'
         f'<rect x="-50" y="-244" width="100" height="134" rx="24" fill="{chaleco}" stroke="{TINTA}" stroke-width="5"/>'
         f'<rect x="-50" y="-190" width="100" height="11" fill="{PAPEL}" opacity=".92"/>'
         f'<rect x="-50" y="-160" width="100" height="11" fill="{PAPEL}" opacity=".92"/>'
         f'<path d="M0 -244 V-110" stroke="{TINTA}" stroke-width="4" opacity=".55"/>'
         f'<rect x="-50" y="-244" width="100" height="134" rx="24" fill="none" stroke="{TINTA}" stroke-width="5"/>'
         f'<circle cx="0" cy="-282" r="33" fill="{TINTA}"/>'
         f'<path d="M-38 -290 a38 36 0 0 1 76 0 z" fill="{casco}" stroke="{TINTA}" stroke-width="4.5" stroke-linejoin="round"/>'
         f'<rect x="-48" y="-295" width="96" height="11" rx="5.5" fill="{casco}" stroke="{TINTA}" stroke-width="4"/>'
         f'<path d="M0 -324 V-296" stroke="{TINTA}" stroke-width="4" opacity=".6"/>')
    return g(ident, en(cx, pie, s, k), 'filter="url(#sombra2)"')


@bloque("gente", "puño, puñetazo, pelea, golpe, fuerza, rabia, agresión",
        "fist, punch, fight, hit, strength, anger, aggression",
        lambda: puno(440, 900, 1.0, -8) + puno(660, 900, .8, 16, PAPEL), origen="k07ab-a")
def puno(cx: float, cy: float, s: float = 1.0, giro: float = 0, color=ACENTO, borde=TINTA, ident=None) -> str:
    """Puño cerrado de frente (k07ab-a), pictograma: cuatro nudillos, pulgar cruzado y muñeca; ~120x140 a escala 1
    centrado en (cx, cy). Ids: `ident` → `late` (amenaza), `pop`, `balancea`."""
    return gi(ident, f'<g transform="translate({f(cx)} {f(cy)}) rotate({giro:g}) scale({s:g})" filter="url(#sombra2)">'
                     f'<rect x="-34" y="34" width="68" height="56" rx="14" fill="{color}" stroke="{borde}" stroke-width="5"/>'
                     f'<rect x="-58" y="-46" width="116" height="92" rx="26" fill="{color}" stroke="{borde}" stroke-width="5"/>'
                     + "".join(f'<path d="M{x} -46 v34" stroke="{borde}" stroke-width="5" stroke-linecap="round"/>' for x in (-29, 0, 29))
                     + f'<path d="M-52 6 h62 a14 14 0 0 1 0 28 h-48" fill="{color}" stroke="{borde}" stroke-width="5" '
                       'stroke-linecap="round" stroke-linejoin="round"/></g>')


@bloque("gente", "mano abierta, palma, empujón, alto, stop, saludo, parar",
        "open hand, palm, push, stop, halt, wave, hand up",
        lambda: mano_abierta(540, 900, 1.2), origen="k07ab-a")
def mano_abierta(cx: float, cy: float, s: float = 1.0, giro: float = 0, color=PAPEL, borde=TINTA, ident=None) -> str:
    """Mano abierta enseñando la palma (k07ab-a), pictograma sin rasgos: cuatro dedos, pulgar, palma y muñeca;
    ~150x180 a escala 1 centrada en (cx, cy). El empujón, el «alto»."""
    dedos = "".join(f'<rect x="{x}" y="{-118 + dy}" width="24" height="{74 - dy}" rx="12" fill="{color}" stroke="{borde}" '
                    'stroke-width="4"/>' for x, dy in ((-50, 18), (-24, 0), (2, 4), (28, 22)))
    return gi(ident, f'<g transform="translate({f(cx)} {f(cy)}) rotate({giro:g}) scale({s:g})" filter="url(#sombra2)">{dedos}'
                     f'<path d="M-46 -40 L-90 -78 Q-104 -66 -94 -50 L-58 4" fill="{color}" stroke="{borde}" stroke-width="4" '
                     'stroke-linejoin="round"/>'
                     f'<rect x="-54" y="-58" width="108" height="92" rx="30" fill="{color}" stroke="{borde}" stroke-width="4"/>'
                     f'<rect x="-34" y="26" width="68" height="34" rx="10" fill="{color}" stroke="{borde}" stroke-width="4"/></g>')


@bloque("gente", "bocadillo, globo de diálogo, frase, decir, hablar, gritar, cómic, pensar",
        "speech bubble, speech balloon, dialogue, saying, talking, comic",
        lambda: bocadillo(300, 760, 800, 960, (400, 470, (360, 1060)), ident="bocata",
                          contenido=_txt(550, 885, "¡VEN AQUÍ!")), origen="k07ab-a, k08")
def bocadillo(x0: float, y0: float, x1: float, y1: float, cola=None, r: float = 40, color=PAPEL, borde=None,
              contenido: str = "", ident=None) -> str:
    """Bocadillo de diálogo redondeado de (x0, y0) a (x1, y1) con la cola en el borde de abajo: cola = (x_base_izq,
    x_base_dcha, (x_punta, y_punta)); None = sin cola. Relleno `color` con sombra; `borde`: con contorno (o solo
    contorno si color="none"). `contenido`: el texto (bloques.t) que va encima. Ids: `ident` → `pop`."""
    if cola:
        a, b, (px, py) = cola
        fondo = f"H{f(b)} L{f(px)} {f(py)} L{f(a)} {f(y1)} "
    else:
        fondo = ""
    d = (f"M{f(x0 + r)} {f(y0)} H{f(x1 - r)} A{f(r)} {f(r)} 0 0 1 {f(x1)} {f(y0 + r)} V{f(y1 - r)} A{f(r)} {f(r)} 0 0 1 "
         f"{f(x1 - r)} {f(y1)} {fondo}H{f(x0 + r)} A{f(r)} {f(r)} 0 0 1 {f(x0)} {f(y1 - r)} V{f(y0 + r)} "
         f"A{f(r)} {f(r)} 0 0 1 {f(x0 + r)} {f(y0)} Z")
    trazo = f' stroke="{borde}" stroke-width="6" stroke-linejoin="round"' if borde else ""
    return g(ident, f'<path d="{d}" fill="{color}"{trazo} filter="url(#sombra)"/>' + contenido)


def _txt(x, y, s):
    from ._comun import ROJO, t
    return t(x, y, 84, s, ROJO, 800, -1, "middle")


# ------------------------------------------------------------------------------------------------ subasta (f30)
BUTACA = "#8c2a35"   # terciopelo granate


@bloque("gente", "pujador, público de espaldas, sala de subastas, butaca, espectador, fila de público, platea, cine, teatro",
        "bidder, audience from behind, auction room, theatre seat, spectator, row of seats",
        lambda: "".join(paleta_puja(x, 1180, 1.6, l, c) + pujador(x, 1180, 1.6)
                        for x, l, c in ((330, 1, MARINO), (750, -1, ACENTO))), origen="f30")
def pujador(cx: float, base: float, s: float = 1.0, color=MARINO, butaca=BUTACA, silueta=None, ident=None) -> str:
    """Pictograma sentado visto DE ESPALDAS (f30, la sala de subastas): cabeza y tronco sin rasgos y el respaldo de la
    butaca de terciopelo con su filo dorado. (cx, base) = el pie del respaldo; a escala 1 mide ~116 x 220 px.
    `silueta=<color>`: las mismas formas planas, sin filos, para la capa que «apaga» la fila (`enciende`).
    Con la paleta: dibuja antes `paleta_puja` (queda detrás del tronco y, al bajarla, se esconde tras el respaldo)."""
    if silueta:
        k = (f'<rect x="-46" y="-150" width="92" height="122" rx="30" fill="{silueta}"/>'
             f'<circle cx="0" cy="-186" r="34" fill="{silueta}"/>'
             f'<rect x="-58" y="-78" width="116" height="78" rx="14" fill="{silueta}"/>')
        return gi(ident, en(cx, base, s, k))
    k = (f'<rect x="-46" y="-150" width="92" height="122" rx="30" fill="{color}" stroke="{TINTA}" stroke-width="4"/>'
         f'<circle cx="0" cy="-186" r="34" fill="{color}" stroke="{TINTA}" stroke-width="4"/>'
         f'<rect x="-58" y="-78" width="116" height="78" rx="14" fill="{butaca}" stroke="{TINTA}" stroke-width="4"/>'
         f'<path d="M-46 -70 H46" stroke="#e2b85a" stroke-width="5" stroke-linecap="round"/>'
         f'<path d="M-40 -56 V-8 M-14 -56 V-8 M14 -56 V-8 M40 -56 V-8" stroke="#000" stroke-opacity=".14" stroke-width="5"/>')
    return gi(ident, en(cx, base, s, k))


def paleta_centro(cx: float, base: float, s: float = 1.0, lado: int = 1) -> tuple[float, float]:
    """Centro de la caja de `paleta_puja` (el que usa el motor para girar con `mueve`)."""
    return cx + 62 * s * lado, base - 235 * s


def paleta_baja(cx: float, base: float, s: float = 1.0, lado: int = 1) -> dict:
    """El `mueve` que BAJA la paleta (cae, se encoge y se ladea hacia dentro hasta quedar escondida tras el tronco y el
    respaldo) y el transform SVG del mismo estado final, para dibujarla ya bajada en las escenas siguientes:
    {'dy', 'escala', 'giro', 'transform'}."""
    px, py = paleta_centro(cx, base, s, lado)
    dy, k, giro = 170 * s, .6, -15 * lado
    return {"dy": round(dy, 1), "escala": k, "giro": giro,
            "transform": f"translate(0 {f(dy)}) translate({f(px)} {f(py)}) scale({k}) rotate({giro}) translate({f(-px)} {f(-py)})"}


@bloque("gente", "paleta de puja, puja, subasta, levantar la mano, votar, paleta con número, pujar",
        "bidding paddle, auction paddle, bid, raise hand, vote, paddle",
        lambda: paleta_puja(400, 1150, 2.2, -1, MARINO) + paleta_puja(680, 1150, 2.2, 1, ACENTO, "2"), origen="f30")
def paleta_puja(cx: float, base: float, s: float = 1.0, lado: int = 1, color=ACENTO, texto: str = "€", brazo=MARINO,
                ident=None) -> str:
    """Brazo en alto con la paleta de puja redonda (f30), para un `pujador` sentado en (cx, base); `lado` 1 = mano
    derecha, -1 = izquierda. Ids: `ident` → `flota`/`balancea` (pujar), `mueve` con `paleta_baja(...)` (la baja y se
    esconde tras el respaldo), `late`."""
    x = 62 * lado
    k = (f'<path d="M{30 * lado} -132 L{x} -236" stroke="{brazo}" stroke-width="22" stroke-linecap="round"/>'
         f'<path d="M{x} -236 V-266" stroke="{TINTA}" stroke-width="8" stroke-linecap="round"/>'
         f'<circle cx="{x}" cy="-300" r="38" fill="{color}" stroke="{TINTA}" stroke-width="5"/>'
         f'<circle cx="{x}" cy="-300" r="29" fill="none" stroke="#fff" stroke-opacity=".55" stroke-width="3"/>')
    from ._comun import t
    k += t(x, -286, 40 if len(texto) < 2 else 30, texto, "#fff", 900, 0, "middle")
    return gi(ident, en(cx, base, s, k))
