"""Vías y tráfico vistos desde arriba (k08m, la que más le gusta al autor; k08, x13): autovía de N carriles con su arcén,
coches cenitales con luces de freno e intermitentes animables, ambulancia, bomberos, moto, pasarela, velocímetro,
señales y radares. Y el tren (m11): visto desde arriba para recorrer rutas de mapa, de perfil, y escaleras mecánicas.

Cómo encajan con el motor (formats/explica.py):
  - el tráfico va en un <g id> por carril (`carril(..., ident="A1")`): `avanza` (vy negativo: suben) con `continua`
    para que no salte entre escenas, `frena` + `hasta` + `para` para que se pare donde la escena siguiente lo dibuja;
  - dentro de cada carril, las luces de freno (`freno=`) y los intermitentes (`intermitentes=`) van en su propio <g>:
    `enciende` (fundido sin moverse) y `parpadea` (vel 2, `antes: oculto`), sin pisar el `avanza` del carril;
  - las sirenas de la ambulancia y de los bomberos (`luces=(id1, id2)`): `parpadea` con fases 0 y 0,5.
"""
from __future__ import annotations

import math
import random

from ._comun import (ACENTO, AMBAR, ASFALTO, ASFALTO_ARCEN, AZUL_SIRENA, CARCASA, COLORES_COCHE, FRENO, LINEA, MARINO, ajusta,
                     OK, ORO, PANEL, PAPEL, ROJO, SOMBRA_SUELO, TENUE, bloque, defs, en, f, g, gi, mezcla, t)

# ------------------------------------------------------------------------------------------------ autovía
TIPOS = {"turismo": (92, 176), "compacto": (86, 150), "suv": (100, 186), "furgo": (100, 212)}


def carriles(x0: float, n: int = 3, w: float = 190) -> list[float]:
    """x del centro de cada carril de una autovía que empieza en x0 (para poner coches en su sitio)."""
    return [x0 + w * (k + .5) for k in range(n)]


def _bionda(x, y0, y1):
    postes = "".join(f'<rect x="{f(x - 5)}" y="{y}" width="10" height="10" rx="2" fill="{TENUE}"/>'
                     for y in range(int(y0), int(y1), 64))
    return f'<rect x="{f(x - 4)}" y="{f(y0)}" width="8" height="{f(y1 - y0)}" fill="{LINEA}"/>' + postes


@bloque("vias", "autovía, carretera, autopista, carriles, arcén, asfalto, calzada, vista cenital, desde arriba, tráfico",
        "highway, motorway, road, lanes, hard shoulder, asphalt, top view, aerial, traffic",
        lambda: autovia(236, 3, 190, 560, 1500), celda=(2, 2), origen="k08m")
def autovia(x0: float = 236, n: int = 3, w: float = 190, y0: float = -300, y1: float = 2200, arcen: float = 100,
            arcen_izq: float = 36, biondas: bool = True, rodadas: bool = True, ident=None) -> str:
    """Autovía vista desde arriba (k08m): n carriles de `w` px desde x0, arcén derecho de `arcen` px (más claro) e
    izquierdo de `arcen_izq`, líneas continuas en los bordes, discontinuas entre carriles, rodadas gastadas y biondas
    con postes a los dos lados. Va de y0 a y1 (por defecto de -300 a 2200: más larga que el lienzo, para que la
    cámara y el tráfico se muevan sin ver el final). Centros de carril: carriles(x0, n, w).
    Colores: asfalto = CARCASA mezclado con gris (escena: --asfalto / --asfalto-arcen para cambiarlo)."""
    x_izq, xr = x0 - arcen_izq, x0 + n * w
    x_dcha = xr + arcen
    h = y1 - y0
    s = [defs("grano"),
         f'<rect x="{f(x_izq - 6)}" y="{f(y0)}" width="{f(x_dcha - x_izq + 12)}" height="{f(h)}" fill="{ASFALTO}"/>',
         f'<rect x="{f(xr)}" y="{f(y0)}" width="{f(arcen)}" height="{f(h)}" fill="{ASFALTO_ARCEN}"/>',
         f'<rect x="{f(x_izq - 6)}" y="{f(y0)}" width="{f(x_dcha - x_izq + 12)}" height="{f(h)}" fill="url(#bp_grano)"/>']
    if rodadas:   # el asfalto más gastado por donde pisan las ruedas
        for c in carriles(x0, n, w):
            s += [f'<rect x="{f(c + d - 14)}" y="{f(y0)}" width="28" height="{f(h)}" fill="#000" opacity=".05"/>'
                  for d in (-w * .18, w * .18)]
    s.append(f'<rect x="{f(x0 - 4)}" y="{f(y0)}" width="8" height="{f(h)}" fill="{PAPEL}"/>'
             f'<rect x="{f(xr - 4)}" y="{f(y0)}" width="8" height="{f(h)}" fill="{PAPEL}"/>')
    s += [f'<line x1="{f(x0 + k * w)}" y1="{f(y0)}" x2="{f(x0 + k * w)}" y2="{f(y1)}" stroke="{PAPEL}" stroke-width="7" '
          'stroke-dasharray="74 92" opacity=".92"/>' for k in range(1, n)]
    if biondas:
        s.append(_bionda(x_izq - 6, y0, y1) + _bionda(x_dcha + 6, y0, y1))
    return gi(ident, "".join(s))


@bloque("vias", "hueco, carril de emergencia, carril libre, resaltar carril, franja",
        "emergency lane, free lane, highlight lane, corridor",
        lambda: autovia(236, 3, 190, 560, 1500) + hueco_carril(380, 470, 600, 1460), celda=(2, 2), origen="k08m")
def hueco_carril(x0: float, x1: float, y0: float, y1: float, color=OK, ident=None, oculto=False) -> str:
    """Franja translúcida con bordes discontinuos que marca un hueco o un carril (el carril de emergencia, k08m).
    `oculto=True`: empieza con opacidad 0 (para `aparece`/`enciende`)."""
    return g(ident, f'<rect x="{f(x0)}" y="{f(y0)}" width="{f(x1 - x0)}" height="{f(y1 - y0)}" rx="24" fill="{color}" '
                    'opacity=".3"/>'
                    f'<path d="M{f(x0 + 6)} {f(y0)} V{f(y1)} M{f(x1 - 6)} {f(y0)} V{f(y1)}" stroke="{color}" stroke-width="6" '
                    'stroke-dasharray="26 18" opacity=".9"/>', 'style="opacity:0"' if oculto else "")


# ------------------------------------------------------------------------------------------------ vehículos
def _coche(color, tipo):
    """Turismo cenital en coordenadas locales (centro en 0,0, mira arriba): (cuerpo, halo de freno, intermitentes)."""
    w, h = TIPOS[tipo]
    x0, y0, cx = -w / 2, -h / 2, 0
    borde = mezcla(color, "#0b1530", 50)
    claro = mezcla(color, "#ffffff", 82)
    rx = w * (.18 if tipo == "furgo" else .3)
    s = [f'<rect x="{f(x0 + 7)}" y="{f(y0 + 11)}" width="{w}" height="{h}" rx="{f(rx)}" fill="{SOMBRA_SUELO}" opacity=".27"/>']
    for lado, fy in ((-1, .21), (1, .21), (-1, .76), (1, .76)):
        xr = x0 - 4 if lado < 0 else x0 + w - 10
        s.append(f'<rect x="{f(xr)}" y="{f(y0 + h * fy - 16)}" width="14" height="32" rx="5" fill="#1b2130"/>')
    s.append(f'<rect x="{f(x0)}" y="{f(y0)}" width="{w}" height="{h}" rx="{f(rx)}" fill="{color}" stroke="{borde}" '
             'stroke-width="3"/>')
    if tipo == "furgo":
        ya, yb = y0 + h * .09, y0 + h * .2
        s.append(f'<path d="M{f(cx - w * .4)} {f(ya)} Q{f(cx)} {f(ya - 6)} {f(cx + w * .4)} {f(ya)} L{f(cx + w * .37)} '
                 f'{f(yb)} L{f(cx - w * .37)} {f(yb)} Z" fill="url(#bp_cristal) #1b2a4b"/>')
        s.append(f'<rect x="{f(cx - w * .4)}" y="{f(yb + 4)}" width="{f(w * .8)}" height="{f(h * .74)}" rx="8" fill="{claro}"/>')
        s += [f'<line x1="{f(cx - w * .36)}" y1="{f(yb + 4 + h * .74 * k / 5)}" x2="{f(cx + w * .36)}" '
              f'y2="{f(yb + 4 + h * .74 * k / 5)}" stroke="{borde}" stroke-width="2" opacity=".28"/>' for k in range(1, 5)]
        s.append(f'<line x1="{f(cx)}" y1="{f(y0 + h - 22)}" x2="{f(cx)}" y2="{f(y0 + h - 2)}" stroke="{borde}" '
                 'stroke-width="2" opacity=".5"/>')
    else:
        s.append(f'<path d="M{f(cx - w * .19)} {f(y0 + 9)} Q{f(cx - w * .26)} {f(y0 + h * .13)} {f(cx - w * .3)} '
                 f'{f(y0 + h * .24)} M{f(cx + w * .19)} {f(y0 + 9)} Q{f(cx + w * .26)} {f(y0 + h * .13)} {f(cx + w * .3)} '
                 f'{f(y0 + h * .24)}" fill="none" stroke="{borde}" stroke-width="2.2" opacity=".42"/>')
        ya, yb = y0 + h * .25, y0 + h * .39
        s.append(f'<path d="M{f(cx - w * .39)} {f(ya)} Q{f(cx)} {f(ya - h * .045)} {f(cx + w * .39)} {f(ya)} '
                 f'L{f(cx + w * .34)} {f(yb)} L{f(cx - w * .34)} {f(yb)} Z" fill="url(#bp_cristal) #1b2a4b"/>')
        s.append(f'<path d="M{f(cx - w * .22)} {f(ya + 3)} L{f(cx - w * .05)} {f(ya + 1)} L{f(cx - w * .19)} {f(yb - 3)} '
                 f'L{f(cx - w * .3)} {f(yb - 3)} Z" fill="#fff" opacity=".22"/>')
        yc = y0 + h * (.76 if tipo == "compacto" else .71)
        s.append(f'<rect x="{f(cx - w * .34)}" y="{f(yb)}" width="{f(w * .68)}" height="{f(yc - yb)}" rx="9" fill="{claro}"/>')
        if tipo == "suv":
            s += [f'<line x1="{f(cx + d * w * .27)}" y1="{f(yb + 8)}" x2="{f(cx + d * w * .27)}" y2="{f(yc - 8)}" '
                  f'stroke="{borde}" stroke-width="4" stroke-linecap="round" opacity=".55"/>' for d in (-1, 1)]
        yd = yc + h * (.08 if tipo == "compacto" else .1)
        s.append(f'<path d="M{f(cx - w * .34)} {f(yc)} L{f(cx + w * .34)} {f(yc)} L{f(cx + w * .37)} {f(yd)} '
                 f'Q{f(cx)} {f(yd + h * .025)} {f(cx - w * .37)} {f(yd)} Z" fill="url(#bp_cristal) #1b2a4b"/>')
    s.append(f'<rect x="{f(x0)}" y="{f(y0)}" width="{w}" height="{h}" rx="{f(rx)}" fill="url(#bp_brillo) transparent"/>')
    ym = y0 + h * (.22 if tipo == "furgo" else .31)
    s += [f'<ellipse cx="{f(xm)}" cy="{f(ym)}" rx="8" ry="6" fill="{color}" stroke="{borde}" stroke-width="2"/>'
          for xm in (x0 - 4, x0 + w + 4)]
    s += [f'<rect x="{f(xf)}" y="{f(y0 + 3)}" width="{f(w * .24)}" height="8" rx="4" fill="#fff3c2"/>'
          for xf in (x0 + 7, x0 + w - 7 - w * .24)]
    s += [f'<rect x="{f(xf)}" y="{f(y0 + h - 10)}" width="{f(w * .22)}" height="7" rx="3" fill="#d4283a"/>'
          for xf in (x0 + 7, x0 + w - 7 - w * .22)]
    halo = f'<ellipse cx="0" cy="{f(y0 + h + 4)}" rx="{f(w * .62)}" ry="19" fill="{FRENO}" opacity=".8"/>'
    hz = "".join(f'<circle cx="{f(px)}" cy="{f(py)}" r="12" fill="{AMBAR}" opacity=".33"/>'
                 f'<circle cx="{f(px)}" cy="{f(py)}" r="5" fill="{AMBAR}" stroke="#fff4d6" stroke-width="1.5"/>'
                 for px in (x0 + 8, x0 + w - 8) for py in (y0 + 8, y0 + h - 8))
    return "".join(s), halo, hz


def _luces(ident, cuerpo, encendidas, filtro=""):
    """Grupo de luces: si `encendidas` es False empieza apagado (opacity 0) para `enciende`/`parpadea`."""
    if not ident and not encendidas:
        return ""
    attrs = (filtro + ("" if encendidas else ' style="opacity:0"')).strip()
    return g(ident, cuerpo, attrs)


@bloque("vias", "coche, turismo, coche desde arriba, vista cenital, luces de freno, intermitentes, vehículo, atasco",
        "car, top view, aerial car, brake lights, hazard lights, vehicle, traffic jam",
        lambda: (coche_cenital(330, 900, ORO, "turismo", freno="fr1", luces=True)
                 + coche_cenital(470, 900, "#2f5fa8", "suv") + coche_cenital(610, 900, "#f4f6fa", "compacto",
                                                                             intermitentes="hz1", luces=True)
                 + coche_cenital(750, 900, MARINO, "furgo")), celda=(2, 1), origen="k08m")
def coche_cenital(cx: float, cy: float, color=ORO, tipo: str = "turismo", s: float = 1.0, giro: float = 0, ident=None,
                  freno=None, intermitentes=None, luces: bool = False, sombra_defs: bool = True) -> str:
    """Coche visto desde arriba, mirando hacia arriba (k08m), dibujado a mano: sombra, ruedas, carrocería con brillo,
    capó, lunas con reflejo, techo, retrovisores, faros y pilotos. tipo: turismo (92x176) | compacto (86x150) |
    suv (100x186) | furgo (100x212). `giro`: grados (90 = mira a la derecha).
    Ids animables: `freno` (halo rojo de las luces de freno, debajo del coche: `enciende`) e `intermitentes` (los
    cuatro, encima: `parpadea`). Con luces=False empiezan apagados; con True, encendidos."""
    cuerpo, halo, hz = _coche(color, tipo)
    dentro = (_luces(freno, halo, luces, 'filter="url(#bp_halo)"') + cuerpo + _luces(intermitentes, hz, luces))
    return gi(ident, (defs("cristal", "brillo", "halo") if sombra_defs else "") + en(cx, cy, s, dentro, giro))


def coches_carril(cx: float, y0: float, y1: float, semilla: int = 1, reserva=(), colores=None, hueco=(34, 74),
                  tipos=(5, 3, 3, 1.4)) -> list[tuple]:
    """Datos de un carril en retención: [(x, y, color, tipo)] de y0 a y1 con huecos de `hueco` px. `reserva`: tramos
    (a, b) de y sin coches (donde va una ambulancia). Para pintarlos: carril(…) o coche_cenital por cada uno."""
    rnd = random.Random(semilla)
    colores = list(colores or COLORES_COCHE)
    out, y, ultimo = [], y0, None
    while y < y1:
        tipo = rnd.choices(list(TIPOS), tipos)[0]
        h = TIPOS[tipo][1]
        if any(y < b and y + h > a for a, b in reserva):
            y = max(b for a, b in reserva if y < b and y + h > a) + rnd.uniform(30, 60)
            continue
        color = rnd.choice([c for c in colores if c != ultimo])
        out.append((cx + rnd.uniform(-4, 4), y + h / 2, color, tipo))
        ultimo = color
        y += h + rnd.uniform(*hueco)
    return out


@bloque("vias", "carril, fila de coches, retención, atasco, tráfico parado, cola de coches",
        "lane of cars, traffic jam, queue of cars, congestion, stopped traffic",
        lambda: autovia(236, 3, 190, 560, 1500) + "".join(
            carril(c, 600, 1460, semilla=k + 3, ident=f"A{k + 1}", freno=f"frA{k + 1}", luces=True)
            for k, c in enumerate(carriles(236, 3, 190))), celda=(2, 2), origen="k08m")
def carril(cx: float, y0: float, y1: float, semilla: int = 1, ident=None, freno=None, intermitentes=None,
           luces: bool = False, reserva=(), desvio: float = 0, colores=None, extra: str = "") -> str:
    """Un carril de coches en retención (k08m): coches de y0 a y1 en un <g id=ident> (para `avanza`/`frena`), con los
    halos de freno de todos en `freno` (debajo: `enciende`) y los intermitentes en `intermitentes` (encima:
    `parpadea`). `desvio`: px a la izquierda (−) o derecha (+) (los coches que se apartan). `reserva`: tramos de y
    sin coches. `extra`: SVG que va dentro del carril (se mueve con él)."""
    cs = coches_carril(cx + desvio, y0, y1, semilla, reserva, colores)
    partes = [_coche(c, tp) for _, _, c, tp in cs]
    cuerpos = "".join(en(x, y, 1, cu) for (x, y, _, _), (cu, _, _) in zip(cs, partes))
    halos = "".join(en(x, y, 1, ha) for (x, y, _, _), (_, ha, _) in zip(cs, partes))
    hzs = "".join(en(x, y, 1, hz) for (x, y, _, _), (_, _, hz) in zip(cs, partes))
    return gi(ident, defs("cristal", "brillo", "halo") + extra + _luces(freno, halos, luces, 'filter="url(#bp_halo)"')
              + cuerpos + _luces(intermitentes, hzs, luces))


def _luz_azul(ident, cx, cy, r=36):
    return gi(ident, f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{r}" fill="{AZUL_SIRENA}" opacity=".7" filter="url(#bp_haloG)"/>'
                     f'<circle cx="{f(cx)}" cy="{f(cy)}" r="11" fill="#a9dcff" stroke="#e8f6ff" stroke-width="3"/>')


@bloque("vias", "ambulancia, emergencias, sirena, vehículo prioritario, desde arriba, vista cenital",
        "ambulance, emergency vehicle, siren, top view, aerial",
        lambda: ambulancia_cenital(540, 900, ("az1", "az2")), origen="k08m")
def ambulancia_cenital(cx: float, cy: float, luces=("az1", "az2"), s: float = 1.0, giro: float = 0, ident=None) -> str:
    """Ambulancia vista desde arriba (k08m), 104x224, mira arriba: cabina con luna, caja blanca con cruz roja en el
    techo, franjas reflectantes amarillas y rojas y barra de luces con dos destellos azules.
    Ids animables: `luces` = (id izquierda, id derecha) → `parpadea` (vel 2, fases 0 y .5)."""
    w, h = 104, 224
    x0, y0 = -w / 2, -h / 2
    s_ = [f'<rect x="{f(x0 + 8)}" y="{f(y0 + 12)}" width="{w}" height="{h}" rx="16" fill="{SOMBRA_SUELO}" opacity=".28"/>']
    for lado, fy in ((-1, .16), (1, .16), (-1, .8), (1, .8)):
        xr = x0 - 4 if lado < 0 else x0 + w - 10
        s_.append(f'<rect x="{f(xr)}" y="{f(y0 + h * fy - 17)}" width="14" height="34" rx="5" fill="#1b2130"/>')
    s_.append(f'<rect x="{f(x0 + 6)}" y="{f(y0)}" width="{w - 12}" height="{f(h * .3)}" rx="18" fill="#f7f7f2" '
              'stroke="#8f9bb0" stroke-width="3"/>')
    s_.append(f'<path d="M{f(-w * .36)} {f(y0 + h * .07)} Q0 {f(y0 + h * .05)} {f(w * .36)} {f(y0 + h * .07)} '
              f'L{f(w * .32)} {f(y0 + h * .16)} L{f(-w * .32)} {f(y0 + h * .16)} Z" fill="url(#bp_cristal) #1b2a4b"/>')
    s_.append(f'<rect x="{f(x0)}" y="{f(y0 + h * .22)}" width="{w}" height="{f(h * .78)}" rx="10" fill="#fbfbf7" '
              'stroke="#8f9bb0" stroke-width="3"/>')
    for k in range(7):   # franjas reflectantes en los bordes
        yk = y0 + h * .27 + k * 22
        col = "#f2c21b" if k % 2 == 0 else ROJO
        s_.append(f'<rect x="{f(x0 + 2)}" y="{f(yk)}" width="12" height="22" fill="{col}"/>'
                  f'<rect x="{f(x0 + w - 14)}" y="{f(yk)}" width="12" height="22" fill="{col}"/>')
    s_.append(f'<rect x="-13" y="{f(y0 + h * .48)}" width="26" height="76" rx="4" fill="{ROJO}"/>'
              f'<rect x="-38" y="{f(y0 + h * .48 + 25)}" width="76" height="26" rx="4" fill="{ROJO}"/>')
    s_.append(f'<rect x="{f(x0)}" y="{f(y0 + h * .22)}" width="{w}" height="{f(h * .78)}" rx="10" fill="url(#bp_brillo) transparent"/>')
    s_.append(f'<rect x="{f(-w * .4)}" y="{f(y0 + h * .235)}" width="{f(w * .8)}" height="18" rx="8" fill="#24345a"/>')
    s_.append(_luz_azul(luces[0], -w * .3, y0 + h * .235 + 9) + _luz_azul(luces[1], w * .3, y0 + h * .235 + 9))
    s_ += [f'<rect x="{f(xf)}" y="{f(y0 + 3)}" width="22" height="8" rx="4" fill="#fff3c2"/>' for xf in (x0 + 12, x0 + w - 34)]
    return gi(ident, defs("cristal", "brillo", "haloG") + en(cx, cy, s, "".join(s_), giro))


@bloque("vias", "bomberos, camión de bomberos, emergencias, escalera, sirena, vista cenital",
        "fire truck, fire engine, firefighters, ladder, siren, top view",
        lambda: bomberos_cenital(540, 900, ("bf1", "bf2")), origen="k08m")
def bomberos_cenital(cx: float, cy: float, luces=("bf1", "bf2"), s: float = 1.0, giro: float = 0, ident=None) -> str:
    """Camión de bomberos visto desde arriba (k08m), 112x300, mira arriba: cabina roja con luna, escalera blanca
    encima y barra de luces. Ids animables: `luces` (dos destellos azules) → `parpadea`."""
    w, h = 112, 300
    x0, y0 = -w / 2, -h / 2
    rojo, oscuro = "#c8343c", "#7d1a22"
    s_ = [f'<rect x="{f(x0 + 8)}" y="{f(y0 + 12)}" width="{w}" height="{h}" rx="14" fill="{SOMBRA_SUELO}" opacity=".28"/>']
    for fy in (.13, .62, .82):
        s_ += [f'<rect x="{f(xr)}" y="{f(y0 + h * fy - 18)}" width="14" height="36" rx="5" fill="#1b2130"/>'
               for xr in (x0 - 4, x0 + w - 10)]
    s_.append(f'<rect x="{f(x0)}" y="{f(y0)}" width="{w}" height="{h}" rx="14" fill="{rojo}" stroke="{oscuro}" stroke-width="3"/>')
    s_.append(f'<path d="M{f(-w * .38)} {f(y0 + 16)} Q0 {f(y0 + 10)} {f(w * .38)} {f(y0 + 16)} '
              f'L{f(w * .35)} {f(y0 + 52)} L{f(-w * .35)} {f(y0 + 52)} Z" fill="url(#bp_cristal) #1b2a4b"/>')
    s_.append(f'<rect x="{f(x0 + 8)}" y="{f(y0 + 88)}" width="{w - 16}" height="{h - 100}" rx="8" fill="#a52830"/>')
    for xr in (-26, 18):
        s_.append(f'<rect x="{xr}" y="{f(y0 + 96)}" width="8" height="{h - 116}" rx="3" fill="#eef1f6"/>')
    s_ += [f'<rect x="-26" y="{f(y0 + 104 + k * 22)}" width="52" height="5" fill="#eef1f6"/>' for k in range(8)]
    s_.append(f'<rect x="{f(x0)}" y="{f(y0)}" width="{w}" height="{h}" rx="14" fill="url(#bp_brillo) transparent"/>')
    s_.append(f'<rect x="{f(-w * .42)}" y="{f(y0 + 62)}" width="{f(w * .84)}" height="16" rx="7" fill="#24345a"/>')
    s_.append(_luz_azul(luces[0], -w * .32, y0 + 70) + _luz_azul(luces[1], w * .32, y0 + 70))
    return gi(ident, defs("cristal", "brillo", "haloG") + en(cx, cy, s, "".join(s_), giro))


@bloque("vias", "moto, motocicleta, motorista, casco, vista cenital, desde arriba",
        "motorbike, motorcycle, rider, helmet, top view",
        lambda: moto_cenital(470, 900) + moto_cenital(610, 900, "#2f5fa8", chaqueta="#3a3f4a"), origen="k08")
def moto_cenital(cx: float, cy: float, color=ROJO, chaqueta="#6f86b8", s: float = 1.0, giro: float = 0, ident=None) -> str:
    """Moto vista desde arriba con su piloto (k08), ~52x112, mira arriba: ruedas, depósito de `color`, manillar,
    chaqueta y casco sin rasgos."""
    cuerpo = (f'<g filter="url(#sombra2)">'
              f'<rect x="-9" y="-56" width="18" height="34" rx="9" fill="{CARCASA}"/>'
              f'<rect x="-9" y="22" width="18" height="34" rx="9" fill="{CARCASA}"/>'
              f'<ellipse cx="0" cy="0" rx="16" ry="40" fill="{color}"/>'
              f'<path d="M-26 -24 H26" stroke="{CARCASA}" stroke-width="7" stroke-linecap="round"/>'
              f'<ellipse cx="0" cy="6" rx="25" ry="14" fill="{chaqueta}"/>'
              f'<circle cx="0" cy="-4" r="15" fill="{PAPEL}" stroke="{CARCASA}" stroke-width="3"/>'
              f'<path d="M-8 -12 a10 8 0 0 1 16 0" fill="none" stroke="{CARCASA}" stroke-width="3" opacity=".5"/></g>')
    return gi(ident, en(cx, cy, s, cuerpo, giro))


@bloque("vias", "pasarela, puente peatonal, puente, paso elevado, barandilla",
        "footbridge, pedestrian bridge, overpass, walkway, railing",
        lambda: autovia(236, 3, 190, 560, 1600) + pasarela(1340, 1480, 100, 980), celda=(2, 2), origen="k08m")
def pasarela(y0: float = 1340, y1: float = 1480, x0: float = -1900, x1: float = 2100, ident=None) -> str:
    """Pasarela horizontal vista desde arriba (k08m), de x0 a x1 y de y0 a y1: sombra debajo, losas, bordillos y
    barandillas (postes oscuros y pasamanos de color). Un presentador puede andar por encima (pies en y≈y0+90) y
    los coches pasan por debajo. Por defecto cruza todo el mundo de lado a lado (la cámara puede viajar)."""
    s = [defs("grano", "sombra_puente"),
         f'<rect x="{f(x0)}" y="{f(y1)}" width="{f(x1 - x0)}" height="70" fill="url(#bp_sombra_puente) transparent"/>',
         f'<rect x="{f(x0)}" y="{f(y0)}" width="{f(x1 - x0)}" height="{f(y1 - y0)}" fill="{mezcla(PAPEL, PANEL, 55)}"/>',
         f'<rect x="{f(x0)}" y="{f(y0)}" width="{f(x1 - x0)}" height="{f(y1 - y0)}" fill="url(#bp_grano)"/>',
         f'<rect x="{f(x0)}" y="{f(y0)}" width="{f(x1 - x0)}" height="14" fill="{LINEA}"/>',
         f'<rect x="{f(x0)}" y="{f(y1 - 14)}" width="{f(x1 - x0)}" height="14" fill="{LINEA}"/>']
    s += [f'<line x1="{x}" y1="{f(y0 + 14)}" x2="{x}" y2="{f(y1 - 14)}" stroke="{PANEL}" stroke-width="3"/>'
          for x in range(int(x0), int(x1), 150)]
    for yb in (y0 + 7, y1 - 7):   # barandillas: postes oscuros y pasamanos de color
        s += [f'<rect x="{x - 4}" y="{f(yb - 4)}" width="8" height="8" fill="{MARINO}"/>' for x in range(int(x0), int(x1), 46)]
        s.append(f'<rect x="{f(x0)}" y="{f(yb - 2)}" width="{f(x1 - x0)}" height="5" rx="2" fill="{ORO}"/>')
    return gi(ident, "".join(s))


# ------------------------------------------------------------------------------------------------ cuadros y señales
@bloque("vias", "velocímetro, cuentakilómetros, velocidad, km/h, aguja, frenar, marcador",
        "speedometer, speed, gauge, needle, km/h, dashboard, brake",
        lambda: velocimetro(540, 900, 116, 50), origen="k08m")
def velocimetro(cx: float, cy: float, r: float = 116, kmh: float = 50, maximo: int = 120, zona=(0, 12), ident=None,
                id_aguja="aguja", id_valor="vel", valor=None, unidad: str = "km/h") -> str:
    """Velocímetro de 0 a `maximo` (k08m): esfera de papel con aro oscuro, marcas cada 10 (número cada 40), una zona de
    color (`zona`, p. ej. «paso de peatón» de 0 a 12) y la aguja roja en `kmh`.
    Ids animables: `id_aguja` → `mueve` con `giro` (grados; 240° = toda la esfera; la aguja gira sobre el eje porque
    su grupo lleva un círculo invisible centrado en él) · `id_valor` (el número de abajo, en el propio <text>) →
    `cuenta` (con `desde:`). `valor`: el texto del número (por defecto, kmh)."""
    def polar(a, rr):
        return cx + rr * math.sin(math.radians(a)), cy - rr * math.cos(math.radians(a))

    def ang(v):
        return -120 + 240 * v / maximo
    k = r / 116
    s = [f'<g filter="url(#sombra)"><circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r + 26 * k)}" fill="{PAPEL}"/></g>',
         f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r + 16 * k)}" fill="none" stroke="{MARINO}" stroke-width="{f(7 * k)}"/>']
    if zona:
        a0, a1 = polar(ang(zona[0]), r - 6 * k), polar(ang(zona[1]), r - 6 * k)
        grande = 1 if ang(zona[1]) - ang(zona[0]) > 180 else 0
        s.append(f'<path d="M{f(a0[0])} {f(a0[1])} A{f(r - 6 * k)} {f(r - 6 * k)} 0 {grande} 1 {f(a1[0])} {f(a1[1])}" '
                 f'fill="none" stroke="{ORO}" stroke-width="{f(14 * k)}" stroke-linecap="round"/>')
    paso = 10 if maximo <= 160 else 20
    for v in range(0, maximo + 1, paso):
        larga = v % (2 * paso) == 0
        p, q = polar(ang(v), r - 16 * k), polar(ang(v), r - (36 if larga else 28) * k)
        s.append(f'<line x1="{f(p[0])}" y1="{f(p[1])}" x2="{f(q[0])}" y2="{f(q[1])}" stroke="{MARINO}" '
                 f'stroke-width="{f((5 if larga else 3) * k)}" stroke-linecap="round"/>')
        if v % (4 * paso) == 0:
            n = polar(ang(v), r - 60 * k)
            s.append(t(n[0], n[1] + 9 * k, round(26 * k), str(v), MARINO, 800, 0, "middle"))
    p = polar(ang(kmh), r - 20 * k)
    s.append(g(id_aguja, f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r - 18 * k)}" fill="none"/>'
                         f'<line x1="{f(cx)}" y1="{f(cy)}" x2="{f(p[0])}" y2="{f(p[1])}" stroke="{ROJO}" '
                         f'stroke-width="{f(9 * k)}" stroke-linecap="round"/>'))
    s.append(f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(16 * k)}" fill="{MARINO}"/>')
    s.append(t(cx, cy + 82 * k, round(42 * k), str(valor if valor is not None else round(kmh)), MARINO, 800, -1, "middle",
               ident=id_valor))
    s.append(t(cx, cy + 106 * k, round(19 * k), unidad, TENUE, 700, 1, "middle"))
    return gi(ident, "".join(s))


@bloque("vias", "señal de velocidad, límite de velocidad, señal de tráfico, 30, 50, 120, prohibido pasar de",
        "speed limit sign, traffic sign, road sign, maximum speed",
        lambda: senal_velocidad(420, 900, 30) + senal_velocidad(640, 900, 120, r=80), origen="k08")
def senal_velocidad(cx: float, cy: float, num=30, r: float = 66, ident=None) -> str:
    """Señal de límite de velocidad: disco blanco con aro rojo y la cifra negra (se ajusta al disco)."""
    tam = ajusta(str(num), round(r * .95), r * 1.35, 800, -2)
    return gi(ident, f'<g filter="url(#sombra2)"><circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r)}" fill="#ffffff" stroke="#d62d2d" '
                     f'stroke-width="{f(r * .21)}"/></g>' + t(cx, cy + tam * .35, tam, str(num), "#1b1b22", 800, -2, "middle"))


@bloque("vias", "peatón, paso de peatón, a paso de peatón, andando, caminar, insignia",
        "pedestrian, walking, walking pace, badge, person walking",
        lambda: peaton_insignia(540, 900, 60), origen="k08m")
def peaton_insignia(cx: float, cy: float, r: float = 42, color=ORO, ident=None) -> str:
    """Insignia redonda con un peatón andando (pictograma sin rasgos), de k08m («a paso de peatón»)."""
    k = r / 42
    return gi(ident, f'<g filter="url(#sombra2)"><circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r)}" fill="{color}"/></g>'
                     f'<g transform="translate({f(cx)} {f(cy)}) scale({k:.3f})" fill="none" stroke="{MARINO}" stroke-width="7" '
                     f'stroke-linecap="round" stroke-linejoin="round"><circle cx="2" cy="-23" r="7" fill="{MARINO}" stroke="none"/>'
                     '<path d="M0 -12 L-3 8 L-12 26 M-3 8 L9 25 M-1 -8 L-14 2 M0 -8 L12 -1"/></g>')


@bloque("vias", "coche de perfil, coche de lado, turismo, vehículo, coche patrulla, radar móvil",
        "car side view, car profile, sedan, vehicle, police car, mobile radar",
        lambda: coche_perfil(540, 960, 1.0, ACENTO) + coche_perfil(540, 1260, .8, "#2f5fa8", espejo=True, radar=True),
        origen="x13")
def coche_perfil(cx: float, suelo: float, s: float = 1.0, color=ACENTO, espejo: bool = False, radar: bool = False,
                 ident=None) -> str:
    """Coche de perfil con las lunas tintadas (no se ve a nadie), de x13: 446x202 a escala 1, centrado en cx con las
    ruedas en `suelo`. Mira a la derecha (`espejo`: a la izquierda). `radar`: equipo de radar en el techo."""
    eq = (f'<rect x="196" y="-30" width="96" height="38" rx="9" fill="{PANEL}"/>'
          f'<rect x="262" y="-30" width="30" height="38" fill="{mezcla(PANEL, CARCASA, 80)}"/>'
          '<circle cx="282" cy="-11" r="11" fill="url(#bp_lente) #1b2a4d"/>') if radar else ""
    cuerpo = (f'{eq}<path d="M0 122 Q0 92 30 86 L96 78 L150 20 Q160 8 182 8 L300 8 Q320 8 336 22 L388 78 L426 88 '
              f'Q446 94 446 122 L446 150 Q446 162 434 162 L12 162 Q0 162 0 150 Z" fill="{color}"/>'
              f'<path d="M170 28 L128 76 L250 76 L250 28 Z" fill="{CARCASA}" opacity=".9"/>'
              f'<path d="M266 28 L266 76 L368 76 L322 28 Z" fill="{CARCASA}" opacity=".9"/>'
              f'<path d="M150 20 Q160 8 182 8 L300 8 Q320 8 336 22" fill="none" stroke="#fff" stroke-opacity=".35" stroke-width="5"/>'
              f'<rect x="418" y="104" width="22" height="16" rx="5" fill="#fff7d6"/><rect x="4" y="104" width="16" height="16" rx="5" fill="{ROJO}"/>'
              '<line x1="258" y1="86" x2="258" y2="150" stroke="#000" stroke-opacity=".18" stroke-width="4"/>'
              '<rect x="232" y="100" width="18" height="6" rx="3" fill="#000" opacity=".25"/>'
              f'<circle cx="98" cy="162" r="40" fill="{CARCASA}"/><circle cx="98" cy="162" r="17" fill="{LINEA}"/>'
              f'<circle cx="352" cy="162" r="40" fill="{CARCASA}"/><circle cx="352" cy="162" r="17" fill="{LINEA}"/>')
    e = -1 if espejo else 1
    return gi(ident, defs("lente") + f'<g transform="translate({f(cx)} {f(suelo)}) scale({e * s:g} {s:g}) translate(-223 -202)" '
                                     f'filter="url(#sombra2)">{cuerpo}</g>')


@bloque("vias", "radar, radar fijo, cinemómetro, multa de velocidad, cámara de tráfico, poste",
        "speed camera, fixed radar, traffic camera, speed trap, pole",
        lambda: radar_fijo(390, 640, .9, poste=420), origen="x13")
def radar_fijo(x: float, y: float, s: float = 1.0, poste: float = 530, ident=None) -> str:
    """Radar fijo (cinemómetro) de x13: carcasa clara con visera, cristal oscuro, lente, flash y luz roja, sobre un
    poste de `poste` px. (x, y) = esquina de arriba a la izquierda de la carcasa (310x210 a escala 1)."""
    gris = mezcla(PANEL, CARCASA, 85)
    return gi(ident, defs("cristal_radar", "lente") + f'<g transform="translate({f(x)} {f(y)}) scale({s:g})">'
              f'<rect x="135" y="200" width="40" height="{f(poste)}" rx="8" fill="{LINEA}"/>'
              f'<rect x="120" y="196" width="70" height="34" rx="8" fill="{gris}"/>'
              '<g filter="url(#sombra)">'
              f'<rect width="310" height="210" rx="20" fill="{PANEL}"/>'
              f'<path d="M250 0 h40 a20 20 0 0 1 20 20 v170 a20 20 0 0 1 -20 20 h-40 z" fill="{gris}"/>'
              f'<rect x="-14" y="-26" width="338" height="36" rx="12" fill="{LINEA}"/>'
              '<rect x="26" y="40" width="214" height="134" rx="16" fill="url(#bp_cristal_radar) #1b2a4b"/>'
              '<circle cx="92" cy="107" r="46" fill="url(#bp_lente) #1b2a4d" stroke="#3c4f7a" stroke-width="7"/>'
              '<circle cx="92" cy="107" r="17" fill="#050a16"/><circle cx="78" cy="92" r="8" fill="#fff" opacity=".65"/>'
              '<rect x="160" y="62" width="62" height="88" rx="10" fill="#22325a"/>'
              '<path d="M168 76 h46 M168 92 h46 M168 108 h46 M168 124 h46 M168 140 h46" stroke="#3c4f7a" stroke-width="4"/>'
              f'<circle cx="272" cy="186" r="7" fill="{ROJO}"/></g></g>')


@bloque("vias", "radar de trípode, radar móvil, cinemómetro, control de velocidad, trípode",
        "tripod speed camera, mobile radar, speed check, tripod",
        lambda: radar_tripode(430, 700), origen="x13")
def radar_tripode(x: float, y: float, s: float = 1.0, ident=None) -> str:
    """Radar estático de trípode (x13): caja con cristal y lente sobre un trípode. (x, y) = esquina de arriba a la
    izquierda de la caja (220x134; con el trípode, 220x440 a escala 1)."""
    gris = mezcla(PANEL, CARCASA, 85)
    return gi(ident, defs("cristal_radar", "lente") + f'<g transform="translate({f(x)} {f(y)}) scale({s:g})">'
              f'<g stroke="{LINEA}" stroke-width="12" stroke-linecap="round">'
              '<line x1="110" y1="150" x2="20" y2="430"/><line x1="110" y1="150" x2="200" y2="430"/>'
              '<line x1="110" y1="150" x2="110" y2="440"/></g>'
              f'<rect x="88" y="126" width="44" height="40" rx="6" fill="{gris}"/>'
              f'<g filter="url(#sombra)"><rect width="220" height="134" rx="18" fill="{PANEL}"/>'
              f'<path d="M180 0 h22 a18 18 0 0 1 18 18 v98 a18 18 0 0 1 -18 18 h-22 z" fill="{gris}"/>'
              '<rect x="20" y="22" width="150" height="90" rx="12" fill="url(#bp_cristal_radar) #1b2a4b"/>'
              '<circle cx="70" cy="67" r="32" fill="url(#bp_lente) #1b2a4d" stroke="#3c4f7a" stroke-width="6"/>'
              '<circle cx="70" cy="67" r="12" fill="#050a16"/><circle cx="60" cy="56" r="6" fill="#fff" opacity=".65"/>'
              '<rect x="118" y="40" width="36" height="54" rx="8" fill="#22325a"/></g></g>')


@bloque("vias", "ondas, señal, radar, sonido, ruido, wifi, emisión, arcos",
        "waves, signal, radar waves, sound waves, noise, broadcast, arcs",
        lambda: ondas(380, 900, ident="ondas1") + ondas(600, 900, (60, 105, 150), 42, discontinua=False, color=ROJO),
        origen="x13, x15")
def ondas(cx: float, cy: float, radios=(70, 125, 180), apertura: float = 32, giro: float = 0, grosor: float = 12,
          color=ACENTO, discontinua: bool = True, desvanece: bool = False, ident=None) -> str:
    """Ondas: arcos abiertos hacia la derecha (girados `giro` grados) desde (cx, cy). Las del radar (x13) son
    discontinuas: con el efecto `flujo` corren; las del sonido (x15), continuas y cada una más tenue (`desvanece`).
    Ids animables: `ident` (el grupo, SIN transform: el giro va dentro) → `flujo`, `late`, `aparece`, `rellena`."""
    a = math.radians(apertura)
    arcos = []
    for k, r in enumerate(radios):
        op = f' opacity="{1 - .22 * k:.2f}"' if desvanece or not discontinua else ""
        arcos.append(f'<path d="M{f(cx + r * math.cos(a))} {f(cy - r * math.sin(a))} A{r} {r} 0 0 1 '
                     f'{f(cx + r * math.cos(a))} {f(cy + r * math.sin(a))}"{op}/>')
    raya = ' stroke-dasharray="26 18"' if discontinua else ""
    return g(ident, f'<g transform="rotate({giro:g} {f(cx)} {f(cy)})">{"".join(arcos)}</g>',
             f'fill="none" stroke="{color}" stroke-width="{grosor:g}" stroke-linecap="round"{raya}')


# ------------------------------------------------------------------------------------------------ tren (m11)
VENTANA_TREN = "#2d3550"


@bloque("vias", "tren desde arriba, tren en el mapa, vista cenital, alta velocidad, AVE, Avant, cercanías, ferrocarril, "
        "ruta en tren",
        "train top view, train on a map, high-speed train, railway, commuter train, rail route",
        lambda: (tren_cenital(400, 900, 2.2) + tren_cenital(680, 900, 2.2, "#ef8a1f", giro=-30)), origen="m11")
def tren_cenital(cx: float = 0, cy: float = 0, s: float = 1.0, color=ROJO, giro: float = 0, ident=None) -> str:
    """Tren visto desde arriba (m11), 80x20 a escala 1, mirando a la derecha (+x): techo blanco con la franja del color,
    morro con la luna y la junta entre coches. Pensado para recorrer una ruta de mapa con el efecto `ruta` y
    `orienta: true` (gira con la curva y, al ser simétrico, nunca queda boca abajo). Ids: `ident` → `ruta`, `pop`."""
    cuerpo = ('<path d="M-38,-10 H22 C34,-10 40,-5 40,0 C40,5 34,10 22,10 H-38 Q-40,10 -40,8 V-8 Q-40,-10 -38,-10 Z" '
              f'fill="#fbfbfb" stroke="{CARCASA}" stroke-width="2.5" stroke-linejoin="round"/>'
              f'<rect x="-38" y="-2.6" width="62" height="5.2" fill="{color}"/>'
              f'<path d="M25,-7.5 C32,-6.5 36.5,-3.5 36.5,0 C36.5,3.5 32,6.5 25,7.5 Z" fill="{VENTANA_TREN}"/>'
              f'<line x1="-6" y1="-10" x2="-6" y2="10" stroke="{CARCASA}" stroke-width="2"/>')
    return gi(ident, en(cx, cy, s, cuerpo, giro))


@bloque("vias", "tren de perfil, tren de alta velocidad, AVE, Avant, tren de lado, ferrocarril, viaje en tren, vagón",
        "train side view, high-speed train, bullet train, railway, rail travel, carriage",
        lambda: tren_perfil(540, 960, 1.6), celda=(2, 1), origen="m11")
def tren_perfil(cx: float = 0, suelo: float = 0, s: float = 1.0, franja=ROJO, espejo: bool = False, ident=None) -> str:
    """Tren de alta velocidad de perfil (m11), genérico y sin logos: dos coches blancos (el de cabeza con el morro
    largo), banda de ventanas, franja del color, bogies y pantógrafo. 472x84 a escala 1, centrado en cx con las ruedas
    en `suelo`; mira a la derecha (`espejo`: a la izquierda). Ids: `ident` → `avanza` (que cruce la pantalla)."""
    tr = f'stroke="{CARCASA}" stroke-width="3" stroke-linejoin="round"'
    bogies = "".join(f'<rect x="{x - 26}" y="-15" width="52" height="9" rx="3" fill="#3d3946"/>'
                     f'<circle cx="{x - 13}" cy="-4" r="7" fill="#2b2b33" stroke="#8b8494" stroke-width="2"/>'
                     f'<circle cx="{x + 13}" cy="-4" r="7" fill="#2b2b33" stroke="#8b8494" stroke-width="2"/>'
                     for x in (-196, -52, 26, 160))
    cuerpo = (bogies
              + f'<path d="M-120,-68 L-104,-86 L-88,-68 M-112,-86 H-96" fill="none" {tr}/>'
              + f'<rect x="-236" y="-68" width="224" height="56" rx="10" fill="#fbfbfb" {tr}/>'
              + f'<rect x="-15" y="-60" width="12" height="44" fill="#3d3946"/>'
              + f'<path d="M-4,-68 H128 C178,-68 222,-48 236,-22 Q238,-12 228,-12 H-4 Z" fill="#fbfbfb" {tr}/>'
              + f'<rect x="-222" y="-56" width="196" height="14" rx="6" fill="{VENTANA_TREN}"/>'
              + f'<path d="M10,-56 H140 C156,-56 168,-52 178,-47 L184,-42 H10 Z" fill="{VENTANA_TREN}"/>'
              + f'<path d="M172,-60 C196,-57 216,-45 226,-31 L208,-31 C198,-42 186,-50 172,-52 Z" fill="{VENTANA_TREN}"/>'
              + f'<rect x="-236" y="-31" width="224" height="7" fill="{franja}"/>'
              + f'<path d="M-4,-31 H226 L230,-24 H-4 Z" fill="{franja}"/>'
              + '<rect x="-232" y="-15" width="460" height="3" fill="#000" opacity=".12"/>')
    e = -1 if espejo else 1
    return gi(ident, f'<g transform="translate({f(cx)} {f(suelo)}) scale({e * s:g} {s:g})">{cuerpo}</g>')


@bloque("vias", "escaleras mecánicas, escalera mecánica, remonte, subir la cuesta, rampa, cuesta, casco histórico",
        "escalator, moving stairs, uphill escalator, ramp, slope, old town",
        lambda: escalera_mecanica(320, 1180, 760, 800, pref="em_ej", ancho=1.6), origen="m11")
def escalera_mecanica(x0: float, y0: float, x1: float, y1: float, pref: str = "em", ancho: float = 1.0,
                      persona: bool = True, color_persona=ROJO) -> str:
    """Escalera mecánica de lado (m11, las de Safont en Toledo) que sube de (x0, y0) a (x1, y1): costado gris, peldaños
    claros, cristal de la barandilla y pasamanos; `ancho` escala el grosor. Ids: `pref`_pel (los peldaños) → `flujo`
    (vel ~40: suben); `pref`_per (un pictograma sin rasgos que sube) → `ruta` con `ruta: pref_ruta` (el trazado, oculto)."""
    L = math.hypot(x1 - x0, y1 - y0) or 1
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    nx, ny = (uy, -ux) if ux >= 0 else (-uy, ux)       # normal hacia arriba (lado de la barandilla)
    k = ancho

    def off(d):
        return x0 + nx * d, y0 + ny * d, x1 + nx * d, y1 + ny * d

    def linea(d):
        a, b, c, e = off(d)
        return f"M{f(a)},{f(b)} L{f(c)},{f(e)}"

    def quad(d0, d1):
        a0, b0, c0, e0 = off(d0)
        a1, b1, c1, e1 = off(d1)
        return f"M{f(a0)},{f(b0)} L{f(c0)},{f(e0)} L{f(c1)},{f(e1)} L{f(a1)},{f(b1)} Z"
    costado = f'<path d="{quad(-4 * k, -30 * k)}" fill="#7a808c" stroke="{CARCASA}" stroke-width="{f(2.5 * k)}" stroke-linejoin="round"/>'
    base = f'<path d="{linea(4 * k)}" stroke="#9aa3b2" stroke-width="{f(17 * k)}" fill="none"/>'
    peldanos = (f'<path id="{pref}_pel" d="{linea(4 * k)}" stroke="#eef1f6" stroke-width="{f(13 * k)}" fill="none" '
                f'stroke-dasharray="{f(9 * k)} {f(5 * k)}"/>')
    cristal = f'<path d="{quad(13 * k, 38 * k)}" fill="#cfe8f3" opacity=".6" stroke="#9fc3d6" stroke-width="{f(1.5 * k)}"/>'
    pasamanos = f'<path d="{linea(40 * k)}" stroke="{CARCASA}" stroke-width="{f(6 * k)}" stroke-linecap="round" fill="none"/>'
    out = costado + base + peldanos + cristal
    if persona:
        ax, ay, _, _ = off(30 * k)
        fig = (f'<circle cx="{f(ax)}" cy="{f(ay - 17 * k)}" r="{f(7 * k)}" fill="{CARCASA}"/>'
               f'<rect x="{f(ax - 7 * k)}" y="{f(ay - 8 * k)}" width="{f(14 * k)}" height="{f(24 * k)}" rx="{f(6 * k)}" fill="{color_persona}"/>')
        out += (f'<path id="{pref}_ruta" d="{linea(30 * k)}" fill="none" stroke="none"/>'
                + g(f"{pref}_per", fig))
    return out + pasamanos


# ------------------------------------------------------------------------------------------------ autobús urbano (m18)
BUS_AZUL, BUS_AZUL_O, BUS_BLANCO, BUS_CRISTAL, LED_FONDO, LED_AMBAR = "#1f5fae", "#164580", "#f7f8fa", "#2a3550", "#141318", "#ffb000"


@bloque("vias", "autobús, bus urbano, autobús eléctrico, EMT, autobús de perfil, línea de autobús, transporte público",
        "city bus, electric bus, bus side view, public transport, bus line",
        lambda: bus_perfil(540, 1100, 1.0, letreros=("001 MONCLOA",), pref="bus_ej"), origen="m18")
def bus_perfil(cx: float, suelo: float, s: float = 1.0, color=BUS_AZUL, letreros=("001",), pref: str = "bus",
               espejo: bool = False, ident=None) -> str:
    """Autobús urbano eléctrico de perfil (m18), genérico y sin logos: carrocería blanca con faldón y franja del color,
    banda de ventanas, dos puertas de cristal, baterías en el techo, rayo de «eléctrico» y letrero LED de destino en el
    costado. ~720x300 a s=1; centrado en cx con las ruedas en `suelo`; mira a la derecha (`espejo`: a la izquierda).
    Ids: `{pref}_r1`/`{pref}_r2` las ruedas (`gira`), `{pref}_l0`, `{pref}_l1`… cada letrero (el 0 se ve; los demás se
    animan con `aparece` y el anterior con `sale`: «001 MONCLOA» → «FUERA DE SERVICIO»), `{pref}_luz` el faro
    (`enciende` de noche), `{pref}_c` la carrocería (`flota` suave mientras rueda)."""
    tr = f'stroke="{CARCASA}" stroke-width="4" stroke-linejoin="round"'
    caja = (f'<rect x="-340" y="-300" width="300" height="22" rx="10" fill="#cfd5df" {tr}/>'          # baterías
            f'<rect x="-20" y="-296" width="190" height="18" rx="9" fill="#cfd5df" {tr}/>'
            f'<path d="M-360,-270 Q-360,-282 -346,-282 H318 Q352,-282 356,-250 L362,-60 Q362,-36 340,-36 H-346 '
            f'Q-360,-36 -360,-50 Z" fill="{BUS_BLANCO}" {tr}/>'
            f'<path d="M-360,-110 H360 L362,-60 Q362,-36 340,-36 H-346 Q-360,-36 -360,-50 Z" fill="{color}"/>'
            f'<rect x="-360" y="-126" width="720" height="10" fill="{color}"/>'
            f'<path d="M-360,-270 Q-360,-282 -346,-282 H318 Q352,-282 356,-250 L362,-60 Q362,-36 340,-36 H-346 '
            f'Q-360,-36 -360,-50 Z" fill="none" {tr}/>')
    ventanas = "".join(f'<rect x="{x}" y="-226" width="{w}" height="94" rx="10" fill="{BUS_CRISTAL}"/>'
                       for x, w in ((-342, 120), (-212, 120), (60, 124), (196, 60)))
    brillo = "".join(f'<path d="M{x + 14},-218 l26,0 l-36,78 l-26,0 Z" fill="#fff" opacity=".13"/>' for x in (-342, -212, 60))
    parabrisas = (f'<path d="M270,-262 H330 Q350,-262 352,-240 L358,-120 H270 Z" fill="{BUS_CRISTAL}"/>'
                  '<path d="M300,-250 l20,0 l-26,110 l-20,0 Z" fill="#fff" opacity=".13"/>')
    puertas = "".join(f'<rect x="{x}" y="-232" width="72" height="194" rx="6" fill="{BUS_CRISTAL}" stroke="#9aa6bd" stroke-width="5"/>'
                      f'<line x1="{x + 36}" y1="-230" x2="{x + 36}" y2="-40" stroke="#9aa6bd" stroke-width="4"/>'
                      for x in (-80, 268 - 76))
    rayo = (f'<circle cx="-300" cy="-80" r="22" fill="#2e9e6b" stroke="#fff" stroke-width="4"/>'
            '<path d="M-296,-96 L-310,-78 H-300 L-304,-62 L-288,-84 H-298 Z" fill="#fff"/>')
    faro = (f'<rect x="338" y="-92" width="22" height="20" rx="6" fill="#fff6c8" {tr}/>'
            + gi(f"{pref}_luz", '<ellipse cx="372" cy="-82" rx="26" ry="16" fill="#fff3a0" opacity=".8"/>'))
    led = '<rect x="-210" y="-276" width="420" height="48" rx="8" fill="#141318" stroke="#3d3946" stroke-width="3"/>'
    for i, txt in enumerate(letreros):
        tam = ajusta(txt, 34, 380, 900, 1.5)
        led += g(f"{pref}_l{i}", t(0, -240, tam, txt, LED_AMBAR, 900, 1.5, "middle"))

    def rueda(x, k):
        return (f'<circle cx="{x}" cy="-44" r="50" fill="{CARCASA}" opacity=".9"/>'            # paso de rueda
                + g(f"{pref}_r{k}", f'<g transform="translate({x} -44)"><circle r="42" fill="#2b2b33"/>'
                    '<circle r="22" fill="#c9ced8"/><rect x="-4" y="-22" width="8" height="44" fill="#7b8190"/>'
                    '<rect x="-22" y="-4" width="44" height="8" fill="#7b8190"/><circle r="6" fill="#2b2b33"/></g>'))
    cuerpo = g(f"{pref}_c", caja + ventanas + brillo + parabrisas + puertas + rayo + faro + led)
    sombra = '<ellipse cx="0" cy="2" rx="370" ry="14" fill="#000" opacity=".22"/>'
    e = -1 if espejo else 1
    return gi(ident, f'<g transform="translate({f(cx)} {f(suelo)}) scale({e * s:g} {s:g})">'
                     + sombra + cuerpo + rueda(-230, 1) + rueda(220, 2) + '</g>')


@bloque("vias", "parada de autobús, marquesina, panel de tiempo de espera, próximo autobús, minutos, EMT",
        "bus stop, bus shelter, waiting time display, next bus, minutes",
        lambda: marquesina(540, 1200, 1.2, panel=("001", "7 min"), pref="mq_ej"), origen="m18")
def marquesina(cx: float, suelo: float, s: float = 1.0, panel=("001", "7 min"), pref: str = "mq", ident=None) -> str:
    """Marquesina de autobús (m18): tejadillo, cristal trasero translúcido, banco, poste con la señal de parada y el
    panel LED de espera colgado del techo con la línea y los minutos. ~380x420 a s=1, centrada en cx con el pie en
    `suelo`. Ids: `{pref}_min` el texto de los minutos (`cuenta` con `desde`), `{pref}_led` el panel (`late`)."""
    tr = f'stroke="{CARCASA}" stroke-width="4" stroke-linejoin="round"'
    linea, minutos = panel
    cuerpo = (f'<rect x="-180" y="-360" width="12" height="360" fill="#5b6270" {tr}/>'
              f'<rect x="168" y="-360" width="12" height="360" fill="#5b6270" {tr}/>'
              '<rect x="-168" y="-330" width="336" height="300" fill="#cfe8f3" opacity=".42" stroke="#9fc3d6" stroke-width="3"/>'
              '<path d="M-150,-320 l60,0 l-120,280 l-30,0 Z" fill="#fff" opacity=".18"/>'
              f'<rect x="-200" y="-384" width="400" height="26" rx="8" fill="#e3e8f1" {tr}/>'
              f'<rect x="-130" y="-112" width="260" height="16" rx="6" fill="#7b8190" {tr}/>'
              f'<rect x="-110" y="-96" width="10" height="96" fill="#5b6270"/><rect x="100" y="-96" width="10" height="96" fill="#5b6270"/>'
              f'<rect x="232" y="-420" width="10" height="420" fill="#5b6270" {tr}/>'
              f'<circle cx="237" cy="-430" r="34" fill="{BUS_AZUL}" stroke="#fff" stroke-width="6"/>'
              '<rect x="222" y="-446" width="30" height="32" rx="5" fill="#fff"/>'
              f'<rect x="227" y="-441" width="20" height="14" rx="3" fill="{BUS_AZUL}"/>')
    tl = ajusta(linea, 34, 110, 900, 1)
    tm = ajusta(minutos, 34, 170, 900, 0)
    led = g(f"{pref}_led",
            '<rect x="-150" y="-358" width="300" height="64" rx="8" fill="#141318" stroke="#3d3946" stroke-width="4"/>'
            + t(-90, -314, tl, linea, LED_AMBAR, 900, 1, "middle")
            + t(50, -314, tm, minutos, LED_AMBAR, 900, 0, "middle", ident=f"{pref}_min"))
    sombra = '<ellipse cx="20" cy="2" rx="230" ry="12" fill="#000" opacity=".18"/>'
    return gi(ident, f'<g transform="translate({f(cx)} {f(suelo)}) scale({s:g})">' + sombra + cuerpo + led + '</g>')
