"""Formato CARRUSEL de Instagram: imágenes 1080x1350 (4:5) para guardar, como PLANTILLA (10-nov-2026, el autor).

el autor solo publicaba reels; quiere carruseles «para diferentes escenarios, para llegar a gente o a mis seguidores…
hazla chula para que la gente lo guarde». Hacer uno = rellenar un pieza.yaml pequeño y elegir fotos: aquí no se dibuja
nada por pieza. Manual: formats/CARRUSEL_SKILL.md. Primera pieza: madrid/m46_carrusel-museos-gratis.

Tres variantes (`tipo:`), mismo sistema de diseño (márgenes de 64 px, nada por debajo de 38 px, Bricolage + Inter):
  lista   portada + una por elemento (`items` con `slide: true`, por defecto todos) + LA CHULETA (todos los `items`,
          también los que no tienen diapositiva) + cierre. Museos gratis, puentes, festivos, planes.
  datos   portada + una cifra por diapositiva (`items` con `cifra`) + resumen (la chuleta) + cierre. una marca de finanzas, una marca de derecho.
  local   un sitio en fotos desde una pieza del formato `local` (`desde: <id>`): portada (su gancho), sus golpes con su
          foto y su texto, la ficha (dónde, metro, precio, nota) y el cierre.
Entre 6 y 10 diapositivas (Instagram por API: 10 como mucho), numeradas, con `alt` (texto alternativo) cada una.

Variación entre carruseles seguidos: el acento (`acento:`) y la composición de la portada (`portada.variante:` abajo |
arriba) salen distintos de los del carrusel anterior de la marca si no se fijan (`salida/_carrusel.json` los guarda).

Mascota FIJA en una diapositiva (portada y cierre): el muñeco del motor (mascotas/<nombre>.py + .js, el mismo SVG y
rig que en los vídeos) se pinta dentro del HTML de la diapositiva y se congela en un gesto con
`crearMascota(el).pose({x: 0, y: 0, t: 0.3, quieto: 1, centroX: 0, ...ex('<gesto>')})` (como scripts/probar_mascota.py
hoja). Ver `mascota_html`.

Fotos: las de la pieza (`fotos/…`, de scripts/fotos_lugares.py) o, en `local`, las de su pieza de origen. Pasan el filtro
técnico de `local` (nitidez del recorte visible ≥ NITIDEZ_MIN, ampliación ≤ AMPLIA_MAX) y el de contenido
(fotos_contenido: nadie de protagonista, sin dos iguales): si no, el render se PARA y dice cuál.

    scripts\\python-gpu.cmd scripts\\pieza.py previa <marca> <id>   # todas a 1x + hoja (~15 s)
    scripts\\python-gpu.cmd scripts\\pieza.py render <marca> <id>   # 2x → 1080x1350 + hoja + _publicar.json

Salida (piezas/<id>/salida/): carrusel/<id>_NN.png, <id>_hoja.png (hoja de contacto), <id>_publicar.json (lo que lee
scripts/publicar_infografia.py destino instagram-carrusel: `carrusel`, `alt`, `caption`), <id>_PUBLISH.txt,
_carrusel.json (acento, variante y gestos usados).
"""
from __future__ import annotations

import base64
import hashlib
import json
import re
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from typing import Any

import yaml

from engine.core.paths import brand_root, pieza_dir, repo_root, salida_pieza
from engine.production.html_render import esc_html, render_html_to_png

W, H = 1080, 1350
M = 64                      # margen en todas las diapositivas
MIN_PX = 38                 # ningún texto por debajo
MAX_SLIDES = 10
HERO = 800                  # alto de la foto en las diapositivas de elemento (56 %)
FONTS = repo_root() / "brands" / "_shared" / "fonts"
NITIDEZ_MIN_FACTOR = 1.0    # × local.NITIDEZ_MIN
CTA_GESTO = {"enviar": "movil", "guardar": "entradas", "seguir": "saluda", "comentar": "susurra", "palabra": "movil",
             "enlace": "senala"}
CTA_ICONO = {   # trazos de 24x24 (estilo de iconos de línea), para el cierre
    "enviar": '<path d="M22 2 11 13M22 2l-7 20-4-9-9-4 20-7z"/>',
    "guardar": '<path d="M19 21l-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"/>',
    "seguir": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M19 8v6M22 11h-6"/>',
    "comentar": '<path d="M21 11.5a8.4 8.4 0 0 1-9 8.4 9 9 0 0 1-4-.9L3 21l1.9-5A8.4 8.4 0 0 1 12 3a8.4 8.4 0 0 1 9 8.5z"/>',
}
# acentos que se alternan entre carruseles de una marca (el primero, el de su estilo)
ACENTOS = ["#2f5fd0", "#1f9e6e", "#e07a10", "#7b4bd6", "#d6336c"]


# ---------------------------------------------------------------- estilo
def _hex(c: str) -> tuple[int, int, int]:
    c = c.lstrip("#")
    return int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)


def _lum(c: str) -> float:
    def ch(v: int) -> float:
        v = v / 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = _hex(c)
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contraste(a: str, b: str) -> float:
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def estilo(nombre: str | None, marca: str) -> dict:
    """Paleta del carrusel desde los estilos de `explica` (o los de la marca): fondo, papel, tinta, texto, tenue, acento."""
    from engine.production.formats.explica import _estilo
    from engine.production.formats.infografia_temas import tema_de  # noqa: F401 (mismo origen de estilos)
    if not nombre:
        arte = yaml.safe_load((repo_root() / "brands" / "_shared" / "arte_marcas.yaml").read_text(encoding="utf-8")) or {}
        nombre = arte.get(marca, "madrid_crema")
    e = _estilo(nombre, marca)
    fondo = (re.findall(r"#[0-9a-fA-F]{6}", e["fondo"]) or ["#f6efe4"])[1 if "radial" in e["fondo"] else 0]
    v = e.get("vars") or {}
    oscuro = _lum(fondo) < 0.3
    return {"nombre": nombre, "fondo": fondo, "fondo_css": e["fondo"], "tinta": e.get("fuerte", "#111"),
            "texto": e.get("texto", "#333"), "tenue": v.get("tenue", "#8b8494"), "acento": e.get("acento", "#ef3340"),
            "papel": v.get("papel", "#ffffff"), "linea": v.get("linea", "#d6cab6"), "oscuro": oscuro}


def _sobre(color: str) -> str:
    """Color de texto que se lee sobre `color` (pastillas)."""
    # texto grande y en negrita: con 3:1 basta (WCAG), y el blanco sobre el rojo de Madrid se lee mejor que la tinta
    return "#ffffff" if contraste(color, "#ffffff") >= 3.0 else "#1d1b2e"


# ---------------------------------------------------------------- variación entre carruseles
def _anterior(marca: str, pid: str) -> dict:
    from engine.production.mascotas import portada
    for d in portada.anteriores(marca, pid, formato="carrusel"):
        reg = d / "salida" / "_carrusel.json"
        if reg.exists():
            try:
                return json.loads(reg.read_text(encoding="utf-8"))
            except Exception:  # noqa: BLE001
                return {}
    return {}


def variacion(spec: dict, marca: str, t: dict) -> tuple[str, str, dict]:
    """(acento, variante de portada, el anterior) distintos de los del carrusel anterior de la marca si no van fijados."""
    prev = _anterior(marca, spec["id"])
    opciones = [t["acento"]] + [a for a in ACENTOS if a.lower() != t["acento"].lower()]
    # que se lea sobre el fondo (pastillas y titulares)
    opciones = [a for a in opciones if contraste(a, t["fondo"]) >= 3.0] or [t["acento"]]
    acento = spec.get("acento")
    if not acento or acento == "auto":
        bajas = [a.lower() for a in opciones]
        pa = str(prev.get("acento", "")).lower()
        acento = opciones[(bajas.index(pa) + 1) % len(opciones)] if pa in bajas else opciones[0 if not prev else 1 % len(opciones)]
    var = (spec.get("portada") or {}).get("variante")
    if not var or var == "auto":
        var = "arriba" if prev.get("variante") == "abajo" else "abajo"
    return acento, var, prev


# ---------------------------------------------------------------- piezas comunes del HTML
@lru_cache(maxsize=1)
def _fuentes_css() -> str:
    def ff(nombre: str, archivo: str) -> str:
        b64 = base64.b64encode((FONTS / archivo).read_bytes()).decode()
        return f"@font-face{{font-family:'{nombre}';src:url(data:font/ttf;base64,{b64});font-weight:100 900}}"
    return ff("Bricolage", "BricolageGrotesque-Variable.ttf") + ff("Inter", "Inter-Variable.ttf")


def _css(t: dict, acento: str) -> str:
    return f"""{_fuentes_css()}
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:{W}px;height:{H}px;overflow:hidden;position:relative;background:{t['fondo_css']};
     font-family:'Inter',sans-serif;color:{t['texto']};-webkit-font-smoothing:antialiased}}
.tit{{font-family:'Bricolage',sans-serif;font-weight:800;letter-spacing:-.025em;line-height:.98;color:{t['tinta']}}}
.tit em{{font-style:normal;color:{acento}}}
em{{font-style:normal;font-weight:700;color:{t['tinta']}}}
.caps{{font-weight:700;letter-spacing:.14em;text-transform:uppercase;font-size:{MIN_PX}px}}
.pill{{display:inline-block;background:{acento};color:{_sobre(acento)};font-weight:800;border-radius:999px;
      padding:12px 32px 15px;font-size:50px;letter-spacing:-.01em;line-height:1.1}}
.pie{{position:absolute;left:{M}px;right:{M}px;bottom:{M - 14}px;display:flex;justify-content:space-between;
     align-items:baseline;font-size:{MIN_PX}px;color:{t['tenue']};font-weight:600}}
.pie b{{color:{t['tinta']};font-weight:800}}
"""


def _head(t: dict, acento: str, extra: str = "") -> str:
    from engine.production.mascotas import DEFS
    return (f'<!doctype html><html><head><meta charset="utf-8"><style>{_css(t, acento)}{extra}</style></head><body>'
            f'<svg width="0" height="0" style="position:absolute">{DEFS}</svg>')


def _tit(s: str) -> str:
    """*x* = color de acento (en los títulos; en las líneas, negrita); | = salto de línea."""
    return re.sub(r"\*(.+?)\*", r"<em>\1</em>", esc_html(s)).replace("|", "<br>")


def _plano(s: str) -> str:
    return re.sub(r"\*", "", str(s)).replace("|", " ")


def mascota_html(nombre: str, gesto: str, alto: int, *, espejo: bool = False) -> str:
    """La mascota del motor congelada en `gesto`, en una caja de `alto` px (los pies abajo, en el centro).

    El SVG y el rig son los de los vídeos (engine/production/mascotas/<nombre>.py/.js, contrato en capa.py): se crea con
    su constructor JS y se llama a `.pose()` una vez con la expresión. Va sin animación: la captura sale tal cual."""
    from engine.production.mascotas.capa import _mascota
    svg, js, ctor = _mascota(nombre, {})
    ancho = int(alto * 920 / 840)
    uid = "m" + hashlib.md5(f"{nombre}{gesto}{alto}".encode()).hexdigest()[:6]
    svg = svg.replace('class="mascota"', f'class="{uid}"', 1)
    flip = "transform:scaleX(-1);" if espejo else ""
    return (f'<svg viewBox="-460 -780 920 840" style="width:{ancho}px;height:{alto}px;display:block;overflow:visible;{flip}">{svg}</svg>'
            f"<script>{js}\n;{ctor}(document.querySelector('.{uid}')).pose({{x: 0, y: 0, t: 0.3, quieto: 1, centroX: 0, "
            f"...ex({json.dumps(gesto)})}});</script>")


def _data_uri(path: Path, lado: int = 2200) -> str:
    from PIL import Image, ImageOps
    im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    im.thumbnail((lado, lado))
    buf = BytesIO()
    im.save(buf, "JPEG", quality=90)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def _foto_css(f: dict) -> str:
    fx, fy = f.get("foco") or (0.5, 0.5)
    return f"background-image:url('{_data_uri(f['_ruta'])}');background-size:cover;background-position:{fx * 100:.1f}% {fy * 100:.1f}%"


# ---------------------------------------------------------------- fotos
def resolver_foto(f: Any, base: Path, registro: dict | None = None) -> dict:
    """'fotos/x.jpg' o {foto: 'fotos/x.jpg', foco: [x, y]} → {_ruta, foco, autor}. Sin `foco`, el de _fotos.json."""
    d = f if isinstance(f, dict) else {"foto": f}
    if "_ruta" in d:
        return d
    p = Path(d["foto"])
    p = p if p.is_absolute() else (base / p if (base / p).exists() else repo_root() / p)
    if not p.exists():
        raise FileNotFoundError(f"foto no encontrada: {d['foto']}")
    reg = (registro or {}).get(p.name) or {}
    return {**d, "_ruta": p, "foco": d.get("foco") or reg.get("foco") or [0.5, 0.5], "autor": d.get("autor") or reg.get("autor"),
            "lugar": reg.get("lugar")}


def _recorte(im: Any, bw: int, bh: int, foco: tuple[float, float]) -> Any:
    """Lo que se ve de la foto en una caja bw×bh con background-size:cover y background-position foco% (como el CSS)."""
    w, h = im.size
    s = max(bw / w, bh / h)
    cw, ch = bw / s, bh / s
    x0, y0 = (w - cw) * foco[0], (h - ch) * foco[1]
    return im.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch)))


def calidad(f: dict, bw: int, bh: int) -> dict:
    """Nitidez (p75 del laplaciano por bloques, la medida de formats/local) y ampliación de lo que se ve en la caja."""
    import numpy as np
    from PIL import Image
    from engine.production.formats.local import AMPLIA_MAX, NITIDEZ_MIN
    im = Image.open(f["_ruta"]).convert("L")
    w, h = im.size
    amp = round(max(bw / w, bh / h), 2)
    rec = _recorte(im, bw, bh, tuple(f.get("foco") or (0.5, 0.5)))
    # misma escala que local (el recorte de 1080 px de ancho a 576)
    rec = rec.resize((576, max(128, int(576 * bh / bw))), Image.BILINEAR)
    a = np.asarray(rec, dtype=np.float32)
    lap = a[1:-1, :-2] + a[1:-1, 2:] + a[:-2, 1:-1] + a[2:, 1:-1] - 4 * a[1:-1, 1:-1]
    bl = [lap[i:i + 128, j:j + 128].var() for i in range(0, lap.shape[0] - 127, 128)
          for j in range(0, lap.shape[1] - 127, 128)]
    nit = round(float(np.percentile(bl, 75)), 1)
    razones = []
    if amp > AMPLIA_MAX:
        razones.append(f"se amplía {amp:.2f}× (máx. {AMPLIA_MAX})")
    if nit < NITIDEZ_MIN * NITIDEZ_MIN_FACTOR:
        razones.append(f"nitidez {nit:.0f} (mín. {NITIDEZ_MIN}): borrosa")
    return {"nitidez": nit, "ampliacion": amp, "ok": not razones, "razon": "; ".join(razones) or "ok"}


def comprobar_fotos(usos: list[tuple[str, dict, int, int]], dir_cache: Path) -> tuple[list[str], list[str]]:
    """(paradas, avisos). `usos` = [(diapositiva, foto, ancho, alto de su caja)]. Técnico (local) + contenido
    (fotos_contenido: persona de protagonista, dos iguales)."""
    paradas, avisos = [], []
    for nombre, f, bw, bh in usos:
        c = calidad(f, bw, bh)
        f["_calidad"] = c
        if not c["ok"]:
            paradas.append(f"{nombre}: {f['_ruta'].name} {c['razon']}")
    try:
        from engine.production import fotos_contenido as fc
        dir_cache.mkdir(parents=True, exist_ok=True)
        cache = fc.cargar_cache(dir_cache)
        vistos: list[tuple[str, dict]] = []
        for nombre, f, _, _ in usos:
            d = fc.analizar(f["_ruta"], tuple(f.get("foco") or (0.5, 0.5)), cache=cache)
            if d.get("persona_max", 0) >= fc.PERSONA_AREA:
                paradas.append(f"{nombre}: {f['_ruta'].name} persona de protagonista")
            for otro, d2 in vistos:
                if otro.split(" ")[0] != nombre.split(" ")[0] and fc.similitud(d, d2) >= 0.90 and f["_ruta"].name != d2.get("_nombre"):
                    avisos.append(f"{nombre} y {otro}: fotos casi iguales")
            vistos.append((nombre, {**d, "_nombre": f["_ruta"].name}))
        fc.guardar_cache(dir_cache, cache)
    except Exception as e:  # noqa: BLE001 — sin los modelos, solo el filtro técnico
        avisos.append(f"filtro de contenido no disponible ({str(e)[:90]})")
    return paradas, avisos


# ---------------------------------------------------------------- diapositivas
def slide_portada(spec: dict, t: dict, acento: str, var: str, masc: dict | None, foto: dict | None) -> str:
    p = spec["portada"]
    tit_px = int(p.get("tam", 104))
    gesto = (masc or {}).get("portada")
    mas_alto = 440
    if foto is None:   # sin foto (una marca de finanzas, una marca de derecho: no hay foto de «el paro»): portada de papel, título enorme y mascota grande
        r, g, b = _hex(acento)
        return (_head(t, acento) +
                f'<div style="position:absolute;right:-260px;top:-240px;width:860px;height:860px;border-radius:50%;'
                f'background:rgba({r},{g},{b},.12)"></div>'
                f'<div style="position:absolute;left:{M}px;right:{M}px;top:{M + 8}px">'
                f'<div class="caps" style="color:{acento}">{esc_html(" · ".join(x for x in (spec.get("marca_texto"), p.get("etiqueta")) if x))}</div>'
                f'<h1 class="tit" style="font-size:{tit_px}px;margin-top:26px">{_tit(p["titulo"])}</h1>'
                f'<div style="font-size:48px;line-height:1.2;font-weight:600;margin-top:30px;color:{t["texto"]};max-width:900px">'
                f'{esc_html(p["sub"])}</div></div>'
                + (f'<div style="position:absolute;left:{M - 30}px;bottom:{M - 14}px">'
                   f'{mascota_html(masc["nombre"], gesto or "senalaArriba", int(p.get("mascota_alto", 560)))}</div>' if masc else "")
                + f'<div class="caps" style="position:absolute;right:{M}px;bottom:{M}px;color:{acento}">Desliza →</div></body></html>')
    if var == "arriba":   # título arriba sobre un velo del color del fondo; mascota abajo a la izquierda, señala arriba
        r, g, b = _hex(t["fondo"])
        velo = (f"linear-gradient(180deg,rgba({r},{g},{b},.97) 0%,rgba({r},{g},{b},.93) 34%,rgba({r},{g},{b},0) 58%),"
                f"linear-gradient(0deg,rgba(0,0,0,.55) 0%,rgba(0,0,0,0) 22%)")
        tinta, sub_c = t["tinta"], t["texto"]
        bloque = (f'<div style="position:absolute;left:{M}px;right:{M}px;top:{M + 8}px">'
                  f'<div class="caps" style="color:{acento}">{esc_html(" · ".join(x for x in (spec.get("marca_texto"), p.get("etiqueta")) if x))}</div>'
                  f'<h1 class="tit" style="font-size:{tit_px}px;margin-top:18px;color:{tinta}">{_tit(p["titulo"])}</h1>'
                  f'<div style="font-size:48px;line-height:1.2;font-weight:600;margin-top:22px;color:{sub_c};max-width:900px">'
                  f'{esc_html(p["sub"])}</div></div>')
        masc_html = (f'<div style="position:absolute;left:{M - 30}px;bottom:{M - 14}px">'
                     f'{mascota_html(masc["nombre"], gesto or "senalaArriba", mas_alto)}</div>') if masc else ""
        desliza = (f'<div class="caps" style="position:absolute;right:{M}px;bottom:{M}px;color:#fff;'
                   f'text-shadow:0 2px 14px rgba(0,0,0,.6)">Desliza →</div>')
        marca = ""
    else:   # «abajo»: velo de tinta abajo, título en blanco a todo el ancho, mascota a la derecha señalándolo
        r, g, b = _hex(t["tinta"] if not t["oscuro"] else "#000000")
        velo = (f"linear-gradient(180deg,rgba({r},{g},{b},.45) 0%,rgba({r},{g},{b},0) 14%,rgba({r},{g},{b},0) 24%,"
                f"rgba({r},{g},{b},.62) 44%,rgba({r},{g},{b},.86) 62%,rgba({r},{g},{b},.96) 100%)")
        bloque = (f'<div style="position:absolute;left:{M}px;right:{M}px;bottom:{M}px">'
                  f'<h1 class="tit" style="font-size:{tit_px}px;color:#fff;text-shadow:0 4px 30px rgba(0,0,0,.35)">{_tit(p["titulo"])}</h1>'
                  f'<div style="display:flex;align-items:flex-end;justify-content:space-between;margin-top:6px">'
                  f'<div style="flex:1;padding-bottom:6px"><div style="font-size:48px;line-height:1.2;font-weight:600;color:#fff;'
                  f'max-width:560px">{esc_html(p["sub"])}</div>'
                  f'<div class="caps" style="margin-top:34px;color:rgba(255,255,255,.82)">Desliza →</div></div>'
                  + (f'<div style="margin-right:-40px;margin-bottom:-{M - 14}px">'
                     f'{mascota_html(masc["nombre"], gesto or "senalaArribaIzq", mas_alto)}</div>' if masc else "")
                  + "</div></div>")
        masc_html, desliza = "", ""
        marca = (f'<div class="caps" style="position:absolute;left:{M}px;top:{M}px;color:#fff;letter-spacing:.08em;'
                 f'text-transform:none;text-shadow:0 2px 12px rgba(0,0,0,.5)">{esc_html(spec.get("marca_texto", ""))}</div>')
    return (_head(t, acento) + f'<div style="position:absolute;inset:0;{_foto_css(foto)}"></div>'
            f'<div style="position:absolute;inset:0;background:{velo}"></div>{marca}{bloque}{masc_html}{desliza}</body></html>')


def slide_item(spec: dict, t: dict, acento: str, it: dict, n: int, total: int) -> str:
    r, g, b = _hex(t["fondo"])
    hero = int(it.get("hero") or (HERO if it.get("dato") or it.get("linea") else 1010))   # solo titular: más foto
    nombre_px = int(it.get("tam", 92 if len(_plano(it["nombre"])) <= 16 else 80 if len(_plano(it["nombre"])) <= 20 else 68))
    etq = f'<div class="caps" style="color:{acento};margin-bottom:14px">{esc_html(it["etiqueta"])}</div>' if it.get("etiqueta") else ""
    linea = (f'<div style="font-size:46px;line-height:1.22;font-weight:500;margin-top:30px;color:{t["texto"]}">'
             f'{_tit(it["linea"])}</div>') if it.get("linea") else ""
    return (_head(t, acento) +
            f'<div style="position:absolute;left:0;right:0;top:0;height:{hero}px;{_foto_css(it["_foto"])}"></div>'
            f'<div style="position:absolute;left:0;right:0;top:{hero - 200}px;height:201px;'
            f'background:linear-gradient(180deg,rgba({r},{g},{b},0),rgba({r},{g},{b},1))"></div>'
            f'<div style="position:absolute;left:0;right:0;top:0;height:220px;background:linear-gradient(180deg,rgba(0,0,0,.42),rgba(0,0,0,0))"></div>'
            f'<div class="tit" style="position:absolute;left:{M}px;top:{M - 10}px;font-size:120px;color:#fff;'
            f'text-shadow:0 4px 26px rgba(0,0,0,.45)">{n:02d}</div>'
            f'<div style="position:absolute;left:{M}px;right:{M}px;top:{hero - 64}px">{etq}'
            f'<div class="tit" style="font-size:{nombre_px}px">{_tit(it["nombre"])}</div>'
            + (f'<div style="margin-top:26px"><span class="pill">{esc_html(it["dato"])}</span></div>' if it.get("dato") else "")
            + f'{linea}</div>'
            f'<div class="pie"><b>{esc_html(spec.get("marca_texto", ""))}</b><span>{n}/{total}</span></div></body></html>')


FESTIVO = "#ef5b5b"          # rojo de calendario (los «pides» van en el acento)
DIAS_SEM = ["L", "M", "X", "J", "V", "S", "D"]
MESES_CORTOS = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def _calendario(cal: dict, t: dict, acento: str) -> str:
    """Semanas de lunes a domingo alrededor de un puente (el autor, 12-nov-2026: «el calendario en vez de tabla»).
    `cal: {libre: [desde, hasta], festivos: {fecha: nombre}, pides: [fechas]}` (fechas AAAA-MM-DD). Festivo en rojo,
    lo que se pide en el acento, el finde libre en tinta suave y lo de fuera del puente apagado. Debajo, la leyenda y
    el nombre de cada festivo."""
    from datetime import date, timedelta
    d0, d1 = (date.fromisoformat(str(x)) for x in cal["libre"])
    fest = {date.fromisoformat(str(k)): v for k, v in (cal.get("festivos") or {}).items()}
    pides = {date.fromisoformat(str(x)) for x in cal.get("pides") or []}
    ini = d0 - timedelta(days=d0.weekday())
    fin = d1 + timedelta(days=6 - d1.weekday())
    tr, tg, tb = _hex(t["tinta"])
    celda_h = int(cal.get("alto", 118))
    cab = "".join(f'<div style="text-align:center;font-size:{MIN_PX}px;font-weight:700;color:{t["tenue"]}">{d}</div>'
                  for d in DIAS_SEM)
    celdas, d = [], ini
    while d <= fin:
        dentro = d0 <= d <= d1
        if d in fest:
            fondo, color = FESTIVO, "#ffffff"
        elif d in pides:
            fondo, color = acento, _sobre(acento)
        elif dentro:
            fondo, color = f"rgba({tr},{tg},{tb},.16)", t["tinta"]
        else:
            fondo, color = "transparent", t["tenue"]
        mes = (f'<div style="font-size:{MIN_PX}px;font-weight:700;line-height:1;margin-top:2px;opacity:.85">'
               f'{MESES_CORTOS[d.month - 1]}</div>') if d.day == 1 or d == ini else ""
        borde = f"border:3px solid rgba({tr},{tg},{tb},.10);" if not dentro else ""
        celdas.append(f'<div style="height:{celda_h}px;border-radius:18px;background:{fondo};{borde}display:flex;'
                      f'flex-direction:column;align-items:center;justify-content:center;color:{color};'
                      f'{"opacity:.55;" if not dentro else ""}">'
                      f'<div class="tit" style="font-size:60px;color:{color};line-height:1">{d.day}</div>{mes}</div>')
        d += timedelta(days=1)
    rejilla = (f'<div style="display:grid;grid-template-columns:repeat(7,1fr);gap:10px;margin-top:34px">{cab}'
               + "".join(celdas) + "</div>")

    def chip(color: str, texto: str) -> str:
        return (f'<span style="display:inline-flex;align-items:center;gap:12px;margin-right:30px">'
                f'<span style="width:34px;height:34px;border-radius:9px;background:{color}"></span>'
                f'<span style="font-size:{MIN_PX + 2}px;font-weight:700;color:{t["tinta"]}">{texto}</span></span>')
    ley = (chip(FESTIVO, "festivo") + (chip(acento, "lo pides") if pides else "")
           + chip(f"rgba({tr},{tg},{tb},.16)", "finde"))
    nombres = " · ".join(f"{k.day} {MESES_CORTOS[k.month - 1]} {v}" for k, v in sorted(fest.items()))
    return (rejilla + f'<div style="margin-top:24px;display:flex;flex-wrap:wrap">{ley}</div>'
            + (f'<div style="font-size:{MIN_PX + 2}px;font-weight:600;color:{FESTIVO};margin-top:16px">{esc_html(nombres)}</div>'
               if nombres else ""))


def slide_cifra(spec: dict, t: dict, acento: str, it: dict, n: int, total: int, maximo: float | None) -> str:
    """`datos`: la cifra en grande, qué es, la línea y, si hay `valor`, una barra comparada con el máximo (`maximo` del
    elemento, p. ej. 100 en porcentajes; si no, el mayor `valor`). `tabla: {cabecera: [a, b], filas: [[a, b], …]}` pinta
    una tabla bajo el nombre (la escala de días del paro) y sube el bloque arriba."""
    foto = (f'<div style="position:absolute;left:0;right:0;top:0;height:470px;{_foto_css(it["_foto"])}"></div>'
            if it.get("_foto") else "")
    tb = it.get("tabla")
    larga = bool(tb) and len(tb["filas"]) > 6
    pos = ("top:540px" if it.get("_foto") else f"top:{M + 8}px" if larga
           else "top:47%;transform:translateY(-50%)")   # sin foto, centrada (una tabla larga, arriba)
    sin_foto = not it.get("_foto")
    maximo = float(it["maximo"]) if it.get("maximo") else maximo
    tabla = ""
    if tb:
        filas = tb["filas"]
        fh = int(tb.get("alto_fila", 58 if larga else 84))
        fpx = 42 if larga else 50   # pocas filas: más grandes
        tr, tg, tbb = _hex(t["tinta"])
        cab = tb.get("cabecera")
        tabla = (f'<div style="margin-top:30px;margin-left:-20px;margin-right:-20px">'
                 + (f'<div style="display:flex;justify-content:space-between;padding:0 20px 10px;font-size:{MIN_PX}px;'
                    f'font-weight:700;color:{t["tenue"]}"><span>{esc_html(cab[0])}</span><span>{esc_html(cab[1])}</span></div>' if cab else "")
                 + "".join(
                     f'<div style="display:flex;justify-content:space-between;align-items:center;height:{fh}px;padding:0 20px;'
                     f'border-radius:12px;{"background:rgba(%d,%d,%d,.055);" % (tr, tg, tbb) if k % 2 == 0 else ""}'
                     f'{"color:%s;" % acento if k in (tb.get("destaca") or []) else "color:%s;" % t["tinta"]}">'
                     f'<span style="font-size:{fpx}px;font-weight:600">{esc_html(a)}</span>'
                     f'<span style="font-size:{fpx}px;font-weight:800">{esc_html(b_)}</span></div>'
                     for k, (a, b_) in enumerate(filas))
                 + "</div>")
    if it.get("calendario"):
        tabla = _calendario(it["calendario"], t, acento)
    barra = ""
    if maximo and it.get("valor") is not None:
        pct = max(4.0, 100 * float(it["valor"]) / maximo)
        barra = (f'<div style="margin-top:44px;height:34px;border-radius:999px;background:{t["linea"]};overflow:hidden">'
                 f'<div style="height:100%;width:{pct:.1f}%;background:{acento};border-radius:999px"></div></div>')
    fuente = (f'<div style="font-size:{MIN_PX}px;color:{t["tenue"]};margin-top:30px;font-weight:500">Fuente: '
              f'{esc_html(it["fuente_corta"])}</div>') if it.get("fuente_corta") else ""
    return (_head(t, acento) + foto +
            f'<div style="position:absolute;left:{M}px;right:{M}px;{pos}">'
            + (f'<div class="caps" style="color:{acento}">{esc_html(it["etiqueta"])}</div>' if it.get("etiqueta") else "")
            + f'<div class="tit" style="font-size:{int(it.get("tam", 230 if sin_foto and not larga else 190))}px;color:{acento};margin-top:10px">{esc_html(it["cifra"])}</div>'
            f'<div class="tit" style="font-size:{int(it.get("tam_nombre", 72 if sin_foto else 64))}px;margin-top:18px">{_tit(it["nombre"])}</div>{barra}{tabla}'
            + (f'<div style="font-size:{46 if sin_foto else 42}px;line-height:1.22;font-weight:500;margin-top:30px">{_tit(it["linea"])}</div>' if it.get("linea") else "")
            + f'{fuente}</div><div class="pie"><b>{esc_html(spec.get("marca_texto", ""))}</b><span>{n}/{total}</span></div></body></html>')


def slide_chuleta(spec: dict, t: dict, acento: str, filas: list[dict]) -> str:
    """LA CHULETA: todos los elementos y su dato en una tabla limpia (lo que se guarda o se captura)."""
    ch = spec.get("chuleta") or {}
    n = len(filas)
    # pocas filas: más altas y con letra más grande (que no quede media diapositiva vacía)
    fila_h = int(ch.get("alto_fila", max(64, min(124, (H - 520) // max(n, 1)))))
    f_nom, f_val = (52, 48) if fila_h >= 100 else (41, MIN_PX + 1)
    tr, tg, tb = _hex(t["tinta"])
    filas_html = "".join(
        f'<div style="display:flex;align-items:center;justify-content:space-between;gap:28px;height:{fila_h}px;'
        f'padding:0 22px;border-radius:16px;{"background:rgba(%d,%d,%d,.055);" % (tr, tg, tb) if k % 2 == 0 else ""}">'
        f'<div style="display:flex;align-items:center;gap:18px;min-width:0">'
        f'<span style="width:16px;height:16px;border-radius:50%;flex:0 0 16px;background:{f.get("color") or acento}"></span>'
        f'<span style="font-size:{f_nom}px;font-weight:800;color:{t["tinta"]};white-space:nowrap;letter-spacing:-.01em">{esc_html(f["corto"])}</span></div>'
        f'<span style="font-size:{f_val}px;font-weight:600;color:{t["texto"]};white-space:nowrap;'
        f'">{esc_html(f["valor"])}</span></div>'
        for k, f in enumerate(filas))
    nota = (f'<div style="font-size:{MIN_PX}px;line-height:1.25;color:{t["tenue"]};font-weight:500;margin-top:22px">'
            f'{esc_html(ch["nota"])}</div>') if ch.get("nota") else ""
    return (_head(t, acento) +
            f'<div style="position:absolute;left:{M}px;right:{M}px;top:{M}px">'
            f'<div style="display:flex;justify-content:space-between;align-items:baseline">'
            f'<div class="caps" style="color:{acento}">{esc_html(ch.get("etiqueta", "La chuleta"))}</div>'
            f'<div class="caps" style="color:{t["tenue"]};letter-spacing:.04em;text-transform:none">Guárdala ↓</div></div>'
            f'<div class="tit" style="font-size:{int(ch.get("tam", 76))}px;margin-top:14px">{_tit(ch.get("titulo", _plano(spec["portada"]["titulo"])))}</div>'
            + (f'<div style="font-size:42px;font-weight:600;margin-top:12px;color:{t["texto"]}">{esc_html(ch["sub"])}</div>' if ch.get("sub") else "")
            + f'<div style="margin-top:30px;margin-left:-22px;margin-right:-22px">{filas_html}</div>{nota}</div>'
            f'<div class="pie"><b>{esc_html(spec.get("marca_texto", ""))}</b><span>{esc_html(ch.get("pie", ""))}</span></div></body></html>')


def slide_ficha(spec: dict, t: dict, acento: str, ficha: list[tuple[str, str]], foto: dict | None, n: int, total: int) -> str:
    """`local`: la ficha del sitio (dónde, metro, precio, nota) bajo una foto."""
    r, g, b = _hex(t["fondo"])
    fa = int(spec.get("ficha_alto_foto", 700))   # alto de la foto: menos si la ficha tiene muchas filas
    # valores con *x* (negrita) y | (salto)
    filas = "".join(f'<div style="display:flex;gap:24px;padding:16px 0;border-top:2px solid {t["linea"]}">'
                    f'<span class="caps" style="color:{acento};flex:0 0 210px;padding-top:4px">{esc_html(k)}</span>'
                    f'<span style="font-size:44px;font-weight:700;color:{t["tinta"]};line-height:1.15">{_tit(v)}</span></div>'
                    for k, v in ficha)
    return (_head(t, acento) +
            (f'<div style="position:absolute;left:0;right:0;top:0;height:{fa}px;{_foto_css(foto)}"></div>'
             f'<div style="position:absolute;left:0;right:0;top:{fa - 200}px;height:201px;'
             f'background:linear-gradient(180deg,rgba({r},{g},{b},0),rgba({r},{g},{b},1))"></div>' if foto else "")
            + f'<div style="position:absolute;left:{M}px;right:{M}px;top:{fa - 60 if foto else M}px">'
            f'<div class="tit" style="font-size:80px;margin-bottom:26px">{_tit(spec.get("ficha_titulo", spec.get("_nombre", "")))}</div>{filas}</div>'
            f'<div class="pie"><b>{esc_html(spec.get("marca_texto", ""))}</b><span></span></div></body></html>')


def slide_cierre(spec: dict, t: dict, acento: str, masc: dict | None, cta: dict) -> str:
    c = spec.get("cierre") or {}
    icono = CTA_ICONO.get(cta["tipo"], CTA_ICONO["guardar"])
    gesto = (masc or {}).get("cierre") or CTA_GESTO.get(cta["tipo"], "contento")
    r, g, b = _hex(acento)
    mas = c.get("mas") or f"Más en {spec.get('cuenta', '')}"
    return (_head(t, acento) +
            f'<div style="position:absolute;right:-220px;bottom:-260px;width:900px;height:900px;border-radius:50%;'
            f'background:rgba({r},{g},{b},.13)"></div>'
            f'<div style="position:absolute;left:{M}px;right:{M}px;top:{M + 40}px">'
            f'<svg viewBox="0 0 24 24" width="96" height="96" fill="none" stroke="{acento}" stroke-width="2.1" '
            f'stroke-linecap="round" stroke-linejoin="round">{icono}</svg>'
            f'<div class="tit" style="font-size:{int(c.get("tam", 84))}px;margin-top:34px">{_tit(cta["texto"])}</div>'
            f'<div style="font-size:48px;font-weight:700;margin-top:40px;color:{acento}">{esc_html(mas)}</div></div>'
            + (f'<div style="position:absolute;right:{M - 50}px;bottom:{M - 20}px">{mascota_html(masc["nombre"], gesto, 600)}</div>' if masc else "")
            + f'<div class="pie" style="right:auto"><b>{esc_html(spec.get("cuenta", ""))}</b></div></body></html>')


# ---------------------------------------------------------------- de la pieza a las diapositivas
def _cta(spec: dict, marca: str) -> dict:
    cta = spec.get("cta") or {}
    if not cta.get("tipo") or not cta.get("texto"):
        raise ValueError("falta `cta: {tipo, texto}` (el tipo, el que diga `scripts/cta.py siguiente <marca>`)")
    cfg = yaml.safe_load((repo_root() / "engine" / "production" / "formats" / "ctas.yaml").read_text(encoding="utf-8"))
    if cta["tipo"] not in (cfg.get("permitidos") or {}).get(marca, cfg.get("orden", [])):
        raise ValueError(f"cta.tipo «{cta['tipo']}» no permitido en {marca} (formats/ctas.yaml)")
    return cta


def _registro(base: Path) -> dict:
    pj = base / "fotos" / "_fotos.json"
    return json.loads(pj.read_text(encoding="utf-8")) if pj.exists() else {}


def _desde_local(spec: dict, marca: str) -> dict:
    """tipo `local`: rellena portada, items y ficha desde la pieza `local` de origen (sus fotos y sus datos)."""
    from engine.production.formats import local as lo
    orig_dir = pieza_dir(marca, spec["desde"])
    o = yaml.safe_load((orig_dir / "pieza.yaml").read_text(encoding="utf-8"))
    fotos = lo.fotos_maps_local(o, salida_pieza(marca, spec["desde"]))

    def foto(media: Any) -> dict:
        m = media[0] if isinstance(media, list) else media
        r = lo._resolver_medio(m, fotos, orig_dir)
        reg = fotos[int(r["_n"])] if r.get("_n") is not None else {}
        return {"_ruta": r["_ruta"], "foco": list(r.get("foco") or r.get("_foco_auto") or (0.5, 0.5)),
                "autor": reg.get("autor"), "_n": r.get("_n")}

    def foto_spec(f: Any) -> Any:
        """En `local`, `foto: 3` o `{foto: 3, foco: [x, y]}` = el número de la hoja de fotos de la pieza de origen."""
        if isinstance(f, (int, list)) or (isinstance(f, dict) and isinstance(f.get("foto"), int)):
            return foto(f)
        return f
    fd = lo._ficha_datos(o)
    spec.setdefault("portada", {})
    p = spec["portada"]
    p.setdefault("titulo", o["gancho"]["texto"])
    p.setdefault("sub", " · ".join(x for x in (fd["nombre"], fd["etiqueta"]) if x))
    p["foto"] = foto_spec(p["foto"]) if "foto" in p else foto(o["gancho"]["media"])
    golpes = spec.get("items") or [{"nombre": g["texto"], "dato": "", "_media": g["media"]} for g in o["golpes"]]
    items = []
    for k, g in enumerate(golpes):
        og = o["golpes"][k] if k < len(o["golpes"]) else {}
        it = {**g}
        it.setdefault("nombre", og.get("texto", ""))
        it["foto"] = foto_spec(it["foto"]) if "foto" in it else foto(it.pop("_media", None) or og.get("media"))
        it.pop("_media", None)
        items.append(it)
    spec["items"] = items
    spec["_nombre"] = fd["nombre"]
    spec.setdefault("ficha_titulo", fd["nombre"])
    if spec.get("ficha_filas"):   # la ficha a mano: [[clave, valor], …] (`ficha:` ya es la del panel)
        ficha = [tuple(x) if isinstance(x, (list, tuple)) else next(iter(x.items())) for x in spec["ficha_filas"]]
    else:
        ficha = [("Dónde", o.get("direccion"))]
        ficha += [("Metro", fd["metro"])] if fd.get("metro") else []
        ficha += [("Precio", fd["precio"])] if fd.get("precio") else []
        if fd.get("nota"):
            ficha += [("Google", f"{fd['nota']} ★" + (f" · {fd['resenas']} reseñas" if fd.get("resenas") else ""))]
    spec["_ficha"] = [(k, v) for k, v in ficha if v]
    if "ficha_foto" in spec:
        spec["_ficha_foto"] = foto_spec(spec["ficha_foto"]) if spec["ficha_foto"] is not None else None
    else:
        spec["_ficha_foto"] = foto(o["donde"]["media"]) if o.get("donde", {}).get("media") is not None else None
    if not spec.get("cta") and o.get("cta"):
        c = dict(o["cta"])
        if len(str(c.get("texto", "")).split()) < 3 and c.get("voz"):
            c["texto"] = c["voz"]
        spec["cta"] = c
    return spec


def _alt(s: str) -> str:
    return re.sub(r"\s+", " ", _plano(s)).strip()


def plan(spec: dict, marca: str) -> list[dict]:
    """Lista ordenada de diapositivas: {tipo, html-args, alt, fotos usadas}. Comprueba número, textos y cta."""
    tipo = spec.get("tipo", "lista")
    if tipo not in ("lista", "datos", "local"):
        raise ValueError(f"tipo «{tipo}»: lista | datos | local")
    base = pieza_dir(marca, spec["id"])
    if tipo == "local":
        spec = _desde_local(spec, marca)
    reg = _registro(base)
    cta = _cta(spec, marca)
    p = spec["portada"]
    if len(_plano(p["titulo"]).split()) > 7:
        raise ValueError(f"portada.titulo con más de 7 palabras: «{_plano(p['titulo'])}»")
    items = spec["items"]
    con_slide = [it for it in items if it.get("slide", True)]
    extra = 1 if tipo == "local" else 0   # la ficha
    total_slides = 1 + len(con_slide) + (0 if tipo == "local" else 1) + extra + 1
    if not 6 <= total_slides <= MAX_SLIDES:
        raise ValueError(f"{total_slides} diapositivas: tienen que ser de 6 a {MAX_SLIDES} (quita elementos con `slide: false`, "
                         "que siguen saliendo en la chuleta)")
    slides: list[dict] = []
    # sin `portada.foto` (datos sin foto que valga): portada de papel con la mascota grande
    pf = resolver_foto(p["foto"], base, reg) if p.get("foto") else None
    slides.append({"k": "portada", "foto": pf, "caja": (W, H),
                   "alt": p.get("alt") or f"{_alt(p['titulo'])}. {_alt(p['sub'])}."
                   + (f" Foto: {pf['lugar']}." if pf and pf.get("lugar") else "")})
    n_tot = len(con_slide)   # el contador cuenta las diapositivas de elemento que hay, no los de la chuleta (10-nov-2026)
    maximo = max((float(it["valor"]) for it in items if it.get("valor") is not None), default=None)
    for it in items:
        if it.get("foto") is not None:
            it["_foto"] = resolver_foto(it["foto"], base, reg)
    # el número de cada diapositiva cuenta solo las que tienen diapositiva (los `slide: false` pueden ir en medio)
    for k, it in enumerate(con_slide, 1):
        if tipo == "datos":
            slides.append({"k": "cifra", "it": it, "n": k, "total": n_tot, "maximo": maximo,
                           "foto": it.get("_foto"), "caja": (W, 470),
                           "alt": it.get("alt") or f"{k} de {n_tot}. {_alt(it['cifra'])}: {_alt(it['nombre'])}. {_alt(it.get('linea', ''))}"
                           + (" " + "; ".join(f"{a}: {b}" for a, b in it["tabla"]["filas"]) + "." if it.get("tabla") else "")})
        else:
            if not it.get("_foto"):
                raise ValueError(f"«{_plano(it['nombre'])}» sin foto (o `slide: false`)")
            slides.append({"k": "item", "it": it, "n": k, "total": n_tot, "foto": it["_foto"], "caja": (W, int(it.get("hero") or (HERO if it.get("dato") or it.get("linea") else 1010))),
                           "alt": it.get("alt") or f"{k} de {n_tot}. {_alt(it['nombre'])}"
                           + (f": {_alt(it['dato'])}" if it.get("dato") else "") + f". {_alt(it.get('linea', ''))}"})
    if tipo == "local":
        ff = spec.get("_ficha_foto")
        slides.append({"k": "ficha", "foto": ff, "caja": (W, 700), "n": len(slides) + 1,
                       "alt": spec.get("ficha_alt") or f"Ficha de {spec['_nombre']}. "
                       + ". ".join(f"{a}: {_alt(b)}" for a, b in spec["_ficha"]) + "."})
    else:
        filas = [{"corto": it.get("corto") or _plano(it["nombre"]), "valor": it.get("chuleta") or it.get("dato") or it.get("cifra"),
                  "color": it.get("color")} for it in items]
        orden = (spec.get("chuleta") or {}).get("orden")   # lista de `corto` (p. ej. por día de la semana) o "valor"
        if orden == "valor":
            filas.sort(key=lambda f: str(f["valor"]))
        elif isinstance(orden, list):
            faltan = [f["corto"] for f in filas if f["corto"] not in orden]
            if faltan:
                raise ValueError(f"chuleta.orden: faltan {faltan}")
            filas.sort(key=lambda f: orden.index(f["corto"]))
        ch = spec.get("chuleta") or {}
        slides.append({"k": "chuleta", "filas": filas, "foto": None,
                       "alt": ch.get("alt") or f"{ch.get('etiqueta', 'La chuleta')}: {_alt(ch.get('titulo', p['titulo']))}. "
                       + "; ".join(f"{f['corto']}, {f['valor']}" for f in filas) + "."
                       + (f" {_alt(ch['nota'])}" if ch.get("nota") else "")})
    slides.append({"k": "cierre", "cta": cta, "foto": None,
                   "alt": f"{_alt(cta['texto'])} {(spec.get('cierre') or {}).get('mas') or 'Más en ' + spec.get('cuenta', '')}."})
    # textos de las pastillas y del dato: que quepan (aprox.: Inter 46 px ≈ 25 px por carácter)
    for s in slides:
        it = s.get("it") or {}
        if s["k"] == "item" and len(str(it.get("dato", ""))) > 34:
            raise ValueError(f"dato demasiado largo para la pastilla (≤34): «{it['dato']}»")
        if s["k"] == "item" and len(_plano(it.get("linea", ""))) > 95:
            raise ValueError(f"línea de «{_plano(it['nombre'])}» demasiado larga (≤95, dos líneas): «{it['linea']}»")
    spec["_cta"] = cta
    return slides


def _html(s: dict, spec: dict, t: dict, acento: str, var: str, masc: dict | None, total: int) -> str:
    k = s["k"]
    if k == "portada":
        return slide_portada(spec, t, acento, var, masc, s["foto"])
    if k == "item":
        return slide_item(spec, t, acento, {**s["it"], "_foto": s["foto"]}, s["n"], s["total"])
    if k == "cifra":
        return slide_cifra(spec, t, acento, s["it"], s["n"], s["total"], s["maximo"])
    if k == "chuleta":
        return slide_chuleta(spec, t, acento, s["filas"])
    if k == "ficha":
        return slide_ficha(spec, t, acento, spec["_ficha"], s["foto"], s["n"], total)
    return slide_cierre(spec, t, acento, masc, s["cta"])


def hoja_contacto(pngs: list[Path], dest: Path, ancho: int = 432) -> Path:
    """Todas las diapositivas en una hoja (5 por fila) con su número."""
    from PIL import Image, ImageDraw
    alto = int(ancho * H / W)
    cols = min(5, len(pngs))
    filas = (len(pngs) + cols - 1) // cols
    hoja = Image.new("RGB", (cols * (ancho + 12) + 12, filas * (alto + 12) + 12), "#202024")
    dr = ImageDraw.Draw(hoja)
    for i, p in enumerate(pngs):
        im = Image.open(p).convert("RGB").resize((ancho, alto), Image.LANCZOS)
        x, y = 12 + (i % cols) * (ancho + 12), 12 + (i // cols) * (alto + 12)
        hoja.paste(im, (x, y))
        dr.rectangle((x, y, x + 34, y + 26), fill="#000")
        dr.text((x + 6, y + 6), f"{i + 1:02d}", fill="#fff")
    dest.parent.mkdir(parents=True, exist_ok=True)
    hoja.save(dest, quality=90)
    return dest


def _caption(spec: dict) -> str:
    cap = (spec.get("caption_texto") or "").strip()
    if not cap:
        raise ValueError("falta caption_texto")
    clave = spec.get("palabra_clave")
    if clave and clave.lower() not in cap.splitlines()[0].lower():
        raise ValueError(f"la palabra clave «{clave}» no está en la 1.ª línea del texto")
    tags = re.findall(r"(?<!\w)#\w+", cap)
    if not 3 <= len(tags) <= 5:
        raise ValueError(f"{len(tags)} hashtags en el texto: 3-5")
    if len(cap) > 2200:
        raise ValueError(f"texto de {len(cap)} caracteres (máx. 2200)")
    return cap


def producir(spec_path: Path, *, brand: str, log: Any = None, previa: bool = False, solo: set[int] | None = None) -> Path:
    spec = yaml.safe_load(Path(spec_path).read_text(encoding="utf-8"))
    vid = spec["id"]
    out = salida_pieza(brand, vid)
    spec.setdefault("marca_texto", spec.get("firma") or brand)
    spec.setdefault("cuenta", spec.get("firma", ""))
    t = estilo(spec.get("estilo"), brand)
    acento, var, _prev = variacion(spec, brand, t)
    masc = spec.get("mascota")
    if isinstance(masc, str):
        masc = {"nombre": masc}
    slides = plan(spec, brand)
    caption = _caption(spec)
    usos = [(f"{i:02d} {s['k']}", s["foto"], *s["caja"]) for i, s in enumerate(slides, 1) if s.get("foto")]
    paradas, avisos = comprobar_fotos(usos, pieza_dir(brand, vid) / "fotos")
    for a in avisos:
        print(f"AVISO {a}")
    if paradas:
        raise RuntimeError("fotos que no pasan (cambia la foto o su `foco`):\n  " + "\n  ".join(paradas))
    dest = out / ("previa" if previa else "carrusel")
    if not previa and not solo:
        for viejo in dest.glob(f"{vid}_*.png"):
            viejo.unlink()
    pngs = []
    for i, s in enumerate(slides, 1):
        png = dest / f"{vid}_{i:02d}.png"
        if solo and i not in solo:
            if png.exists():
                pngs.append(png)
            continue
        render_html_to_png(_html(s, spec, t, acento, var, masc, len(slides)), png, W, H, scale=1 if previa else 2,
                           transparent=False)
        pngs.append(png)
    hoja = hoja_contacto(pngs, out / (f"previa/{vid}_hoja.png" if previa else f"{vid}_hoja.png"))
    reg = {"acento": acento, "variante": var, "gestos": {"portada": (masc or {}).get("portada"),
                                                          "cierre": (masc or {}).get("cierre") or CTA_GESTO.get(spec["_cta"]["tipo"])},
           "alt": [s["alt"] for s in slides], "fotos": {f"{i:02d}": {"foto": str(s["foto"]["_ruta"].relative_to(repo_root())),
                                                                       **(s["foto"].get("_calidad") or {})}
                                                         for i, s in enumerate(slides, 1) if s.get("foto")}}
    if previa:
        print(f"acento {acento} · portada {var} · {len(slides)} diapositivas")
        return hoja
    (out / "_carrusel.json").write_text(json.dumps(reg, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / f"{vid}_PUBLISH.txt").write_text(caption + "\n", encoding="utf-8")
    meta = {"id": vid, "tipo": "carrusel", "caption": caption, "user_tags": [], "colaboradores": spec.get("colaboradores", [])[:3],
            "video": str(out / f"{vid}_FINAL.mp4"),   # no hay: `publicar_infografia.py ver` lo enseña como FALTA
            "portada": str(pngs[0]), "carrusel": [str(p) for p in pngs][:MAX_SLIDES],
            "alt": [s["alt"] for s in slides][:MAX_SLIDES], "titulo_youtube": _plano(spec["portada"]["titulo"])[:100]}
    (out / f"{vid}_publicar.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    if log:
        log.info("carrusel_ok", extra={"id": vid, "diapositivas": len(slides), "acento": acento, "variante": var})
    print(f"acento {acento} · portada {var} · {len(slides)} diapositivas · hoja {hoja.relative_to(repo_root())}")
    return hoja
