"""Fondo de las escenas con vida (el autor, 23-oct-2026: «todo muy sombrío, con el mismo fondo uniforme»; eligió la
propuesta C): la paleta propia de la marca, grano de papel, la silueta de su ciudad al fondo y, en los formatos por
tramos (puentes…), un color y un dibujo grande por escena que entran con un fundido.

Se activa por marca en `brands/<marca>/config/production.yaml` (la pieza puede cambiar cualquier clave con su propio
`fondo_marca:`, o apagarlo con `fondo_marca: false`; no confundir con `fondo:` de explica, que es su imagen de fondo):

    fondo_marca:
      paleta: {fondo: "#f6efe4", texto: "#1d1b2e", suave: "#3d3946", tenue: "#8b8494", acento: "#ef3340"}
      colores: {festivo: "#ef3340", pide: "#f2b544", libre: "#2ec47a"}   # calendarios
      grano: 0.35                       # 0 = sin grano
      silueta: marca/silueta.svg        # relativo a brands/<marca>/ (fill="currentColor"); sin ella, nada
      silueta_color: "#e7dccb"
      silueta_y: 1150
      escenas: true                     # color y dibujo por escena donde el formato lo admita

Sin `fondo_marca` en la marca ni en la pieza, todo queda como antes (las demás marcas no cambian).
"""
from __future__ import annotations

import base64
import io
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

from engine.core.paths import brand_root

# color de fondo (de → a, degradado vertical), dibujo y tinta (texto del calendario: claro u oscuro) de cada mes
ESCENA_MES = {
    1: {"de": "#8f73f2", "a": "#4b37a8", "dibujo": "corona", "tinta": "claro"},      # Reyes
    2: {"de": "#ff8fb1", "a": "#d9466f", "dibujo": "corazon", "tinta": "claro"},
    3: {"de": "#8fd694", "a": "#2f8f57", "dibujo": "flor", "tinta": "claro"},        # primavera, Semana Santa
    4: {"de": "#9be3a0", "a": "#3a9a62", "dibujo": "flor", "tinta": "claro"},
    5: {"de": "#ffd36e", "a": "#f09a3e", "dibujo": "flor", "tinta": "oscuro"},
    6: {"de": "#6fd0f5", "a": "#2a86d1", "dibujo": "sol", "tinta": "claro"},
    7: {"de": "#ffc45c", "a": "#f07a33", "dibujo": "sol", "tinta": "oscuro"},
    8: {"de": "#ffb347", "a": "#f05a3c", "dibujo": "sol", "tinta": "oscuro"},        # agosto
    9: {"de": "#f0b46a", "a": "#c06a2f", "dibujo": "hoja", "tinta": "claro"},
    10: {"de": "#f5a25a", "a": "#c24a35", "dibujo": "hoja", "tinta": "claro"},
    11: {"de": "#b98563", "a": "#6c4532", "dibujo": "hoja", "tinta": "claro"},
    12: {"de": "#7fb8ff", "a": "#2f62cf", "dibujo": "copo", "tinta": "claro"},       # Navidad, Constitución
}
TINTAS = {"claro": {"texto": "#ffffff", "suave": "rgba(255,255,255,.92)", "tenue": "rgba(255,255,255,.62)"},
          "oscuro": {"texto": "#2a160d", "suave": "rgba(42,22,13,.88)", "tenue": "rgba(42,22,13,.55)"}}

_B = '#ffffff'
DIBUJOS = {   # en un cuadro de -100..100, blancos (la capa los pone muy flojos)
    "sol": f'<circle r="42" fill="{_B}"/>' + "".join(
        f'<rect x="-6" y="-96" width="12" height="34" rx="6" fill="{_B}" transform="rotate({a})"/>' for a in range(0, 360, 30)),
    "copo": '<g stroke="#fff" stroke-width="9" stroke-linecap="round" fill="none">' + "".join(
        f'<g transform="rotate({a})"><path d="M0,0 L0,-90"/><path d="M0,-58 L-18,-76 M0,-58 L18,-76"/>'
        f'<path d="M0,-30 L-14,-44 M0,-30 L14,-44"/></g>' for a in range(0, 360, 60)) + '</g>',
    "hoja": f'<path d="M0,90 C-70,40 -70,-40 0,-90 C70,-40 70,40 0,90 Z" fill="{_B}"/>'
            '<path d="M0,-80 L0,96" stroke="#000" stroke-opacity=".25" stroke-width="6"/>',
    "flor": "".join(f'<ellipse cx="0" cy="-52" rx="30" ry="46" fill="{_B}" transform="rotate({a})"/>' for a in range(0, 360, 72))
            + '<circle r="26" fill="#000" fill-opacity=".18"/>',
    "corona": f'<path d="M-86,56 L-86,-40 L-44,4 L0,-66 L44,4 L86,-40 L86,56 Z" fill="{_B}"/>'
              f'<rect x="-86" y="62" width="172" height="22" rx="6" fill="{_B}"/>',
    "corazon": f'<path d="M0,86 C-110,10 -78,-86 0,-36 C78,-86 110,10 0,86 Z" fill="{_B}"/>',
}


def config(spec: dict[str, Any], brand: str | None) -> dict[str, Any] | None:
    """La configuración del fondo: la de la marca con lo que cambie la pieza; None si no hay (o `fondo: false`)."""
    pieza = spec.get("fondo_marca")
    if pieza is False:
        return None
    base: dict[str, Any] = {}
    if brand:
        p = brand_root(brand) / "config" / "production.yaml"
        if p.exists():
            base = (yaml.safe_load(p.read_text(encoding="utf-8")) or {}).get("fondo_marca") or {}
    cfg = {**base, **(pieza or {})}
    if not cfg:
        return None
    cfg["_marca"] = brand
    return cfg


@lru_cache(maxsize=1)
def _grano_png() -> str:
    """Un cuadro de ruido gris de 320 px (se repite): grano de papel, en PNG base64 (se calcula una vez)."""
    import numpy as np
    from PIL import Image
    rng = np.random.default_rng(23)
    ruido = (128 + rng.normal(0, 38, (320, 320))).clip(0, 255).astype("uint8")
    buf = io.BytesIO()
    Image.fromarray(ruido, "L").save(buf, "PNG", optimize=True)
    return base64.b64encode(buf.getvalue()).decode()


def _silueta(cfg: dict[str, Any]) -> str:
    rel, marca = cfg.get("silueta"), cfg.get("_marca")
    if not (rel and marca):
        return ""
    p = brand_root(marca) / rel
    if not p.exists():
        return ""
    svg = p.read_text(encoding="utf-8").replace("currentColor", cfg.get("silueta_color", "#000000"))
    return (f'<div style="position:absolute;left:0;top:{int(cfg.get("silueta_y", 1150))}px;width:1080px;'
            f'opacity:{cfg.get("silueta_opacidad", 1)}">{svg}</div>')


def css(t: dict[str, Any]) -> str:
    """Variables de colores de calendario (--festivo, --pide, --libre) para los formatos que las usan."""
    cfg = t.get("fondo_cfg") or {}
    c = {"festivo": "#ff5d5d", "pide": t["acento"], "libre": "#2ec47a", **(cfg.get("colores") or {})}
    return f":root{{--festivo:{c['festivo']};--pide:{c['pide']};--libre:{c['libre']}}}\n"


def capa(t: dict[str, Any]) -> str:
    """La capa fija de detrás de todo (va la primera en el <body>): degradado suave del color de fondo, silueta y
    grano. Vacía si la marca/pieza no tiene `fondo_marca`."""
    cfg = t.get("fondo_cfg")
    if not cfg:
        return ""
    g = float(cfg.get("grano", 0.35))
    grano = (f'<div style="position:absolute;inset:0;background-image:url(data:image/png;base64,{_grano_png()});'
             f'opacity:{g};mix-blend-mode:overlay"></div>') if g > 0 else ""   # multiply ensuciaba la crema
    luz = "rgba(255,255,255,.55)" if not t.get("oscuro") else "rgba(255,255,255,.08)"
    return (f'<div id="fondo" style="position:absolute;inset:0;pointer-events:none">'
            f'<div style="position:absolute;inset:0;background:radial-gradient(ellipse 90% 60% at 50% 38%,{luz} 0%,'
            f'rgba(255,255,255,0) 70%)"></div>{_silueta(cfg)}{grano}</div>')


def escena_de(mes: int, propia: dict[str, Any] | str | None = None) -> dict[str, Any]:
    """Color/dibujo/tinta de una escena: el del mes, o lo que diga la pieza (`escena: {de, a, dibujo, tinta}` o el
    número de otro mes)."""
    if isinstance(propia, int) or (isinstance(propia, str) and propia.isdigit()):
        return dict(ESCENA_MES[int(propia)])
    return {**ESCENA_MES[mes], **(propia if isinstance(propia, dict) else {})}


def capa_escena(id_: str, e: dict[str, Any], *, opacidad_dibujo: float = 0.17, y: int = 430) -> str:
    """Una capa de color a pantalla completa con su dibujo grande y flojo (empieza invisible: la enciende el JS). El
    degradado empieza en el 24 %: arriba, el color liso empalma con el velo que tapa el calendario bajo el título."""
    dib = DIBUJOS.get(e.get("dibujo", ""), "")
    svg = (f'<svg width="900" height="900" viewBox="-100 -100 200 200" style="position:absolute;left:90px;top:{y}px;'
           f'opacity:{opacidad_dibujo}">{dib}</svg>') if dib else ""
    return (f'<div class="f-esc" id="{id_}" style="position:absolute;inset:0;opacity:0;'
            f'background:linear-gradient(180deg,{e["de"]} 0%,{e["de"]} 24%,{e["a"]} 100%)">{svg}'
            f'<div style="position:absolute;inset:0;background-image:url(data:image/png;base64,{_grano_png()});'
            f'opacity:.25;mix-blend-mode:overlay"></div></div>')
