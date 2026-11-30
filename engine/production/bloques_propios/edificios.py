"""Edificios y monumentos (m08, m09, f10, x15): iconos dibujados a mano de museos y monumentos de Madrid y de sus
escapadas (planos, con trazo de tinta, como un mapa ilustrado), el edificio oficial genérico y la tienda con toldo.

Los monumentos se dibujan en coordenadas locales (suelo en y=0, centrados en x=0, ~120x80) y se ponen con
(cx, suelo, s): a s=1 miden ~125 px de ancho; en un mapa van a s≈0,6-0,8 y en grande, a s≈2. Llevan su sombrita en
el suelo (`sombra=False` para quitarla). Los colores de la piedra, el ladrillo o la pizarra son los suyos de verdad;
el trazo es la tinta del estilo."""
from __future__ import annotations

import math

from ._comun import ACENTO, AGUA, PANEL, PAPEL, ROJO, TINTA, ajusta, bloque, en, esc, f, gi, mezcla, t

SUAVE = mezcla(TINTA, "#ffffff", 82)
PIEDRA, PIEDRA_O, TEJA, PIZARRA = "#efe0c4", "#d8c19b", "#c8693e", "#4b505e"
HOJA, HOJA_O, BLANCO = "#5d9b4e", "#3f7a3a", "#fffdf8"
LADRILLO, CRISTAL, SALMON = "#c9785a", "#bfe0ea", "#f0b9a2"
VERDE, NARANJA = "#2f8f57", "#ef8a1f"
TR = f'stroke="{TINTA}" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"'


def _pon(cuerpo, cx, suelo, s, ident, sombra, ancho_=124):
    sb = (f'<ellipse cx="{f(cx)}" cy="{f(suelo + 3 * s)}" rx="{f(ancho_ * .5 * s)}" ry="{f(7 * s)}" fill="{TINTA}" '
          'opacity=".10"/>' if sombra else "")
    return gi(ident, sb + en(cx, suelo, s, cuerpo))


def _ej(fn, **kw):
    return lambda: fn(540, 960, 2.4, **kw)


# ------------------------------------------------------------------------------------------------ museos (m09)
@bloque("edificios", "Museo del Prado, Prado, museo, pinacoteca, Madrid, Villanueva, pórtico, columnas, ladrillo",
        "Prado Museum, museum, art gallery, Madrid, portico, columns, brick building", _ej(lambda *a, **k: museo_prado(*a, **k)),
        origen="m09")
def museo_prado(cx: float, suelo: float, s: float = 1.0, ident=None, sombra: bool = True) -> str:
    """Museo del Prado (m09): edificio Villanueva de ladrillo con el pórtico de columnas de piedra en el centro."""
    nichos = "".join(f'<path d="M{x},-14 V-30 A5,5 0 0 1 {x + 10},-30 V-14 Z" fill="{SUAVE}"/>' for x in (-54, -42, -30, 20, 32, 44))
    cols = "".join(f'<rect x="{x}" y="-50" width="5" height="40" fill="{BLANCO}" {TR}/>' for x in range(-20, 22, 8))
    return _pon(f'<rect x="-62" y="-10" width="124" height="10" fill="{PIEDRA_O}" {TR}/>'
                f'<rect x="-60" y="-44" width="120" height="34" fill="{LADRILLO}" {TR}/>'
                f'<rect x="-62" y="-50" width="124" height="6" fill="{PIEDRA}" {TR}/>' + nichos
                + f'<rect x="-25" y="-10" width="50" height="4" fill="{PIEDRA}"/>' + cols
                + f'<rect x="-27" y="-58" width="54" height="8" fill="{PIEDRA}" {TR}/>'
                f'<rect x="-20" y="-68" width="40" height="10" fill="{PIEDRA}" {TR}/>'
                f'<line x1="-14" y1="-63" x2="14" y2="-63" stroke="{PIEDRA_O}" stroke-width="3"/>', cx, suelo, s, ident, sombra)


@bloque("edificios", "Museo Reina Sofía, Reina Sofía, museo de arte moderno, Madrid, ascensores de cristal, Sabatini",
        "Reina Sofia Museum, modern art museum, Madrid, glass elevators", _ej(lambda *a, **k: museo_reina_sofia(*a, **k)),
        origen="m09")
def museo_reina_sofia(cx: float, suelo: float, s: float = 1.0, ident=None, sombra: bool = True) -> str:
    """Museo Reina Sofía (m09): el antiguo hospital (bloque de piedra con ventanas en rejilla) y sus dos torres de
    ascensores de cristal."""
    vent = "".join(f'<rect x="{x}" y="{y}" width="6" height="8" fill="{SUAVE}"/>' for x in range(-54, 22, 11) for y in (-52, -38, -24))

    def torre(x):
        return (f'<rect x="{x}" y="-80" width="15" height="80" fill="{CRISTAL}" {TR}/>'
                + "".join(f'<line x1="{x + 2}" y1="{y}" x2="{x + 13}" y2="{y}" stroke="#86b6d0" stroke-width="2"/>'
                          for y in range(-72, 0, 10)))
    return _pon(f'<rect x="-60" y="-62" width="88" height="62" fill="#ead9bb" {TR}/>'
                f'<rect x="-62" y="-66" width="92" height="5" fill="{PIEDRA_O}" {TR}/>' + vent
                + f'<path d="M-24,0 V-12 A6,6 0 0 1 -12,-12 V0 Z" fill="{SUAVE}"/>' + torre(32) + torre(49), cx, suelo, s, ident, sombra)


@bloque("edificios", "Museo Thyssen, Thyssen, palacio de Villahermosa, museo, Madrid, fachada salmón",
        "Thyssen Museum, palace museum, Madrid, salmon facade", _ej(lambda *a, **k: museo_thyssen(*a, **k)), origen="m09")
def museo_thyssen(cx: float, suelo: float, s: float = 1.0, ident=None, sombra: bool = True) -> str:
    """Museo Thyssen (m09): el palacio de Villahermosa, fachada salmón con dos plantas de balcones y la puerta."""
    vent = "".join(f'<rect x="{x}" y="{y}" width="8" height="12" fill="{BLANCO}" {TR}/>'
                   for x in (-46, -30, -14, 6, 22, 38) for y in (-44, -24))
    return _pon(f'<rect x="-56" y="-54" width="112" height="54" fill="{SALMON}" {TR}/>'
                f'<rect x="-59" y="-60" width="118" height="6" fill="{PIEDRA}" {TR}/>' + vent
                + f'<path d="M-6,0 V-16 A6,6 0 0 1 6,-16 V0 Z" fill="{SUAVE}"/>'
                f'<line x1="-56" y1="-8" x2="56" y2="-8" stroke="#d9957d" stroke-width="3"/>', cx, suelo, s, ident, sombra)


@bloque("edificios", "Palacio Real, palacio, Madrid, monarquía, Casa Real, fachada blanca, balaustrada",
        "Royal Palace, palace, Madrid, royal residence, white facade", _ej(lambda *a, **k: palacio_real(*a, **k)), origen="m09")
def palacio_real(cx: float, suelo: float, s: float = 1.0, ident=None, sombra: bool = True) -> str:
    """Palacio Real (m09): blanco y largo, con pilastras, balaustrada arriba y el cuerpo central más alto."""
    vent = "".join(f'<rect x="{x}" y="{y}" width="6" height="10" fill="{SUAVE}"/>'
                   for x in range(-56, 58, 10) if abs(x + 3) > 12 for y in (-40, -22))
    bal = "".join(f'<rect x="{x}" y="-58" width="3" height="6" fill="{TINTA}"/>' for x in range(-60, 62, 8))
    return _pon(f'<rect x="-64" y="-52" width="128" height="52" fill="#f6f1e8" {TR}/>'
                f'<rect x="-64" y="-12" width="128" height="12" fill="{PIEDRA_O}" {TR}/>' + vent + bal
                + f'<line x1="-64" y1="-58" x2="64" y2="-58" {TR}/>'
                f'<rect x="-16" y="-66" width="32" height="66" fill="#f6f1e8" {TR}/>'
                f'<path d="M-16,-66 L0,-76 L16,-66 Z" fill="{PIEDRA}" {TR}/>'
                f'<path d="M-6,0 V-16 A6,6 0 0 1 6,-16 V0 Z" fill="{SUAVE}"/>'
                f'<rect x="-6" y="-48" width="12" height="18" rx="6" fill="{SUAVE}"/>', cx, suelo, s, ident, sombra, 132)


@bloque("edificios", "Museo Arqueológico, museo, escalinata, columnas, frontón, Biblioteca Nacional, Madrid, templo clásico",
        "Archaeological Museum, museum, neoclassical building, columns, pediment, Madrid",
        _ej(lambda *a, **k: museo_arqueologico(*a, **k)), origen="m09")
def museo_arqueologico(cx: float, suelo: float, s: float = 1.0, ident=None, sombra: bool = True) -> str:
    """Museo Arqueológico Nacional (m09): escalinata, columnas y frontón (vale para cualquier edificio neoclásico)."""
    cols = "".join(f'<rect x="{x}" y="-50" width="6" height="36" fill="{BLANCO}" {TR}/>' for x in range(-33, 34, 13))
    return _pon(f'<rect x="-62" y="-50" width="124" height="36" fill="{PIEDRA}" {TR}/>'
                f'<path d="M-46,-6 H46 V0 H-46 Z M-40,-12 H40 V-6 H-40 Z" fill="{PIEDRA_O}" {TR}/>'
                f'<rect x="-38" y="-14" width="76" height="2" fill="{PIEDRA_O}"/>' + cols
                + f'<rect x="-40" y="-56" width="80" height="6" fill="{PIEDRA}" {TR}/>'
                f'<path d="M-42,-56 L0,-78 L42,-56 Z" fill="{PIEDRA}" {TR}/>'
                f'<path d="M-26,-60 L0,-72 L26,-60 Z" fill="{PIEDRA_O}"/>'
                + "".join(f'<rect x="{x}" y="-40" width="6" height="12" fill="{SUAVE}"/>' for x in (-56, -48, 42, 50)),
                cx, suelo, s, ident, sombra)


@bloque("edificios", "Museo del Traje, edificio moderno, años 70, museo, Madrid, Ciudad Universitaria",
        "Costume Museum, modern building, 1970s architecture, museum, Madrid",
        _ej(lambda *a, **k: museo_traje(*a, **k)), origen="m09")
def museo_traje(cx: float, suelo: float, s: float = 1.0, ident=None, sombra: bool = True) -> str:
    """Museo del Traje (m09): edificio moderno de los 70, losas horizontales, banda de cristal y pilotes, con un árbol."""
    return _pon(f'<rect x="-60" y="-56" width="120" height="12" fill="#d6d1c7" {TR}/>'
                f'<rect x="-56" y="-44" width="112" height="18" fill="{CRISTAL}" {TR}/>'
                + "".join(f'<line x1="{x}" y1="-44" x2="{x}" y2="-26" stroke="#86b6d0" stroke-width="2"/>' for x in range(-44, 56, 12))
                + f'<rect x="-60" y="-26" width="120" height="10" fill="#d6d1c7" {TR}/>'
                + "".join(f'<rect x="{x}" y="-16" width="5" height="16" fill="{SUAVE}"/>' for x in (-50, -26, -2, 22, 46))
                + f'<path d="M-70,0 H70" {TR}/>'
                f'<circle cx="-72" cy="-14" r="11" fill="{HOJA}" {TR}/><line x1="-72" y1="-3" x2="-72" y2="0" {TR}/>',
                cx, suelo, s, ident, sombra, 150)


@bloque("edificios", "Museo Sorolla, casa museo, pintor, paleta de pintor, jardín, Madrid",
        "Sorolla Museum, house museum, painter, painter's palette, garden, Madrid",
        _ej(lambda *a, **k: museo_sorolla(*a, **k)), origen="m09")
def museo_sorolla(cx: float, suelo: float, s: float = 1.0, ident=None, sombra: bool = True) -> str:
    """Museo Sorolla (m09): la casa con tejado de teja, el jardín delante y una paleta de pintor."""
    paleta = (f'<path d="M30,-6 C14,-6 12,-30 34,-34 C56,-38 70,-24 62,-12 C58,-6 52,-12 48,-8 C44,-4 42,-6 30,-6 Z" '
              f'fill="#f3dcae" {TR}/>'
              + "".join(f'<circle cx="{x}" cy="{y}" r="4" fill="{c}"/>'
                        for x, y, c in ((30, -24, "#ef3340"), (40, -29, NARANJA), (52, -27, AGUA), (58, -18, VERDE))))
    return _pon(f'<rect x="-58" y="-56" width="78" height="56" fill="#f4ead6" {TR}/>'
                f'<path d="M-62,-56 L-19,-76 L24,-56 Z" fill="{TEJA}" {TR}/>'
                + "".join(f'<rect x="{x}" y="-44" width="9" height="13" fill="{SUAVE}"/>' for x in (-48, -30, -12, 4))
                + f'<path d="M-24,0 V-18 A6,6 0 0 1 -12,-18 V0 Z" fill="{SUAVE}"/>'
                f'<circle cx="-54" cy="-10" r="10" fill="{HOJA}" {TR}/><circle cx="12" cy="-10" r="10" fill="{HOJA}" {TR}/>'
                + paleta, cx, suelo, s, ident, sombra, 140)


# ------------------------------------------------------------------------------------------------ escapadas (m08)
@bloque("edificios", "acueducto, Segovia, arcos, romano, monumento, Patrimonio de la Humanidad",
        "aqueduct, Segovia, Roman arches, monument, World Heritage",
        _ej(lambda *a, **k: acueducto(*a, **k)), origen="m08")
def acueducto(cx: float, suelo: float, s: float = 1.0, ident=None, sombra: bool = True) -> str:
    """Acueducto (Segovia, m08): dos pisos de arcos de piedra."""
    d = ("M-56,0 V-70 H56 V0 Z"
         + "".join(f" M{f(-56 + 6 + i * 22.4)},0 V-30 A8.2,8.2 0 0 1 {f(-56 + 6 + i * 22.4 + 16.4)},-30 V0 Z" for i in range(5))
         + "".join(f" M{f(-56 + 5 + i * 13.8)},-44 V-56 A4.4,4.4 0 0 1 {f(-56 + 5 + i * 13.8 + 8.8)},-56 V-44 Z" for i in range(8)))
    return _pon(f'<path d="{d}" fill="{PIEDRA}" fill-rule="evenodd" {TR}/>'
                f'<line x1="-56" y1="-62" x2="56" y2="-62" stroke="{PIEDRA_O}" stroke-width="3"/>', cx, suelo, s, ident, sombra, 116)


@bloque("edificios", "muralla, Ávila, torres, almenas, castillo, ciudad amurallada, medieval",
        "city walls, Avila, towers, battlements, castle, walled city, medieval",
        _ej(lambda *a, **k: muralla_torres(*a, **k)), origen="m08")
def muralla_torres(cx: float, suelo: float, s: float = 1.0, pref: str | None = None, ident=None, sombra: bool = True) -> str:
    """Muralla con almenas y cinco torres (Ávila, m08): lienzo almenado, cuatro cubos redondos y la torre de la puerta.
    Ids: con `pref`, cada torre en <g id="{pref}_t0…t4"> (la 2 es la de la puerta) → `pop` una a una («saltan»)."""
    almenas = "".join(f'<rect x="{-60 + i * 12}" y="-44" width="7" height="8" fill="{PIEDRA}" {TR}/>' for i in range(10))
    lienzo = (almenas + f'<rect x="-60" y="-38" width="120" height="38" fill="{PIEDRA}" {TR}/>'
              f'<path d="M-9,0 V-16 A9,9 0 0 1 9,-16 V0 Z" fill="{SUAVE}"/>')
    torres = ""
    for k, x in enumerate((-56, -28, 0, 28, 56)):
        if x == 0:
            continue
        cub = (f'<path d="M{x - 10},0 V-56 H{x + 10} V0 Z" fill="{PIEDRA}" {TR}/>'
               + "".join(f'<rect x="{x - 11 + j * 8}" y="-63" width="6" height="8" fill="{PIEDRA}" {TR}/>' for j in range(3))
               + f'<line x1="{x - 10}" y1="-30" x2="{x + 10}" y2="-30" stroke="{PIEDRA_O}" stroke-width="3"/>')
        torres += gi(f"{pref}_t{k}" if pref else None, cub)
    puerta = (f'<path d="M-14,0 V-62 H14 V0 Z" fill="{PIEDRA}" {TR}/>'
              + "".join(f'<rect x="{-15 + j * 8}" y="-70" width="6" height="8" fill="{PIEDRA}" {TR}/>' for j in range(4))
              + f'<path d="M-8,0 V-18 A8,8 0 0 1 8,-18 V0 Z" fill="{SUAVE}"/>')
    return _pon(lienzo + torres + gi(f"{pref}_t2" if pref else None, puerta), cx, suelo, s, ident, sombra, 136)


@bloque("edificios", "monasterio, El Escorial, cúpula, torres, Patrimonio, San Lorenzo, convento",
        "monastery, El Escorial, dome, towers, convent, World Heritage",
        _ej(lambda *a, **k: monasterio(*a, **k)), origen="m08")
def monasterio(cx: float, suelo: float, s: float = 1.0, ident=None, sombra: bool = True) -> str:
    """Monasterio (El Escorial, m08): bloque de piedra con tejado de pizarra, cuatro torres con chapitel y la cúpula."""
    ventanas = "".join(f'<rect x="{x}" y="{y}" width="5" height="7" fill="{SUAVE}"/>' for x in range(-44, 44, 11) for y in (-22, -11))

    def torre(x):
        return (f'<rect x="{x - 7}" y="-50" width="14" height="50" fill="{PIEDRA}" {TR}/>'
                f'<path d="M{x - 8},-50 L{x},-74 L{x + 8},-50 Z" fill="{PIZARRA}" {TR}/>')
    return _pon(f'<rect x="-58" y="-34" width="116" height="34" fill="{PIEDRA}" {TR}/>'
                f'<rect x="-58" y="-40" width="116" height="6" fill="{PIZARRA}" {TR}/>' + ventanas
                + torre(-54) + torre(54)
                + f'<rect x="-21" y="-58" width="42" height="24" fill="{PIEDRA}" {TR}/>'
                f'<path d="M-15,-58 A15,15 0 0 1 15,-58 Z" fill="{PIZARRA}" {TR}/>'
                f'<line x1="0" y1="-73" x2="0" y2="-86" {TR}/>' + torre(-27) + torre(27), cx, suelo, s, ident, sombra, 130)


@bloque("edificios", "palacio con jardín, Aranjuez, palacio, jardines, fuente, Real Sitio",
        "palace with gardens, Aranjuez, palace, gardens, fountain",
        _ej(lambda *a, **k: palacio_jardin(*a, **k)), origen="m08")
def palacio_jardin(cx: float, suelo: float, s: float = 1.0, ident=None, sombra: bool = True) -> str:
    """Palacio con jardín (Aranjuez, m08): palacio rosado con tejado de teja y frontón, parterre con fuente y árboles."""
    ventanas = "".join(f'<rect x="{x}" y="-48" width="6" height="10" rx="3" fill="{SUAVE}"/>' for x in range(-42, 44, 12))

    def arbol(x, r):
        return f'<circle cx="{x}" cy="{-r - 2}" r="{r}" fill="{HOJA}" {TR}/>'
    return _pon(f'<rect x="-50" y="-58" width="100" height="32" fill="#f3d2bd" {TR}/>' + ventanas
                + f'<path d="M-50,-58 L-46,-66 H46 L50,-58 Z" fill="{TEJA}" {TR}/>'
                f'<path d="M-16,-66 L0,-80 L16,-66 Z" fill="{PIEDRA}" {TR}/>'
                f'<path d="M-58,-26 H58 L66,0 H-66 Z" fill="#b9d58f" {TR}/>'
                f'<path d="M-30,-14 Q0,-24 30,-14 M-40,-5 Q0,-16 40,-5" fill="none" stroke="{HOJA_O}" stroke-width="3"/>'
                f'<circle cx="0" cy="-11" r="5" fill="{AGUA}" {TR}/>' + arbol(-58, 11) + arbol(60, 11), cx, suelo, s, ident, sombra, 140)


@bloque("edificios", "catedral, Toledo, iglesia, torre, río Tajo, ciudad histórica, gótico",
        "cathedral, Toledo, church, bell tower, river, historic city, gothic",
        _ej(lambda *a, **k: catedral_rio(*a, **k)), origen="m08")
def catedral_rio(cx: float, suelo: float, s: float = 1.0, ident=None, sombra: bool = True) -> str:
    """Catedral junto al río (Toledo, m08): naves, torres pequeñas, la torre alta con chapitel y el río por delante."""
    return _pon(f'<rect x="-52" y="-30" width="44" height="30" fill="{PIEDRA}" {TR}/>'
                f'<rect x="-56" y="-42" width="10" height="42" fill="{PIEDRA}" {TR}/><rect x="-14" y="-42" width="10" height="42" fill="{PIEDRA}" {TR}/>'
                f'<path d="M-57,-42 L-51,-52 L-45,-42 Z M-15,-42 L-9,-52 L-3,-42 Z" fill="{PIZARRA}" {TR}/>'
                f'<path d="M-6,0 V-34 L16,-50 L38,-34 V0 Z" fill="{PIEDRA}" {TR}/>'
                f'<path d="M10,0 V-20 A6,6 0 0 1 22,-20 V0 Z" fill="{SUAVE}"/>'
                f'<rect x="38" y="-64" width="18" height="64" fill="{PIEDRA}" {TR}/>'
                f'<path d="M37,-64 L47,-96 L57,-64 Z" fill="{PIZARRA}" {TR}/>'
                f'<rect x="43" y="-52" width="8" height="12" rx="4" fill="{SUAVE}"/>'
                f'<path d="M-60,6 Q-10,-4 20,8 T66,4" fill="none" stroke="{AGUA}" stroke-width="5" stroke-linecap="round"/>',
                cx, suelo, s, ident, sombra, 130)


@bloque("edificios", "universidad, Alcalá de Henares, colegio, fachada, escuela, estudios",
        "university, college, Alcala de Henares, school facade, studies",
        _ej(lambda *a, **k: universidad(*a, **k)), origen="m08")
def universidad(cx: float, suelo: float, s: float = 1.0, ident=None, sombra: bool = True) -> str:
    """Universidad (Alcalá, m08): fachada de piedra con tejado de teja, cuerpo central rematado y la puerta."""
    ventanas = "".join(f'<rect x="{x}" y="-30" width="7" height="11" rx="3.5" fill="{SUAVE}"/>' for x in (-42, -30, 23, 35))
    return _pon(f'<rect x="-50" y="-40" width="100" height="40" fill="{PIEDRA}" {TR}/>'
                f'<path d="M-52,-40 L-48,-47 H48 L52,-40 Z" fill="{TEJA}" {TR}/>' + ventanas
                + f'<path d="M-18,-40 V-60 Q0,-76 18,-60 V-40 Z" fill="{PIEDRA}" {TR}/>'
                f'<circle cx="0" cy="-56" r="5" fill="{ROJO}"/>'
                f'<line x1="-14" y1="-40" x2="-14" y2="0" stroke="{PIEDRA_O}" stroke-width="3"/>'
                f'<line x1="14" y1="-40" x2="14" y2="0" stroke="{PIEDRA_O}" stroke-width="3"/>'
                f'<path d="M-8,0 V-16 A8,8 0 0 1 8,-16 V0 Z" fill="{SUAVE}"/>', cx, suelo, s, ident, sombra, 110)


@bloque("edificios", "pueblo de pizarra, Patones, casas de piedra, pueblo, sierra, aldea, rural",
        "slate village, stone houses, mountain village, rural village, Patones",
        _ej(lambda *a, **k: pueblo_pizarra(*a, **k)), origen="m08")
def pueblo_pizarra(cx: float, suelo: float, s: float = 1.0, ident=None, sombra: bool = True) -> str:
    """Pueblo de pizarra (Patones, m08): tres casitas oscuras con tejado a dos aguas sobre una loma."""
    def casa(x, y, w, h):
        return (f'<rect x="{x}" y="{y - h}" width="{w}" height="{h}" fill="#6b707c" {TR}/>'
                f'<path d="M{x - 4},{y - h} L{f(x + w / 2)},{f(y - h - w * .45)} L{x + w + 4},{y - h} Z" fill="#2f333d" {TR}/>'
                f'<rect x="{f(x + w / 2 - 5)}" y="{y - 14}" width="10" height="14" fill="#9a6a45"/>'
                f'<line x1="{x + 4}" y1="{y - h + 10}" x2="{x + w - 4}" y2="{y - h + 10}" stroke="#565b68" stroke-width="2.5"/>')
    return _pon(f'<path d="M-62,0 Q-20,-30 62,-12 V0 Z" fill="#cdbb98" {TR}/>' + casa(-50, -6, 34, 26) + casa(-10, -14, 38, 30)
                + casa(32, -8, 30, 24), cx, suelo, s, ident, sombra)


@bloque("edificios", "muralla junto al río, Buitrago, torres, río, pueblo amurallado, embalse",
        "walls by the river, walled village, towers, river, Buitrago",
        _ej(lambda *a, **k: muralla_rio(*a, **k)), origen="m08")
def muralla_rio(cx: float, suelo: float, s: float = 1.0, ident=None, sombra: bool = True) -> str:
    """Muralla junto al río (Buitrago, m08): lienzo inclinado con tres torres almenadas y el río abajo."""
    def torre(x, h):
        return (f'<rect x="{x - 11}" y="{-h}" width="22" height="{h}" fill="{PIEDRA}" {TR}/>'
                + "".join(f'<rect x="{x - 12 + j * 9}" y="{-h - 8}" width="6" height="8" fill="{PIEDRA}" {TR}/>' for j in range(3)))
    return _pon(f'<path d="M-50,-12 L50,-22 V-2 L-50,6 Z" fill="{PIEDRA}" {TR}/>' + torre(-44, 40) + torre(0, 52) + torre(44, 44)
                + f'<path d="M-64,14 Q-20,0 10,14 T66,8" fill="none" stroke="{AGUA}" stroke-width="7" stroke-linecap="round"/>',
                cx, suelo, s, ident, sombra, 130)


@bloque("edificios", "cartuja, monasterio en la sierra, Rascafría, El Paular, montañas, valle",
        "charterhouse, mountain monastery, valley, mountains, El Paular",
        _ej(lambda *a, **k: cartuja(*a, **k)), origen="m08")
def cartuja(cx: float, suelo: float, s: float = 1.0, ident=None, sombra: bool = True) -> str:
    """Cartuja en la sierra (El Paular, Rascafría, m08): montes nevados detrás, el monasterio con su torre y arcos."""
    return _pon(f'<path d="M-64,0 L-30,-62 L-8,-30 L22,-74 L64,0 Z" fill="#b9c4c0" {TR}/>'
                f'<path d="M-36,-51 L-30,-62 L-24,-51 Z M15,-62 L22,-74 L29,-62 Z" fill="{BLANCO}"/>'
                f'<rect x="-44" y="-26" width="70" height="26" fill="{PIEDRA}" {TR}/>'
                f'<path d="M-46,-26 L-40,-34 H22 L28,-26 Z" fill="{TEJA}" {TR}/>'
                f'<rect x="26" y="-50" width="18" height="50" fill="{PIEDRA}" {TR}/>'
                f'<path d="M24,-50 L35,-64 L46,-50 Z" fill="{TEJA}" {TR}/>'
                f'<rect x="31" y="-44" width="8" height="10" rx="4" fill="{SUAVE}"/>'
                + "".join(f'<path d="M{x},0 V-10 A5,5 0 0 1 {x + 10},-10 V0 Z" fill="{SUAVE}"/>' for x in (-38, -22, -6, 10)),
                cx, suelo, s, ident, sombra, 130)


@bloque("edificios", "plaza porticada, plaza mayor, Chinchón, soportales, balcones, pueblo castellano",
        "arcaded square, main square, plaza mayor, balconies, Spanish village square",
        _ej(lambda *a, **k: plaza_porticada(*a, **k)), origen="m08")
def plaza_porticada(cx: float, suelo: float, s: float = 1.0, ident=None, sombra: bool = True) -> str:
    """Plaza porticada (Chinchón, m08): casas de dos pisos con balconadas verdes corridas y soportales abajo."""
    piso = ""
    for y in (-50, -34):
        piso += f'<line x1="-50" y1="{y + 12}" x2="50" y2="{y + 12}" stroke="#3f7d4a" stroke-width="4"/>'
        piso += "".join(f'<line x1="{x}" y1="{y + 2}" x2="{x}" y2="{y + 12}" stroke="#3f7d4a" stroke-width="2.5"/>' for x in range(-46, 50, 8))
    return _pon(f'<rect x="-54" y="-58" width="108" height="58" fill="#f1e2c6" {TR}/>'
                f'<path d="M-58,-58 L-52,-66 H52 L58,-58 Z" fill="{TEJA}" {TR}/>' + piso
                + "".join(f'<path d="M{x},0 V-10 A7,7 0 0 1 {x + 14},-10 V0 Z" fill="{SUAVE}"/>' for x in range(-49, 46, 19))
                + '<line x1="-54" y1="-18" x2="54" y2="-18" stroke="#3f7d4a" stroke-width="3"/>', cx, suelo, s, ident, sombra, 118)


@bloque("edificios", "molinos de viento, Consuegra, La Mancha, Don Quijote, molino, cerro",
        "windmills, La Mancha, Don Quixote, windmill, hill",
        _ej(lambda *a, **k: molinos(*a, **k)), origen="m08")
def molinos(cx: float, suelo: float, s: float = 1.0, ident=None, sombra: bool = True, pref: str | None = None) -> str:
    """Tres molinos de viento sobre un cerro (Consuegra, m08). Ids: con `pref`, las aspas de cada molino en
    <g id="{pref}_a0…a2"> (alrededor del eje: `gira`)."""
    def molino(k, x, y, sc):
        hy = y - 34 * sc
        aspas = "".join(f'<line x1="{x}" y1="{f(hy)}" x2="{f(x + 26 * sc * math.cos(a))}" y2="{f(hy + 26 * sc * math.sin(a))}" '
                        f'stroke="{TINTA}" stroke-width="{f(3.5 * sc)}" stroke-linecap="round"/>'
                        for a in (.4, .4 + math.pi / 2, .4 + math.pi, .4 + 3 * math.pi / 2))
        return (f'<path d="M{f(x - 9 * sc)},{y} L{f(x - 7 * sc)},{f(y - 30 * sc)} H{f(x + 7 * sc)} L{f(x + 9 * sc)},{y} Z" fill="{BLANCO}" {TR}/>'
                f'<path d="M{f(x - 9 * sc)},{f(y - 29 * sc)} L{x},{f(y - 42 * sc)} L{f(x + 9 * sc)},{f(y - 29 * sc)} Z" fill="{PIZARRA}" {TR}/>'
                + gi(f"{pref}_a{k}" if pref else None, aspas))
    return _pon(f'<path d="M-66,0 Q-30,-34 6,-36 Q40,-36 66,0 Z" fill="#e2c27a" {TR}/>'
                + molino(0, -36, -20, .85) + molino(1, 2, -34, 1.0) + molino(2, 40, -22, .85), cx, suelo, s, ident, sombra, 132)


# ------------------------------------------------------------------------------------------------ azoteas de Madrid (m10)
# Más altos que los de arriba (hasta ~190 de alto a s=1): son edificios con azotea, y en las tarjetas van con su regla
# de altura al lado. Con `pref`, las piezas que se animan van en su <g> (la Minerva, el balcón de cristal, la cabina).
ROSADO, BRONCE = "#e4ab8c", "#3b3a42"


def _ventanas(xs, ys, w=6, h=9, rx=0, color=SUAVE):
    return "".join(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{color}"/>' for x in xs for y in ys)


@bloque("edificios", "Círculo de Bellas Artes, azotea, Minerva, estatua, calle Alcalá, Madrid, mirador, torre",
        "Circulo de Bellas Artes, rooftop, Minerva statue, Alcala street, Madrid, viewpoint, tower",
        _ej(lambda *a, **k: circulo_bellas_artes(*a, **k)), origen="m10")
def circulo_bellas_artes(cx: float, suelo: float, s: float = 1.0, ident=None, sombra: bool = True,
                         pref: str | None = None) -> str:
    """Círculo de Bellas Artes (m10): el bloque de piedra de Palacios, la torre de arcos y la Minerva de bronce con su
    lanza en lo alto (~76x195 a s=1). Con `pref`, la Minerva va en <g id="{pref}_min"> (`late` cuando se nombra)."""
    cuerpo = (f'<rect x="-34" y="-104" width="68" height="104" fill="{PIEDRA}" {TR}/>'
              + _ventanas(range(-27, 27, 11), range(-94, -24, 15), 7, 10)
              + f'<path d="M-8,0 V-14 A8,8 0 0 1 8,-14 V0 Z" fill="{SUAVE}"/>'
              f'<rect x="-38" y="-110" width="76" height="7" fill="{PIEDRA_O}" {TR}/>'
              f'<rect x="-21" y="-140" width="42" height="30" fill="{PIEDRA}" {TR}/>'
              + "".join(f'<path d="M{x},-115 V-127 A4,4 0 0 1 {x + 8},-127 V-115 Z" fill="{SUAVE}"/>' for x in (-15, -4, 7))
              + f'<rect x="-24" y="-145" width="48" height="6" fill="{PIEDRA_O}" {TR}/>'
              f'<rect x="-12" y="-156" width="24" height="11" fill="{PIEDRA}" {TR}/>')
    minerva = (f'<path d="M-7,-156 L-5,-178 H5 L7,-156 Z" fill="{BRONCE}" {TR}/>'
               f'<ellipse cx="-9" cy="-168" rx="6" ry="8" fill="{BRONCE}" {TR}/>'
               f'<circle cx="0" cy="-183" r="5.5" fill="{BRONCE}" {TR}/>'
               f'<path d="M-4,-188 Q1,-196 7,-190" fill="none" stroke="{BRONCE}" stroke-width="3" stroke-linecap="round"/>'
               f'<line x1="9" y1="-198" x2="9" y2="-156" stroke="{BRONCE}" stroke-width="2.6" stroke-linecap="round"/>')
    return _pon(cuerpo + gi(f"{pref}_min" if pref else None, minerva), cx, suelo, s, ident, sombra, 84)


@bloque("edificios", "Edificio España, Plaza de España, rascacielos, Gran Vía, hotel, azotea, balcón de cristal, Madrid",
        "Edificio Espana, Plaza de Espana, skyscraper, Gran Via, hotel, rooftop, glass balcony, Madrid",
        _ej(lambda *a, **k: edificio_espana(*a, **k)), origen="m10")
def edificio_espana(cx: float, suelo: float, s: float = 1.0, ident=None, sombra: bool = True, pref: str | None = None,
                    balcon: bool = True) -> str:
    """Edificio España (m10): ladrillo rosado con bandas de piedra, alas bajas y la torre central escalonada con sus
    pináculos (~124x182 a s=1). `balcon`: la pasarela de cristal que asoma arriba a la derecha, en <g id="{pref}_bal">."""
    alas = (f'<rect x="-62" y="-72" width="124" height="72" fill="{ROSADO}" {TR}/>'
            + _ventanas([x for x in range(-56, 58, 9) if abs(x + 3) > 30], range(-64, -8, 12), 5, 7)
            + f'<rect x="-64" y="-78" width="128" height="6" fill="{PIEDRA}" {TR}/>'
            f'<rect x="-62" y="-12" width="124" height="12" fill="{PIEDRA}" {TR}/>')
    torre = (f'<rect x="-30" y="-134" width="60" height="58" fill="{ROSADO}" {TR}/>'
             + _ventanas(range(-24, 26, 9), range(-126, -80, 11), 5, 7)
             + f'<rect x="-33" y="-139" width="66" height="5" fill="{PIEDRA}" {TR}/>'
             f'<rect x="-21" y="-156" width="42" height="17" fill="{ROSADO}" {TR}/>'
             + _ventanas(range(-15, 17, 9), (-151,), 5, 7)
             + f'<rect x="-24" y="-160" width="48" height="4" fill="{PIEDRA}" {TR}/>'
             f'<rect x="-12" y="-171" width="24" height="11" fill="{PIEDRA}" {TR}/>'
             + "".join(f'<path d="M{x - 3},-160 L{x},-170 L{x + 3},-160 Z" fill="{PIEDRA_O}" {TR}/>' for x in (-20, 20))
             + f'<path d="M-5,-171 L0,-184 L5,-171 Z" fill="{PIEDRA_O}" {TR}/>')
    bal = ""
    if balcon:
        bal = gi(f"{pref}_bal" if pref else None,
                 f'<rect x="30" y="-140" width="26" height="4" fill="{CRISTAL}" stroke="#5f9fbf" stroke-width="2"/>'
                 f'<rect x="30" y="-150" width="26" height="10" fill="{CRISTAL}" opacity=".55" stroke="#5f9fbf" stroke-width="2"/>')
    return _pon(alas + torre + bal, cx, suelo, s, ident, sombra, 130)


@bloque("edificios", "Palacio de Cibeles, Ayuntamiento de Madrid, CentroCentro, mirador, torre, palacio blanco, Cibeles",
        "Cibeles Palace, Madrid City Hall, viewpoint, tower, white palace, Cibeles",
        _ej(lambda *a, **k: palacio_cibeles(*a, **k)), origen="m10")
def palacio_cibeles(cx: float, suelo: float, s: float = 1.0, ident=None, sombra: bool = True) -> str:
    """Palacio de Cibeles (m10): palacio blanco con arcos abajo, torres en las esquinas con chapitel de pizarra y la
    torre central alta del mirador, con sus pináculos (~128x150 a s=1)."""
    blanco = "#f6f1e8"
    cuerpo = (f'<rect x="-60" y="-56" width="120" height="56" fill="{blanco}" {TR}/>'
              + "".join(f'<path d="M{x},0 V-12 A5,5 0 0 1 {x + 10},-12 V0 Z" fill="{SUAVE}"/>' for x in range(-50, 50, 14))
              + _ventanas([x for x in range(-50, 52, 10) if abs(x + 3) > 14], (-46, -32), 5, 9, 2.5))

    def torreta(x):
        return (f'<rect x="{x - 9}" y="-78" width="18" height="78" fill="{blanco}" {TR}/>'
                f'<rect x="{x - 4}" y="-70" width="8" height="12" rx="4" fill="{SUAVE}"/>'
                f'<path d="M{x - 10},-78 L{x},-96 L{x + 10},-78 Z" fill="{PIZARRA}" {TR}/>')
    torre = (f'<rect x="-18" y="-112" width="36" height="56" fill="{blanco}" {TR}/>'
             f'<rect x="-8" y="-104" width="16" height="22" rx="8" fill="{SUAVE}"/>'
             f'<rect x="-21" y="-116" width="42" height="5" fill="{PIEDRA}" {TR}/>'
             f'<rect x="-12" y="-130" width="24" height="14" fill="{blanco}" {TR}/>'
             f'<rect x="-5" y="-127" width="10" height="9" rx="5" fill="{SUAVE}"/>'
             f'<path d="M-13,-130 L0,-150 L13,-130 Z" fill="{PIZARRA}" {TR}/>'
             + "".join(f'<path d="M{x - 3},-116 L{x},-127 L{x + 3},-116 Z" fill="{PIZARRA}" {TR}/>' for x in (-18, 18)))
    return _pon(cuerpo + torreta(-52) + torreta(52) + torre, cx, suelo, s, ident, sombra, 134)


@bloque("edificios", "hotel con azotea, terraza en la azotea, rooftop, sky bar, sombrillas, hotel moderno, rascacielos",
        "hotel with rooftop terrace, rooftop bar, sky bar, parasols, modern hotel, tower",
        _ej(lambda *a, **k: hotel_terraza(*a, **k)), origen="m10")
def hotel_terraza(cx: float, suelo: float, s: float = 1.0, ident=None, sombra: bool = True, pref: str | None = None) -> str:
    """Hotel moderno con terraza en la azotea (m10, el Ginkgo): torre clara con bandas de cristal, barandilla de
    cristal arriba y dos sombrillas (~80x160 a s=1). Con `pref`, las sombrillas van en <g id="{pref}_som">."""
    claro = "#ece6dc"
    cuerpo = (f'<rect x="-38" y="-132" width="76" height="132" fill="{claro}" {TR}/>'
              + "".join(f'<rect x="-32" y="{y}" width="64" height="8" fill="{CRISTAL}"/>' for y in range(-124, -14, 14))
              + "".join(f'<line x1="{x}" y1="-126" x2="{x}" y2="-14" stroke="{claro}" stroke-width="3"/>' for x in (-16, 0, 16))
              + f'<rect x="-12" y="-14" width="24" height="14" fill="{SUAVE}"/>'
              f'<rect x="-40" y="-136" width="80" height="5" fill="{PIEDRA_O}" {TR}/>'
              f'<rect x="-38" y="-146" width="76" height="10" fill="{CRISTAL}" opacity=".6" stroke="#5f9fbf" stroke-width="2"/>')

    def sombrilla(x, color):
        return (f'<line x1="{x}" y1="-136" x2="{x}" y2="-160" {TR}/>'
                f'<path d="M{x - 14},-158 Q{x},-172 {x + 14},-158 Z" fill="{color}" {TR}/>')
    som = sombrilla(-16, ACENTO) + sombrilla(16, "#ffd166")
    return _pon(cuerpo + gi(f"{pref}_som" if pref else None, som), cx, suelo, s, ident, sombra, 90)


@bloque("edificios", "edificio con ascensor, plantas, subir a la última planta, ascensor, grandes almacenes, azotea",
        "building with elevator, floors, going up to the top floor, lift, department store, rooftop",
        _ej(lambda *a, **k: edificio_ascensor(*a, **k)), origen="m10")
def edificio_ascensor(cx: float, suelo: float, s: float = 1.0, ident=None, sombra: bool = True, plantas: int = 9,
                      pref: str | None = None) -> str:
    """Edificio visto en corte con sus plantas y el hueco del ascensor (m10, la última planta de Callao): ~110 de ancho y
    16 por planta. Con `pref`: la cabina en <g id="{pref}_cab"> (abajo; para subirla, `mueve` con dy = -(plantas-1)·16,
    en unidades del bloque) y la luz de la última planta en <g id="{pref}_top"> (`enciende`)."""
    hp = 16
    h = plantas * hp
    cuerpo = f'<rect x="-52" y="{-h}" width="104" height="{h}" fill="{PIEDRA}" {TR}/>'
    cuerpo += "".join(f'<line x1="-52" y1="{-k * hp}" x2="52" y2="{-k * hp}" stroke="{PIEDRA_O}" stroke-width="2"/>'
                      for k in range(1, plantas))
    cuerpo += _ventanas(range(-44, 12, 12), range(-h + 4, -4, hp), 7, 8)
    hueco = f'<rect x="20" y="{-h}" width="22" height="{h}" fill="{CRISTAL}" {TR}/>'
    hueco += f'<line x1="31" y1="{-h}" x2="31" y2="0" stroke="#86b6d0" stroke-width="2"/>'
    top = gi(f"{pref}_top" if pref else None,
             f'<rect x="-50" y="{-h + 1}" width="68" height="{hp - 2}" fill="#ffd54a" opacity=".85"/>')
    cab = gi(f"{pref}_cab" if pref else None,
             f'<rect x="22" y="{-hp + 1}" width="18" height="{hp - 2}" rx="2" fill="{ACENTO}" stroke="{TINTA}" stroke-width="2.5"/>')
    remate = f'<rect x="-56" y="{-h - 6}" width="112" height="6" fill="{PIEDRA_O}" {TR}/>'
    return _pon(cuerpo + top + hueco + cab + remate, cx, suelo, s, ident, sombra, 116)


# ------------------------------------------------------------------------------------------------ genéricos
@bloque("edificios", "edificio oficial, ayuntamiento, juzgado, ministerio, Gobierno, Administración, banco, tribunal",
        "government building, city hall, courthouse, ministry, public administration, bank, columns",
        lambda: edificio_oficial(540, 1100, 1.4, "edif"), origen="f10, x15")
def edificio_oficial(cx: float, suelo: float, s: float = 1.0, ident=None, rotulo: str = "", bandera: bool = False) -> str:
    """Edificio oficial genérico (f10; x15 con mástil): frontón, cornisa, cuatro columnas estriadas y escalinata, de
    papel con filo de tinta; sin escudo ni logo. ~330x330 a escala 1, centrado en cx con el suelo en `suelo`.
    `rotulo`: texto en la cornisa («AYUNTAMIENTO»); `bandera`: mástil con banderín del acento."""
    w, y0 = 300, -328
    x0, x1 = -w / 2, w / 2
    gris = mezcla(PANEL, TINTA, 85)
    fronton = (f'<path d="M{x0 - 10} {y0 + 92} L0 {y0} L{x1 + 10} {y0 + 92} Z" fill="{PAPEL}" stroke="{TINTA}" '
               'stroke-width="5" stroke-linejoin="round"/>'
               f'<path d="M{x0 + 40} {y0 + 78} L0 {y0 + 26} L{x1 - 40} {y0 + 78} Z" fill="none" stroke="{gris}" stroke-width="4" '
               'stroke-linejoin="round"/>')
    cornisa = f'<rect x="{x0 - 14}" y="{y0 + 92}" width="{w + 28}" height="28" rx="4" fill="{PAPEL}" stroke="{TINTA}" stroke-width="5"/>'
    if rotulo:
        cornisa += t(0, y0 + 114, ajusta(rotulo, 22, w + 10, 800, 3), esc(rotulo), TINTA, 800, 3, "middle")
    cols = ""
    for k in range(4):
        c = x0 + 30 + k * (w - 60) / 3
        cols += (f'<rect x="{f(c - 18)}" y="{y0 + 132}" width="36" height="148" fill="{mezcla(PAPEL, PANEL, 50)}" stroke="{TINTA}" stroke-width="4.5"/>'
                 f'<path d="M{f(c - 6)} {y0 + 140} V{y0 + 272} M{f(c + 6)} {y0 + 140} V{y0 + 272}" stroke="{gris}" stroke-width="3"/>'
                 f'<rect x="{f(c - 26)}" y="{y0 + 120}" width="52" height="14" rx="3" fill="{PAPEL}" stroke="{TINTA}" stroke-width="4"/>')
    base = "".join(f'<rect x="{x0 - 14 - 12 * k}" y="{y0 + 280 + 16 * k}" width="{w + 28 + 24 * k}" height="16" rx="3" '
                   f'fill="{PAPEL}" stroke="{TINTA}" stroke-width="4.5"/>' for k in range(3))
    mastil = (f'<line x1="0" y1="{y0}" x2="0" y2="{y0 - 96}" stroke="{TINTA}" stroke-width="7" stroke-linecap="round"/>'
              f'<path d="M4 {y0 - 94} h78 l-14 22 l14 22 h-78 z" fill="{ACENTO}" stroke="{TINTA}" stroke-width="4" '
              'stroke-linejoin="round"/>') if bandera else ""
    return gi(ident, f'<g filter="url(#sombra2)">' + en(cx, suelo, s, mastil + fronton + cornisa + cols + base) + '</g>')


@bloque("edificios", "tienda, comercio, pequeña empresa, negocio, toldo, escaparate, autónomo, local",
        "shop, store, small business, storefront, awning, shop window, retail",
        lambda: tienda(325, 760, 430, 250, "tienda1"), origen="f10, x04")
def tienda(x: float, y: float, w: float = 430, h: float = 250, ident=None, color=ACENTO) -> str:
    """Tienda o pequeña empresa (f10; x04): fachada de papel con filo, toldo de rayas del acento con borde de ondas,
    escaparate con reflejo y puerta. Sin marca ni rótulo. (x, y) = esquina de arriba a la izquierda del toldo."""
    claro = mezcla(color, "#ffffff", 18)
    rayas = "".join(f'<rect x="{f(x + k * w / 8)}" y="{f(y)}" width="{f(w / 8 + .5)}" height="62" fill="{color if k % 2 == 0 else claro}"/>'
                    for k in range(8))
    ondas = "".join(f'<path d="M{f(x + k * w / 8)} {f(y + 62)} a{f(w / 16)} {f(w / 16)} 0 0 0 {f(w / 8)} 0" '
                    f'fill="{color if k % 2 == 0 else claro}" stroke="{TINTA}" stroke-width="4"/>' for k in range(8))
    return gi(ident, f'<g filter="url(#sombra2)">'
                     f'<rect x="{f(x + 14)}" y="{f(y + 40)}" width="{f(w - 28)}" height="{f(h - 40)}" fill="{PAPEL}" stroke="{TINTA}" stroke-width="5"/>'
                     f'<rect x="{f(x + 40)}" y="{f(y + 120)}" width="{f(w * .5)}" height="{f(h - 150)}" rx="6" fill="#e9f1f2" '
                     f'stroke="{TINTA}" stroke-width="4.5"/>'
                     f'<path d="M{f(x + 60)} {f(y + 140)} l40 0 M{f(x + 60)} {f(y + 160)} l22 0" stroke="#ffffff" stroke-width="6" '
                     'stroke-linecap="round"/>'
                     f'<rect x="{f(x + w - 150)}" y="{f(y + 110)}" width="100" height="{f(h - 110)}" rx="6" fill="{color}" '
                     f'stroke="{TINTA}" stroke-width="4.5"/>'
                     f'<circle cx="{f(x + w - 68)}" cy="{f(y + 110 + (h - 110) / 2)}" r="7" fill="{TINTA}"/>'
                     f'{rayas}<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="62" fill="none" stroke="{TINTA}" stroke-width="5"/>'
                     f'{ondas}</g>')

