"""Reel animado del formato INFOGRAFÍA, a ritmo de redes: gancho → un segmento por
restaurante → lista final para guardar. Voz por segmento (ElevenLabs) + música
con ducking. Objetivo: 30-40 s; las fotos cambian al empezar frase (no a ritmo fijo).

Cada fotograma se compone en Python (Pillow) y va por tubería a FFmpeg:
  - gancho: mosaico a sangre de las fotos + banda con el título (centro o arriba
    según la variante del tema) — es también la portada del reel;
  - restaurante: fondo = su foto desenfocada; tarjeta con sus 3 fotos, una por
    frase de la voz, con zoom lento y continuo y fundido corto (sin golpes de zoom:
    marean, feedback del autor); subtítulos de 2-3 palabras sobre la foto con la palabra
    que suena resaltada (Whisper + guion alineado); ficha (país, nombre, nota,
    dato, pide / precio) que entra con rebote; índice de sitios abajo;
  - cierre: la lista completa (lo que se guarda).
Sale en dos versiones: <id>_FINAL.mp4 (voz + música, para publicar por API) y
<id>_SIN_MUSICA.mp4 (solo voz, para subir a mano y poner un audio de tendencia).
Transiciones: empuje lateral rápido. Barra de progreso arriba.
Los textos se maquetan en HTML (Playwright) y se recortan por línea.

Spec (además de lo del formato estático):
    video:
      voz: "<voice_id>"            # opcional; por defecto la voz de la marca
      modelo: eleven_multilingual_v2   # los clones profesionales (Rafa) solo están afinados para v2/turbo/flash
      ajustes: {stability: 0.45, similarity_boost: 0.85, style: 0.15, speed: 1.15}   # speed nativo (0.7-1.2)
      velocidad: 1.0               # atempo extra tras la síntesis (1.0 = nada)
      gancho: {voz: "Cinco restaurantes para dar la vuelta al mundo sin salir de Madrid."}
      cierre: {voz: "Guárdalo y mándaselo a quien te vas a llevar."}
    items:
      - {..., destaca: "...", pide: "...", precio: "...", voz: "Italia: Baldoria, ..."}
    presentador: {mascota: madrono, pos: dcha, escala: 0.55}   # opcional (7-nov-2026, el autor: «es el muñeco del canal»)
La mascota con `presentador` (mascotas/presentador.py) se pinta encima del vídeo hecho, con la voz de la marca (la
suya): el título del gancho va arriba, la foto de cada sitio se acorta (CARD_H_PRES) y la ficha deja libre su
hueco a la derecha. Sin
`presentador.lineas` (por frase: gancho, sitios, cierre), hace los gestos de `_gestos` (asombro en el gancho,
señala la foto o pulgar en cada sitio, pícaro al final); `presentador.extra`, ajustes de partida del muñeco (el oso:
`arbolLado: 1` deja el madroño por fuera, lejos de la ficha).
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

from engine.production import voice
from engine.production.assembler import ffmpeg_bin, probe_duration
from engine.production.html_render import esc_html

W, H, FPS = 1080, 1920, 30
CARD_X, CARD_Y, CARD_W, CARD_H = 60, 140, 960, 1040
CARD_H_PRES = 860   # con presentador: la ficha sube y la mascota (pies en y=1430) cabe a su lado
FICHA_DCHA_PRES = 470   # margen derecho de la ficha con presentador (el hueco de la mascota, a pos dcha)
INDICE_Y, INDICE_LADO, INDICE_GAP = 1650, 140, 18
SUBT_Y = CARD_Y + CARD_H - 250
EMPUJE = 7          # fotogramas del empuje lateral entre segmentos (~0,23 s)


def _ease(x: float) -> float:
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


def _suave(x: float) -> float:
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def _rebote(x: float) -> float:
    """easeOutBack: pasa un poco del destino y vuelve (entrada con rebote)."""
    x = min(max(x, 0.0), 1.0)
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


# ---------- voz ----------

def _tts(texto: str, voz: dict[str, Any], dest_dir: Path, velocidad: float = 1.0,
         pausa_max: float | None = None) -> Path:
    """Voz cacheada por texto + voz + ajustes. `velocidad` acelera sin cambiar el tono. Sin el silencio que ElevenLabs
    deja delante y detrás de cada frase (como en `explica`: escenas._recorta_silencio) y, con `pausa_max`
    (`video.pausa_max` del spec), con las pausas de dentro acortadas: 7-nov-2026, m30-m32 y b17-b19 salían con un
    13-23 % de silencio."""
    from engine.production.escenas import _recorta_silencio
    ajustes = {**voice.DEFAULT_VOICE_SETTINGS, **(voz.get("ajustes") or {})}
    # el idioma solo entra en la clave si se pide: sin él, la clave (y la voz cacheada) es la de siempre
    idioma = f"|{voz['idioma']}" if voz.get("idioma") else ""
    # con la voz gratuita de los kits (voice.firma_libre), otra toma: si luego pone su clave, no se reutiliza esta
    clave = hashlib.md5(f"{voz['voice_id']}|{voz.get('model')}|{sorted(ajustes.items())}|{texto}{idioma}"
                        f"{voice.firma_libre()}".encode()).hexdigest()[:14]
    crudo = dest_dir / f"voz_{clave}.mp3"
    if not crudo.exists():
        voice.synthesize(texto, voz["voice_id"], crudo, model_id=voz.get("model") or voice.DEFAULT_MODEL,
                         voice_settings=ajustes, language_code=voz.get("idioma"))
    if abs(velocidad - 1.0) < 0.01:
        return _recorta_silencio(crudo, pausa_max)
    dest = dest_dir / f"voz_{clave}_x{int(velocidad * 100)}.m4a"
    if not dest.exists():
        r = subprocess.run([ffmpeg_bin(), "-y", "-v", "error", "-i", str(crudo), "-af", f"atempo={velocidad:.3f}",
                            "-c:a", "aac", "-b:a", "192k", str(dest)], capture_output=True, text=True, timeout=120,
                           stdin=subprocess.DEVNULL)
        if r.returncode != 0:
            raise RuntimeError(f"FFmpeg atempo falló: {(r.stderr or '')[-300:]}")
    return _recorta_silencio(dest, pausa_max)


def _palabras(clip: Path, texto: str) -> list[dict[str, Any]]:
    """Tiempos de cada palabra del guion en el audio (Whisper + alineado). Cacheado."""
    cache = clip.with_suffix(".palabras.json")
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    from engine.production import align, transcriber
    asr = transcriber.transcribe(clip, language="es")
    pal = align.align_script_words(texto, asr)
    cache.write_text(json.dumps(pal, ensure_ascii=False), encoding="utf-8")
    return pal


# ---------- capas de texto (HTML → recortes por línea) ----------

def _capas(htmls: list[str]) -> list[list[tuple[Any, int, int]]]:
    """Renderiza cada HTML transparente a 1080x1920 y devuelve, por HTML, los
    recortes RGBA de sus elementos `.ln` con su posición (x, y)."""
    from io import BytesIO

    from PIL import Image
    from playwright.sync_api import sync_playwright

    out = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
        for html in htmls:
            pg.set_content(html, wait_until="networkidle")
            pg.evaluate("async () => { await document.fonts.ready; }")
            cajas = pg.evaluate("""() => [...document.querySelectorAll('.ln')].map(e => {
                const r = e.getBoundingClientRect(); return [r.x, r.y, r.width, r.height]; })""")
            lienzo = Image.open(BytesIO(pg.screenshot(omit_background=True))).convert("RGBA")
            lineas = []
            for x, y, w, h in cajas:
                x0, y0 = max(0, int(x) - 16), max(0, int(y) - 16)
                x1, y1 = min(W, int(x + w) + 16), min(H, int(y + h) + 16)
                lineas.append((lienzo.crop((x0, y0, x1, y1)), x0, y0))
            out.append(lineas)
        b.close()
    return out


def _css_comun(fuente_css: str, t: dict) -> str:
    sombra = "0 2px 18px rgba(0,0,0,.55)" if t["oscuro"] else "0 1px 10px rgba(255,255,255,.35)"
    return f"""{fuente_css}
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:{W}px;height:{H}px;background:transparent;font-family:'Inter',sans-serif;color:{t['texto']}}}
.ln{{text-shadow:{sombra}}}
.etiqueta{{font-weight:600;letter-spacing:.2em;color:{t['acento']};text-transform:uppercase}}
h1{{font-family:{t['fuente_titulo']};font-weight:{t['peso_titulo']};line-height:1.0;letter-spacing:{t['espaciado_titulo']}}}
h1 em{{font-style:normal;color:{t['acento']}}}
.pais{{display:flex;align-items:center;gap:14px;font-weight:600;letter-spacing:.16em;text-transform:uppercase;color:{t['acento']}}}
.pais img{{border-radius:5px;object-fit:cover}}
.nombre{{font-family:{t['fuente_titulo']};font-weight:{t['peso_titulo']};line-height:1.02;letter-spacing:{t['espaciado_titulo']}}}
.estrella,.lab{{color:{t['acento']}}}
.lab{{font-weight:700;letter-spacing:.14em;font-size:.78em;margin-right:10px}}
.sep{{color:{t['tenue']};margin:0 12px}}
.num{{font-family:{t['fuente_titulo']};font-weight:{t['peso_titulo']};font-size:40px;letter-spacing:0;color:{t['texto']};margin-right:6px}}
.subt{{position:absolute;left:80px;right:80px;top:{CARD_Y + t.get('card_h', CARD_H) - 250}px;text-align:center;font-family:'Bricolage Grotesque','Inter',sans-serif;
      font-weight:800;font-size:68px;line-height:1.05;letter-spacing:-.01em;color:#fff;
      -webkit-text-stroke:3px rgba(0,0,0,.9);paint-order:stroke fill;text-shadow:0 6px 24px rgba(0,0,0,.6)}}
.subt b{{color:{t['acento']};font-weight:800}}
"""


def html_gancho(spec: dict, head: str, css: str, titulo_html: str, banda: tuple[int, int, int]) -> str:
    y0, y1, pad = banda
    return f"""{head}<style>{css}
.banda{{position:absolute;left:64px;right:64px;top:{y0 + pad}px;height:{y1 - y0 - pad}px;display:flex;flex-direction:column;justify-content:center}}
</style></head><body><div class="banda">
  <div class="ln etiqueta" style="font-size:25px">{esc_html(spec.get('etiqueta', ''))}</div>
  <h1 class="ln" style="font-size:88px;margin-top:18px">{titulo_html}</h1>
  <div class="ln" style="font-size:31px;margin-top:20px;opacity:.85">{esc_html(spec['subtitulo'])}</div>
</div></body></html>"""


def html_item(it: dict, n: int, head: str, css: str, bandera: str, card_h: int = CARD_H, derecha: int = 110,
              tam_nombre: int = 86, tam_pais: int = 29) -> str:
    info = []
    if it.get("pide"):
        info.append(f'<span class="lab">PIDE</span>{esc_html(it["pide"])}')
    if it.get("precio"):
        info.append(f'<span class="lab">PRECIO</span>{esc_html(it["precio"])}')
    if it.get("ojo"):
        info.append(f'<span class="lab">OJO</span>{esc_html(it["ojo"])}')
    filas_info = "".join(f'<div class="ln" style="font-size:32px;margin-top:10px">{x}</div>' for x in info)
    destaca = (f'<div class="ln" style="font-size:38px;margin-top:16px;font-weight:600">'
               f'{esc_html(it["destaca"])}</div>') if it.get("destaca") else ""
    return f"""{head}<style>{css}
.txt{{position:absolute;left:64px;right:{derecha}px;top:{CARD_Y + card_h + 32}px}}
</style></head><body>
<div class="txt">
  <div class="ln pais" style="font-size:{tam_pais}px"><span class="num">{n:02d}</span>{bandera}{esc_html(it.get('etiqueta', ''))}</div>
  <div class="ln nombre" style="font-size:{tam_nombre}px;margin-top:6px">{esc_html(it['nombre'])}</div>
  <div class="ln" style="font-size:35px;font-weight:600;margin-top:12px"><span class="estrella">★</span> {it['_nota_txt']}<span class="sep">·</span>{it['_resenas_txt']} reseñas</div>
  {destaca}{filas_info}
</div></body></html>"""


def html_subtitulo(palabras: list[str], activa: int, head: str, css: str) -> str:
    txt = " ".join(f"<b>{esc_html(p)}</b>" if k == activa else esc_html(p) for k, p in enumerate(palabras))
    return f"{head}<style>{css}</style></head><body><div class=\"ln subt\">{txt}</div></body></html>"


# ---------- imágenes de base ----------

def _cubrir(im, w: int, h: int, foco: tuple[float, float] = (0.5, 0.5)):
    """Recorte tipo `cover` al aspecto w:h (sin escalar)."""
    sw, sh = im.size
    esc = max(w / sw, h / sh)
    cw, ch = w / esc, h / esc
    x0 = (sw - cw) * foco[0]
    y0 = (sh - ch) * foco[1]
    return im.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch)))


def _mascara_redonda(w: int, h: int, r: int):
    from PIL import Image, ImageDraw
    m = Image.new("L", (w * 2, h * 2), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w * 2 - 1, h * 2 - 1), radius=r * 2, fill=255)
    return m.resize((w, h), Image.LANCZOS)


def _fondo_item(foto, t: dict):
    from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
    bg = _cubrir(foto, W, H).resize((W, H), Image.BILINEAR).filter(ImageFilter.GaussianBlur(38))
    liso = Image.new("RGB", (W, H), t["fondo_rgb"])
    if t["oscuro"]:
        bg = Image.blend(ImageEnhance.Brightness(bg).enhance(0.42), liso, 0.25)
    else:
        bg = Image.blend(bg, liso, 0.78)
    grad = Image.new("L", (1, H))
    for y in range(H):
        grad.putpixel((0, y), int((150 if t["oscuro"] else 120) * _suave((y - 900) / 900)))
    velo = Image.new("RGBA", (W, H), t["fondo_rgb"] + (0,))
    velo.putalpha(grad.resize((W, H)))
    bg = Image.alpha_composite(bg.convert("RGBA"), velo)
    sombra = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sombra).rounded_rectangle((CARD_X, CARD_Y + 22, CARD_X + CARD_W, CARD_Y + t.get("card_h", CARD_H) + 22),
                                             radius=40, fill=(0, 0, 0, 170 if t["oscuro"] else 70))
    return Image.alpha_composite(bg, sombra.filter(ImageFilter.GaussianBlur(28))).convert("RGB")


def layout_gancho(n: int, t: dict) -> tuple[list[tuple[int, int, int, int]], tuple[int, int, int]]:
    """Mosaico a sangre + banda del título. Devuelve (teselas, (banda_y0, banda_y1, relleno_sup))."""
    a = n // 2
    arriba, abajo = (n - a, a) if t["mosaico_invertido"] else (a, n - a)
    g = 6
    if t["variante"] == "arriba":
        banda = (0, 700, 170)               # el texto empieza bajo la cabecera de Instagram
        filas = ((arriba, 706, 1310), (abajo, 1316, H))
    else:
        banda = (760, 1180, 0)
        filas = ((arriba, 0, 754), (abajo, 1186, H))
    cajas = []
    for k, y0, y1 in filas:
        if k <= 0:
            continue
        ancho = (W - g * (k - 1)) / k
        for j in range(k):
            x0 = round(j * (ancho + g))
            cajas.append((x0, y0, round(x0 + ancho), y1))
    return cajas, banda


# ---------- segmentos ----------

def _caja(cx: float, cy: float, bw: float, bh: float, sw: int, sh: int) -> tuple[float, float, float, float]:
    """Caja de recorte centrada en (cx, cy) y metida dentro de la imagen fuente."""
    bw, bh = min(bw, sw), min(bh, sh)
    x0 = min(max(cx - bw / 2, 0.0), sw - bw)
    y0 = min(max(cy - bh / 2, 0.0), sh - bh)
    return (x0, y0, x0 + bw, y0 + bh)


def _pegar_fundido(frame, img, x: int, y: int, a: float) -> None:
    if a >= 0.999:
        frame.paste(img, (x, y), img)
    elif a > 0:
        frame.paste(img, (x, y), img.getchannel("A").point(lambda v, a=a: int(v * a)))


class _Lineas:
    """Líneas que entran escalonadas con rebote."""

    def __init__(self, lineas, inicio: float = 0.12, paso: float = 0.06, dur: float = 0.32, dy: int = 34):
        self.lineas, self.inicio, self.paso, self.dur, self.dy = lineas, inicio, paso, dur, dy

    def pintar(self, frame, t: float) -> None:
        for i, (img, x, y) in enumerate(self.lineas):
            u = (t - self.inicio - i * self.paso) / self.dur
            if u <= 0:
                continue
            _pegar_fundido(frame, img, x, y + int((1 - _rebote(u)) * self.dy), min(1.0, u * 2.2))


class _Subtitulos:
    """Trozos de 2-3 palabras sobre la foto; la palabra que suena, resaltada."""

    def __init__(self, estados: list[tuple[float, float, float, Any, int, int]]):
        self.estados = estados  # (inicio_trozo, desde, hasta, img, x, y)

    def pintar(self, frame, t: float) -> None:
        for t_trozo, a, b, img, x, y in self.estados:
            if a <= t < b:
                u = (t - t_trozo) / 0.14
                _pegar_fundido(frame, img, x, y + int((1 - _rebote(u)) * 22), min(1.0, u * 2.5))
                return


def _seg_gancho(fotos: list, lineas, dur: float, t: dict):
    from PIL import Image
    cajas, _ = layout_gancho(len(fotos), t)
    fuentes = []
    for f, (x0, y0, x1, y1) in zip(fotos, cajas):
        w, h = x1 - x0, y1 - y0
        fuentes.append(_cubrir(f, w, h).resize((int(w * 1.18), int(h * 1.18)), Image.LANCZOS))
    texto = _Lineas(lineas, inicio=-1.0)  # el título está desde el primer fotograma (es la portada)

    def frame(tt: float):
        fr = Image.new("RGB", (W, H), t["fondo_rgb"])
        z = 1.18 - 0.16 * _ease(tt / dur)
        for k, (src, (x0, y0, x1, y1)) in enumerate(zip(fuentes, cajas)):
            w, h = x1 - x0, y1 - y0
            sw, sh = src.size
            bw, bh = w * 1.18 / z, h * 1.18 / z
            cx = sw / 2 + (k % 2 * 2 - 1) * 0.03 * sw * _suave(tt / dur)
            fr.paste(src.resize((w, h), Image.BILINEAR, box=_caja(cx, sh / 2, bw, bh, sw, sh)), (x0, y0))
        texto.pintar(fr, tt)
        return fr
    return frame


def _indice(miniaturas: list, actual: int, t: dict):
    """Tira inferior con los sitios de la lista; el actual resaltado. Rellena la
    franja de abajo (bajo el texto de Instagram no se pierde nada; en TikTok,
    Shorts y la portada se ve) y anima a ver la lista entera."""
    from PIL import Image, ImageDraw, ImageEnhance
    n = len(miniaturas)
    capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    x0 = (W - (n * INDICE_LADO + (n - 1) * INDICE_GAP)) // 2
    mascara = _mascara_redonda(INDICE_LADO, INDICE_LADO, 22)
    dr = ImageDraw.Draw(capa)
    for k, m in enumerate(miniaturas):
        x = x0 + k * (INDICE_LADO + INDICE_GAP)
        im = m if k == actual else ImageEnhance.Brightness(m).enhance(0.4 if t["oscuro"] else 0.75)
        capa.paste(im.convert("RGBA"), (x, INDICE_Y), mascara)
        if k == actual:
            dr.rounded_rectangle((x - 6, INDICE_Y - 6, x + INDICE_LADO + 5, INDICE_Y + INDICE_LADO + 5),
                                 radius=27, outline=t["acento_rgb"], width=5)
    return capa


def cortes_en_frases(n_fotos: int, dur: float, inicios_frase: list[float], *, margen: float = 0.6,
                     minimo: float = 1.2) -> list[float]:
    """Instantes de cambio de foto: el reparto uniforme del segmento, pero movido al
    comienzo de frase (trozo de subtítulo) más cercano para que la imagen cambie
    cuando cambia lo que se dice. Sin frase cerca, se queda el reparto uniforme."""
    cortes: list[float] = []
    for k in range(1, n_fotos):
        objetivo = dur * k / n_fotos
        cerca = [s for s in inicios_frase if abs(s - objetivo) <= margen]
        c = min(cerca, key=lambda s: abs(s - objetivo)) if cerca else objetivo
        if c - (cortes[-1] if cortes else 0.0) >= minimo and dur - c >= minimo:
            cortes.append(c)
    return cortes


def _seg_item(fotos: list, lineas, dur: float, sentido: int, t: dict, indice=None,
              tipos: list | None = None, subtitulos: _Subtitulos | None = None,
              cortes: list[float] | None = None):
    """Tarjeta con las fotos del sitio: una por tramo (los `cortes` caen en los
    comienzos de frase de la voz), movimiento lento y continuo —zoom a velocidad
    constante, alterno, sin saltos— y fundido corto entre fotos."""
    from PIL import Image
    bg = _fondo_item(fotos[0], t)
    if indice is not None:
        bg = Image.alpha_composite(bg.convert("RGBA"), indice).convert("RGB")
    card_h = t.get("card_h", CARD_H)
    focos = [(0.5, 0.25) if tp == "fachada" else (0.5, 0.5) for tp in (tipos or [None] * len(fotos))]
    srcs = [_cubrir(f, CARD_W, card_h, fo).resize((int(CARD_W * 1.12), int(card_h * 1.12)), Image.LANCZOS)
            for f, fo in zip(fotos, focos)]
    limites = [0.0] + list(cortes if cortes is not None else [dur * k / len(srcs) for k in range(1, len(srcs))]) + [dur]
    srcs = srcs[: len(limites) - 1]
    mascara = _mascara_redonda(CARD_W, card_h, 40)
    texto = _Lineas(lineas)
    fundido = 0.2

    def foto(k: int, u: float):
        src = srcs[k]
        sw, sh = src.size
        z = 1.0 + 0.06 * (u if k % 2 == 0 else 1 - u)
        bw, bh = sw / z, sh / z
        lado = sentido if k % 2 == 0 else -sentido
        cx = sw / 2 + lado * (sw - sw / 1.06) / 2 * (u - 0.5)
        return src.resize((CARD_W, card_h), Image.BILINEAR, box=_caja(cx, sh / 2, bw, bh, sw, sh))

    def frame(tt: float):
        fr = bg.copy()
        k = max(i for i in range(len(srcs)) if limites[i] <= tt) if tt >= 0 else 0
        a, b = limites[k], limites[k + 1]
        tarjeta = foto(k, (tt - a) / (b - a))
        if k > 0 and tt - a < fundido:
            tarjeta = Image.blend(foto(k - 1, 1.0), tarjeta, (tt - a) / fundido)
        dy = int((1 - _ease(tt / 0.4)) * 50)
        fr.paste(tarjeta, (CARD_X, CARD_Y + dy), mascara)
        if subtitulos:
            subtitulos.pintar(fr, tt)
        texto.pintar(fr, tt)
        return fr
    return frame


def _seg_imagen(png: Path, dur: float):
    from PIL import Image
    src = Image.open(png).convert("RGB")

    def frame(tt: float):
        z = 1.0 + 0.06 * (1 - _ease(tt / 0.35)) + 0.015 * _suave(tt / dur)
        bw, bh = W / z, H / z
        box = ((W - bw) / 2, (H - bh) / 2, (W + bw) / 2, (H + bh) / 2)
        return src.resize((W, H), Image.BILINEAR, box=box)
    return frame


# ---------- montaje ----------

def _audio(voces: list[tuple[Path, float]], musica: Path | None, total: float, dest: Path,
           fade_out: float = 1.4, volumen_musica: float = 0.6, musica_baja: str | None = None) -> Path:
    """Voces en su segundo + música en bucle (agachada bajo la voz) → m4a a -14 LUFS. `volumen_musica`: 0,6 en los
    cortos; más baja en los largos (formats/largo.py), que se escuchan 10 minutos."""
    cmd = [ffmpeg_bin(), "-y", "-v", "error"]
    for v, _ in voces:
        cmd += ["-i", str(v)]
    partes = [f"[{i}:a]aresample=44100,adelay={int(t * 1000)}|{int(t * 1000)}[v{i}]" for i, (_, t) in enumerate(voces)]
    n = len(voces)
    # apad con duración fija + `-t` en la salida: con `apad` a secas el grafo a veces no se cerraba y ffmpeg
    # seguía generando audio sin fin (cuelgues intermitentes del render, oct-2026)
    partes.append("".join(f"[v{i}]" for i in range(n))
                  + f"amix=inputs={n}:normalize=0,apad=whole_dur={total:.3f},atrim=duration={total:.3f}[vox]")
    if musica:
        cmd += ["-stream_loop", "-1", "-i", str(musica)]
        partes += [
            "[vox]asplit=2[voxa][voxk]",
            f"[{n}:a]aresample=44100,atrim=duration={total:.3f},volume={volumen_musica:g},afade=t=in:st=0:d=0.3,"
            f"afade=t=out:st={max(0.0, total - fade_out):.3f}:d={fade_out}"
            # clip comentado (16-nov-2026): la música se calla mientras suena el vídeo ajeno (expresión en t)
            + (f",volume='{musica_baja}':eval=frame" if musica_baja else "") + "[mus]",
            "[mus][voxk]sidechaincompress=threshold=0.02:ratio=8:attack=10:release=250[duck]",
            "[duck][voxa]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]",
        ]
    else:
        partes.append("[vox]loudnorm=I=-14:TP=-1.5:LRA=11[a]")
    cmd += ["-filter_complex", ";".join(partes), "-map", "[a]", "-t", f"{total:.3f}",
            "-c:a", "aac", "-b:a", "192k", str(dest)]
    for intento in range(3):   # la mezcla tarda 2-3 s; si se cuelga, se corta y se repite
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL)
            break
        except subprocess.TimeoutExpired:
            if intento == 2:
                raise RuntimeError("FFmpeg audio: colgado 3 veces (timeout de 120 s)")
    if r.returncode != 0:
        raise RuntimeError(f"FFmpeg audio falló:\n{(r.stderr or '')[-1200:]}")
    return _a_14_lufs(dest)


def _a_14_lufs(audio: Path, objetivo: float = -14.0) -> Path:
    """Segunda pasada de volumen (26-oct-2026). El loudnorm de una pasada de la mezcla deja los reels cortos en -15,5/-16,3
    LUFS (medido en k07 y la prueba A/B), por debajo de los -14 de las redes: se mide la mezcla y se corrige en lineal
    (misma dinámica, solo ganancia, con el pico real en -1,5 dBTP). Si ya está a ±0,5 LU no la toca."""
    import json as _json
    import re as _re

    def medir() -> dict | None:
        m = subprocess.run([ffmpeg_bin(), "-hide_banner", "-nostats", "-i", str(audio), "-af",
                            f"loudnorm=I={objetivo}:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120,
                           stdin=subprocess.DEVNULL)
        j = _re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", m.stderr or "")
        return _json.loads(j.group(0)) if j else None

    d = medir()
    if not d or abs(float(d["input_i"]) - objetivo) <= 0.5:
        return audio
    tmp = audio.with_name(audio.stem + "_14" + audio.suffix)
    r = subprocess.run([ffmpeg_bin(), "-y", "-v", "error", "-i", str(audio), "-af",
                        f"loudnorm=I={objetivo}:TP=-1.5:LRA=11:measured_I={d['input_i']}:measured_TP={d['input_tp']}:"
                        f"measured_LRA={d['input_lra']}:measured_thresh={d['input_thresh']}:offset={d['target_offset']}:"
                        "linear=true,aresample=44100", "-c:a", "aac", "-b:a", "192k", str(tmp)],
                       capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL)
    if r.returncode == 0 and tmp.exists():
        tmp.replace(audio)
    return audio


def _trozos(palabras: list[dict[str, Any]]) -> list[dict[str, Any]]:
    from engine.production.subtitles import build_caption_chunks
    return build_caption_chunks(palabras, max_words=3, max_chars=16, max_gap_s=0.45)


def _gestos(pres: dict, n_items: int) -> list[dict]:
    """Lo que hace la mascota en cada frase (gancho, sitios, cierre): la de `presentador.lineas` y, en las que no
    diga nada, asombro con el dato del gancho, señala la foto (arriba, hacia el centro) o pulgar en cada sitio y
    pícaro al final. `presentador.extra` va en la primera (ajustes que se quedan, como el lado del árbol del oso)."""
    from engine.production.mascotas import presentador
    hacia_foto = "senalaArribaIzq" if presentador.x_pos(pres.get("pos", "dcha"), 800) > W / 2 else "senalaArriba"
    defecto = [{"expr": "asombro"}, *({"expr": hacia_foto if k % 2 == 0 else "pulgar"} for k in range(n_items)),
               {"expr": "picaro"}]
    lineas = [dict(d or g) for d, g in zip(presentador.directivas(pres, n_items + 2), defecto)]
    if pres.get("extra"):
        lineas[0]["extra"] = {**pres["extra"], **(lineas[0].get("extra") or {})}
    return lineas


def producir_video(spec: dict, items: list[dict], out_dir: Path, *, voz: dict[str, Any], musica: Path | None,
                   lista_png: Path, head: str, css_fuente: str, tema: dict, titulo_html: str,
                   bandera, log: Any = None) -> tuple[Path, Path]:
    """Devuelve (mp4 final, portada png)."""
    from PIL import Image, ImageDraw

    pres = spec.get("presentador")
    # con mascota, el título del gancho va arriba: en la banda del medio, la mascota tapa su última línea (m31, b18,
    # b19, 7-nov-2026); el carrusel no la lleva y sigue con su variante
    t = {**tema, "card_h": CARD_H_PRES, "variante": "arriba"} if pres else tema
    vdir = out_dir / "voz"
    vdir.mkdir(parents=True, exist_ok=True)
    cfg = spec["video"]
    voz = {**voz, **({"voice_id": cfg["voz"]} if cfg.get("voz") else {}),
           "model": cfg.get("modelo") or voz.get("model"), "ajustes": cfg.get("ajustes")}
    # el cierre: video.cierre.voz o, si no está, la voz de la llamada declarada (`cta: {tipo, voz, texto}`, docs/CTA.md)
    cta = spec.get("cta") if isinstance(spec.get("cta"), dict) else {}
    cierre = (cfg.get("cierre") or {}).get("voz") or cta.get("voz") or cfg["cierre"]["voz"]
    textos = [cfg["gancho"]["voz"]] + [it["voz"] for it in items] + [cierre]
    velocidad = float(cfg.get("velocidad", 1.1))
    clips = [_tts(x, voz, vdir, velocidad, cfg.get("pausa_max", 0.25)) for x in textos]
    dur_voz = [probe_duration(c) for c in clips]
    trozos_items = [_trozos(_palabras(clips[k + 1], items[k]["voz"])) for k in range(len(items))]
    if pres:   # la boca de la mascota sigue las palabras de cada frase (presentador.lineas_por_voz lee su caché)
        _palabras(clips[0], textos[0])
        _palabras(clips[-1], textos[-1])

    css = _css_comun(css_fuente, t)
    for it in items:
        it["_nota_txt"] = f"{it['nota']:.1f}".replace(".", ",")
        it["_resenas_txt"] = f"{it['resenas']:,}".replace(",", ".")
    _, banda = layout_gancho(len(items), t)
    htmls = [html_gancho(spec, head, css, titulo_html, banda)]
    ficha = {"card_h": CARD_H_PRES, "derecha": FICHA_DCHA_PRES, "tam_nombre": 72, "tam_pais": 24} if pres else {}
    htmls += [html_item(it, k, head, css, bandera(it.get("bandera"), 40), **ficha) for k, it in enumerate(items, 1)]
    claves_sub = []
    for k, trozos in enumerate(trozos_items):
        for j, tr in enumerate(trozos):
            pals = [w["display"] for w in tr["words"]]
            for a in range(len(pals)):
                claves_sub.append((k, j, a))
                htmls.append(html_subtitulo(pals, a, head, css))
    capas = _capas(htmls)
    capa_sub = {clave: capas[1 + len(items) + i][0] for i, clave in enumerate(claves_sub)}

    fotos = [Image.open(it["_foto"]).convert("RGB") for it in items]
    minis = [_cubrir(f, 1, 1).resize((INDICE_LADO, INDICE_LADO), Image.LANCZOS) for f in fotos]
    off_voz = 0.15
    # márgenes cortos (7-nov-2026): el clip ya trae 0,12 s de cola, y cada hueco sin voz cuenta como pausa
    d_gancho = max(dur_voz[0] + 0.2, 2.2)
    segs = [(_seg_gancho(fotos, capas[0], d_gancho, t), d_gancho, 0.05)]
    for k, it in enumerate(items):
        d = max(dur_voz[k + 1] + off_voz + 0.1, 3.0)
        estados = []
        for j, tr in enumerate(trozos_items[k]):
            fin_trozo = trozos_items[k][j + 1]["start"] if j + 1 < len(trozos_items[k]) else tr["end"] + 0.3
            for a, w in enumerate(tr["words"]):
                hasta = tr["words"][a + 1]["start"] if a + 1 < len(tr["words"]) else fin_trozo
                img, x, y = capa_sub[(k, j, a)]
                estados.append((tr["start"] + off_voz, w["start"] + off_voz, hasta + off_voz, img, x, y))
        fotos_k = [Image.open(p).convert("RGB") for p in it.get("_fotos_sel", [it["_foto"]])]
        cortes = cortes_en_frases(len(fotos_k), d, [tr["start"] + off_voz for tr in trozos_items[k]])
        if log:
            log.info("infografia_cortes", extra={"sitio": it["nombre"], "dur": round(d, 2),
                                                 "cortes": [round(c, 2) for c in cortes]})
        segs.append((_seg_item(fotos_k, capas[k + 1], d, 1 if k % 2 == 0 else -1, t, _indice(minis, k, t),
                               it.get("_fotos_sel_tipo"), _Subtitulos(estados), cortes), d, off_voz))
    d_cierre = max(dur_voz[-1] + off_voz + 1.0, 3.0)   # la lista, un segundo más en pantalla para guardarla
    segs.append((_seg_imagen(lista_png, d_cierre), d_cierre, off_voz))

    portada = out_dir / f"{spec['id']}_portada.png"
    segs[0][0](0.0).save(portada)

    total = sum(d for _, d, _ in segs)
    voces, t0 = [], 0.0
    for (_, d, off), clip in zip(segs, clips):
        voces.append((clip, t0 + off))
        t0 += d

    video = out_dir / "_video.mp4"
    ff = subprocess.Popen([ffmpeg_bin(), "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium",
                           "-crf", "19", "-pix_fmt", "yuv420p", str(video)], stdin=subprocess.PIPE)
    previo, t_global, n_total = None, 0, int(round(total * FPS))
    for fn, d, _ in segs:
        nf = int(round(d * FPS))
        for i in range(nf):
            fr = fn(i / FPS)
            if previo is not None and i < EMPUJE:
                dx = int(_ease((i + 1) / (EMPUJE + 1)) * W)
                lienzo = Image.new("RGB", (W, H), t["fondo_rgb"])
                lienzo.paste(previo, (-dx, 0))
                lienzo.paste(fr, (W - dx, 0))
                fr = lienzo
            ImageDraw.Draw(fr).rectangle((0, 0, int(W * t_global / max(1, n_total)), 7), fill=t["acento_rgb"])
            ff.stdin.write(fr.tobytes())
            ultimo = fr
            t_global += 1
        previo = ultimo
    ff.stdin.close()
    if ff.wait() != 0:
        raise RuntimeError("FFmpeg vídeo falló")

    if pres:
        from engine.production.escenas import capa_sfx
        from engine.production.mascotas import presentador
        pres = {**pres, "lineas": _gestos(pres, len(items))}
        lineas = presentador.lineas_por_voz(pres, voces)
        efectos = presentador.aplicar({**spec, "presentador": pres}, video, lineas, total, portada=portada, log=log)
        sfx = capa_sfx(efectos, total, out_dir / "_sfx.wav") if efectos and spec.get("sonidos", True) is not False else None
        if sfx:
            voces = [*voces, (sfx, 0.0)]
    audio = _audio(voces, musica, total, out_dir / "_audio.m4a")
    audio_voz = _audio(voces, None, total, out_dir / "_audio_voz.m4a")  # para subir a mano con audio de tendencia

    final = out_dir / f"{spec['id']}_FINAL.mp4"
    for pista, dest in ((audio, final), (audio_voz, out_dir / f"{spec['id']}_SIN_MUSICA.mp4")):
        r = subprocess.run([ffmpeg_bin(), "-y", "-v", "error", "-i", str(video), "-i", str(pista), "-c:v", "copy",
                            "-c:a", "copy", "-shortest", "-movflags", "+faststart", str(dest)],
                           capture_output=True, text=True, timeout=300, stdin=subprocess.DEVNULL)
        if r.returncode != 0:
            raise RuntimeError(f"FFmpeg mux falló:\n{(r.stderr or '')[-800:]}")
    video.unlink(missing_ok=True)
    if log:
        log.info("infografia_video_ok", extra={"id": spec["id"], "duracion_s": round(total, 1)})
    return final, portada
