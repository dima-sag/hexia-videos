"""VÍDEO REAL de fondo en las escenas del motor (el autor, 27-oct-2026: vídeos de lugares de Madrid con el oso narrando,
«con imágenes y vídeos de calidad combinados con ilustraciones». La referencia, Ddvhz0WgHA2, corta a un clip real del
sitio cada ~2 s y pone encima tarjetas, rutas y marcadores).

Cómo va (lo usa `escenas.render` con las escenas que traen `fondo_video`):
  1. la página HTML de la escena se captura con fondo TRANSPARENTE (PNG con alfa, como la capa de la mascota): rótulos,
     tarjetas, mapa, subtítulos y el velo oscuro de arriba y abajo para que se lean;
  2. FFmpeg prepara el fondo con los clips: cada trozo se recorta a 9:16 alrededor de su `foco`, se escala a 1080x1920,
     se ajusta a su duración (cámara lenta suave si hace falta, nunca congelado) y va sin audio;
  3. FFmpeg pone la capa encima y deja los fotogramas en JPEG con el mismo nombre que los de Chromium
     (`e{k:02d}_{i:05d}.jpg`), así que el montaje de siempre (transiciones, bucle, barra) no cambia.
La mascota y lo demás que se pega después (presentador) va encima de todo, como siempre.

En la pieza (`explica`; `fondo:` por escena o para todas):
    fondo: {video: fotos/toledo_1.mp4, desde: 2.0, velocidad: 1.0, zoom: 1.0, foco: 0.5}
    fondo:                                   # varios clips seguidos en la misma escena
      videos:
        - fotos/toledo_1.mp4                 # el primero empieza con la escena
        - {video: fotos/toledo_2.mp4, desde: 3, en: "calles"}   # corta cuando la voz dice «calles» (o `en: 2.4` s)
        - {video: fotos/segovia_1.mp4, foco: 0.3, velocidad: 0.8}
      cada: 2.0                              # sin `en`: un corte cada 2 s, dando la vuelta a la lista (sin `cada`,
                                             # la escena se reparte a partes iguales)
      zoom: 1.05                             # lo común va aquí; cada clip lo puede cambiar
      velo: 1.0                              # fuerza del oscurecido de arriba y abajo (0 o false: sin velo)
      interpolar: auto                       # auto | movimiento | mezcla | no (ver «Fluidez»)
  - `foco` (0-1): centro horizontal del recorte 9:16 (0,5 = centrado); `foco_y`, el vertical (clips verticales o con
    zoom). `zoom` ≥ 1 recorta más (el clip pierde resolución: con un 4K horizontal, hasta ~1,1 sin que se note).
  - `desde`: segundo del clip en que empieza; `velocidad` < 1 = cámara lenta.
  - Fluidez (medida el 27-oct-2026 fotograma a fotograma): el vídeo va a 30 fps y nunca repite un fotograma.
      · Clip de 24/25 fps sin `velocidad`: ritmo nativo (x1,25 / x1,2), un fotograma suyo por cada uno del vídeo; a
        velocidad 1 exacta repetía uno cada 0,2 s (tirón visible en un vuelo de dron).
      · Cámara lenta sin fotogramas de sobra (un 60 fps aguanta 0,5 sin inventar nada; un 24 fps a 0,8, no): se
        inventan por movimiento (minterpolate, ~1 s de CPU por fotograma, en tramos en paralelo que empalman sobre la
        misma rejilla de tiempo). `interpolar: mezcla` funde fotogramas vecinos (casi gratis, algo de estela);
        `interpolar: no` los repite.
  - Clip más corto que su trozo: primero se ralentiza (hasta 0,5); si aun así no llega, va y vuelve (vaivén). Avisa.
FOTOS en la misma lista (28-oct-2026; antes cada pieza llevaba su `_kenburns.py`, m10, m11, m13 y c02): una entrada con
`imagen:` en vez de `video:` se convierte sola en un clip con zoom y desplazamiento lentos (`foto_a_clip`) y corta con
los demás igual que un vídeo:
        - {imagen: fotos/debod_1.jpg, en: "Debod"}                       # zoom 1,03 → 1,15, foco el de fotos/_fotos.json
        - {imagen: fotos/circulo_1.jpg, foco: 0.27, zoom: [1.0, 1.05], mueve: [520, 0]}   # panorámica: barrido lateral
        - {imagen: fotos/callao_1.jpg, zoom: [1.4, 1.62], difumina: [[975, 500, 1310, 830]]}   # un neón con marca, borroso
  - `zoom: [z0, z1]` (o un número: de 1,0 a ese), `mueve: [dx, dy]` px de pantalla a lo largo del clip, `foco`/`foco_y`
    (0-1, por defecto los de `fotos/_fotos.json` o el centro), `difumina`: cajas [x0, y0, x1, y1] en px de la FOTO
    (rótulos con marca), `dur`: segundos del clip (por defecto lo que sale en pantalla, mínimo KB_DUR: lento).
  - El clip se guarda en `fotos/_kb/` (fuera de git, como todos los .mp4) y no se rehace si no cambia nada.
Clips de bancos libres (Pexels, Pixabay, Commons): `scripts/clips.py`, que apunta autor y licencia en
`fotos/_clips.json`; `creditos()` los pone en el texto del post, y el autor de las fotos de Google Maps
(`fotos/_fotos.json`, de `scripts/fotos_lugares.py`) también.
"""
from __future__ import annotations

import json
import math
import re
import subprocess
from functools import lru_cache
from pathlib import Path
from typing import Any, Callable

from engine.production.assembler import ffmpeg_bin

W, H, FPS = 1080, 1920, 30          # los de escenas.py (no se importa para no crear un ciclo); `escenas.lienzo` los
                                    # cambia mientras se pinta un vídeo horizontal (los recortes «9:16» son entonces 16:9)
VEL_MIN = 0.5                       # cámara lenta máxima que se aplica sola a un clip corto
DEFECTO = {"desde": 0.0, "velocidad": 1.0, "zoom": 1.0, "foco": 0.5, "foco_y": 0.5}
_COMUNES = ("desde", "velocidad", "zoom", "foco", "foco_y")


def es_video(f: Any) -> bool:
    """¿Es un fondo de vídeo (`video:` o `videos:`)?"""
    return isinstance(f, dict) and bool(f.get("video") or f.get("videos"))


def _ffprobe() -> str:
    b = ffmpeg_bin()
    return b[:-len("ffmpeg")] + "ffprobe" if b.endswith("ffmpeg") else "ffprobe"


@lru_cache(maxsize=256)
def _info(ruta: str, _mtime: int) -> dict[str, Any]:
    r = subprocess.run([_ffprobe(), "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height,avg_frame_rate,r_frame_rate,color_transfer,start_time:stream_side_data=rotation:"
                        "stream_tags=rotate:format=duration", "-of", "json", ruta],
                       capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
    if r.returncode != 0:
        raise RuntimeError(f"ffprobe no lee {ruta}: {(r.stderr or '')[-300:]}")
    d = json.loads(r.stdout)
    s = (d.get("streams") or [{}])[0]
    w, h = int(s.get("width") or 0), int(s.get("height") or 0)
    rot = 0
    for sd in s.get("side_data_list") or []:
        if "rotation" in sd:
            rot = int(float(sd["rotation"]))
    rot = rot or int(float((s.get("tags") or {}).get("rotate", 0) or 0))
    if abs(rot) % 180 == 90:        # FFmpeg lo gira al decodificar: el recorte va sobre lo que se ve
        w, h = h, w

    def _fr(x: str | None) -> float:
        try:
            a, _, b = (x or "0/1").partition("/")
            return float(a) / float(b or 1)
        except (ValueError, ZeroDivisionError):
            return 0.0
    fps = _fr(s.get("avg_frame_rate")) or _fr(s.get("r_frame_rate")) or 30.0
    try:
        inicio = float(s.get("start_time") or 0)
    except ValueError:
        inicio = 0.0
    return {"ancho": w, "alto": h, "fps": round(fps, 3), "dur": float((d.get("format") or {}).get("duration") or 0),
            "hdr": s.get("color_transfer") in ("smpte2084", "arib-std-b67"), "inicio": inicio}


def info(ruta: Path | str) -> dict[str, Any]:
    """Ancho y alto tal como se ve (con la rotación aplicada), fps, duración y si es HDR."""
    p = Path(ruta)
    return _info(str(p), p.stat().st_mtime_ns)


def clips(f: dict[str, Any], base: Path) -> list[dict[str, Any]]:
    """El `fondo` de una escena → lista de clips con sus ajustes (los comunes del fondo + los del clip) y la ruta
    resuelta (relativa al spec)."""
    comunes = {k: f[k] for k in _COMUNES if k in f}
    lista = f.get("videos") or [{k: v for k, v in f.items() if k not in ("videos", "cada", "velo")}]
    out = []
    for c in lista:
        c = {"video": c} if isinstance(c, str) else dict(c)
        if c.get("imagen"):   # foto: su clip se hace en `plan`, cuando se sabe cuánto sale en pantalla
            foto = Path(c["imagen"]) if Path(c["imagen"]).is_absolute() else base / c["imagen"]
            if not foto.exists():
                raise FileNotFoundError(f"fondo de vídeo: no está la foto {foto}")
            # el clip ya sale a 1080x1920: se usa entero (zoom 1, centrado), a su ritmo
            out.append({**DEFECTO, **({"en": c["en"]} if "en" in c else {}), "ruta": None, "foto": foto, "kb": c,
                        "_vel_pedida": True, "interpolar": "no"})
            continue
        d = {**DEFECTO, **comunes, **c}
        ruta = Path(d["video"]) if Path(d["video"]).is_absolute() else base / d["video"]
        if not ruta.exists():
            raise FileNotFoundError(f"fondo de vídeo: no está {ruta}")
        out.append({**d, "ruta": ruta, "_vel_pedida": "velocidad" in c or "velocidad" in comunes,
                    "interpolar": c.get("interpolar", f.get("interpolar", "auto"))})
    return out


KB_DUR = 4.0                        # s mínimos del clip de una foto: 1,03 → 1,15 en 4 s es el zoom lento de m10-m13
KB_ZOOM = (1.03, 1.15)


def _registro_foto(foto: Path) -> dict[str, Any]:
    """Lo que `scripts/fotos_lugares.py` apuntó de esa foto en `fotos/_fotos.json` (foco, autor, fuente), o {}."""
    try:
        return (json.loads((foto.parent / "_fotos.json").read_text(encoding="utf-8")) or {}).get(foto.name) or {}
    except (OSError, json.JSONDecodeError):
        return {}


def foto_a_clip(foto: Path, kb: dict[str, Any], dur: float, avisos: list[str] | None = None) -> Path:
    """Una foto → clip de Ken Burns de 1080x1920 a 30 fps en `<carpeta de la foto>/_kb/` (lo que hacían los
    `_kenburns.py` de m10, m11, m13 y c02). Cada fotograma con Pillow (afín bicúbica, sin el temblor de `zoompan`);
    el centro de la vista es el foco, limitado a lo que deja ver el zoom, más el desplazamiento, sin enseñar el borde.
    No se rehace si la foto y los ajustes no cambian."""
    import hashlib

    from PIL import Image, ImageDraw, ImageFilter
    z = kb.get("zoom", KB_ZOOM)
    z0, z1 = (float(z[0]), float(z[1])) if isinstance(z, (list, tuple)) else (1.0, float(z))
    dx, dy = (float(v) for v in (kb.get("mueve") or (0, 0)))
    reg = _registro_foto(foto)
    fx0, fy0 = reg.get("foco") or (0.5, 0.5)
    fx, fy = float(kb.get("foco", fx0)), float(kb.get("foco_y", fy0))
    cajas = [[int(v) for v in b] for b in kb.get("difumina") or []]
    st = foto.stat()
    clave = json.dumps([foto.name, st.st_size, st.st_mtime_ns, z0, z1, dx, dy, fx, fy, round(dur, 2), cajas]
                       + ([W, H] if (W, H) != (1080, 1920) else []))   # otro lienzo (16:9, `escenas.lienzo`), otro clip
    dest = foto.parent / "_kb" / f"{foto.stem}_{hashlib.sha1(clave.encode()).hexdigest()[:10]}.mp4"
    indice = dest.parent / "_kb.json"           # clip → foto (para el crédito)
    if not reg.get("autor") and avisos is not None:
        avisos.append(f"{foto.name}: sin autor en fotos/_fotos.json; si la licencia pide crédito, va a mano en "
                      "caption_texto")
    if dest.exists():
        return dest
    dest.parent.mkdir(exist_ok=True)
    im = Image.open(foto).convert("RGB")
    for x0, y0, x1, y1 in cajas:               # rótulos con marca (neones, carteles) borrosos, con el borde suave
        m = 24
        a, b = (max(0, x0 - m), max(0, y0 - m)), (min(im.width, x1 + m), min(im.height, y1 + m))
        trozo = im.crop((*a, *b))
        mascara = Image.new("L", trozo.size, 0)
        ImageDraw.Draw(mascara).rounded_rectangle((m, m, trozo.width - m, trozo.height - m), radius=m, fill=255)
        im.paste(trozo.filter(ImageFilter.GaussianBlur(26)), a, mascara.filter(ImageFilter.GaussianBlur(m / 2)))
    w, h = im.size
    k = (h if w / h > W / H else w / (W / H)) / H   # px de la foto por px de pantalla, a zoom 1 (recorte 9:16 mayor)
    if k * H < H / 1.6 and avisos is not None:
        avisos.append(f"{foto.name}: {w}x{h}, el recorte 9:16 mide {k * H:.0f} px de alto: se verá blando")
    sobra = k / max(z0, z1)                     # >1: la foto tiene más resolución de la que se ve con el zoom mayor
    if sobra > 1.05:   # se reduce antes con Lanczos (la afín bicúbica de Pillow no filtra al reducir: dientes de sierra)
        im = im.resize((round(w / sobra), round(h / sobra)), Image.LANCZOS)
        w, h = im.size
        k = (h if w / h > W / H else w / (W / H)) / H
    n = max(2, int(round(dur * FPS)))
    vistas, recorta = [], 0.0                   # recorta: lo que el borde se come del desplazamiento pedido (para avisar)
    for i in range(n):
        u = i / (n - 1)
        s = k / (z0 + (z1 - z0) * u)            # px de la foto por px de pantalla
        mx, my = W / 2 * s, H / 2 * s
        vx = min(max(fx * w, mx), w - mx) + dx * u * s
        vy = min(max(fy * h, my), h - my) + dy * u * s
        cx, cy = min(max(vx, mx), w - mx), min(max(vy, my), h - my)
        recorta = max(recorta, abs(vx - cx) / s, abs(vy - cy) / s)
        vistas.append((s, 0, cx - W / 2 * s, 0, s, cy - H / 2 * s))   # pantalla (X, Y) → foto (cx + (X - W/2)·s, …)
    import os
    from concurrent.futures import ThreadPoolExecutor
    tmp = dest.with_suffix(".tmp.mp4")
    p = subprocess.Popen([ffmpeg_bin(), "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "15", "-pix_fmt",
                          "yuv420p", "-movflags", "+faststart", str(tmp)], stdin=subprocess.PIPE)
    # la afín de Pillow suelta el GIL: con 12 hilos, 26 ms por fotograma en vez de 260 (28-oct-2026); por tandas de
    # 24 para no tener el clip entero en memoria (6 MB por fotograma)
    hilos = max(1, min(12, (os.cpu_count() or 4) // 2, int(os.environ.get("CE_HILOS_RENDER", "12"))))
    with ThreadPoolExecutor(hilos) as ex:
        for a in range(0, n, 24):
            for fr in ex.map(lambda v: im.transform((W, H), Image.AFFINE, v, resample=Image.BICUBIC).tobytes(),
                             vistas[a:a + 24]):
                p.stdin.write(fr)
    p.stdin.close()
    if p.wait() != 0 or not tmp.exists():
        raise RuntimeError(f"FFmpeg no pudo hacer el clip de {foto.name}")
    tmp.replace(dest)
    if recorta > 25 and avisos is not None:
        avisos.append(f"{foto.name}: el borde de la foto para {recorta:.0f} px del `mueve` (más zoom o menos mueve)")
    try:
        idx = json.loads(indice.read_text(encoding="utf-8")) if indice.exists() else {}
    except (OSError, json.JSONDecodeError):
        idx = {}
    idx[dest.name] = foto.name
    indice.write_text(json.dumps(idx, ensure_ascii=False, indent=1), encoding="utf-8")
    return dest


def _encuadre(ancho: int, alto: int, zoom: float, foco: float, foco_y: float,
              prop: float | None = None) -> tuple[int, int, int, int]:
    """Recorte 9:16 (w, h, x, y) alrededor del foco (centro en fracciones del clip), como `escenas.preparar_foto`.
    `prop`: otra proporción (ancho/alto) en vez de la del lienzo (panel del estudio, engine/production/estudio.py)."""
    prop = prop or W / H
    cw, ch = (alto * prop, alto) if ancho / alto > prop else (ancho, ancho / prop)
    z = max(1.0, float(zoom))
    cw, ch = cw / z, ch / z
    cw, ch = int(cw) // 2 * 2, int(ch) // 2 * 2
    cx = min(max(float(foco) * ancho, cw / 2), ancho - cw / 2)
    cy = min(max(float(foco_y) * alto, ch / 2), alto - ch / 2)
    return cw, ch, int(round(cx - cw / 2)), int(round(cy - ch / 2))


def plan(f: dict[str, Any], base: Path, dur: float, tiempo: Callable[[Any], float] | None = None) -> dict[str, Any]:
    """Reparte la escena (`dur` s) entre los clips del fondo y deja cada trozo listo para `componer`:
    {segmentos: [{ruta, t0, t1, desde, velocidad, zoom, foco, foco_y, vaiven}], avisos}. `tiempo(en)` convierte el
    `en` de un clip (palabra de la voz o segundos) en segundos de la escena (lo da el formato)."""
    lista = clips(f, base)
    avisos: list[str] = []
    n = len(lista)
    cada = float(f.get("cada") or 0)
    con_en = [i for i, c in enumerate(lista) if i and c.get("en") is not None]
    # 1) cortes: (clip, t0)
    if cada > 0 and not con_en:
        partes = max(1, round(dur / cada))
        cortes = [(i % n, dur * i / partes) for i in range(partes)]
    else:
        ini: list[float | None] = [0.0] + [None] * (n - 1)
        for i in con_en:
            ini[i] = min(max(0.0, float(tiempo(lista[i]["en"]) if tiempo else float(lista[i]["en"]))), dur)
        conocidos = [(i, t) for i, t in enumerate(ini) if t is not None] + [(n, dur)]
        for (i0, a), (i1, b) in zip(conocidos, conocidos[1:]):   # los que no dicen `en`, repartidos entre medias
            for j in range(i0 + 1, i1):
                ini[j] = a + (b - a) * (j - i0) / (i1 - i0)
        if any(ini[j + 1] <= ini[j] for j in range(n - 1)):         # `en` desordenados: a partes iguales
            avisos.append("los `en` de los clips no van en orden: reparto la escena a partes iguales")
            ini = [dur * j / n for j in range(n)]
        cortes = [(i, float(ini[i])) for i in range(n)]
    # 1b) las fotos, a clip: tan largo como lo que sale en pantalla (y nunca menos de KB_DUR, para que vaya lento)
    for i, c in enumerate(lista):
        if c.get("foto") is not None:
            uso = sum((cortes[j + 1][1] if j + 1 < len(cortes) else dur) - t0 for j, (ii, t0) in enumerate(cortes)
                      if ii == i)
            if uso > 0:
                c["ruta"] = foto_a_clip(c["foto"], c["kb"], max(float(c["kb"].get("dur") or KB_DUR), uso + 0.2), avisos)
    # 2) cada trozo con su clip; si un clip vuelve a salir (`cada`), sigue por donde iba
    usado: dict[int, float] = {}
    segs = []
    for j, (i, t0) in enumerate(cortes):
        t1 = cortes[j + 1][1] if j + 1 < len(cortes) else dur
        c, inf = lista[i], info(lista[i]["ruta"])
        largo = t1 - t0
        vel = float(c["velocidad"])
        if not c["_vel_pedida"] and 23 <= inf["fps"] < FPS - 1:
            # ritmo nativo: un clip de 24/25 fps a 1,25/1,2 da exactamente un fotograma suyo por cada uno del vídeo
            # (fluido sin repetir ni inventar fotogramas; en paisajes y vuelos de dron no se nota que va más rápido)
            vel = round(FPS / inf["fps"], 4)
        desde = float(c["desde"]) + usado.get(i, 0.0)
        if desde + largo * vel > inf["dur"] - 0.05 and i in usado:   # se acabó el clip: vuelve a su `desde`
            desde = float(c["desde"])
        queda = inf["dur"] - desde - 0.05
        if queda <= 0.1:
            raise ValueError(f"fondo de vídeo: {c['ruta'].name} dura {inf['dur']:.1f} s y `desde` es {desde:.1f}")
        vaiven = False
        if queda < largo * vel:
            nueva = max(VEL_MIN, queda / largo)
            if nueva < vel:
                avisos.append(f"{c['ruta'].name}: corto para {largo:.1f} s; cámara lenta a {nueva:.2f}")
                vel = nueva
            if queda < largo * vel - 1e-3:
                vaiven = True
                avisos.append(f"{c['ruta'].name}: ni a {vel:.2f} llega ({queda:.1f} s de clip para {largo:.1f} s): "
                              "va y vuelve (mejor otro clip o más corto el trozo)")
        usado[i] = desde - float(c["desde"]) + largo * vel
        cw, ch, _, _ = _encuadre(inf["ancho"], inf["alto"], c["zoom"], c["foco"], c["foco_y"])
        if ch < H / 1.6:
            avisos.append(f"{c['ruta'].name}: el recorte 9:16 mide {cw}x{ch}: se amplía {H / ch:.1f}x y se verá blando")
        if inf["hdr"]:
            avisos.append(f"{c['ruta'].name}: es HDR; los colores pueden salir lavados (mejor la versión SDR)")
        interp = str(c["interpolar"])
        if inf["fps"] * vel < FPS - 1 and interp == "auto":
            interp = "mezcla" if vaiven else "movimiento"
            if not vaiven:
                avisos.append(f"{c['ruta'].name}: {inf['fps']:g} fps a {vel:.2f} no da 30 fotogramas por segundo: "
                              f"se inventan por movimiento ({largo:.1f} s de vídeo, ~{largo * FPS:.0f} s de CPU en "
                              "paralelo; `interpolar: mezcla` es casi gratis pero deja algo de estela)")
        segs.append({"ruta": str(c["ruta"]), "t0": round(t0, 4), "t1": round(t1, 4), "desde": round(desde, 3),
                     "velocidad": round(vel, 4), "zoom": float(c["zoom"]), "foco": float(c["foco"]),
                     "foco_y": float(c["foco_y"]), "vaiven": vaiven, "interpolar": interp})
    for a in avisos:
        print(f"AVISO fondo de vídeo: {a}")
    return {"segmentos": segs, "avisos": avisos}


def _modo(s: dict[str, Any]) -> str:
    """Cómo se llega a 30 fps: `fps` (le sobran o le llegan los fotogramas), `movimiento` (minterpolate: cámara lenta
    de verdad, ~1 s de CPU por fotograma: va por trozos en paralelo), `mezcla` (funde fotogramas vecinos: barato, algo
    de estela) o `no` (repite fotogramas)."""
    if info(s["ruta"])["fps"] * s["velocidad"] >= FPS - 1:
        return "fps"
    m = s.get("interpolar", "movimiento")
    return {"auto": "movimiento"}.get(m, m) if m in ("auto", "movimiento", "mezcla", "no") else "movimiento"


_MCI = f"minterpolate=fps={FPS}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1"


def _cadena(j: int, s: dict[str, Any], n: int) -> str:
    """Filtro de un trozo: ralentiza, recorta a 9:16, escala, lleva a 30 fps, vaivén si no llega, y lo corta a `n`
    fotogramas. (Los trozos en modo `movimiento` no pasan por aquí: los prepara `_trozos_movimiento`.)"""
    inf = info(s["ruta"])
    if s.get("marco"):
        return _cadena_marco(j, s, n, inf)
    vel = s["velocidad"]
    # `panel` [x, y, ancho, alto] (estudio, 17-nov-2026): el clip va recortado a la proporción del panel, a su tamaño y
    # en su sitio (el resto, negro: lo tapa la página). Sin `panel`, como siempre
    pn = [int(v) for v in s["panel"]] if s.get("panel") else None
    cw, ch, x, y = _encuadre(inf["ancho"], inf["alto"], s["zoom"], s["foco"], s["foco_y"], pn[2] / pn[3] if pn else None)
    f = (f"[{j}:v]setpts=(PTS-STARTPTS)/{vel:.5f},crop={cw}:{ch}:{x}:{y},"
         f"scale={pn[2] if pn else W}:{pn[3] if pn else H}:flags=lanczos,setsar=1,format=yuv420p")
    modo = _modo(s)
    f += {"mezcla": f",framerate=fps={FPS}", "movimiento": f",{_MCI}"}.get(modo, f",fps={FPS}")
    if s["vaiven"]:
        # ida (m fotogramas) y vuelta sin el primero ni el último (si no, se repiten en cada giro y se nota el tope)
        m = max(3, int((inf["dur"] - s["desde"] - 0.1) / vel * FPS) - 2)      # fotogramas de ida (por lo bajo)
        f += (f",trim=end_frame={m},split[a{j}][b{j}];[b{j}]reverse,trim=start_frame=1:end_frame={m - 1}[r{j}];"
              f"[a{j}][r{j}]concat=n=2:v=1:a=0,loop=loop={math.ceil(n / (2 * m - 2))}:size={2 * m - 2}:start=0")
    if pn:
        f += f",pad={W}:{H}:{pn[0]}:{pn[1]}:color=black"
    # tiempos por número de fotograma: el vaivén y el bucle dejan huecos y saltos en los tiempos, y al escribir FFmpeg los
    # rellenaba repitiendo un fotograma (27-oct-2026, medido)
    return f + f",trim=end_frame={n},setpts=N/{FPS}/TB[s{j}]"


def _cadena_marco(j: int, s: dict[str, Any], n: int, inf: dict[str, Any]) -> str:
    """Clip comentado (engine/production/clip_comentado.py, 16-nov-2026): el trozo va ENMARCADO, no a sangre. Se corta a
    `largo` s (va con su audio: velocidad 1, sin inventar fotogramas), se recorta con la proporción de la pantalla
    (`marco` = [x, y, ancho, alto]) alrededor del foco, se escala a ella y se coloca en su sitio del lienzo; los
    `congela` s del final repiten el último fotograma y se van quedando sin color y algo más oscuros (la pausa)."""
    from engine.production.clip_comentado import recorte
    mx, my, mw, mh = (int(v) for v in s["marco"])
    cw, ch, x, y = recorte(inf["ancho"], inf["alto"], {"ancho": mw, "alto": mh}, s["foco"], s["foco_y"])
    largo, congela = float(s["largo"]), float(s.get("congela") or 0)
    f = (f"[{j}:v]setpts=PTS-STARTPTS,trim=duration={largo:.4f},setpts=PTS-STARTPTS,crop={cw}:{ch}:{x}:{y},"
         f"scale={mw}:{mh}:flags=lanczos,setsar=1,fps={FPS},format=yuv420p")
    if congela > 0:
        f += (f",tpad=stop_mode=clone:stop_duration={congela + 0.5:.3f},"
              f"eq=saturation='if(gte(t,{largo:.4f}),max(0.12,1-(t-{largo:.4f})*3),1)':"
              f"brightness='if(gte(t,{largo:.4f}),max(-0.08,-(t-{largo:.4f})*0.3),0)':eval=frame")
    return f + f",pad={W}:{H}:{mx}:{my}:color=black,trim=end_frame={n},setpts=N/{FPS}/TB[s{j}]"


TROZO_MCI, MARGEN_MCI = 15, 6    # fotogramas por encargo de interpolación y de margen delante (se tiran)


def _trozos_movimiento(s: dict[str, Any], n: int, carpeta: Path, etiqueta: str) -> list[tuple[list[str], Path]]:
    """Encargos de FFmpeg para un trozo en modo `movimiento`, partido en tramos de TROZO_MCI fotogramas que se hacen a la
    vez (minterpolate va a ~1 fotograma por segundo y no usa más de un núcleo). Para que los tramos empalmen sin saltos,
    todos van sobre la MISMA rejilla de tiempo: tiempos originales del clip (-copyts) menos el `desde`, a la velocidad
    pedida, y cada tramo se queda con sus fotogramas por tiempo (los MARGEN_MCI de delante solo sirven para arrancar)."""
    inf = info(s["ruta"])
    vel = s["velocidad"]
    cw, ch, x, y = _encuadre(inf["ancho"], inf["alto"], s["zoom"], s["foco"], s["foco_y"])
    # instante del clip que es el fotograma 0 del trozo, en los tiempos que deja -copyts (con el start_time del archivo);
    # -ss, en cambio, ya cuenta desde el principio del archivo (FFmpeg le suma el start_time solo)
    cero = inf["inicio"] + s["desde"]
    out = []
    for a in range(0, n, TROZO_MCI):
        b = min(n, a + TROZO_MCI)
        pre = min(a, MARGEN_MCI)
        t_ini = s["desde"] + (a - pre) / FPS * vel
        leer = (b - a + pre + 3) / FPS * vel + 0.4
        vf = (f"setpts=(PTS-{cero:.6f}/TB)/{vel:.5f},crop={cw}:{ch}:{x}:{y},scale={W}:{H}:flags=lanczos,setsar=1,"
              # corte a ¼ de fotograma de la rejilla (a ½ el redondeo a microsegundos lo dejaba en el fotograma de antes)
              f"format=yuv420p,{_MCI},trim=start={(a - 0.25) / FPS:.6f}:end={(b - 0.25) / FPS:.6f},setpts=PTS-STARTPTS")
        dest = carpeta / f"{etiqueta}_{a:05d}.mkv"
        out.append(([ffmpeg_bin(), "-y", "-v", "error", "-copyts", "-ss", f"{t_ini:.6f}", "-t", f"{leer:.4f}", "-an",
                     "-i", s["ruta"], "-vf", vf, "-frames:v", str(b - a), "-c:v", "ffv1", "-threads", "2", str(dest)],
                    dest))
    return out


def componer(fv: dict[str, Any], fotos: Path, k: int, nf: int, log: Any = None) -> None:
    """Fondo de vídeo de la escena `k` + su capa (PNG con alfa `e{k}_{i}.png`, ya capturada) → `e{k}_{i}.jpg` (los
    que espera el montaje de escenas.render). Borra los PNG."""
    import os
    import shutil
    import time
    from concurrent.futures import ThreadPoolExecutor
    t_ini = time.time()
    segs = fv["segmentos"]
    cortes = [min(nf, int(round(s["t0"] * FPS))) for s in segs] + [nf]
    trozos = [(s, a, b) for s, a, b in zip(segs, cortes, cortes[1:]) if b > a]
    # 1) los trozos a cámara lenta con interpolación por movimiento, antes y en paralelo (archivos sin pérdida)
    carpeta = fotos / f"_fondo_{k:02d}"
    previos: dict[int, list[Path]] = {}
    encargos = []
    for idx, (s, a, b) in enumerate(trozos):
        if _modo(s) == "movimiento" and not s["vaiven"]:
            carpeta.mkdir(parents=True, exist_ok=True)
            lote = _trozos_movimiento(s, b - a, carpeta, f"t{idx:02d}")
            previos[idx] = [d for _, d in lote]
            encargos += lote
    if encargos:
        # cada uno decodifica el clip (4K) e interpola a 1080x1920: ~0,3-0,5 GB; con 8 a la vez no aprieta la RAM
        hilos = max(1, min(len(encargos), (os.cpu_count() or 4) // 2, 8,
                           int(os.environ.get("CE_HILOS_RENDER", "12"))))

        def _uno(enc: tuple[list[str], Path]) -> str:
            r = subprocess.run(enc[0], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=3600,
                               stdin=subprocess.DEVNULL)
            return "" if r.returncode == 0 and enc[1].exists() else (r.stderr or "sin salida")[-600:]
        with ThreadPoolExecutor(hilos) as ex:
            errores = [e for e in ex.map(_uno, encargos) if e]
        if errores:
            raise RuntimeError(f"FFmpeg: cámara lenta de la escena {k + 1} falló:\n{errores[0]}")
    # 2) el fondo entero (trozos directos + los ya interpolados) y la capa encima → JPEG
    cmd = [ffmpeg_bin(), "-y", "-v", "error"]
    partes, n = [], 0
    for idx, (s, a, b) in enumerate(trozos):
        if idx in previos:
            for p in previos[idx]:
                cmd += ["-i", str(p)]
                partes.append(f"[{n}:v]format=yuv420p,setpts=N/{FPS}/TB[s{n}]")
                n += 1
            continue
        largo = (b - a) / FPS * s["velocidad"]
        cmd += ["-ss", f"{s['desde']:.3f}", "-t", f"{largo + 1.0:.3f}", "-an", "-i", s["ruta"]]
        partes.append(_cadena(n, s, b - a))
        n += 1
    usados = range(n)
    # -reinit_filter 0: Chromium guarda en rgb24 los fotogramas sin transparencia (un telón que tapa todo) y el cambio
    # de formato a mitad reinicia el filtro y deja colgado el concat (b61, 30-nov-2026)
    cmd += ["-reinit_filter", "0", "-framerate", str(FPS), "-start_number", "0", "-i", str(fotos / f"e{k:02d}_%05d.png")]
    partes.append("".join(f"[s{j}]" for j in usados) + f"concat=n={n}:v=1:a=0,setpts=N/{FPS}/TB,format=gbrp[fondo]")
    # la capa encima en RGB (sin submuestreo del color en los bordes del texto) y a JPEG como los de Chromium; un
    # fotograma escrito por cada uno del fondo (fps_mode passthrough: ni duplica ni tira)
    partes.append(f"[fondo][{n}:v]overlay=0:0:format=gbrp:eof_action=repeat,format=yuvj420p[v]")
    cmd += ["-filter_complex", ";".join(partes), "-map", "[v]", "-frames:v", str(nf), "-fps_mode", "passthrough",
            "-c:v", "mjpeg", "-q:v", "2", "-start_number", "0", str(fotos / f"e{k:02d}_%05d.jpg")]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=3600,
                       stdin=subprocess.DEVNULL)
    if r.returncode != 0:
        raise RuntimeError(f"FFmpeg: fondo de vídeo de la escena {k + 1} falló:\n{(r.stderr or '')[-1200:]}")
    faltan = [i for i in range(nf) if not (fotos / f"e{k:02d}_{i:05d}.jpg").exists()]
    if faltan:   # no debería: el clip se alarga o va y vuelve; por si acaso, el último que haya en vez de un hueco
        ultimo = max((i for i in range(nf) if (fotos / f"e{k:02d}_{i:05d}.jpg").exists()), default=None)
        if ultimo is None:
            raise RuntimeError(f"fondo de vídeo de la escena {k + 1}: FFmpeg no sacó ningún fotograma")
        print(f"AVISO fondo de vídeo: escena {k + 1}, faltan {len(faltan)} fotogramas al final; repito el último")
        for i in faltan:
            (fotos / f"e{k:02d}_{i:05d}.jpg").write_bytes((fotos / f"e{k:02d}_{ultimo:05d}.jpg").read_bytes())
    for i in range(nf):
        (fotos / f"e{k:02d}_{i:05d}.png").unlink(missing_ok=True)
    shutil.rmtree(carpeta, ignore_errors=True)
    if log:
        log.info("fondo_video_ok", extra={"escena": k, "fotogramas": nf, "trozos": len(trozos),
                                          "interpolados": len(encargos), "segundos": round(time.time() - t_ini, 1)})


# ---------- créditos en el texto del post ----------

LICENCIAS_LIBRES = {"pexels": "Pexels", "pixabay": "Pixabay"}   # uso comercial sin atribución obligatoria (se da igual)


def creditos(rutas: list[Path | str]) -> str:
    """Línea de créditos de los clips usados, con lo que apuntó `scripts/clips.py` en `_clips.json` (junto a cada
    clip): «🎥 Vídeos: Autor (Pexels) · Autor, CC BY-SA 4.0 (Wikimedia Commons)». Vacía si no hay ficha de ninguno.
    Los clips hechos de una foto (`fotos/_kb/`) dan otra línea con el autor de `fotos/_fotos.json`: «📷 Fotos: Autor
    (Google Maps)»."""
    vistos, partes, fotos = set(), [], []
    for r in rutas:
        p = Path(r)
        if p.name in vistos:
            continue
        vistos.add(p.name)
        if p.parent.name == "_kb":
            try:
                foto = json.loads((p.parent / "_kb.json").read_text(encoding="utf-8")).get(p.name)
            except (OSError, json.JSONDecodeError):
                foto = None
            ficha = _registro_foto(p.parent.parent / foto) if foto else {}
            txt = f"{ficha['autor']} ({ficha.get('fuente') or 'Google Maps'})" if ficha.get("autor") else ""
            if txt and txt not in fotos:
                fotos.append(txt)
            continue
        reg = p.parent / "_clips.json"
        try:
            ficha = (json.loads(reg.read_text(encoding="utf-8")) if reg.exists() else {}).get(p.name)
        except (OSError, json.JSONDecodeError):
            ficha = None
        if not ficha or not ficha.get("autor"):
            continue
        fuente = ficha.get("fuente", "")
        # sin emojis ni el eslogan tras «|» («Mike Art 🎥 Visual Creator | Photography…» → «Mike Art Visual Creator»)
        autor = re.sub(r"\s+", " ", "".join(ch for ch in ficha["autor"].split("|")[0]
                                            if ord(ch) < 0x2000 or ch.isalpha())).strip(" ·-") or ficha["autor"]
        if fuente in LICENCIAS_LIBRES:
            txt = f"{autor} ({LICENCIAS_LIBRES[fuente]})"
        else:
            txt = f"{autor}, {ficha.get('licencia', '')} (Wikimedia Commons)".replace(", ,", ",")
        if txt not in partes:
            partes.append(txt)
    return "\n".join(([f"🎥 Vídeos: {' · '.join(partes)}"] if partes else [])
                     + ([f"📷 Fotos: {' · '.join(fotos)}"] if fotos else []))
