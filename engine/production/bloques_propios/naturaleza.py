"""Campo y cielo: árboles y campo vistos desde arriba (k08m), sombras de nubes, sol, luna, nube de tormenta y la
Tierra (x07, x10, k07, x16, n01)."""
from __future__ import annotations

import math
import random

from ._comun import (ORO, PANEL, SOMBRA_SUELO, SUELO, HIERBA, HIERBA_CLARA, TENUE, TINTA, VERDE_ARBOL, CARCASA,
                     bloque, defs, f, g, gi, mezcla, uid)

SOL = "var(--oro, #f2b53a)"          # en legal_claro, su oro; en el resto, amarillo de sol (el acento rojo no vale)


def _arbol(cx, cy, r, rnd, verdes=VERDE_ARBOL):
    lob = [(cx + r * .42 * math.cos(a), cy + r * .42 * math.sin(a), r * rnd.uniform(.5, .62))
           for a in [rnd.uniform(0, 6.3) + k * 1.257 for k in range(5)]]
    sombra = "".join(f'<circle cx="{f(x + r * .32)}" cy="{f(y + r * .42)}" r="{f(rr)}"/>' for x, y, rr in lob)
    borde = "".join(f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(rr + 4)}"/>' for x, y, rr in lob)
    copa = "".join(f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(rr)}"/>' for x, y, rr in lob)
    luz = "".join(f'<circle cx="{f(x - rr * .28)}" cy="{f(y - rr * .3)}" r="{f(rr * .55)}"/>' for x, y, rr in lob[:3])
    return (f'<g fill="{SOMBRA_SUELO}" opacity=".13">{sombra}</g><g fill="{verdes[0]}">{borde}</g>'
            f'<g fill="{verdes[1]}">{copa}</g><g fill="{verdes[2]}" opacity=".9">{luz}</g>')


@bloque("naturaleza", "árbol, árbol desde arriba, copa, vista cenital, arboleda, parque",
        "tree, tree top view, treetop, aerial tree, canopy, park",
        lambda: arbol_cenital(420, 900, 70, 1) + arbol_cenital(600, 920, 56, 2) + arbol_cenital(740, 880, 80, 3),
        origen="k08m")
def arbol_cenital(cx: float, cy: float, r: float = 70, semilla: int = 1, verdes=VERDE_ARBOL, ident=None) -> str:
    """Árbol visto desde arriba (k08m): copa de cinco lóbulos con borde, luz arriba a la izquierda y sombra proyectada
    abajo a la derecha. `verdes` = (borde, copa, luz); `semilla` cambia la forma."""
    return gi(ident, _arbol(cx, cy, r, random.Random(semilla), verdes))


@bloque("naturaleza", "campo, hierba, prado, terreno, suelo, paisaje desde arriba, flores, matas, árboles",
        "field, grass, meadow, ground, landscape top view, flowers, bushes, trees, countryside",
        lambda: campo(160, 600, 920, 1300, semilla=4), celda=(2, 2), origen="k08m")
def campo(x0: float, y0: float, x1: float, y1: float, semilla: int = 31, manchas: bool = True, matas: bool = True,
          flores: bool = True, arboles: bool = True, sin_arboles=(), paso_arboles=(170, 290), suelo: bool = True,
          recorte: bool = True, ident=None) -> str:
    """Campo visto desde arriba (k08m) en el rectángulo (x0, y0)-(x1, y1): suelo del color de la marca, manchas de
    hierba más clara, matas de tres trazos, flores del color de acento y árboles en filas sueltas (`sin_arboles`:
    tramos (ya, yb) de y sin árboles, p. ej. bajo una pasarela). `suelo=False`: sin el fondo (encima de otro);
    `recorte=False`: las manchas y los árboles del borde pueden salirse del rectángulo (un mundo más grande)."""
    rnd = random.Random(semilla)
    w, h = x1 - x0, y1 - y0
    s = [f'<rect x="{f(x0)}" y="{f(y0)}" width="{f(w)}" height="{f(h)}" fill="{SUELO}"/>'] if suelo else []
    if manchas:
        for _ in range(max(1, int(w * h / 90000))):
            s.append(f'<ellipse cx="{f(rnd.uniform(x0, x1))}" cy="{f(rnd.uniform(y0, y1))}" rx="{f(rnd.uniform(60, 160))}" '
                     f'ry="{f(rnd.uniform(30, 80))}" fill="{HIERBA_CLARA}" opacity=".7"/>')
    if matas:
        for _ in range(int(w * h / 12000)):
            x, y = rnd.uniform(x0 + 6, x1 - 6), rnd.uniform(y0 + 14, y1)
            s.append(f'<path d="M{f(x)} {f(y)} l-5 -11 M{f(x)} {f(y)} l0 -13 M{f(x)} {f(y)} l5 -11" stroke="{HIERBA}" '
                     'stroke-width="3" stroke-linecap="round" fill="none"/>')
    if flores:
        s += [f'<circle cx="{f(rnd.uniform(x0, x1))}" cy="{f(rnd.uniform(y0, y1))}" r="{f(rnd.uniform(3, 5))}" '
              f'fill="{ORO}" opacity=".75"/>' for _ in range(int(w * h / 50000))]
    if arboles:
        pos = []
        n_col = max(1, int(w // 260))
        for c in range(n_col):
            ca, cb = x0 + w * c / n_col, x0 + w * (c + 1) / n_col
            y = y0 + rnd.uniform(0, 120)
            while y < y1 - 40:
                if not any(a - 110 < y < b + 50 for a, b in sin_arboles):
                    r = rnd.uniform(54, 82)
                    pos.append((rnd.uniform(ca + min(r, (cb - ca) / 2), max(ca + min(r, (cb - ca) / 2) + 1, cb - r)), y, r))
                y += rnd.uniform(*paso_arboles)
        s += [_arbol(x, y, r, rnd) for x, y, r in sorted(pos, key=lambda a: a[1])]
    if recorte:
        cid = uid("bp_campo")
        return gi(ident, f'<clipPath id="{cid}"><rect x="{f(x0)}" y="{f(y0)}" width="{f(w)}" height="{f(h)}"/></clipPath>'
                         f'<g clip-path="url(#{cid})">{"".join(s)}</g>')
    return gi(ident, "".join(s))


@bloque("naturaleza", "sombras de nubes, nubes, sombra, cielo, vista cenital, día nublado",
        "cloud shadows, clouds, shadow, aerial view, overcast",
        lambda: campo(160, 560, 920, 1360, semilla=4, arboles=False) + sombras_nubes(380, 760, 700, 1160, 3),
        celda=(2, 2), origen="k08m")
def sombras_nubes(x0: float, y0: float, x1: float, y1: float, n: int = 9, semilla: int = 5, ident="nubes") -> str:
    """Sombras de nubes vistas desde arriba (k08m): elipses difuminadas que, con `avanza` (vx≈20, `continua`),
    cruzan despacio el mundo sin saltar en los cortes. Ids: `ident` → `avanza`."""
    rnd = random.Random(semilla)
    cuerpo = "".join(f'<ellipse cx="{f(rnd.uniform(x0, x1))}" cy="{f(rnd.uniform(y0, y1))}" rx="{f(rnd.uniform(240, 380))}" '
                     f'ry="{f(rnd.uniform(140, 220))}" fill="url(#bp_nube) transparent"/>' for _ in range(n))
    return defs("nube") + g(ident, cuerpo)


@bloque("naturaleza", "sol, verano, buen tiempo, calor, vacaciones, rayos",
        "sun, summer, sunny, heat, holidays, sunshine, rays",
        lambda: sol(540, 900, 80, "sol1"), origen="x07")
def sol(cx: float, cy: float, r: float = 62, ident="sol", color=SOL, filo: bool = False) -> str:
    """Sol de ocho rayos redondeados con un círculo de luz dentro (x07). Ids: `ident` (rayos y disco, en un <g> SIN
    transform alrededor de (cx, cy)) → `gira` (lento), `late`, `pop`. `filo`: contorno de tinta (estilo papel)."""
    trazo = f' stroke="{TINTA}" stroke-width="4"' if filo else ""
    rayos = "".join(f'<rect x="{f(-r * .145)}" y="{f(-r * 1.84)}" width="{f(r * .29)}" height="{f(r * .58)}" '
                    f'rx="{f(r * .145)}" fill="{color}"{trazo} transform="rotate({k * 45})"/>' for k in range(8))
    return (f'<g transform="translate({f(cx)} {f(cy)})">' + g(ident, rayos + f'<circle r="{f(r)}" fill="{color}"{trazo}/>'
            f'<circle r="{f(r * .74)}" fill="#fff" opacity=".35"/>') + '</g>')


@bloque("naturaleza", "luna, noche, de noche, estrellas, dormir, nocturno, media luna",
        "moon, night, stars, crescent, sleep, nighttime",
        lambda: luna(540, 900, 70, "luna1"), origen="k07, x10, x15")
def luna(cx: float, cy: float, r: float = 60, ident=None, estrellas: bool = True, color="var(--oro, #f7d774)",
         filo: bool = False, lado: str = "izq") -> str:
    """Media luna con dos destellos (k07, x10, x15). `lado`: hacia dónde abre la luna (izq: la panza a la izquierda,
    destellos a la derecha; der: al revés). `filo`: contorno de tinta (estilo papel, m09)."""
    e = 1 if lado == "izq" else -1
    trazo = f' stroke="{TINTA}" stroke-width="3" stroke-linejoin="round"' if filo else ""
    est = ""
    if estrellas:
        est = "".join(f'<path transform="translate({f(cx + e * dx)} {f(cy + dy)}) scale({k})" d="M0 -18 L5 -5 L18 0 L5 5 '
                      f'L0 18 L-5 5 L-18 0 L-5 -5 Z" fill="{color}"{trazo}/>'
                      for dx, dy, k in ((r * 1.3, -r * .6, 1.0), (r * 1.0, r * .6, .65)))
    sw = 0 if e == 1 else 1
    luna_ = (f'<path d="M{f(cx)} {f(cy - r)} A{f(r)} {f(r)} 0 1 {sw} {f(cx)} {f(cy + r)} A{f(r * 1.3)} {f(r * 1.3)} 0 0 '
             f'{1 - sw} {f(cx)} {f(cy - r)} Z" fill="{color}"{trazo} filter="url(#sombra2)"/>')
    return gi(ident, luna_ + est)


@bloque("naturaleza", "nube, tormenta, rayo, lluvia, mal tiempo, temporal, cancelación",
        "storm cloud, thunderstorm, lightning, rain, bad weather, storm",
        lambda: nube_tormenta(540, 880, 1.2, "tormenta", "rayo"), origen="x16")
def nube_tormenta(cx: float, cy: float, s: float = 1.0, ident=None, id_rayo=None, lluvia: bool = True) -> str:
    """Nube de tormenta con dos gotas y un rayo (x16), ~260x260 a escala 1 centrada en (cx, cy).
    Ids: `ident` (toda) · `id_rayo` (el rayo) → `parpadea` o `pop`."""
    nube = mezcla(PANEL, CARCASA, 72)
    luz = mezcla(PANEL, "#ffffff", 60)
    gotas = (f'<g stroke="{TENUE}" stroke-width="9" stroke-linecap="round"><line x1="-70" y1="96" x2="-84" y2="132"/>'
             '<line x1="90" y1="96" x2="76" y2="132"/></g>') if lluvia else ""
    cuerpo = (f'<g filter="url(#sombra2)"><g fill="{nube}"><circle cx="-60" cy="10" r="58"/><circle cx="10" cy="-30" r="78"/>'
              '<circle cx="78" cy="14" r="56"/><rect x="-118" y="10" width="252" height="62" rx="31"/></g></g>'
              f'<g fill="{luz}" opacity=".55"><circle cx="-4" cy="-48" r="44"/><circle cx="-66" cy="-4" r="28"/></g>{gotas}'
              + gi(id_rayo, f'<path d="M14 60 L-26 140 L8 140 L-14 214 L58 112 L22 112 L44 60 Z" fill="{SOL}" '
                            f'stroke="{SOL}" stroke-width="4" stroke-linejoin="round"/>'))
    return gi(ident, f'<g transform="translate({f(cx)} {f(cy - 40 * s)}) scale({s:g})">{cuerpo}</g>')


@bloque("naturaleza", "la Tierra, planeta, mundo, globo terráqueo, continentes, mar",
        "Earth, planet, world, globe, continents, ocean",
        lambda: tierra(540, 900, 110), origen="n01")
def tierra(cx: float, cy: float, r: float = 80, ident=None) -> str:
    """La Tierra en plano (n01): mar azul, continentes de trazo libre, brillo y filo de tinta, centrada en (cx, cy)."""
    k = r / 80
    clip = f"bp_tierra{int(cx)}_{int(cy)}_{int(r)}"
    tierras = ("M-62,-30 C-48,-52 -20,-58 -8,-44 C2,-32 -14,-22 -6,-8 C2,6 -16,14 -22,30 C-28,46 -44,40 -48,24 "
               "C-52,8 -70,-8 -62,-30 Z M12,-62 C30,-66 52,-52 50,-36 C48,-22 30,-26 24,-12 C18,2 34,8 30,24 "
               "C26,40 8,52 2,40 C-4,28 10,16 4,2 C-2,-12 -6,-28 2,-44 C4,-52 6,-60 12,-62 Z "
               "M44,30 C56,26 66,36 58,48 C50,58 36,52 40,42 Z")
    return gi(ident, f'<g transform="translate({f(cx)} {f(cy)})" filter="url(#sombra2)">'
                     f'<defs><clipPath id="{clip}"><circle r="{f(r)}"/></clipPath></defs>'
                     f'<circle r="{f(r)}" fill="#4f8fc4"/>'
                     f'<g clip-path="url(#{clip})"><path d="{tierras}" transform="scale({k:.3f})" fill="#5ea46b"/>'
                     f'<circle cx="{f(-r * .28)}" cy="{f(-r * .3)}" r="{f(r * 1.05)}" fill="#fff" fill-opacity=".10"/></g>'
                     f'<path d="M{f(-r * .62)},{f(-r * .42)} Q{f(-r * .5)},{f(-r * .68)} {f(-r * .18)},{f(-r * .76)}" '
                     f'fill="none" stroke="#fff" stroke-opacity=".6" stroke-width="{f(7 * k)}" stroke-linecap="round"/>'
                     f'<circle r="{f(r)}" fill="none" stroke="{TINTA}" stroke-width="{f(5 * k)}"/></g>')


