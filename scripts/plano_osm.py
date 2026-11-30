"""Plano de calles REAL de cualquier sitio, para un vídeo (5-nov-2026). Lo hicimos a mano en m06 y en m23 (el autor, 2-nov: el plano
que se abre a la ciudad), y ahora sale de una orden para los eventos, conciertos y noticias de sitios. Dibuja calles, parques,
agua, vías y edificios de OpenStreetMap con nuestro estilo y calcula el camino a pie por la calle. Sin IA y sin GPU.

    scripts\\python-gpu.cmd scripts\\plano_osm.py --out <pieza>\\fuentes --ciudad Madrid --sitio "Movistar Arena" --desde metro
    scripts\\python-gpu.cmd scripts\\plano_osm.py --out <pieza>\\fuentes --sitio "Sala X@40.4242,-3.6750" --sitio "Retiro@40.4153,-3.6844" \\
        --desde "Goya" --radio 800 --tema noche [--nombre plano]

    scripts\\python-gpu.cmd scripts\\plano_osm.py --out <pieza>\\fuentes --ciudad Barcelona --nombre plano \\
        --ruta "Gòtic|Plaça de Catalunya@41.3870,2.1701;Catedral de Barcelona;Plaça Reial" --ruta "Born|…"   # free tours (m23)

--sitio    «Nombre» (lo busca en OpenStreetMap: mira en la salida que ha encontrado el sitio correcto) o «Nombre@lat,lon». Varios.
--ruta     un recorrido de varias paradas (6-nov-2026, free tours: engine/production/formats/FREE_TOURS_SKILL.md): «Nombre|Parada;Parada;…»
           (o «Nombre|#color|Paradas»), cada parada como --sitio. Entre paradas, el camino a pie más corto: orientativo. Deja `rutas`
           en el .json como fuentes/rutas.json de m23: [{id, nombre, color, paradas: [{nombre, x, y, f}], d, metros, minutos, cam}]
           (`f`: por dónde va de la ruta en esa parada, 0-1; `cam`: el encuadre de la ruta). Con rutas, el plano puede abarcar
           hasta 6 km (un centro entero).
--desde    de dónde sale el camino a pie hasta el primer sitio: «metro» (la estación más cercana), el nombre de una estación
           del plano o «Nombre@lat,lon». Sin él, no hay camino.
--radio    medio ancho del plano en metros (600 por defecto); crece solo si los sitios no caben.
--tema     papel (crema, como m23) o noche (azul oscuro).

Deja en --out:
    <nombre>.jpg    el plano, sin rótulos encima
    <nombre>.json   {ancho, alto, escala, papel, credito, sitios: [{nombre, x, y, lat, lon, encontrado, contorno}], estaciones: [{nombre, x, y,
                    metros, minutos}], ruta: {desde, hasta, d, metros, minutos}, encuadres: {todo, sitio}} en px del lienzo.
                    `contorno`: el path del edificio o recinto del sitio, si OpenStreetMap lo tiene, para resaltarlo

En la escena: bloques_propios/mapa.py (plano_fondo, ruta_plano, punto_mapa, rotulo_mapa) y `camara` con los `encuadres`. Manual:
engine/production/formats/NOTICIA_RECORTE_SKILL.md. Los metros y minutos son orientativos: se dicen con «unos».
Datos © colaboradores de OpenStreetMap (ODbL): el `credito` va pequeño en las escenas del plano y en el texto de la publicación, con openstreetmap.org/copyright. Las descargas se
guardan en brands/_shared/cache/osm/ para no pedir dos veces lo mismo a sus servidores, que son de uso limitado.
"""
from __future__ import annotations

import argparse
import hashlib
import heapq
import json
import math
import re
import sys
import time
import urllib.parse
import urllib.request
from html import escape
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = Path(__file__).resolve().parents[1]
CACHE = REPO / "brands" / "_shared" / "cache" / "osm"
UA = "content-engine/1.0 (planos para vídeos)"
OVERPASS = ("https://overpass-api.de/api/interpreter", "https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter")
NOMINATIM = "https://nominatim.openstreetmap.org/search"
CREDITO = "Plano © OpenStreetMap"
ANCHO_LIENZO = 1300            # px del lienzo: con la cámara a zoom 1, la pantalla enseña 1080 × 1920
PROPORCION = 1.6               # alto / ancho del plano: el vídeo es vertical
EDIFICIOS_HASTA_M = 1800       # más ancho no se distinguen y la consulta se atasca (504 con 2,6 km en Barcelona, 5-nov-2026)
PASO_M_MIN = 80                # a pie, metros por minuto
SALIDA_ESCALA = 2              # px de la imagen por px del lienzo: aguanta la cámara hasta un zoom de ~2,5
HUECO = (70, 395, 925, 925)    # lo libre de la pantalla, entre los subtítulos y la mascota (como m23)
ZOOM_MAX = 2.2                 # más cerca se pierde dónde estás y la imagen se ablanda
ANCHO_MAX_M, ANCHO_MAX_RUTAS_M = 4000, 6000   # más separados, un plano por sitio; con --ruta (free tours) cabe un centro entero
COLORES_RUTA = ["#e4322b", "#2f6fd6", "#1f9e6e", "#e08a12", "#8a4fd0", "#d6457f", "#0f8fa3", "#6b7a2a"]   # los de m23
# ancho de cada tipo de calle en metros del terreno
ANCHOS = {"motorway": 20, "trunk": 20, "primary": 17, "secondary": 14, "tertiary": 12, "unclassified": 8, "residential": 8,
          "living_street": 8, "pedestrian": 9, "service": 4, "footway": 3, "path": 3, "cycleway": 3, "steps": 3}
A_PIE = {"primary", "secondary", "tertiary", "unclassified", "residential", "living_street", "pedestrian", "service", "footway", "path", "steps"}
TEMAS = {
    "papel": {"papel": "#efe3cb", "casco": "#cfbf9f", "calle": "#fffef9", "peaton": "#fff8e8", "hierba": "#c9dca6", "hierba_b": "#adc588",
              "agua": "#a9d0e6", "edif": "#e5d8bd", "via": "#a99a7e", "nombre": "#85775d", "barrio": "#a8987a", "pliegues": True},
    "noche": {"papel": "#141a3a", "casco": "#0d1230", "calle": "#2c3468", "peaton": "#343d76", "hierba": "#1b3a3c", "hierba_b": "#1f4547",
              "agua": "#0e2c58", "edif": "#1a2148", "via": "#3a4379", "nombre": "#a0aadd", "barrio": "#6d78b8", "pliegues": False},
}


def _get(url: str, datos: bytes | None = None, espera: float = 60) -> bytes:
    req = urllib.request.Request(url, data=datos, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=espera) as r:
        return r.read()


def _guardado(clave: str, trae) -> dict | list:
    """Lo descargado, una sola vez: la misma consulta no vuelve a salir a internet."""
    ruta = CACHE / (hashlib.sha1(clave.encode("utf-8")).hexdigest()[:16] + ".json")
    if ruta.exists():
        return json.loads(ruta.read_text(encoding="utf-8"))
    d = trae()
    CACHE.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    return d


def buscar(nombre: str, ciudad: str | None) -> dict:
    q = f"{nombre}, {ciudad}" if ciudad else nombre

    def trae():
        time.sleep(1.1)       # Nominatim pide una petición por segundo como mucho
        url = NOMINATIM + "?" + urllib.parse.urlencode({"q": q, "format": "jsonv2", "limit": 1, "accept-language": "es"})
        return json.loads(_get(url, espera=30))
    r = _guardado("nominatim:" + q, trae)
    if not r:
        raise SystemExit(f"ERROR: OpenStreetMap no encuentra «{q}». Pásalo con coordenadas: --sitio \"{nombre}@lat,lon\"")
    return {"nombre": nombre, "lat": float(r[0]["lat"]), "lon": float(r[0]["lon"]), "encontrado": r[0].get("display_name")}


def sitio_de(txt: str, ciudad: str | None) -> dict:
    m = re.match(r"^(.*)@\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*$", txt)
    if m:
        return {"nombre": m.group(1).strip(), "lat": float(m.group(2)), "lon": float(m.group(3)), "encontrado": "coordenadas dadas"}
    return buscar(txt.strip(), ciudad)


def ruta_de(txt: str, ciudad: str | None, k: int) -> dict:
    """«Nombre|Parada@lat,lon;Parada;…» o «Nombre|#color|Paradas» → {nombre, color, paradas} (cada parada, como --sitio)."""
    partes = [p.strip() for p in txt.split("|")]
    if len(partes) not in (2, 3):
        raise SystemExit(f"ERROR: --ruta «{txt}»: va «Nombre|Parada;Parada;…» (o «Nombre|#color|Paradas»)")
    paradas = [sitio_de(p.strip(), ciudad) for p in partes[-1].split(";") if p.strip()]
    if len(paradas) < 2:
        raise SystemExit(f"ERROR: --ruta «{partes[0]}»: hacen falta dos paradas o más")
    return {"nombre": partes[0], "color": partes[1] if len(partes) == 3 else COLORES_RUTA[k % len(COLORES_RUTA)], "paradas": paradas}


def overpass(s: float, o: float, n: float, e: float, edificios: bool = True) -> list[dict]:
    """En tres consultas pequeñas: los servidores públicos son lentos (30-45 s cada una el 5-nov-2026) y una sola con todo se les
    atasca. Cada una se guarda aparte: si cae la tercera, las otras dos no se vuelven a pedir."""
    c = f"{s:.5f},{o:.5f},{n:.5f},{e:.5f}"
    consultas = (
        f'way["highway"]({c});way["railway"="rail"]({c});',
        f'way["building"]({c});' if edificios else "",
        f'way["leisure"~"^(park|garden|pitch)$"]({c});relation["leisure"~"^(park|garden)$"]({c});'
        f'way["landuse"~"^(grass|forest|recreation_ground|village_green)$"]({c});'
        f'way["natural"~"^(water|wood)$"]({c});relation["natural"="water"]({c});way["waterway"~"^(river|canal)$"]({c});'
        f'node["railway"="station"]({c});node["station"="subway"]({c});node["place"~"^(suburb|quarter|neighbourhood)$"]({c});',
    )

    def trae(q):
        def f():
            ultimo = None
            for intento, url in enumerate(OVERPASS):
                if intento:
                    time.sleep(5)
                try:
                    datos = urllib.parse.urlencode({"data": q}).encode("utf-8")
                    return json.loads(_get(url, datos, espera=150))["elements"]
                except Exception as ex:  # noqa: BLE001 — servidor ocupado (429, 504, tiempo agotado): se prueba otra vez
                    ultimo = ex
            raise SystemExit(f"ERROR: Overpass no responde ({ultimo}). Prueba otra vez en unos minutos: lo ya bajado no se repite")
        return f

    out: list[dict] = []
    for parte in filter(None, consultas):
        q = f"[out:json][timeout:120];({parte});out geom;"
        out += _guardado("overpass:" + q, trae(q))
    return out


class Lienzo:
    """De lat/lon a px del lienzo, con la misma escala en los dos ejes."""

    def __init__(self, lat0: float, lon0: float, ancho_m: float):
        self.lat0, self.lon0 = lat0, lon0
        self.m_lat, self.m_lon = 111320.0, 111320.0 * math.cos(math.radians(lat0))
        self.escala = ANCHO_LIENZO / ancho_m
        self.ancho, self.alto = ANCHO_LIENZO, round(ANCHO_LIENZO * PROPORCION)
        alto_m = ancho_m * PROPORCION
        self.s, self.n = lat0 - alto_m / 2 / self.m_lat, lat0 + alto_m / 2 / self.m_lat
        self.o, self.e = lon0 - ancho_m / 2 / self.m_lon, lon0 + ancho_m / 2 / self.m_lon

    def px(self, lat: float, lon: float) -> tuple[float, float]:
        return (lon - self.o) * self.m_lon * self.escala, (self.n - lat) * self.m_lat * self.escala


def _metros(lz: Lienzo, a, b) -> float:
    return math.hypot((a[0] - b[0]) * lz.m_lat, (a[1] - b[1]) * lz.m_lon)


def d_de(pts) -> str:
    return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts)


def _geo(v: dict) -> list[tuple[float, float]]:
    return [(p["lat"], p["lon"]) for p in v.get("geometry") or []]


def _anillos(rel: dict) -> list[list[tuple[float, float]]]:
    """Los contornos exteriores de una relación: sus tramos vienen sueltos y hay que empalmarlos para poder rellenarlos."""
    tramos = [[(p["lat"], p["lon"]) for p in m["geometry"]] for m in rel.get("members") or []
              if m.get("type") == "way" and m.get("role") in ("outer", "") and m.get("geometry")]
    out = []
    while tramos:
        anillo = tramos.pop(0)
        cambio = True
        while cambio and anillo[0] != anillo[-1]:
            cambio = False
            for t in tramos:
                if t[0] == anillo[-1]:
                    anillo += t[1:]
                elif t[-1] == anillo[-1]:
                    anillo += t[-2::-1]
                elif t[-1] == anillo[0]:
                    anillo = t[:-1] + anillo
                elif t[0] == anillo[0]:
                    anillo = t[:0:-1] + anillo
                else:
                    continue
                tramos.remove(t)
                cambio = True
                break
        out.append(anillo)
    return out


def _grafo(lz: Lienzo, vias: list[dict]):
    """Las calles por las que se anda, solo la parte unida más grande: sin patios sueltos."""
    g: dict = {}
    for v in vias:
        tags = v.get("tags") or {}
        if tags.get("highway") not in A_PIE or tags.get("tunnel") == "yes" or tags.get("access") == "private":
            continue
        geo = _geo(v)
        for a, b in zip(geo, geo[1:]):
            w = _metros(lz, a, b)
            g.setdefault(a, []).append((b, w))
            g.setdefault(b, []).append((a, w))
    vistos, mejor = set(), set()
    for inicio in g:
        if inicio in vistos:
            continue
        parte, pila = set(), [inicio]
        while pila:
            u = pila.pop()
            if u not in parte:
                parte.add(u)
                pila += [x for x, _ in g[u]]
        vistos |= parte
        if len(parte) > len(mejor):
            mejor = parte
    return g, list(mejor)


def _camino(g: dict, a, b):
    dist, prev, cola = {a: 0.0}, {}, [(0.0, a)]
    while cola:
        d, u = heapq.heappop(cola)
        if u == b:
            break
        if d > dist.get(u, 1e18):
            continue
        for v, w in g.get(u, []):
            if d + w < dist.get(v, 1e18):
                dist[v], prev[v] = d + w, u
                heapq.heappush(cola, (d + w, v))
    if b not in dist:
        return None, None
    pts = [b]
    while pts[-1] != a:
        pts.append(prev[pts[-1]])
    return pts[::-1], dist[b]


def encuadre(pts) -> dict:
    """La cámara (x, y, zoom) para que esos puntos quepan en lo libre de la pantalla, como en m23."""
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    w, h = max(max(xs) - min(xs), 40), max(max(ys) - min(ys), 40)
    z = round(min((HUECO[2] - HUECO[0]) / w, (HUECO[3] - HUECO[1]) / h, ZOOM_MAX), 3)
    sx, sy = (HUECO[0] + HUECO[2]) / 2, (HUECO[1] + HUECO[3]) / 2
    return {"x": round((min(xs) + max(xs)) / 2 - (sx - 540) / z, 1), "y": round((min(ys) + max(ys)) / 2 - (sy - 1060) / z, 1), "zoom": z}


def _nombres_calle(lz: Lienzo, vias: list[dict], color: str) -> str:
    """Una etiqueta por calle importante, en su tramo recto más largo y leyéndose de izquierda a derecha, sin pisarse."""
    tam = max(15.0, 21 * min(lz.escala, 1.5))
    tramos = []
    for v in vias:
        tags = v.get("tags") or {}
        n, tipo = tags.get("name"), tags.get("highway")
        if not n or tipo not in ("primary", "secondary", "tertiary", "residential", "pedestrian", "living_street") or tags.get("tunnel"):
            continue
        pts = [lz.px(*p) for p in _geo(v)]
        lon = sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))
        n = re.sub(r"^(Calle|Rúa|Carrer)( de la| del| de las| de los| de)? ", "C. ", n)
        if lon > .6 * tam * len(n) and len(pts) > 1 and math.dist(pts[0], pts[-1]) > .95 * lon:
            tramos.append(({"primary": 0, "secondary": 1, "tertiary": 2}.get(tipo, 3), -lon, n, pts))
    defs, textos, puestos, nombres = [], [], [], set()
    for _, _, n, pts in sorted(tramos, key=lambda x: x[:2]):
        medio = pts[len(pts) // 2]
        if n in nombres or any(math.dist(medio, p) < 11 * tam for p in puestos):
            continue
        nombres.add(n)
        puestos.append(medio)
        if pts[0][0] > pts[-1][0]:
            pts = pts[::-1]
        k = len(defs)
        defs.append(f'<path id="c{k}" d="{d_de(pts)}"/>')
        textos.append(f'<text font-size="{tam:.1f}" fill="{color}" dy="{tam * .34:.1f}"><textPath href="#c{k}" startOffset="50%" '
                      f'text-anchor="middle">{escape(n)}</textPath></text>')
    return f"<defs>{''.join(defs)}</defs>" + "".join(textos)


def _svg(lz: Lienzo, el: list[dict], T: dict) -> str:
    vias = [v for v in el if v["type"] == "way" and (v.get("tags") or {}).get("highway") in ANCHOS]
    verde, agua, edif = [], [], []

    def relleno(geo, color, borde=None):
        pts = [lz.px(*p) for p in geo]
        return f'<path d="{d_de(pts)}Z" fill="{color}"' + (f' stroke="{borde}" stroke-width="1.5"' if borde else "") + "/>"

    for v in el:
        tags = v.get("tags") or {}
        anillos = _anillos(v) if v["type"] == "relation" else [_geo(v)] if v["type"] == "way" else []
        if tags.get("building"):              # primero: un pabellón va como edificio y estadio a la vez (Movistar Arena)
            edif += [relleno(a, T["edif"]) for a in anillos if len(a) > 2]
        elif tags.get("leisure") in ("park", "garden") or tags.get("landuse") or tags.get("natural") == "wood":
            verde += [relleno(a, T["hierba"], T["hierba_b"]) for a in anillos if len(a) > 2]
        elif tags.get("natural") == "water":
            agua += [relleno(a, T["agua"]) for a in anillos if len(a) > 2]
        elif tags.get("waterway"):
            agua.append(f'<path d="{d_de([lz.px(*p) for p in _geo(v)])}" fill="none" stroke="{T["agua"]}" stroke-width="{max(8, 30 * lz.escala):.1f}" stroke-linecap="round"/>')
    orden = sorted(vias, key=lambda v: ANCHOS[v["tags"]["highway"]])
    casco, calle, ferro = [], [], []
    for v in orden:
        tipo = v["tags"]["highway"]
        d = d_de([lz.px(*p) for p in _geo(v)])
        w = max(1.4, ANCHOS[tipo] * lz.escala)
        if v["tags"].get("tunnel") == "yes":
            continue
        if ANCHOS[tipo] <= 4:
            calle.append(f'<path d="{d}" stroke="{T["peaton"]}" stroke-width="{w:.1f}" opacity=".8"/>')
            continue
        casco.append(f'<path d="{d}" stroke="{T["casco"]}" stroke-width="{w + 2.4:.1f}"/>')
        calle.append(f'<path d="{d}" stroke="{T["peaton"] if tipo == "pedestrian" else T["calle"]}" stroke-width="{w:.1f}"/>')
    for v in el:
        if v["type"] == "way" and (v.get("tags") or {}).get("railway") == "rail" and not v["tags"].get("tunnel"):
            ferro.append(f'<path d="{d_de([lz.px(*p) for p in _geo(v)])}" stroke="{T["via"]}" stroke-width="3" stroke-dasharray="14 8" fill="none"/>')
    tam_b = max(22.0, 30 * min(lz.escala, 1.4))
    barrios, cajas = [], []
    rango = {"suburb": 0, "quarter": 1, "neighbourhood": 2}
    nodos = sorted((v for v in el if v["type"] == "node" and (v.get("tags") or {}).get("place") and v["tags"].get("name")),
                   key=lambda v: rango.get(v["tags"]["place"], 3))
    for v in nodos:   # los barrios grandes primero; el que pisa a otro ya puesto no sale (6-nov-2026, b16: Ciutat Vella)
        tags = v["tags"]
        x, y = lz.px(v["lat"], v["lon"])
        caja = (x - len(tags["name"]) * tam_b * .42 - 10, y - tam_b - 8, x + len(tags["name"]) * tam_b * .42 + 10, y + 10)
        if any(caja[0] < c[2] and c[0] < caja[2] and caja[1] < c[3] and c[1] < caja[3] for c in cajas):
            continue
        if 100 < x < lz.ancho - 100 and 100 < y < lz.alto - 100:
            cajas.append(caja)
            barrios.append(f'<text x="{x:.0f}" y="{y:.0f}" font-size="{tam_b:.0f}" letter-spacing="4" fill="{T["barrio"]}" text-anchor="middle" '
                           f'font-weight="700" opacity=".85">{escape(tags["name"].upper())}</text>')
    A, H, P = lz.ancho, lz.alto, T["papel"]
    nada = P + "00"
    grad = lambda i, x2, y2, a, b: (f'<linearGradient id="{i}" x1="0" y1="0" x2="{x2}" y2="{y2}"><stop offset="0" stop-color="{a}"/>'  # noqa: E731
                                    f'<stop offset="1" stop-color="{b}"/></linearGradient>')
    pliegues = ""
    if T["pliegues"]:
        pl = lambda i, x2, y2: (f'<linearGradient id="{i}" x1="0" y1="0" x2="{x2}" y2="{y2}"><stop offset="0" stop-color="#6b5a3a" stop-opacity="0"/>'  # noqa: E731
                                '<stop offset=".5" stop-color="#6b5a3a" stop-opacity=".12"/><stop offset=".52" stop-color="#fff" stop-opacity=".32"/>'
                                '<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>')
        pliegues = (f'<defs>{pl("pl", 1, 0)}{pl("plh", 0, 1)}</defs>'
                    + "".join(f'<rect x="{x - 12:.0f}" y="0" width="24" height="{H}" fill="url(#pl)"/>' for x in (A / 3, A * 2 / 3))
                    + "".join(f'<rect x="0" y="{y - 12:.0f}" width="{A}" height="24" fill="url(#plh)"/>' for y in (H / 3, H * 2 / 3)))
    bordes = (f'<defs>{grad("ba", 0, 1, P, nada)}{grad("ab", 0, 1, nada, P)}{grad("iz", 1, 0, P, nada)}{grad("de", 1, 0, nada, P)}</defs>'
              f'<rect width="{A}" height="130" fill="url(#ba)"/><rect y="{H - 130}" width="{A}" height="130" fill="url(#ab)"/>'
              f'<rect width="100" height="{H}" fill="url(#iz)"/><rect x="{A - 100}" width="100" height="{H}" fill="url(#de)"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{A}" height="{H}" viewBox="0 0 {A} {H}" '
            f'style="display:block;font-family:Georgia,serif;font-style:italic"><rect width="{A}" height="{H}" fill="{P}"/>'
            f'{"".join(verde)}{"".join(agua)}{"".join(edif)}{"".join(ferro)}'
            f'<g fill="none" stroke-linecap="round" stroke-linejoin="round">{"".join(casco)}{"".join(calle)}</g>'
            f'{_nombres_calle(lz, vias, T["nombre"])}{"".join(barrios)}{pliegues}{bordes}</svg>')


def _contorno(lz: Lienzo, el: list[dict], sitio: dict) -> str | None:
    """El edificio o recinto más pequeño que contiene el sitio, como path. Sin él no pasa nada: el sitio lleva su punto."""
    from shapely.geometry import Point, Polygon
    punto, mejor = Point(sitio["lon"], sitio["lat"]), None
    for v in el:
        tags = v.get("tags") or {}
        if v["type"] != "way" or not (tags.get("building") or tags.get("leisure")):
            continue
        geo = _geo(v)
        if len(geo) < 4 or geo[0] != geo[-1]:
            continue
        pol = Polygon([(lon, lat) for lat, lon in geo])
        if pol.is_valid and pol.contains(punto) and (mejor is None or pol.area < mejor[0]):
            mejor = (pol.area, geo)
    return d_de([lz.px(*p) for p in mejor[1]]) + "Z" if mejor else None


def _a_jpg(html: str, lz: Lienzo, destino: Path) -> None:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        pag = b.new_page(viewport={"width": lz.ancho, "height": lz.alto}, device_scale_factor=SALIDA_ESCALA)
        pag.set_content(html)
        pag.wait_for_timeout(400)
        pag.screenshot(path=str(destino), type="jpeg", quality=86)
        b.close()


def _caja(sitios: list[dict], radio: float, desde: dict | None) -> tuple[float, float, float]:
    """(lat, lon, ancho en m) que abarca los sitios con margen."""
    puntos = sitios + ([desde] if desde else [])
    lat0, lon0 = (min(p["lat"] for p in puntos) + max(p["lat"] for p in puntos)) / 2, (min(p["lon"] for p in puntos) + max(p["lon"] for p in puntos)) / 2
    m_lon = 111320.0 * math.cos(math.radians(lat0))
    ancho = max((max(p["lon"] for p in puntos) - min(p["lon"] for p in puntos)) * m_lon * 1.5, (max(p["lat"] for p in puntos) - min(p["lat"] for p in puntos)) * 111320.0 * 1.5 / PROPORCION, 2 * radio)
    return lat0, lon0, ancho


def hacer(a: argparse.Namespace) -> dict:
    rutas = [ruta_de(r, a.ciudad, k) for k, r in enumerate(getattr(a, "ruta", None) or [])]
    sitios = [sitio_de(s, a.ciudad) for s in a.sitio or []] or ([rutas[0]["paradas"][0]] if rutas else [])
    if not sitios:
        raise SystemExit("ERROR: falta --sitio o --ruta")
    paradas = [p for r in rutas for p in r["paradas"]]
    desde = sitio_de(a.desde, a.ciudad) if a.desde and "@" in a.desde else None
    lat0, lon0, ancho_m = _caja(sitios + paradas, a.radio, desde)
    if ancho_m > (ANCHO_MAX_RUTAS_M if rutas else ANCHO_MAX_M):
        raise SystemExit(f"ERROR: los sitios están muy separados ({ancho_m:.0f} m de ancho): para eso, un plano por sitio. ¿Ha encontrado bien cada uno? "
                         + "; ".join(f"{s['nombre']} = {s['encontrado']}" for s in sitios + paradas))
    lz = Lienzo(lat0, lon0, ancho_m)
    el = overpass(lz.s, lz.o, lz.n, lz.e, edificios=ancho_m <= EDIFICIOS_HASTA_M)
    vias = [v for v in el if v["type"] == "way" and (v.get("tags") or {}).get("highway")]
    g, nodos = _grafo(lz, vias)
    if not nodos:
        raise SystemExit("ERROR: no hay calles en esa zona: ¿son buenas las coordenadas?")
    cerca = lambda p: min(nodos, key=lambda n: _metros(lz, n, p))  # noqa: E731

    primero = (sitios[0]["lat"], sitios[0]["lon"])
    fin = cerca(primero)
    estaciones, vistos = [], set()
    for v in el:
        tags = v.get("tags") or {}
        if v["type"] != "node" or not tags.get("name") or not (tags.get("railway") == "station" or tags.get("station") == "subway") or tags["name"] in vistos:
            continue
        vistos.add(tags["name"])
        _, m = _camino(g, cerca((v["lat"], v["lon"])), fin)
        if m is None:
            continue
        x, y = lz.px(v["lat"], v["lon"])
        estaciones.append({"nombre": tags["name"], "lat": v["lat"], "lon": v["lon"], "x": round(x, 1), "y": round(y, 1), "metros": round(m),
                           "minutos": max(1, round(m / PASO_M_MIN)), "tipo": tags.get("station") or "tren"})
    estaciones.sort(key=lambda s: s["metros"])

    if a.desde and not desde:
        if a.desde.lower() == "metro":
            if not estaciones:
                raise SystemExit("ERROR: no hay estaciones en el plano: amplía --radio o da --desde \"Nombre@lat,lon\"")
            desde = estaciones[0]
        else:
            desde = next((s for s in estaciones if a.desde.lower() in s["nombre"].lower()), None) or sitio_de(a.desde, a.ciudad)
    ruta = None
    if desde:
        pts, m = _camino(g, cerca((desde["lat"], desde["lon"])), fin)
        if pts is None:
            raise SystemExit(f"ERROR: no encuentro camino a pie de {desde['nombre']} a {sitios[0]['nombre']}")
        xy = [lz.px(*p) for p in pts]
        ruta = {"desde": desde["nombre"], "hasta": sitios[0]["nombre"], "d": d_de(xy), "metros": round(m), "minutos": max(1, round(m / PASO_M_MIN))}
    # --ruta (free tours, como m23): de parada en parada, el camino a pie más corto por la calle (orientativo: así se dice)
    salida_rutas = []
    for k, r in enumerate(rutas):
        xy, m, llega = [], 0.0, [0.0]
        for p, q in zip(r["paradas"], r["paradas"][1:]):
            pts, mm = _camino(g, cerca((p["lat"], p["lon"])), cerca((q["lat"], q["lon"])))
            if pts is None:
                raise SystemExit(f"ERROR: ruta {r['nombre']}: no encuentro camino a pie de {p['nombre']} a {q['nombre']}")
            xy += [lz.px(*x) for x in pts][1 if xy else 0:]
            m += mm
            llega.append(m)
        # `f`: por dónde va de la ruta al llegar a la parada (0-1) y `cam`: su encuadre, como fuentes/rutas.json de m23
        ps = [{**p, "x": round(lz.px(p["lat"], p["lon"])[0], 1), "y": round(lz.px(p["lat"], p["lon"])[1], 1),
               "f": round(llega[i] / max(m, 1.0), 3)} for i, p in enumerate(r["paradas"])]
        salida_rutas.append({"id": f"ruta{k + 1}", "nombre": r["nombre"], "color": r["color"], "paradas": ps, "d": d_de(xy),
                             "metros": round(m), "minutos": max(1, round(m / PASO_M_MIN)), "cam": encuadre(xy)})

    T = TEMAS[a.tema]
    html = "<!doctype html><html><body style='margin:0'>" + _svg(lz, el, T) + "</body></html>"
    a.out.mkdir(parents=True, exist_ok=True)
    jpg = a.out / f"{a.nombre}.jpg"
    _a_jpg(html, lz, jpg)
    salida_sitios = []
    for s in sitios:
        x, y = lz.px(s["lat"], s["lon"])
        salida_sitios.append({**s, "x": round(x, 1), "y": round(y, 1), "contorno": _contorno(lz, el, s)})
    puntos = ([(s["x"], s["y"]) for s in salida_sitios] + ([lz.px(desde["lat"], desde["lon"])] if desde else [])
              + [(p["x"], p["y"]) for r in salida_rutas for p in r["paradas"]])
    d = {"ancho": lz.ancho, "alto": lz.alto, "escala": round(lz.escala, 3), "papel": T["papel"], "tema": a.tema, "credito": CREDITO, "sitios": salida_sitios,
         "estaciones": estaciones[:6], "ruta": ruta, "encuadres": {"todo": encuadre(puntos), "sitio": encuadre([(salida_sitios[0]["x"] - 130, salida_sitios[0]["y"] - 130), (salida_sitios[0]["x"] + 130, salida_sitios[0]["y"] + 130)])}}
    if salida_rutas:
        d["rutas"] = salida_rutas
    (a.out / f"{a.nombre}.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"plano {lz.ancho}×{lz.alto} ({ancho_m:.0f} m de ancho), {jpg.stat().st_size // 1024} KB → {jpg}")
    for s in salida_sitios:
        print(f"  sitio {s['nombre']}: {s['encontrado']}")
    for s in estaciones[:4]:
        print(f"  estación {s['nombre']}: unos {s['metros']} m a pie, unos {s['minutos']} min")
    if ruta:
        print(f"  camino {ruta['desde']} → {ruta['hasta']}: unos {ruta['metros']} m, unos {ruta['minutos']} min")
    for r in salida_rutas:
        print(f"  ruta {r['nombre']}: {len(r['paradas'])} paradas, unos {r['metros']} m, unos {r['minutos']} min · "
              + "; ".join(f"{p['nombre']} = {p['encontrado']}" for p in r["paradas"] if p.get("encontrado")))
    return d


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--sitio", action="append")
    ap.add_argument("--ruta", action="append", help="«Nombre|Parada@lat,lon;Parada;…» (o «Nombre|#color|Paradas»): una por tour")
    ap.add_argument("--ciudad")
    ap.add_argument("--desde")
    ap.add_argument("--radio", type=float, default=600)
    ap.add_argument("--tema", choices=sorted(TEMAS), default="papel")
    ap.add_argument("--nombre", default="plano")
    hacer(ap.parse_args())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
