"""Comprobación automática de los rótulos de una pieza, sin IA y sin render (el autor, 27-oct-2026: «rótulos con el texto
descuadrado y mal ajustado» en f14, f15 y m13; ESCENAS_SKILL.md, «Rótulos que se leen bien»).

Lee el SVG de cada escena (`svg` o `svg_archivo` del pieza.yaml), mide cada <text> con la fuente del motor
(bloques.ancho, la misma de ajusta) aplicando los transform de sus grupos y la cámara de la escena en cada parada, y
avisa de:
  - texto que se sale de su caja: la tarjeta, etiqueta o pantalla (<rect>) que lo contiene, buscada entre los
    hermanos de sus grupos;
  - texto cortado por el borde de la pantalla, con la cámara parada;
  - texto en la banda de los subtítulos (explica: y 228-312; codi: subs_y…subs_y+82);
  - letra de menos de 22 px en pantalla (no se lee) y, aparte, la de 22-29 px (si hay que leerla, a 30 o más).
Las medidas son aproximadas (alto de letra estimado, rect sin esquinas). Es un aviso para mirar la hoja de contacto,
no un veredicto. Lo usa scripts/revisar_pieza.py; a mano:

    scripts\\python-gpu.cmd -m engine.production.revisar_textos brands/<marca>/piezas/<id>/pieza.yaml
"""
from __future__ import annotations

import math
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import yaml

from engine.production.bloques import ancho

ANCHO, ALTO = 1080, 1920
SALTA = {"defs", "clipPath", "mask", "pattern", "symbol", "linearGradient", "radialGradient", "filter", "style",
         "marker", "title", "desc"}
SUB_EXPLICA = (228, 312)
MAX_EJEMPLOS = 3


# ------------------------------------------------------------------------------------------------ geometría
def _mul(a, b):
    """Producto de dos afines (a, b, c, d, e, f) como en SVG: primero b, luego a."""
    return (a[0] * b[0] + a[2] * b[1], a[1] * b[0] + a[3] * b[1], a[0] * b[2] + a[2] * b[3],
            a[1] * b[2] + a[3] * b[3], a[0] * b[4] + a[2] * b[5] + a[4], a[1] * b[4] + a[3] * b[5] + a[5])


IDENT = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)


def _transform(txt: str | None):
    m = IDENT
    for nombre, args in re.findall(r"(\w+)\s*\(([^)]*)\)", txt or ""):
        v = [float(x) for x in re.findall(r"-?[\d.]+(?:e-?\d+)?", args)]
        if nombre == "matrix" and len(v) == 6:
            t = tuple(v)
        elif nombre == "translate" and v:
            t = (1, 0, 0, 1, v[0], v[1] if len(v) > 1 else 0)
        elif nombre == "scale" and v:
            t = (v[0], 0, 0, v[1] if len(v) > 1 else v[0], 0, 0)
        elif nombre == "rotate" and v:
            a = math.radians(v[0])
            r = (math.cos(a), math.sin(a), -math.sin(a), math.cos(a), 0, 0)
            if len(v) == 3:
                r = _mul(_mul((1, 0, 0, 1, v[1], v[2]), r), (1, 0, 0, 1, -v[1], -v[2]))
            t = r
        elif nombre == "skewX" and v:
            t = (1, 0, math.tan(math.radians(v[0])), 1, 0, 0)
        elif nombre == "skewY" and v:
            t = (1, math.tan(math.radians(v[0])), 0, 1, 0, 0)
        else:
            continue
        m = _mul(m, t)
    return m


def _caja(m, x0, y0, x1, y1):
    """Caja alineada a los ejes de un rectángulo local tras el afín m."""
    pts = [(m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5]) for x, y in ((x0, y0), (x1, y0), (x0, y1), (x1, y1))]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def _escala(m) -> float:
    return math.sqrt(abs(m[0] * m[3] - m[1] * m[2])) or 1.0


def _num(v, defecto=0.0) -> float:
    try:
        return float(re.match(r"-?[\d.]+", str(v)).group(0))
    except (AttributeError, ValueError, TypeError):
        return defecto


def _caja_path(d: str):
    """Caja de un path sencillo (rect con pico, etiqueta, bocadillo) con sus puntos y los de control. None si es largo
    (un dibujo, no una caja) o no se entiende."""
    tokens = re.findall(r"[MmLlHhVvCcSsQqTtAaZz]|-?\d*\.?\d+(?:e-?\d+)?", d or "")
    if not tokens or len(tokens) > 120:
        return None
    pars = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "Q": 4, "T": 2, "A": 7, "Z": 0}
    x = y = x0 = y0 = 0.0
    xs, ys, i, cmd = [], [], 0, None
    try:
        while i < len(tokens):
            if re.match(r"[A-Za-z]", tokens[i]):
                cmd, i = tokens[i], i + 1
                if cmd in "Zz":
                    x, y = x0, y0
                    continue
            n = pars[cmd.upper()]
            v = [float(t) for t in tokens[i:i + n]]
            i += n
            rel = cmd.islower()
            if cmd.upper() == "H":
                x = v[0] + (x if rel else 0)
            elif cmd.upper() == "V":
                y = v[0] + (y if rel else 0)
            elif cmd.upper() == "A":
                x, y = v[5] + (x if rel else 0), v[6] + (y if rel else 0)
            else:
                for k in range(0, n, 2):
                    px, py = v[k] + (x if rel else 0), v[k + 1] + (y if rel else 0)
                    xs.append(px)
                    ys.append(py)
                x, y = v[n - 2] + (x if rel else 0), v[n - 1] + (y if rel else 0)
            if cmd.upper() == "M":
                x0, y0 = x, y
                cmd = "l" if rel else "L"
            xs.append(x)
            ys.append(y)
    except (KeyError, IndexError, ValueError, AttributeError, TypeError):
        return None
    return (min(xs), min(ys), max(xs), max(ys)) if xs else None


def _estilo(el, clave):
    m = re.search(rf"(?:^|;)\s*{clave}\s*:\s*([^;]+)", el.get("style", ""))
    return m.group(1).strip() if m else el.get(clave)


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


# ------------------------------------------------------------------------------------------------ recorrido
def _parse(svg: str):
    cuerpo = re.sub(r"<\?xml[^>]*\?>", "", svg)
    cuerpo = re.sub(r"&(?!(amp|lt|gt|quot|apos|#\d+|#x[0-9a-fA-F]+);)", "&amp;", cuerpo)
    try:
        return ET.fromstring(f'<svg xmlns="http://www.w3.org/2000/svg">{cuerpo}</svg>')
    except ET.ParseError:
        try:
            from lxml import etree
            return ET.fromstring(etree.tostring(etree.fromstring(
                f'<svg xmlns="http://www.w3.org/2000/svg">{cuerpo}</svg>'.encode(), etree.XMLParser(recover=True))))
        except Exception:  # noqa: BLE001
            return None


def _recorre(el, m, heredado, pila, textos, rects):
    """pila: lista de (grupo, afín) desde la raíz. Guarda textos (con su pila) y rects (con su padre)."""
    tag = _local(el.tag)
    if tag in SALTA or el.get("display") == "none" or _estilo(el, "display") == "none":
        return
    m = _mul(m, _transform(el.get("transform")))
    her = dict(heredado)
    for k in ("font-size", "font-weight", "letter-spacing", "text-anchor"):
        v = _estilo(el, k)
        if v is not None:
            her[k] = v
    if tag == "svg" and pila:   # svg anidado: x/y y viewBox
        vb = [float(x) for x in re.findall(r"-?[\d.]+", el.get("viewBox", ""))]
        w, h = _num(el.get("width"), 0), _num(el.get("height"), 0)
        sx = w / vb[2] if len(vb) == 4 and w and vb[2] else 1.0
        sy = h / vb[3] if len(vb) == 4 and h and vb[3] else sx
        m = _mul(m, (sx, 0, 0, sy, _num(el.get("x")) - (vb[0] * sx if vb else 0), _num(el.get("y")) - (vb[1] * sy if vb else 0)))
    if tag == "text":
        textos.append((el, m, her, list(pila)))
        return
    if tag in ("rect", "path"):
        # una caja posible para los textos: rect o path cerrado y relleno (etiqueta con pico, bocadillo), apuntada en su
        # grupo y en el de encima (la tarjeta suele ir en un <g filter> hermano del texto)
        relleno = (_estilo(el, "fill") or "black").strip()
        borde = (_estilo(el, "stroke") or "none").strip()
        opac = _num(_estilo(el, "opacity") or 1, 1) * _num(_estilo(el, "fill-opacity") or 1, 1)
        local = None
        if tag == "rect" and not (relleno == "none" and borde == "none") and opac > 0.05:
            w, h = _num(el.get("width")), _num(el.get("height"))
            if w > 0 and h > 0 and "%" not in str(el.get("width")):
                x, y = _num(el.get("x")), _num(el.get("y"))
                local = (x, y, x + w, y + h)
        elif tag == "path" and relleno != "none" and opac > 0.05 and re.search(r"[Zz]\s*$", el.get("d", "").strip()):
            local = _caja_path(el.get("d", ""))
        if local:
            caja = _caja(m, *local)
            for g, _ in pila[-2:]:
                rects.append((id(g), caja))
        return
    pila.append((el, m))
    for hijo in el:
        _recorre(hijo, m, her, pila, textos, rects)
    pila.pop()


def _lineas(el, her):
    """[(x, y, texto, tam, peso, esp, ancla)] de un <text>, con sus <tspan> colocados como líneas aparte."""
    tam = _num(her.get("font-size"), 0)
    peso = int(_num(her.get("font-weight"), 700) if str(her.get("font-weight", "")).strip()[:1].isdigit() else
               {"bold": 700, "normal": 400}.get(str(her.get("font-weight", "")).strip(), 700))
    esp = _num(her.get("letter-spacing"), 0)
    ancla = her.get("text-anchor", "start")
    x, y = _num(el.get("x")), _num(el.get("y"))
    hijos = [h for h in el if _local(h.tag) == "tspan"]
    if not hijos or not any(h.get("y") or h.get("dy") for h in hijos):
        texto = "".join(el.itertext()).strip()
        return [(x, y, texto, tam, peso, esp, ancla)] if texto and tam else []
    out = []
    for h in hijos:
        y = _num(h.get("y"), y) + _num(h.get("dy"), 0)
        hx = _num(h.get("x"), x)
        texto = "".join(h.itertext()).strip()
        htam = _num(_estilo(h, "font-size"), tam)
        if texto and htam:
            out.append((hx, y, texto, htam, peso, esp, _estilo(h, "text-anchor") or ancla))
    return out


# ------------------------------------------------------------------------------------------------ comprobación
def _escenas(spec_path: Path) -> tuple[dict, list[dict]]:
    spec = yaml.safe_load(spec_path.read_text(encoding="utf-8")) or {}
    escs = []
    for i, e in enumerate(spec.get("escenas") or [], 1):
        svg = e.get("svg")
        if e.get("svg_archivo"):
            p = spec_path.parent / e["svg_archivo"]
            svg = p.read_text(encoding="utf-8") if p.exists() else None
        if svg:
            camaras = [(float(c.get("x", 540)), float(c.get("y", 1060)), float(c.get("zoom", 1.0)))
                       for c in (e.get("camara") or [])] or [None]
            escs.append({"n": i, "svg": svg, "camaras": camaras})
    return spec, escs


def _pantalla(caja, cam):
    if cam is None:
        return caja
    x, y, z = cam
    return ((caja[0] - x) * z + 540, (caja[1] - y) * z + 1060, (caja[2] - x) * z + 540, (caja[3] - y) * z + 1060)


def revisar(spec_path: str | Path) -> list[str]:
    """Avisos de los rótulos de la pieza (lista vacía si todo cuadra)."""
    spec_path = Path(spec_path)
    spec, escs = _escenas(spec_path)
    formato = spec.get("formato", "explica")
    banda = SUB_EXPLICA if formato != "codi" else (int(spec.get("subs_y", 470)), int(spec.get("subs_y", 470)) + 84)
    hallazgos: dict[str, dict[tuple, set]] = {k: {} for k in ("caja", "borde", "subs", "mini", "pequeno")}

    def apunta(tipo, texto, extra, n):
        clave = (texto[:40], extra)
        hallazgos[tipo].setdefault(clave, set()).add(n)

    for esc in escs:
        raiz = _parse(esc["svg"])
        if raiz is None:
            continue
        textos, rects = [], []
        for hijo in raiz:
            _recorre(hijo, IDENT, {}, [], textos, rects)
        por_padre: dict = {}
        for padre, caja in rects:
            por_padre.setdefault(padre, []).append(caja)
        # recortes: un texto fuera del clipPath de alguno de sus grupos no se ve (las letras de ruido de las paletas)
        clips = {}
        for cp in raiz.iter():
            if _local(cp.tag) == "clipPath" and cp.get("id"):
                clips[cp.get("id")] = [(_num(r.get("x")), _num(r.get("y")), _num(r.get("x")) + _num(r.get("width")),
                                        _num(r.get("y")) + _num(r.get("height")))
                                       for r in cp if _local(r.tag) == "rect"]
        vistos = set()
        for el, m, her, pila in textos:
            for x, y, texto, tam, peso, esp, ancla in _lineas(el, her):
                w = ancho(texto, tam, peso, esp)
                x0 = x - (w / 2 if ancla == "middle" else w if ancla == "end" else 0)
                caja = _caja(m, x0, y - 0.74 * tam, x0 + w, y + 0.2 * tam)
                clave = (texto, round(caja[0]), round(caja[1]))
                if clave in vistos:   # capa de contorno de t(): la misma letra dos veces
                    continue
                vistos.add(clave)
                cx, cy = (caja[0] + caja[2]) / 2, (caja[1] + caja[3]) / 2
                if any(not any(r[0] <= cx <= r[2] and r[1] <= cy <= r[3] for r in (_caja(gm, *c) for c in rs))
                       for gm, rs in ((gm, clips.get(re.sub(r"^url\(#|\)$", "", g.get("clip-path", "")))) for g, gm in pila)
                       if rs):
                    continue
                tam_mundo = tam * _escala(m)
                # 1. su caja: el rect más pequeño, entre los hermanos de sus 3 grupos más cercanos, que contiene su centro
                cx, cy = (caja[0] + caja[2]) / 2, (caja[1] + caja[3]) / 2
                area_t = (caja[2] - caja[0]) * (caja[3] - caja[1])
                cands = [r for g, _ in pila[-3:] for r in por_padre.get(id(g), [])
                         if r[0] <= cx <= r[2] and r[1] <= cy <= r[3]
                         and area_t * 1.1 <= (r[2] - r[0]) * (r[3] - r[1]) <= ANCHO * ALTO * 0.4]
                if cands:
                    r = min(cands, key=lambda c: (c[2] - c[0]) * (c[3] - c[1]))
                    sobra = max(r[0] + 4 - caja[0], caja[2] - (r[2] - 4), r[1] - caja[1] - 2, caja[3] - r[3] - 2)
                    if sobra > 6:   # menos es la tolerancia de la medida (alto estimado, esquinas redondas)
                        apunta("caja", texto, f"{sobra:.0f} px de más", esc["n"])
                # 2-4. en pantalla. Borde y subtítulos, con la cámara en su ÚLTIMA parada (ahí se queda la escena y ahí
                # están los rótulos de ese plano; en la 1, también la primera: el gancho). El tamaño, el mayor con que
                # se ve en cualquier parada
                tam_max = 0.0
                paradas = esc["camaras"][-1:] + (esc["camaras"][:1] if esc["n"] == 1 and len(esc["camaras"]) > 1 else [])
                for cam in esc["camaras"]:
                    s = _pantalla(caja, cam)
                    dentro = s[2] > 0 and s[0] < ANCHO and s[3] > 0 and s[1] < ALTO
                    if not dentro:
                        continue
                    tam_px = tam_mundo * (cam[2] if cam else 1.0)
                    tam_max = max(tam_max, tam_px)
                    if cam not in paradas:
                        continue
                    if tam_px >= 30 and len(texto) >= 3 and (s[0] < -2 or s[2] > ANCHO + 2 or s[1] < -2 or s[3] > ALTO + 2):
                        apunta("borde", texto, "", esc["n"])
                    if s[1] < banda[1] and s[3] > banda[0]:
                        apunta("subs", texto, "", esc["n"])
                # 1-2 caracteres (días de un calendario, marcas de un eje) son dibujo, no texto que leer
                if len(texto) >= 3 and 0 < tam_max < 21.5:
                    apunta("mini", texto, f"{tam_max:.0f} px", esc["n"])
                elif len(texto) >= 3 and 21.5 <= tam_max < 29.5:
                    apunta("pequeno", texto, f"{tam_max:.0f} px", esc["n"])

    def lista(tipo):
        items = sorted(hallazgos[tipo].items(), key=lambda kv: min(kv[1]))
        ej = [f"«{t}»" + (f" {e}" if e else "") + f" (esc. {','.join(map(str, sorted(ns)))})" for (t, e), ns in items[:MAX_EJEMPLOS]]
        return len(items), ", ".join(ej) + (f" y {len(items) - MAX_EJEMPLOS} más" if len(items) > MAX_EJEMPLOS else "")

    avisos = []
    for tipo, frase in (("caja", "texto que se sale de su caja (usa ajusta)"),
                        ("borde", "texto cortado por el borde de la pantalla"),
                        ("subs", f"texto en la banda de subtítulos (y {banda[0]}-{banda[1]})"),
                        ("mini", "letra de menos de 22 px en pantalla"),
                        ("pequeno", "letra de 22-29 px (si hay que leerla, a 30 o más)")):
        n, ej = lista(tipo)
        if n:
            avisos.append(f"{frase}: {ej}")
    return avisos


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    for p in sys.argv[1:]:
        av = revisar(p)
        print(p, "\n  " + ("\n  ".join(av) if av else "rótulos: ninguno"))
