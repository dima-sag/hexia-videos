"""Hoja para elegir la paleta de una marca: cada estilo de `estilos_explica` (en brands/<marca>/config/production.yaml)
pintado como un fotograma de vídeo, con un título, una tarjeta con barras, una nota de papel y la mascota. Sin voz ni
gasto. La usa /marca para enseñar las propuestas de color y elegir.

    scripts\\python-gpu.cmd scripts\\muestra_marca.py <marca>                                  # todos sus estilos
    scripts\\python-gpu.cmd scripts\\muestra_marca.py <marca> --estilos sol,noche --mascota ejemplo \\
        --titulo "Cómo *ahorrar* 300 € al mes" --frase "Tres trucos que nadie te cuenta"

En el título, la palabra entre *asteriscos* sale en el color de acento. También vale un estilo del motor
(noche, pizarra, pop…) para compararlo. Deja brands/<marca>/marca/paletas/paletas.png (y una imagen por estilo).
En Mac, `scripts/python-gpu` en vez de `scripts\\python-gpu.cmd`.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

import yaml  # noqa: E402

from engine.core.paths import brand_root  # noqa: E402

FUENTES = RAIZ / "brands" / "_shared" / "fonts"
W, H = 1080, 1920
ESCALA_MASCOTA, PIES_X, PIES_Y = 0.66, 200, 1430   # como el presentador: pies en y=1430, a la izquierda


def _estilos(marca: str, nombres: list[str] | None) -> dict[str, dict]:
    from engine.production.formats import explica
    prod = brand_root(marca) / "config" / "production.yaml"
    propios = ((yaml.safe_load(prod.read_text(encoding="utf-8")) or {}).get("estilos_explica") or {}) if prod.exists() else {}
    nombres = nombres or list(propios)
    if not nombres:
        raise SystemExit(f"{marca} no tiene `estilos_explica` en config/production.yaml: añade las propuestas primero.")
    return {n: explica._estilo(n, marca) for n in nombres}


def _titulo(t: str) -> str:
    partes = re.split(r"\*([^*]+)\*", html.escape(t))
    return "".join(f'<span style="color:var(--acento)">{p}</span>' if i % 2 else p for i, p in enumerate(partes))


def _html_mascota(mascota: str, extra_svg: str = "") -> tuple[str, str]:
    """(svg, script) de la mascota congelada en un gesto de saludo, con los pies en (0, 0) de su viewBox."""
    import importlib
    from engine.production.mascotas import DEFS
    mod = importlib.import_module(f"engine.production.mascotas.{mascota}")
    svg = (f'<svg width="0" height="0" style="position:absolute">{DEFS}</svg>'
           f'<svg id="masc" viewBox="-460 -780 920 840" {extra_svg}>{mod.svg("MASC")}</svg>')
    js = (f"<script>{mod.js()}\nconst e = EXPR.saluda ? 'saluda' : (EXPR.idea ? 'idea' : Object.keys(EXPR)[0]);\n"
          "crearMascota(document.querySelector('#masc .MASC')).pose({x: 0, y: 0, t: 0.3, quieto: 1, centroX: 0, ...ex(e)});"
          "</script>")
    return svg, js


def png_mascota(mascota: str, dest: Path) -> Path:
    """La mascota sola, en PNG transparente de 920x840 (pies abajo en el centro, en y=780). Para el panel."""
    from playwright.sync_api import sync_playwright
    svg, js = _html_mascota(mascota, 'width="920" height="840" style="overflow:visible"')
    dest.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 920, "height": 840})
        pg.set_content(f"<!doctype html><html><body style='margin:0;background:transparent'>{svg}{js}</body></html>")
        pg.wait_for_timeout(150)
        pg.screenshot(path=str(dest), omit_background=True)
        b.close()
    return dest


def _pagina(est: dict, titulo: str, frase: str, mascota: str | None, lado: str = "izda", *,
            mascota_img: str | None = None, fuentes: str | None = None) -> str:
    """Un fotograma de muestra. `mascota_img`: la URL de un PNG de png_mascota en vez de pintarla aquí;
    `fuentes`: la URL base de brands/_shared/fonts si la página no se abre como archivo (el panel)."""
    vars_css = ";".join(f"--{k}:{v}" for k, v in {"fuerte": est["fuerte"], "texto": est["texto"], "acento": est["acento"],
                                                   **(est.get("vars") or {})}.items())
    m_html, m_js = "", ""
    w, h = 920 * ESCALA_MASCOTA, 840 * ESCALA_MASCOTA
    izq, arriba = (800 if lado == "dcha" else PIES_X) - 460 * ESCALA_MASCOTA, PIES_Y - 780 * ESCALA_MASCOTA
    pos = f"position:absolute;left:{izq}px;top:{arriba}px;width:{w}px;height:{h}px"
    if mascota_img:
        m_html = f'<img src="{html.escape(mascota_img)}" style="{pos}">'
    elif mascota:
        m_html, m_js = _html_mascota(mascota, f'style="{pos};overflow:visible"')
    url_fuente = (lambda n: f"{fuentes.rstrip('/')}/{n}") if fuentes else (lambda n: (FUENTES / n).as_uri())
    barras = [("Lo que pagas", 0.82, "var(--rojo, #e2574c)"), ("Lo que podrías", 0.46, "var(--acento)"),
              ("Con el truco", 0.31, "var(--ok, #2ec47a)")]
    filas = "".join(
        f'<div class="fila"><span>{n}</span><div class="barra"><i style="width:{int(p * 100)}%;background:{c}"></i></div></div>'
        for n, p, c in barras)
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
@font-face{{font-family:'Inter';src:url('{url_fuente("Inter-Variable.ttf")}');font-weight:100 900}}
@font-face{{font-family:'Bricolage';src:url('{url_fuente("BricolageGrotesque-Variable.ttf")}');font-weight:200 800}}
:root{{{vars_css}}}
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:{W}px;height:{H}px;overflow:hidden;background:{est["fondo"]};color:{est["texto"]};font-family:'Inter',sans-serif}}
h1{{position:absolute;left:80px;right:80px;top:250px;font-family:'Bricolage';font-weight:800;font-size:96px;line-height:1.02;
   color:var(--fuerte);letter-spacing:-.02em;text-align:center}}
.frase{{position:absolute;left:90px;right:90px;top:560px;text-align:center;font-weight:500;font-size:52px;color:var(--texto)}}
.tarjeta{{position:absolute;left:110px;right:150px;top:700px;padding:34px 38px;border-radius:28px;
   background:var(--panel, rgba(255,255,255,.08));border:3px solid var(--linea, rgba(255,255,255,.18))}}
.tarjeta .cifra{{font-family:'Bricolage';font-weight:800;font-size:110px;color:var(--acento);line-height:1}}
.tarjeta .que{{font-size:34px;font-weight:600;color:var(--tenue, #9aa3b2);margin:6px 0 22px}}
.fila{{display:flex;align-items:center;gap:20px;margin:14px 0;font-size:32px;font-weight:700;color:var(--texto)}}
.fila span{{width:280px}} .barra{{flex:1;height:34px;border-radius:17px;background:var(--linea, rgba(255,255,255,.15))}}
.barra i{{display:block;height:100%;border-radius:17px}}
.nota{{position:absolute;left:{140 if lado == 'dcha' else 560}px;top:1080px;width:330px;padding:30px;border-radius:12px;transform:rotate(3deg);
   background:var(--papel, #fffdf6);color:var(--tinta-papel, #1d160e);font-size:36px;font-weight:700;line-height:1.15;
   box-shadow:0 18px 40px rgba(0,0,0,.28)}}
.nota b{{color:var(--acento)}}
</style></head><body>
<h1>{_titulo(titulo)}</h1><div class="frase">{html.escape(frase)}</div>
<div class="tarjeta"><div class="cifra">300 €</div><div class="que">al mes, de media</div>{filas}</div>
<div class="nota">Apunta: <b>3 pasos</b> y listo</div>
{m_html}{m_js}</body></html>"""


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("marca")
    ap.add_argument("--estilos", help="nombres separados por comas (por defecto, todos los de la marca)")
    ap.add_argument("--mascota", help="la de la marca por defecto (pieza_base.presentador.mascota) o ejemplo (Pip)")
    ap.add_argument("--sin-mascota", action="store_true")
    ap.add_argument("--titulo", default="El *truco* que nadie te cuenta")
    ap.add_argument("--frase", default="Y es más fácil de lo que crees")
    a = ap.parse_args()
    estilos = _estilos(a.marca, a.estilos.split(",") if a.estilos else None)
    mascota, lado = None, "izda"
    if not a.sin_mascota:
        prod = brand_root(a.marca) / "config" / "production.yaml"
        base = ((yaml.safe_load(prod.read_text(encoding="utf-8")) or {}).get("pieza_base") or {}) if prod.exists() else {}
        mascota = a.mascota or (base.get("presentador") or {}).get("mascota") or "ejemplo"
        lado = (base.get("presentador") or {}).get("pos") or "izda"
    dest = brand_root(a.marca) / "marca" / "paletas"
    dest.mkdir(parents=True, exist_ok=True)
    from PIL import Image, ImageDraw, ImageFont
    from playwright.sync_api import sync_playwright
    errores: list[str] = []
    pngs = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": W, "height": H})
        pg.on("pageerror", lambda e: errores.append(str(e)))
        for nombre, est in estilos.items():
            ruta = dest / f"{nombre}.html"
            ruta.write_text(_pagina(est, a.titulo, a.frase, mascota, lado), encoding="utf-8")
            pg.goto(ruta.as_uri())
            pg.wait_for_timeout(150)
            png = dest / f"{nombre}.png"
            pg.screenshot(path=str(png))
            ruta.unlink()
            pngs.append((nombre, png))
        b.close()
    if errores:
        raise SystemExit("JS: " + " | ".join(errores))
    tw, th, rot = 432, 768, 70
    hoja = Image.new("RGB", (tw * len(pngs) + 24 * (len(pngs) + 1), th + rot + 24), "#ffffff")
    d = ImageDraw.Draw(hoja)
    try:
        letra = ImageFont.truetype(str(FUENTES / "Inter-Variable.ttf"), 34)
    except OSError:
        letra = ImageFont.load_default()
    for i, (nombre, png) in enumerate(pngs):
        x = 24 + i * (tw + 24)
        d.text((x + 6, 18), f"{i + 1}. {nombre}", fill="#1d1b2e", font=letra)
        hoja.paste(Image.open(png).convert("RGB").resize((tw, th), Image.LANCZOS), (x, rot))
    hoja.save(dest / "paletas.png")
    print(f"OK: {dest / 'paletas.png'} ({', '.join(estilos)}; mascota: {mascota or 'ninguna'})")
    print(json.dumps({n: {k: e[k] for k in ('texto', 'fuerte', 'acento')} for n, e in estilos.items()}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
