"""Hojas de contacto de los bloques SVG → brands/_shared/bloques/.

- catalogo.png: los de engine/production/bloques.py (estilo legal por defecto).
- propios_<tema>.png: la biblioteca PROPIA (engine/production/bloques_propios/), una hoja por tema, en legal_claro por
  defecto; con --estilo papel o madrid_crema sale propios_<tema>_<estilo>.png (para ver cómo queda en una marca de finanzas o Madrid).

Cada bloque con valores de ejemplo, sobre el fondo de un estilo de `explica` y con su nombre debajo: es lo que mira una
sesión antes de dibujar una pieza nueva. Renderiza con Playwright y el mismo kit que el motor (escenas.pagina: fuentes
locales y colores del estilo como variables CSS). Cada celda encuadra su bloque sola (getBBox).

uso: scripts\\python-gpu.cmd scripts\\catalogo_bloques.py [--estilo papel --salida ruta.png]
     scripts\\python-gpu.cmd scripts\\catalogo_bloques.py --propios [--tema vias] [--estilo papel] [--carpeta dir]
"""
from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from engine.production import bloques as b  # noqa: E402
from engine.production import escenas as es  # noqa: E402
from engine.production.formats.explica import ESTILOS  # noqa: E402
from engine.production.formats.infografia_temas import tema_de  # noqa: E402

FOTO = REPO / "brands" / "madrid" / "piezas" / "m05_cifras-miedo" / "fotos" / "atocha_916.jpg"
COL, FILA, CAPTION, HUECO, MARGEN, NCOL = 300, 250, 58, 20, 50, 6   # 6 x 300 + 5 x 20 + 2 x 50 = 2000 px
DIR_CAT = REPO / "brands" / "_shared" / "bloques"


def muestras() -> list[tuple]:
    """(nombre, argumentos clave, svg, columnas, filas, viewBox fijo o None)"""
    T = b.t
    m = []
    tam = b.ajusta("Facturar sin cobrar IVA", 76, 900)
    m.append(("t · tono · antetitulo · subrayado", "ajusta(txt, tam, maximo) · ancho(txt, tam)",
              b.antetitulo(80, 470, "Límite por país (2026)") + T(80, 560, tam, f'Facturar {b.tono("sin cobrar IVA")}')
              + b.subrayado(80 + b.ancho("Facturar ", tam), 584, b.ancho("sin cobrar IVA", tam, 800, -1))
              + T(80, 660, 40, "texto secundario en TENUE", b.TENUE, 700, 0), 2, 1, None))
    m.append(("check · cruz", "(cx, cy, r=46, ident)", b.check(300, 900) + b.cruz(440, 900), 1, 1, None))
    m.append(("equis · tachon", "equis(cx, cy, r) · tachon(x1, y1, x2, y2)",
              b.moneda(250, 900, 70) + b.equis(250, 900, 80)
              + T(400, 920, 60, "30 laborables") + b.tachon(390, 900, 810, 896), 1, 1, None))
    m.append(("candado", "(cx, cy, s, ident, abierto)", b.candado(300, 900) + b.candado(480, 900, abierto=True), 1, 1, None))
    m.append(("estrella · moneda", "moneda(cx, cy, r, txt, arriba)",
              b.estrella(200, 900, 60) + b.moneda(360, 900, 60) + b.moneda(600, 900, 130, "600 €", "HASTA"), 1, 1, None))
    m.append(("documento · renglones", "(x, y, w, h, contenido, banda, rotulo)",
              b.documento(200, 700, 360, 440, b.renglones(240, 800, 280, 6, 44), giro=-3, rotulo="AVISO"), 1, 1, None))
    m.append(("calendario", "(x, y, num, etiqueta, s, id_num)", b.calendario(300, 700, "14", "días naturales"), 1, 1, None))
    m.append(("sello", "(cx, cy, txt, color, tam, sub, redondo)",
              b.sello(400, 800, "VOLUNTARIO", b.ACENTO, 64) + b.sello(400, 1010, "CESE", tam=58, sub="INMEDIATO", redondo=True, giro=-12),
              1, 1, None))
    pantalla = (T(195, 172, 104, "23:47", b.TINTA, 800, -3, "middle")
                + T(195, 216, 25, "martes, fuera de horario", b.TINTA, 600, 0, "middle", extra="fill-opacity:.6")
                + b.renglones(60, 300, 270, 5, 44))
    m.append(("movil", "(x, y, contenido, s) · pantalla 22-368", b.movil(300, 600, pantalla), 1, 2, None))
    m.append(("flecha", "(x1, y1, x2, y2, curva, discontinua)",
              b.flecha(200, 1000, 600, 900) + b.flecha(200, 1150, 600, 1150, curva=-0.2, discontinua=True), 1, 1, None))
    rodillo = ('<path d="M84 -78 L72 -128" stroke="var(--panel)" stroke-width="10" stroke-linecap="round"/>'
               '<rect x="20" y="-160" width="104" height="34" rx="14" fill="var(--acento)"/>')
    m.append(("persona", "(cx, cy, s, color, brazo, gorra, extra)",
              b.persona(200, 900) + b.persona(460, 900, brazo="arriba", gorra=True, extra=rodillo, color=b.PAPEL)
              + b.persona(760, 900, brazo="ambos", espejo=True), 1, 1, None))
    m.append(("tarjeta · ficha", "ficha(cx, cy, nombre, cc|icono)",
              b.tarjeta(100, 760, 300, 280, contenido=T(250, 920, 64, "85.000 €", b.ACENTO, 800, -2, "middle"))
              + b.ficha(580, 900, "Portugal", "pt"), 1, 1, None))
    fl = "".join(b.bandera(cc, 80 + (i % 7) * 140, 700 + (i // 7) * 150, 110)
                 + T(135 + (i % 7) * 140, 830 + (i // 7) * 150, 30, cc, b.TENUE, 700, 1, "middle") for i, cc in enumerate(b.BANDERAS))
    m.append(("bandera", "(cc, x, y, w) · " + " ".join(b.BANDERAS), fl, 2, 1, None))
    m.append(("barras", "(filas [(cc, etiqueta, valor, texto)], x0, x1, y0, paso)",
              b.barras([("pt", "Portugal", 15000, "15.000 €"), ("de", "Alemania", 25000, "25.000 €"),
                        ("it", "Italia", 85000, "85.000 €"), ("es", "España", 0, "0 €")]), 2, 1, None))
    m.append(("linea_tiempo", "(hitos [(fecha, texto)], x, y0, paso, destaca)",
              b.linea_tiempo([("dic 2024", "fin del plazo"), ("ene 2025", "1.er aviso"), ("mar 2026", "decide ir al TJUE"),
                              ("may 2026", "demanda (C-504/26)"), ("HOY", "sin sentencia")]), 2, 1, None))
    m.append(("medidor", "(k, n, x, y, etiqueta, linea, sombra)",
              b.medidor(3, etiqueta="MIEDO") + b.medidor(5, x=80, y=985, etiqueta="RIESGO", ident="med_k2")
              + b.medidor(1, n=8, x=80, y=1065, r=12, paso=40, ident="med_k3"), 2, 1, None))
    m.append(("hemiciclo", "(total, si, cx, cy, r0, r1, filas, grupos)",
              b.hemiciclo() + T(526, 1140, 130, "339", b.ACENTO, 800, -4, "end") + T(548, 1140, 56, "a favor"), 2, 1, None))
    (xi, yi), (xd, yd) = b.platillos(inclina=6)
    m.append(("balanza · platillos", "(cx, y, media, caida, alto, inclina)",
              b.balanza(inclina=6) + b.check(xi, yi - 70, 40) + b.cruz(xd, yd - 70, 40), 2, 1, None))
    m.append(("foto_sangre", "(href, ident, arriba, abajo)",
              b.foto_sangre(FOTO.as_uri()) + b.medidor(2, x=80, y=1050, etiqueta="MIEDO", linea="#fff", sombra=True)
              + T(80, 1260, 200, "18:13", b.ACENTO, extra=b.SOMBRA_FOTO) + T(80, 1360, 62, "y en diciembre, a las 17:48",
                                                                           "#fff", extra=b.SOMBRA_FOTO),
              1, 2, "0 0 1080 1920"))
    m.append(("factura (tique=False / True)", "(x, y, w, lineas [(concepto, importe, detalle)], total)",
              b.factura(60, 600, 470, [("Pintura", "1.500 €", "piso de 70 m²"), ("IVA 21 %", "260 €")], giro=-2)
              + b.factura(570, 600, 470, [("Compra", "−46 €", "bebida, comida"), ("Personal", "−28 €"),
                                          ("Alquiler y luz", "−14 €")], titulo="De cada 100 €", total=("Quedan", "≈12 €"),
                          tique=True, ident="tique"), 2, 1, None))
    m.append(("tarjetas_ab", "(a, b) · dict(nombre, valor, arriba, abajo, cc, color)",
              b.tarjetas_ab({"nombre": "ITALIA", "cc": "it", "arriba": "hasta", "valor": "85.000 €", "abajo": "al año"},
                            {"nombre": "ESPAÑA", "cc": "es", "valor": "0 €", "abajo": "IVA desde el primer euro",
                             "color": b.ROJO}), 2, 1, None))
    m.append(("opciones", "(a, b, pregunta) · dict(palabra, sub, nombre, cc)",
              b.opciones({"palabra": "COBRAR", "sub": "no cobrar IVA", "nombre": "ITALIA", "cc": "it"},
                         {"palabra": "DEDUCIR", "sub": "deducirte el IVA", "nombre": "ESPAÑA", "cc": "es"}), 2, 2, None))
    # orden para que la rejilla (6 columnas, `dense`) quede sin huecos: 4 filas de piezas y datos y abajo las grandes
    orden = ["t ·", "check", "equis", "candado", "estrella", "documento", "calendario", "sello", "flecha", "persona",
             "tarjeta ·", "bandera", "barras", "medidor", "linea_tiempo", "hemiciclo", "balanza", "tarjetas_ab", "opciones",
             "foto_sangre", "movil", "factura"]
    return sorted(m, key=lambda x: next(i for i, o in enumerate(orden) if x[0].startswith(o)))


AJUSTA_JS = """() => {
  for (const s of document.querySelectorAll('svg.celda')) {
    if (s.dataset.fija) continue;
    const r = s.querySelector('g.b').getBBox();
    const pad = Math.max(r.width, r.height) * 0.06 + 14;
    let w = r.width + 2 * pad, h = r.height + 2 * pad;
    const k = s.clientWidth / s.clientHeight;        // misma proporción que la celda, y nada de iconos gigantes
    w = Math.max(w, h * k, 420 * k); h = w / k;
    s.setAttribute('viewBox', `${r.x + r.width / 2 - w / 2} ${r.y + r.height / 2 - h / 2} ${w} ${h}`);
  }
}"""


def muestras_propias(tema: str) -> list[tuple]:
    """Las muestras de un tema de la biblioteca propia (el ejemplo de cada ficha), con sus parámetros de pie."""
    import inspect

    from engine.production import bloques_propios as bp
    out = []
    for fi in bp.fichas(tema):
        params = ", ".join(n for n in inspect.signature(fi.fn).parameters)
        out.append((fi.nombre, f"({params})", fi.ejemplo(), fi.celda[0], fi.celda[1], None))
    return out


def pagina(estilo: str, muestras_=None, titulo: str = "Bloques SVG · engine/production/bloques.py") -> str:
    e = ESTILOS[estilo]
    muestras_ = muestras() if muestras_ is None else muestras_
    variables = ";".join(f"--{k}:{v}" for k, v in {"fuerte": e["fuerte"], "texto": e["texto"], **(e.get("vars") or {})}.items())
    tema = {**tema_de({"id": "catalogo"}), "acento": e["acento"]}
    ancho = NCOL * COL + (NCOL - 1) * HUECO + 2 * MARGEN
    css = f"""
:root{{{variables}}}
html,body{{width:{ancho}px;height:auto;overflow:visible;background:{e['fondo']}}}
body{{padding:{MARGEN - 10}px {MARGEN}px {MARGEN}px}}
h1{{font:800 40px 'Inter';color:{e['fuerte']};letter-spacing:-1px;margin:0 0 4px}}
.sub{{font:600 20px 'Inter';color:var(--tenue);margin:0 0 22px}}
.rejilla{{display:grid;grid-template-columns:repeat({NCOL},{COL}px);grid-auto-rows:{FILA + CAPTION}px;gap:{HUECO}px;
grid-auto-flow:dense}}
.c{{display:flex;flex-direction:column;border-radius:16px;background:rgba(255,255,255,.035);overflow:hidden}}
.c svg{{flex:1;width:100%;min-height:0}}
svg text{{font-family:'Inter';font-weight:800}}
.n{{font:800 24px 'Inter';color:{e['fuerte']};padding:6px 12px 0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.a{{font:600 15px 'Inter';color:var(--tenue);padding:1px 12px 8px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
"""
    celdas = []
    for nombre, args, svg, cols, filas, vista in muestras_:
        fija = f' viewBox="{vista}" data-fija="1"' if vista else ' viewBox="0 0 1080 1920"'
        celdas.append(f'<div class="c" style="grid-column:span {cols};grid-row:span {filas}">'
                      f'<svg class="celda"{fija} xmlns="http://www.w3.org/2000/svg"><g class="b">{svg}</g></svg>'
                      f'<div class="n">{nombre}</div><div class="a">{b.esc(args)}</div></div>')
    cuerpo = (f'<svg width="0" height="0" style="position:absolute">{b.DEFS}</svg>'
              f'<h1>{b.esc(titulo)}</h1>'
              f'<div class="sub">estilo «{estilo}» · cada bloque devuelve un str SVG; ids para animar en su docstring</div>'
              f'<div class="rejilla">{"".join(celdas)}</div>')
    return es.pagina(tema, cuerpo, css=css)


def capturar(paginas: list[tuple[str, Path]]) -> None:
    """[(html, png)]: cada página en el mismo Chromium, a página completa."""
    from playwright.sync_api import sync_playwright

    errores: list[str] = []
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
        nav = p.chromium.launch()
        pg = nav.new_page(viewport={"width": NCOL * COL + (NCOL - 1) * HUECO + 2 * MARGEN, "height": 300})
        pg.on("pageerror", lambda e: errores.append(str(e)))
        for k, (doc, salida) in enumerate(paginas):
            html = Path(tmp) / f"catalogo{k}.html"
            html.write_text(doc, encoding="utf-8")
            salida.parent.mkdir(parents=True, exist_ok=True)
            pg.goto(html.as_uri(), wait_until="load")
            pg.evaluate(es._ESPERA_JS)
            pg.evaluate(AJUSTA_JS)
            pg.screenshot(path=str(salida), full_page=True)
            print("catálogo:", salida)
        nav.close()
    for e in errores:
        print("AVISO JS", e)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--estilo", choices=list(ESTILOS),
                    help="estilo de explica (por defecto: legal para bloques.py y legal_claro para los propios)")
    ap.add_argument("--salida", help="PNG del catálogo de bloques.py (por defecto brands/_shared/bloques/catalogo.png)")
    ap.add_argument("--propios", action="store_true", help="la biblioteca propia: una hoja por tema")
    ap.add_argument("--tema", help="con --propios: solo este tema (vias, naturaleza, casa, gente, dinero…)")
    ap.add_argument("--carpeta", default=str(DIR_CAT), help="con --propios: dónde dejar las hojas")
    a = ap.parse_args()
    if a.propios:
        from engine.production import bloques_propios as bp
        estilo = a.estilo or "legal_claro"
        temas = [a.tema] if a.tema else list(bp.TEMAS)
        suf = "" if estilo == "legal_claro" else f"_{estilo}"
        capturar([(pagina(estilo, muestras_propias(tm), f"Biblioteca propia · {bp.TEMAS[tm]} · bloques_propios/{tm}.py"),
                   Path(a.carpeta) / f"propios_{tm}{suf}.png") for tm in temas])
    else:
        capturar([(pagina(a.estilo or "legal"), Path(a.salida) if a.salida else DIR_CAT / "catalogo.png")])
    for aviso in b.AVISOS:
        print("AVISO", aviso)


if __name__ == "__main__":
    main()
