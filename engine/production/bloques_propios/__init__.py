"""Biblioteca PROPIA de dibujos del motor: lo mejor que ya dibujamos en las piezas, guardado como bloques SVG
parametrizados para no volver a dibujarlo (baja el coste y se mantiene la calidad). el autor, 26-oct-2026: la biblioteca
descargada (emoji e iconos) quedó apagada; esta es la que vale.

Mismas reglas que engine/production/bloques.py (léelo antes): lienzo de 1080x1920, colores = variables del estilo
(ACENTO FUERTE TENUE ROJO OK PAPEL TINTA LINEA PANEL CARCASA, y aquí ORO/MARINO y mezclas con color-mix), ids para
animar en un <g> SIN transform, pictogramas sin rasgos. Cada escena empieza por bloques.DEFS; los bloques que usan
degradados o filtros propios (ids `bp_…`) ya meten sus <defs> solos.

Un módulo por tema (cada bloque, documentado en su función: qué es, parámetros e ids animables):
  vias        autovía cenital, carriles de coches con luces, ambulancia, bomberos, moto, pasarela, velocímetro, señales,
              radares, ondas, tren (desde arriba y de perfil), escaleras mecánicas
  naturaleza  árbol y campo cenitales, sombras de nubes, sol, luna, nube de tormenta, la Tierra
  casa        casa de noche, ladrones (de pie, corriendo con saco, tumbado), líneas de velocidad, esposas, puerta forzada
  gente       currante, puño, mano abierta, bocadillo de diálogo
  dinero      tubo que se llena por bloques, cuadrícula de años/casillas, billete, pila de monedas, carrito, etiqueta de
              precio, máquina de vending
  documentos  carta de baja, multa, pastilla con fuente, tarjeta de embarque, entrada, sobre, cartel de aviso, sello con
              papel, panel de salidas, paletas que giran (split-flap: fila_paletas y panel_paletas)
  edificios   monumentos de Madrid y alrededores dibujados a mano, edificio oficial, tienda con toldo
  mapa        proyección lon/lat, punto, ruta, rótulo, sierra y río
  redes       llamadas disimuladas a enviar (avión de papel con el destinatario) y a guardar (marcador que se rellena)
  objetos     reloj con franjas, semana L-D, mes, cronómetro, flecha gorda, interrogante, maleta, termómetro, camiseta,
              paquete, portátil, cámara, prohibido, corazón, estallido, cuchillo, bate, nota musical, avión, cartas, taza
  vuelos      captura del buscador como tarjeta (trozos, foco y precio rodeado), círculo a mano, billete de embarque con
              horas y precio, etiqueta de salida, mapa de rutas con arcos y aviones, precio gigante y rótulo con icono
              sobre vídeo (la plantilla de chollo, engine/production/plantillas/chollo.py)
  capturas    captura de una fuente como recorte de papel (rotulador, titular tapado con barra negra, foco), comentario o
              reseña anonimizados como tarjeta, pestaña de serie «CASO Nº 7» (tipos caso_real, noticia_recorte, comentarios)

Se re-exportan en bloques.py (`bloques.autovia(...)`) y se buscan con
    scripts\\python-gpu.cmd scripts\\arte.py buscar "ambulancia" --set propio
Catálogo por tema: brands/_shared/bloques/propios_<tema>.png (scripts/catalogo_bloques.py --propios).
`bloques.arte("propio:<nombre>", cx, cy, alto=…)` pega el EJEMPLO del catálogo escalado (para el dibujo a medida,
llama a la función con sus parámetros).
"""
from __future__ import annotations

import itertools
import json
import re
from pathlib import Path

from engine.production import bloques as _bloques

from . import capturas, casa, dinero, documentos, edificios, gente, mapa, naturaleza, objetos, redes, vias, vuelos  # noqa: F401
from ._comun import (DEFS_PROPIOS, FICHAS, MARINO, ORO, TEMAS, Ficha, defs, mezcla)  # noqa: F401
from .mapa import proyector  # noqa: F401
from .vias import TIPOS, carriles, coches_carril  # noqa: F401

CAJAS = Path(__file__).with_name("cajas.json")
_MODULOS = (vias, naturaleza, casa, gente, dinero, documentos, edificios, mapa, objetos, vuelos, capturas)

# lo que se re-exporta en bloques.py: cada bloque y unos pocos ayudantes (sin pisar nada de bloques.py)
__all__ = sorted(FICHAS) + ["ORO", "MARINO", "DEFS_PROPIOS", "mezcla", "carriles", "coches_carril", "proyector"]
for _ficha in FICHAS.values():
    globals()[_ficha.nombre] = _ficha.fn
_choques = [n for n in __all__ if n in vars(_bloques) and getattr(_bloques, n) is not globals()[n]]
if _choques:
    raise ImportError(f"bloques_propios: estos nombres ya existen en bloques.py: {_choques}")


def fichas(tema: str | None = None) -> list[Ficha]:
    """Las fichas del registro (de un tema, o todas), en el orden de TEMAS y de definición."""
    orden = {t: k for k, t in enumerate(TEMAS)}
    return sorted((x for x in FICHAS.values() if tema in (None, x.tema)), key=lambda x: orden.get(x.tema, 99))


def muestra(nombre: str) -> str:
    """El SVG del ejemplo de un bloque (el del catálogo), en coordenadas del lienzo."""
    if nombre not in FICHAS:
        raise KeyError(f"bloque propio '{nombre}' no existe; hay: {', '.join(sorted(FICHAS))}")
    return FICHAS[nombre].ejemplo()


# ------------------------------------------------------------------------------------------------ arte("propio:…")
def cajas() -> dict[str, list[float]]:
    """{nombre: [x, y, w, h]} de lo dibujado por cada ejemplo (lo mide scripts/arte.py propio en Chromium)."""
    try:
        return json.loads(CAJAS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def caja(nombre: str, margen: float = 0.0) -> tuple[float, float, float, float]:
    c = cajas().get(nombre)
    if not c:
        raise KeyError(f"propio:{nombre}: falta su caja en {CAJAS.name}; lanza scripts\\python-gpu.cmd scripts\\arte.py propio")
    x, y, w, h = c
    if margen:
        m = max(w, h) * margen
        x, y, w, h = x - m, y - m, w + 2 * m, h + 2 * m
    return x, y, w, h


_n = itertools.count()
_RE_ID = re.compile(r'\bid="([^"]+)"')


def _prefija(svg: str, pref: str) -> str:
    """Renombra los ids del ejemplo (salvo los `bp_…` de las defs compartidas) para que dos copias no choquen."""
    ids = {i for i in _RE_ID.findall(svg) if not i.startswith("bp_")}
    if not ids:
        return svg
    alt = "|".join(sorted((re.escape(i) for i in ids), key=len, reverse=True))
    svg = re.sub(rf'\bid="({alt})"', lambda m: f'id="{pref}{m.group(1)}"', svg)
    svg = re.sub(rf'url\(#({alt})\)', lambda m: f'url(#{pref}{m.group(1)})', svg)
    return re.sub(rf'href="#({alt})"', lambda m: f'href="#{pref}{m.group(1)}"', svg)


def medidas(nombre: str, alto: float | None = None, ancho: float | None = None, margen: float = 0.0) -> tuple[float, float]:
    """(ancho, alto) en px con los que saldría arte("propio:<nombre>", alto=…, ancho=…)."""
    _, _, w, h = caja(nombre, margen)
    s = min(alto / h, ancho / w) if alto and ancho else (ancho / w if ancho else (alto or 300) / h)
    return w * s, h * s


def inline(nombre: str, cx: float = 540, cy: float = 960, alto: float | None = 300, ancho: float | None = None, *,
           id_g: str | None = None, espejo: bool = False, abajo: bool = False, margen: float = 0.0,
           opacidad: float | None = None, extra: str = "", con_defs: bool = False) -> str:
    """El ejemplo de un bloque escalado y centrado en (cx, cy), como `arte()`: <g id><svg x y width height viewBox
    overflow=visible>…</svg></g>. Los ids de dentro pasan a «<id_g>_<id>» (p. ej. las luces de la ambulancia)."""
    x0, y0, w0, h0 = caja(nombre, margen)
    s = min(alto / h0, ancho / w0) if alto and ancho else (ancho / w0 if ancho else (alto or 300) / h0)
    w, h = w0 * s, h0 * s
    x, y = cx - w / 2, (cy - h if abajo else cy - h / 2)
    cuerpo = _prefija(muestra(nombre), f"{id_g}_" if id_g else f"p{next(_n)}_")
    if con_defs:
        cuerpo = _bloques.DEFS + cuerpo
    if espejo:
        cuerpo = f'<g transform="translate({2 * x0 + w0:.1f} 0) scale(-1 1)">{cuerpo}</g>'
    st = f' style="opacity:{opacidad}"' if opacidad is not None else ""
    svg = (f'<svg x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" viewBox="{x0:.1f} {y0:.1f} {w0:.1f} {h0:.1f}" '
           f'overflow="visible"{st}{" " + extra if extra else ""} data-arte="propio:{nombre}">{cuerpo}</svg>')
    return f'<g id="{id_g}">{svg}</g>' if id_g else f"<g>{svg}</g>"


def vista_previa(nombre: str, estilo: str = "legal_claro", margen: float = 0.06, fondo: bool = True) -> str:
    """SVG suelto del ejemplo (para la vista previa rasterizada que mira SigLIP): las variables del estilo en el
    <svg> raíz, bloques.DEFS dentro y el fondo del estilo detrás."""
    from engine.production.formats.explica import ESTILOS
    e = ESTILOS[estilo]
    vs = {"acento": e["acento"], "fuerte": e["fuerte"], "texto": e["texto"], **(e.get("vars") or {})}
    vs.setdefault("tenue", e["texto"])
    vs.setdefault("rojo", "#ff5d5d")
    fondo_c = (re.findall(r"#[0-9a-fA-F]{6}", e["fondo"]) or ["#ffffff"])[1 if "radial" in e["fondo"] else 0]
    x, y, w, h = caja(nombre, margen)
    estilo_css = ";".join(f"--{k}:{v}" for k, v in vs.items())
    bg = f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{fondo_c}"/>' if fondo else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x:.1f} {y:.1f} {w:.1f} {h:.1f}" width="{w:.0f}" '
            f'height="{h:.0f}" style="{estilo_css}"><style>text{{font-family:Inter,Arial,sans-serif}}</style>'
            f'{bg}{_bloques.DEFS}{muestra(nombre)}</svg>')


def _injecta() -> None:
    """Si alguien importa este paquete ANTES que bloques.py, el `import *` del final de bloques.py lo encontró a medio
    cargar: se completan aquí los nombres en bloques."""
    for nombre in __all__:
        if not hasattr(_bloques, nombre):
            setattr(_bloques, nombre, globals()[nombre])


_injecta()
