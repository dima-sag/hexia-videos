"""Motor de vídeo por ESCENAS HTML, fotograma a fotograma con Chromium.

Cada escena es una página HTML (1080x1920) con una función `escena(t)` en JS que
coloca todo para el instante `t` (segundos desde el inicio de la escena): nada de
transiciones CSS ni animaciones con reloj, así cada fotograma es exacto y se puede
repetir. Python abre la página, llama a `pintar(t)` 30 veces por segundo, captura la
pantalla y lo manda a FFmpeg. Las transiciones entre escenas (empuje, fundido) y el
loop final (el último fotograma se funde con el primero) se hacen en Python.

Ventajas frente a componer en Pillow: tipografía y maquetación de navegador
(flexbox, sombras, trazos), y un formato nuevo es una plantilla HTML + un spec.

Kit común en cada página (`pagina()`):
  - fuentes locales (Inter, Bricolage Grotesque), colores del tema como variables CSS;
  - helpers JS: clamp, ease, suave, rebote, num (formato español), entra(), pop(),
    kenburns() para fotos;
  - subtítulos karaoke: `SUBS` con los trozos de la voz (Whisper) y la palabra que
    suena resaltada; se pintan solos después de `escena(t)`.

Fotos: `preparar_foto()` recorta en vertical alrededor de un foco y deja la imagen a
1,25x del vídeo (margen para el zoom lento sin perder nitidez).

Vídeo real de fondo (27-oct-2026): una escena con `fondo_video` se captura transparente (PNG con alfa) y FFmpeg la pone
encima de sus clips (engine/production/fondo_video.py); las demás escenas no cambian.

Tamaño (28-oct-2026, vídeo largo de YouTube en 16:9): todo va en vertical 1080x1920 salvo dentro de
`with lienzo(1920, 1080):`, que cambia el tamaño del lienzo aquí, en fondo_video y en la capa de la mascota mientras
dura (lo usa formats/largo.py).
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import shutil
import subprocess
import time
from contextlib import contextmanager
from io import BytesIO
from pathlib import Path
from typing import Any

import requests

from engine.core.paths import repo_root, salida_pieza
from engine.production.assembler import ffmpeg_bin

W, H, FPS = 1080, 1920, 30
EMPUJE = 7


@contextmanager
def lienzo(ancho: int, alto: int):
    """Pinta en `ancho`x`alto` lo que vaya dentro (28-oct-2026: el formato `largo`, 16:9 para YouTube). Lo leen
    `pagina`, `preparar_foto`, `capturar`, `render`, fondo_video y la capa de la mascota; al salir vuelve el vertical.
    Es la excepción al «sin estado global» del motor: el tamaño lo usan decenas de funciones y pasarlo por todas
    habría tocado cada formato vertical. Un render a la vez por proceso (cerrojo de pieza.py), así que no se pisa."""
    from engine.production import fondo_video
    global W, H
    previo = (W, H)
    W, H = fondo_video.W, fondo_video.H = int(ancho), int(alto)
    try:
        yield
    finally:
        W, H = fondo_video.W, fondo_video.H = previo
_FUENTES = repo_root() / "brands" / "_shared" / "fonts"
_CACHE = repo_root() / "brands" / "_shared" / "cache"

KIT_JS = r"""
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const ease = x => 1 - Math.pow(1 - clamp(x), 3);
const suave = x => { x = clamp(x); return x * x * (3 - 2 * x); };
const rebote = x => { x = clamp(x); const c1 = 1.70158, c3 = 2.70158; return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); };
const lerp = (a, b, u) => a + (b - a) * u;
const num = (v, d = 0) => { const s = Math.abs(v).toFixed(d).split('.');
  s[0] = s[0].replace(/\B(?=(\d{3})+(?!\d))/g, '.'); return (v < 0 ? '-' : '') + s.join(','); };
const $ = s => document.querySelector(s);
const $$ = s => [...document.querySelectorAll(s)];
function entra(el, t, t0, dur = 0.35, dy = 40) { if (!el) return; const u = ease((t - t0) / dur);
  el.style.opacity = u; el.style.transform = `translateY(${(1 - u) * dy}px)`; }
function pop(el, t, t0, dur = 0.45) { if (!el) return; const u = clamp((t - t0) / dur);
  el.style.opacity = clamp(u * 3); el.style.transform = `scale(${0.55 + 0.45 * rebote(u)})`; }
function kenburns(el, t, dur, z0 = 1.0, z1 = 1.07) { if (!el) return;
  el.style.transform = `scale(${lerp(z0, z1, suave(t / dur))})`; }
function subs(t) { const box = $('#subs'); if (!box || !window.SUBS) return;
  let html = '';
  for (const tr of SUBS) { if (t >= tr.ini && t < tr.fin) {
    let act = -1; tr.p.forEach((p, i) => { if (t >= p.t) act = i; });
    html = tr.p.map((p, i) => i === act ? `<b>${p.w}</b>` : p.w).join(' '); } }
  if (box.dataset.h !== html) { box.innerHTML = html; box.dataset.h = html; } }
window.pintar = t => { if (window.escena) escena(t); subs(t); };
"""


def _hex_rgb(c: str) -> tuple[int, int, int]:
    c = c.lstrip("#")
    return int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)


def kit_css(t: dict, subs_y: int = 330) -> str:
    inter, brico = (_FUENTES / "Inter-Variable.ttf").as_uri(), (_FUENTES / "BricolageGrotesque-Variable.ttf").as_uri()
    return f"""
@font-face{{font-family:'Inter';src:url('{inter}');font-weight:100 900}}
@font-face{{font-family:'Bricolage';src:url('{brico}');font-weight:200 800}}
:root{{--fondo:{t['fondo']};--texto:{t['texto']};--suave:{t['suave']};--tenue:{t['tenue']};--acento:{t['acento']};
--rojo:#ff5d5d}}
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:{W}px;height:{H}px;overflow:hidden;background:var(--fondo);color:var(--texto);
font-family:'Inter',sans-serif;-webkit-font-smoothing:antialiased}}
.brico{{font-family:'Bricolage',sans-serif;font-weight:800;letter-spacing:-.02em}}
.abs{{position:absolute}}
.foto{{position:absolute;inset:0;overflow:hidden}}
.foto img{{width:100%;height:100%;object-fit:cover;transform-origin:50% 50%}}
.sombra{{text-shadow:0 4px 24px rgba(0,0,0,.55),0 2px 4px rgba(0,0,0,.5)}}
.trazo{{-webkit-text-stroke:3px rgba(0,0,0,.9);paint-order:stroke fill}}
#subs{{position:absolute;left:70px;right:70px;top:{subs_y}px;text-align:center;font-family:'Bricolage';
font-weight:800;font-size:64px;line-height:1.05;color:#fff;-webkit-text-stroke:3px rgba(0,0,0,.9);
paint-order:stroke fill;text-shadow:0 6px 24px rgba(0,0,0,.6)}}
#subs b{{color:var(--acento)}}
"""


def pagina(t: dict, cuerpo: str, *, css: str = "", js: str = "", subs: list | None = None,
           subs_y: int = 330) -> str:
    """Documento completo de una escena. `js` define `function escena(t){…}`. Si el tema trae `fondo_cfg`
    (engine/production/fondos.py), la capa de fondo de la marca va la primera, detrás de todo."""
    from engine.production import fondos
    return (f'<!doctype html><html><head><meta charset="utf-8"><style>{kit_css(t, subs_y)}{fondos.css(t) if "acento" in t else ""}'
            f'{css}</style></head><body>{fondos.capa(t)}{cuerpo}<div id="subs"></div><script>{KIT_JS}\n'
            f'window.SUBS={json.dumps(subs or [], ensure_ascii=False)};\n{js}</script></body></html>')


def subs_de(trozos: list[dict[str, Any]], offset: float = 0.0, *, original: bool = False) -> list[dict[str, Any]]:
    """Trozos de `build_caption_chunks` → lista para `SUBS` (tiempos relativos a la escena).
    `original`: la palabra tal cual se dice (minúsculas y puntuación, estilo explicativo)
    en vez de en MAYÚSCULAS sin puntuación."""
    out = []
    for j, tr in enumerate(trozos):
        fin = trozos[j + 1]["start"] if j + 1 < len(trozos) else tr["end"] + 0.3
        out.append({"ini": round(tr["start"] + offset, 3), "fin": round(fin + offset, 3),
                    "p": [{"w": (w.get("text") or w["display"]).strip() if original else w["display"],
                           "t": round(w["start"] + offset, 3)} for w in tr["words"]]})
    return out


# ---------- recursos ----------

def emoji_src(e: str) -> str:
    """URI local de un emoji de Twemoji (SVG cacheado)."""
    cod = "-".join(f"{ord(c):x}" for c in e if ord(c) != 0xFE0F)
    dest = _CACHE / "twemoji" / f"{cod}.svg"
    if not dest.exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        r = requests.get(f"https://cdn.jsdelivr.net/gh/jdecked/twemoji@15.1.0/assets/svg/{cod}.svg", timeout=30)
        r.raise_for_status()
        dest.write_bytes(r.content)
    return dest.as_uri()


def bandera_src(cc: str) -> str:
    """URI local de la bandera (flagcdn, PNG 320 px)."""
    dest = _CACHE / "banderas" / f"{cc.lower()}.png"
    if not dest.exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        r = requests.get(f"https://flagcdn.com/w320/{cc.lower()}.png", timeout=30)
        r.raise_for_status()
        dest.write_bytes(r.content)
    return dest.as_uri()


def preparar_foto(src: Path | str, dest_dir: Path, foco: tuple[float, float] = (0.5, 0.5),
                  escala: float = 1.25, ancho: int | None = None, alto: int | None = None) -> str:
    """Recorta la foto a la proporción del hueco (`ancho`x`alto`, por defecto el lienzo) alrededor del `foco`
    (0-1) y la deja a `escala` veces su tamaño. Devuelve la URI local."""
    from PIL import Image
    ancho, alto = ancho or W, alto or H
    src = Path(src)
    clave = hashlib.md5(f"{src}|{foco}|{escala}|{ancho}x{alto}".encode()).hexdigest()[:14]
    dest = dest_dir / f"foto_{clave}.jpg"
    if not dest.exists():
        dest_dir.mkdir(parents=True, exist_ok=True)
        im = Image.open(src).convert("RGB")
        w, h = im.size
        prop = ancho / alto
        cw, ch = (h * prop, h) if w / h > prop else (w, w / prop)
        cx = min(max(foco[0] * w, cw / 2), w - cw / 2)
        cy = min(max(foco[1] * h, ch / 2), h - ch / 2)
        im = im.crop((int(cx - cw / 2), int(cy - ch / 2), int(cx + cw / 2), int(cy + ch / 2)))
        im.resize((int(ancho * escala), int(alto * escala)), Image.LANCZOS).save(dest, quality=94)
    return dest.as_uri()


# ---------- render ----------

# Chromium a la vez al capturar fotogramas, cada uno en su proceso (con hilos el GIL de Python lo frenaba). Cada uno
# tira de ~1-2 núcleos y ~0,5 GB de RAM; el render va por CPU núcleo a núcleo (Xeon 2,3 GHz, 18 núcleos), así que
# repartir es lo que lo acelera. Se cambia con CE_HILOS_RENDER (1 = como antes, de uno en uno).
# 26-oct-2026, medido con m09 (1047 fotogramas): escenas 26 s con 6, 24 s con 12 y 18 s con 18; capa de la mascota (PNG)
# 43 s con 6 y 28 s con 12 o 18. Con 12, ~52 s en vez de ~69 s por render y unos 6 GB de RAM.
HILOS_RENDER = max(1, int(os.environ.get("CE_HILOS_RENDER", "12")))
TRAMO = 90          # fotogramas por encargo (3 s): reparto fino para que ningún Chromium se quede esperando al resto
_ESPERA_JS = """async () => { await document.fonts.ready;
    await Promise.all([...document.images].map(i => i.decode().catch(() => {}))); }"""


def _capturar_tramos(paginas: list[str], tramos: list[list[int]], dest: Path, png: bool | list[bool],
                     tam: list[int] | tuple[int, int] | None = None, clip: dict | None = None) -> None:
    """Un Chromium que captura sus tramos [k, i0, i1] (lo lanza `capturar` como proceso aparte). `png`: para todas las
    páginas o una lista por página (27-oct-2026: las escenas con vídeo de fondo van en PNG con alfa y las demás en JPEG).
    `tam`: [ancho, alto] del lienzo (el proceso aparte no ve el `lienzo` del que lo lanza); por defecto, el vertical.
    `clip`: recorte CDP opcional `{x, y, width, height, scale}` para capas que ocupan solo una zona (p. ej. mascota)."""
    from playwright.sync_api import sync_playwright

    pngs = png if isinstance(png, list) else [png] * len(paginas)
    op_png = {"format": "png", "optimizeForSpeed": True, **({"clip": clip} if clip else {})}
    op_jpg = {"format": "jpeg", "quality": 95, "optimizeForSpeed": True, **({"clip": clip} if clip else {})}
    with sync_playwright() as p:
        b = p.chromium.launch()
        ancho, alto = tam or (W, H)
        pg = b.new_page(viewport={"width": int(ancho), "height": int(alto)}, device_scale_factor=1)
        cdp = pg.context.new_cdp_session(pg)
        cargada, transparente = None, False
        for k, i0, i1 in tramos:
            if k != cargada:
                pg.goto(Path(paginas[k]).as_uri(), wait_until="load")
                pg.evaluate(_ESPERA_JS)
                if pngs[k]:
                    cdp.send("Emulation.setDefaultBackgroundColorOverride", {"color": {"r": 0, "g": 0, "b": 0, "a": 0}})
                    transparente = True
                elif transparente:   # la anterior era transparente: vuelve el fondo de siempre
                    cdp.send("Emulation.setDefaultBackgroundColorOverride", {})
                    transparente = False
                cargada = k
            ext, opciones = ("png", op_png) if pngs[k] else ("jpg", op_jpg)
            for i in range(i0, i1):
                pg.evaluate(f"pintar({i / FPS:.4f})")
                shot = cdp.send("Page.captureScreenshot", opciones)
                (dest / f"e{k:02d}_{i:05d}.{ext}").write_bytes(base64.b64decode(shot["data"]))
        b.close()


def capturar(paginas: list[Path], nfs: list[int], dest: Path, *, png: bool | list[bool] = False,
             hilos: int | None = None, clip: dict | None = None, log: Any = None) -> None:
    """Fotogramas de cada página (`pintar(i / FPS)`, i < nfs[k]) a `dest/e{k:02d}_{i:05d}.jpg|png`.

    Los fotogramas van en tramos de `TRAMO`, repartidos a turnos entre `hilos` procesos con su Chromium. Vale porque
    `pintar(t)` solo depende de t: una escena se puede empezar por la mitad. `png`: con canal alfa (fondo
    transparente, para capas como el presentador o las escenas con vídeo de fondo); si no, JPEG 95 (indistinguible
    tras x264 y mucho más rápido). Puede ser una lista, una por página.
    Los procesos son `python -m engine.production.escenas` (no multiprocessing: en Windows volvería a ejecutar el
    script que llama si no tiene `if __name__ == "__main__"`)."""
    import sys
    import tempfile

    dest.mkdir(parents=True, exist_ok=True)
    tramos = [[k, i0, min(nf, i0 + TRAMO)] for k, nf in enumerate(nfs) for i0 in range(0, nf, TRAMO)]
    hilos = max(1, min(hilos or HILOS_RENDER, len(tramos)))
    t0 = time.time()
    if hilos == 1:
        _capturar_tramos([str(p) for p in paginas], tramos, dest, png, (W, H), clip=clip)
    else:
        procs = []
        for j in range(hilos):
            encargo = dest / f"_encargo_{j}.json"
            encargo.write_text(json.dumps({"paginas": [str(p) for p in paginas], "tramos": tramos[j::hilos],
                                           "dest": str(dest), "png": png, "tam": [W, H], "clip": clip}), encoding="utf-8")
            err = tempfile.TemporaryFile()
            procs.append((subprocess.Popen([sys.executable, "-m", "engine.production.escenas", str(encargo)],
                                           cwd=str(repo_root()), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                           stderr=err), err, encargo))
        fallos = []
        for j, (pr, err, encargo) in enumerate(procs):
            if pr.wait() != 0:
                err.seek(0)
                fallos.append((j, err.read().decode("utf-8", "replace")[-1500:]))
            err.close()
            encargo.unlink(missing_ok=True)
        # un Chromium que se cae suelto (28-oct-2026, con el equipo cargado: «Unable to capture screenshot») no tira el
        # render: sus tramos se repiten una vez aquí, de uno en uno; si vuelve a fallar, sí
        for j, error in fallos:
            if log:
                log.info("captura_reintento", extra={"proceso": j, "error": error.strip().splitlines()[-1][:200]})
            try:
                _capturar_tramos([str(p) for p in paginas], tramos[j::hilos], dest, png, (W, H), clip=clip)
            except Exception as e:
                raise RuntimeError(f"captura de fotogramas falló ({len(fallos)} de {hilos} procesos, también al "
                                   f"repetir):\n{error}\n{e}") from e
    if log:
        log.info("captura_ok", extra={"fotogramas": sum(nfs), "hilos": hilos, "segundos": round(time.time() - t0, 1)})


def render(escenas: list[dict[str, Any]], destino: Path, *, acento: str = "#2ee6a6", loop: bool = False,
           fundido_loop: float = 0.45, barra: bool = True, log: Any = None):
    """Renderiza las escenas a `destino` (mp4 sin audio) y devuelve el primer fotograma.

    Cada escena: {html, dur, transicion: "empuje"|"fundido"|"corte" (con la anterior)} y, opcional, `fondo_video`
    (el plan de `fondo_video.plan`): su página se captura transparente y se pone encima de los clips
    (engine/production/fondo_video.py), dejando JPEG como los demás.
    Con `loop`, los últimos `fundido_loop` s se funden con el primer fotograma.
    Primero se capturan todos los fotogramas en paralelo (`capturar`) y luego se montan en orden. Los JPEG van tal
    cual a FFmpeg; Python solo abre los de las transiciones y el fundido del bucle (abrir un JPEG en PIL va a ~22 por
    segundo en este Xeon: era lo que más tardaba). La barra de progreso la pinta FFmpeg encima."""
    from PIL import Image, JpegImagePlugin

    from engine.production.formats.infografia_video import _ease

    trabajo = destino.parent / "_escenas"
    trabajo.mkdir(parents=True, exist_ok=True)
    fotos = trabajo / "_captura"
    shutil.rmtree(fotos, ignore_errors=True)
    rutas = []
    for k, esc in enumerate(escenas):
        rutas.append(trabajo / f"escena_{k:02d}.html")
        rutas[-1].write_text(esc["html"], encoding="utf-8")
    nfs = [int(round(e["dur"] * FPS)) for e in escenas]
    con_video = [bool(e.get("fondo_video")) for e in escenas]
    # render por escenas (6-nov-2026): los fotogramas de cada escena se guardan por su huella y solo se capturan las
    # escenas que han cambiado (un dibujo retocado: esa escena, no las ~1.200 capturas del vídeo entero)
    cache = trabajo / "_fotogramas"
    dirs = [cache / huella_escena(e, nf, cv) for e, nf, cv in zip(escenas, nfs, con_video)]
    faltan: list[int] = []
    for k, d in enumerate(dirs):
        if not _cache_completa(d, nfs[k]) and d not in {dirs[j] for j in faltan}:
            faltan.append(k)
    if log:
        log.info("captura_cache", extra={"escenas": len(escenas), "capturar": [k + 1 for k in faltan]})
    if faltan:
        pngs = [con_video[k] for k in faltan]
        capturar([rutas[k] for k in faltan], [nfs[k] for k in faltan], fotos, png=pngs if any(pngs) else False, log=log)
        for j, k in enumerate(faltan):
            if con_video[k] and nfs[k]:   # vídeo real de fondo (27-oct-2026): clips + la capa transparente → JPEG
                from engine.production import fondo_video
                fondo_video.componer(escenas[k]["fondo_video"], fotos, j, nfs[k], log=log)
            _guardar_cache(fotos, j, nfs[k], dirs[k])
    shutil.rmtree(fotos, ignore_errors=True)
    _podar_cache(cache, set(dirs))
    total = sum(e["dur"] for e in escenas)
    n_total = int(round(total * FPS))

    def jpg(k: int, i: int) -> Path:
        return dirs[k] / f"{i:05d}.jpg"

    with Image.open(jpg(0, 0)) as im0:   # los rehechos, con el mismo submuestreo de color que los de Chromium
        muestreo = JpegImagePlugin.get_sampling(im0)
        frame0 = im0.convert("RGB")
    cmd = [ffmpeg_bin(), "-y", "-v", "error", "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "mjpeg", "-i", "-"]
    if barra:   # barra de 8 px que avanza con el vídeo (x = ancho * fotograma / total - ancho)
        cmd += ["-filter_complex", f"color=c=0x{acento.lstrip('#')}:s={W}x8:r={FPS}[b];"
                                   f"[0:v][b]overlay=x='W*n/{max(1, n_total)}-w':y=0:shortest=1[v]", "-map", "[v]"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", str(destino)]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    previo, tg = None, 0
    n_fundido = int(round(fundido_loop * FPS))
    for k, esc in enumerate(escenas):
        trans = esc.get("transicion", "empuje")
        fr = None
        for i in range(nfs[k]):
            fr = None
            if previo is not None and i < EMPUJE and trans == "empuje":
                dx = int(_ease((i + 1) / (EMPUJE + 1)) * W)
                fr = Image.new("RGB", (W, H))
                fr.paste(previo, (-dx, 0))
                fr.paste(Image.open(jpg(k, i)).convert("RGB"), (W - dx, 0))
            elif previo is not None and i < 9 and trans == "fundido":
                fr = Image.blend(previo, Image.open(jpg(k, i)).convert("RGB"), (i + 1) / 10)
            if loop and tg >= n_total - n_fundido:
                a = (tg - (n_total - n_fundido) + 1) / n_fundido
                fr = Image.blend(fr or Image.open(jpg(k, i)).convert("RGB"), frame0, min(1.0, a))
            if fr is None:
                ff.stdin.write(jpg(k, i).read_bytes())
            else:
                buf = BytesIO()
                fr.save(buf, "JPEG", quality=95, subsampling=muestreo)
                ff.stdin.write(buf.getvalue())
            tg += 1
        # la siguiente transición parte del último fotograma de esta escena tal como quedó
        if nfs[k]:
            previo = fr if fr is not None else Image.open(jpg(k, nfs[k] - 1)).convert("RGB")
        if log:
            log.info("escena_ok", extra={"k": k, "dur": esc["dur"]})
    ff.stdin.close()
    if ff.wait() != 0:
        raise RuntimeError("FFmpeg vídeo falló")
    if os.environ.get("CE_SIN_CACHE"):   # render desde cero: no deja nada guardado
        for d in set(dirs):
            shutil.rmtree(d, ignore_errors=True)
    return frame0


# ---------- caché de fotogramas por escena (6-nov-2026) ----------

_VERSION_CACHE = "1"   # súbela si cambia algo de la captura que no esté en la página (Chromium, JPEG…)
_DIAS_CACHE = 7        # las escenas que nadie ha vuelto a usar en estos días, fuera (de esta pieza y de las demás)


def huella(texto: str, *extra: Any) -> str:
    """Huella de una página y de lo que carga: los archivos `file:///` que cita (fotos, fuentes, clips) entran con su
    fecha y su tamaño, así que si cambia una foto sin cambiar de nombre, cambia la huella. CE_SIN_CACHE=1: nunca se
    repite (para comparar con un render desde cero)."""
    from urllib.parse import unquote, urlparse
    h = hashlib.sha1(f"{_VERSION_CACHE}|{W}x{H}|{FPS}|{extra}|".encode())
    if os.environ.get("CE_SIN_CACHE"):
        h.update(str(time.time_ns()).encode())
    h.update(texto.encode("utf-8"))
    for uri in sorted(set(re.findall(r"file:///[^\"'()\s<>]+", texto))):
        p = Path(unquote(urlparse(uri).path).lstrip("/"))
        try:
            st = p.stat()
            h.update(f"|{uri}|{st.st_mtime_ns}|{st.st_size}".encode())
        except OSError:
            h.update(f"|{uri}|-".encode())
    return h.hexdigest()[:16]


def huella_escena(esc: dict[str, Any], nf: int, con_video: bool) -> str:
    """Todo lo que cambia los fotogramas de una escena: su página, cuántos son, si va sobre vídeo y el plan del vídeo
    de fondo (con la fecha de cada clip)."""
    extra: list[Any] = [nf, con_video]
    if esc.get("fondo_video"):
        extra.append(json.dumps(esc["fondo_video"], sort_keys=True, default=str))
        for s in esc["fondo_video"].get("segmentos") or []:
            try:
                st = Path(s["ruta"]).stat()
                extra.append((s["ruta"], st.st_mtime_ns, st.st_size))
            except (OSError, KeyError):
                pass
    return huella(esc["html"], *extra)


def _cache_completa(d: Path, nf: int) -> bool:
    return (d / "_ok").exists() and sum(1 for _ in d.glob("*.jpg")) == nf


def _guardar_cache(fotos: Path, j: int, nf: int, d: Path) -> None:
    """Los JPEG recién capturados de la escena `j` (`e{j}_{i}.jpg`) a su carpeta de la caché (`{i}.jpg`). `_ok` al
    final: una carpeta a medias (un render cortado) no vale."""
    tmp = d.with_name(d.name + ".tmp")
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    for i in range(nf):
        (fotos / f"e{j:02d}_{i:05d}.jpg").replace(tmp / f"{i:05d}.jpg")
    (tmp / "_ok").write_text(time.strftime("%Y-%m-%d %H:%M"), encoding="utf-8")
    shutil.rmtree(d, ignore_errors=True)
    tmp.replace(d)


def _podar_cache(cache: Path, usadas: set[Path]) -> None:
    """Las usadas, con fecha de hoy; fuera las que llevan `_DIAS_CACHE` días sin usarse, aquí y en las demás piezas."""
    ahora = time.time()
    for d in usadas:
        if d.exists():
            os.utime(d)
    for d in [*cache.glob("*"), *repo_root().glob("brands/*/piezas/*/salida/_escenas/_fotogramas/*")]:
        try:
            if d.is_dir() and d not in usadas and ahora - d.stat().st_mtime > _DIAS_CACHE * 86400:
                shutil.rmtree(d, ignore_errors=True)
        except OSError:
            pass


# ---------- voz, montaje y textos de publicación (comunes a los formatos) ----------

VOZ_DEFECTO = {"modelo": "eleven_v4", "velocidad": 1.08,
               "ajustes": {"stability": 0.5, "similarity_boost": 0.85, "style": 0.0, "use_speaker_boost": True}}


def _recorta_silencio(clip: Path, pausa_max: float | None = None) -> Path:
    """ElevenLabs deja ~0,2-0,4 s de silencio delante y detrás de cada frase: en un vídeo
    de 10 frases son 5 s muertos. Se recortan (dejando 0,05 s delante y 0,12 s detrás).
    `pausa_max` (opcional, `video.pausa_max` en la pieza): además acorta los silencios de DENTRO de la frase (la v4
    para ~0,3-0,6 s en cada punto y coma) a ese máximo, en un archivo aparte. Lo pidió el autor el 24-oct: «sin tanta pausa»."""
    dest = clip.with_name(clip.stem + "_rec.m4a")
    if not dest.exists():
        filtro = ("silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05,areverse,"
                  "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.12,areverse")
        r = subprocess.run([ffmpeg_bin(), "-y", "-v", "error", "-i", str(clip), "-af", filtro, "-c:a", "aac",
                            "-b:a", "192k", str(dest)], capture_output=True, text=True, timeout=120,
                           stdin=subprocess.DEVNULL)
        if r.returncode != 0:
            return clip
    if pausa_max:
        corto = dest.with_name(f"{dest.stem}{pausa_max:g}.m4a")
        if corto.exists() or _acorta_pausas(dest, corto, pausa_max):
            return corto
    return dest


def _recorta_inicio(clip: Path, segundos: float) -> Path:
    """`segundos` menos al principio del clip (`voz_recorte:` de la escena; ver `voces`), en un archivo aparte."""
    dest = clip.with_name(f"{clip.stem}_ini{int(round(segundos * 1000))}.m4a")
    if not dest.exists():
        r = subprocess.run([ffmpeg_bin(), "-y", "-v", "error", "-ss", f"{segundos:.3f}", "-i", str(clip), "-c:a", "aac",
                            "-b:a", "192k", str(dest)], capture_output=True, text=True, timeout=120,
                           stdin=subprocess.DEVNULL)
        if r.returncode != 0:
            return clip
    return dest


def _acorta_pausas(clip: Path, dest: Path, pausa_max: float, umbral_db: float = -40.0) -> bool:
    """Deja en `pausa_max` s los silencios de dentro de la frase (los de los bordes ya los quita _recorta_silencio).
    A mano con numpy: el `silenceremove` de FFmpeg 8 no recorta los del medio con stop_periods=-1 (probado 24-oct-2026).
    Se corta por el centro de cada silencio, así que no se oye el empalme."""
    import numpy as np
    sr, ventana = 44100, 0.02
    raw = subprocess.run([ffmpeg_bin(), "-v", "error", "-i", str(clip), "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                         capture_output=True, timeout=120, stdin=subprocess.DEVNULL).stdout
    x = np.frombuffer(raw, np.float32)
    w = int(sr * ventana)
    n = len(x) // w
    if n < 3:
        return False
    callado = 20 * np.log10(np.sqrt((x[:n * w].reshape(n, w) ** 2).mean(axis=1)) + 1e-9) < umbral_db
    quedan = np.ones(len(x), bool)
    i = 0
    while i < n:
        j = i
        while j < n and callado[j]:
            j += 1
        if j > i and i > 0 and j < n and (j - i) * ventana > pausa_max:   # silencio interior más largo de la cuenta
            sobra = int(((j - i) * ventana - pausa_max) * sr)
            desde = (i + j) * w // 2 - sobra // 2
            quedan[desde:desde + sobra] = False
        i = j + 1 if j == i else j
    if quedan.all():
        return False
    r = subprocess.run([ffmpeg_bin(), "-y", "-v", "error", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "-",
                        "-c:a", "aac", "-b:a", "192k", str(dest)], input=x[quedan].tobytes(), capture_output=True,
                       timeout=120)
    return r.returncode == 0


def _pegar_unidades(txt: str) -> str:
    """«5 %», «60 $», «20 €»: la unidad suelta no tiene letras ni cifras y el alineado la tiraría; se pega a su número
    con un separador invisible (U+2060) que después se vuelve espacio duro (U+00A0)."""
    return re.sub(r"(\d)\s+([%€$])", "\\1\u2060\\2", txt)


def _palabras_subtitulo(clip: Path, texto: str) -> list[dict[str, Any]]:
    """Los tiempos de un texto en pantalla DISTINTO del que se dice (`subtitulo:` de la escena, 18-nov-2026): el mismo
    alineado (Whisper + difflib) con ese texto; los trozos que no casan (cifras en número frente a cifras dichas) se
    reparten el tiempo de lo que suena en su sitio. Caché aparte, por texto."""
    import hashlib
    from engine.production import align, transcriber
    cache = clip.with_suffix(f".sub_{hashlib.md5(texto.encode()).hexdigest()[:10]}.palabras.json")
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    pal = align.align_script_words(texto, transcriber.transcribe(clip, language="es"))
    pal = [{**w, "text": w["text"].replace("\u2060", "\u00a0")} for w in pal]
    cache.write_text(json.dumps(pal, ensure_ascii=False), encoding="utf-8")
    return pal


def voces(textos: list[str], spec: dict, brand: str, out_dir: Path,
          subtitulos: list[str | None] | None = None,
          recortes: list[float | None] | None = None) -> list[dict[str, Any]]:
    """Sintetiza cada frase (caché) y saca sus palabras con tiempos. Devuelve por frase
    {texto, clip, dur, palabras, trozos}. Voz por defecto: la de la marca con eleven_v4.
    `subtitulos` (opcional, uno por frase o None): el texto que se ve, si no es el que se dice (cifras en número,
    nombres bien escritos mientras la voz los dice como suenan). Las palabras y los trozos son entonces los del
    subtítulo (las `en: palabra` de la escena se buscan en él) y `texto_voz` guarda lo que se dijo. Sin él, igual que
    siempre.
    `recortes` (opcional, segundos por frase o None; `voz_recorte:` de la escena en explica, 21-nov-2026): se quitan
    del principio de esa frase. Para el ruido que deja una etiqueta de tono ([excited]…) delante de la primera
    palabra: no es silencio y _recorta_silencio no lo quita, pero la voz «empieza» tarde (f58: 0,2 s de suspiro y
    Whisper daba la primera palabra en 0,7 s). Sin volver a pedir la voz a ElevenLabs."""
    from engine.core.brand_loader import load_brand
    from engine.production.assembler import probe_duration
    from engine.production.formats import infografia_video as iv

    cfg = {**VOZ_DEFECTO, **(spec.get("video") or {})}
    voz = load_brand(brand)["production"]["voice"]
    voz = {**voz, **({"voice_id": cfg["voz"]} if cfg.get("voz") else {}),
           "model": cfg.get("modelo") or voz.get("model"), "ajustes": cfg.get("ajustes"),
           # `video.idioma: es` (26-nov-2026): ElevenLabs lee TODA la frase en ese idioma; sin él, adivina por frase y una
           # palabra inglesa («Cowork») le cambiaba el acento entero. Solo en la pieza: las ya hechas no cambian de voz
           **({"idioma": cfg["idioma"]} if cfg.get("idioma") else {})}
    (out_dir / "voz").mkdir(parents=True, exist_ok=True)
    out = []
    for k, txt in enumerate(textos):
        clip = _recorta_silencio(iv._tts(txt, voz, out_dir / "voz", float(cfg.get("velocidad", 1.0))),
                                 cfg.get("pausa_max"))
        if recortes and k < len(recortes) and recortes[k]:
            clip = _recorta_inicio(clip, float(recortes[k]))
        # las etiquetas de tono de eleven_v3 ([laughs], [whispers]…) se dicen, no se leen: fuera de subtítulos y alineado
        limpio = re.sub(r"\[[^\]]*\]\s*", "", txt).strip()
        sub = (subtitulos[k] if subtitulos and k < len(subtitulos) else None) or None
        if sub:
            sub = re.sub(r"\[[^\]]*\]\s*", "", str(sub)).strip()
            pal = _palabras_subtitulo(clip, _pegar_unidades(sub))
            out.append({"texto": sub, "texto_voz": limpio, "clip": clip, "dur": probe_duration(clip), "palabras": pal,
                        "trozos": iv._trozos(pal)})
            continue
        pal = iv._palabras(clip, limpio)
        out.append({"texto": limpio, "clip": clip, "dur": probe_duration(clip), "palabras": pal,
                    "trozos": iv._trozos(pal)})
    return out


_SFX = repo_root() / "brands" / "_shared" / "sfx"   # biblioteca: scripts/generar_sfx.py


def _nivel_sfx(nombre: str) -> float:
    """Volumen medio (dB) de un efecto, medido una vez y cacheado en _niveles.json."""
    cache = _SFX / "_niveles.json"
    niveles = json.loads(cache.read_text(encoding="utf-8")) if cache.exists() else {}
    archivo = _SFX / f"{nombre}.mp3"
    clave = f"{nombre}:{archivo.stat().st_mtime_ns}"
    if clave not in niveles:
        r = subprocess.run([ffmpeg_bin(), "-hide_banner", "-i", str(archivo), "-af", "volumedetect", "-f", "null", "-"],
                           capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL)
        media = next((float(l.split(":")[1].split()[0]) for l in r.stderr.splitlines() if "mean_volume" in l), -20.0)
        niveles = {k: v for k, v in niveles.items() if not k.startswith(nombre + ":")} | {clave: media}
        cache.write_text(json.dumps(niveles, indent=1), encoding="utf-8")
    return niveles[clave]


def _variante_sfx(nombre: str, t: float) -> str:
    """Un efecto con variantes (`pop`, `pop_2`, `pop_3`…, las que existan seguidas) no suena siempre igual: se elige
    la variante por el segundo del efecto, `round(t*10) % n`. Sin azar: el mismo vídeo suena igual cada vez."""
    variantes = [nombre]
    while (_SFX / f"{nombre}_{len(variantes) + 1}.mp3").exists():
        variantes.append(f"{nombre}_{len(variantes) + 1}")
    return variantes[round(t * 10) % len(variantes)]


def capa_sfx(eventos: list[tuple[str, float, float]], total: float, dest: Path, objetivo_db: float = -37.0) -> Path | None:
    """Pista de efectos: [(nombre, segundo, ajuste_db)] → wav del largo del vídeo. Cada efecto se lleva al mismo
    volumen medio (`objetivo_db`: picos ~6 dB bajo los de la voz, medido con ebur128) y se le suma su ajuste.
    Los repetidos a <0,12 s se quitan."""
    limpios, ultimos = [], {}
    for nombre, t, ajuste in sorted(eventos, key=lambda e: e[1]):
        if not (_SFX / f"{nombre}.mp3").exists() or t < 0 or t >= total or t - ultimos.get(nombre, -9) < 0.12:
            continue
        ultimos[nombre] = t
        limpios.append((_variante_sfx(nombre, t), t, ajuste))
    if not limpios:
        return None
    cmd = [ffmpeg_bin(), "-y", "-v", "error"]
    partes = []
    for i, (nombre, t, ajuste) in enumerate(limpios):
        cmd += ["-i", str(_SFX / f"{nombre}.mp3")]
        gan = objetivo_db - _nivel_sfx(nombre) + ajuste
        partes.append(f"[{i}:a]aresample=44100,aformat=channel_layouts=stereo,volume={gan:.1f}dB,"
                      f"adelay={int(t * 1000)}|{int(t * 1000)}[s{i}]")
    n = len(limpios)
    # apad con duración fija + `-t` + stdin cerrado: con `apad` a secas ffmpeg a veces no terminaba (oct-2026)
    partes.append("".join(f"[s{i}]" for i in range(n)) + f"amix=inputs={n}:normalize=0,apad=whole_dur={total:.3f},"
                  f"atrim=duration={total:.3f},alimiter=limit=0.7[sfx]")
    cmd += ["-filter_complex", ";".join(partes), "-map", "[sfx]", "-t", f"{total:.3f}", "-c:a", "pcm_s16le", str(dest)]
    for intento in range(3):
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL)
            break
        except subprocess.TimeoutExpired:
            if intento == 2:
                raise RuntimeError("FFmpeg efectos: colgado 3 veces (timeout de 120 s)")
    if r.returncode != 0:
        raise RuntimeError(f"FFmpeg efectos falló:\n{(r.stderr or '')[-800:]}")
    return dest


def montar(video: Path, voces_t: list[tuple[Path, float]], spec: dict, total: float, out_dir: Path,
           *, loop: bool, efectos: list[tuple[str, float, float]] | None = None,
           lineas_presentador: list[dict] | None = None, musica_baja: str | None = None,
           log: Any = None) -> tuple[Path, Path, Path | None]:
    """Audio (con y sin música) + mux. Devuelve (FINAL, SIN_MUSICA, pista de música).
    `efectos`: [(nombre, segundo, ajuste_db)] de la biblioteca brands/_shared/sfx (van en las dos versiones: el
    SIN_MUSICA es para poner audio de tendencia encima en la app, y los efectos son parte del montaje).
    Con `presentador` en el spec, antes pinta la mascota encima de `video` (mascotas/presentador.py; vale para
    cualquier formato): un tramo por frase de la voz, o `lineas_presentador` si el formato los da (explica).
    `musica_baja`: expresión de volumen de la música (clip comentado: se calla mientras suena el vídeo ajeno)."""
    from engine.production.formats import infografia_video as iv
    from engine.production.musica import _musica
    from engine.production.musica import volumen as volumen_musica

    vid = spec["id"]
    if spec.get("presentador"):
        from engine.production.mascotas import presentador
        lineas = lineas_presentador or presentador.lineas_por_voz(spec["presentador"], voces_t)
        portada = out_dir / f"{vid}_portada.png"
        efectos = [*(efectos or []), *presentador.aplicar(spec, video, lineas, total,
                                                          portada=portada if portada.exists() else None, log=log)]
    musica = _musica(spec)
    if efectos and spec.get("sonidos", True) is not False:
        sfx = capa_sfx(efectos, total, out_dir / "_sfx.wav")
        if sfx:
            voces_t = [*voces_t, (sfx, 0.0)]
    fade = 0.15 if loop else 1.4
    vol = volumen_musica(spec, musica)     # solo si la pieza o la pista lo fijan; si no, el de siempre
    audio = iv._audio(voces_t, musica, total, out_dir / "_audio.m4a", fade_out=fade,
                      **({"musica_baja": musica_baja} if musica_baja else {}),
                      **({"volumen_musica": vol} if vol is not None else {}))
    audio_voz = iv._audio(voces_t, None, total, out_dir / "_audio_voz.m4a", fade_out=fade)
    final = mux(video, audio, out_dir / f"{vid}_FINAL.mp4")
    sin = mux(video, audio_voz, out_dir / f"{vid}_SIN_MUSICA.mp4")
    return final, sin, musica


def publicacion(spec: dict, out_dir: Path, caption: str, musica: Path | None, *, portada: Path,
                creditos_fotos: str = "", carrusel: list[Path] | None = None) -> str:
    """Escribe <id>_PUBLISH.txt (con crédito de música), <id>_TIKTOK.txt (solo voz: sin
    él) y <id>_publicar.json (lo que lee scripts/publicar_infografia.py)."""
    import re

    from engine.production.musica import credito_musica

    vid = spec["id"]
    # Texto escrito a mano en el spec (legible, con emojis) antes que el automático
    caption = spec.get("caption_texto") or caption
    base = caption.strip() + (f"\n{creditos_fotos}" if creditos_fotos else "")
    credito = credito_musica(musica)
    texto = base + (f"\n\n{credito}" if credito else "")
    if len(texto) > 2200:
        raise ValueError(f"caption de {len(texto)} caracteres (>2200)")
    (out_dir / f"{vid}_PUBLISH.txt").write_text(texto + "\n", encoding="utf-8")
    (out_dir / f"{vid}_TIKTOK.txt").write_text(base + "\n", encoding="utf-8")
    meta = {"id": vid, "caption": texto, "user_tags": [], "colaboradores": spec.get("colaboradores", [])[:3],
            "video": str(out_dir / f"{vid}_FINAL.mp4"), "video_sin_musica": str(out_dir / f"{vid}_SIN_MUSICA.mp4"),
            "portada": str(portada), "carrusel": [str(p) for p in (carrusel or [])][:10],
            "titulo_youtube": (re.sub(r"[*]", "", spec.get("titulo_youtube") or spec["titulo"]) + " #shorts")[:100]}
    (out_dir / f"{vid}_publicar.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    return texto


def reescribir_textos(spec_path: Path, brand: str = "ejemplo") -> str:
    """Regenera los textos de publicación de una pieza ya renderizada (sin tocar el
    vídeo): toma `caption_texto` del spec, el crédito de las fotos de Commons que cita
    el spec y el de la música."""
    import re

    import yaml

    from engine.production import fotos_commons as fc
    from engine.production.musica import _musica

    spec = yaml.safe_load(Path(spec_path).read_text(encoding="utf-8"))
    if not spec.get("caption_texto"):
        raise ValueError(f"{spec['id']}: falta caption_texto en el spec")
    out_dir = salida_pieza(brand, spec["id"])
    titulos = list(dict.fromkeys(re.findall(r"File:[^\"\n]+?\.(?:jpe?g|JPE?G|png)", Path(spec_path).read_text(encoding="utf-8"))))
    creditos = ""
    if titulos:
        fichas = fc.por_titulo(titulos, out_dir / "commons")
        autores = dict(spec.get("autores") or {})
        autores.update({o["foto"]: o["autor"] for o in spec.get("opciones") or [] if o.get("autor")})  # elige_uno
        creditos = fc.credito([{**fichas[t], **({"autor": autores[t]} if autores.get(t) else {})} for t in titulos])
    # clips de vídeo de fondo con ficha en fotos/_clips.json (scripts/clips.py, 27-oct-2026)
    clips = [Path(spec_path).parent / c for c in dict.fromkeys(re.findall(r"[\w./-]+\.(?:mp4|webm|mov)\b",
                                                                         Path(spec_path).read_text(encoding="utf-8")))]
    if clips:
        from engine.production import fondo_video
        creditos = "\n".join(x for x in (creditos, fondo_video.creditos([c for c in clips if c.exists()])) if x)
    return publicacion(spec, out_dir, spec["caption_texto"], _musica(spec), portada=out_dir / f"{spec['id']}_portada.png",
                       creditos_fotos=creditos)


def mux(video: Path, audio: Path, dest: Path) -> Path:
    r = subprocess.run([ffmpeg_bin(), "-y", "-v", "error", "-i", str(video), "-i", str(audio), "-c:v", "copy",
                        "-c:a", "copy", "-shortest", "-movflags", "+faststart", str(dest)],
                       capture_output=True, text=True, timeout=300, stdin=subprocess.DEVNULL)
    if r.returncode != 0:
        raise RuntimeError(f"FFmpeg mux falló:\n{(r.stderr or '')[-800:]}")
    return dest


if __name__ == "__main__":   # un proceso de captura de `capturar`: python -m engine.production.escenas <encargo.json>
    import sys
    _e = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    _capturar_tramos(_e["paginas"], _e["tramos"], Path(_e["dest"]), _e["png"], _e.get("tam"), clip=_e.get("clip"))
