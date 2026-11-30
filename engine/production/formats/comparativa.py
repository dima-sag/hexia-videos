"""Formato COMPARATIVA de precios entre países: "¿Dónde rinde más tu sueldo?".

La métrica no es el precio (monedas distintas = no se compara nada) sino los
**minutos de trabajo con el salario mínimo** que cuesta cada cosa en cada país:
precio ÷ (salario mínimo mensual ÷ horas legales al mes) × 60.

Vídeo (1080x1920, ~25-35 s, estructura v2 — el dato fuerte en el fotograma 0):
  - gancho: el contraste más bestia (un producto, el país donde más rinde vs el
    que menos) a pantalla completa, con los números contando;
  - una ronda por producto: barras de minutos que crecen país a país, el que más
    rinde en verde y el que menos en rojo, precio local y en euros;
  - cierre: tabla-mapa de calor con todo + veredicto + "¿y en tu país?" (se guarda).
Salidas como el formato infografía: _FINAL.mp4, _SIN_MUSICA.mp4, _portada.png,
carrusel/, _PUBLISH.txt (con fuentes), _TIKTOK.txt y _publicar.json.

Spec (YAML):
    id, tema: dinero, titulo, subtitulo, firma, fecha_datos: "octubre 2026"
    paises:  [{cc, ciudad, moneda, simbolo, decimales, por_eur, salario_mes, horas_semana,
               salario_nota, fuentes: {clave: url}}]
    items:   [{clave, nombre, emoji, unidad, precios: {cc: valor}, nota, fuente,
               metrica: pct (opcional, % del salario mensual), decimales, pie}]
    pie_tabla: texto bajo la tabla final
    video:   {gancho: {item, voz}, rondas: [claves], voces: {clave: "…"}, cierre: {voz}, …voz/modelo/ajustes}
"""

from __future__ import annotations

import json
import re
import subprocess
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from typing import Any

import requests
import yaml

from engine.core.paths import repo_root, salida_pieza
from engine.production.assembler import ffmpeg_bin, probe_duration
from engine.production.formats import infografia_video as iv
from engine.production.formats.infografia_temas import GOOGLE_FONTS, tema_de
from engine.production.html_render import esc_html, render_html_to_png

W, H, FPS = 1080, 1920, 30
ROJO = (255, 93, 93)
_FUENTES_DIR = repo_root() / "brands" / "_shared" / "fonts"
_HEAD = f'<!doctype html><html><head><meta charset="utf-8"><link href="{GOOGLE_FONTS}" rel="stylesheet">'
FILA_Y0, FILA_FIN, BARRA_MAX = 470, 1490, 700
SUBT_Y = 330


def _fila_alto(n: int) -> int:
    """Alto de cada fila de la ronda: caben n países dentro de la zona segura."""
    return min(200, (FILA_FIN - FILA_Y0) // n)


# ---------- cálculo y formato ----------

def horas_mes(pais: dict) -> float:
    return pais["horas_semana"] * 52 / 12


def minutos_trabajo(precio: float, pais: dict) -> float:
    return precio / (pais["salario_mes"] / horas_mes(pais)) * 60


def valor(precio: float, pais: dict, item: dict) -> float:
    """Minutos de trabajo; con `metrica: pct` (gastos mensuales como el alquiler),
    % del salario mínimo mensual: 9.000 minutos no se leen, "82 % del sueldo" sí."""
    if item.get("metrica") == "pct":
        return precio / pais["salario_mes"] * 100
    return minutos_trabajo(precio, pais)


def fmt_valor(v: float, item: dict) -> str:
    return f"{round(v)} %" if item.get("metrica") == "pct" else fmt_min(v)


def fmt_valor_corto(v: float, item: dict) -> str:
    return f"{round(v)} %" if item.get("metrica") == "pct" else fmt_min_corto(v)


def fmt_min(m: float) -> str:
    if m < 59.5:
        return f"{max(1, round(m))} min"
    h, r = divmod(round(m), 60)
    return f"{h} h" if r == 0 else f"{h} h {r} min"


def fmt_min_corto(m: float) -> str:
    if m < 59.5:
        return f"{max(1, round(m))} min"
    h, r = divmod(round(m), 60)
    return f"{h}h" if r == 0 else f"{h}h {r:02d}m"


def _num(v: float, dec: int) -> str:
    s = f"{v:,.{dec}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def fmt_local(v: float, pais: dict, codigo: bool = True, decimales: int | None = None) -> str:
    n = _num(v, int(pais.get("decimales", 0) if decimales is None else decimales))
    if pais["moneda"] == "EUR":
        return f"{n} €"
    return f"{pais.get('simbolo', '$')}{n}" + (f" {pais['moneda']}" if codigo else "")


def fmt_eur(v: float, pais: dict) -> str:
    e = v / pais["por_eur"]
    return f"{_num(e, 0 if e >= 100 else 2)} €"


def tabla(spec: dict) -> dict[str, dict[str, float]]:
    """{item: {cc: minutos (o % del sueldo con `metrica: pct`)}} con los datos del spec."""
    paises = {p["cc"]: p for p in spec["paises"]}
    return {it["clave"]: {cc: valor(v, paises[cc], it) for cc, v in it["precios"].items()} for it in spec["items"]}


# ---------- recursos gráficos ----------

@lru_cache(maxsize=64)
def _f(familia: str, tam: int, peso: str = "ExtraBold"):
    from PIL import ImageFont
    nombre = {"inter": "Inter-Variable.ttf", "brico": "BricolageGrotesque-Variable.ttf"}[familia]
    f = ImageFont.truetype(str(_FUENTES_DIR / nombre), tam)
    try:
        f.set_variation_by_name(peso)
    except Exception:  # noqa: BLE001 — si no existe el estilo se queda el de por defecto
        pass
    return f


def _hex(c: str) -> tuple[int, int, int]:
    c = c.lstrip("#")
    return int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)


@lru_cache(maxsize=32)
def _bandera(cc: str, ancho: int):
    from PIL import Image, ImageDraw
    r = requests.get(f"https://flagcdn.com/w320/{cc.lower()}.png", timeout=30)
    r.raise_for_status()
    im = Image.open(BytesIO(r.content)).convert("RGBA")
    im = im.resize((ancho, int(ancho * im.height / im.width)), Image.LANCZOS)
    m = Image.new("L", (im.width * 2, im.height * 2), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, m.width - 1, m.height - 1), radius=12, fill=255)
    im.putalpha(m.resize(im.size, Image.LANCZOS))
    return im


def _emojis(emojis: list[str], lado: int) -> dict[str, Any]:
    """Emojis de Twemoji (SVG) rasterizados a `lado` px con Chromium."""
    from PIL import Image
    from playwright.sync_api import sync_playwright
    out = {}
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": lado, "height": lado})
        for e in dict.fromkeys(emojis):
            cod = "-".join(f"{ord(c):x}" for c in e if ord(c) != 0xFE0F)
            url = f"https://cdn.jsdelivr.net/gh/jdecked/twemoji@15.1.0/assets/svg/{cod}.svg"
            pg.set_content(f'<html><body style="margin:0;background:transparent"><img src="{url}" '
                           f'style="width:{lado}px;height:{lado}px"></body></html>', wait_until="networkidle")
            out[e] = Image.open(BytesIO(pg.screenshot(omit_background=True))).convert("RGBA")
        b.close()
    return out


def _texto(fr, xy, txt: str, fuente, color, *, ancla: str = "la", sombra: bool = True) -> None:
    from PIL import ImageDraw
    d = ImageDraw.Draw(fr)
    if sombra:
        d.text((xy[0] + 2, xy[1] + 4), txt, font=fuente, fill=(0, 0, 0), anchor=ancla)
    d.text(xy, txt, font=fuente, fill=color, anchor=ancla)


def _fondo(t: dict):
    """Fondo liso del tema con un degradado radial suave (no plano, no distrae)."""
    from PIL import Image, ImageDraw, ImageFilter
    base = Image.new("RGB", (W, H), t["fondo_rgb"])
    luz = Image.new("L", (W, H), 0)
    ImageDraw.Draw(luz).ellipse((-300, -200, W + 300, 1100), fill=60)
    luz = luz.filter(ImageFilter.GaussianBlur(220))
    claro = tuple(min(255, c + 40) for c in t["fondo_rgb"])
    return Image.composite(Image.new("RGB", (W, H), claro), base, luz)


# ---------- segmentos ----------

def _seg_gancho(spec: dict, t: dict, emoji_img, dur: float, t_revela: float = 1.2):
    """Fotograma 0 = el dato: el producto y el primer país ya con su cifra (nada de
    contadores a cero en la primera imagen). Por defecto el primero es el que MENOS
    rinde (lo más impactante, `gancho.primero: peor`); el contraste entra en
    `t_revela` —cuando la voz lo nombra— con su cifra subiendo: la revelación a
    mitad del gancho es lo que retiene."""
    paises = {p["cc"]: p for p in spec["paises"]}
    g = spec["video"]["gancho"]
    mins = tabla(spec)[g["item"]]
    mejor, peor = min(mins, key=mins.get), max(mins, key=mins.get)
    item = next(i for i in spec["items"] if i["clave"] == g["item"])
    bg = _fondo(t)
    acento = t["acento_rgb"]

    emoji_g = emoji_img.resize((300, 300))
    promesa = g.get("promesa", "Al final: dónde rinde más tu sueldo")

    def linea(fr, cc, color, y, valor, dy=0):
        p = paises[cc]
        band = _bandera(cc, 96)
        fr.paste(band, (W // 2 - 300, y + dy - band.height // 2 + 4), band)
        _texto(fr, (W // 2 - 180, y + dy), p["ciudad"], _f("inter", 56, "Bold"), t["texto_rgb"], ancla="lm")
        _texto(fr, (W // 2, y + dy + 140), fmt_valor(valor, item), _f("brico", 150), color, ancla="mm")

    def frame(tt: float):
        fr = bg.copy()
        e = 1.0 + 0.06 * (1 - iv._ease(tt / 0.3))
        im = emoji_g.resize((int(300 * e), int(300 * e)))
        fr.paste(im, ((W - im.width) // 2, 150 - (im.height - 300) // 2), im)
        _texto(fr, (W // 2, 545), g.get("titulo", f"{item['nombre'].upper()}"), _f("brico", 92), t["texto_rgb"], ancla="mm")
        primero, segundo = (peor, mejor) if g.get("primero", "peor") == "peor" else (mejor, peor)
        color = {mejor: acento, peor: ROJO}
        linea(fr, primero, color[primero], 690, mins[primero])
        u = (tt - t_revela) / 0.9
        if u > 0:
            linea(fr, segundo, color[segundo], 1000, max(1.0, mins[segundo] * iv._ease(u)),
                  int((1 - iv._rebote(u * 2.5)) * 60))
        _texto(fr, (W // 2, 1300), "de trabajo con el salario mínimo", _f("inter", 40, "SemiBold"), t["suave_rgb"], ancla="mm")
        # Promesa de recompensa: el veredicto llega al final (bucle abierto → se quedan)
        _texto(fr, (W // 2, 1400), promesa, _f("inter", 44, "ExtraBold"), acento, ancla="mm")
        return fr
    return frame


def _seg_ronda(spec: dict, t: dict, item: dict, emoji_img, dur: float, subt=None, *,
               n_ronda: int = 0, total_rondas: int = 0):
    """Barras de minutos de trabajo que crecen país a país; verde el que más rinde,
    rojo el que menos; precio local (grande, legible en el móvil) y en euros a la
    derecha; contador "2/4" arriba para que se note el avance."""
    from PIL import ImageDraw
    paises = spec["paises"]
    fila = _fila_alto(len(paises))
    barra_h = int(fila * 0.38)
    mins = tabla(spec)[item["clave"]]
    mmax = max(mins.values())
    mejor, peor = min(mins, key=mins.get), max(mins, key=mins.get)
    bg = _fondo(t)
    gris = tuple(int(c * 0.55 + f * 0.45) for c, f in zip(t["suave_rgb"], t["fondo_rgb"]))
    em = emoji_img.resize((120, 120))
    fin_barras = 0.25 + len(paises) * 0.12 + 0.7
    f_ciudad, f_precio, f_eur = _f("inter", 38, "Bold"), _f("inter", 34, "SemiBold"), _f("inter", 26, "Medium")

    def frame(tt: float):
        fr = bg.copy()
        d = ImageDraw.Draw(fr)
        dy = int((1 - iv._rebote(tt / 0.35)) * 40)
        fr.paste(em, (64, 170 + dy), em)
        _texto(fr, (204, 172 + dy), item["nombre"], _f("brico", 84), t["texto_rgb"])
        _texto(fr, (206, 272 + dy), item.get("unidad", "minutos de trabajo con el salario mínimo"),
               _f("inter", 30, "Medium"), t["suave_rgb"])
        if total_rondas:
            _texto(fr, (W - 64, 200 + dy), f"{n_ronda}/{total_rondas}", _f("brico", 52), t["acento_rgb"], ancla="ra")
        revelado = tt > fin_barras
        for k, p in enumerate(paises):
            cc = p["cc"]
            y0 = FILA_Y0 + k * fila
            u = iv._ease((tt - 0.25 - k * 0.12) / 0.7)
            if u <= 0:
                continue
            band = _bandera(cc, 66)
            fr.paste(band, (64, y0 + 4), band)
            _texto(fr, (148, y0 + 2), p["ciudad"], f_ciudad, t["texto_rgb"])
            precio = item["precios"][cc]
            local = fmt_local(precio, p, decimales=item.get("decimales"))
            if p["moneda"] == "EUR":
                _texto(fr, (W - 64, y0 + 4), local, f_precio, t["suave_rgb"], ancla="ra", sombra=False)
            else:
                eur = f"  ≈ {fmt_eur(precio, p)}"
                x_eur = W - 64 - int(f_eur.getlength(eur))
                _texto(fr, (W - 64, y0 + 10), eur, f_eur, t["tenue_rgb"], ancla="ra", sombra=False)
                _texto(fr, (x_eur, y0 + 4), local, f_precio, t["suave_rgb"], ancla="ra", sombra=False)
            ancho = max(14, int(BARRA_MAX * mins[cc] / mmax * u))
            color = gris
            if revelado and cc == mejor:
                color = t["acento_rgb"]
            elif revelado and cc == peor:
                color = ROJO
            y_b = y0 + 56
            d.rounded_rectangle((64, y_b, 64 + ancho, y_b + barra_h), radius=18, fill=color)
            _texto(fr, (64 + ancho + 18, y_b + barra_h // 2), fmt_valor(mins[cc] * u, item), _f("brico", 54),
                   color if revelado and cc in (mejor, peor) else t["texto_rgb"], ancla="lm")
        if revelado and tt - fin_barras > 0.1:
            for cc, txt, col in ((mejor, "RINDE MÁS", t["acento_rgb"]), (peor, "RINDE MENOS", ROJO)):
                k = [p["cc"] for p in paises].index(cc)
                y0 = FILA_Y0 + k * fila
                ciudad = next(p["ciudad"] for p in paises if p["cc"] == cc)
                x = 148 + int(f_ciudad.getlength(ciudad)) + 16
                ancho_tag = int(_f("inter", 22, "ExtraBold").getlength(txt)) + 24
                d.rounded_rectangle((x, y0 + 8, x + ancho_tag, y0 + 44), radius=10, fill=col)
                _texto(fr, (x + 12, y0 + 26), txt, _f("inter", 22, "ExtraBold"), t["fondo_rgb"], ancla="lm", sombra=False)
        _texto(fr, (64, FILA_Y0 + len(paises) * fila + 6), item.get("pie") or spec.get(
               "pie", "Salario mínimo legal y precios oficiales · " + spec.get("fecha_datos", "")),
               _f("inter", 24, "Medium"), t["tenue_rgb"], sombra=False)
        if subt:
            subt.pintar(fr, tt)
        return fr
    return frame


def _seg_png(png: Path, dur: float):
    from PIL import Image
    src = Image.open(png).convert("RGB")

    def frame(tt: float):
        z = 1.0 + 0.05 * (1 - iv._ease(tt / 0.35)) + 0.012 * iv._suave(tt / dur)
        bw, bh = W / z, H / z
        return src.resize((W, H), Image.BILINEAR, box=((W - bw) / 2, (H - bh) / 2, (W + bw) / 2, (H + bh) / 2))
    return frame


def _seg_cierre_loop(png: Path, celda: tuple[float, float, float, float], frame0, dur: float, t_zoom: float,
                     fundido: float = 0.45):
    """Tabla final y, desde `t_zoom` (cuando la voz dice la ciudad del gancho), zoom
    hasta la celda del gancho que se funde con el primer fotograma: al repetirse el
    reel parece que sigue (loop). El último fotograma ES el primero."""
    from PIL import Image
    src = Image.open(png).convert("RGB")
    x0, y0, x1, y1 = celda
    cx_c, cy_c = (x0 + x1) / 2, (y0 + y1) / 2
    s_obj = min(0.7 * W / (x1 - x0), 0.4 * H / (y1 - y0))
    destino = (W / 2, 830)  # donde está la cifra grande en el primer fotograma del gancho
    t_zoom = min(t_zoom, dur - fundido - 0.3)

    def frame(tt: float):
        if tt < t_zoom:
            z = 1.0 + 0.05 * (1 - iv._ease(tt / 0.35))
            bw, bh = W / z, H / z
            bx, by = (W - bw) / 2, (H - bh) / 2
        else:
            u = iv._suave((tt - t_zoom) / (dur - t_zoom))
            z = 1.0 + (s_obj - 1.0) * u
            # la celda viaja de su sitio en la tabla al sitio de la cifra del gancho
            px, py = cx_c + (destino[0] - cx_c) * u, cy_c + (destino[1] - cy_c) * u
            bw, bh = W / z, H / z
            bx = min(max(cx_c - px / z, 0), W - bw)
            by = min(max(cy_c - py / z, 0), H - bh)
        fr = src.resize((W, H), Image.BILINEAR, box=(bx, by, bx + bw, by + bh))
        a = (tt + 1 / FPS - (dur - fundido)) / fundido
        if a > 0:
            fr = Image.blend(fr, frame0, min(1.0, iv._ease(a)))
        return fr
    return frame


def render_tabla(html: str, out: Path, celda_id: str | None = None) -> tuple[Path, tuple | None]:
    """Renderiza la tabla (2x y reescalada) y devuelve la caja de una celda en px del vídeo."""
    from PIL import Image
    from playwright.sync_api import sync_playwright
    out.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": W, "height": H}, device_scale_factor=2)
        pg.set_content(html, wait_until="networkidle")
        pg.evaluate("async () => { await document.fonts.ready; }")
        pg.wait_for_timeout(300)
        caja = None
        if celda_id:
            r = pg.evaluate(f"() => {{ const e = document.getElementById('{celda_id}'); if (!e) return null;"
                            f" const b = e.getBoundingClientRect(); return [b.x, b.y, b.x + b.width, b.y + b.height]; }}")
            caja = tuple(r) if r else None
        pg.screenshot(path=str(out))
        b.close()
    Image.open(out).convert("RGB").resize((W, H), Image.LANCZOS).save(out)
    return out, caja


# ---------- tabla final (HTML) ----------

def _css(t: dict, w: int, h: int) -> str:
    return f"""*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:{w}px;height:{h}px;overflow:hidden;background:{t['fondo']};color:{t['texto']};font-family:'Inter',sans-serif}}
h1{{font-family:'Bricolage Grotesque';font-weight:800;letter-spacing:-.03em;line-height:1.0}}
h1 em{{font-style:normal;color:{t['acento']}}}
.sub{{color:{t['suave']}}}
table{{border-collapse:separate;border-spacing:7px;width:100%;table-layout:fixed}}
col.it{{width:205px}}
td.c b,td.c span{{white-space:nowrap}}
td,th{{text-align:center;border-radius:14px}}
th img{{width:58px;border-radius:8px;display:block;margin:0 auto 6px}}
th{{font-weight:700;color:{t['suave']}}}
td.it{{text-align:left;font-weight:700}}
td.c b{{display:block;font-family:'Bricolage Grotesque';font-weight:800}}
td.c span{{color:rgba(255,255,255,.75)}}
.pie{{color:{t['tenue']}}}
"""


def _color_celda(rank: float) -> str:
    """0 = el que más rinde (verde) → 1 = el que menos (rojo)."""
    v, a, r = (46, 196, 120), (232, 160, 40), (230, 72, 72)
    ini, fin, u = (v, a, rank * 2) if rank <= 0.5 else (a, r, (rank - 0.5) * 2)
    c = [int(ini[i] + (fin[i] - ini[i]) * u) for i in range(3)]
    return f"rgb({c[0]},{c[1]},{c[2]})"


def html_tabla(spec: dict, t: dict, w: int, h: int, *, compacta: bool = False, cta: str = "") -> str:
    paises = spec["paises"]
    n = len(paises)
    tb = tabla(spec)
    # Veredicto: suma de "veces lo que cuesta donde más rinde" por producto (relativo,
    # así se pueden mezclar minutos y % del sueldo sin que un producto pese más)
    medias = {p["cc"]: sum(tb[i["clave"]][p["cc"]] / min(tb[i["clave"]].values()) for i in spec["items"]) for p in paises}
    gana = min(medias, key=medias.get)
    f_min = (32 if compacta else 36) - (3 if n > 5 else 0)
    f_precio = (17 if compacta else 20) - (1 if n > 5 else 0)
    cab = "".join(f'<th style="font-size:{(24 if compacta else 26) - (2 if n > 5 else 0)}px">'
                  f'<img src="https://flagcdn.com/w160/{p["cc"]}.png">{esc_html(p["ciudad"])}</th>' for p in paises)
    filas = []
    for it in spec["items"]:
        valores = tb[it["clave"]]
        orden = sorted(valores, key=valores.get)
        celdas = "".join(
            f'<td class="c" id="c-{it["clave"]}-{p["cc"]}" style="background:{_color_celda(orden.index(p["cc"]) / max(1, len(orden) - 1))};'
            f'padding:{20 if compacta else 22}px 3px"><b style="font-size:{f_min}px">'
            f'{fmt_valor_corto(valores[p["cc"]], it)}</b><span style="font-size:{f_precio}px">'
            f'{fmt_local(it["precios"][p["cc"]], p, codigo=False, decimales=it.get("decimales"))}</span></td>' for p in paises)
        filas.append(f'<tr><td class="it" style="font-size:{27 if compacta else 28}px">{it["emoji"]} {esc_html(it["nombre"])}</td>{celdas}</tr>')
    ganador = next(p for p in paises if p["cc"] == gana)
    titulo = re.sub(r"[*](.+?)[*]", lambda m: f"<em>{m.group(1)}</em>", esc_html(spec["titulo"]))
    return f"""{_HEAD}<style>{_css(t, w, h)}</style></head><body>
<div style="padding:{0 if compacta else 160}px 44px 0 44px;{f'height:{h}px;display:flex;flex-direction:column;justify-content:center' if compacta else ''}">
<h1 style="font-size:{76 if compacta else 92}px">{titulo}</h1>
<div class="sub" style="font-size:{26 if compacta else 30}px;margin-top:14px">{esc_html(spec['subtitulo'])}</div>
<table style="margin-top:{24 if compacta else 40}px"><colgroup><col class="it">{'<col>' * n}</colgroup><tr><th></th>{cab}</tr>{''.join(filas)}</table>
<div style="margin-top:{28 if compacta else 40}px;font-size:{40 if compacta else 44}px;font-weight:800;font-family:'Bricolage Grotesque'">
Donde más rinde el sueldo mínimo: <span style="color:{t['acento']}">{esc_html(ganador['ciudad'])}</span></div>
<div class="pie" style="margin-top:14px;font-size:{18 if compacta else 22}px">{esc_html(spec.get('pie_tabla') or
'Minutos de trabajo con el salario mínimo legal · precios oficiales')} · {esc_html(spec.get('fecha_datos', ''))} ·
fuentes en la descripción · {esc_html(spec.get('firma', ''))}</div>
{f'<div style="margin-top:34px;font-size:58px;font-weight:800;font-family:{chr(39)}Bricolage Grotesque{chr(39)};color:{t["acento"]}">{esc_html(cta)}</div>' if cta else ''}
</div></body></html>"""


# ---------- descripción ----------

def caption(spec: dict) -> str:
    paises = {p["cc"]: p for p in spec["paises"]}
    tb = tabla(spec)
    band = lambda cc: "".join(chr(0x1F1E6 + ord(c) - ord("a")) for c in cc)  # noqa: E731
    lineas = [spec.get("caption_linea1") or re.sub(r"[*]", "", spec["titulo"]), "",
              f"Minutos de trabajo con el salario mínimo de cada país ({spec.get('fecha_datos', '')}):", ""]
    for it in spec["items"]:
        partes = " · ".join(f"{band(cc)} {fmt_valor(m, it)}" for cc, m in tb[it["clave"]].items())
        extra = f" ({it['nota_caption']})" if it.get("nota_caption") else ""
        lineas.append(f"{it['emoji']} {it['nombre']}{extra}: {partes}")
    lineas += ["", "Salario mínimo usado: " + " · ".join(
        f"{band(cc)} {fmt_local(p['salario_mes'], p)}/mes, {p['horas_semana']} h/sem" for cc, p in paises.items())]
    lineas += ["", spec.get("pregunta", "¿Cuánto te cuesta a ti? Dime tu país y tu sueldo 👇")]
    lineas += ["", " ".join(spec.get("hashtags", [])[:5])]
    fuentes = sorted({re.sub(r"^https?://(www\.)?", "", u).split("/")[0]
                      for p in spec["paises"] for u in (p.get("fuentes") or {}).values()}
                     | {re.sub(r"^https?://(www\.)?", "", it["fuente"]).split("/")[0] for it in spec["items"] if it.get("fuente")})
    if fuentes:
        lineas += ["", "Fuentes: " + ", ".join(fuentes)]
    return "\n".join(lineas).strip()


# ---------- producción ----------

def _sub_html(palabras: list[str], activa: int, t: dict) -> str:
    txt = " ".join(f'<b style="color:{t["acento"]}">{esc_html(p)}</b>' if k == activa else esc_html(p)
                   for k, p in enumerate(palabras))
    return (f'{_HEAD}<style>*{{margin:0}}body{{width:{W}px;height:{H}px;background:transparent}}'
            f'.ln{{position:absolute;left:70px;right:70px;top:{SUBT_Y}px;text-align:center;'
            f"font-family:'Bricolage Grotesque';font-weight:800;font-size:62px;line-height:1.05;color:#fff;"
            f'-webkit-text-stroke:3px rgba(0,0,0,.9);paint-order:stroke fill;text-shadow:0 6px 24px rgba(0,0,0,.6)}}'
            f'</style></head><body><div class="ln">{txt}</div></body></html>')


def producir(spec_path: Path, *, brand: str = "ejemplo", log: Any = None) -> Path:
    from PIL import Image, ImageDraw

    from engine.core.brand_loader import load_brand
    from engine.production.musica import _musica, credito_musica

    spec = yaml.safe_load(Path(spec_path).read_text(encoding="utf-8"))
    vid = spec["id"]
    out_dir = salida_pieza(brand, vid)
    (out_dir / "voz").mkdir(parents=True, exist_ok=True)
    t = tema_de(spec)
    for c in ("texto", "suave", "tenue", "acento", "fondo"):
        t[f"{c}_rgb"] = _hex(t[c])
    items = {i["clave"]: i for i in spec["items"]}
    cfg = spec["video"]
    rondas = cfg.get("rondas") or list(items)

    # Voz: gancho + una frase por ronda + cierre
    voz = load_brand(brand)["production"]["voice"]
    voz = {**voz, **({"voice_id": cfg["voz"]} if cfg.get("voz") else {}),
           "model": cfg.get("modelo") or voz.get("model"), "ajustes": cfg.get("ajustes")}
    textos = [cfg["gancho"]["voz"]] + [cfg["voces"][r] for r in rondas] + [cfg["cierre"]["voz"]]
    clips = [iv._tts(x, voz, out_dir / "voz", float(cfg.get("velocidad", 1.0))) for x in textos]
    dur_voz = [probe_duration(c) for c in clips]

    # Subtítulos de las rondas (palabra activa resaltada)
    off = 0.15
    trozos = [iv._trozos(iv._palabras(clips[k + 1], cfg["voces"][r])) for k, r in enumerate(rondas)]
    claves, htmls = [], []
    for k, trs in enumerate(trozos):
        for j, tr in enumerate(trs):
            pals = [w["display"] for w in tr["words"]]
            for a in range(len(pals)):
                claves.append((k, j, a))
                htmls.append(_sub_html(pals, a, t))
    capas = iv._capas(htmls)
    capa = {c: capas[i][0] for i, c in enumerate(claves)}

    emojis = _emojis([i["emoji"] for i in spec["items"]], 360)
    mins_g0 = tabla(spec)[cfg["gancho"]["item"]]
    cc_gancho = max(mins_g0, key=mins_g0.get) if cfg["gancho"].get("primero", "peor") == "peor" else min(mins_g0, key=mins_g0.get)
    tabla_png, celda_loop = render_tabla(html_tabla(spec, t, W, H, cta=cfg.get("cta_final", "¿Y en tu país? Comenta 👇")),
                                         out_dir / f"{vid}_tabla.png", f"c-{cfg['gancho']['item']}-{cc_gancho}")

    # El país que menos rinde entra cuando la voz lo nombra (tiempos de Whisper del gancho)
    mins_g = tabla(spec)[cfg["gancho"]["item"]]
    cc_seg = (min if cfg["gancho"].get("primero", "peor") == "peor" else max)(mins_g, key=mins_g.get)
    ciudad_seg = next(p["ciudad"] for p in spec["paises"] if p["cc"] == cc_seg)
    pal_g = iv._palabras(clips[0], cfg["gancho"]["voz"])
    primera = ciudad_seg.split()[0].lower()
    t_revela = next((w["start"] + 0.05 for w in pal_g if w["text"].strip(",.:;…¿?").lower() == primera), 1.2)
    d_g = max(dur_voz[0] + 0.3, t_revela + 1.3)
    segs = [(_seg_gancho(spec, t, emojis[items[cfg["gancho"]["item"]]["emoji"]], d_g, t_revela), d_g, 0.05)]
    if log:
        log.info("comparativa_gancho", extra={"t_revela": round(t_revela, 2), "dur": round(d_g, 2)})
    for k, r in enumerate(rondas):
        n = len(spec["paises"])
        d = max(dur_voz[k + 1] + off + 0.35, 0.25 + n * 0.12 + 0.7 + 1.4)
        estados = []
        for j, tr in enumerate(trozos[k]):
            fin = trozos[k][j + 1]["start"] if j + 1 < len(trozos[k]) else tr["end"] + 0.3
            for a, w in enumerate(tr["words"]):
                hasta = tr["words"][a + 1]["start"] if a + 1 < len(tr["words"]) else fin
                img, x, y = capa[(k, j, a)]
                estados.append((tr["start"] + off, w["start"] + off, hasta + off, img, x, y))
        segs.append((_seg_ronda(spec, t, items[r], emojis[items[r]["emoji"]], d, iv._Subtitulos(estados),
                                n_ronda=k + 1, total_rondas=len(rondas)), d, off))

    # Cierre: tabla + llamada a comentar; con `loop`, cuando la voz nombra la ciudad del
    # gancho se hace zoom a su celda y se funde con el primer fotograma (el reel "sigue").
    if cfg.get("loop", True) and celda_loop:
        ciudad_g = next(p["ciudad"] for p in spec["paises"] if p["cc"] == cc_gancho).split()[0].lower()
        pal_c = iv._palabras(clips[-1], cfg["cierre"]["voz"])
        t_ciudad = next((w["start"] for w in pal_c if w["text"].strip(",.:;…¿?").lower() == ciudad_g), dur_voz[-1] - 0.8)
        d_c = max(dur_voz[-1] + off + 0.15, off + t_ciudad + 1.2)
        frame0 = segs[0][0](0.0)
        segs.append((_seg_cierre_loop(tabla_png, celda_loop, frame0, d_c, off + t_ciudad), d_c, off))
    else:
        d_c = max(dur_voz[-1] + off + 2.6, 4.0)
        segs.append((_seg_png(tabla_png, d_c), d_c, off))

    portada = out_dir / f"{vid}_portada.png"
    segs[0][0](d_g).save(portada)  # con los dos países ya revelados

    total = sum(d for _, d, _ in segs)
    voces, t0 = [], 0.0
    for (_, d, o), clip in zip(segs, clips):
        voces.append((clip, t0 + o))
        t0 += d
    musica = _musica(spec)
    fade = 0.15 if cfg.get("loop", True) else 1.4  # en loop la música no se apaga: el final enlaza con el principio
    audio = iv._audio(voces, musica, total, out_dir / "_audio.m4a", fade_out=fade)
    audio_voz = iv._audio(voces, None, total, out_dir / "_audio_voz.m4a", fade_out=fade)

    video = out_dir / "_video.mp4"
    ff = subprocess.Popen([ffmpeg_bin(), "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "19",
                           "-pix_fmt", "yuv420p", str(video)], stdin=subprocess.PIPE)
    previo, tg, n_total = None, 0, int(round(total * FPS))
    for fn, d, _ in segs:
        for i in range(int(round(d * FPS))):
            fr = fn(i / FPS)
            if previo is not None and i < iv.EMPUJE:
                dx = int(iv._ease((i + 1) / (iv.EMPUJE + 1)) * W)
                lienzo = Image.new("RGB", (W, H), t["fondo_rgb"])
                lienzo.paste(previo, (-dx, 0))
                lienzo.paste(fr, (W - dx, 0))
                fr = lienzo
            ImageDraw.Draw(fr).rectangle((0, 0, int(W * tg / max(1, n_total)), 7), fill=t["acento_rgb"])
            ff.stdin.write(fr.tobytes())
            ultimo, tg = fr, tg + 1
        previo = ultimo
    ff.stdin.close()
    if ff.wait() != 0:
        raise RuntimeError("FFmpeg vídeo falló")
    final = out_dir / f"{vid}_FINAL.mp4"
    for pista, dest in ((audio, final), (audio_voz, out_dir / f"{vid}_SIN_MUSICA.mp4")):
        r = subprocess.run([ffmpeg_bin(), "-y", "-v", "error", "-i", str(video), "-i", str(pista), "-c:v", "copy",
                            "-c:a", "copy", "-shortest", "-movflags", "+faststart", str(dest)],
                           capture_output=True, text=True, timeout=300, stdin=subprocess.DEVNULL)
        if r.returncode != 0:
            raise RuntimeError(f"FFmpeg mux falló:\n{(r.stderr or '')[-800:]}")
    video.unlink(missing_ok=True)

    # Carrusel 4:5: portada (gancho), una por producto (recorte de la ronda) y la tabla
    carr = out_dir / "carrusel"
    carr.mkdir(exist_ok=True)
    Image.open(portada).convert("RGB").crop((0, 100, W, 100 + 1350)).save(carr / f"{vid}_01.png")
    for k, r in enumerate(rondas):
        fn = _seg_ronda(spec, t, items[r], emojis[items[r]["emoji"]], 10.0, n_ronda=k + 1, total_rondas=len(rondas))
        fn(9.0).crop((0, 150, W, 150 + 1350)).save(carr / f"{vid}_{k + 2:02d}.png")
    render_html_to_png(html_tabla(spec, t, W, 1350, compacta=True), carr / f"{vid}_{len(rondas) + 2:02d}.png",
                       W, 1350, transparent=False)

    texto = sin_musica = spec.get("caption_texto") or caption(spec)   # texto a mano (legible) antes que el automático
    credito = credito_musica(musica)
    if credito:
        texto += "\n\n" + credito
    if len(texto) > 2200:
        raise ValueError(f"caption de {len(texto)} caracteres (>2200)")
    (out_dir / f"{vid}_PUBLISH.txt").write_text(texto + "\n", encoding="utf-8")
    # TikTok (y subida manual a Instagram con audio de la app): va la versión solo voz, sin crédito
    (out_dir / f"{vid}_TIKTOK.txt").write_text(sin_musica + "\n", encoding="utf-8")
    meta = {"id": vid, "caption": texto, "user_tags": [], "colaboradores": spec.get("colaboradores", [])[:3],
            "video": str(final), "video_sin_musica": str(out_dir / f"{vid}_SIN_MUSICA.mp4"),
            "portada": str(portada), "carrusel": sorted(str(p) for p in carr.glob(f"{vid}_*.png"))[:10],
            "titulo_youtube": (re.sub(r"[*]", "", spec["titulo"]) + " #shorts")[:100]}
    (out_dir / f"{vid}_publicar.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    if log:
        log.info("comparativa_ok", extra={"id": vid, "duracion_s": round(total, 1)})
    return final
