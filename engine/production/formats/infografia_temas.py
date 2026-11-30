"""Tipologías visuales del formato INFOGRAFÍA.

Cada tipología (carne, tapas, barrio, brunch…) tiene su paleta y su tipografía de
títulos, y cada pieza elige además una variante de composición (banda del título
en el centro o arriba; mosaico 2+3 o 3+2). Así el perfil no parece una plantilla
repetida: al alternar tipologías la cuadrícula cambia de color y de forma.

Uso en el spec:   tema: carne        # opcional; por defecto "mundo"
                  variante: arriba   # opcional; si no, sale del id (estable)
                  paleta: {acento: "#ff7a45"}   # opcional, retoca colores
"""

from __future__ import annotations

import hashlib
from typing import Any

# fondo · texto · suave (subtítulos) · tenue (direcciones) · acento · fuente del título
TEMAS: dict[str, dict[str, Any]] = {
    "mundo":    {"fondo": "#15110d", "texto": "#f6efe6", "suave": "#cfc3b4", "tenue": "#a99c8d", "acento": "#f2b544", "titulo": "dmserif"},
    "carne":    {"fondo": "#1d0d0b", "texto": "#f8ece6", "suave": "#dcc0b5", "tenue": "#ab887d", "acento": "#ff7a45", "titulo": "fraunces"},
    "tapas":    {"fondo": "#0f2236", "texto": "#f4efe6", "suave": "#c9d3dd", "tenue": "#8fa3b5", "acento": "#ffc845", "titulo": "bricolage"},
    "barrio":   {"fondo": "#0e2a2a", "texto": "#f1f4ee", "suave": "#c5d6cf", "tenue": "#8fb0a6", "acento": "#ff8566", "titulo": "bricolage"},
    "asiatico": {"fondo": "#111214", "texto": "#f3f1ee", "suave": "#cfcac4", "tenue": "#9a948d", "acento": "#ef4b3a", "titulo": "dmserif"},
    "mar":      {"fondo": "#0a2233", "texto": "#eef6f7", "suave": "#bcd5da", "tenue": "#86a9b1", "acento": "#4fd1c5", "titulo": "fraunces"},
    "brunch":   {"fondo": "#f5ede1", "texto": "#2a1e17", "suave": "#5c4a3d", "tenue": "#8a7666", "acento": "#d2453d", "titulo": "fraunces"},
    "dulce":    {"fondo": "#fbe9ec", "texto": "#2b1a20", "suave": "#5e3f49", "tenue": "#8f6c76", "acento": "#c2185b", "titulo": "fraunces"},
    "verde":    {"fondo": "#eef1e6", "texto": "#1e2a1f", "suave": "#46564a", "tenue": "#6f7f72", "acento": "#2f7d4f", "titulo": "bricolage"},
    "dinero":   {"fondo": "#0e1a2b", "texto": "#f4f7fb", "suave": "#b9c6d6", "tenue": "#7d8da3", "acento": "#39d98a", "titulo": "bricolage"},
    "barato":   {"fondo": "#ffd84d", "texto": "#1b1b1b", "suave": "#3b3424", "tenue": "#5f5536", "acento": "#d62d20", "titulo": "bricolage"},
}

_FUENTES = {
    "dmserif": {"css": "'DMSerif'", "peso": 400, "espaciado": "-.01em"},
    "fraunces": {"css": "'Fraunces'", "peso": 600, "espaciado": "-.02em"},
    "bricolage": {"css": "'Bricolage Grotesque'", "peso": 800, "espaciado": "-.03em"},
}

GOOGLE_FONTS = ("https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700"
                "&family=Fraunces:opsz,wght@9..144,600&family=Bricolage+Grotesque:opsz,wght@12..96,800&display=swap")

VARIANTES = ("centro", "arriba")


def _rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _luz(rgb: tuple[int, int, int]) -> float:
    r, g, b = (c / 255 for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def tema_de(spec: dict[str, Any], brand: str | None = None) -> dict[str, Any]:
    """Tema resuelto: colores en hex y RGB, si es oscuro, fuente y variante. Con `brand`, y si la marca (o la pieza)
    tiene `fondo:` (engine/production/fondos.py), su paleta va por encima del tema y `t["fondo_cfg"]` lleva el resto."""
    from engine.production import fondos
    nombre = spec.get("tema", "mundo")
    if nombre not in TEMAS:
        raise KeyError(f"tema '{nombre}' no existe; opciones: {', '.join(TEMAS)}")
    cfg = fondos.config(spec, brand)
    t = {**TEMAS[nombre], **((cfg or {}).get("paleta") or {}), **(spec.get("paleta") or {})}
    t["fondo_cfg"] = cfg
    t["nombre"] = nombre
    for k in ("fondo", "texto", "suave", "tenue", "acento"):
        t[f"{k}_rgb"] = _rgb(t[k])
    t["oscuro"] = _luz(t["fondo_rgb"]) < 0.5
    f = _FUENTES[t["titulo"]]
    t["fuente_titulo"], t["peso_titulo"], t["espaciado_titulo"] = f["css"], f["peso"], f["espaciado"]
    h = int(hashlib.md5(spec["id"].encode()).hexdigest(), 16)
    t["variante"] = spec.get("variante") or VARIANTES[h % len(VARIANTES)]
    t["mosaico_invertido"] = bool(spec.get("mosaico_invertido", (h >> 4) % 2))
    return t
