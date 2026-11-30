"""Subtítulos v2: chunks de 2-4 palabras + karaoke ASS con palabra activa.

Sustituye a los drawtext palabra-a-palabra del assembler v1 (una palabra suelta
en pantalla, function words solas, sin resaltado). Aquí:

- Las palabras se agrupan en "páginas" de 2-4 (estándar TikTok/CapCut 2026).
- Un chunk nunca termina en stopword ("EN", "EL", "DE" no quedan colgadas).
- La palabra ACTIVA se pinta en color accent del brand; el resto en blanco,
  todo con borde negro + sombra (legible sobre cualquier plano).
- Salida: archivo .ass que el assembler quema con el filtro `ass=` (libass),
  mismo FFmpeg de siempre — sin motores nuevos.

Funciones públicas:
    build_caption_chunks(words, ...) -> list[chunk]
    render_karaoke_ass(chunks, output_path, ...) -> Path
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

_STOPWORDS = {
    "de", "del", "y", "a", "e", "o", "u", "en", "con", "por", "para", "al",
    "el", "la", "los", "las", "un", "una", "unos", "unas", "lo", "le", "les",
    "que", "se", "su", "sus", "mi", "tu", "te", "me", "ni", "si", "es", "más",
}

_SENTENCE_END = re.compile(r"[.!?…]+[\"')]*$")


def _display(token: str) -> str:
    """Texto en pantalla: mayúsculas, sin puntuación colgante (mantiene € % y dígitos)."""
    return token.strip(".,!?¿¡:;\"'()[]«»…").upper()


def build_caption_chunks(
    words: list[dict[str, Any]],
    *,
    max_words: int = 4,
    max_chars: int = 18,
    max_gap_s: float = 0.55,
) -> list[dict[str, Any]]:
    """Agrupa palabras alineadas en chunks/páginas para el karaoke.

    Corta chunk en: fin de frase (.!?…), pausa larga en el audio, o al llegar
    a max_words/max_chars. Post-pass: una stopword nunca cierra un chunk (se
    pasa al siguiente).
    """
    clean = [
        {**w, "display": _display(w["text"])}
        for w in words
        if _display(w["text"])
    ]
    if not clean:
        return []

    chunks: list[list[dict[str, Any]]] = []
    cur: list[dict[str, Any]] = []

    def flush() -> None:
        if cur:
            chunks.append(cur.copy())
            cur.clear()

    for w in clean:
        if cur:
            gap = float(w["start"]) - float(cur[-1]["end"])
            chars = sum(len(x["display"]) for x in cur) + len(cur) - 1
            prev_sentence_end = bool(_SENTENCE_END.search(cur[-1]["text"]))
            if (
                prev_sentence_end
                or gap > max_gap_s
                or len(cur) >= max_words
                or chars + 1 + len(w["display"]) > max_chars
            ):
                flush()
        cur.append(w)
    flush()

    # Post-pass: mover stopwords que cierren chunk al principio del siguiente.
    for i in range(len(chunks) - 1):
        while (
            len(chunks[i]) > 1
            and chunks[i][-1]["display"].lower() in _STOPWORDS
            and len(chunks[i + 1]) < max_words + 1
        ):
            chunks[i + 1].insert(0, chunks[i].pop())

    out: list[dict[str, Any]] = []
    for ch in chunks:
        start = float(ch[0]["start"])
        end = float(ch[-1]["end"])
        out.append({"start": start, "end": end, "words": ch})
    if out:
        out[-1]["end"] += 0.25  # la última página respira un poco más
    return out


def _ass_color(hex_rgb: str) -> str:
    """'#FFD700' -> '&H00D7FF&' (ASS usa BBGGRR).

    OJO: nada de lstrip("0x") — lstrip quita CARACTERES del conjunto, no un
    prefijo: "000000".lstrip("0x") == "" y el negro acababa cayendo al
    fallback blanco (bug real: subtítulos con borde blanco ilegibles)."""
    h = (hex_rgb or "").strip()
    if h.lower().startswith("0x"):
        h = h[2:]
    h = h.removeprefix("#")
    if len(h) != 6:
        h = "FFFFFF"
    rr, gg, bb = h[0:2], h[2:4], h[4:6]
    return f"&H{bb}{gg}{rr}&".upper()


def _ass_time(s: float) -> str:
    s = max(0.0, s)
    h = int(s // 3600)
    m = int((s % 3600) // 60)
    sec = s % 60
    return f"{h}:{m:02d}:{sec:05.2f}"


def _font_family_name(font_path: Path) -> str:
    try:
        from PIL import ImageFont
        return ImageFont.truetype(str(font_path), 20).getname()[0]
    except Exception:
        return font_path.stem.split("-")[0]


def render_karaoke_ass(
    chunks: list[dict[str, Any]],
    output_path: Path,
    *,
    play_w: int,
    play_h: int,
    font_path: Path,
    font_size: int | None = None,
    color_text: str = "#FFFFFF",
    color_active: str = "#FFD700",
    color_outline: str = "#000000",
    margin_v_ratio: float = 0.26,
    outline_px: int | None = None,
    shadow_px: int | None = None,
) -> Path:
    """Genera el .ass karaoke: un Dialogue por PALABRA activa, mostrando el
    chunk completo con la activa en color accent. Eventos contiguos con el
    mismo texto base = cero parpadeo.

    Estilo (feedback el autor 23-jul, 2ª ronda): SIN banda de fondo — "parece
    spam". Solo letras: blanco con borde negro grueso + sombra (la activa en
    accent). La legibilidad la da el borde (el problema original era un bug
    que pintaba el borde BLANCO, no la falta de banda)."""
    fs = font_size or max(48, int(play_h * 0.046))
    outline = outline_px if outline_px is not None else max(4, int(fs * 0.07))
    shadow = shadow_px if shadow_px is not None else max(2, int(fs * 0.035))
    margin_v = int(play_h * margin_v_ratio)
    family = _font_family_name(font_path)

    c_text = _ass_color(color_text)
    c_active = _ass_color(color_active)
    c_out = _ass_color(color_outline)

    header = (
        "[Script Info]\n"
        "ScriptType: v4.00+\n"
        f"PlayResX: {play_w}\n"
        f"PlayResY: {play_h}\n"
        "WrapStyle: 2\n"
        "ScaledBorderAndShadow: yes\n"
        "\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, "
        "OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, "
        "ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding\n"
        f"Style: Caps,{family},{fs},{_style_colour(c_text)},{_style_colour(c_text)},"
        f"{_style_colour(c_out)},&H80000000,0,0,0,0,100,100,1,0,1,{outline},{shadow},"
        f"2,40,40,{margin_v},1\n"
        "\n"
        "[Events]\n"
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Text\n"
    )

    events: list[str] = []
    for ch in chunks:
        words = ch["words"]
        n = len(words)
        # Solo texto karaoke (activa en accent, resto blanco con borde negro)
        for i, w in enumerate(words):
            ev_start = float(w["start"]) if i > 0 else float(ch["start"])
            ev_end = float(words[i + 1]["start"]) if i + 1 < n else float(ch["end"])
            if ev_end - ev_start < 0.02:
                continue
            parts = []
            for j, x in enumerate(words):
                txt = _escape_ass(x["display"])
                if j == i:
                    parts.append(f"{{\\c{c_active}}}{txt}{{\\c{c_text}}}")
                else:
                    parts.append(txt)
            events.append(
                f"Dialogue: 1,{_ass_time(ev_start)},{_ass_time(ev_end)},Caps,,0,0,0,"
                + " ".join(parts)
            )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(header + "\n".join(events) + "\n", encoding="utf-8-sig")
    return output_path


def _style_colour(override_colour: str) -> str:
    """'&HBBGGRR&' (formato override) -> '&H00BBGGRR' (formato Style, alpha 00)."""
    core = override_colour.strip("&").lstrip("H")
    return f"&H00{core}"


def _escape_ass(text: str) -> str:
    return text.replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}")
