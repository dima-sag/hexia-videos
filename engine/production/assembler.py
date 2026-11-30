"""Ensamblaje final de vídeo con FFmpeg — v3 (plan mejora jul-2026, fase V1).

Función pública: `assemble_short(scenes_clips, hero_overlays, subtitles_ass, ...)`.

Mejoras v3 sobre v2:
- Subtítulos: archivo .ass karaoke (chunks 2-4 palabras, palabra activa en accent)
  quemado con libass (`ass=`) — antes: drawtext palabra-a-palabra.
- Ritmo: duración de sub-clips VARIABLE (patrón determinista 1.4-3.0s), no corte
  fijo cada 2.0s; punch-in sutil en 1 de cada 3 sub-clips.
- Transición fade solo cada `fade_every_scenes` escenas (corte seco por defecto).
- Audio: ducking real (sidechaincompress música/voz), loudnorm -14 LUFS,
  fade-out de música, y eventos SFX opcionales (whoosh/ding).
- Export default 1080x1920 @ 12M.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Any


def ffmpeg_bin() -> str:
    return os.environ.get("FFMPEG_PATH") or "ffmpeg"


def ffprobe_bin() -> str:
    return os.environ.get("FFPROBE_PATH") or "ffprobe"


def probe_duration(path: Path) -> float:
    cmd = [
        ffprobe_bin(),
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(path),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    if result.returncode != 0:
        return 0.0
    try:
        return float(result.stdout.strip())
    except ValueError:
        return 0.0


# Colores por emphasis tag (FFmpeg drawtext color names o hex)
HERO_COLORS = {
    "white": "white",
    "red": "0xEB3232",
    "yellow": "0xFFD700",
    "brand": "0x4B6EF0",
}


def assemble_short(
    *,
    scenes_clips: list[dict[str, Any]],
    hero_overlays: list[dict[str, Any]],
    subtitles_ass: Path | None = None,
    png_overlays: list[dict[str, Any]] | None = None,
    voice_path: Path,
    music_path: Path | None,
    output_path: Path,
    width: int = 1080,
    height: int = 1920,
    fps: int = 30,
    video_bitrate: str = "12M",
    audio_bitrate: str = "192k",
    music_volume: float = 0.0,
    sfx_events: list[dict[str, Any]] | None = None,
    preset: str = "fast",
    font_path: Path | None = None,
    hero_font_size: int = 76,
    hero_stroke_width: int = 4,
    fade_transition_s: float = 0.15,
    fade_every_scenes: int = 3,
    punch_in: bool = True,
    color_grade: bool = True,
    hero_colors: dict[str, str] | None = None,
    saveable_card_overlay: dict[str, Any] | None = None,
    log: Any = None,
    timeout_s: int = 1800,
) -> Path:
    """Ensambla un short con styling premium.

    Args:
        scenes_clips: [{"clip_paths": [Path], "duration": float, "scene_index": int}, ...]
        hero_overlays: [{"start_s": float, "end_s": float, "line1": str,
                         "line2": str|None, "emphasis": "white|red|yellow|brand"}, ...]
            Estos son los TÍTULOS hero arriba/centro (PROHIBIDO, MULTA, BELCHITE...).
        subtitles_ass: .ass karaoke generado por engine.production.subtitles.
            Debe estar en la MISMA carpeta que output_path (se referencia relativo,
            con la fuente copiada en `_fonts/` al lado). Si None, sin subtítulos.
        voice_path: audio de voz YA preprocesado (silencios recortados en pipeline).
        music_path: música opcional (se duckea con sidechain de la voz).
        music_volume: ganancia base de la música PRE-ducking. 0.0 = sin música.
        sfx_events: [{"time_s": float, "path": Path, "gain": float}, ...] opcional.
        fade_transition_s: fade entre escenas (solo cada `fade_every_scenes`).
        punch_in: zoom-in sutil en 1 de cada 3 sub-clips (pattern interrupt).
        (resto igual que siempre)

    Returns:
        Path al mp4 generado.
    """
    # Paths absolutos SIEMPRE: el subprocess corre con cwd=output_path.parent
    # (rutas relativas del filtro ass=), y las comparaciones de carpetas entre
    # un path relativo y uno absoluto mienten (bug real: copy2 de un archivo
    # sobre sí mismo → WinError 32).
    output_path = Path(output_path).resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    _hero_colors = hero_colors or HERO_COLORS

    if font_path is None:
        from engine.production.text_overlay import ensure_font
        font_path = ensure_font("Anton-Regular")
    # La fuente se COPIA a _fonts/ junto al output y se referencia RELATIVA al
    # cwd del subprocess (=output_path.parent). Un path absoluto Windows con
    # espacios ("H:/Mi unidad/...") rompe el parser del filtergraph por muy
    # escapado que vaya; y uno relativo al repo deja de resolver con el cwd
    # cambiado (ffmpeg 8 segfaultea vía fontconfig). Relativo local y corto:
    # cero escapes, cero sorpresas. El filtro ass= reutiliza el mismo _fonts/.
    import shutil as _shutil
    font_path = Path(font_path).resolve()
    _fonts_dir = output_path.parent / "_fonts"
    _fonts_dir.mkdir(exist_ok=True)
    _font_local = _fonts_dir / font_path.name
    if not _font_local.exists():
        _shutil.copy2(font_path, _font_local)
    font_path_ff = f"_fonts/{_font_local.name}"

    # Helper para auto-ajustar font_size si el texto excede el ancho del frame
    from PIL import ImageFont as _PILFont

    def _fit_font(text: str, ideal_size: int, max_width_ratio: float = 0.88) -> int:
        if not text:
            return ideal_size
        max_w = int(width * max_width_ratio)
        size = ideal_size
        while size > 20:
            try:
                f = _PILFont.truetype(str(font_path), size)
                bbox = f.getbbox(text)
                tw = bbox[2] - bbox[0]
                if tw <= max_w:
                    return size
            except Exception:
                break
            size -= 4
        return max(size, 20)

    filter_parts: list[str] = []
    inputs: list[str] = []
    input_idx = 0

    # 1. Inputs: cada ESCENA se trocea en sub-clips de duración VARIABLE.
    # El corte fijo cada 2.0s daba ritmo mecánico ("tim-pam-pum de metrónomo");
    # ahora un patrón determinista alterna cortes rápidos y respiros (1.4-3.0s),
    # con media ~2s para no tocar la cobertura de clips. Si faltan clips únicos
    # se reutiliza un clip con OFFSET temporal distinto. Corte seco por defecto;
    # fade solo cada `fade_every_scenes` escenas (pattern interrupt, no rutina).
    seconds_per_cut = 2.0
    min_sub_duration = 1.15
    _pace_weights = (1.0, 0.72, 1.22, 0.85, 1.38, 0.78)  # determinista, no aleatorio
    _dur_cache: dict[str, float] = {}

    def _clip_dur(p: str) -> float:
        if p not in _dur_cache:
            _dur_cache[p] = probe_duration(Path(p))
        return _dur_cache[p]

    # Color grade cálido cinematográfico uniforme: unifica clips de fuentes
    # distintas para que parezcan "del mismo rodaje" (el mayor salto a look pro).
    grade = (
        ",eq=contrast=1.06:saturation=1.16:brightness=0.02:gamma=0.98"
        ",colorbalance=rm=0.04:gm=0.0:bm=-0.04"
        if color_grade else ""
    )

    # Modo TODO-FOTOS (reviews de restaurante): transiciones xfade suaves entre
    # planos en vez de corte seco. Cada clip se trimea +XF de cola y el offset
    # del xfade consume ese extra → el timeline del audio NO se mueve ni 1ms.
    all_single = bool(scenes_clips) and all(c.get("single_take") for c in scenes_clips)
    XF = 0.28  # duración de la transición
    _xf_transitions = ("smoothleft", "smoothright", "fade")

    segment_labels: list[str] = []
    segment_durs: list[float] = []
    seg_idx = 0
    global_sub_i = 0  # índice global de sub-clip (para alternar punch-ins entre escenas)
    n_scenes = len(scenes_clips)
    for scene_i, clip in enumerate(scenes_clips):
        clip_paths = clip.get("clip_paths")
        if not clip_paths:
            legacy = clip.get("path")
            clip_paths = [legacy] if legacy else []
        clip_paths = [str(p) for p in clip_paths]
        scene_duration = float(clip["duration"])
        available = max(1, len(clip_paths))

        if clip.get("single_take"):
            # Fotos con Ken Burns: un plano continuo POR FOTO (el zoom ya es
            # el movimiento; trocear una foto duplicaba el efecto con saltos).
            # Con varias fotos en la escena: un corte limpio por foto, a
            # partes iguales (intro con 3-4 fotos del local cada ~2.5s).
            n_cuts = max(1, len(clip_paths))
            sub_durs = [scene_duration / n_cuts] * n_cuts
        else:
            n_cuts = max(1, round(scene_duration / seconds_per_cut))
            while n_cuts > 1 and scene_duration / n_cuts < min_sub_duration:
                n_cuts -= 1
            # Duraciones variables: patrón cíclico normalizado a la duración de
            # la escena, con suelo min_sub_duration (si no cabe, menos cortes).
            while n_cuts > 1:
                raw = [_pace_weights[(global_sub_i + k) % len(_pace_weights)] for k in range(n_cuts)]
                scale_f = scene_duration / sum(raw)
                sub_durs = [r * scale_f for r in raw]
                if min(sub_durs) >= min_sub_duration:
                    break
                n_cuts -= 1
            if n_cuts == 1:
                sub_durs = [scene_duration]

        for k in range(n_cuts):
            sub_dur = sub_durs[k]
            clip_idx = k % available
            reuse_round = k // available
            clip_path = clip_paths[clip_idx]
            inputs.extend(["-i", clip_path])

            # Offset temporal cuando reutilizamos el mismo clip (otro segmento)
            offset = 0.0
            if reuse_round > 0:
                cd = _clip_dur(clip_path)
                max_offset = max(0.0, cd - sub_dur - 0.05)
                offset = min(reuse_round * (sub_dur + 0.6), max_offset)

            # En modo xfade, todos los clips menos el último llevan +XF de cola
            # (la transición se come ese extra; el contenido queda clavado al audio)
            trim_dur = sub_dur
            if all_single:
                trim_dur = sub_dur + XF
            chain = (
                f"[{input_idx}:v]trim=start={offset:.3f}:duration={trim_dur:.3f},"
                f"setpts=PTS-STARTPTS,"
                f"scale={width}:{height}:force_original_aspect_ratio=increase,"
                f"crop={width}:{height},fps={fps},setsar=1{grade}"
            )
            # Punch-in sutil (zoom 6% a lo largo del sub-clip) en 1 de cada 3
            # sub-clips: rompe el "montaje plano" sin marear (estilo Submagic).
            # zoompan incremental por frame (crop no acepta 't' en w/h).
            if punch_in and (global_sub_i % 3 == 1) and sub_dur >= 1.0 and not clip.get("single_take"):
                step = 0.06 / max(1.0, sub_dur * fps)
                chain += (
                    f",zoompan=z='min(zoom+{step:.6f},1.06)':d=1"
                    f":x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
                    f":s={width}x{height}:fps={fps}"
                )
            # Fade suave SOLO en bordes entre escenas y solo cada N escenas;
            # el resto corte seco (el fade constante también es rutina).
            # En modo xfade no aplica: la transición ya la pone el xfade.
            is_scene_first_sub = (k == 0)
            is_scene_last_sub = (k == n_cuts - 1)
            if not all_single:
                fade_here = fade_transition_s > 0 and fade_every_scenes > 0 and (
                    scene_i % max(1, fade_every_scenes) == 0
                )
                if scene_i > 0 and is_scene_first_sub and fade_here:
                    chain += f",fade=t=in:st=0:d={fade_transition_s:.3f}"
                next_scene_fades = fade_transition_s > 0 and fade_every_scenes > 0 and (
                    (scene_i + 1) % max(1, fade_every_scenes) == 0
                )
                if scene_i < n_scenes - 1 and is_scene_last_sub and next_scene_fades:
                    fade_out_start = max(0, sub_dur - fade_transition_s)
                    chain += f",fade=t=out:st={fade_out_start:.3f}:d={fade_transition_s:.3f}"
            chain += f"[seg{seg_idx}]"
            filter_parts.append(chain)
            segment_labels.append(f"[seg{seg_idx}]")
            segment_durs.append(sub_dur)
            seg_idx += 1
            input_idx += 1
            global_sub_i += 1

    # 2. Unión de sub-clips: xfade encadenado (modo todo-fotos) o concat.
    if all_single and len(segment_labels) > 1:
        cur = segment_labels[0]
        acc = 0.0
        for j in range(1, len(segment_labels)):
            acc += segment_durs[j - 1]
            trans = _xf_transitions[(j - 1) % len(_xf_transitions)]
            nxt = "[v_concat]" if j == len(segment_labels) - 1 else f"[xf{j}]"
            filter_parts.append(
                f"{cur}{segment_labels[j]}xfade=transition={trans}:"
                f"duration={XF:.2f}:offset={acc:.3f}{nxt}"
            )
            cur = nxt
        if log:
            log.info("xfade_mode", extra={"segments": len(segment_labels), "xf": XF})
    else:
        concat_input = "".join(segment_labels)
        filter_parts.append(
            f"{concat_input}concat=n={len(segment_labels)}:v=1:a=0[v_concat]"
        )

    # 3. Hero overlays (drawtext con box semi-transparente)
    # Para cada línea calculamos font_size adaptativo (que quepa en frame).
    cur_label = "[v_concat]"
    dt_idx = 0
    for ov in hero_overlays:
        start = float(ov["start_s"])
        end = float(ov["end_s"])
        color = _hero_colors.get(ov.get("emphasis", "white"), "white")
        line1 = ov.get("line1", "")
        line2 = ov.get("line2")

        if line2:
            # 2 líneas: cada una con su font_size ajustado independientemente
            fs1 = _fit_font(line1, hero_font_size)
            fs2 = _fit_font(line2, hero_font_size)
            # Separación suficiente para evitar solapamiento de boxes
            # Cada box tiene altura ~= font_size + 2*boxborderw (18*2=36)
            # → mínimo y2-y1 = max(fs1, fs2) + 50 para aire
            base_y = "h*0.18"
            line_gap = max(fs1, fs2) + 36 + 14  # box height + breathing
            y1_expr = f"{base_y}"
            y2_expr = f"{base_y}+{line_gap}"
            for line, fs, y in ((line1, fs1, y1_expr), (line2, fs2, y2_expr)):
                filter_parts.append(
                    f"{cur_label}drawtext=fontfile={font_path_ff}:"
                    f"text={_escape_text(line)}:fontsize={fs}:fontcolor={color}:"
                    f"borderw={hero_stroke_width}:bordercolor=black:"
                    f"box=1:boxcolor=black@0.6:boxborderw=16:"
                    f"x=(w-text_w)/2:y={y}:"
                    f"enable='between(t,{start:.3f},{end:.3f})'[v_dt{dt_idx}]"
                )
                cur_label = f"[v_dt{dt_idx}]"
                dt_idx += 1
        else:
            fs = _fit_font(line1, hero_font_size)
            filter_parts.append(
                f"{cur_label}drawtext=fontfile={font_path_ff}:"
                f"text={_escape_text(line1)}:fontsize={fs}:fontcolor={color}:"
                f"borderw={hero_stroke_width}:bordercolor=black:"
                f"box=1:boxcolor=black@0.6:boxborderw=16:"
                f"x=(w-text_w)/2:y=h*0.22:"
                f"enable='between(t,{start:.3f},{end:.3f})'[v_dt{dt_idx}]"
            )
            cur_label = f"[v_dt{dt_idx}]"
            dt_idx += 1

    # 4. Subtítulos karaoke: quemar el .ass (libass) generado por subtitles.py.
    # El filtro `ass=` se referencia RELATIVO (el subprocess corre con
    # cwd=output_path.parent) para esquivar el infierno de escapado de paths
    # Windows con espacios dentro del filtergraph. La fuente se copia a _fonts/.
    if subtitles_ass:
        subtitles_ass = Path(subtitles_ass).resolve()
        if subtitles_ass.parent != output_path.parent:
            import shutil
            target = output_path.parent / subtitles_ass.name
            try:
                shutil.copy2(subtitles_ass, target)
            except (PermissionError, shutil.SameFileError):
                if not target.exists():
                    raise
            subtitles_ass = target
        # La fuente ya está en _fonts/ (copiada arriba para drawtext).
        filter_parts.append(
            f"{cur_label}ass=filename={subtitles_ass.name}:fontsdir=_fonts[v_subs]"
        )
        cur_label = "[v_subs]"

    # 4b. Overlays PNG genéricos (chips de plato nombre+precio, badges, etc.):
    # PNG a canvas completo WxH transparente, con ventana temporal y fade-in.
    # Van ANTES de la card para que la card final quede siempre encima.
    for pov in (png_overlays or []):
        pov_png = Path(pov["png_path"])
        if not pov_png.exists():
            continue
        pov_start = float(pov["start_s"])
        pov_end = float(pov["end_s"])
        pov_fade = float(pov.get("fade_s", 0.25))
        pov_dur = max(0.5, pov_end - pov_start) + 0.5
        inputs.extend(["-loop", "1", "-t", f"{pov_dur:.3f}", "-i", str(pov_png)])
        faded = f"[v_pov_f{input_idx}]"
        filter_parts.append(
            f"[{input_idx}:v]format=rgba,fade=t=in:st=0:d={pov_fade:.2f}:alpha=1{faded}"
        )
        out_l = f"[v_pov{input_idx}]"
        filter_parts.append(
            f"{cur_label}{faded}overlay=x=0:y=0:"
            f"enable='between(t,{pov_start:.3f},{pov_end:.3f})'{out_l}"
        )
        cur_label = out_l
        input_idx += 1

    # 5. Saveable card PNG overlay (si hay)
    # Se aplica en los últimos N segundos como tarjeta resumen, con fade-in 0.3s.
    if saveable_card_overlay:
        card_png = saveable_card_overlay["png_path"]
        card_start = float(saveable_card_overlay["start_s"])
        card_end = float(saveable_card_overlay["end_s"])
        card_loop_duration = max(0.5, card_end - card_start) + 0.5  # margen
        fade_d = 0.3
        inputs.extend([
            "-loop", "1",
            "-t", f"{card_loop_duration:.3f}",
            "-i", str(card_png),
        ])
        # Aplicar fade-in al PNG ANTES del overlay (alpha fade-in)
        faded_label = f"[v_card_fade]"
        filter_parts.append(
            f"[{input_idx}:v]format=rgba,fade=t=in:st=0:d={fade_d:.2f}:alpha=1{faded_label}"
        )
        out_label = f"[v_card]"
        filter_parts.append(
            f"{cur_label}{faded_label}overlay=x=0:y=0:"
            f"enable='between(t,{card_start:.3f},{card_end:.3f})'{out_label}"
        )
        cur_label = out_label
        input_idx += 1

    final_video_label = cur_label

    # 6. Audio: voz + música con DUCKING real (sidechaincompress: la música baja
    # sola cuando habla la voz y respira en las pausas) + SFX puntuales +
    # normalización final a -14 LUFS (nivel estándar de plataformas 2026).
    voice_duration = probe_duration(voice_path)

    inputs.extend(["-i", str(voice_path)])
    voice_input_idx = input_idx
    input_idx += 1

    mix_labels: list[str] = []
    n_sfx = 0
    if music_path and music_volume > 0:
        # -stream_loop -1: la música cubre siempre todo el vídeo (amix la corta
        # a la duración de la voz con duration=first).
        inputs.extend(["-stream_loop", "-1", "-i", str(music_path)])
        music_input_idx = input_idx
        input_idx += 1
        filter_parts.append(
            f"[{voice_input_idx}:a]asplit=2[a_voice][a_sc]"
        )
        fade_out_start = max(0.0, voice_duration - 2.5)
        filter_parts.append(
            f"[{music_input_idx}:a]volume={music_volume},"
            f"afade=t=in:st=0:d=0.8,afade=t=out:st={fade_out_start:.3f}:d=2.5[a_m0]"
        )
        filter_parts.append(
            "[a_m0][a_sc]sidechaincompress="
            "threshold=0.025:ratio=10:attack=12:release=350[a_music]"
        )
        mix_labels = ["[a_voice]", "[a_music]"]
    else:
        filter_parts.append(f"[{voice_input_idx}:a]anull[a_voice]")
        mix_labels = ["[a_voice]"]

    # SFX por evento (whoosh en cambio de escena clave, ding en price/dato).
    for ev in (sfx_events or []):
        sfx_path = Path(ev["path"])
        if not sfx_path.exists():
            continue
        inputs.extend(["-i", str(sfx_path)])
        delay_ms = max(0, int(float(ev["time_s"]) * 1000))
        gain = float(ev.get("gain", 0.5))
        filter_parts.append(
            f"[{input_idx}:a]adelay={delay_ms}|{delay_ms},volume={gain}[a_sfx{n_sfx}]"
        )
        mix_labels.append(f"[a_sfx{n_sfx}]")
        input_idx += 1
        n_sfx += 1

    if len(mix_labels) > 1:
        filter_parts.append(
            "".join(mix_labels)
            + f"amix=inputs={len(mix_labels)}:duration=first:dropout_transition=0:normalize=0[a_mix]"
        )
        pre_norm = "[a_mix]"
    else:
        pre_norm = mix_labels[0]
    # loudnorm: mismo volumen percibido en TODOS los vídeos del canal.
    filter_parts.append(f"{pre_norm}loudnorm=I=-14:TP=-1.5:LRA=11[a_final]")

    filter_complex = ";".join(filter_parts)

    # Filtergraph por archivo: en Windows el filtergraph inline puede superar el
    # límite de longitud de línea de comandos (WinError 206) con muchos cortes y
    # captions. -filter_complex_script lo lee de un fichero y elimina el límite.
    filter_script = output_path.parent / f"{output_path.stem}.filtergraph"
    filter_script.write_text(filter_complex, encoding="utf-8")
    # Debug: comando completo reproducible a mano (una línea por argumento)
    (output_path.parent / f"{output_path.stem}.ffcmd.txt").write_text(
        "\n".join([ffmpeg_bin(), "-y", *inputs]), encoding="utf-8"
    )

    cmd: list[str] = [ffmpeg_bin(), "-y"]
    cmd.extend(inputs)
    cmd.extend([
        "-filter_complex_script", str(filter_script),
        "-map", final_video_label,
        "-map", "[a_final]",
        "-c:v", "libx264",
        "-preset", preset,
        "-b:v", video_bitrate,
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", audio_bitrate,
        "-r", str(fps),
        "-shortest",
        "-movflags", "+faststart",
        str(output_path),
    ])

    if log:
        log.info(
            "ffmpeg_assemble_start",
            extra={
                "num_clips": len(scenes_clips),
                "num_hero_overlays": len(hero_overlays),
                "subtitles": subtitles_ass.name if subtitles_ass else None,
                "num_sfx": n_sfx,
                "num_filters": len(filter_parts),
                "output": str(output_path),
            },
        )

    # cwd = carpeta del output: el filtro ass= usa rutas RELATIVAS (subs y fuentes)
    # y así el filtergraph no lleva paths Windows con espacios/acentos.
    result = subprocess.run(
        cmd, capture_output=True, text=True, timeout=timeout_s,
        cwd=str(output_path.parent),
    )
    if result.returncode != 0:
        err_txt = (result.stderr or result.stdout or "<sin stderr>")
        raise RuntimeError(
            f"FFmpeg assemble failed (exit {result.returncode}):\n{err_txt[-1500:]}"
        )

    if log:
        log.info(
            "ffmpeg_assemble_done",
            extra={
                "output": str(output_path),
                "size_mb": output_path.stat().st_size / (1024 * 1024),
            },
        )
    return output_path


def _ffmpeg_escape_path(path: Path) -> str:
    """Normaliza path para drawtext fontfile= en filter_complex (Windows-safe)."""
    p = str(path).replace("\\", "/")
    return p.replace(":", r"\:").replace("'", r"\'")


def _escape_text(text: str) -> str:
    """Escape para drawtext text= argument."""
    safe = text.replace("\\", r"\\")
    safe = safe.replace("'", r"\\\'")
    safe = safe.replace(":", r"\:")
    return f"'{safe}'"
