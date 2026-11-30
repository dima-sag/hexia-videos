"""Formato QUIZ interactivo — genérico, brand-agnostic.

Genera un short: fondo en movimiento + panel de opciones numeradas (con imágenes:
banderas, iconos o fotos) + voz. Objetivo: máximos comentarios ("comenta tu número").

Entradas:
- brand_config: dict de la marca (lee production.colors/font/voice/export).
- quiz_spec: dict con el CONTENIDO:
    {
      "title_lines": ["VUELOS ILIMITADOS", "DE POR VIDA"],
      "subtitle_lines": ["pero solo a UNA zona", "¿cuál eliges?"],
      "options": [ {"num": "1", "images": ["flag:it","flag:fr", ...]}, ... ],
      "cta": "COMENTA TU NÚMERO",
      "voice_text": "Tienes vuelos ilimitados...",
      "background_queries": [ {provider, query, orientation, min_duration}, ... ],
      "duration_pad": 2.0,   # segundos extra tras la voz (opcional)
    }
  Cada imagen de "images" puede ser: "flag:<iso>" (flagcdn), una URL http(s), o un path local.
"""

from __future__ import annotations

import hashlib
import os
import subprocess
from pathlib import Path
from typing import Any, Callable

import requests
from PIL import Image, ImageDraw, ImageFont

from engine.production import stock
from engine.production.assembler import ffmpeg_bin, probe_duration
from engine.production.text_overlay import ensure_font
from engine.production.voice import synthesize


def _hex_rgba(h: str) -> tuple[int, int, int, int]:
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255)


def _make_resolver(cache_dir: Path) -> Callable[[str], Image.Image]:
    cache_dir.mkdir(parents=True, exist_ok=True)

    def resolve(ref: str) -> Image.Image:
        if ref.startswith("flag:"):
            iso = ref.split(":", 1)[1].lower()
            p = cache_dir / f"flag_{iso}.png"
            if not p.exists():
                p.write_bytes(requests.get(f"https://flagcdn.com/w160/{iso}.png", timeout=30).content)
            return Image.open(p).convert("RGBA")
        if ref.startswith("http"):
            p = cache_dir / ("img_" + hashlib.md5(ref.encode()).hexdigest()[:12] + ".png")
            if not p.exists():
                p.write_bytes(requests.get(ref, timeout=30).content)
            return Image.open(p).convert("RGBA")
        return Image.open(ref).convert("RGBA")

    return resolve


def _render_overlay(
    quiz_spec: dict,
    resolve: Callable[[str], Image.Image],
    font_path: Path,
    W: int,
    H: int,
    c_text: tuple,
    c_accent: tuple,
    c_cta: tuple,
    c_stroke: tuple,
) -> Image.Image:
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    options = quiz_spec["options"]
    n = len(options)

    panel_y0, panel_y1 = int(H * 0.28), int(H * 0.90)
    d.rounded_rectangle((28, panel_y0, W - 28, panel_y1), radius=28, fill=(10, 12, 25, 150))

    def ctext(y: int, txt: str, size: int, fill: tuple, stroke: int = 4) -> None:
        f = ImageFont.truetype(str(font_path), size)
        b = d.textbbox((0, 0), txt, font=f, stroke_width=stroke)
        w = b[2] - b[0]
        d.text(((W - w) // 2 - b[0], y), txt, font=f, fill=fill, stroke_width=stroke, stroke_fill=c_stroke)

    # Título + subtítulo (sobre el fondo, encima del panel)
    y = 60
    for line in quiz_spec.get("title_lines", []):
        ctext(y, line, 54, c_text)
        y += 64
    y += 12
    for line in quiz_spec.get("subtitle_lines", []):
        ctext(y, line, 34, c_accent, 3)
        y += 45

    # Filas de opciones
    numf = ImageFont.truetype(str(font_path), 60)
    row_h = (panel_y1 - panel_y0 - 30) // n
    fw = 78
    for i, opt in enumerate(options):
        cy = panel_y0 + 18 + i * row_h + row_h // 2
        d.text((58, cy), str(opt["num"]) + ".", font=numf, fill=c_accent, stroke_width=3, stroke_fill=c_stroke, anchor="lm")
        x = 170
        for ref in opt.get("images", []):
            im = resolve(ref)
            fh = int(im.height * (fw / im.width))
            im2 = im.resize((fw, fh))
            img.paste(im2, (x, cy - fh // 2), im2)
            d.rounded_rectangle((x, cy - fh // 2, x + fw, cy + fh // 2), radius=4, outline=(255, 255, 255, 200), width=2)
            x += fw + 10

    cta = quiz_spec.get("cta")
    if cta:
        ctext(panel_y1 + 22, cta, 42, c_cta, 4)
    return img


def _build_quiz_html(
    quiz_spec: dict,
    colors: dict,
    W: int,
    H: int,
    visible_count: int | None = None,
    show_cta: bool = True,
) -> str:
    """HTML del panel. `visible_count` = nº de opciones visibles (None = todas):
    las demás quedan con visibility:hidden para que el layout NO salte entre
    estados — así el vídeo anima las opciones entrando una a una."""
    from engine.production.html_render import esc_html, hex_or_default

    accent = hex_or_default(colors.get("accent"), "#FFD700")
    cta_col = hex_or_default(colors.get("cta"), "#EB3232")

    def img_src(ref: str) -> str:
        if ref.startswith("flag:"):
            return f"https://flagcdn.com/w160/{ref.split(':', 1)[1].lower()}.png"
        if ref.startswith("url:"):
            return ref.split(":", 1)[1]
        if ref.startswith("http"):
            return ref
        return Path(ref).resolve().as_uri()

    title = "".join(f"<div class='tl'>{esc_html(t)}</div>" for t in quiz_spec.get("title_lines", []))
    sub = "".join(f"<div class='sl'>{esc_html(s)}</div>" for s in quiz_spec.get("subtitle_lines", []))
    rows = ""
    n_visible = len(quiz_spec["options"]) if visible_count is None else visible_count
    for i, opt in enumerate(quiz_spec["options"]):
        flags = "".join(f"<img src='{img_src(r)}'>" for r in opt.get("images", []))
        hide = "" if i < n_visible else " style='visibility:hidden'"
        rows += f"<div class='row'{hide}><span class='num'>{esc_html(opt['num'])}.</span><span class='fl'>{flags}</span></div>"
    cta = esc_html(quiz_spec.get("cta", "")) if show_cta else ""
    return (
        "<!DOCTYPE html><html><head><meta charset='utf-8'><style>"
        "@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@600;700;800&family=Anton&display=swap');"
        "*{margin:0;padding:0;box-sizing:border-box;}"
        f"body{{width:{W}px;height:{H}px;font-family:'Poppins',sans-serif;background:transparent;position:relative;}}"
        ".top{position:absolute;top:0;left:0;right:0;padding:54px 40px 0;height:300px;background:linear-gradient(180deg,rgba(6,9,22,.72),rgba(6,9,22,0));text-align:center;}"
        ".tl{font-family:'Anton';font-size:58px;color:#fff;text-transform:uppercase;line-height:1;text-shadow:0 4px 16px rgba(0,0,0,.6);}"
        f".sl{{font-weight:800;font-size:30px;color:{accent};margin-top:6px;}}"
        ".panel{position:absolute;top:330px;left:28px;right:28px;background:rgba(10,12,25,.6);border:1px solid rgba(255,255,255,.12);border-radius:30px;padding:22px 26px;box-shadow:0 24px 60px rgba(0,0,0,.45);}"
        ".row{display:flex;align-items:center;gap:18px;padding:11px 4px;}"
        f".num{{font-family:'Anton';font-size:58px;color:{accent};width:64px;text-shadow:0 2px 0 rgba(0,0,0,.4);}}"
        ".fl{display:flex;gap:9px;}"
        ".fl img{height:54px;border-radius:6px;border:2px solid rgba(255,255,255,.85);box-shadow:0 4px 10px rgba(0,0,0,.4);}"
        ".bottom{position:absolute;bottom:64px;left:0;right:0;text-align:center;}"
        f".cta{{display:inline-block;background:linear-gradient(135deg,{cta_col},#b81e3e);color:#fff;font-weight:800;font-size:36px;text-transform:uppercase;padding:16px 42px;border-radius:50px;box-shadow:0 12px 30px rgba(214,36,74,.55);}}"
        "</style></head><body>"
        f"<div class='top'>{title}{sub}</div><div class='panel'>{rows}</div>"
        f"<div class='bottom'><span class='cta'>{cta} &#128071;</span></div></body></html>"
    )


def produce_quiz(
    brand_config: dict,
    quiz_spec: dict,
    output_dir: Path,
    log: Any = None,
) -> Path:
    """Produce el MP4 de un quiz. Devuelve el Path del FINAL.mp4."""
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

    output_dir = Path(output_dir)
    clips_dir = output_dir / "clips"
    clips_dir.mkdir(parents=True, exist_ok=True)
    resolve = _make_resolver(output_dir.parent / "_assets_cache")

    name = output_dir.name
    n_opts = len(quiz_spec["options"])

    # 1. Voz (primero: el timing de la animación depende de su duración)
    vo_path = output_dir / "voice.mp3"
    synthesize(quiz_spec["voice_text"], voice_id=voice_cfg.get("voice_id"), output_path=vo_path, model_id=voice_cfg.get("model", "eleven_v3"))
    vdur = probe_duration(vo_path)
    total = round(vdur + float(quiz_spec.get("duration_pad", 2.0)), 2)

    # 2. Overlays ANIMADOS: un PNG por estado (0..n opciones visibles + estado
    # final con CTA). Las opciones entran una a una — un quiz nunca vuelve a
    # ser una pantalla clavada 11s (patrón "estático" que YouTube penaliza).
    # Fallback Pillow: 1 solo estado, comportamiento de siempre.
    overlay_states: list[Path] = []
    try:
        from engine.production.html_render import render_html_to_png
        for k in range(n_opts + 2):
            visible = min(k, n_opts)
            with_cta = k == n_opts + 1
            ov_k = output_dir / f"{name}_OVERLAY_{k:02d}.png"
            render_html_to_png(
                _build_quiz_html(quiz_spec, colors, W, H, visible_count=visible, show_cta=with_cta),
                ov_k, W, H,
            )
            overlay_states.append(ov_k)
    except Exception as e:
        if log:
            log.warning("quiz_overlay_html_fallback", extra={"err": str(e)[:150]})
        ov_path = output_dir / f"{name}_OVERLAY.png"
        _render_overlay(quiz_spec, resolve, font_path, W, H, c_text, c_accent, c_cta, c_stroke).save(ov_path)
        overlay_states = [ov_path]
    if log:
        log.info("quiz_overlays_rendered", extra={"states": len(overlay_states), "options": n_opts})

    # 3. Fondo (stock en movimiento)
    bg = clips_dir / "bg.mp4"
    if not (bg.exists() and bg.stat().st_size > 1024):
        stock.find_and_download(quiz_spec["background_queries"], bg, cache_path=output_dir.parent / "stock_cache.json", log=log)

    # 4. Ensamblaje: fondo con zoom lento + overlays escalonados por tiempo.
    grade = (
        ",eq=contrast=1.06:saturation=1.16:brightness=0.02:gamma=0.98,colorbalance=rm=0.04:bm=-0.04"
        if prod.get("color_grade", True) else ""
    )
    zoom = f"(1+0.05*t/{total})"
    parts = [
        f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},setsar=1{grade},"
        f"trim=duration={total},setpts=PTS-STARTPTS,"
        f"crop=w='iw/{zoom}':h='ih/{zoom}':x='(iw-ow)/2':y='(ih-oh)/2',scale={W}:{H}[bg]"
    ]
    # Timing de estados: título solo hasta 0.9s; opciones escalonadas hasta el
    # 70% de la voz; CTA en el último segundo de voz y todo el padding final.
    if len(overlay_states) > 1:
        t_first, t_last = 0.9, max(1.2, min(vdur * 0.7, 0.9 + n_opts * 0.8))
        step = (t_last - t_first) / max(1, n_opts)
        t_cta = max(t_last + 0.3, vdur - 1.0)
        bounds = [0.0] + [t_first + step * k for k in range(n_opts)] + [t_cta, total + 1]
    else:
        bounds = [0.0, total + 1]
    cur = "[bg]"
    for k, ov in enumerate(overlay_states):
        t0, t1 = bounds[k], bounds[k + 1]
        nxt = "[v]" if k == len(overlay_states) - 1 else f"[o{k}]"
        parts.append(
            f"{cur}[{k + 1}:v]overlay=0:0:enable='between(t,{t0:.3f},{t1:.3f})'{nxt}"
        )
        cur = nxt
    fc = ";".join(parts)

    out = output_dir / f"{name}_FINAL.mp4"
    cmd = [ffmpeg_bin(), "-y", "-stream_loop", "-1", "-i", str(bg)]
    for ov in overlay_states:
        cmd.extend(["-i", str(ov)])
    cmd.extend(["-i", str(vo_path)])
    cmd.extend([
        "-filter_complex", fc, "-map", "[v]", "-map", f"{len(overlay_states) + 1}:a", "-t", str(total),
        "-c:v", "libx264", "-preset", "fast", "-b:v", vbr, "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", abr, "-r", str(FPS), "-movflags", "+faststart", str(out),
    ])
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    if result.returncode != 0:
        raise RuntimeError(f"FFmpeg quiz failed:\n{result.stderr[-800:]}")
    if log:
        log.info("quiz_done", extra={"output": str(out), "duration_s": total, "size_mb": out.stat().st_size / (1024 * 1024)})
    return out
