"""Analizador de vídeos de referencia (Instagram, TikTok, YouTube…): baja el vídeo CON AUDIO y saca todo lo que hace
falta para estudiarlo y hacer uno mejor. El procedimiento completo (estadísticas, lectura, cómo pasarlo a pieza) está
en docs/ANALISIS_REFERENCIAS.md.

    scripts\\python-gpu.cmd scripts\\analizar_referencia.py <url | ruta.mp4> [--nombre slug] [--modelo medium]
        [--vistas N --seguidores N --compartidos N --guardados N]   (lo que se ve en el navegador y yt-dlp no da)
        [--sin-bajar]                                               (rehace el análisis con el vídeo ya bajado)

Deja en brands/_shared/referencias/<slug>/ (en git solo los .md):
    video.mp4 + info.json   (yt-dlp: texto del post, me gusta, comentarios, vistas si las da, cuenta, fecha; y lo
                             apuntado a mano con --vistas…, con la fecha en que se miró)
    transcripcion.json      (Whisper: cada palabra con su tiempo)
    gancho.png              (los 3 primeros segundos a 10 fotogramas/s: qué se ve y se lee antes de que se vayan)
    segundos.png            (un fotograma por segundo: cada escena y cada cambio de texto)
    hoja.png                (un fotograma tras cada corte de plano, con su segundo)
    imagen.jpg              (solo si es una imagen fija puesta como reel: la imagen a tamaño completo, para leerla)
    analisis.md             (tipo de publicación, métricas: estadísticas y ratios, ritmo, pausas, audio, guion con
                             tiempos, texto del post)
Una foto o un carrusel solo de imágenes (26-oct-2026): diapositiva_NN.jpg, diapositivas.png (todas numeradas), info.json
y un analisis.md con cifras, el texto de cada diapositiva (OCR) y el del post; sin Whisper ni hojas de vídeo.
Un vídeo largo (más de 3 min, 29-oct-2026): baja a 720p como mucho, el texto sale de los subtítulos de YouTube (subs.*.json3)
o de Whisper small, hoja.png reparte 64 fotogramas por todo el vídeo, gancho.png son los 10 primeros segundos, no hay
segundos.png y analisis.md va por capítulos (ver LARGO_S).
La lectura (qué funciona, qué falla y qué hacemos mejor) va aparte, en lectura.md, para que no la pise otra pasada.
Uso interno para analizar referencias; los vídeos ajenos no se republican.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from engine.production.assembler import ffmpeg_bin, probe_duration  # noqa: E402

DEST = REPO / "brands" / "_shared" / "referencias"
CAMPOS = ("title", "description", "uploader", "channel", "upload_date", "duration", "view_count", "like_count",
          "comment_count", "repost_count", "save_count", "channel_follower_count", "webpage_url", "chapters", "width", "height")
MANUALES = ("vistas", "seguidores", "compartidos", "guardados")
PAUSA = 0.35        # hueco entre palabras que ya se nota como pausa
# Vídeo largo de YouTube (29-oct-2026; formato `largo`, 8-15 min en horizontal): más de 3 min. Cambia el análisis:
#   - el texto, de los subtítulos de YouTube si los hay (al momento), y si no, Whisper `small` (unos 15 min para 15 min);
#   - hoja.png con 64 fotogramas repartidos por todo el vídeo (y el inicio de cada capítulo), sin segundos.png;
#   - gancho.png de los 10 primeros segundos a 2/s;
#   - analisis.md por capítulos.
LARGO_S = 180
SUB_IDIOMAS = ["es-orig", "es", "es-ES", "es-419", "en-orig", "en"]   # por este orden de preferencia
# como mucho 1280 de ancho: un horizontal baja a 720p (antes, un 4K de 15 min entero) y un vertical sigue a 1080x1920
FORMATO = ("bv*[width<=1280][ext=mp4]+ba[ext=m4a]/b[width<=1280][ext=mp4]/bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]"
           "/bv*+ba/b")


class SinVideo(RuntimeError):
    """La publicación no tiene vídeo: una foto o un carrusel solo de imágenes (yt-dlp no los baja)."""


def bajar(url: str, carpeta: Path) -> tuple[Path, dict]:
    import yt_dlp
    carpeta.mkdir(parents=True, exist_ok=True)
    opciones = {"outtmpl": str(carpeta / "video.%(ext)s"), "format": FORMATO,
                "merge_output_format": "mp4", "quiet": True, "no_warnings": True, "noplaylist": True}
    try:
        with yt_dlp.YoutubeDL(opciones) as y:
            info = y.extract_info(url, download=True)
    except yt_dlp.utils.DownloadError as e:
        if re.search(r"no video|There is no video|No video formats", str(e), re.I):
            raise SinVideo(str(e)) from e
        raise
    diapositivas = None
    if info.get("_type") == "playlist" and info.get("entries"):   # carrusel con vídeo: se analiza el primero
        diapositivas = len(info["entries"])
        info = info["entries"][0]
    video = next(carpeta.glob("video.*"))
    if video.suffix != ".mp4":
        video = video.rename(carpeta / "video.mp4")
    datos = {k: info.get(k) for k in CAMPOS}
    if diapositivas:
        datos["diapositivas"] = diapositivas
    return video, datos


def subtitulos(url: str, carpeta: Path) -> tuple[Path, str] | None:
    """Los subtítulos de YouTube (los puestos a mano o los automáticos) en json3, aparte del vídeo: si YouTube los
    niega (a veces da 429), el análisis sigue con Whisper. (archivo, idioma) o None."""
    import yt_dlp
    for f in carpeta.glob("subs.*.json3"):
        f.unlink()
    base = {"quiet": True, "no_warnings": True, "noprogress": True, "noplaylist": True, "socket_timeout": 30, "retries": 2}
    try:   # primero qué hay, y se baja UNO: pedir varios idiomas que no existen colgaba yt-dlp reintentando (29-oct)
        with yt_dlp.YoutubeDL({**base, "skip_download": True}) as y:
            info = y.extract_info(url, download=False)
        manual, auto = info.get("subtitles") or {}, info.get("automatic_captions") or {}
        lang = next((x for x in SUB_IDIOMAS if x in manual), None) or next((x for x in SUB_IDIOMAS if x in auto), None)
        if not lang:
            print("YouTube no da subtítulos en español ni en inglés: uso Whisper")
            return None
        with yt_dlp.YoutubeDL({**base, "outtmpl": str(carpeta / "subs.%(ext)s"), "skip_download": True,
                               "writesubtitles": lang in manual, "writeautomaticsub": lang not in manual,
                               "subtitleslangs": [lang], "subtitlesformat": "json3"}) as y:
            y.extract_info(url, download=True)
    except Exception as e:  # noqa: BLE001
        print(f"sin subtítulos de YouTube ({str(e)[:120]}): uso Whisper")
        return None
    f = carpeta / f"subs.{lang}.json3"
    return (f, lang + ("" if lang in manual else ", automáticos")) if f.exists() and f.stat().st_size > 200 else None


def palabras_json3(f: Path) -> list[dict]:
    """Los subtítulos json3 de YouTube como la transcripción de Whisper: [{text, start, end}] por palabra. Los automáticos
    traen cada palabra con su tiempo (tOffsetMs); los puestos a mano, la línea entera, y sus palabras se reparten su tiempo."""
    out: list[dict] = []
    for e in json.loads(f.read_text(encoding="utf-8")).get("events") or []:
        segs = [s for s in e.get("segs") or [] if (s.get("utf8") or "").strip()]
        if not segs:
            continue
        t0, fin = e.get("tStartMs", 0) / 1000, (e.get("tStartMs", 0) + (e.get("dDurationMs") or 0)) / 1000
        inicios = [t0 + s.get("tOffsetMs", 0) / 1000 for s in segs]
        for k, s in enumerate(segs):
            a, b = inicios[k], inicios[k + 1] if k + 1 < len(segs) else fin
            pal = [w for w in s["utf8"].split() if not re.fullmatch(r"\[[^\]]*\]", w)]   # fuera «[música]» y «[aplausos]»
            for j, w in enumerate(pal):
                out.append({"text": w, "start": round(a + (b - a) * j / len(pal), 2),
                            "end": round(max(a + (b - a) * (j + 1) / len(pal), a + 0.05), 2)})
    return out


def bajar_imagenes(url: str, carpeta: Path) -> tuple[list[Path], dict]:
    """Una foto o un carrusel solo de imágenes (26-oct-2026, el autor: «no está preparado para imagen o carrusel»): sin
    vídeo, yt-dlp da igual las cifras, el texto y la imagen de cada diapositiva (`ignore_no_formats_error`). Se bajan
    a diapositiva_NN.jpg, la mejor resolución que dé Instagram sin sesión."""
    import requests
    import yt_dlp
    carpeta.mkdir(parents=True, exist_ok=True)
    with yt_dlp.YoutubeDL({"quiet": True, "no_warnings": True, "skip_download": True, "noplaylist": True,
                           "ignore_no_formats_error": True}) as y:
        info = y.extract_info(url, download=False)
    ents = info.get("entries") or [info]
    fotos = []
    for n, e in enumerate(ents, 1):
        th = [t for t in (e.get("thumbnails") or []) if t.get("url")]
        src = (max(th, key=lambda t: (t.get("width") or 0) * (t.get("height") or 0) or t.get("preference") or 0)["url"]
               if any(t.get("width") for t in th) else e.get("thumbnail") or (th[-1]["url"] if th else None))
        if not src:
            continue
        r = requests.get(src, timeout=60, headers={"User-Agent": "Mozilla/5.0"})
        r.raise_for_status()
        dest = carpeta / f"diapositiva_{n:02d}.jpg"
        dest.write_bytes(r.content)
        fotos.append(dest)
    if not fotos:
        raise SinVideo("ni vídeo ni imágenes que bajar")
    datos = {k: info.get(k) for k in CAMPOS}
    datos["diapositivas"] = len(fotos)
    datos["tipo"] = "carrusel_imagenes" if len(ents) > 1 else "imagen"
    return fotos, datos


def texto_de_imagenes(fotos: list[Path]) -> list[str]:
    """Lo que pone en cada diapositiva (OCR local, sin IA de pago): en un carrusel lo que funciona suele ser el texto."""
    from engine.production.fotos_calidad import _ocr
    ocr, out = _ocr(), []
    for f in fotos:
        res, _ = ocr(str(f))
        lineas = [txt for caja, txt, conf in sorted(res or [], key=lambda r: (r[0][0][1], r[0][0][0]))
                  if float(conf) >= 0.6]   # RapidOCR da la confianza como texto
        out.append(" / ".join(lineas))
    return out


def hoja_imagenes(fotos: list[Path], dest: Path, por_fila: int = 6, alto: int = 520) -> Path:
    from PIL import Image, ImageDraw
    ims = []
    for f in fotos:
        im = Image.open(f).convert("RGB")
        ims.append(im.resize((round(im.width * alto / im.height), alto)))
    w = max(i.width for i in ims)
    por_fila = min(por_fila, len(ims))
    filas = (len(ims) + por_fila - 1) // por_fila
    lienzo = Image.new("RGB", (por_fila * w, filas * alto), "black")
    d = ImageDraw.Draw(lienzo)
    for k, im in enumerate(ims):
        x, y = (k % por_fila) * w, (k // por_fila) * alto
        lienzo.paste(im, (x, y))
        d.rectangle((x, y, x + 40, y + 26), fill="black")
        d.text((x + 6, y + 6), f"{k + 1}", fill="yellow")
    lienzo.save(dest)
    return dest


def informe_imagenes(slug: str, url: str, info: dict, textos: list[str]) -> str:
    m = info.get("manual") or {}
    seg = m.get("seguidores") or info.get("channel_follower_count")
    n = info.get("diapositivas") or len(textos)
    md = [f"# Referencia: {info.get('uploader') or info.get('channel') or '?'} · {slug}", "",
          f"- Enlace: {info.get('webpage_url') or url}",
          f"- Fecha: {info.get('upload_date')} · {'carrusel de ' + str(n) + ' imágenes' if n > 1 else 'una imagen'}", "",
          "## Estadísticas", "",
          f"- Me gusta {_n(info.get('like_count'))} · comentarios {_n(info.get('comment_count'))} · seguidores de la "
          f"cuenta {_n(seg)} (las fotos y carruseles no tienen vistas públicas)"]
    if m:
        md.append(f"- A mano (navegador, {m.get('fecha')}): " + ", ".join(f"{k} {_n(m[k])}" for k in MANUALES if k in m))
    md += ["", "## Tipo de publicación", "",
           f"- **{'Carrusel solo de imágenes' if n > 1 else 'Foto'}**: lo que funciona es lo que se lee y se guarda (una "
           "lista, un mapa, sitios con foto), no el movimiento. Míralas enteras en **diapositivas.png** y una a una en "
           "diapositiva_NN.jpg.",
           "- Nuestra versión, por defecto: un **vídeo** con la mascota de la marca narrando, una diapositiva → una "
           "escena, gancho en el segundo 0 con lo más llamativo y final que enlaza con el principio (bucle). Si son "
           "lugares reales, fotos con scripts/fotos_lugares.py (ESCENAS_SKILL.md, «Fotos de lugares desde Google Maps»). "
           "Ver docs/ANALISIS_REFERENCIAS.md, «Imágenes y carruseles».", "",
           "## Texto de cada diapositiva (OCR)", ""]
    md += [f"- **{k}.** {t or '—'}" for k, t in enumerate(textos, 1)]
    md += ["", "## Texto del post", "", (info.get("description") or "—").strip(), "",
           "Hojas: diapositivas.png (todas, numeradas). La lectura, en lectura.md.", ""]
    return "\n".join(md)


def imagen_fija(video: Path, dur: float) -> bool:
    """¿Es una imagen quieta puesta como reel (con música)? freezedetect: el vídeo no cambia en casi todo su tiempo."""
    r = subprocess.run([ffmpeg_bin(), "-hide_banner", "-i", str(video), "-vf", "freezedetect=n=0.003:d=1", "-an",
                        "-f", "null", "-"], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    quieto = sum(float(x) for x in re.findall(r"freeze_duration: ([\d.]+)", r.stderr))
    if "freeze_start" in r.stderr and "freeze_end" not in r.stderr.split("freeze_start")[-1]:
        ini = float(re.findall(r"freeze_start: ([\d.]+)", r.stderr)[-1])   # congelado hasta el final: no hay freeze_end
        quieto += dur - ini
    return dur > 0 and quieto / dur >= 0.85


def guardar_imagen(video: Path, dur: float, dest: Path) -> Path:
    """El fotograma del medio a tamaño completo: en una imagen fija o infografía, lo que hay que leer es esto."""
    subprocess.run([ffmpeg_bin(), "-y", "-v", "error", "-ss", f"{dur / 2:.2f}", "-i", str(video), "-frames:v", "1",
                    "-q:v", "2", str(dest)], check=True, stdin=subprocess.DEVNULL)
    return dest


# Frases que Whisper se inventa en los silencios (sale de sus datos de entrenamiento: subtítulos de la comunidad)
ALUCINACIONES = ("subtítulos realizados por la comunidad de amara.org", "subtítulos por la comunidad de amara.org",
                 "gracias por ver el vídeo", "suscríbete al canal")


def tiene_audio(video: Path) -> bool:
    r = subprocess.run([ffmpeg_bin(), "-hide_banner", "-i", str(video)], capture_output=True, text=True,
                       stdin=subprocess.DEVNULL, timeout=60)
    return "Audio:" in r.stderr


def _sin_alucinaciones(pal: list[dict]) -> list[dict]:
    """Quita del final una de ALUCINACIONES si Whisper la ha puesto en el silencio de la cola."""
    plano = lambda t: re.sub(r"\W", "", t.lower())   # noqa: E731  («Amara .org» llega partido en dos palabras)
    frases = {plano(f) for f in ALUCINACIONES}
    for k in range(1, min(len(pal), 12) + 1):
        if plano("".join(w["text"] for w in pal[-k:])) in frases:
            return pal[:-k]
    return pal


def cortes(video: Path, umbral: float = 0.3) -> list[float]:
    r = subprocess.run([ffmpeg_bin(), "-hide_banner", "-i", str(video), "-vf", f"select='gt(scene,{umbral})',showinfo",
                        "-an", "-f", "null", "-"], capture_output=True, text=True, timeout=600, stdin=subprocess.DEVNULL)
    return [round(float(m), 2) for m in re.findall(r"pts_time:([\d.]+)", r.stderr)]


def _lienzo(fotos: list, dest: Path, por_fila: int) -> Path:
    from PIL import Image, ImageDraw
    if not fotos:
        raise RuntimeError("no se pudo sacar ningún fotograma")
    w, h = fotos[0][1].size
    filas = (len(fotos) + por_fila - 1) // por_fila
    lienzo = Image.new("RGB", (por_fila * w, filas * h), "black")
    d = ImageDraw.Draw(lienzo)
    for i, (t, im) in enumerate(fotos):
        x, y = (i % por_fila) * w, (i // por_fila) * h
        lienzo.paste(im, (x, y))
        d.rectangle((x, y, x + 62, y + 24), fill="black")
        d.text((x + 5, y + 5), f"{t:5.1f}s", fill="yellow")
    lienzo.save(dest)
    return dest


def hoja(video: Path, tiempos: list[float], dest: Path, por_fila: int = 8, ancho: int = 240) -> Path:
    from PIL import Image
    tmp = dest.parent / "_frames"
    tmp.mkdir(exist_ok=True)
    fotos = []
    for i, t in enumerate(tiempos[:64]):
        f = tmp / f"f{i:03d}.jpg"
        subprocess.run([ffmpeg_bin(), "-y", "-v", "error", "-ss", f"{t:.2f}", "-i", str(video), "-frames:v", "1",
                        "-vf", f"scale={ancho}:-1", str(f)], stdin=subprocess.DEVNULL)
        if f.exists():
            fotos.append((t, Image.open(f).convert("RGB")))
    try:
        return _lienzo(fotos, dest, por_fila)
    finally:
        for f in tmp.glob("*.jpg"):
            f.unlink()
        tmp.rmdir()


def rejilla(video: Path, dest: Path, fps: float, hasta: float | None = None, por_fila: int = 8,
            ancho: int = 270) -> Path:
    """Fotogramas seguidos a `fps` (desde el 0 o hasta `hasta` s): el gancho a 10/s, el vídeo entero a 1/s."""
    from PIL import Image
    tmp = dest.parent / "_rejilla"
    tmp.mkdir(exist_ok=True)
    cmd = [ffmpeg_bin(), "-y", "-v", "error", "-i", str(video)]
    if hasta:
        cmd += ["-t", f"{hasta:.2f}"]
    subprocess.run(cmd + ["-vf", f"fps={fps},scale={ancho}:-1", str(tmp / "r%03d.jpg")], stdin=subprocess.DEVNULL)
    fs = sorted(tmp.glob("r*.jpg"))
    try:   # el filtro fps toma el fotograma del centro de cada intervalo
        return _lienzo([((i + 0.5) / fps, Image.open(f).convert("RGB")) for i, f in enumerate(fs)], dest, por_fila)
    finally:
        for f in fs:
            f.unlink()
        tmp.rmdir()


def frases(palabras: list[dict]) -> list[list[dict]]:
    out, actual = [], []
    for w in palabras:
        actual.append(w)
        if re.search(r"[.!?…]$", w["text"].strip()) or len(actual) >= 22:
            out.append(actual)
            actual = []
    if actual:
        out.append(actual)
    return out


def audio(video: Path, pal: list[dict], dur: float) -> dict:
    """Lo que hay que oír: volumen, cuánto rato habla, música por debajo, pausas, golpes (efectos) y tono de la voz."""
    import numpy as np
    r = subprocess.run([ffmpeg_bin(), "-hide_banner", "-i", str(video), "-af", "ebur128=framelog=quiet", "-f", "null",
                        "-"], capture_output=True, text=True, timeout=600, stdin=subprocess.DEVNULL)
    lufs = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    lra = re.findall(r"LRA:\s+([\d.]+) LU", r.stderr)
    sr = 16000
    raw = subprocess.run([ffmpeg_bin(), "-v", "error", "-i", str(video), "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"],
                         capture_output=True, stdin=subprocess.DEVNULL, timeout=600).stdout
    x = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    out = {"lufs": float(lufs[-1]) if lufs else None, "lra": float(lra[-1]) if lra else None}
    if not len(x):
        return out
    hop = int(sr * 0.05)
    n = len(x) // hop
    db = 20 * np.log10(np.sqrt((x[:n * hop].reshape(n, hop) ** 2).mean(axis=1)) + 1e-9)
    t = np.arange(n) * 0.05
    voz = np.zeros(n, bool)
    for w in pal:
        voz[(t >= w["start"]) & (t <= w["end"])] = True
    out["voz_pct"] = round(float(voz.mean()) * 100)
    if voz.any() and (~voz).any():
        out["voz_db"], out["huecos_db"] = round(float(np.median(db[voz])), 1), round(float(np.median(db[~voz])), 1)
    # pausas: huecos entre palabras; el pico dentro del hueco dice si lo tapa un efecto o queda en silencio
    out["pausas"] = []
    for a, b in zip(pal, pal[1:]):
        if b["start"] - a["end"] >= PAUSA:
            seg = db[(t >= a["end"]) & (t <= b["start"])]
            out["pausas"].append({"desde": round(a["end"], 2), "dur": round(b["start"] - a["end"], 2),
                                  "entre": f"{a['text']} | {b['text']}",
                                  "pico_db": round(float(seg.max()), 0) if len(seg) else None})
    # golpes: subidas de más de 8 dB en 100 ms fuera de la voz (efectos), agrupados si están a menos de 0,3 s
    golpes: list[float] = []
    for i in range(2, n):
        if db[i] - db[i - 2] > 8 and not voz[i] and (not golpes or t[i] - golpes[-1] > 0.3):
            golpes.append(round(float(t[i]), 2))
    out["golpes"] = golpes
    # tono de la voz por autocorrelación en tramos de 40 ms (orientativo: grave < 165 Hz < aguda)
    f0, win = [], int(sr * 0.04)
    for w in pal:
        for i in range(int(w["start"] * sr), int(w["end"] * sr) - win, win):
            if i + win > len(x):   # los subtítulos de YouTube pueden pasarse del final del audio (29-oct-2026)
                break
            seg = x[i:i + win] - x[i:i + win].mean()
            if np.sqrt(np.mean(seg ** 2)) < 0.02:
                continue
            ac = np.correlate(seg, seg, "full")[win - 1:]
            lo, hi = sr // 400, sr // 70
            k = lo + int(np.argmax(ac[lo:hi]))
            if ac[k] > 0.3 * ac[0]:
                f0.append(sr / k)
    if f0:
        out["tono_hz"] = round(float(np.median(f0)))
    return out


def _n(v) -> str:
    return "—" if v in (None, "") else (f"{v:,}".replace(",", ".") if isinstance(v, int) else str(v))


def _pct(a, b) -> str:
    if not (isinstance(a, (int, float)) and isinstance(b, (int, float)) and b):
        return "—"
    p = a / b * 100
    return f"{p:.1f} %" if p >= 1 else f"{p:.2f} %"   # los comentarios suelen ir por debajo del 0,1 %


def _mmss(t: float) -> str:
    return f"{int(t // 60)}:{int(t % 60):02d}"


def tipo(info: dict, quieta: bool, pal: list[dict], dur: float = 0) -> list[str]:
    """Qué clase de publicación es y qué hacer con ella (24-oct-2026: llegan también imágenes y carruseles)."""
    out = ["## Tipo de publicación", ""]
    if dur > LARGO_S and not quieta:
        medidas = f", {info['width']}x{info['height']}" if info.get("width") and info.get("height") else ""
        out += [f"- **Vídeo largo** ({_mmss(dur)}{medidas}): se replica con docs/REPLICAR_LARGO.md, primero un esquema por "
                "capítulos que aprueba el autor y luego el formato `largo` (engine/production/formats/LARGO_SKILL.md). "
                "Las reglas del corto (gancho de 2 s, bucle, 25-40 s) no valen aquí."]
    elif quieta:
        out += ["- **Imagen fija puesta como reel**" + (" (con música, sin voz)" if not pal else "") + ": lo que funciona "
                "es la imagen (una infografía, un mapa, una lista para leer y guardar), no el movimiento. "
                "Léela entera en **imagen.jpg** (tamaño completo).",
                "- Nuestra versión, por defecto: un **vídeo ilustrado** con la mascota narrando, que construye esa imagen "
                "por partes (gancho en el segundo 0 con lo más llamativo) y acaba en la imagen completa, que es la que se "
                "guarda y enlaza con el principio (bucle). Ver docs/ANALISIS_REFERENCIAS.md, «Imágenes y carruseles»."]
    elif info.get("diapositivas"):
        out += [f"- **Carrusel de {info['diapositivas']} diapositivas con vídeo**: aquí se analiza solo la primera. "
                "Mira el resto en la publicación antes de decidir la nuestra."]
    else:
        out += ["- Vídeo."]
    return out + [""]


def informe(slug: str, url: str, info: dict, dur: float, cs: list[float], pal: list[dict], au: dict,
            quieta: bool = False) -> str:
    m = info.get("manual") or {}
    vistas = m.get("vistas") or info.get("view_count")
    seg = m.get("seguidores") or info.get("channel_follower_count")
    comp = m.get("compartidos") or info.get("repost_count")
    guard = m.get("guardados") or info.get("save_count")
    habla = sum(w["end"] - w["start"] for w in pal)
    inter = [b - a for a, b in zip([0.0, *cs], [*cs, dur])]
    pausas = au.get("pausas", [])
    largo = dur > LARGO_S and not quieta
    caps = [c for c in info.get("chapters") or [] if c.get("start_time") is not None]
    md = [f"# Referencia: {info.get('uploader') or info.get('channel') or '?'} · {slug}", "",
          f"- Enlace: {info.get('webpage_url') or url}",
          f"- Fecha: {info.get('upload_date')} · duración {dur:.1f} s" + (f" ({_mmss(dur)})" if largo else ""),
          *([f"- Texto: {info['transcripcion']}"] if info.get("transcripcion") else []), "",
          "## Estadísticas", "",
          f"- Vistas {_n(vistas)} · me gusta {_n(info.get('like_count'))} · comentarios {_n(info.get('comment_count'))}"
          f" · compartidos {_n(comp)} · guardados {_n(guard)} · seguidores de la cuenta {_n(seg)}",
          f"- Me gusta/vistas {_pct(info.get('like_count'), vistas)} · comentarios/vistas "
          f"{_pct(info.get('comment_count'), vistas)} · compartidos/vistas {_pct(comp, vistas)} · guardados/vistas "
          f"{_pct(guard, vistas)} · vistas/seguidores {f'{vistas / seg:.0f}×' if vistas and seg else '—'}"]
    if m:
        md.append(f"- A mano (navegador, {m.get('fecha')}): " + ", ".join(f"{k} {_n(m[k])}" for k in MANUALES if k in m))
    md += ["", *tipo(info, quieta, pal, dur)]
    if largo:   # la estructura, que es lo que hay que estudiar en un largo
        md += ["## Capítulos", ""]
        if caps:
            for c in caps:
                a, b = float(c["start_time"]), float(c.get("end_time") or dur)
                dentro = [w for w in pal if a <= w["start"] < b]
                md.append(f"- **{_mmss(a)}** {c.get('title') or '—'} · {_mmss(b - a)} · {len(dentro)} palabras"
                          + (f" · empieza: «{' '.join(w['text'] for w in dentro[:18])}…»" if dentro else ""))
        else:
            md.append("- Sin capítulos en YouTube: sácalos tú del guion de abajo y de hoja.png (64 fotogramas repartidos).")
        md += ["", f"- Primer minuto (la promesa y la respuesta corta): «{' '.join(w['text'] for w in pal if w['start'] < 60)[:900]}»"
               if pal else "- Sin texto", ""]
    md += ["## Ritmo", "",
           f"- Cortes de plano: {len(cs)} → uno cada {dur / max(1, len(cs) + 1):.1f} s de media "
           f"(plano más largo {max(inter):.1f} s). Con 0 cortes es animación sobre un mismo fondo: mira "
           + ("hoja.png" if largo else "segundos.png"),
           (f"- Voz: {len(pal)} palabras, {len(pal) / max(1, dur):.2f} palabras/s del vídeo "
            f"({len(pal) / max(0.1, habla):.2f} mientras habla); primera palabra en {pal[0]['start']:.2f} s, "
            f"última en {pal[-1]['end']:.2f} s (cola sin voz {max(0, dur - pal[-1]['end']):.1f} s)") if pal else "- Sin voz",
           *(["- Con los tiempos de los subtítulos (aproximados) no se miden las pausas ni cuánto rato habla: los números de "
              "pausas y de «habla el … %» no valen aquí."] if str(info.get("transcripcion", "")).startswith("subtítulos") else []),
           f"- Pausas de ≥{PAUSA} s: {len(pausas)}, suman {sum(p['dur'] for p in pausas):.1f} s "
           f"({sum(p['dur'] for p in pausas) / max(1, dur) * 100:.0f} % del vídeo)", "",
           "## Audio", "",
           f"- Volumen {au.get('lufs')} LUFS integrado · rango {au.get('lra')} LU (redes: unos -14 LUFS)",
           f"- Habla el {au.get('voz_pct', '—')} % del tiempo · voz {au.get('voz_db', '—')} dBFS · en los huecos "
           f"{au.get('huecos_db', '—')} dBFS (música o fondo por debajo de la voz)",
           f"- Tono medio de la voz: {au.get('tono_hz', '—')} Hz (orientativo: grave < 165 Hz < aguda)",
           f"- Golpes fuera de la voz (efectos): {len(au.get('golpes', []))} → "
           + (", ".join(f"{g:.1f}" for g in au.get("golpes", [])) or "—"), "",
           "### Pausas (desde · duración · entre qué palabras · pico dentro: alto = lo tapa un efecto)"
           + (" — en un largo, solo las 15 más largas" if largo else ""), ""]
    lista_p = sorted(pausas, key=lambda p: -p["dur"])[:15] if largo else pausas
    md += [f"- {p['desde']:5.2f} s · {p['dur']:.2f} s · «{p['entre']}» · {p['pico_db']} dBFS" for p in lista_p] or ["—"]
    md += ["", "## Guion (voz con tiempos y palabras/s de cada frase)", ""]
    sig = 0   # en un largo, con el título de cada capítulo donde empieza
    for f in frases(pal):
        while largo and sig < len(caps) and f[0]["start"] >= float(caps[sig]["start_time"]) - 0.5:
            md += ["", f"### {_mmss(float(caps[sig]['start_time']))} · {caps[sig].get('title') or ''}", ""]
            sig += 1
        d = f[-1]["end"] - f[0]["start"]
        md.append(f"- **{f[0]['start']:5.1f} s** ({len(f) / max(d, 0.1):.1f}/s) {' '.join(w['text'] for w in f)}")
    md += ["", "## Cortes de plano (s)", "", ", ".join(f"{c:.1f}" for c in cs) or "—",
           "", "## Texto del post", "", (info.get("description") or "—").strip(), "",
           ("Hojas: gancho.png (0-10 s a 2/s) y hoja.png (64 fotogramas repartidos por todo el vídeo, más el inicio de cada "
            "capítulo). La lectura, en lectura.md.") if largo else
           "Hojas: gancho.png (0-3 s a 10/s), segundos.png (1/s), hoja.png (tras cada corte). La lectura, en lectura.md.",
           ""]
    return "\n".join(md)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("--nombre")
    ap.add_argument("--modelo", help="Whisper: base|small|medium (por defecto medium, mejor con música debajo; en un "
                                     "largo sin subtítulos de YouTube, small)")
    ap.add_argument("--sin-bajar", action="store_true", help="usar el video.mp4 e info.json que ya hay")
    for k in MANUALES:
        ap.add_argument(f"--{k}", type=int, help=f"{k} vistos en el navegador (yt-dlp no los da)")
    a = ap.parse_args()
    v = re.search(r"[?&]v=([\w-]{6,})", a.url)   # youtube.com/watch?v=ID: el ID (antes salía «watch»)
    base = Path(a.url).stem if Path(a.url).is_file() else v.group(1) if v else a.url.split("?")[0].rstrip("/").split("/")[-1]
    slug = a.nombre or re.sub(r"[^a-zA-Z0-9_-]", "", base)[:40] or "referencia"
    carpeta = DEST / slug
    if a.sin_bajar:
        video = carpeta / "video.mp4"
        info = json.loads((carpeta / "info.json").read_text(encoding="utf-8"))
    elif Path(a.url).is_file():                 # un mp4 local (p. ej. nuestro FINAL, para compararlo con la referencia)
        import shutil
        carpeta.mkdir(parents=True, exist_ok=True)
        video = Path(shutil.copy2(a.url, carpeta / "video.mp4"))
        info = {"title": Path(a.url).stem, "uploader": "local", "webpage_url": str(Path(a.url).resolve())}
    else:
        try:
            video, info = bajar(a.url, carpeta)
        except SinVideo:
            # una foto o un carrusel solo de imágenes (26-oct-2026): se bajan sus diapositivas, se lee su texto y va
            # un analisis.md propio (sin ritmo, voz ni audio, que no tienen)
            fotos, info = bajar_imagenes(a.url, carpeta)
            viejo = carpeta / "info.json"
            if viejo.exists():
                info["manual"] = json.loads(viejo.read_text(encoding="utf-8")).get("manual")
            manual = {k: getattr(a, k) for k in MANUALES if getattr(a, k) is not None}
            if manual:
                info["manual"] = {**(info.get("manual") or {}), **manual, "fecha": dt.date.today().isoformat()}
            info = {k: v for k, v in info.items() if v is not None}
            (carpeta / "info.json").write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
            hoja_imagenes(fotos, carpeta / "diapositivas.png")
            (carpeta / "analisis.md").write_text(informe_imagenes(slug, a.url, info, texto_de_imagenes(fotos)),
                                                 encoding="utf-8")
            print(f"IMÁGENES: {len(fotos)} diapositiva(s) → {carpeta / 'analisis.md'}")
            return 0
        viejo = carpeta / "info.json"   # no perder lo apuntado a mano en una pasada anterior
        if viejo.exists():
            info["manual"] = json.loads(viejo.read_text(encoding="utf-8")).get("manual")
    manual = {k: getattr(a, k) for k in MANUALES if getattr(a, k) is not None}
    if manual:
        info["manual"] = {**(info.get("manual") or {}), **manual, "fecha": dt.date.today().isoformat()}
    info = {k: v for k, v in info.items() if v is not None}
    (carpeta / "info.json").write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")

    dur = probe_duration(video)
    largo = dur > LARGO_S
    cs = cortes(video)
    if largo:   # 64 fotogramas repartidos por todo el vídeo, y el inicio de cada capítulo (hasta 24)
        caps = [float(c["start_time"]) + 0.5 for c in info.get("chapters") or [] if c.get("start_time") is not None][:24]
        paso = dur / (64 - len(caps))
        tiempos = sorted({round(min(dur - 0.5, t), 2) for t in [*caps, *(0.5 + paso * k for k in range(64 - len(caps)))]})
        hoja(video, tiempos, carpeta / "hoja.png")
        rejilla(video, carpeta / "gancho.png", 2, hasta=10.2)
        (carpeta / "segundos.png").unlink(missing_ok=True)   # 1/s de 15 min eran 900 fotogramas en una imagen
    else:
        tiempos = sorted({0.2, *[min(dur - 0.1, c + 0.25) for c in cs]})
        if len(tiempos) < 12:                       # pocos cortes (plano fijo animado): además uno cada 3 s
            tiempos = sorted(set(tiempos) | {round(x * 3.0 + 0.5, 2) for x in range(int(dur // 3))})
        hoja(video, tiempos, carpeta / "hoja.png")
        rejilla(video, carpeta / "gancho.png", 10, hasta=3.2)
        rejilla(video, carpeta / "segundos.png", 1, por_fila=9)
    trans = carpeta / "transcripcion.json"
    subs = (subtitulos(a.url, carpeta) if largo and not a.sin_bajar and not Path(a.url).is_file()
            and re.search(r"youtu\.?be", a.url) else None)
    if a.sin_bajar and trans.exists():
        pal = json.loads(trans.read_text(encoding="utf-8"))
    elif subs:                                  # un largo de YouTube: su texto, sin Whisper
        pal = palabras_json3(subs[0])
        info["transcripcion"] = f"subtítulos de YouTube ({subs[1]}), tiempos por palabra aproximados"
        trans.write_text(json.dumps(pal, ensure_ascii=False), encoding="utf-8")
    elif not tiene_audio(video):                # Instagram no deja bajar la música con licencia: vídeo mudo
        print("SIN AUDIO: el vídeo bajado no trae pista de sonido (música con licencia de la app); sigo sin voz")
        pal = []
        trans.write_text("[]", encoding="utf-8")
    else:
        from engine.core.cerrojo import cerrojo, ocupado
        from engine.production.transcriber import en_gpu, transcribe
        modelo = a.modelo or ("small" if largo else "medium")
        if (quien := ocupado("gpu")) and quien.startswith("avatar"):
            # el avatar tiene la gráfica entre 10 y 95 min (17-nov-2026): no se espera, Whisper va en la CPU (~4x más lento)
            print(f"La gráfica la tiene el avatar ({quien}); Whisper en la CPU")
            pal = transcribe(video, language="es", model_size=modelo)
        else:
            with cerrojo("gpu", f"whisper {slug}"):   # varias réplicas a la vez: Whisper de uno en uno en la GPU
                try:
                    pal = transcribe(video, language="es", model_size=modelo, **en_gpu())
                except RuntimeError as e:   # la tarjeta ocupada o sin sus DLL: en CPU, como antes
                    print(f"Whisper en la GPU falló ({str(e)[:120]}); sigo en CPU")
                    pal = transcribe(video, language="es", model_size=modelo)
        pal = _sin_alucinaciones(pal)
        info["transcripcion"] = f"Whisper {modelo}"
        trans.write_text(json.dumps(pal, ensure_ascii=False), encoding="utf-8")
    au = audio(video, pal, dur)
    quieta = not cs and imagen_fija(video, dur)
    if quieta:
        guardar_imagen(video, dur, carpeta / "imagen.jpg")
    (carpeta / "analisis.md").write_text(informe(slug, a.url, info, dur, cs, pal, au, quieta), encoding="utf-8")
    print(carpeta / "analisis.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
