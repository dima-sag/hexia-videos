"""Biblioteca local de ilustraciones abiertas (docs/ARTE.md): catálogo, recolor a la paleta de la marca y SVG inline.

Los SVG viven en brands/_shared/arte/ (FUERA de git; los baja y los indexa scripts/arte.py). Aquí está lo que usa
una pieza: `bloques.arte(...)` llama a `inline(...)`, que devuelve el dibujo listo para pegar en la escena:

    <g id="ident"><svg x y width height viewBox overflow="visible" style="color:…">…</svg></g>

- el <g> exterior lleva el id para animar (sin transform, como pide el motor); la posición y la escala van en el
  <svg> anidado (x/y/width/height), así que `pop`, `late`, `aparece`… funcionan igual que con los bloques propios;
- los ids internos (degradados, máscaras) llevan un prefijo único: dos copias en la misma página no chocan;
- viewBox ajustado a lo dibujado (la `caja` medida al rasterizar; sin ella, el viewBox original);
- recolor: `tono` (cada color al tono de la marca más cercano, conservando luces y sombras), `cercano` (cada color
  al color plano más cercano de la paleta), `mono` (todo de un color, con la luz pasada a opacidad), o nada.
  Los iconos de línea (tabler, ph, lucide) ya son de un color (`currentColor`): se pintan con `color`.

Registro de uso: `bloques.guardar()` apunta los artes de la pieza en brands/<marca>/piezas/<pieza>/arte_usado.json y el
buscador (scripts/arte.py buscar --marca …) baja los que la marca ya usó.

Set `propio` (26-oct-2026, lo único que acepta `bloques.arte` desde que se apagaron los descargados): los bloques de
engine/production/bloques_propios/. En el índice llevan una vista previa (svg/propio/, la hace `scripts/arte.py propio`)
para buscarlos con SigLIP; `inline("propio:<nombre>", …)` no lee ese archivo: pinta el bloque vivo (su ejemplo del
catálogo) con los colores del estilo de la escena.
"""
from __future__ import annotations

import hashlib
import itertools
import json
import math
import re
import time
import xml.etree.ElementTree as ET
from functools import lru_cache
from pathlib import Path

from engine.core.paths import repo_root

RAIZ = repo_root() / "brands" / "_shared" / "arte"
DIR_SVG = RAIZ / "svg"
INDICE = RAIZ / "indice.jsonl"
USO = "arte_usado.json"   # en la carpeta de cada pieza

# set → metadatos fijos. `color`: multicolor (se recolorea) o mono (currentColor: se pinta con `color`)
SETS = {
    "fluent": {"nombre": "Fluent Emoji Flat (Microsoft)", "licencia": "MIT", "tipo": "emoji", "color": "multicolor",
               "url": "https://github.com/microsoft/fluentui-emoji"},
    "noto": {"nombre": "Noto Emoji (Google)", "licencia": "Apache-2.0", "tipo": "emoji", "color": "multicolor",
             "url": "https://github.com/googlefonts/noto-emoji"},
    # contorno: el trazo negro del icono pasa a FUERTE (blanco) sobre fondo oscuro, como las líneas de los bloques
    "iconpark": {"nombre": "IconPark multicolor (ByteDance)", "licencia": "Apache-2.0", "tipo": "icono",
                 "color": "multicolor", "contorno": True, "url": "https://github.com/bytedance/IconPark"},
    "tabler": {"nombre": "Tabler Icons", "licencia": "MIT", "tipo": "icono", "color": "mono",
               "url": "https://github.com/tabler/tabler-icons"},
    "ph": {"nombre": "Phosphor", "licencia": "MIT", "tipo": "icono", "color": "mono",
           "url": "https://github.com/phosphor-icons/core"},
    "lucide": {"nombre": "Lucide", "licencia": "ISC", "tipo": "icono", "color": "mono",
               "url": "https://github.com/lucide-icons/lucide"},
    "peeps": {"nombre": "Open Peeps (Pablo Stanley)", "licencia": "CC0-1.0", "tipo": "persona", "color": "multicolor",
              "url": "https://www.openpeeps.com/"},
    "doodles": {"nombre": "Open Doodles (Pablo Stanley)", "licencia": "CC0-1.0", "tipo": "ilustracion",
                "color": "multicolor", "url": "https://www.opendoodles.com/"},
    "humaaans": {"nombre": "Humaaans (Pablo Stanley)", "licencia": "CC0-1.0", "tipo": "ilustracion",
                 "color": "multicolor", "url": "https://www.humaaans.com/"},
    # la biblioteca PROPIA (engine/production/bloques_propios/): nuestros dibujos, con los colores del estilo (no se
    # recolorean). En el índice van con una vista previa rasterizable; arte("propio:…") pega el bloque vivo.
    "propio": {"nombre": "Biblioteca propia (bloques_propios)", "licencia": "propia", "tipo": "bloque",
               "color": "estilo", "url": ""},
}
PROPIO = "propio:"

# marca → estilo de `explica` (formats/explica.py, ESTILOS) cuya paleta se usa: en un archivo de datos, no aquí
MARCAS = repo_root() / "brands" / "_shared" / "arte_marcas.yaml"

_n = itertools.count()


def marcas() -> dict[str, str]:
    """{marca: estilo} de brands/_shared/arte_marcas.yaml (vacío si no está)."""
    try:
        import yaml
        return dict(yaml.safe_load(MARCAS.read_text(encoding="utf-8")) or {})
    except (OSError, ValueError):
        return {}


def estilo_de(nombre: str) -> str:
    """El estilo de explica de una marca (o el propio nombre si ya es un estilo)."""
    return marcas().get(str(nombre), str(nombre))


# ---------------------------------------------------------------- índice
@lru_cache(maxsize=1)
def _indice_cache(mtime: float) -> dict[str, dict]:
    out = {}
    with INDICE.open(encoding="utf-8") as f:
        for linea in f:
            if linea.strip():
                e = json.loads(linea)
                out[e["id"]] = e
    return out


def indice() -> dict[str, dict]:
    """{id: entrada} del catálogo (brands/_shared/arte/indice.jsonl)."""
    if not INDICE.exists():
        raise FileNotFoundError(f"no está el catálogo de arte ({INDICE}): scripts\\python-gpu.cmd scripts\\arte.py todo")
    return _indice_cache(INDICE.stat().st_mtime)


def entrada_propia(ident: str) -> dict:
    """La entrada de índice de un bloque propio, sacada del registro (por si el índice no está o no lo tiene)."""
    from engine.production import bloques_propios as bp
    nombre = ident[len(PROPIO):]
    if nombre not in bp.FICHAS:
        raise KeyError(f"arte '{ident}': no hay bloque propio '{nombre}' (scripts/arte.py buscar … --set propio)")
    fi = bp.FICHAS[nombre]
    return {"id": ident, "set": "propio", "nombre": nombre, "licencia": "propia", "tipo": "bloque", "color": "estilo",
            "categoria": bp.TEMAS.get(fi.tema, fi.tema), "etiquetas": [e.lower() for e in fi.en],
            "etiquetas_es": [e.lower() for e in fi.es], "funcion": f"bloques.{nombre}", "resumen": fi.resumen,
            "origen": fi.origen, "archivo": f"svg/propio/{nombre}.svg"}


def entrada(ident: str) -> dict:
    if ident.startswith(PROPIO) and (not INDICE.exists() or ident not in indice()):
        return entrada_propia(ident)
    idx = indice()
    if ident not in idx:
        sugerencias = [k for k in idx if ident.split(":")[-1] in k][:8]
        raise KeyError(f"arte '{ident}' no está en el catálogo" + (f"; ¿quizá {', '.join(sugerencias)}?" if sugerencias else ""))
    return idx[ident]


def svg_crudo(ident: str) -> str:
    """El SVG normalizado tal cual está en disco."""
    return (RAIZ / entrada(ident)["archivo"]).read_text(encoding="utf-8")


# ---------------------------------------------------------------- color (OKLab / OKLCH)
_NOMBRES = {"white": "#ffffff", "black": "#000000", "red": "#ff0000", "green": "#008000", "blue": "#0000ff",
            "yellow": "#ffff00", "orange": "#ffa500", "gray": "#808080", "grey": "#808080", "silver": "#c0c0c0",
            "brown": "#a52a2a", "pink": "#ffc0cb", "purple": "#800080", "gold": "#ffd700", "navy": "#000080",
            "lime": "#00ff00", "cyan": "#00ffff", "magenta": "#ff00ff", "maroon": "#800000", "olive": "#808000",
            "teal": "#008080", "aqua": "#00ffff", "fuchsia": "#ff00ff", "darkgray": "#a9a9a9", "lightgray": "#d3d3d3",
            "darkgrey": "#a9a9a9", "lightgrey": "#d3d3d3", "beige": "#f5f5dc", "tan": "#d2b48c", "khaki": "#f0e68c"}
_RE_COLOR = re.compile(r"#[0-9a-fA-F]{3,8}\b|rgba?\([^)]*\)|\b(?:" + "|".join(_NOMBRES) + r")\b", re.I)


def a_hex(c: str) -> str | None:
    """'#abc', '#aabbcc', '#aabbccdd', 'rgb(…)', 'white' → '#rrggbb' (sin alfa); None si no es un color."""
    c = c.strip().lower()
    if c in _NOMBRES:
        return _NOMBRES[c]
    if c.startswith("#"):
        h = c[1:]
        if len(h) in (3, 4):
            h = "".join(x * 2 for x in h[:3])
        elif len(h) in (6, 8):
            h = h[:6]
        else:
            return None
        return "#" + h if re.fullmatch(r"[0-9a-f]{6}", h) else None
    m = re.match(r"rgba?\(\s*([\d.]+%?)[\s,]+([\d.]+%?)[\s,]+([\d.]+%?)", c)
    if m:
        v = [float(x[:-1]) * 2.55 if x.endswith("%") else float(x) for x in m.groups()]
        return "#" + "".join(f"{max(0, min(255, round(x))):02x}" for x in v)
    return None


def _lin(u: float) -> float:
    return u / 12.92 if u <= 0.04045 else ((u + 0.055) / 1.055) ** 2.4


def _gam(u: float) -> float:
    return 12.92 * u if u <= 0.0031308 else 1.055 * u ** (1 / 2.4) - 0.055


def oklab(hexa: str) -> tuple[float, float, float]:
    r, g, b = (_lin(int(hexa[i:i + 2], 16) / 255) for i in (1, 3, 5))
    l = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
    m = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    s = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    return (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
            1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
            0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s)


def _rgb_lin(L: float, a: float, b: float) -> tuple[float, float, float]:
    l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    return (4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
            -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
            -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s)


def oklch(hexa: str) -> tuple[float, float, float]:
    L, a, b = oklab(hexa)
    return L, math.hypot(a, b), math.degrees(math.atan2(b, a)) % 360


def desde_oklch(L: float, C: float, h: float) -> str:
    """OKLCH → '#rrggbb', bajando el croma hasta que quepa en sRGB."""
    L = max(0.0, min(1.0, L))
    ca, sa = math.cos(math.radians(h)), math.sin(math.radians(h))
    lo, hi = 0.0, max(0.0, C)
    rgb = _rgb_lin(L, hi * ca, hi * sa)
    if not all(-1e-4 <= x <= 1 + 1e-4 for x in rgb):
        for _ in range(18):
            mid = (lo + hi) / 2
            if all(-1e-4 <= x <= 1 + 1e-4 for x in _rgb_lin(L, mid * ca, mid * sa)):
                lo = mid
            else:
                hi = mid
        rgb = _rgb_lin(L, lo * ca, lo * sa)
    return "#" + "".join(f"{max(0, min(255, round(_gam(max(0.0, min(1.0, x))) * 255))):02x}" for x in rgb)


def mezcla(c1: str, c2: str, k: float) -> str:
    """Mezcla en OKLab: k=0 → c1, k=1 → c2."""
    a, b = oklab(c1), oklab(c2)
    L, A, B = (x + (y - x) * k for x, y in zip(a, b))
    return desde_oklch(L, math.hypot(A, B), math.degrees(math.atan2(B, A)) % 360)


def _dh(h1: float, h2: float) -> float:
    d = abs(h1 - h2) % 360
    return min(d, 360 - d)


# ---------------------------------------------------------------- paletas
def paleta(p) -> dict[str, str]:
    """Paleta con roles (fondo, fuerte, acento, rojo, ok, tenue, papel, tinta, linea, panel) de una marca
    (brands/_shared/arte_marcas.yaml), un estilo de explica (legal, papel, madrid, madrid_crema, noche, pizarra, pop),
    una lista de colores (el más oscuro hace de tinta, el más claro de papel, el resto de acentos) o un dict con esos
    roles."""
    if isinstance(p, dict):
        return {k: a_hex(v) or v for k, v in p.items()}
    if isinstance(p, (list, tuple)):
        cols = sorted((a_hex(c) for c in p), key=lambda c: oklab(c)[0])
        pal = {"tinta": cols[0], "papel": cols[-1], "fuerte": cols[0], "fondo": cols[-1]}
        resto = cols[1:-1] or cols
        for rol, c in zip(("acento", "rojo", "ok", "tenue"), itertools.cycle(resto)):
            pal[rol] = c
        return pal
    from engine.production.formats.explica import ESTILOS
    nombre = estilo_de(p)
    if nombre not in ESTILOS:
        raise KeyError(f"paleta '{p}': ni marca ({', '.join(marcas())}) ni estilo ({', '.join(ESTILOS)})")
    e = ESTILOS[nombre]
    v = e.get("vars") or {}
    stops = [a_hex(c) for c in re.findall(r"#[0-9a-fA-F]{6}", e["fondo"])]
    fondo = stops[0] if stops else "#808080"
    oscuro = oklab(fondo)[0] < 0.5
    return {"fondo": fondo, "fuerte": a_hex(e["fuerte"]), "texto": a_hex(e["texto"]), "acento": a_hex(e["acento"]),
            "rojo": a_hex(v.get("rojo", "#ff5d5d")), "ok": a_hex(v.get("ok", "#2e9e6b")),
            "tenue": a_hex(v.get("tenue", mezcla(a_hex(e["texto"]), fondo, 0.45))),
            "papel": a_hex(v.get("papel", "#f7f5f0")), "tinta": a_hex(v.get("tinta-papel", "#1b1b22")),
            "linea": a_hex(v.get("linea", "#bdbdc8")), "panel": a_hex(v.get("panel", "#e6e9f0")),
            "_oscuro": "1" if oscuro else ""}


SEPARA = 0.16   # luz mínima entre el extremo oscuro de la rampa y un fondo oscuro (las líneas negras no se pierden)


def _extremos(pal: dict) -> tuple[str, str]:
    """(oscuro, claro) de la rampa de grises: tinta → papel. Sobre fondo oscuro (legal, madrid, noche) la tinta se
    oscurece hasta quedar SEPARA por debajo del fondo: las líneas negras de Open Peeps/Doodles siguen viéndose."""
    tinta, papel = pal["tinta"], pal["papel"]
    Lf = oklab(pal["fondo"])[0]
    Lt, Ct, ht = oklch(tinta)
    if Lf < 0.6 and Lt > Lf - SEPARA:
        tinta = desde_oklch(max(0.08, Lf - SEPARA), Ct, ht)
    return tinta, papel


def _mapa_tono(colores: set[str], pal: dict) -> dict[str, str]:
    """Cada color cromático al tono de la marca más cercano (acento, rojo, ok y, si tienen color, tinta y fondo),
    conservando la mitad de su luz (las sombras y brillos del dibujo siguen ahí); los grises a la rampa tinta → papel.
    Si el tono más cercano está a más de 70°, el color pasa a gris de la marca (mejor neutro que un tono que no
    pega). Nada queda a menos de 0,12 de luz del fondo (se perdería sobre él)."""
    objetivos = [oklch(pal[k]) for k in ("acento", "rojo", "ok") if pal.get(k)]
    objetivos += [oklch(pal[k]) for k in ("tinta", "fondo") if pal.get(k) and oklch(pal[k])[1] > 0.04]
    # los neutros de la marca con algo de color (beis del papel, gris azulado de tenue) recogen pieles y amarillos
    # cuando la marca no tiene un acento cálido cerca (madrid: si no, las caras salían rojas)
    objetivos += [oklch(pal[k]) for k in ("panel", "linea", "papel", "tenue") if pal.get(k) and oklch(pal[k])[1] > 0.015]
    tinta, papel = _extremos(pal)
    Lf = oklab(pal["fondo"])[0]
    out = {}
    for c in colores:
        L, C, h = oklch(c)
        mejor = (min(objetivos, key=lambda o: _dh(h, o[2]) + 60 * abs(C - o[1]))
                 if C >= 0.035 and objetivos else None)
        if mejor is None or _dh(h, mejor[2]) > 70:
            n = mezcla(tinta, papel, L)
            if C >= 0.035:   # tonos lejanos: grises de la marca, algo más oscuros para que no se laven
                n = mezcla(tinta, papel, L * 0.92)
            Ln, Cn, hn = oklch(n)
        else:
            Lt, Ct, ht = mejor
            Ln = 0.5 * L + 0.5 * Lt
            Cn = Ct * max(0.55, min(1.15, C / 0.12))
            hn = ht
        if abs(Ln - Lf) < 0.12:
            Ln = Lf + (0.12 if L >= Lf else -0.12)
        out[c] = desde_oklch(Ln, Cn, hn)
    return out


def _mapa_cercano(colores: set[str], pal: dict) -> dict[str, str]:
    """Cada color al más cercano (distancia en OKLab) de la paleta plana: los colores de la marca y sus mezclas con
    papel y tinta."""
    tinta, papel = _extremos(pal)
    base = [pal[k] for k in ("acento", "rojo", "ok", "fuerte", "tenue", "linea", "panel") if pal.get(k)] + [papel, tinta]
    for k in ("acento", "rojo", "ok"):
        if pal.get(k):
            base += [mezcla(pal[k], papel, 0.45), mezcla(pal[k], tinta, 0.35)]
    cand = [(c, oklab(c)) for c in dict.fromkeys(base)]
    out = {}
    for c in colores:
        L, a, b = oklab(c)
        out[c] = min(cand, key=lambda x: (x[1][0] - L) ** 2 + 1.6 * ((x[1][1] - a) ** 2 + (x[1][2] - b) ** 2))[0]
    return out


# ---------------------------------------------------------------- SVG
_PROPS = ("fill", "stroke", "stop-color", "flood-color", "lighting-color", "color")
_RE_URL = re.compile(r"url\(\s*['\"]?#([^)'\"\s]+)['\"]?\s*\)")


def _estilo(s: str) -> dict[str, str]:
    return {k.strip(): v.strip() for k, v in (p.split(":", 1) for p in s.split(";") if ":" in p)}


def _parse(svg: str) -> ET.Element:
    """Parsea un SVG normalizado (sin espacios de nombres: scripts/arte.py ya los quitó)."""
    svg = re.sub(r'\sxmlns(:\w+)?="[^"]*"', "", svg, count=0)
    return ET.fromstring(svg)


def _colores(raiz: ET.Element) -> set[str]:
    vistos = set()
    for el in raiz.iter():
        for k in _PROPS:
            v = el.get(k)
            if v and a_hex(v):
                vistos.add(a_hex(v))
        if el.get("style"):
            for k, v in _estilo(el.get("style")).items():
                if k in _PROPS and a_hex(v):
                    vistos.add(a_hex(v))
    return vistos


def _aplica(raiz: ET.Element, fn) -> None:
    """fn(prop, valor_hex, el) → nuevo valor (o None para dejarlo) en atributos y en style."""
    for el in raiz.iter():
        for k in _PROPS:
            v = el.get(k)
            if v and a_hex(v):
                n = fn(k, a_hex(v), el)
                if n is not None:
                    el.set(k, n)
        st = el.get("style")
        if st:
            d = _estilo(st)
            cambio = False
            for k, v in list(d.items()):
                if k in _PROPS and a_hex(v):
                    n = fn(k, a_hex(v), el)
                    if n is not None:
                        d[k], cambio = n, True
            if cambio:
                el.set("style", ";".join(f"{k}:{v}" for k, v in d.items()))


def recolorear(raiz: ET.Element, pal: dict, modo: str, contorno: bool = False) -> None:
    """Recolorea el árbol en el sitio. modo: tono | cercano | mono. `contorno`: sobre fondo oscuro, los grises
    oscuros (el trazo de los iconos) pasan a FUERTE en vez de a tinta, que casi no se ve sobre el fondo."""
    colores = _colores(raiz)
    if not colores:
        return
    if modo == "mono":
        def fn(prop, c, el):
            if prop in ("fill", "stroke", "stop-color"):
                L = oklab(c)[0]
                op = round(max(0.3, min(1.0, 1.08 - 0.75 * L)), 2)
                if op < 1:
                    attr = {"fill": "fill-opacity", "stroke": "stroke-opacity", "stop-color": "stop-opacity"}[prop]
                    viejo = float(el.get(attr, "1") or 1)
                    el.set(attr, f"{viejo * op:.2f}")
            return "currentColor"
        _aplica(raiz, fn)
        return
    mapa = (_mapa_cercano if modo == "cercano" else _mapa_tono)(colores, pal)
    if contorno and modo == "tono" and pal.get("acento"):
        # IconPark: trazo + UN color de relleno (azul) por diseño → el relleno, al acento de la marca, con su luz
        La, Ca, ha = oklch(pal["acento"])
        for c in colores:
            L, C, _ = oklch(c)
            if C >= 0.035:
                mapa[c] = desde_oklch(0.35 * L + 0.65 * La, Ca, ha)
    if contorno and pal.get("fuerte") and oklab(pal["fondo"])[0] < 0.5:
        for c in colores:
            L, C, _ = oklch(c)
            if L < 0.4 and C < 0.035:
                mapa[c] = pal["fuerte"]
    _aplica(raiz, lambda prop, c, el: mapa.get(c))


def _prefija_ids(raiz: ET.Element, pref: str) -> None:
    ids = {el.get("id") for el in raiz.iter() if el.get("id")}
    if not ids:
        return
    for el in raiz.iter():
        if el.get("id"):
            el.set("id", pref + el.get("id"))
        for k, v in list(el.attrib.items()):
            if k == "id":
                continue
            if k == "href" and v.startswith("#") and v[1:] in ids:
                el.set(k, "#" + pref + v[1:])
            elif "url(" in v:
                el.set(k, _RE_URL.sub(lambda m: f"url(#{pref}{m.group(1)})" if m.group(1) in ids else m.group(0), v))


def _num(x: float) -> str:
    return f"{x:.2f}".rstrip("0").rstrip(".")


def medidas(ident: str, alto: float | None = None, ancho: float | None = None, margen: float = 0.0) -> tuple[float, float]:
    """(ancho, alto) en px del lienzo con los que saldría `arte(ident, alto=…, ancho=…)`."""
    if ident.startswith(PROPIO):
        from engine.production import bloques_propios as bp
        return bp.medidas(ident[len(PROPIO):], alto, ancho, margen)
    vx, vy, vw, vh = _caja(entrada(ident), margen)
    if alto and ancho:
        s = min(alto / vh, ancho / vw)
    elif ancho:
        s = ancho / vw
    else:
        s = (alto or 300) / vh
    return vw * s, vh * s


def _caja(e: dict, margen: float) -> tuple[float, float, float, float]:
    vx, vy, vw, vh = e.get("caja") or e["viewbox"]
    if margen:
        m = max(vw, vh) * margen
        vx, vy, vw, vh = vx - m, vy - m, vw + 2 * m, vh + 2 * m
    return vx, vy, vw, vh


def inline(ident: str, cx: float = 540, cy: float = 960, alto: float | None = 300, ancho: float | None = None, *,
           paleta_=None, recolor=True, color: str | None = None, id_g: str | None = None, espejo: bool = False,
           abajo: bool = False, margen: float = 0.0, grosor: float | None = None, opacidad: float | None = None,
           recorte: bool = True, extra: str = "") -> str:
    """El SVG inline de un arte (ver bloques.arte). Los `propio:` son bloques vivos de bloques_propios con los colores
    del estilo: paleta, recolor, color y grosor no se aplican."""
    if ident.startswith(PROPIO):
        from engine.production import bloques_propios as bp
        return bp.inline(ident[len(PROPIO):], cx, cy, alto, ancho, id_g=id_g, espejo=espejo, abajo=abajo, margen=margen,
                         opacidad=opacidad, extra=extra)
    e = entrada(ident)
    raiz = _parse((RAIZ / e["archivo"]).read_text(encoding="utf-8"))
    multicolor = SETS.get(e["set"], {}).get("color") == "multicolor"
    modo = None
    if recolor and multicolor:   # recolor=True sin paleta: colores originales (los mono se pintan con `color`)
        modo = recolor if isinstance(recolor, str) else ("tono" if paleta_ is not None else None)
        if modo not in (None, "tono", "cercano", "mono"):
            raise ValueError(f"recolor='{recolor}': tono | cercano | mono | False")
        if modo in ("tono", "cercano") and paleta_ is None:
            raise ValueError(f"arte('{ident}', recolor='{modo}'): hace falta `paleta` (marca o estilo)")
        if modo:
            recolorear(raiz, paleta(paleta_) if paleta_ is not None else {}, modo,
                       contorno=bool(SETS.get(e["set"], {}).get("contorno")))
    if grosor:
        for el in raiz.iter():
            if el.get("stroke-width"):
                try:
                    el.set("stroke-width", _num(float(el.get("stroke-width")) * grosor))
                except ValueError:
                    pass
    pref = f"a{next(_n)}{hashlib.md5(ident.encode()).hexdigest()[:4]}_"
    _prefija_ids(raiz, pref)
    cuerpo = "".join(ET.tostring(h, encoding="unicode", short_empty_elements=True) for h in raiz)
    # ET puede dejar «ns0:» si quedó algún espacio de nombres: fuera
    cuerpo = re.sub(r"(</?)ns\d+:", r"\1", cuerpo)
    vx, vy, vw, vh = _caja(e, margen) if recorte else e["viewbox"]
    if alto and ancho:
        s = min(alto / vh, ancho / vw)
    elif ancho:
        s = ancho / vw
    else:
        s = (alto or 300) / vh
    w, h = vw * s, vh * s
    x, y = cx - w / 2, (cy - h if abajo else cy - h / 2)
    if espejo:
        cuerpo = f'<g transform="translate({_num(2 * vx + vw)} 0) scale(-1 1)">{cuerpo}</g>'
    if color is None:
        color = "var(--acento)" if (not multicolor or modo == "mono") else "var(--fuerte)"
    st = f"color:{color}" + (f";opacity:{opacidad}" if opacidad is not None else "")
    attrs = {k: v for k, v in raiz.attrib.items() if k in ("fill", "stroke", "stroke-width", "stroke-linecap",
                                                           "stroke-linejoin", "fill-rule", "clip-rule")}
    attrs_txt = "".join(f' {k}="{v}"' for k, v in attrs.items())
    svg = (f'<svg x="{_num(x)}" y="{_num(y)}" width="{_num(w)}" height="{_num(h)}" '
           f'viewBox="{_num(vx)} {_num(vy)} {_num(vw)} {_num(vh)}" overflow="visible" style="{st}"{attrs_txt}'
           f'{" " + extra if extra else ""} data-arte="{ident}">{cuerpo}</svg>')
    return f'<g id="{id_g}">{svg}</g>' if id_g else f"<g>{svg}</g>"


# ---------------------------------------------------------------- registro de uso
def carpeta_pieza(carpeta: Path) -> tuple[str, Path] | None:
    """(marca, carpeta de la pieza) si `carpeta` está dentro de brands/<marca>/piezas/<pieza>/; si no, None."""
    carpeta = Path(carpeta).resolve()
    for p in (carpeta, *carpeta.parents):
        if p.parent.name == "piezas" and p.parent.parent.parent.name == "brands":
            return p.parent.parent.name, p
    return None


def registrar_uso(carpeta: Path, ids: list[str]) -> Path | None:
    """Apunta los artes de una pieza en <pieza>/arte_usado.json (se rehace en cada `guardar`, así que si un arte se
    quita de la pieza, también sale del registro). Fuera de brands/<marca>/piezas/ no hace nada."""
    sitio = carpeta_pieza(carpeta)
    if not sitio or not ids:
        return None
    marca, dir_pieza = sitio
    dest = dir_pieza / USO
    dest.write_text(json.dumps({"marca": marca, "pieza": dir_pieza.name, "fecha": time.strftime("%Y-%m-%d"),
                                "ids": sorted(set(ids))}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return dest


def usados(marca: str) -> dict[str, list[str]]:
    """{id: [piezas]} de los artes que ya usó una marca (de los arte_usado.json de sus piezas)."""
    out: dict[str, list[str]] = {}
    for f in sorted((repo_root() / "brands" / marca / "piezas").glob(f"*/{USO}")):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for i in d.get("ids", []):
            out.setdefault(i, []).append(f.parent.name)
    return out
