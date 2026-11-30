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


# --- Voz sin ElevenLabs (30-nov-2026, para los kits: que un alumno sin clave pueda hacer el vídeo igual) ------------
# Proveedor: `CE_VOZ=elevenlabs|edge|sistema` lo fuerza. Si no, ElevenLabs si hay ELEVENLABS_API_KEY; sin clave, la voz
# gratuita solo si VOZ_LIBRE_POR_DEFECTO (False aquí: en producción, sin clave el render falla en vez de sacar otra voz;
# el kit de alumnos lo pone a True al exportarse). «edge»: voces neuronales de Microsoft Edge (paquete edge-tts, sin
# cuenta ni clave, con internet; no oficial, para practicar). «sistema»: la voz del sistema operativo (sin internet,
# robótica), y el respaldo si Edge falla. Ninguna entiende las etiquetas de ElevenLabs ([excited]…): se quitan.
VOZ_LIBRE_POR_DEFECTO = True
EDGE_VOZ, EDGE_TONO, EDGE_RITMO = "es-ES-ElviraNeural", "+10Hz", "+0%"   # CE_VOZ_EDGE, CE_VOZ_EDGE_TONO, CE_VOZ_EDGE_RITMO
_avisado: set[str] = set()


def proveedor() -> str:
    """«elevenlabs», «edge» o «sistema»: quién pone la voz ahora (ver arriba)."""
    forzado = os.environ.get("CE_VOZ", "").strip().lower()
    if forzado in ("elevenlabs", "edge", "sistema"):
        return forzado
    if os.environ.get("ELEVENLABS_API_KEY") or not VOZ_LIBRE_POR_DEFECTO:
        return "elevenlabs"
    return "edge"


def firma_libre() -> str:
    """Lo que distingue una toma de voz gratuita en la caché («» con ElevenLabs: las claves de siempre no cambian)."""
    p = proveedor()
    if p == "elevenlabs":
        return ""
    if p == "edge":
        return (f"|edge:{os.environ.get('CE_VOZ_EDGE', EDGE_VOZ)}:{os.environ.get('CE_VOZ_EDGE_TONO', EDGE_TONO)}"
                f":{os.environ.get('CE_VOZ_EDGE_RITMO', EDGE_RITMO)}")
    return "|sistema"


def _sin_etiquetas(texto: str) -> str:
    import re
    return re.sub(r"\s{2,}", " ", re.sub(r"\[[^\]]*\]", "", texto)).strip()


def _a_mp3(origen: Path, destino: Path) -> None:
    import subprocess
    exe = os.environ.get("FFMPEG_PATH") or "ffmpeg"
    r = subprocess.run([exe, "-y", "-v", "error", "-i", str(origen), "-ar", "44100", "-b:a", "192k", str(destino)],
                       capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL)
    if r.returncode != 0:
        raise ElevenLabsError(f"FFmpeg no pudo pasar la voz a mp3: {(r.stderr or '')[-200:]}")


def _voz_edge(texto: str, destino: Path) -> None:
    import asyncio

    import edge_tts  # noqa: import-on-call (solo en los kits)

    async def _hablar() -> None:
        await edge_tts.Communicate(texto, os.environ.get("CE_VOZ_EDGE", EDGE_VOZ),
                                   rate=os.environ.get("CE_VOZ_EDGE_RITMO", EDGE_RITMO),
                                   pitch=os.environ.get("CE_VOZ_EDGE_TONO", EDGE_TONO)).save(str(destino))
    asyncio.run(_hablar())
    if not destino.exists() or destino.stat().st_size < 1000:
        raise ElevenLabsError("Edge no ha devuelto audio")


def _voz_sistema(texto: str, destino: Path) -> None:
    """La voz del sistema operativo en español si la hay (Windows: SAPI; Mac: say; Linux: espeak-ng)."""
    import subprocess
    import sys
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        crudo = Path(tmp) / ("voz.aiff" if sys.platform == "darwin" else "voz.wav")
        if sys.platform == "win32":
            ps = ("Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
                  "$v = $s.GetInstalledVoices() | Where-Object { $_.VoiceInfo.Culture.Name -like 'es-*' } | "
                  "Select-Object -First 1; if ($v) { $s.SelectVoice($v.VoiceInfo.Name) }; "
                  "$s.SetOutputToWaveFile($env:CE_VOZ_SALIDA); $s.Speak($env:CE_VOZ_TEXTO); $s.Dispose()")
            orden = ["powershell", "-NoProfile", "-Command", ps]
        elif sys.platform == "darwin":
            orden = ["say", "-v", os.environ.get("CE_VOZ_MAC", "Mónica"), "-o", str(crudo), texto]
        else:
            orden = ["espeak-ng", "-v", "es", "-w", str(crudo), texto]
        r = subprocess.run(orden, capture_output=True, text=True, timeout=180, stdin=subprocess.DEVNULL,
                           env={**os.environ, "CE_VOZ_TEXTO": texto, "CE_VOZ_SALIDA": str(crudo)})
        if r.returncode != 0 or not crudo.exists():
            raise ElevenLabsError(f"la voz del sistema no ha funcionado: {(r.stderr or r.stdout or '')[-200:]}")
        _a_mp3(crudo, destino)


def _voz_libre(texto: str, destino: Path, prov: str) -> Path:
    destino.parent.mkdir(parents=True, exist_ok=True)
    texto = _sin_etiquetas(texto)
    if prov not in _avisado:
        _avisado.add(prov)
        print(f"AVISO voz: sin ElevenLabs, voz gratuita de prueba ({'Microsoft Edge' if prov == 'edge' else 'del sistema'}); "
              "para practicar. Con tu clave en .env (ELEVENLABS_API_KEY) se usa ElevenLabs.")
    if prov == "edge":
        try:
            _voz_edge(texto, destino)
            return destino
        except Exception as e:  # noqa: BLE001  (sin internet, sin el paquete o Microsoft lo corta: la del sistema)
            if "sistema" not in _avisado:
                _avisado.add("sistema")
                print(f"AVISO voz: Edge no responde ({str(e)[:120]}); uso la voz del sistema")
    _voz_sistema(texto, destino)
    return destino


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
    prov = "elevenlabs" if api_key else proveedor()
    if prov != "elevenlabs":
        return _voz_libre(text, output_path, prov)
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
