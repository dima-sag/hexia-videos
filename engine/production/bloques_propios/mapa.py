"""Mapa y rutas (m08, m06): proyección de lon/lat al lienzo, punto de destino, ruta curva que sale del centro,
rótulo con contorno del papel (sin cajas), sierra y río de decorado.

Para un mapa ilustrado: P = proyector(lon0, lat0, k, (x, y)) y cada sitio en P(lon, lat); los iconos, de
edificios.py (a s≈0,7); las rutas con ruta_mapa(Madrid → destino) y su nombre con rotulo_mapa()."""
from __future__ import annotations

import math

from ._comun import PANEL, PAPEL, ROJO, TINTA, bloque, esc, f, g, gi, mezcla, t

HALO = f"paint-order:stroke;stroke:{PAPEL};stroke-width:7px;stroke-linejoin:round"   # contorno del papel (no es caja)
RIO, RIO_TXT = "#a9d0e6", "#7fb0cc"


def proyector(lon0: float = -3.7038, lat0: float = 40.4168, k: float = 415, centro=(620, 944)):
    """Función P(lon, lat) → (x, y) en px del lienzo, con escala uniforme (lon × cos lat0) y `k` px por grado de
    latitud, y (lon0, lat0) en `centro` (m08: Madrid en (620, 944), 1° = 415 px ≈ 3,7 px/km)."""
    c = math.cos(math.radians(lat0))

    def P(lon: float, lat: float) -> tuple[float, float]:
        return centro[0] + (lon - lon0) * c * k, centro[1] - (lat - lat0) * k
    return P


@bloque("mapa", "punto en el mapa, destino, ciudad, marcador, ubicación, chincheta, capital",
        "map point, map marker, destination, city dot, location, pin, capital",
        lambda: (punto_mapa(640, 900, ROJO, nombre="MADRID", grande=True) + punto_mapa(470, 790, ROJO, nombre="Segovia")
                 + punto_mapa(760, 1010, "#2f8f57")), origen="m08, m06")
def punto_mapa(x: float, y: float, color=ROJO, r: float = 9, nombre: str | None = None, grande: bool = False,
               ident=None) -> str:
    """Punto de mapa (m08): círculo del color con aro de papel. `grande`: el del centro (Madrid), r 19 con un punto de
    papel dentro y su nombre en MAYÚSCULAS abajo a la izquierda. Ids: `ident` → `pop`, `late`."""
    if grande:
        r = max(r, 19)
        cuerpo = (f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(r)}" fill="{color}" stroke="{PAPEL}" stroke-width="6"/>'
                  f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(r * .32)}" fill="{PAPEL}"/>')
        if nombre:
            cuerpo += t(x - 24, y + 38, 32, esc(nombre), TINTA, 900, -.5, "end", extra=HALO)
    else:
        cuerpo = f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(r)}" fill="{color}" stroke="{PAPEL}" stroke-width="4"/>'
        if nombre:
            cuerpo += t(x + r + 10, y + 10, 28, esc(nombre), TINTA, 800, -.5, extra=HALO)
    return gi(ident, cuerpo)


def ruta_d(x0, y0, x1, y1, curva=.16, salida=20):
    """El path de ruta_mapa (por si se quiere usar con `ruta` del motor: un coche que la recorre)."""
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1
    cx, cy = x0 + dx / 2 - dy * curva, y0 + dy / 2 + dx * curva
    return f"M{f(x0 + dx / L * salida)},{f(y0 + dy / L * salida)} Q{f(cx)},{f(cy)} {f(x1)},{f(y1)}"


@bloque("mapa", "ruta, trayecto, camino, viaje, carretera en el mapa, escapada, desde Madrid, itinerario",
        "route, path, trip, journey, map route, itinerary, travel line",
        lambda: punto_mapa(420, 1100) + ruta_mapa(420, 1100, 700, 760, ROJO, id_flujo="flujo1") + punto_mapa(700, 760),
        origen="m08")
def ruta_mapa(x0: float, y0: float, x1: float, y1: float, color=ROJO, curva: float = .16, salida: float = 20,
              grosor: float = 6.5, ident=None, id_flujo=None) -> str:
    """Ruta curva de (x0, y0) a (x1, y1) (m08): trazo del color sobre un halo de papel, curvada hacia la izquierda del
    sentido de la marcha (`curva`: fracción del largo; negativa, a la derecha) y saliendo a `salida` px del origen
    (del borde del punto). Ids: `ident` → `dibuja` (se traza); `id_flujo` añade un trazo punteado claro encima →
    `flujo` (corre hacia el destino)."""
    d = ruta_d(x0, y0, x1, y1, curva, salida)
    cuerpo = (f'<path d="{d}" fill="none" stroke="{PAPEL}" stroke-width="{f(grosor * 2)}" stroke-linecap="round" opacity=".9"/>'
              f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{f(grosor)}" stroke-linecap="round"/>')
    out = g(ident, cuerpo)
    if id_flujo:
        out += (f'<path id="{id_flujo}" d="{d}" fill="none" stroke="{PAPEL}" stroke-width="3" stroke-linecap="round" '
                'stroke-dasharray="3 26" opacity=".85"/>')
    return out


@bloque("mapa", "rótulo del mapa, nombre de lugar, etiqueta, tiempo de viaje, a 1 hora, distancia",
        "map label, place name, travel time, distance label, caption",
        lambda: rotulo_mapa(400, 880, "Segovia", "≈ 1 h 15") + rotulo_mapa(700, 960, "Toledo", "≈ 1 h", ancla="middle"),
        origen="m08")
def rotulo_mapa(x: float, y: float, nombre: str, sub: str | None = None, color_sub=ROJO, ancla: str = "start",
                tam: int = 29, tam_sub: int = 27, ident=None) -> str:
    """Rótulo de mapa (m08): el nombre en tinta y debajo `sub` (el tiempo, la distancia) en color, con contorno del
    color del papel en vez de caja (se lee sobre rutas y montes). (x, y) = base de la primera línea."""
    return gi(ident, t(x, y, tam, esc(nombre), TINTA, 800, -.5, ancla, extra=HALO)
              + (t(x, y + tam_sub + 4, tam_sub, esc(sub), color_sub, 800, -.5, ancla, extra=HALO) if sub else ""))


def _suave(xy):
    d = f"M{f(xy[0][0])},{f(xy[0][1])}"
    for a, b in zip(xy, xy[1:]):
        d += f" Q{f(a[0])},{f(a[1])} {f((a[0] + b[0]) / 2)},{f((a[1] + b[1]) / 2)}"
    return d + f" L{f(xy[-1][0])},{f(xy[-1][1])}"


@bloque("mapa", "sierra, montañas, cordillera, montes, Guadarrama, picos nevados, decorado de mapa",
        "mountain range, mountains, sierra, peaks, snowy peaks, map decoration",
        lambda: sierra([(250, 1000), (400, 960), (540, 900), (660, 840), (780, 760), (880, 700)], "SIERRA DE GUADARRAMA"),
        celda=(2, 1), origen="m08")
def sierra(puntos, rotulo: str | None = None, por_tramo: int = 2, ident=None) -> str:
    """Sierra de decorado para un mapa (m08): montes triangulares con la cima nevada a lo largo de la línea `puntos`
    [(x, y)…] y, si se da, su nombre en pequeño y espaciado a lo largo del primer tramo."""
    monte, nieve = mezcla(PANEL, TINTA, 90), PAPEL
    out = []
    for i, (a, b) in enumerate(zip(puntos, puntos[1:])):
        for j in range(por_tramo):
            u = (j + .5) / por_tramo
            x, y = a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u
            h = 17 + 6 * ((i * 2 + j) % 3)
            out.append(f'<path d="M{f(x - h * .9)},{f(y + 8)} L{f(x)},{f(y - h)} L{f(x + h * .9)},{f(y + 8)} Z" fill="{monte}"/>'
                       f'<path d="M{f(x - h * .28)},{f(y - h * .68)} L{f(x)},{f(y - h)} L{f(x + h * .28)},{f(y - h * .68)} Z" fill="{nieve}"/>')
    if rotulo:
        a, b = puntos[0], puntos[1]
        ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        out.append(f'<text x="{f(a[0])}" y="{f(a[1] + 38)}" font-size="17" fill="{mezcla(PANEL, TINTA, 55)}" letter-spacing="4" '
                   f'transform="rotate({ang:.1f} {f(a[0])} {f(a[1] + 38)})" style="font-weight:700">{esc(rotulo)}</text>')
    return gi(ident, "".join(out))


@bloque("mapa", "río, cauce, agua, Tajo, decorado de mapa, corriente",
        "river, waterway, stream, water, map decoration",
        lambda: rio([(260, 820), (400, 860), (520, 870), (640, 920), (760, 950), (860, 930)], "Tajo"), celda=(2, 1),
        origen="m08")
def rio(puntos, nombre: str | None = None, grosor: float = 7, ident=None) -> str:
    """Río de decorado para un mapa (m08): curva suave por `puntos` [(x, y)…] en azul agua y su nombre en cursiva
    debajo del punto del medio. Ids: `ident` → `dibuja`."""
    out = g(ident, f'<path d="{_suave(puntos)}" fill="none" stroke="{RIO}" stroke-width="{grosor:g}" stroke-linecap="round"/>')
    if nombre:
        x, y = puntos[len(puntos) // 2]
        out += (f'<text x="{f(x)}" y="{f(y + 34)}" font-size="19" fill="{RIO_TXT}" style="font-weight:700;font-style:italic">'
                f'{esc(nombre)}</text>')
    return out


def plano_fondo(D: dict, href: str = "../../fuentes/plano.jpg") -> str:
    """El plano de calles real de scripts/plano_osm.py (5-nov-2026), con el papel de su color alrededor para que la cámara no
    se salga. `D`: su JSON. `href`: desde las escenas ya renderizadas, como en m23."""
    return (f'<rect x="-1400" y="-1400" width="{D["ancho"] + 2800}" height="{D["alto"] + 2800}" fill="{D["papel"]}"/>'
            f'<image href="{href}" x="0" y="0" width="{D["ancho"]}" height="{D["alto"]}"/>')


def resalta_plano(d: str, color=ROJO, ident=None) -> str:
    """El edificio o recinto del sitio (`D["sitios"][0]["contorno"]`), relleno y con borde. Ids: `ident` → `pop`, `late`."""
    return gi(ident, f'<path d="{d}" fill="{color}" fill-opacity=".55" stroke="{color}" stroke-width="5" stroke-linejoin="round"/>')


def ruta_plano(d: str, color=ROJO, grosor: float = 10, halo: str = PAPEL, ident=None) -> str:
    """El camino a pie de plano_osm.py (`D["ruta"]["d"]`) por sus calles, sobre un halo. Ids: `ident` → `dibuja`."""
    return g(ident, f'<g fill="none" stroke-linecap="round" stroke-linejoin="round"><path d="{d}" stroke="{halo}" stroke-width="{f(grosor * 1.9)}" opacity=".95"/>'
                    f'<path d="{d}" stroke="{color}" stroke-width="{f(grosor)}"/></g>')
