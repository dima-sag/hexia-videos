"""Mascota como capa encima de un vídeo ya hecho (presentador que comenta): se pinta sola, con fondo transparente,
fotograma a fotograma, y FFmpeg la superpone. Así no le afectan los cortes ni los fundidos entre escenas.

`superponer(base, destino, total, keys, habla, andares, sellos)`: keys/habla/andares/sellos en segundos ABSOLUTOS
del vídeo (formato de keys: el de formats/codi.py: {t, d, ex, extra, x?, y?, escala?, tapa?}). Las pistas las
prepara `presentador.pistas`.

Mascotas: un módulo `engine/production/mascotas/<nombre>.py` con
    svg(clase, **pagina) -> str   el muñeco como <g class="{clase}"> (suelo en 0,0)
    js() -> str                   que defina crearMascota(root) con .pose(p), y ex(), linea(), andar(), estampar()
                                  como en codi.js (el rig común se puede compartir entre muñecos)
"""
from __future__ import annotations

import importlib
import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

from engine.production import escenas
from engine.production.assembler import ffmpeg_bin
from engine.production.mascotas import DEFS, sello_svg

FPS = escenas.FPS   # el tamaño, el del lienzo al pintar (escenas.W/H; 16:9 dentro de `escenas.lienzo`)
_TEMA = {"fondo": "transparent", "texto": "#fff", "suave": "#fff", "tenue": "#fff", "acento": "#d8b15a"}


def _mascota(nombre: str, pg: dict) -> tuple[str, str, str]:
    """(svg, js, constructor JS) de la mascota."""
    if nombre == "codi":
        from engine.production.mascotas.codi import codi_js, codi_svg
        return (codi_svg("mascota", titulo=pg.get("titulo", "Art."), sub=pg.get("sub", ""), resalta=pg.get("resalta", 2)),
                codi_js(), "crearCodi")
    try:
        mod = importlib.import_module(f"engine.production.mascotas.{nombre}")
    except ModuleNotFoundError as e:
        raise ValueError(f"mascota «{nombre}» no instalada: falta engine/production/mascotas/{nombre}.py "
                         f"(+ {nombre}.js); ver MASCOTAS.md") from e
    return mod.svg("mascota", **pg), mod.js(), "crearMascota"


def _clip_capa(keys: list[dict], andares: list[dict] | None, sellos: list[dict] | None, mascota: str) -> dict | None:
    """Caja de recorte CDP `{x, y, width, height, scale}` cuando la mascota está acotada sin paseos ni sellos.
    Reduce el área PNG capturada por Chromium (~15-30 % del lienzo) con margen amplio para sombras y accesorios
    (el árbol de la mascota, espetos, gorros de Navidad y el blur `feDropShadow`). None = lienzo completo."""
    if andares or sellos or not keys:
        return None
    W, H = escenas.W, escenas.H
    xs = [float(k["x"]) for k in keys if "x" in k]
    ys = [float(k["y"]) for k in keys if "y" in k]
    escs = [float(k["escala"]) for k in keys if "escala" in k]
    if not xs or not ys:
        return None
    esc = max(escs) if escs else 0.62
    # Semianchos locales generosos (árbol de madroño llega a -440; brazos/espetos a +-360; cabeza+gorro a -820)
    izq = 500.0 if mascota == "madrono" else (460.0 if mascota == "codi" else 420.0)
    der = 380.0 if mascota != "madrono" else 500.0
    arr = 860.0
    abj = 120.0
    pad = 80.0
    x0 = max(0, int(min(xs) - izq * esc - pad) & ~1)
    y0 = max(0, int(min(ys) - arr * esc - pad) & ~1)
    x1 = min(W, int(max(xs) + der * esc + pad + 1) & ~1)
    y1 = min(H, int(max(ys) + abj * esc + pad + 1) & ~1)
    cw, ch = x1 - x0, y1 - y0
    if cw <= 0 or ch <= 0 or (cw * ch) > int(W * H * 0.72):
        return None
    return {"x": x0, "y": y0, "width": cw, "height": ch, "scale": 1}


def superponer(base: Path, destino: Path, total: float, keys: list[dict], habla: list, *, andares: list[dict] | None = None,
               sellos: list[dict] | None = None, pagina: dict | None = None, mascota: str = "ejemplo",
               audio: dict | None = None, log: Any = None) -> Path:
    trabajo = destino.parent / "_escenas"
    ruta = pagina_capa(trabajo, keys, habla, andares=andares, sellos=sellos, pagina=pagina, mascota=mascota,
                       total=total, audio=audio)
    n = int(round(total * FPS))
    fotos = trabajo / "_capa"
    clip = _clip_capa(keys, andares, sellos, mascota)
    # se guarda por su huella (6-nov-2026): si solo cambian dibujos de las escenas, la mascota es la misma y no se
    # vuelve a capturar; si cambia la voz, un gesto o el recorte `clip`, cambia la página y se captura entera
    h = escenas.huella(ruta.read_text(encoding="utf-8"), n, f"capa:{clip}")
    ok = fotos / "_ok"
    if not (ok.exists() and ok.read_text(encoding="utf-8") == h and sum(1 for _ in fotos.glob("e00_*.png")) == n):
        shutil.rmtree(fotos, ignore_errors=True)
        escenas.capturar([ruta], [n], fotos, png=True, clip=clip, log=log)   # PNG con alfa, en paralelo (recortado si cabe)
        ok.write_text(h, encoding="utf-8")
    elif log:
        log.info("capa_cache", extra={"fotogramas": n})
    ox, oy = (clip["x"], clip["y"]) if clip else (0, 0)
    r = subprocess.run([ffmpeg_bin(), "-y", "-v", "error", "-i", str(base), "-framerate", str(FPS), "-start_number", "0",
                        "-i", str(fotos / "e00_%05d.png"), "-filter_complex", f"[0:v][1:v]overlay={ox}:{oy}:format=auto[v]",
                        "-map", "[v]", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                        "-frames:v", str(n), str(destino)], capture_output=True, text=True, timeout=1800,
                       stdin=subprocess.DEVNULL)
    if r.returncode != 0:
        raise RuntimeError(f"FFmpeg: superponer la mascota falló:\n{(r.stderr or '')[-800:]}")
    if os.environ.get("CE_SIN_CACHE"):
        shutil.rmtree(fotos, ignore_errors=True)
    if log:
        log.info("codi_capa_ok", extra={"fotogramas": n, "mascota": mascota})
    return destino


def pagina_capa(trabajo: Path, keys: list[dict], habla: list, *, andares: list[dict] | None = None,
                sellos: list[dict] | None = None, pagina: dict | None = None, mascota: str = "ejemplo",
                total: float | None = None, audio: dict | None = None) -> Path:
    """La página de la capa (`pintar(t)`, t absoluto del vídeo) en `trabajo/<mascota>_capa.html`. Aparte para la vista
    previa (engine/production/previa.py), que la fotografía solo en unos instantes."""
    W, H = escenas.W, escenas.H   # el lienzo de ahora (16:9 dentro de `escenas.lienzo`, para el formato largo)
    pg = pagina or {}
    sellos = sellos or []
    dur_total = float(total) if total else max(
        [1.0]
        + [float(k.get("t", 0)) + float(k.get("d", 0.25)) for k in keys]
        + [float(h[1]) for h in habla if len(h) >= 2]
        + [float(a.get("t1", 0)) for a in (andares or [])]
    ) + 0.5
    svg_sellos = "".join(sello_svg(s["id"], s["texto"], s.get("sub", ""), x=s.get("x", 540), y=s.get("y", 700)) for s in sellos)
    svg_m, js_m, crear = _mascota(mascota, pg)
    cuerpo = (f'<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}" style="position:absolute;inset:0">{DEFS}'
              f'{svg_m}{svg_sellos}</svg>')
    js = js_m + f"""
const RAW = {json.dumps(keys, ensure_ascii=False)};
const KEYS = RAW.map(k => ({{t: k.t, d: k.d, e: k.e, ...(k.ex ? ex(k.ex, k.extra || {{}}) : (k.extra || {{}})),
  ...Object.fromEntries(['tapa', 'x', 'y', 'escala'].filter(c => c in k).map(c => [c, k[c]]))}}));
const HABLA = {json.dumps(habla)}, ANDARES = {json.dumps(andares or [])}, SELLOS = {json.dumps(sellos, ensure_ascii=False)};
const AUDIO = {json.dumps(audio or {})}, DUR_TOTAL = {dur_total:.3f};
const codi = {crear}(document.querySelector('.mascota'));
const _bakeFn = typeof bakeMascota === 'function' ? bakeMascota : (typeof bakeV2Physics === 'function' ? bakeV2Physics : null);
const _compiled = typeof compileLinea === 'function' ? compileLinea(KEYS) : null;
function _rawPose(t) {{
  const p = _compiled ? evalLineaFast(_compiled, t) : {{...linea(KEYS, t)}};
  p.t = t;
  ANDARES.forEach((a, i) => {{       // andaN: nº de paseo (un muñeco que lleva algo alterna cómo lo lleva; los demás lo ignoran)
    if (t >= a.t0 && t <= a.t1) Object.assign(p, andar(t, a.t0, a.t1, a.x0, a.x1, p, a.periodo || 0.42), {{andaN: i, andaT0: a.t0}});
  }});
  const h = HABLA.find(([a, b]) => t >= a && t < b);
  if (h) p.habla = h[2];
  return p;
}}
const _baked = _bakeFn ? _bakeFn(_rawPose, AUDIO, DUR_TOTAL, {FPS}) : null;
window.escena = t => {{
  const p = _rawPose(t);
  codi.pose(p, _baked, AUDIO);
  for (const s of SELLOS) {{ const el = document.querySelector('.' + s.id);
    estampar(el, t, s.t); if (t > s.t1) el.setAttribute('opacity', clamp(1 - (t - s.t1) / 0.25)); }}
}};"""
    html = escenas.pagina(_TEMA, cuerpo, js=js)
    trabajo.mkdir(parents=True, exist_ok=True)
    ruta = trabajo / f"{mascota}_capa.html"
    ruta.write_text(html, encoding="utf-8")
    return ruta
