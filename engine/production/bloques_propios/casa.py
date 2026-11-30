"""Casa y seguridad (k07ab-a, k07): casa de noche con la ventana encendida, ladrones en pictograma (de pie con
pasamontañas, corriendo con el saco, tumbado), esposas y la puerta forzada."""
from __future__ import annotations

from engine.production.bloques import persona

from ._comun import (ACENTO, CARCASA, FUERTE, LUZ, LUZ2, MADERA, MADERA2, MADERA3, PAPEL, TENUE, bloque, defs, esc,
                     en, f, g, gi, mezcla, t, uid)

MURO = mezcla(CARCASA, "#ffffff", 78)
MURO2 = mezcla(CARCASA, "#ffffff", 88)
SILUETA = mezcla(CARCASA, "#000000", 72)
JERSEY = mezcla(CARCASA, "#ffffff", 52)       # medio: se ve sobre fondo claro y a contraluz de la puerta encendida
PASAMONTANAS = mezcla(CARCASA, "#000000", 85)
BORDILLO = mezcla(CARCASA, "#ffffff", 22)


@bloque("casa", "ladrón, ladrón de pie, pasamontañas, robo, intruso, okupa, jersey a rayas, delincuente",
        "burglar, thief, robber, balaclava, intruder, striped sweater, criminal",
        lambda: ladron(400, 900) + ladron(680, 900, brazo="arriba", espejo=True), origen="k07ab-a")
def ladron(cx: float, cy: float, s: float = 1.0, brazo: str = "abajo", giro: float = 0, espejo: bool = False,
           jersey=JERSEY, pompon: bool = True, ident=None) -> str:
    """Ladrón de pie en pictograma sin rasgos (k07ab-a): bloques.persona con jersey a rayas y pasamontañas oscuro con
    la franja clara de los ojos (y pompón). (cx, cy) = centro del tronco, como persona(); brazo: abajo | arriba |
    ambos. `giro`: grados alrededor de (cx, cy)."""
    rayas = "".join(f'<rect x="-44" y="{y}" width="88" height="13" fill="{PASAMONTANAS}" opacity=".75"/>' for y in (-30, -2, 26))
    cabeza = (f'<circle cx="0" cy="-100" r="33" fill="{PASAMONTANAS}" stroke="{mezcla(PAPEL, CARCASA, 80)}" stroke-width="5"/>'
              f'<rect x="-29" y="-110" width="58" height="15" rx="7.5" fill="{TENUE}"/>'
              + (f'<circle cx="0" cy="-137" r="10" fill="{PASAMONTANAS}"/>' if pompon else ''))
    e = -1 if espejo else 1
    return gi(ident, f'<g transform="rotate({giro:g} {f(cx)} {f(cy)})">' + persona(cx, cy, s, jersey, brazo, espejo=espejo)
              + f'<g transform="translate({f(cx)} {f(cy)}) scale({e * s:g} {s:g})">{rayas}{cabeza}</g></g>')


@bloque("casa", "ladrón corriendo, ladrón con saco, huir, robo, botín, escapar, saco de dinero",
        "thief running, burglar with sack, running away, loot bag, escape, robbery",
        lambda: ladron_corre(520, 900, 1.0, "ladron1") + _vel(), origen="k07")
def ladron_corre(cx: float, cy: float, s: float = 1.0, ident=None, espejo: bool = False, saco: bool = True,
                 color=FUERTE, detalle=TENUE) -> str:
    """Ladrón corriendo hacia la derecha con el saco al hombro (k07), pictograma sin cara: gorro y antifaz (`detalle`).
    (cx, cy) = centro del tronco; de la cabeza (y−140·s) a los pies (y+150·s). `espejo`: corre a la izquierda.
    Con lineas_velocidad() detrás se lee «huye»."""
    e = -1 if espejo else 1
    pinta = f'stroke="{color}" stroke-width="26" stroke-linecap="round" stroke-linejoin="round" fill="none"'
    sac = (f'<g><path d="M-30 -62 Q-70 -150 -118 -118 Q-150 -40 -86 -20 Q-46 -14 -30 -62 Z" fill="{MADERA}" '
           f'stroke="{MADERA3}" stroke-width="3"/>'
           f'<path d="M-44 -96 Q-30 -104 -22 -92" stroke="{MADERA2}" stroke-width="8" fill="none" stroke-linecap="round"/>'
           f'<path d="M-104 -96 Q-90 -60 -70 -40" stroke="{MADERA2}" stroke-width="5" fill="none" opacity=".6"/></g>'
           if saco else "")
    brazo_saco = f'<path d="M14 -44 L-20 -78" {pinta}/>' if saco else f'<path d="M14 -44 L-30 -20 L-56 -40" {pinta}/>'
    return gi(ident, f'<g transform="translate({f(cx)} {f(cy)}) scale({e * s:g} {s:g})">'
                     f'<path d="M-6 48 L-56 88 L-112 74" {pinta}/>'
                     f'{sac}{brazo_saco}'
                     f'<g transform="rotate(18)"><rect x="-42" y="-62" width="84" height="122" rx="22" fill="{color}"/></g>'
                     f'<path d="M12 48 L66 96 L84 152" {pinta}/>'
                     f'<path d="M30 -40 L70 -6 L104 -26" {pinta}/>'
                     f'<circle cx="34" cy="-112" r="32" fill="{color}"/>'
                     f'<path d="M0 -118 a34 34 0 0 1 68 0 z" fill="{detalle}"/>'
                     f'<rect x="-4" y="-124" width="76" height="12" rx="6" fill="{detalle}"/>'
                     f'<rect x="4" y="-108" width="64" height="16" rx="8" fill="{detalle}"/>'
                     '</g>')


def _vel():
    return lineas_velocidad(170, 330, (840, 900, 960), "vel1")


@bloque("casa", "líneas de velocidad, rapidez, correr, prisa, movimiento, estela",
        "speed lines, motion lines, fast, running, hurry, trail",
        lambda: lineas_velocidad(300, 780, (860, 920, 980), "vel2"), origen="k07, k07ab-b")
def lineas_velocidad(x0: float, x1: float, ys=(0,), ident=None, color=FUERTE, grosor: float = 9) -> str:
    """Líneas de velocidad discontinuas de x0 a x1 en cada y de `ys` (detrás de algo que corre). Ids: `ident` →
    `flujo` (corren), `aparece`."""
    return g(ident, "".join(f'<line x1="{f(x0)}" y1="{f(y)}" x2="{f(x1)}" y2="{f(y)}"/>' for y in ys),
             f'stroke="{color}" stroke-opacity=".55" stroke-width="{grosor:g}" stroke-linecap="round" stroke-dasharray="34 22"')


@bloque("casa", "ladrón tumbado, en el suelo, derribado, reducido, herido, inmovilizado",
        "thief lying down, on the floor, knocked down, subdued, lying person",
        lambda: ladron_tumbado(540, 900), origen="k07ab-a")
def ladron_tumbado(cx: float, cy: float, s: float = 1.0, jersey=JERSEY, ident=None) -> str:
    """El ladrón de ladron() tumbado boca arriba en el suelo, quieto (k07ab-a): cuerpo de lado y la cabeza con el
    pasamontañas a la izquierda. ~300x90 a escala 1, centrado en (cx, cy)."""
    cuerpo = (f'<path d="M-62 -36 L-118 -86" stroke="{jersey}" stroke-width="24" stroke-linecap="round"/>'
              f'<rect x="20" y="-38" width="118" height="32" rx="14" fill="{jersey}"/>'
              f'<rect x="20" y="6" width="118" height="32" rx="14" fill="{jersey}"/>'
              f'<rect x="-92" y="-44" width="126" height="88" rx="22" fill="{jersey}"/>'
              + "".join(f'<rect x="{dx}" y="-44" width="13" height="88" fill="{PASAMONTANAS}" opacity=".75"/>' for dx in (-60, -30, 0))
              + f'<path d="M-56 30 L16 40" stroke="{PASAMONTANAS}" stroke-width="5" stroke-linecap="round" opacity=".5"/>'
              f'<circle cx="-124" cy="0" r="34" fill="{PASAMONTANAS}" stroke="{mezcla(PAPEL, CARCASA, 80)}" stroke-width="5"/>'
              f'<rect x="-153" y="-9" width="58" height="15" rx="7.5" fill="{TENUE}"/>')
    return gi(ident, en(cx, cy, s, cuerpo))


@bloque("casa", "casa de noche, casa, vivienda, hogar, ventana encendida, robo en casa, allanamiento, legítima defensa",
        "house at night, home, lit window, break-in, burglary, home invasion, self-defense",
        lambda: casa_noche(540, 1300, 1.0, id_ventana="ventana", id_ladron="intruso"), celda=(2, 2), origen="k07ab-a")
def casa_noche(cx: float, suelo: float, s: float = 1.0, ventana: bool = True, dueno: bool = True, puerta: str = "ladron",
               id_ventana=None, id_dueno=None, id_ladron=None, id_puerta=None, ident=None) -> str:
    """Casa de noche (k07ab-a), ~600x630 a escala 1, centrada en cx con el suelo en `suelo`: tejado con alero de color,
    chimenea, muro, ventana encendida con su resplandor y la silueta del dueño a contraluz con un bate en alto
    (`dueno`), y la puerta entreabierta con luz dentro. puerta: ladron (el ladrón dentro, a contraluz) | abierta |
    cerrada. Ids: `id_ventana` (luz de la ventana y resplandor → `enciende`, `late`), `id_dueno`, `id_ladron`
    (→ `aparece`, `entra_*`), `id_puerta`."""
    cv, cp = uid("bp_clv"), uid("bp_clp")
    # coordenadas locales: origen en el pie de la casa, en el centro (la casa original iba de x 50 a 620, suelo 1388)
    X, Y = -335, -1388

    def p(x, y):
        return f"{f(x + X)},{f(y + Y)}"

    tejado = (f'<polygon points="{p(50, 955)} {p(335, 768)} {p(620, 955)}" fill="{CARCASA}" stroke="{ACENTO}" stroke-width="7" '
              'stroke-linejoin="round"/>')
    chimenea = (f'<rect x="{150 + X}" y="{815 + Y}" width="52" height="95" fill="{MURO2}"/>'
                f'<rect x="{142 + X}" y="{805 + Y}" width="68" height="18" rx="4" fill="{CARCASA}"/>')
    muros = (f'<rect x="{80 + X}" y="{940 + Y}" width="510" height="445" fill="{MURO}"/>'
             f'<rect x="{540 + X}" y="{955 + Y}" width="50" height="430" fill="{MURO2}"/>')
    bate = (f'<path d="M80 -78 L52 -196" stroke="{SILUETA}" stroke-width="20" stroke-linecap="round"/>'
            f'<path d="M66 -138 L48 -214" stroke="{SILUETA}" stroke-width="30" stroke-linecap="round"/>')
    luz_v = (f'<rect x="{380 + X}" y="{970 + Y}" width="200" height="190" rx="20" fill="{LUZ}" opacity=".5" filter="url(#bp_luz)"/>'
             f'<rect x="{400 + X}" y="{990 + Y}" width="160" height="150" rx="8" fill="{LUZ}"/>') if ventana else \
        f'<rect x="{400 + X}" y="{990 + Y}" width="160" height="150" rx="8" fill="{SILUETA}"/>'
    vent = (f'<clipPath id="{cv}"><rect x="{400 + X}" y="{990 + Y}" width="160" height="150" rx="8"/></clipPath>'
            + gi(id_ventana, luz_v)
            + (gi(id_dueno, f'<g clip-path="url(#{cv})">{persona(470 + X, 1112 + Y, .5, SILUETA, "arriba", extra=bate)}</g>')
               if dueno and ventana else "")
            + f'<path d="M{480 + X} {992 + Y} V{1138 + Y} M{402 + X} {1065 + Y} H{558 + X}" stroke="{MURO2}" stroke-width="7"/>'
            f'<rect x="{400 + X}" y="{990 + Y}" width="160" height="150" rx="8" fill="none" stroke="{MURO2}" stroke-width="8"/>'
            f'<rect x="{388 + X}" y="{1138 + Y}" width="184" height="16" rx="5" fill="{BORDILLO}"/>')
    if puerta == "cerrada":
        pu = (f'<rect x="{120 + X}" y="{1105 + Y}" width="170" height="280" fill="{MADERA2}" stroke="{CARCASA}" stroke-width="8"/>'
              f'<circle cx="{262 + X}" cy="{1250 + Y}" r="8" fill="{ACENTO}"/>')
    else:
        dentro = (gi(id_ladron, f'<g clip-path="url(#{cp})">{ladron(212 + X, 1262 + Y, .9, brazo="arriba")}</g>')
                  if puerta == "ladron" else "")
        pu = (f'<clipPath id="{cp}"><rect x="{120 + X}" y="{1105 + Y}" width="170" height="280"/></clipPath>'
              f'<rect x="{120 + X}" y="{1105 + Y}" width="170" height="280" fill="{LUZ2}"/>{dentro}'
              f'<rect x="{120 + X}" y="{1105 + Y}" width="170" height="280" fill="none" stroke="{CARCASA}" stroke-width="8"/>'
              f'<polygon points="{p(120, 1105)} {p(66, 1124)} {p(66, 1368)} {p(120, 1385)}" fill="{MADERA2}" '
              f'stroke="{CARCASA}" stroke-width="5" stroke-linejoin="round"/>'
              f'<circle cx="{79 + X}" cy="{1250 + Y}" r="6" fill="{ACENTO}"/>')
    suelo_l = f'<path d="M{40 + X} {1388 + Y} H{625 + X}" stroke="{BORDILLO}" stroke-width="7" stroke-linecap="round"/>'
    cuerpo = (f'<g filter="url(#sombra)">{chimenea}{tejado}{muros}</g>{vent}{gi(id_puerta, pu)}{suelo_l}')
    return gi(ident, defs("luz") + en(cx, suelo, s, cuerpo))


@bloque("casa", "esposas, detenido, detención, policía, arresto, condena, cárcel",
        "handcuffs, arrested, arrest, police, detention, jail, conviction",
        lambda: esposas(540, 900, 1.0, "esposas1"), origen="k07")
def esposas(cx: float, cy: float, s: float = 1.0, ident=None, giro: float = -12) -> str:
    """Esposas de acero (k07): dos aros con su cierre y la cadena, ~320x140 a escala 1, centradas en (cx, cy)."""
    acero, oscuro, claro = "#9aa6bd", "#6c7891", "#e3e8f1"
    return gi(ident, f'<g filter="url(#sombra2)"><g transform="translate({f(cx)} {f(cy)}) scale({s:g}) rotate({giro:g})">'
                     f'<g fill="none" stroke="{acero}" stroke-width="24"><circle cx="-92" cy="0" r="64"/><circle cx="92" cy="0" r="64"/></g>'
                     f'<g fill="none" stroke="{claro}" stroke-width="6" opacity=".8"><path d="M-140 -26 a56 56 0 0 1 40 -36"/>'
                     '<path d="M44 -26 a56 56 0 0 1 40 -36"/></g>'
                     f'<g fill="none" stroke="{oscuro}" stroke-width="5"><circle cx="-92" cy="0" r="52"/><circle cx="92" cy="0" r="52"/></g>'
                     f'<rect x="-52" y="-30" width="40" height="44" rx="8" fill="{oscuro}"/><rect x="12" y="-30" width="40" height="44" rx="8" fill="{oscuro}"/>'
                     f'<g fill="none" stroke="{acero}" stroke-width="9"><ellipse cx="-14" cy="-8" rx="14" ry="9"/><ellipse cx="14" cy="-8" rx="14" ry="9"/></g>'
                     '</g></g>')


@bloque("casa", "puerta forzada, puerta abierta, allanamiento, entrar sin permiso, cerradura rota, okupación",
        "forced door, broken lock, break-in, door ajar, trespassing, unauthorized entry",
        lambda: puerta_forzada(540, 1300, 1.0, "SIN PERMISO", ident="puerta"), celda=(1, 2), origen="k07")
def puerta_forzada(cx: float, suelo: float, s: float = 1.0, rotulo: str | None = None, ident=None, id_luz=None) -> str:
    """Trozo de fachada con la puerta abierta hacia dentro, luz cálida dentro y el marco astillado a la altura de la
    cerradura (k07), ~380x660 a escala 1, centrado en cx con el suelo en `suelo`. `rotulo`: texto arriba del muro
    («SIN PERMISO»). Ids: `id_luz` (la luz de dentro → `enciende`)."""
    X, Y = -280, -1300
    x0, x1, y0, y1 = 90 + X, 470 + X, 640 + Y, 1300 + Y
    dx0, dx1, dy0 = 180 + X, 380 + X, 900 + Y
    cuerpo = (f'<g filter="url(#sombra)"><rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" rx="10" fill="{MURO}"/></g>'
              f'<rect x="{dx0 - 18}" y="{dy0 - 18}" width="{dx1 - dx0 + 36}" height="{y1 - dy0 + 18}" rx="6" fill="{MURO2}"/>'
              + gi(id_luz, f'<rect x="{dx0}" y="{dy0}" width="{dx1 - dx0}" height="{y1 - dy0}" fill="{LUZ}" opacity=".9"/>')
              + f'<path d="M{dx0} {dy0} L{dx0 + 90} {dy0 + 36} L{dx0 + 90} {y1 - 20} L{dx0} {y1} Z" fill="{MADERA}"/>'
              f'<path d="M{dx0 + 90} {dy0 + 36} L{dx0 + 98} {dy0 + 40} L{dx0 + 98} {y1 - 24} L{dx0 + 90} {y1 - 20} Z" fill="{MADERA2}"/>'
              f'<path d="M{dx1} {dy0 + 150} l26 14 l-18 10 l28 16 l-26 8 l20 18 l-30 -2" fill="none" stroke="{PAPEL}" '
              'stroke-width="7" stroke-linejoin="round"/>'
              f'<path d="M{dx1 + 4} {dy0 + 120} l40 -26 M{dx1 + 8} {dy0 + 230} l44 22" stroke="{ACENTO}" stroke-width="7" '
              'stroke-linecap="round"/>'
              f'<rect x="{x0 - 20}" y="{y1}" width="{x1 - x0 + 40}" height="10" rx="5" fill="{BORDILLO}"/>'
              + (t((x0 + x1) / 2, y0 + 110, 46, esc(rotulo), PAPEL, 900, 3, "middle") if rotulo else ""))
    return gi(ident, en(cx, suelo, s, cuerpo))


