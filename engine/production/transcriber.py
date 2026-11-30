"""Transcripción de audio con timestamps a nivel de palabra (faster-whisper).

Función pública: `transcribe(audio_path, language="es") -> list[Word]`.

Word = {"start": float, "end": float, "text": str, "probability": float}

Uso típico: tras sintetizar la voz con ElevenLabs, transcribimos ese mp3
para conocer cuándo se pronuncia cada palabra REAL en el audio. Eso
permite:
- Captions sincronizados word-by-word (estilo Captions.ai / CapCut)
- Realignment de overlays hero al momento exacto en que se dice el concepto

Modelo: "base" español (~150MB), buen balance velocidad/precisión.
Para producción más rápida: "tiny" (~75MB). Para mejor calidad: "small" (~250MB).
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any


DEFAULT_MODEL = "base"
DEFAULT_DEVICE = "cpu"
DEFAULT_COMPUTE_TYPE = "int8"  # CPU rápido


def en_gpu() -> dict[str, str]:
    """`device`/`compute_type` para la tarjeta si la hay (6-nov-2026, medido con b15: medium 46 s en CPU y 10 s en la
    5060 Ti, mismas 129 palabras e inicios a 4 ms de media); si no, CPU. Para medir vídeos (analizar_referencia.py), no
    para alinear la voz del render, que sigue en CPU: con `base` ahorraría 1 s y movía alguna palabra hasta 260 ms."""
    try:
        import ctranslate2
        if ctranslate2.get_cuda_device_count() > 0:
            return {"device": "cuda", "compute_type": "float16"}
    except Exception:  # noqa: BLE001
        pass
    return {"device": DEFAULT_DEVICE, "compute_type": DEFAULT_COMPUTE_TYPE}


@lru_cache(maxsize=2)
def _get_model(model_size: str, device: str, compute_type: str):
    """Cachea el modelo cargado en memoria para no recargarlo entre runs."""
    from faster_whisper import WhisperModel  # noqa: import-on-call (heavy)
    return WhisperModel(model_size, device=device, compute_type=compute_type)


def transcribe(
    audio_path: Path,
    *,
    language: str = "es",
    model_size: str = DEFAULT_MODEL,
    device: str = DEFAULT_DEVICE,
    compute_type: str = DEFAULT_COMPUTE_TYPE,
    log: Any = None,
) -> list[dict[str, Any]]:
    """Transcribe audio devolviendo lista de palabras con timestamps.

    Args:
        audio_path: ruta al .mp3 o .wav.
        language: código idioma ISO 639-1.
        model_size: tiny|base|small|medium|large. Default base.
        device: cpu|cuda. Default cpu (sin GPU NVIDIA configurada).
        compute_type: int8|float16|float32. int8 es rápido en CPU.
        log: logger opcional.

    Returns:
        Lista de dicts: {start: float, end: float, text: str, probability: float}
    """
    if log:
        log.info(
            "whisper_load_model",
            extra={"model": model_size, "device": device, "compute_type": compute_type},
        )
    model = _get_model(model_size, device, compute_type)

    if log:
        log.info("whisper_transcribe_start", extra={"audio": str(audio_path), "language": language})

    segments, info = model.transcribe(
        str(audio_path),
        language=language,
        word_timestamps=True,
        beam_size=5,
    )

    words: list[dict[str, Any]] = []
    for seg in segments:
        if not seg.words:
            continue
        for w in seg.words:
            words.append({
                "start": float(w.start),
                "end": float(w.end),
                "text": w.word.strip(),
                "probability": float(getattr(w, "probability", 1.0)),
            })

    if log:
        log.info(
            "whisper_transcribe_done",
            extra={
                "duration_audio_s": float(info.duration),
                "language_detected": info.language,
                "num_words": len(words),
            },
        )
    return words


def find_word_timestamp(
    words: list[dict[str, Any]],
    target: str,
    start_after: float = 0.0,
) -> dict[str, Any] | None:
    """Busca la primera ocurrencia de `target` (case-insensitive, alphanum-only)
    en `words` con start >= `start_after`.

    Para palabras de >=5 chars hace también substring match — esto compensa
    errores de transcripción Whisper donde junta palabras (ej. "Es Belchite"
    → "Esbelchite", o "destruyó" → "bestruyó"). Para palabras cortas (<5) solo
    exacto, para evitar falsos positivos ("es" en "este", "está", etc.).

    Args:
        words: output de transcribe().
        target: palabra a buscar (ej. "belchite", "multa").
        start_after: solo considerar palabras después de este timestamp.

    Returns:
        Dict del word match o None si no se encuentra.
    """
    needle = _normalize(target)
    if not needle:
        return None
    long_needle = len(needle) >= 5
    for w in words:
        if w["start"] < start_after:
            continue
        normalized = _normalize(w["text"])
        if normalized == needle:
            return w
        if long_needle and needle in normalized:
            return w
    return None


def _normalize(s: str) -> str:
    """Lowercase + sin tildes ni puntuación para comparar palabras."""
    import unicodedata
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return "".join(c for c in s.lower() if c.isalnum())
