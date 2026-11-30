"""Síntesis de voz con ElevenLabs API.

Función pública: `synthesize(text, voice_id, output_path, ...) -> Path`.

Validado en sesión inicial 2026-05-28 con voz Rafa (peninsular, social_media)
+ modelo eleven_v3. Sale en ~31s para 82 palabras, calidad muy buena.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import requests


DEFAULT_MODEL = "eleven_v3"
DEFAULT_OUTPUT_FORMAT = "mp3_44100_192"
DEFAULT_VOICE_SETTINGS: dict[str, Any] = {
    "stability": 0.45,
    "similarity_boost": 0.8,
    "style": 0.3,
    "use_speaker_boost": True,
}


class ElevenLabsError(RuntimeError):
    """Error específico de la API de ElevenLabs."""


def synthesize(
    text: str,
    voice_id: str,
    output_path: Path,
    *,
    model_id: str = DEFAULT_MODEL,
    output_format: str = DEFAULT_OUTPUT_FORMAT,
    voice_settings: dict[str, Any] | None = None,
    api_key: str | None = None,
    timeout_seconds: int = 120,
    language_code: str | None = None,
) -> Path:
    """Sintetiza voz con ElevenLabs y guarda como MP3.

    Args:
        text: texto a sintetizar. Adapta números a palabras antes (1.500 → mil quinientos).
        voice_id: ID de la voz en ElevenLabs (debe estar en tu library).
        output_path: ruta destino del .mp3. Se crean directorios si no existen.
        model_id: por defecto `eleven_v3` (más natural y más rápido que v2).
        output_format: `mp3_44100_192` recomendado para producción.
        voice_settings: dict con stability/similarity_boost/style/use_speaker_boost.
        api_key: si None, lee de ELEVENLABS_API_KEY.
        timeout_seconds: timeout de la request.

    Returns:
        Path al MP3 generado.

    Raises:
        ElevenLabsError: si la API responde no-200 o no hay key.
    """
    key = api_key or os.environ.get("ELEVENLABS_API_KEY")
    if not key:
        raise ElevenLabsError("ELEVENLABS_API_KEY no está definida")

    settings = {**DEFAULT_VOICE_SETTINGS, **(voice_settings or {})}

    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    params = {"output_format": output_format}
    headers = {
        "xi-api-key": key,
        "Content-Type": "application/json",
        "Accept": "audio/mpeg",
    }
    body = {
        "text": text,
        "model_id": model_id,
        "voice_settings": settings,
    }
    if language_code:   # ISO 639-1 («es»): lee todo en ese idioma, también las palabras extranjeras (26-nov-2026)
        body["language_code"] = language_code

    r = requests.post(url, params=params, headers=headers, json=body, timeout=timeout_seconds)
    if r.status_code != 200:
        raise ElevenLabsError(
            f"ElevenLabs API status {r.status_code}: {r.text[:300]}"
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(r.content)
    return output_path


def get_quota(api_key: str | None = None) -> dict[str, int]:
    """Devuelve {'used': X, 'limit': Y} del plan ElevenLabs actual.

    Raises:
        ElevenLabsError: si la request falla.
    """
    key = api_key or os.environ.get("ELEVENLABS_API_KEY")
    if not key:
        raise ElevenLabsError("ELEVENLABS_API_KEY no está definida")
    r = requests.get(
        "https://api.elevenlabs.io/v1/user/subscription",
        headers={"xi-api-key": key},
        timeout=10,
    )
    if r.status_code != 200:
        raise ElevenLabsError(f"Quota API status {r.status_code}")
    data = r.json()
    return {
        "used": int(data.get("character_count", 0)),
        "limit": int(data.get("character_limit", 0)),
    }
