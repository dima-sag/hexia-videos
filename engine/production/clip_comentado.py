"""CLIP COMENTADO (16-nov-2026, el autor: cuentas que cogen un clip entero y ponen su cara encima; nosotros, con la mascota,
ilustraciones y el comentario mandando). Un vídeo AJENO (una declaración, una entrevista) suena a trozos con su audio
dentro de una pieza `explica`; la mascota reacciona mientras suena; el clip se congela, la mascota lo comenta con
escenas normales y luego sigue. Guía: engine/production/formats/COMENTADO_SKILL.md.

En la pieza (formato explica):
    fuente_clip: {video: <ruta relativa al pieza.yaml>, transcripcion: <json de Whisper con tiempos por palabra>,
                  url, autor, cuenta: "@x", programa, fecha: "11-nov-2026", base: cita|permiso|libre}
    comentado: {rotulo: "Lo que promete Feijóo", subtitulos: ninguno|propios, musica_clip: 0.0,
                marco: {x, y, ancho, alto}, foco: 0.5, foco_y: 0.42}        # todo opcional
    escenas:
      - clip: {desde: 11.8, hasta: 19.2,                   # segundos del vídeo ajeno
               congela: 0.8,                               # pausa al final (fotograma congelado); 0 sin pausa
               reacciones: [{en: 13.2, gesto: mira}, {en: "garantizo", gesto: senalaArriba}],
               rotulo, subtitulos, foco, foco_y}            # lo de `comentado`, por fragmento
        codi: {pos: izda, expr: mira}                      # gesto de partida de la mascota (como en cualquier escena)
      - voz: "…"                                           # comentario: escena normal de explica
        svg_archivo: …
        clip_quieto: true | {x, y, ancho, giro}            # el fotograma congelado, pequeño, en una esquina
      - clip: {desde: 43.0, hasta: 48.4}                   # sigue: el ▶ y su sonido salen solos

Cómo va: la escena del clip es una página como las demás, pero con el fondo de la marca agujereado donde va la pantalla
(máscara CSS) y capturada con alfa; fondo_video pone el trozo del clip recortado a la pantalla (`marco`) debajo, lo
congela y lo desatura al final. El audio del trozo se nivela a la voz de la mascota (misma sonoridad integrada) y la
música se calla mientras suena (`musica_clip`, 0-1). Las reacciones van al presentador con la boca cerrada (el que
habla es el otro).
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from html import escape
from pathlib import Path
from typing import Any

from engine.production.assembler import ffmpeg_bin

# pantalla por defecto (1080x1920): ancho 3/4 del lienzo, del borde de las pestañas (y≈200) + rótulo y crédito hasta
# justo encima de lo que tapa la descripción (y≈1450). Recorte 0,70: en un vertical 9:16 coge la cara y los subtítulos
# incrustados (hacia el 70 % de la altura) sin dejar media pantalla de chaqueta
MARCO = {"x": 170, "y": 430, "ancho": 740, "alto": 1000}
RADIO = 34
CONGELA = 0.8          # s de pausa por defecto si después viene un comentario
MAX_SEGUIDO = 12.0     # s de clip seguidos: más, aviso
MAX_PROPORCION = 1 / 3  # lo ajeno, accesorio: la suma de fragmentos no pasa de un tercio del vídeo
CAMPOS_CREDITO = ("cuenta", "autor")   # al menos uno de los dos para el crédito en pantalla


def es_clip(e: dict) -> bool:
    return isinstance(e, dict) and isinstance(e.get("clip"), dict)


def _cfg(spec: dict, clip: dict) -> dict:
    """Lo de `comentado:` con lo del fragmento por encima."""
    return {**(spec.get("comentado") or {}), **clip}


def _ruta(base: Path, p: str | None) -> Path | None:
    if not p:
        return None
    q = Path(p)
    return q if q.is_absolute() else (base / q).resolve()


def fuente(spec: dict, base: Path) -> dict:
    """`fuente_clip` validado: el vídeo existe y hay con qué escribir el crédito. Error claro si no (bloquea el render)."""
    f = spec.get("fuente_clip")
    if not isinstance(f, dict):
        raise ValueError("clip comentado: falta `fuente_clip: {video, url, autor, cuenta, programa, fecha, base}` en la "
                         "pieza; sin la fuente no se pone en pantalla el crédito y no se renderiza")
    if not any(f.get(k) for k in CAMPOS_CREDITO):
        raise ValueError("clip comentado: `fuente_clip` sin `cuenta` ni `autor`: el crédito en pantalla no puede ir vacío")
    video = _ruta(base, f.get("video"))
    if not video or not video.exists():
        raise FileNotFoundError(f"clip comentado: no está el vídeo del clip ({f.get('video')!r} → {video}); se baja a "
                                "local (brands/_shared/referencias/<id>/video.mp4) y NO va a git")
    return {**f, "_video": video, "_transcripcion": _ruta(base, f.get("transcripcion"))
            or video.with_name("transcripcion.json")}


def credito(f: dict) -> str:
    """«Vídeo: @cuenta · programa · fecha» (lo que haya)."""
    partes = [f.get("cuenta") or f.get("autor"), f.get("programa"), f.get("fecha")]
    return "Vídeo: " + " · ".join(str(p) for p in partes if p)


def credito_post(f: dict) -> str:
    """Línea del texto del post: «🎥 Vídeo original: autor (@cuenta, programa, fecha) · url»."""
    datos = ", ".join(str(x) for x in (f.get("cuenta"), f.get("programa"), f.get("fecha")) if x)
    quien = f.get("autor") or f.get("cuenta") or ""
    txt = f"🎥 Vídeo original: {quien}" + (f" ({datos})" if datos and datos != quien else "")
    return txt + (f" · {f['url']}" if f.get("url") else "")


def palabras(f: dict, desde: float, hasta: float) -> list[dict]:
    """Palabras del fragmento (Whisper, tiempos por palabra) en segundos de la escena (0 = `desde`)."""
    p = f["_transcripcion"]
    if not p or not Path(p).exists():
        return []
    datos = json.loads(Path(p).read_text(encoding="utf-8"))
    if isinstance(datos, dict):
        datos = datos.get("palabras") or datos.get("words") or []
    out = []
    for w in datos:
        s, e = float(w["start"]), float(w.get("end", w["start"]))
        if s >= desde - 0.05 and s < hasta - 0.05:
            out.append({"text": str(w.get("text") or w.get("word") or "").strip(), "start": round(max(0.0, s - desde), 3),
                        "end": round(min(hasta, e) - desde, 3)})
    return [w for w in out if w["text"]]


def _tiempo(en: Any, pal: list[dict], desde: float, dur: float, que: str) -> float:
    """`en` de una reacción → segundos de la escena: número = segundo del VÍDEO AJENO (el de la transcripción);
    texto = palabra que dice («garantizo», «pensiones#2»)."""
    if isinstance(en, (int, float)):
        t = float(en) - desde
    else:
        from engine.production.formats.explica import _tiempo as por_palabra
        try:
            t = por_palabra(str(en), pal, 0.0)
        except ValueError as e:
            raise ValueError(f"clip comentado, {que}: la palabra «{en}» no se dice entre {desde} y … s") from e
    if not -0.01 <= t <= dur + 0.01:
        raise ValueError(f"clip comentado, {que}: en={en} cae fuera del fragmento (0-{dur:.2f} s de la escena)")
    return round(min(max(t, 0.0), dur), 3)


# ---------- audio ----------

def lufs(audio: Path) -> float | None:
    """Sonoridad integrada (LUFS) de un audio."""
    r = subprocess.run([ffmpeg_bin(), "-hide_banner", "-nostats", "-i", str(audio), "-af",
                        "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120,
                       stdin=subprocess.DEVNULL)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr or "")
    try:
        v = float(json.loads(m.group(0))["input_i"]) if m else None
    except (ValueError, KeyError):
        return None
    return v if v is not None and v > -70 else None


def nivel_voz(clips: list[Path]) -> float:
    """Sonoridad media de las frases de la mascota (en energía), a la que se lleva el clip. -16 si no hay voz."""
    import math
    vals = [v for v in (lufs(c) for c in clips) if v is not None]
    if not vals:
        return -16.0
    return round(10 * math.log10(sum(10 ** (v / 10) for v in vals) / len(vals)), 2)


def audio_trozo(video: Path, desde: float, hasta: float, objetivo: float, dest_dir: Path) -> tuple[Path, float]:
    """El audio del fragmento, con fundidos de 30 ms y la misma sonoridad que la voz (`objetivo` LUFS): wav en
    `dest_dir`. Devuelve (archivo, ganancia aplicada en dB)."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    st = video.stat()
    clave = hashlib.sha1(f"{video}|{st.st_mtime_ns}|{desde}|{hasta}|{objetivo}".encode()).hexdigest()[:12]
    dest = dest_dir / f"clip_{clave}.wav"
    meta = dest.with_suffix(".json")
    if dest.exists() and meta.exists():
        return dest, float(json.loads(meta.read_text(encoding="utf-8"))["ganancia"])
    crudo = dest_dir / f"clip_{clave}_crudo.wav"
    dur = hasta - desde
    r = subprocess.run([ffmpeg_bin(), "-y", "-v", "error", "-ss", f"{desde:.3f}", "-t", f"{dur:.3f}", "-i", str(video),
                        "-vn", "-ac", "2", "-ar", "44100", "-af",
                        f"afade=t=in:d=0.03,afade=t=out:st={max(0.0, dur - 0.04):.3f}:d=0.04", str(crudo)],
                       capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL)
    if r.returncode != 0 or not crudo.exists():
        raise RuntimeError(f"clip comentado: no saco el audio de {video.name} ({desde}-{hasta}): {(r.stderr or '')[-300:]}")
    medido = lufs(crudo)
    gan = 0.0 if medido is None else max(-20.0, min(20.0, objetivo - medido))
    r = subprocess.run([ffmpeg_bin(), "-y", "-v", "error", "-i", str(crudo), "-af",
                        f"volume={gan:.2f}dB,alimiter=limit=0.89:level=false", str(dest)],
                       capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL)
    crudo.unlink(missing_ok=True)
    if r.returncode != 0:
        raise RuntimeError(f"clip comentado: no pude nivelar el audio: {(r.stderr or '')[-300:]}")
    meta.write_text(json.dumps({"ganancia": round(gan, 2), "medido": medido, "objetivo": objetivo}), encoding="utf-8")
    return dest, gan


def musica_baja(tramos: list[tuple[float, float]], k: float, rampa: float = 0.25) -> str | None:
    """Expresión de `volume` (FFmpeg, eval=frame) que lleva la música a `k` (0-1) en los tramos del clip, con rampas
    de `rampa` s. None si no hay tramos."""
    if not tramos or k >= 1:
        return None
    suma = "+".join(f"clip((t-{a - rampa:.3f})/{rampa},0,1)*clip(({b + rampa:.3f}-t)/{rampa},0,1)" for a, b in tramos)
    return f"1-{1 - max(0.0, k):.3f}*min(1,{suma})"


# ---------- imagen ----------

def marco(cfg: dict) -> dict:
    m = {**MARCO, **(cfg.get("marco") or {})}
    return {k: int(m[k]) for k in ("x", "y", "ancho", "alto")}


def _mascara(m: dict, W: int = 1080, H: int = 1920) -> str:
    """Máscara CSS (SVG en data URI) que deja ver todo menos la pantalla, con las esquinas redondas."""
    x, y, w, h, r = m["x"], m["y"], m["ancho"], m["alto"], RADIO
    agujero = (f"M{x + r} {y}H{x + w - r}A{r} {r} 0 0 1 {x + w} {y + r}V{y + h - r}A{r} {r} 0 0 1 {x + w - r} {y + h}"
               f"H{x + r}A{r} {r} 0 0 1 {x} {y + h - r}V{y + r}A{r} {r} 0 0 1 {x + r} {y}Z")
    svg = (f"<svg xmlns='http://www.w3.org/2000/svg' width='{W}' height='{H}'><path fill-rule='evenodd' fill='black' "
           f"d='M0 0H{W}V{H}H0Z {agujero}'/></svg>")
    return "url(\"data:image/svg+xml;utf8," + svg.replace("#", "%23").replace('"', "'") + "\")"


def recorte(ancho: int, alto: int, m: dict, foco: float, foco_y: float) -> tuple[int, int, int, int]:
    """Recorte (w, h, x, y) del clip con la proporción de la pantalla, alrededor del foco."""
    prop = m["ancho"] / m["alto"]
    cw, ch = (alto * prop, alto) if ancho / alto > prop else (ancho, ancho / prop)
    cw, ch = int(cw) // 2 * 2, int(ch) // 2 * 2
    cx = min(max(foco * ancho, cw / 2), ancho - cw / 2)
    cy = min(max(foco_y * alto, ch / 2), alto - ch / 2)
    return cw, ch, int(round(cx - cw / 2)), int(round(cy - ch / 2))


def fotograma(video: Path, t: float, m: dict, foco: float, foco_y: float, dest: Path) -> Path:
    """Un fotograma del clip recortado y escalado a la pantalla (para el «congelado» pequeño y la vista previa)."""
    from engine.production import fondo_video
    if dest.exists():
        return dest
    inf = fondo_video.info(video)
    cw, ch, x, y = recorte(inf["ancho"], inf["alto"], m, foco, foco_y)
    dest.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([ffmpeg_bin(), "-y", "-v", "error", "-ss", f"{max(0.0, t):.3f}", "-i", str(video), "-frames:v", "1",
                    "-vf", f"crop={cw}:{ch}:{x}:{y},scale={m['ancho']}:{m['alto']}:flags=lanczos", "-q:v", "2", str(dest)],
                   capture_output=True, timeout=60, stdin=subprocess.DEVNULL)
    if not dest.exists():
        raise RuntimeError(f"clip comentado: no saco el fotograma {t:.2f} s de {video.name}")
    return dest


def _pausa_svg(cx: float, cy: float) -> str:
    return (f'<g id="cc_pausa"><g transform="translate({cx:.0f} {cy:.0f})">'
            '<circle r="96" fill="rgba(29,22,14,.62)" stroke="#fff" stroke-width="8"/>'
            '<rect x="-38" y="-46" width="26" height="92" rx="8" fill="#fff"/>'
            '<rect x="12" y="-46" width="26" height="92" rx="8" fill="#fff"/></g></g>')


def _play_svg(cx: float, cy: float) -> str:
    return (f'<g id="cc_play"><g transform="translate({cx:.0f} {cy:.0f})">'
            '<circle r="96" fill="rgba(29,22,14,.62)" stroke="#fff" stroke-width="8"/>'
            '<path d="M-28 -50 L52 0 L-28 50 Z" fill="#fff" stroke="#fff" stroke-width="10" stroke-linejoin="round"/></g></g>')


def _texto_ancho(txt: str, tam: float, maximo: float, peso: int = 800) -> float:
    try:
        from engine.production.bloques import ajusta
        return ajusta(txt, tam, maximo, peso=peso, esp=0, minimo=26)
    except Exception:  # noqa: BLE001
        return tam


def overlay(cfg: dict, f: dict, m: dict, dur_clip: float, congela: float, reanuda: bool, estilo: dict) -> tuple[str, list[dict]]:
    """SVG de la escena del clip (rótulo, crédito, marco de la pantalla, pausa y ▶) y sus animaciones."""
    from engine.production.bloques import ancho as ancho_txt
    x, y, w, h = m["x"], m["y"], m["ancho"], m["alto"]
    tinta = (estilo.get("vars") or {}).get("carcasa", "#1d160e")
    acento = estilo.get("acento", "#d9480f")
    partes = ['<defs><filter id="cc_sombra" x="-10%" y="-10%" width="120%" height="120%">'
              '<feDropShadow dx="0" dy="12" stdDeviation="14" flood-color="#000" flood-opacity=".28"/></filter></defs>']
    # el marco de la pantalla (un aro grueso con sombra: dentro se ve el clip)
    partes.append(f'<rect x="{x - 9}" y="{y - 9}" width="{w + 18}" height="{h + 18}" rx="{RADIO + 9}" fill="none" '
                  f'stroke="{tinta}" stroke-width="18" filter="url(#cc_sombra)"/>')
    # rótulo nuestro arriba (el tema), en la banda de los subtítulos: el clip no lleva voz nuestra
    # crédito: pestaña pegada al borde de arriba de la pantalla, siempre a la vista mientras suena. Si en una línea
    # no cabe a 30 px o más (f47: «@anunezfeijoo · El Hormiguero (Antena 3) · 11-nov-2026» se salía de la pestaña),
    # va en dos: la cuenta arriba y el programa y la fecha debajo
    cred = credito(f)
    lineas = [cred]
    tam_c = _texto_ancho(cred, 34, w - 90, 700)
    if ancho_txt(cred, 30, 700, 0) * 1.03 > w - 90:
        partes_c = cred.split(" · ", 1)
        lineas = partes_c if len(partes_c) == 2 else [cred]
        tam_c = _texto_ancho(lineas, 32, w - 90, 700)
    ancho_c = min(w, max(ancho_txt(ln, tam_c, 700, 0) for ln in lineas) * 1.03 + 84)
    alto_c = 60 if len(lineas) == 1 else 50 + round(tam_c * 1.2)
    yc, xc = y - 8 - alto_c, x + w / 2 - ancho_c / 2
    textos = "".join(f'<text x="{xc + 54:.0f}" y="{yc + 42 + k * round(tam_c * 1.2)}" font-size="{tam_c:.0f}" '
                     f'fill="#fff" style="font-weight:700">{escape(ln)}</text>' for k, ln in enumerate(lineas))
    partes.append(f'<g id="cc_credito"><rect x="{xc:.0f}" y="{yc}" width="{ancho_c:.0f}" height="{alto_c}" '
                  f'rx="{min(30, alto_c / 2):.0f}" fill="{tinta}"/><circle cx="{xc + 32:.0f}" cy="{yc + 30}" r="9" '
                  f'fill="{acento}"/>{textos}</g>')
    # rótulo nuestro arriba (el tema), por encima del crédito; el clip no lleva voz nuestra
    rot = str(cfg.get("rotulo") or "").strip()
    if rot:
        tam = _texto_ancho(rot, 68, 940)
        partes.append(f'<text x="540" y="{yc - 36}" text-anchor="middle" font-size="{tam:.0f}" fill="var(--fuerte)" '
                      f'style="font-family:Bricolage;font-weight:800;letter-spacing:-1px">{escape(rot)}</text>')
    anims: list[dict] = []
    # pausa y ▶ abajo a la derecha de la pantalla: en un plano que se acerca, en el centro tapaban la boca (demo,
    # 16-nov-2026); ni la cara ni los subtítulos incrustados (~0,85 del alto) ni la mascota (izquierda).
    # `icono: [fx, fy]` (fracciones de la pantalla) lo mueve
    fx, fy = cfg.get("icono") or (0.80, 0.70)
    cx, cy = x + w * float(fx), y + h * float(fy)
    if congela > 0:   # velo sobre la pantalla + icono de pausa (el sonido lo pone el formato)
        partes.append(f'<rect id="cc_velo" x="{x}" y="{y}" width="{w}" height="{h}" rx="{RADIO}" fill="rgba(29,22,14,.30)"/>')
        partes.append(_pausa_svg(cx, cy))
        anims += [{"id": "cc_velo", "efecto": "aparece", "en": round(dur_clip, 3), "dur": 0.25, "sonido": False},
                  {"id": "cc_pausa", "efecto": "pop", "en": round(dur_clip + 0.02, 3), "dur": 0.4, "sonido": False}]
    if reanuda:
        partes.append(_play_svg(cx, cy))
        anims += [{"id": "cc_play", "efecto": "pop", "en": 0.0, "dur": 0.3, "sonido": False},
                  {"id": "cc_play", "efecto": "sale", "en": 0.55, "dur": 0.3, "sonido": False}]
    return "".join(partes), anims


def capas_html(estilo: dict, t: dict, m: dict, sub_y: float | None) -> tuple[str, str]:
    """(html, css) para `explica.html_escena(fondo=…)`: el fondo de la marca con la pantalla agujereada y la página
    transparente (la captura va con alfa y FFmpeg pone el clip debajo)."""
    from engine.production import fondos
    mascara = _mascara(m)
    css = ("html,body{background:transparent!important}body>#fondo{display:none}"
           f".cc-fondo{{position:absolute;inset:0;background:{estilo['fondo']};-webkit-mask-image:{mascara};"
           "-webkit-mask-size:1080px 1920px;-webkit-mask-repeat:no-repeat;-webkit-mask-mode:alpha}")
    if sub_y is not None:   # subtítulos propios dentro de la pantalla, abajo, blancos con borde (sobre vídeo se leen)
        # a la izquierda empiezan donde acaba la mascota (presentador a la izquierda, x ≤ ~350)
        css += (f"#subs{{top:{sub_y:.0f}px!important;left:{max(m['x'] + 30, 360)}px!important;right:{1080 - m['x'] - m['ancho'] + 30}px!important;"
                "font-size:58px!important;color:#fff!important;-webkit-text-stroke:10px rgba(20,14,8,.92)!important;"
                "paint-order:stroke fill;font-weight:700!important;text-shadow:0 4px 16px rgba(0,0,0,.45)!important}"
                "#subs b{color:#ffd166!important;font-weight:800}")
    return f'<div class="cc-fondo">{fondos.capa(t)}</div>', css


def plan_video(f: dict, m: dict, desde: float, hasta: float, congela: float, foco: float, foco_y: float) -> dict:
    """El plan de `fondo_video` para la escena: un trozo enmarcado, a velocidad 1 (va con su audio), sin inventar
    fotogramas, congelado y desaturado `congela` s al final."""
    return {"segmentos": [{"ruta": str(f["_video"]), "t0": 0.0, "t1": round(hasta - desde + congela, 4), "desde": desde,
                           "velocidad": 1.0, "zoom": 1.0, "foco": foco, "foco_y": foco_y, "vaiven": False,
                           "interpolar": "no", "marco": [m["x"], m["y"], m["ancho"], m["alto"]],
                           "largo": round(hasta - desde, 4), "congela": round(congela, 4)}], "avisos": []}


def miniatura(foto: Path, cfg: Any, f: dict) -> str:
    """El fotograma congelado, pequeño y en gris, con la pausa y la cuenta (para `clip_quieto` en una escena de
    comentario). Por defecto arriba a la derecha, sin pasar de x=950."""
    c = cfg if isinstance(cfg, dict) else {}
    w = float(c.get("ancho", 270))
    from PIL import Image
    with Image.open(foto) as im:
        h = w * im.height / im.width
    x, y, giro = float(c.get("x", 930 - w)), float(c.get("y", 380)), float(c.get("giro", 4))
    cuenta = f.get("cuenta") or f.get("autor") or ""
    return (f'<g id="cc_quieto" transform="rotate({giro} {x + w / 2:.0f} {y + h / 2:.0f})">'
            f'<rect x="{x - 10:.0f}" y="{y - 10:.0f}" width="{w + 20:.0f}" height="{h + 58:.0f}" rx="18" fill="#fff" '
            f'stroke="var(--carcasa,#1d160e)" stroke-width="5"/>'
            f'<image href="{foto.as_uri()}" x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" height="{h:.0f}" '
            'preserveAspectRatio="xMidYMid slice" style="filter:grayscale(1) brightness(.85)"/>'
            f'<g transform="translate({x + w / 2:.0f} {y + h * 0.72:.0f}) scale(.45)"><circle r="96" fill="rgba(29,22,14,.62)" '
            'stroke="#fff" stroke-width="8"/><rect x="-38" y="-46" width="26" height="92" rx="8" fill="#fff"/>'
            '<rect x="12" y="-46" width="26" height="92" rx="8" fill="#fff"/></g>'
            f'<text x="{x + w / 2:.0f}" y="{y + h + 36:.0f}" text-anchor="middle" font-size="26" fill="var(--tinta-papel,#1d160e)" '
            f'style="font-weight:700">{escape(str(cuenta))}</text></g>')


def con_quieto(svg: str, foto: Path, cfg: Any, f: dict) -> str:
    """El SVG de la escena con la miniatura del congelado. Con `clip_quieto: {fija: true}` (f47, 16-nov-2026) va en la
    capa que no mueve la cámara (`capa_fija`, bloques_propios/capturas.py): en un mundo que la cámara recorre, la
    miniatura se quedaba atrás. Si la escena ya trae su `capa_fija`, se mete dentro (dos capas con el mismo id no van)."""
    mini = miniatura(foto, cfg, f)
    if not (isinstance(cfg, dict) and cfg.get("fija")):
        return svg + mini
    marca = '<g id="capa_fija" display="none">'
    if marca in svg:
        return svg.replace(marca, marca + mini, 1)
    from engine.production.bloques_propios.capturas import capa_fija
    return svg + capa_fija(mini)


# ---------- avisos de revisión ----------

def avisos(spec: dict, base: Path, total: float | None = None) -> list[str]:
    """Reglas del clip comentado (COMENTADO_SKILL.md): proporción, fragmentos largos, fuente y crédito, archivo."""
    escs = [e for e in spec.get("escenas") or [] if es_clip(e)]
    if not escs:
        return []
    out: list[str] = []
    f = spec.get("fuente_clip")
    if not isinstance(f, dict):
        out.append("BLOQUEA clip comentado: falta `fuente_clip` (url, autor, cuenta, programa, fecha, base): sin él no "
                   "hay crédito en pantalla")
    else:
        if not any(f.get(k) for k in CAMPOS_CREDITO):
            out.append("BLOQUEA clip comentado: `fuente_clip` sin `cuenta` ni `autor` (el crédito en pantalla sale vacío)")
        if not f.get("url"):
            out.append("clip comentado: `fuente_clip.url` vacío (el enlace al original va en el post)")
        if f.get("base") not in ("cita", "permiso", "libre"):
            out.append("clip comentado: `fuente_clip.base` tiene que ser cita, permiso o libre")
        v = _ruta(base, f.get("video"))
        if not v or not v.exists():
            out.append(f"ERROR clip comentado: no está el vídeo del clip ({f.get('video')!r})")
    suma = 0.0
    for k, e in enumerate(spec.get("escenas") or [], 1):
        if not es_clip(e):
            continue
        c = e["clip"]
        try:
            d = float(c["hasta"]) - float(c["desde"])
        except (KeyError, TypeError, ValueError):
            out.append(f"ERROR clip comentado, escena {k}: faltan `desde` y `hasta`")
            continue
        if d <= 0:
            out.append(f"ERROR clip comentado, escena {k}: `hasta` no es mayor que `desde`")
            continue
        suma += d
        if d > MAX_SEGUIDO:
            out.append(f"clip comentado, escena {k}: {d:.1f} s de clip seguidos (máximo {MAX_SEGUIDO:g}); pártelo con "
                       "un comentario en medio")
    if total:
        if suma > total * MAX_PROPORCION + 0.05:
            out.append(f"clip comentado: el clip ajeno suena {suma:.1f} s de {total:.1f} ({suma / total:.0%}); máximo un "
                       "tercio: más comentario o fragmentos más cortos")
    if not es_clip((spec.get("escenas") or [{}])[0]):
        out.append("clip comentado: la escena 1 no es el clip (en el fotograma 0 tienen que verse ya el clip, el rótulo y "
                   "la mascota, y sonar algo)")
    return out
