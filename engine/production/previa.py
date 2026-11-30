"""Vista previa de una pieza `explica`: unos fotogramas de cada escena, con la mascota encima, en segundos y sin render
(el autor, 6-nov-2026: «los vídeos tardan 30-40 minutos… ¿se renderiza entero cada vez?»). Las páginas son las mismas que
irían al render (explica.producir con `previa=`), así que lo que se ve aquí es lo que saldrá; solo faltan los
fundidos entre escenas, el audio y, en las escenas con vídeo de fondo, el vídeo.

    scripts\\python-gpu.cmd scripts\\pieza.py previa <marca> <id> [--escenas 1,3]

Deja en salida/previa/: `escenas.png` (una fila por escena: su frase y 6-8 instantes con el segundo y la palabra que
se dice) y `escena_NN.png` (la fila de cada una, más grande). Antes del render completo: se mira, se arregla el
dibujo o la cámara y se vuelve a lanzar, hasta que esté bien. Las 2 piezas del 6-nov se hicieron cada una su
previa a mano (~4 min) y m29 llegó a 3 renders completos (~4 min cada uno con su revisión) para ajustar posiciones.
"""
from __future__ import annotations

import base64
import shutil
from io import BytesIO
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

from engine.production import escenas as es

POR_ESCENA = 7        # instantes por escena, como mucho
SEPARACION = 0.3      # dos instantes más juntos que esto, uno solo


def instantes(dur: float, momentos: list[float]) -> list[float]:
    """El principio, el final y los momentos en que pasa algo (fin de cada animación, cada parada de la cámara),
    sin repetir; si son muchos, repartidos."""
    fin = max(0.0, dur - 0.1)
    ts = sorted({0.15, fin, *(min(fin, max(0.0, m)) for m in momentos)})
    juntos: list[float] = []
    for t in ts:
        if not juntos or t - juntos[-1] >= SEPARACION:
            juntos.append(t)
    if len(juntos) > POR_ESCENA:   # el primero, el último y el resto repartidos
        paso = (len(juntos) - 1) / (POR_ESCENA - 1)
        juntos = [juntos[round(i * paso)] for i in range(POR_ESCENA)]
    return juntos


def _palabra(palabras: list[tuple[float, str]], t: float) -> str:
    dichas = [w for s, w in palabras if s <= t]
    return dichas[-1] if dichas else ""


def _fuente(tam: int):
    for f in ("arialbd.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(f, tam)
        except OSError:
            pass
    return ImageFont.load_default()


def _captura(pg, cdp, t: float, png: bool) -> Image.Image:
    pg.evaluate(f"pintar({t:.4f})")
    op = {"format": "png"} if png else {"format": "jpeg", "quality": 92}
    return Image.open(BytesIO(base64.b64decode(cdp.send("Page.captureScreenshot", op)["data"])))


def hacer(escenas: list[dict], lineas: list[dict] | None, spec: dict, out_dir: Path,
          solo: set[int] | None = None) -> Path:
    """Para `explica.producir(…, previa=…)`. `solo`: números de escena (desde 1) que se quieren ver."""
    from playwright.sync_api import sync_playwright

    trabajo, dest = out_dir / "_escenas", out_dir / "previa"
    shutil.rmtree(dest, ignore_errors=True)
    dest.mkdir(parents=True, exist_ok=True)
    trabajo.mkdir(parents=True, exist_ok=True)
    capa = None
    # el avatar humano (presentador.avatar) no sale en la previa: generarlo cuesta minutos de gráfica por frase
    if spec.get("presentador") and lineas and not spec["presentador"].get("avatar"):
        from engine.production.mascotas import energia_voz, presentador
        from engine.production.mascotas.capa import pagina_capa
        pres = spec["presentador"]
        total_p = sum(float(e.get("dur", 0)) for e in escenas)
        audio = energia_voz([(ln["clip"], ln["tv"]) for ln in lineas if ln.get("clip")], total_p)
        keys, habla, andares, sellos, _ = presentador.pistas(pres, lineas, audio=audio)
        capa = pagina_capa(trabajo, keys, habla, andares=andares, sellos=sellos, pagina=pres.get("pagina"),
                           mascota=pres.get("mascota", "codi"), total=total_p, audio=audio)
    filas = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": es.W, "height": es.H}, device_scale_factor=1)
        cdp = pg.context.new_cdp_session(pg)
        pc = None
        if capa:
            pc = b.new_page(viewport={"width": es.W, "height": es.H}, device_scale_factor=1)
            cdp_c = pc.context.new_cdp_session(pc)
            pc.goto(capa.as_uri(), wait_until="load")
            pc.evaluate(es._ESPERA_JS)
            cdp_c.send("Emulation.setDefaultBackgroundColorOverride", {"color": {"r": 0, "g": 0, "b": 0, "a": 0}})
        for k, esc in enumerate(escenas):
            if solo and k + 1 not in solo:
                continue
            info = esc.get("previa") or {}
            ruta = trabajo / f"previa_{k:02d}.html"
            ruta.write_text(esc["html"], encoding="utf-8")
            pg.goto(ruta.as_uri(), wait_until="load")
            pg.evaluate(es._ESPERA_JS)
            fotos = []
            quieto = info.get("fondo_quieto")   # clip comentado: un fotograma del clip en su pantalla, debajo
            if quieto:
                cdp.send("Emulation.setDefaultBackgroundColorOverride", {"color": {"r": 0, "g": 0, "b": 0, "a": 0}})
            for t in instantes(esc["dur"], info.get("momentos") or []):
                if quieto:
                    m = quieto["marco"]
                    im = Image.new("RGBA", (es.W, es.H), "black")
                    im.paste(Image.open(quieto["foto"]).convert("RGBA").resize((m["ancho"], m["alto"])), (m["x"], m["y"]))
                    im.alpha_composite(_captura(pg, cdp, t, True).convert("RGBA"))
                else:
                    im = _captura(pg, cdp, t, False).convert("RGBA")
                if pc:
                    im.alpha_composite(_captura(pc, cdp_c, info.get("t0", 0.0) + t, True).convert("RGBA"))
                fotos.append((t, _palabra(info.get("palabras") or [], t), im.convert("RGB")))
            if quieto:
                cdp.send("Emulation.setDefaultBackgroundColorOverride", {})
            ruta.unlink(missing_ok=True)
            filas.append((k, esc, info, fotos))
        b.close()
    if capa:
        capa.unlink(missing_ok=True)

    def fila(k, esc, info, fotos, ancho: int) -> Image.Image:
        alto = ancho * es.H // es.W
        cab, pie = 46, 34
        img = Image.new("RGB", (max(1, len(fotos)) * (ancho + 6) + 6, cab + alto + pie + 6), "#1d1b2e")
        d = ImageDraw.Draw(img)
        voz = info.get("voz", "")
        d.text((8, 10), f"{k + 1} · {esc['dur']:.1f} s{' · vídeo de fondo: aquí no sale' if esc.get('fondo_video') and not info.get('fondo_quieto') else ''}"
                        f" · «{voz[:110]}{'…' if len(voz) > 110 else ''}»", fill="#fff", font=_fuente(22))
        for i, (t, w, im) in enumerate(fotos):
            x = 6 + i * (ancho + 6)
            img.paste(im.resize((ancho, alto), Image.LANCZOS), (x, cab))
            d.text((x + 4, cab + alto + 6), f"{t:.1f} s  {w}"[:ancho // 11], fill="#ffd34d", font=_fuente(20))
        return img

    for k, esc, info, fotos in filas:
        fila(k, esc, info, fotos, 300).save(dest / f"escena_{k + 1:02d}.png")
    hojas = [fila(k, esc, info, fotos, 160) for k, esc, info, fotos in filas]
    if hojas:
        total = Image.new("RGB", (max(h.width for h in hojas), sum(h.height for h in hojas)), "#1d1b2e")
        y = 0
        for h in hojas:
            total.paste(h, (0, y))
            y += h.height
        total.save(dest / "escenas.png")
    return dest


def fotogramas(video: Path, tiempos: list[float]) -> dict[float, Image.Image]:
    """Los fotogramas de `tiempos` en una sola pasada de FFmpeg (6-nov-2026: uno por orden eran ~55 FFmpeg y ~20 s en
    la revisión). El de cada t es el n.º round(t·fps); si el vídeo acaba antes que el audio, el último. {} si falla."""
    import subprocess
    import tempfile

    from engine.production.assembler import ffmpeg_bin, ffprobe_bin
    r = subprocess.run([ffprobe_bin(), "-v", "error", "-select_streams", "v:0", "-count_packets",
                        "-show_entries", "stream=r_frame_rate,nb_read_packets", "-of", "csv=p=0", str(video)],
                       capture_output=True, text=True, stdin=subprocess.DEVNULL)
    try:
        fr, n = r.stdout.strip().split(",")[:2]
        a, b = fr.split("/")
        fps, total = int(a) / int(b), int(n)
    except ValueError:
        return {}
    num = {t: min(total - 1, max(0, round(t * fps))) for t in tiempos}
    orden = sorted(set(num.values()))
    with tempfile.TemporaryDirectory() as d:
        sel = "+".join(f"eq(n\\,{i})" for i in orden)
        subprocess.run([ffmpeg_bin(), "-v", "error", "-i", str(video), "-vf", f"select='{sel}'", "-vsync", "0",
                        "-c:v", "png", str(Path(d) / "f%04d.png")], capture_output=True, stdin=subprocess.DEVNULL)
        sacados = sorted(Path(d).glob("f*.png"))
        if len(sacados) != len(orden):
            return {}
        img = {i: Image.open(p).convert("RGB") for i, p in zip(orden, sacados)}
    return {t: img[num[t]] for t in tiempos}


def miniaturas(video: Path, escenas: list[tuple[int, float]], dest: Path, ancho: int = 270) -> None:
    """Una miniatura por escena (`escNN.jpg`, NN = su número en `escenas:` del guion) del vídeo hecho, en el segundo dado
    (el medio de la escena). Para el editor del panel. Si no salen, no para nada."""
    try:
        fotos = fotogramas(video, [t for _, t in escenas])
        if not fotos:
            return
        dest.mkdir(parents=True, exist_ok=True)
        for n, t in escenas:
            im = fotos[t].copy()
            im.thumbnail((ancho, ancho * es.H // es.W))
            im.save(dest / f"esc{n:02d}.jpg", "JPEG", quality=80, optimize=True)
    except Exception as e:  # noqa: BLE001
        print(f"aviso: miniaturas de las escenas: {e}")


def previa(spec_path: Path, brand: str, solo: set[int] | None = None, log: Any = None) -> Path:
    from engine.production.formats import explica
    return explica.producir(spec_path, brand=brand, log=log,
                            previa=lambda escenas, lineas, spec, out_dir: hacer(escenas, lineas, spec, out_dir, solo))
