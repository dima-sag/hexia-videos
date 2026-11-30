"""Captura un artículo del BOE (texto consolidado) para las piezas legales: «Lo dice la ley» con la frase subrayada.

Saca, de la página oficial (boe.es/buscar/act.php?id=…):
  art<N>.png         título + el apartado que contiene la frase, a tamaño legible en móvil (440 px CSS × 3)
  art<N>.json        tamaño de la imagen y rectángulos (px de la imagen) de la frase, uno por línea
  art<N>_bloque.png  el bloque entero del artículo, para usarlo de textura de fondo (difuminado)
Los textos legales no tienen derechos de autor (art. 13 Ley de Propiedad Intelectual).

uso:
  scripts\\python-gpu.cmd scripts\\captura_boe.py --boe BOE-A-2007-20555 --articulo 102 ^
      --frase "catorce días naturales sin indicar el motivo" --out brands\\mimarca\\piezas\\x04_…\\fuentes
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"
ESCALA = 3

JS = """([art, frase]) => {
  const a = document.getElementById('a' + art); if (!a) return {error: 'no existe el artículo ' + art};
  const bloque = a.closest('div.bloque') || a.parentElement;
  const tit = bloque.querySelector('h5, .articulo') || bloque.querySelector('p');
  // la frase puede estar en un párrafo o en una tabla (escalas, cuantías): se recorta el párrafo o la tabla entera
  let p = [...bloque.querySelectorAll('p')].find(x => x.textContent.replace(/\\s+/g, ' ').includes(frase));
  const celda = [...bloque.querySelectorAll('td, th')].find(x => x.textContent.replace(/\\s+/g, ' ').includes(frase));
  if (celda && (!p || celda.closest('table'))) p = celda.closest('table') && !p ? celda.closest('table') : (p || celda.closest('table'));
  if (!p) return {error: 'la frase no está en el artículo ' + art};
  window.scrollTo(0, window.scrollY + tit.getBoundingClientRect().top - 60);
  const r0 = tit.getBoundingClientRect(), r1 = p.getBoundingClientRect();
  const walker = document.createTreeWalker(p, NodeFilter.SHOW_TEXT); let n, rects = [];
  while ((n = walker.nextNode())) { const i = n.textContent.indexOf(frase);
    if (i >= 0) { const rg = document.createRange(); rg.setStart(n, i); rg.setEnd(n, i + frase.length);
      rects = [...rg.getClientRects()].map(r => ({x: r.x, y: r.y, w: r.width, h: r.height})); break; } }
  const x0 = Math.max(0, Math.min(r0.x, r1.x) - 12);
  return {clip: {x: x0, y: r0.y - 16, width: Math.min(window.innerWidth, Math.max(r0.right, r1.right) + 12) - x0,
                 height: r1.bottom - r0.y + 26}, rects, titulo: tit.textContent.trim()};
}"""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--boe", required=True, help="id del texto consolidado, p. ej. BOE-A-2007-20555")
    ap.add_argument("--articulo", required=True)
    ap.add_argument("--frase", required=True, help="texto exacto a subrayar (tal cual está en el BOE)")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    from playwright.sync_api import sync_playwright
    url = f"https://www.boe.es/buscar/act.php?id={a.boe}"
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 440, "height": 2400}, device_scale_factor=ESCALA, user_agent=UA)
        pg.goto(url, wait_until="domcontentloaded", timeout=60000)
        pg.wait_for_timeout(2500)
        info = pg.evaluate(JS, [a.articulo, a.frase])
        if info.get("error"):
            print("ERROR:", info["error"])
            return 1
        clip = info["clip"]
        img = out / f"art{a.articulo}.png"
        pg.screenshot(path=str(img), clip=clip)
        rects = [{"x": round((r["x"] - clip["x"]) * ESCALA), "y": round((r["y"] - clip["y"]) * ESCALA),
                  "w": round(r["w"] * ESCALA), "h": round(r["h"] * ESCALA)} for r in info["rects"]]
        (out / f"art{a.articulo}.json").write_text(json.dumps(
            {"boe": a.boe, "articulo": a.articulo, "titulo": info["titulo"], "frase": a.frase, "url": url,
             "ancho": round(clip["width"] * ESCALA), "alto": round(clip["height"] * ESCALA), "rects": rects},
            ensure_ascii=False, indent=1), encoding="utf-8")
        # bloque entero, más ancho, para la textura de fondo
        pg2 = b.new_page(viewport={"width": 1000, "height": 1600}, device_scale_factor=2, user_agent=UA)
        pg2.goto(url, wait_until="domcontentloaded", timeout=60000)
        pg2.wait_for_timeout(2000)
        bloque = pg2.evaluate_handle("(art) => { const a = document.getElementById('a' + art); "
                                     "return a.closest('div.bloque') || a.parentElement; }", a.articulo)
        bloque.as_element().screenshot(path=str(out / f"art{a.articulo}_bloque.png"))
        b.close()
    print(f"ok {img} · {len(rects)} línea(s) a subrayar · {info['titulo'][:60]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
