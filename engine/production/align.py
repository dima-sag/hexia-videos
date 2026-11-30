"""Forced alignment ligero: texto del GUION + timestamps del ASR.

El texto que se muestra en pantalla debe ser SIEMPRE el del guion (ortografía
correcta: "Frigiliana", "Rioja", "Cavalls"), nunca la transcripción libre de
Whisper (que quema erratas tipo "FRIJILIANA" en el vídeo). Whisper solo aporta
CUÁNDO se dice cada palabra; este módulo casa ambas fuentes palabra a palabra.

Función pública:
    align_script_words(script_text, asr_words) -> list[Word]
    Word = {"text": palabra original del guion, "start": float, "end": float}

Algoritmo: SequenceMatcher (difflib) sobre las palabras normalizadas (sin
tildes/puntuación). Los bloques `equal` mapean 1:1; los `replace` (errata del
ASR) reparten el tiempo del bloque proporcionalmente; las palabras del guion
que el ASR se comió se interpolan entre vecinos. Sin dependencias nuevas.
"""

from __future__ import annotations

import re
import unicodedata
from difflib import SequenceMatcher
from typing import Any


def _norm(w: str) -> str:
    s = unicodedata.normalize("NFKD", w)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return "".join(c for c in s.lower() if c.isalnum())


def tokenize_script(text: str) -> list[str]:
    """Tokens del guion conservando su forma original (tildes, puntuación pegada).

    Descarta tokens sin contenido alfanumérico (guiones sueltos, "—", etc.):
    no se pronuncian y romperían el mapeo temporal.
    """
    return [t for t in re.split(r"\s+", text.strip()) if t and _norm(t)]


def align_script_words(
    script_text: str,
    asr_words: list[dict[str, Any]],
    *,
    log: Any = None,
) -> list[dict[str, Any]]:
    """Asigna a cada palabra del guion su timestamp real en el audio."""
    tokens = tokenize_script(script_text)
    if not tokens or not asr_words:
        return []

    a = [_norm(t) for t in tokens]
    b = [_norm(w["text"]) for w in asr_words]
    sm = SequenceMatcher(a=a, b=b, autojunk=False)

    timed: list[dict[str, float] | None] = [None] * len(tokens)
    n_equal = 0
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                w = asr_words[j1 + k]
                timed[i1 + k] = {"start": float(w["start"]), "end": float(w["end"])}
            n_equal += i2 - i1
        elif tag == "replace" and (j2 - j1) > 0:
            # Errata/split del ASR: repartir el intervalo del bloque entre las
            # palabras del guion, proporcional a su longitud (mejor que uniforme
            # para casos "Camí de Cavalls" -> "camino cabalz").
            t0 = float(asr_words[j1]["start"])
            t1 = float(asr_words[j2 - 1]["end"])
            span = max(0.02, t1 - t0)
            lens = [max(1, len(a[i])) for i in range(i1, i2)]
            total_len = sum(lens)
            acc = 0.0
            for k, ln in enumerate(lens):
                fs = t0 + span * (acc / total_len)
                acc += ln
                fe = t0 + span * (acc / total_len)
                timed[i1 + k] = {"start": fs, "end": fe}
        # insert (palabra del guion que el ASR se comió): se interpola abajo.
        # delete (palabra ASR que no está en el guion): se ignora.

    _interpolate_gaps(timed, asr_words)
    _enforce_monotonic(timed)

    ratio = n_equal / len(tokens)
    if log:
        log.info(
            "script_asr_alignment",
            extra={
                "script_words": len(tokens),
                "asr_words": len(asr_words),
                "exact_ratio": round(ratio, 3),
            },
        )
        if ratio < 0.6:
            # Señal de guion y audio DESALINEADOS de verdad (¿mp3 de otra
            # versión del guion?). El vídeo saldrá, pero revisa.
            log.warning("script_asr_low_match", extra={"exact_ratio": round(ratio, 3)})

    return [
        {"text": tok, "start": t["start"], "end": t["end"]}
        for tok, t in zip(tokens, timed)
        if t is not None
    ]


def _interpolate_gaps(
    timed: list[dict[str, float] | None], asr_words: list[dict[str, Any]]
) -> None:
    """Rellena in-place las palabras sin timestamp repartiendo el hueco entre
    el vecino anterior y el siguiente con tiempo conocido."""
    n = len(timed)
    audio_start = float(asr_words[0]["start"])
    audio_end = float(asr_words[-1]["end"])
    i = 0
    while i < n:
        if timed[i] is not None:
            i += 1
            continue
        j = i
        while j < n and timed[j] is None:
            j += 1
        prev_end = timed[i - 1]["end"] if i > 0 else audio_start
        next_start = timed[j]["start"] if j < n else audio_end
        span = max(0.02, next_start - prev_end)
        count = j - i
        for k in range(count):
            timed[i + k] = {
                "start": prev_end + span * (k / count),
                "end": prev_end + span * ((k + 1) / count),
            }
        i = j


def _enforce_monotonic(timed: list[dict[str, float] | None]) -> None:
    """Tiempos estrictamente crecientes y sin solapes (necesario para karaoke)."""
    prev_end = 0.0
    for t in timed:
        if t is None:
            continue
        if t["start"] < prev_end:
            t["start"] = prev_end
        if t["end"] < t["start"] + 0.04:
            t["end"] = t["start"] + 0.04
        prev_end = t["end"]
