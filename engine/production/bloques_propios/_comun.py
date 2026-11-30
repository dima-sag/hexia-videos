"""Lo común de la biblioteca propia: colores del estilo, mezclas, defs propias (ids `bp_…`) y el registro de bloques.

Los colores son las variables del estilo de `explica` (las de bloques.py) y mezclas suyas con `color-mix()` (Chromium
las entiende en los atributos del SVG): así el mismo dibujo vale en legal_claro, papel, madrid_crema…
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass, field
from typing import Callable

from engine.production.bloques import (ACENTO, CARCASA, FUERTE, LINEA, OK, PANEL, PAPEL, ROJO, TENUE,  # noqa: F401
                                       TINTA, ajusta, ancho, esc, g, t)

# --------------------------------------------------------------------------------------------- colores derivados
ORO = "var(--oro, var(--acento))"                     # el acento «claro» (legal_claro lo tiene aparte: el oro)
MARINO = "var(--marino, var(--carcasa, #13254a))"     # el oscuro de la marca (marino, tinta, marrón…)


def mezcla(a: str, b: str, pa: float) -> str:
    """Mezcla CSS: `pa` % de `a` y el resto de `b` (vale con variables: mezcla(ACENTO, "#fff", 60))."""
    return f"color-mix(in srgb, {a} {pa:g}%, {b})"


# mundo visto desde arriba (k08m): el asfalto y el campo salen de los colores de la marca
ASFALTO = f"var(--asfalto, {mezcla(CARCASA, '#8d96a8', 55)})"
ASFALTO_ARCEN = f"var(--asfalto-arcen, {mezcla(CARCASA, '#8d96a8', 48)})"
SUELO = f"var(--suelo, {mezcla(PANEL, '#ffffff', 82)})"
HIERBA = mezcla(PANEL, CARCASA, 84)                   # matas (trazos) sobre el suelo
HIERBA_CLARA = mezcla(PANEL, "#ffffff", 45)           # manchas claras
BRILLO_ACENTO = mezcla(ACENTO, "#ffffff", 55)         # el reflejo de lo que es del color de acento
SUAVE_PAPEL = mezcla(TINTA, PAPEL, 55)                # texto secundario sobre papel
HUECO = mezcla(PANEL, PAPEL, 70)                      # celda vacía, hueco de un tubo
SOMBRA_SUELO = "#0b1530"                              # sombras proyectadas (se usan con opacidad)

# colores «físicos» (objetos que tienen su color en la vida real: luz, madera, acero, piel de piedra…)
LUZ, LUZ2 = "#ffd54a", "#f2bf3a"
MADERA, MADERA2, MADERA3 = "#c08a52", "#9a6838", "#6e4a26"
ACERO, ACERO2 = "#e3e8f1", "#9aa6bd"
FRENO, AMBAR, AZUL_SIRENA = "#ff2e2e", "#ffb21e", "#3fa9ff"
CASCO = "#efbf45"
VERDE_ARBOL = ("#86a998", "#a7c4b4", "#c4d9cc")       # borde, copa, luz (salvia: casa con los tres estilos claros)
AGUA = "#7fb9d9"

# los colores de los coches: unos de la marca y otros neutros (los coches de verdad son blancos, grises, azules…)
COLORES_COCHE = ["var(--oro, #d8b15a)", ROJO, "#f4f6fa", "#2f5fa8", MARINO, "#7fa6d9", "#e9dcbc", "#2e7d5b", "#e0873a", "#9aa6bb",
                 "#f4f6fa", "#3a3f4a"]

_n = itertools.count()


def uid(pref: str = "bp") -> str:
    """Un id interno único (recortes, máscaras) que no choca con otras copias del bloque."""
    return f"{pref}{next(_n)}"


def f(v: float) -> str:
    """Número corto para el SVG (1 decimal, sin ceros de más)."""
    return f"{v:.1f}".rstrip("0").rstrip(".")


def gi(ident, cuerpo: str, attrs: str = "") -> str:
    """<g> con id solo si lo hay (como bloques.g); si no hay ni id ni attrs, el cuerpo tal cual."""
    if not ident and not attrs:
        return cuerpo
    return g(ident, cuerpo, attrs)


def en(x: float, y: float, s: float, cuerpo: str, giro: float = 0, espejo: bool = False) -> str:
    """Un dibujo en coordenadas locales puesto en (x, y) a escala s (el transform va DENTRO: el id, fuera)."""
    e = -1 if espejo else 1
    rot = f" rotate({f(giro)})" if giro else ""
    return f'<g transform="translate({f(x)} {f(y)}){rot} scale({e * s:g} {s:g})">{cuerpo}</g>'


# --------------------------------------------------------------------------------------------- defs propias
_DEFS = {
    "cristal": ('<linearGradient id="bp_cristal" x1="0" y1="0" x2="0.4" y2="1"><stop offset="0" stop-color="#45608f"/>'
                '<stop offset=".55" stop-color="#1b2a4b"/><stop offset="1" stop-color="#101a33"/></linearGradient>'),
    "brillo": ('<linearGradient id="bp_brillo" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
               '<stop offset=".26" stop-color="#fff" stop-opacity=".34"/><stop offset=".5" stop-color="#fff" stop-opacity="0"/>'
               '<stop offset=".8" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".2"/>'
               '</linearGradient>'),
    "halo": '<filter id="bp_halo" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="9"/></filter>',
    "haloG": '<filter id="bp_haloG" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="16"/></filter>',
    "luz": '<filter id="bp_luz" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="18"/></filter>',
    "nube": ('<radialGradient id="bp_nube"><stop offset="0" stop-color="#13254a" stop-opacity=".13"/>'
             '<stop offset=".6" stop-color="#13254a" stop-opacity=".07"/><stop offset="1" stop-color="#13254a" stop-opacity="0"/>'
             '</radialGradient>'),
    "sombra_puente": ('<linearGradient id="bp_sombra_puente" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0b1530" '
                      'stop-opacity=".34"/><stop offset="1" stop-color="#0b1530" stop-opacity="0"/></linearGradient>'),
    "grano": ('<pattern id="bp_grano" width="38" height="38" patternUnits="userSpaceOnUse">'
              '<circle cx="6" cy="9" r="1.6" fill="#fff" opacity=".07"/><circle cx="25" cy="21" r="1.3" fill="#000" opacity=".07"/>'
              '<circle cx="14" cy="31" r="1.2" fill="#fff" opacity=".06"/><circle cx="33" cy="4" r="1.1" fill="#000" opacity=".06"/>'
              '</pattern>'),
    "cristal_radar": ('<linearGradient id="bp_cristal_radar" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#2a3b63"/>'
                      '<stop offset="1" stop-color="#0a1226"/></linearGradient>'),
    "lente": ('<radialGradient id="bp_lente" cx=".38" cy=".35" r=".7"><stop offset="0" stop-color="#5d7bb8"/>'
              '<stop offset=".45" stop-color="#1b2a4d"/><stop offset="1" stop-color="#070d1c"/></radialGradient>'),
    "trama": (f'<pattern id="bp_trama" width="14" height="14" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
              f'<rect width="14" height="14" fill="{PANEL}"/><path d="M0 0 V14" stroke="{LINEA}" stroke-width="3"/></pattern>'),
    "rombos": (f'<pattern id="bp_rombos" width="15" height="15" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
               f'<rect width="15" height="15" fill="{ACENTO}"/><path d="M0 0 H15 M0 0 V15" stroke="{BRILLO_ACENTO}" '
               'stroke-width="2.6"/></pattern>'),
}


def defs(*nombres: str) -> str:
    """<defs> con los degradados/filtros propios que usa un bloque (ids fijos `bp_…`: si se repiten en la página son
    idénticos y no estorban). Los bloques que los necesitan ya los meten solos."""
    return "<defs>" + "".join(_DEFS[n] for n in nombres) + "</defs>"


def DEFS_PROPIOS() -> str:  # noqa: N802
    """Todas las defs propias juntas (para una escena que prefiera meterlas una vez)."""
    return defs(*_DEFS)


# --------------------------------------------------------------------------------------------- registro
@dataclass
class Ficha:
    nombre: str
    fn: Callable
    tema: str
    es: list[str]
    en: list[str]
    ejemplo: Callable[[], str]
    celda: tuple[int, int] = (1, 1)
    resumen: str = ""
    origen: str = ""
    extra: dict = field(default_factory=dict)


FICHAS: dict[str, Ficha] = {}
TEMAS = {"vias": "Vías y tráfico (vista cenital)", "naturaleza": "Campo y cielo", "casa": "Casa, ladrón y seguridad",
         "gente": "Gente y manos", "dinero": "Dinero, cuentas y compra", "documentos": "Papeles, tarjetas y carteles",
         "edificios": "Edificios y monumentos", "mapa": "Mapa y rutas", "objetos": "Objetos y relojes",
         "redes": "Enviar y guardar (llamadas disimuladas)", "vuelos": "Vuelos y chollos (captura, billete, mapa de rutas)",
         "capturas": "Fuentes y comentarios (recorte, barra negra, comentario, serie)"}


def _resumen(doc: str) -> str:
    """Qué es, en corto: la primera frase del docstring y, si lleva «: detalles», lo de antes de los dos puntos."""
    txt = " ".join((doc or "").split())
    frase = txt.split(". ")[0].rstrip(".")
    antes = frase.split(":")[0]
    if ":" in frase and len(antes.split()) >= 3 and antes.count("(") == antes.count(")"):
        frase = antes
    return frase if len(frase) <= 120 else frase[:117].rsplit(" ", 1)[0] + "…"


def bloque(tema: str, es: str, en: str, ejemplo: Callable[[], str], celda=(1, 1), origen: str = ""):
    """Decorador: apunta el bloque en FICHAS (catálogo, buscador `propio:` y re-exportación en bloques.py).
    `es`/`en`: etiquetas separadas por comas; `ejemplo`: lambda que lo dibuja en el lienzo (catálogo y vista previa)."""
    def deco(fn):
        doc = _resumen(fn.__doc__)
        FICHAS[fn.__name__] = Ficha(fn.__name__, fn, tema, [x.strip() for x in es.split(",") if x.strip()],
                                    [x.strip() for x in en.split(",") if x.strip()], ejemplo, tuple(celda), doc, origen)
        return fn
    return deco
