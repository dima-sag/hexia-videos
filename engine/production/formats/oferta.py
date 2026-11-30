"""Formato OFERTA / chollo — genérico, brand-agnostic.

Banner FIJO arriba (destino + precio) + carrusel de escenas del sitio (cortes
cada ~1.8s) + CTA ("info en comentarios"). Audio opcional (voz / música / sin audio).

Entradas:
- brand_config: dict de la marca (production.colors/font/voice/export).
- oferta_spec:
    {
      "destination": "MALLORCA",
      "price": "82€",
      "price_note": "vuelo + hotel",          # opcional
      "scenes": ["stock:beach mallorca", "url:https://...jpg", "ruta/foto.jpg", "ruta/clip.mp4"],
      "cta": "INFO EN COMENTARIOS",            # opcional
      "voice_text": "...",                     # opcional (si None → sin voz)
      "seconds_per_scene": 1.8,                # opcional
      "duration_pad": 0.5,                     # opcional
    }
  Cada escena: "stock:<query>" (vídeo de Pexels), URL/png/jpg (imagen → clip con zoom),
  URL/path .mp4 (vídeo).
"""

from __future__ import annotations

import hashlib
import os
import subprocess
from pathlib import Path
from typing import Any

import requests
from PIL import Image, ImageDraw, ImageFont

from engine.production import stock
from engine.production.assembler import ffmpeg_bin, probe_duration
from engine.production.text_overlay import ensure_font
from engine.production.voice import synthesize


def _hex_rgba(h: str) -> tuple:
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255)


def _scene_to_clip(ref: str, dest: Path, dur: float, W: int, H: int, FPS: int, cache_dir: Path, stock_cache: Path) -> Path | None:
    """Convierte una referencia de escena en un clip mp4 de `dur` segundos."""
    ff = ffmpeg_bin()
    cache_dir.mkdir(parents=True, exist_ok=True)

    def _img_to_clip(img_path: Path) -> Path:
        vf = (
            f"scale={int(W*1.5)}:{int(H*1.5)}:force_original_aspect_ratio=increase,crop={int(W*1.5)}:{int(H*1.5)},"
            f"zoompan=z='min(zoom+0.0008,1.15)':d={int(dur*FPS)}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={W}x{H}:fps={FPS},setsar=1"
        )
        subprocess.run([ff, "-y", "-loop", "1", "-i", str(img_path), "-t", f"{dur}", "-vf", vf,
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", str(FPS), str(dest)], capture_output=True)
        return dest

    if ref.startswith("stock:"):
        query = ref.split(":", 1)[1]
        q = [{"provider": "pexels", "query": query, "orientation": "portrait", "min_duration": 3}]
        got = stock.find_and_download(q, dest, cache_path=stock_cache)
        return got
    # URL o path
    src = ref
    if ref.startswith("url:"):
        src = ref.split(":", 1)[1]
    is_img = src.lower().split("?")[0].endswith((".jpg", ".jpeg", ".png", ".webp"))
    if src.startswith("http"):
        local = cache_dir / ("scn_" + hashlib.md5(src.encode()).hexdigest()[:12] + (".jpg" if is_img else ".mp4"))
        if not local.exists():
            local.write_bytes(requests.get(src, timeout=60).content)
        src_path = local
    else:
        src_path = Path(src)
    if is_img:
        return _img_to_clip(src_path)
    # vídeo: scale/crop/trim
    subprocess.run([ff, "-y", "-i", str(src_path), "-t", f"{dur}",
                    "-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},setsar=1",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", str(FPS), "-an", str(dest)], capture_output=True)
    return dest


def _render_banner(oferta_spec: dict, font_path: Path, W: int, H: int, c_text, c_accent, c_cta, c_stroke) -> Image.Image:
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    def ctext(y, txt, size, fill, stroke=4, font=None):
        f = font or ImageFont.truetype(str(font_path), size)
        b = d.textbbox((0, 0), txt, font=f, stroke_width=stroke)
        w = b[2] - b[0]
        d.text(((W - w) // 2 - b[0], y), txt, font=f, fill=fill, stroke_width=stroke, stroke_fill=c_stroke)

    # Banner superior
    d.rounded_rectangle((24, 70, W - 24, 300), radius=24, fill=(10, 12, 25, 170))
    ctext(92, oferta_spec["destination"].upper(), 64, c_text)
    ctext(178, str(oferta_spec["price"]), 88, c_accent, 5)
    note = oferta_spec.get("price_note")
    if note:
        ctext(280 - 8, note, 30, c_text, 3)

    # CTA inferior
    cta = oferta_spec.get("cta", "INFO EN COMENTARIOS")
    d.rounded_rectangle((60, H - 170, W - 60, H - 90), radius=20, fill=c_cta[:3] + (235,))
    f = ImageFont.truetype(str(font_path), 40)
    b = d.textbbox((0, 0), cta, font=f, stroke_width=2)
    d.text(((W - (b[2] - b[0])) // 2 - b[0], H - 158), cta, font=f, fill=c_text, stroke_width=2, stroke_fill=c_stroke)
    return img


def _render_banner_html(oferta_spec: dict, out_path: Path, W: int, H: int) -> None:
    """Renderiza el banner desde el template HTML/CSS con Playwright (acabado moderno).

    Banner fijo (se superpone a todo el vídeo). Lanza si Playwright no está → el
    caller hace fallback a la versión Pillow.
    """
    from playwright.sync_api import sync_playwright

    tpl = (Path(__file__).parent / "templates" / "oferta_banner.html").read_text(encoding="utf-8")
    html = (
        tpl.replace("{KICKER}", str(oferta_spec.get("kicker", "oferta")))
        .replace("{DESTINATION}", str(oferta_spec["destination"]))
        .replace("{PRICE}", str(oferta_spec["price"]))
        .replace("{PRICE_NOTE}", str(oferta_spec.get("price_note", "")))
        .replace("{CTA}", str(oferta_spec.get("cta", "comenta INFO")))
    )
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": W, "height": H}, device_scale_factor=2)
        pg.set_content(html, wait_until="networkidle")
        pg.wait_for_timeout(500)
        pg.screenshot(path=str(out_path), omit_background=True)
        b.close()
    img = Image.open(out_path)
    if img.size != (W, H):
        img.resize((W, H), Image.LANCZOS).save(out_path)


def produce_oferta(brand_config: dict, oferta_spec: dict, output_dir: Path, log: Any = None) -> Path:
    """Produce el MP4 de una oferta. Devuelve el Path del FINAL.mp4."""
    prod = brand_config.get("production", {})
    colors = prod.get("colors", {})
    c_text = _hex_rgba(colors.get("text", "#FFFFFF"))
    c_accent = _hex_rgba(colors.get("accent", "#FFD700"))
    c_cta = _hex_rgba(colors.get("cta", "#EB3232"))
    c_stroke = _hex_rgba(colors.get("stroke", "#000000"))
    export = prod.get("export", {})
    W, H, FPS = int(export.get("width", 720)), int(export.get("height", 1280)), int(export.get("fps", 30))
    vbr = str(export.get("video_bitrate", "5M"))
    abr = str(export.get("audio_bitrate", "192k"))
    font_path = ensure_font(prod.get("font_family", "Anton-Regular"))
    voice_cfg = prod.get("voice", {})
    grade_on = bool(prod.get("color_grade", True))

    output_dir = Path(output_dir)
    clips_dir = output_dir / "clips"
    clips_dir.mkdir(parents=True, exist_ok=True)
    cache_dir = output_dir.parent / "_assets_cache"
    stock_cache = output_dir.parent / "stock_cache.json"
    name = output_dir.name

    scene_dur = float(oferta_spec.get("seconds_per_scene", 1.8))
    scenes = oferta_spec["scenes"]
    clips: list[Path] = []
    for i, ref in enumerate(scenes):
        dest = clips_dir / f"scene_{i:02d}.mp4"
        if not (dest.exists() and dest.stat().st_size > 1024):
            _scene_to_clip(ref, dest, scene_dur, W, H, FPS, cache_dir, stock_cache)
        if dest.exists() and dest.stat().st_size > 1024:
            clips.append(dest)
        elif log:
            log.warning("oferta_scene_failed", extra={"ref": ref})
    if not clips:
        raise RuntimeError("Ninguna escena se pudo resolver para la oferta")

    # Banner (HTML/CSS moderno vía Playwright; fallback a Pillow si no está disponible)
    banner_path = output_dir / f"{name}_BANNER.png"
    try:
        _render_banner_html(oferta_spec, banner_path, W, H)
    except Exception as e:
        if log:
            log.warning("banner_html_fallback_pillow", extra={"err": str(e)[:160]})
        _render_banner(oferta_spec, font_path, W, H, c_text, c_accent, c_cta, c_stroke).save(banner_path)

    # Voz opcional
    vo_path = None
    if oferta_spec.get("voice_text"):
        vo_path = output_dir / "voice.mp3"
        synthesize(oferta_spec["voice_text"], voice_id=voice_cfg.get("voice_id"), output_path=vo_path, model_id=voice_cfg.get("model", "eleven_v3"))

    carousel = len(clips) * scene_dur
    total = round(max(carousel, probe_duration(vo_path) if vo_path else 0) + float(oferta_spec.get("duration_pad", 0.5)), 2)
    grade = ",eq=contrast=1.06:saturation=1.16:brightness=0.02:gamma=0.98,colorbalance=rm=0.04:bm=-0.04" if grade_on else ""
    ff = ffmpeg_bin()

    # Paso 1: normalizar cada escena a un sub-clip pequeño (scene_dur, normalizado).
    # Un FFmpeg por escena con -ss/-t = rápido y sin filtergraph gigante.
    vf_base = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},setsar=1{grade}"
    subs: list[Path] = []
    for i, c in enumerate(clips):
        sub = clips_dir / f"sub_{i:02d}.mp4"
        # Quemar el banner en CADA escena → queda FIJO en todo el carrusel.
        r = subprocess.run(
            [ff, "-y", "-t", f"{scene_dur}", "-i", str(c), "-i", str(banner_path),
             "-filter_complex", f"[0:v]{vf_base}[bg];[bg][1:v]overlay=0:0[v]", "-map", "[v]", "-an",
             "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-r", str(FPS), str(sub)],
            capture_output=True, text=True, timeout=120,
        )
        if r.returncode == 0 and sub.exists():
            subs.append(sub)
        elif log:
            log.warning("oferta_sub_failed", extra={"i": i, "err": r.stderr[-200:]})
    if not subs:
        raise RuntimeError("No se pudo normalizar ninguna escena")

    # Paso 2: concat (repitiendo la lista hasta cubrir `total`) vía concat demuxer.
    n_needed = max(1, int(total / scene_dur) + 1)
    listfile = clips_dir / "concat.txt"
    with listfile.open("w", encoding="utf-8") as f:
        for k in range(n_needed):
            f.write(f"file '{subs[k % len(subs)].resolve().as_posix()}'\n")
    carousel_mp4 = output_dir / "_carousel.mp4"
    subprocess.run([ff, "-y", "-f", "concat", "-safe", "0", "-i", str(listfile), "-c", "copy", str(carousel_mp4)],
                   capture_output=True, text=True, timeout=120)

    # Paso 3: overlay del banner (fijo) + audio (voz opcional).
    out = output_dir / f"{name}_FINAL.mp4"
    # El banner ya está quemado en el carrusel; aquí solo recortamos a `total` y añadimos audio.
    cmd = [ff, "-y", "-i", str(carousel_mp4)]
    if vo_path:
        cmd += ["-i", str(vo_path), "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", abr]
    else:
        cmd += ["-map", "0:v"]
    cmd += ["-t", f"{total}", "-c:v", "libx264", "-preset", "fast", "-b:v", vbr, "-pix_fmt", "yuv420p", "-r", str(FPS), "-movflags", "+faststart", str(out)]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    if r.returncode != 0:
        raise RuntimeError(f"FFmpeg oferta overlay failed:\n{r.stderr[-600:]}")
    if log:
        log.info("oferta_done", extra={"output": str(out), "duration_s": total, "scenes": len(clips)})
    return out
