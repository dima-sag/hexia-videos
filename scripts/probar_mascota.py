"""Prueba de cualquier mascota del motor (engine/production/mascotas/<nombre>.py + .js), sin voz ni pieza:

    hoja   -> hoja_<nombre>.png: todas sus expresiones (EXPR) en una cuadrícula, congeladas, y la comprobación de que
              ningún gesto va mudo (cada expresión con su sonido en brands/_shared/sfx o en SIN_SONIDO)
    video  -> prueba_<nombre>.mp4: 12 s de presentador en la esquina (escala 0,62, pies en y=1430) que saluda, habla
              (boca con los visemas de un texto), señala al vídeo, cruza andando y vuelve; con la zona que tapa la app
              (descripción, botones, pestañas) marcada en rojo

uso: python scripts/probar_mascota.py <nombre> [hoja|video|todo] [--dest carpeta]   (por defecto salida/mascotas/<nombre>)
"""
from __future__ import annotations

import argparse
import importlib
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from engine.production import escenas  # noqa: E402
from engine.production.mascotas import DEFS  # noqa: E402

FONDO = "radial-gradient(ellipse 120% 85% at 50% 38%, #2b2b33 0%, #18181e 60%, #0e0e12 100%)"
TEMA = {"fondo": FONDO, "texto": "#f1f1f4", "suave": "#d4d4dc", "tenue": "#a9a9b6", "acento": "#3cc6b4"}


def _modulo(nombre: str):
    return importlib.import_module(f"engine.production.mascotas.{nombre}")


def hoja(nombre: str, dest: Path) -> Path:
    m = _modulo(nombre)
    tpl = m.svg("MASC")
    html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
body{{margin:0;background:{FONDO};font-family:'Segoe UI',system-ui,sans-serif;color:#f1f1f4;width:2400px;padding:30px 36px;box-sizing:border-box}}
h1{{margin:0 0 18px;font-size:42px}} .g{{display:grid;grid-template-columns:repeat(8,1fr);gap:12px}}
.c{{background:rgba(255,255,255,.045);border-radius:14px;position:relative}} .c svg{{width:100%;display:block}}
.c b{{position:absolute;left:8px;top:7px;font-size:16px;color:#fff;background:#3a3f4d;border-radius:7px;padding:2px 7px}}
</style></head><body><svg width="0" height="0" style="position:absolute">{DEFS}</svg>
<h1>{nombre} · repertorio (EXPR)</h1><div class="g" id="g"></div>
<script>{m.js()}
const g = document.getElementById('g'), tpl = {json.dumps(tpl)};   // el SVG como texto (un <template> HTML lo rompe)
Object.keys(EXPR).forEach((e, i) => {{
  const c = document.createElement('div'); c.className = 'c';
  c.innerHTML = `<svg viewBox="-460 -780 920 840">${{tpl.replace('class="MASC"', 'class="m' + i + '"')}}</svg><b>${{e}}</b>`;
  g.appendChild(c);
  crearMascota(c.querySelector('.m' + i)).pose({{x: 0, y: 0, t: 0.3, quieto: 1, centroX: 0, ...ex(e)}});
}});
</script></body></html>"""
    dest.mkdir(parents=True, exist_ok=True)
    ruta = dest / f"hoja_{nombre}.html"
    ruta.write_text(html, encoding="utf-8")
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 2400, "height": 900})
        errores: list[str] = []
        pg.on("pageerror", lambda e: errores.append(str(e)))
        pg.goto(ruta.as_uri())
        pg.screenshot(path=str(dest / f"hoja_{nombre}.png"), full_page=True)
        gestos = pg.evaluate("Object.keys(EXPR)")
        b.close()
    if errores:
        raise RuntimeError("JS: " + " | ".join(errores))
    _sonidos(nombre, m, gestos)
    print(f"{len(gestos)} expresiones")
    return dest / f"hoja_{nombre}.png"


def _sonidos(nombre: str, m, gestos: list[str]) -> None:
    """Ningún gesto mudo: cada expresión tiene sonido (y el archivo existe) o está en SIN_SONIDO del módulo."""
    from engine.production.mascotas.presentador import sonidos_de
    son, sfx = sonidos_de(nombre), REPO / "brands" / "_shared" / "sfx"
    mudos = [g for g in gestos if g not in son and g not in getattr(m, "SIN_SONIDO", set())]
    faltan = sorted({s for g, s in son.items() if g in gestos and not (sfx / f"{s}.mp3").exists()})
    if mudos or faltan:
        print(f"AVISO gestos sin sonido: {mudos} · sonidos sin generar (scripts/generar_sfx.py): {faltan}")


ESCENA_JS = r"""
const m = crearMascota(document.querySelector('.mascota'));
const DICE = [[0.15, 1.2, '¡Hola! ¿Qué tal?'], [1.5, 3.4, 'Esto es una prueba de movimiento.'],
  [3.8, 5.2, '¡Mira lo de arriba!'], [7.0, 8.4, 'Hmm… déjame pensar.'], [9.9, 11.4, '¡Pues ya está!']];
const HABLA = DICE.map(([a, b, s]) => [a, b, visemas(s, a + 0.04, b - 0.1)]);
const KEYS = [
  {t: 0, d: 0, ...ex('saluda'), x: 800, y: 1430, escala: 0.62},
  {t: 1.4, d: 0.25, ...ex('contento')},
  {t: 3.6, d: 0.3, ...ex('senalaArribaIzq')},
  {t: 5.4, d: 0.25, ...ex('asombro')},
  {t: 6.9, d: 0, x: 200},
  {t: 7.0, d: 0.3, ...ex('pensativo')},
  {t: 8.6, d: 0.25, ...ex('idea')},
  {t: 9.8, d: 0, x: 800},
  {t: 9.85, d: 0.3, ...ex('pulgar')},
  {t: 11.5, d: 0.3, ...ex('picaro')},
];
const ANDARES = [{t0: 6.0, t1: 6.9, x0: 800, x1: 200}, {t0: 8.9, t1: 9.8, x0: 200, x1: 800}];
window.escena = t => {
  const p = {...linea(KEYS, t), t};
  ANDARES.forEach((a, i) => { if (t >= a.t0 && t <= a.t1) Object.assign(p, andar(t, a.t0, a.t1, a.x0, a.x1, p), {andaN: i}); });
  const h = HABLA.find(([a, b]) => t >= a && t < b);
  if (h) { p.habla = h[2]; p.gesticula = 0.8; }
  m.pose(p);
  const d = DICE.find(([a, b]) => t >= a - 0.1 && t < b + 0.35), txt = d ? d[2] : '', box = $('#dice');
  if (box.dataset.t !== txt) { box.textContent = txt; box.dataset.t = txt; }
};
"""


def video(nombre: str, dest: Path) -> Path:
    m = _modulo(nombre)
    css = """#dice{position:absolute;left:70px;right:70px;top:420px;text-align:center;font-family:'Bricolage';font-weight:800;
font-size:70px;line-height:1.05;color:#fff;-webkit-text-stroke:3px rgba(0,0,0,.9);paint-order:stroke fill}
.zona{position:absolute;background:rgba(226,87,76,.18);border:3px dashed rgba(226,87,76,.7)}
.zona b{position:absolute;left:10px;top:6px;font:600 22px Inter,sans-serif;color:#ffb3ab}"""
    zonas = ('<div class="zona" style="left:0;right:0;top:1450px;bottom:0"><b>descripción · nombre · audio</b></div>'
             '<div class="zona" style="left:950px;right:0;top:850px;height:600px"><b>botones</b></div>'
             '<div class="zona" style="left:0;right:0;top:0;height:200px"><b>pestañas</b></div>')
    cuerpo = (f'{zonas}<svg width="1080" height="1920" viewBox="0 0 1080 1920" style="position:absolute;inset:0">{DEFS}'
              f'{m.svg("mascota")}</svg><div id="dice"></div>')
    html = escenas.pagina(TEMA, cuerpo, css=css, js=m.js() + ESCENA_JS)
    dest.mkdir(parents=True, exist_ok=True)
    salida = dest / f"prueba_{nombre}.mp4"
    escenas.render([{"html": html, "dur": 12.5, "transicion": "corte"}], salida, barra=False)
    return salida


def salud(dest: Path) -> Path:
    """Hoja de salud 6x6 de todas las mascotas activas: oscuro, papel, boca D, senalaArriba, asombro y Navidad."""
    from playwright.sync_api import sync_playwright

    from engine.production.mascotas.capa import _mascota

    activas = ("ejemplo",)
    cols = (
        ("Reposo oscuro", "dark", "neutro", {}),
        ("Reposo papel", "paper", "neutro", {}),
        ("Boca D", "dark", "contento", {"habla": [[0, "D"], [2, "D"]]}),
        ("senalaArriba", "dark", "senalaArriba", {}),
        ("asombro", "dark", "asombro", {}),
        ("Pack Navidad", "dark", "contento", {"navidad": 1}),
    )
    rows, scripts = [], []
    for m_id in activas:
        svg_raw, js_raw, ctor = _mascota(m_id, {})
        scripts.append(f"window.__S_{m_id} = (function(){{\n{js_raw}\nreturn {{crear:{ctor}, ex:ex}};}})();")
        cells = []
        for ci, (_, bg, expr_name, extra) in enumerate(cols):
            uid = f"s_{m_id}_{ci}"
            svg_u = svg_raw.replace('class="mascota"', f'class="{uid}"', 1)
            cls = "vp paper" if bg == "paper" else "vp dark"
            cells.append(f'<div class="{cls}"><svg viewBox="-460 -800 920 860">{svg_u}</svg></div>')
            scripts.append(
                f"(function(){{const m=window.__S_{m_id};"
                f"m.crear(document.querySelector('.{uid}')).pose({{...m.ex({json.dumps(expr_name)}),x:0,y:0,escala:1,t:0.35,quieto:1,centroX:-120,...{json.dumps(extra)}}},null,null);}})();"
            )
        rows.append(f'<div class="rl">{m_id}</div><div class="rg">{"".join(cells)}</div>')
    hdr = "".join(f'<div class="ch">{c[0]}</div>' for c in cols)
    html = (
        f'<!doctype html><html><head><meta charset="utf-8"><style>'
        f'body{{margin:0;background:#0d1017;color:#f3f5fa;font-family:system-ui,sans-serif;width:2200px;padding:24px}}'
        f'.hg,.rg{{display:grid;grid-template-columns:repeat(6,1fr);gap:12px}}'
        f'.ch{{background:#192030;padding:8px;border-radius:8px;text-align:center;font-weight:700}}'
        f'.rl{{font-weight:800;font-size:20px;color:#ffd166;margin:14px 0 6px}}'
        f'.vp{{height:310px;border-radius:12px;overflow:hidden;border:1px solid #2a3245}}'
        f'.vp.dark{{background:#151a27}}.vp.paper{{background:#f5ede0}}.vp svg{{width:100%;height:100%}}'
        f'</style></head><body><svg width="0" height="0" style="position:absolute">{DEFS}</svg>'
        f'<div class="hg">{hdr}</div>{"".join(rows)}<script>{"".join(scripts)}</script></body></html>'
    )
    dest.mkdir(parents=True, exist_ok=True)
    ruta = dest / "salud_mascotas.html"
    ruta.write_text(html, encoding="utf-8")
    out_png = dest / "salud_mascotas.png"
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 2200, "height": 1400})
        errs: list[str] = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(ruta.resolve().as_uri(), wait_until="load")
        pg.screenshot(path=str(out_png), full_page=True)
        b.close()
    if errs:
        raise RuntimeError("JS salud: " + " | ".join(errs))
    return out_png


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("nombre")
    ap.add_argument("que", nargs="?", default="todo", choices=("hoja", "video", "todo", "salud"))
    ap.add_argument("--dest", type=Path, default=None)
    a = ap.parse_args()
    if a.nombre == "salud" or a.que == "salud":
        dest = a.dest or REPO / "salida" / "mascotas"
        print(salud(dest))
        return 0
    dest = a.dest or REPO / "salida" / "mascotas" / a.nombre
    if a.que in ("hoja", "todo"):
        print(hoja(a.nombre, dest))
    if a.que in ("video", "todo"):
        print(video(a.nombre, dest))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
