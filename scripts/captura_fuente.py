"""Captura una FUENTE para enseñarla en un vídeo: una sentencia (por ECLI o PDF) o una noticia (por URL), a tamaño legible
en móvil y con la frase localizada para subrayarla (4-nov-2026; tipos `caso_real` y `noticia_recorte`, manuales en
engine/production/formats/CASO_REAL_SKILL.md y NOTICIA_RECORTE_SKILL.md). Sin IA y sin el Chrome del autor.

    # sentencia del CENDOJ: baja el PDF y recorta de una frase a otra
    scripts\\python-gpu.cmd scripts\\captura_fuente.py --ecli ECLI:ES:APCU:2026:323 --out <pieza>\\fuentes --nombre fallo ^
        --desde "FALLAMOS" --hasta "debemos absolver y absolvemos" --frase "debemos absolver y absolvemos"
    # o un PDF que ya tienes: --pdf ruta.pdf ; una página concreta: --pagina 2
    # nombres fuera: --tapa "Procuradora Sra. Andrés Olmeda" --tapa "Leon" (barra negra solo sobre ese texto)

    # noticia: el titular y su entradilla, con la cabecera del medio
    scripts\\python-gpu.cmd scripts\\captura_fuente.py --url https://… --out <pieza>\\fuentes --nombre titular ^
        --frase "180.000 euros" [--selector "article h1"] [--solo-titular]

Deja en --out:
    <nombre>.png    la captura; en PDF, solo la zona pedida; en web, de la cabecera al final de la entradilla
    <nombre>.json   {origen, url, ecli, cuando, ancho, alto, titulo, frases: {frase: [{x, y, w, h}]}} en px de la imagen.
                    Vale tal cual para bloques.recorte_fuente(…).
    <nombre>.txt    en PDF, el texto entero, para no volver a bajarlo al escribir el guion

Se para en lugar de saltarse nada: si la web pide captcha, muro de pago o suscripción, o la frase no está, sale con error
y lo dice (y entonces la captura la hace el autor o se usa otra fuente). Las cookies se rechazan siempre.
Datos personales: una sentencia del CENDOJ ya viene anonimizada, pero su cabecera y su fallo traen ponente, procurador y
abogado: se recorta por debajo o se tapan con --tapa. Antes de usar la captura, mírala.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"
BASE_CGPJ = "https://www.poderjudicial.es"
ESCALA_WEB = 3
ANCHO_PDF_PX = 2400   # ancho de la página entera al rasterizar: que aguante la cámara entrando en la frase (zoom 2,5) sin emborronarse

RECHAZAR = ("Rechazar todo", "Rechazar todas", "Rechazar", "No acepto", "No aceptar", "Continuar sin aceptar",
            "Solo necesarias", "Solo las necesarias", "Denegar", "Reject all", "Decline", "Reject")
ACEPTAR = ("Aceptar y leer", "Aceptar y continuar", "Aceptar todo", "Aceptar todas", "Aceptar y cerrar", "Acepto",
           "Aceptar", "Consentir", "Estoy de acuerdo", "De acuerdo", "Accept all", "Accept", "I agree", "Agree")
SIN_PULSAR = ("registr", "suscrib", "pagar", "iniciar sesión", "inicia sesión")   # «rechazar» que en realidad pide cuenta o pago
MUROS = ("suscríbete para seguir leyendo", "contenido exclusivo para suscriptores", "hazte suscriptor para",
         "verify you are human", "verifica que eres humano", "captcha", "unusual traffic")


def _baja(url: str) -> tuple[bytes, str, str]:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read(), r.headers.get("content-type", ""), r.geturl()


def pdf_de_ecli(ecli: str) -> tuple[bytes, str]:
    """ECLI → PDF del CENDOJ: viewDocument redirige a openDocument/<ref>, y de ahí sale accessToPDF con esa referencia."""
    html = _baja(f"{BASE_CGPJ}/portal/site/cgpj/viewDocument?ECLI={urllib.parse.quote(ecli, safe=':')}")[0].decode("utf-8", "replace")
    m = re.search(r"openDocument/([0-9a-f]{20,})", html)
    if not m:
        raise SystemExit(f"ERROR: el CENDOJ no da documento para {ecli}")
    url = (f"{BASE_CGPJ}/search/contenidos.action?action=accessToPDF&publicinterface=true&tab=AN&reference={m.group(1)}"
           "&encode=true&databasematch=AN")
    datos, tipo, _ = _baja(url)
    if not datos.startswith(b"%PDF"):
        raise SystemExit(f"ERROR: el CENDOJ no ha devuelto un PDF para {ecli} ({tipo})")
    return datos, url


def _normal(s: str) -> str:
    return re.sub(r"\s+", " ", s.replace("ﬁ", "fi").replace("ﬂ", "fl")).strip().lower()


def _busca(pag, frase: str) -> list:
    """Rectángulos de una frase en una página de PDF, una por línea (search_for ya parte por líneas)."""
    return pag.search_for(frase, quads=False)


def captura_pdf(a: argparse.Namespace, out: Path) -> dict:
    import pymupdf
    if a.ecli:
        datos, url = pdf_de_ecli(a.ecli)
        doc = pymupdf.open(stream=datos, filetype="pdf")
    else:
        doc, url = pymupdf.open(a.pdf), None
    (out / f"{a.nombre}.txt").write_text("\n".join(p.get_text() for p in doc), encoding="utf-8")

    def localiza(frase: str, desde_pag: int = 0):
        for i in range(desde_pag, doc.page_count):
            rs = _busca(doc[i], frase)
            if rs:
                return i, rs
        return None, []

    frases = a.frase or []
    if a.pagina:
        n = a.pagina - 1
    else:
        ref = a.desde or (frases[0] if frases else None)
        n = localiza(ref)[0] if ref else 0
        if n is None:
            raise SystemExit(f"ERROR: «{ref}» no está en el documento")
    pag = doc[n]
    y0, y1 = 0.0, pag.rect.height
    if a.desde:
        rs = _busca(pag, a.desde)
        if not rs:
            raise SystemExit(f"ERROR: «{a.desde}» no está en la página {n + 1}")
        y0 = max(0, rs[0].y0 - 3)
    if a.hasta:
        rs = _busca(pag, a.hasta)
        if not rs:
            raise SystemExit(f"ERROR: «{a.hasta}» no está en la página {n + 1}")
        y1 = min(pag.rect.height, rs[-1].y1 + 0.5)   # con más aire asoma la línea siguiente
    # márgenes del papel: del texto más a la izquierda al más a la derecha, con aire
    bloques = [b for b in pag.get_text("blocks") if b[3] >= y0 and b[1] <= y1]
    x0 = max(0, min(b[0] for b in bloques) - 22) if bloques else 0
    x1 = min(pag.rect.width, max(b[2] for b in bloques) + 22) if bloques else pag.rect.width
    k = ANCHO_PDF_PX / pag.rect.width
    for q in a.tapa or []:   # barra negra solo sobre ese texto, como un documento censurado (nombres que no deben salir)
        rs = _busca(pag, q)
        if not rs:
            raise SystemExit(f"ERROR: «{q}» (--tapa) no está en la página {n + 1}: mira el .txt y copia el texto tal cual")
        for r in rs:
            pag.draw_rect(pymupdf.Rect(r.x0 - 1, r.y0, r.x1 + 1, r.y1), color=(0, 0, 0), fill=(0, 0, 0))
    clip = pymupdf.Rect(x0, y0, x1, y1)
    pix = pag.get_pixmap(matrix=pymupdf.Matrix(k, k), clip=clip, alpha=False)
    ruta = out / f"{a.nombre}.png"
    pix.save(str(ruta))
    rects: dict[str, list[dict]] = {}
    for fr in frases:
        rs = [r for r in _busca(pag, fr) if r.y0 >= y0 and r.y1 <= y1]
        if not rs:
            raise SystemExit(f"ERROR: la frase «{fr}» no está dentro del recorte")
        rects[fr] = [{"x": round((r.x0 - x0) * k), "y": round((r.y0 - y0) * k), "w": round(r.width * k), "h": round(r.height * k)} for r in rs]
    return {"origen": "pdf", "url": url, "ecli": a.ecli, "pagina": n + 1, "paginas": doc.page_count, "ancho": pix.width,
            "alto": pix.height, "titulo": a.ecli or Path(a.pdf).name, "frases": rects}


JS_WEB = r"""([sel, frases, solo, largo]) => {
  const vis = e => { const r = e.getBoundingClientRect(), c = getComputedStyle(e);
    return r.width > 40 && r.height > 12 && c.visibility !== 'hidden' && c.display !== 'none'; };
  const h = (sel && document.querySelector(sel)) || [...document.querySelectorAll('article h1, main h1, h1')].find(vis);
  if (!h) return {error: 'no encuentro el titular (h1); pasa --selector'};
  // instantáneo: con `scroll-behavior: smooth` (GitHub, 18-nov-2026) las medidas salían de antes de llegar
  h.scrollIntoView({block: 'center', behavior: 'instant'}); window.scrollBy({top: -window.innerHeight * .15, behavior: 'instant'});
  // la entradilla: los elementos de texto que siguen al titular, hasta la primera imagen grande o el cuerpo
  let fin = h, n = h;
  for (let i = 0; !solo && i < 6; i++) { n = n.nextElementSibling || (n.parentElement && n.parentElement.nextElementSibling); if (!n || !vis(n)) break;
    const r = n.getBoundingClientRect(); if (n.querySelector('img,video,picture') || n.matches('img,figure,video') || r.height > 320) break;
    if ((n.innerText || '').trim().length > 30) { fin = n; break; } }
  const rh = h.getBoundingClientRect(), rf = fin.getBoundingClientRect();
  const encima = document.elementFromPoint(rh.x + rh.width / 2, rh.y + rh.height / 2);
  const tapado = !(encima && (h.contains(encima) || encima.contains(h)));
  const norm = s => s.replace(/\s+/g, ' ');
  const rects = {};
  for (const fr of frases) { rects[fr] = [];
    const tw = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); let t;
    while ((t = tw.nextNode())) { if (!vis(t.parentElement)) continue; const i = t.textContent.indexOf(fr); if (i < 0) continue;
      const rg = document.createRange(); rg.setStart(t, i); rg.setEnd(t, i + fr.length);
      rects[fr] = [...rg.getClientRects()].map(r => ({x: r.x, y: r.y, w: r.width, h: r.height})); break; } }
  // arriba: la cabecera del medio, si está a la vista; si no, un poco por encima del titular
  const cab = [...document.querySelectorAll('header, [class*="header" i], [class*="masthead" i], [class*="logo" i]')].filter(vis)
    .map(e => e.getBoundingClientRect()).filter(r => r.bottom <= rh.top && r.top >= -4 && r.bottom > 0);
  const y0 = cab.length ? Math.max(0, Math.min(...cab.map(r => r.top))) : Math.max(0, rh.top - 90);
  // --largo: hasta `largo` px por debajo de la cabecera (la página sigue: para recorrerla en el estudio)
  const abajo = Math.max(rf.bottom + (solo ? 6 : 26), largo ? y0 + largo : 0);
  return {clip: {x: 0, y: y0, width: window.innerWidth, height: Math.min(abajo, window.innerHeight) - y0},
          rects, tapado, titulo: norm(h.innerText || ''), texto: norm(document.body.innerText || '').slice(0, 6000).toLowerCase()};
}"""


def _rechaza_cookies(pg) -> bool:
    """Pulsa el primer «rechazar» VISIBLE. Busca por etiqueta y texto, no por rol ARIA: en el CGPJ (4-nov-2026) el aviso
    no sale en el árbol de accesibilidad, repite el botón y el primero está oculto, así que la captura salía tapada.

    29-nov-2026: en cope.es un iframe que nunca carga (url vacía) dejaba colgada para siempre la búsqueda dentro de él
    (`locator.all()` no tiene tiempo límite) y con ella la sincronización del panel, que lee las noticias de la vía rápida.
    Se saltan los marcos sin dirección (vacíos o about:blank, ahí no hay aviso de cookies) y se para a los 15 s."""
    return _pulsa_aviso(pg, RECHAZAR, SIN_PULSAR)


def _acepta_cookies(pg) -> bool:
    """Pulsa el primer «aceptar» VISIBLE del aviso de cookies (29-nov-2026, el autor: «aceptando el consentimiento de cookies
    siempre»). Solo para leer noticias (leer_noticia.py): el navegador es nuevo y vacío cada vez, sin sesión ni datos de
    nadie, y se cierra al acabar, así que aceptar no deja nada. Sirve con los avisos de «acepta o regístrate» (La Razón:
    «Aceptar y Leer GRATIS»). Nunca un botón que pida cuenta o pago, ni los «no aceptar» / «continuar sin aceptar»."""
    return _pulsa_aviso(pg, ACEPTAR, SIN_PULSAR + ("no acept", "sin acept", "rechaz", "denegar", "reject", "decline"))


def _pulsa_aviso(pg, textos: tuple[str, ...], nunca: tuple[str, ...]) -> bool:
    import time
    fin = time.monotonic() + 15
    marcos = [m for m in pg.frames if m is pg.main_frame or (m.url and m.url != "about:blank" and not m.is_detached())]
    for texto in textos:
        for marco in marcos:
            if time.monotonic() > fin:
                return False
            try:
                for bt in marco.locator("button, a, [role=button]", has_text=texto).all():
                    # «Rechazar y Registrar» (La Razón, 29-nov-2026) no rechaza: lleva a crear cuenta. Ese no se pulsa
                    if bt.is_visible() and not any(x in bt.inner_text(timeout=1000).lower() for x in nunca):
                        bt.click(timeout=1500)
                        return True
            except Exception:   # noqa: BLE001 (marcos que desaparecen o botones tapados: se prueba el siguiente)
                continue
    return False


def captura_web(a: argparse.Namespace, out: Path) -> dict:
    from playwright.sync_api import sync_playwright
    frases = a.frase or []
    with sync_playwright() as p:
        b = p.chromium.launch()
        # con --largo, la ventana es tan alta como lo que se captura (así todo cae dentro y las cajas no cambian de origen)
        alto_v = max(1100, int(a.largo or 0) + 400)
        pg = b.new_page(viewport={"width": 440, "height": alto_v}, device_scale_factor=ESCALA_WEB, user_agent=UA, locale="es-ES")
        pg.goto(a.url, wait_until="domcontentloaded", timeout=60000)
        pg.wait_for_timeout(2500)
        if _rechaza_cookies(pg):
            pg.wait_for_timeout(800)
        info = pg.evaluate(JS_WEB, [a.selector, frases, a.solo_titular, int(a.largo or 0)])
        if info.get("error"):
            raise SystemExit("ERROR: " + info["error"])
        if info.get("tapado"):
            raise SystemExit("ERROR: algo tapa el titular (¿un aviso de cookies que no se ha podido rechazar?): que la capture "
                             "el autor o usa otra fuente")
        muro = next((m for m in MUROS if m in info["texto"]), None)
        if muro:
            raise SystemExit(f"ERROR: la página pide «{muro}»: no se salta; que la capture el autor o usa otra fuente")
        clip = info["clip"]
        ruta = out / f"{a.nombre}.png"
        pg.screenshot(path=str(ruta), clip=clip)
        b.close()
    rects: dict[str, list[dict]] = {}
    for fr in frases:
        rs = info["rects"].get(fr) or []
        if not rs:
            raise SystemExit(f"ERROR: la frase «{fr}» no está tal cual en la página. Titular: {info['titulo']}")
        rects[fr] = [{"x": round((r["x"] - clip["x"]) * ESCALA_WEB), "y": round((r["y"] - clip["y"]) * ESCALA_WEB),
                      "w": round(r["w"] * ESCALA_WEB), "h": round(r["h"] * ESCALA_WEB)} for r in rs]
    return {"origen": "web", "url": a.url, "ecli": None, "ancho": round(clip["width"] * ESCALA_WEB),
            "alto": round(clip["height"] * ESCALA_WEB), "titulo": info["titulo"], "frases": rects}


def main() -> int:
    ap = argparse.ArgumentParser(description="Captura una sentencia o una noticia para enseñarla en un vídeo")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--ecli", help="sentencia del CENDOJ, p. ej. ECLI:ES:APCU:2026:323")
    g.add_argument("--pdf", help="un PDF local")
    g.add_argument("--url", help="una noticia")
    ap.add_argument("--out", required=True)
    ap.add_argument("--nombre", default="fuente")
    ap.add_argument("--frase", action="append", help="texto exacto a localizar para subrayarlo (se puede repetir)")
    ap.add_argument("--desde", help="PDF: el recorte empieza en esta frase")
    ap.add_argument("--hasta", help="PDF: el recorte acaba en esta frase")
    ap.add_argument("--pagina", type=int, help="PDF: página (1, 2…); si no, la de --desde o de la primera --frase")
    ap.add_argument("--tapa", action="append", help="PDF: tapa este texto con una barra negra, como un documento censurado (nombres; se puede repetir)")
    ap.add_argument("--selector", help="web: selector del titular si no es el primer h1")
    ap.add_argument("--solo-titular", action="store_true", help="web: corta debajo del titular, sin la entradilla (si la entradilla destapa el gancho)")
    ap.add_argument("--largo", type=int, help="web: captura LARGA, hasta N px (de la web, sin escalar) por debajo de la cabecera, "
                                              "para recorrerla en el estudio (engine/production/estudio.py, `captura:`)")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    info = captura_web(a, out) if a.url else captura_pdf(a, out)
    info["cuando"] = dt.datetime.now().isoformat(timespec="minutes")
    (out / f"{a.nombre}.json").write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{out / (a.nombre + '.png')}  {info['ancho']}x{info['alto']}  {info['titulo'][:90]}")
    print("MÍRALA antes de usarla: ni nombres ni fotos de personas.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
