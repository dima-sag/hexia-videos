"""Comprueba que el kit está listo para hacer vídeos y dice qué falta, en una tabla corta. No instala nada.

    scripts\\python-gpu.cmd scripts\\comprobar_kit.py        # Windows
    scripts/python-gpu scripts/comprobar_kit.py              # Mac

Mira: versión de Python, paquetes de requirements.txt, FFmpeg/FFprobe (si no están en el PATH pero sí donde los deja
winget o Homebrew, apunta la ruta en .env como FFMPEG_PATH/FFPROBE_PATH), Chromium de Playwright, clave de ElevenLabs
en .env (sin enseñarla) y la voz de la marca de ejemplo. Sale con 0 si está todo.
"""
from __future__ import annotations

import importlib.util
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

RAIZ = Path(__file__).resolve().parents[1]
ENV = RAIZ / ".env"
PAQUETES = {"dotenv": "python-dotenv", "yaml": "pyyaml", "requests": "requests", "numpy": "numpy", "PIL": "Pillow",
            "playwright": "playwright", "faster_whisper": "faster-whisper", "yt_dlp": "yt-dlp", "lxml": "lxml",
            "pymupdf": "pymupdf", "shapely": "shapely", "edge_tts": "edge-tts"}


def _env() -> dict[str, str]:
    if not ENV.exists():
        return {}
    out = {}
    for ln in ENV.read_text(encoding="utf-8").splitlines():
        m = re.match(r"\s*([A-Z0-9_]+)\s*=\s*(.*)$", ln)
        if m:
            out[m.group(1)] = m.group(2).strip().strip('"').strip("'")
    return out


def _pon_env(clave: str, valor: str) -> None:
    s = ENV.read_text(encoding="utf-8") if ENV.exists() else ""
    linea = f"{clave}={valor}"
    if re.search(rf"(?m)^#?\s*{clave}=.*$", s):
        s = re.sub(rf"(?m)^#?\s*{clave}=.*$", lambda _m: linea, s, count=1)
    else:
        s = s.rstrip("\n") + "\n" + linea + "\n"
    ENV.write_text(s, encoding="utf-8")


def _ffmpeg(env: dict[str, str]) -> tuple[bool, str]:
    for nombre in ("ffmpeg", "ffprobe"):
        clave = f"{nombre.upper()}_PATH"
        if env.get(clave) and Path(env[clave]).exists():
            continue
        if shutil.which(nombre):
            continue
        sitios = []
        if sys.platform == "win32":
            local = Path(os.environ.get("LOCALAPPDATA", ""))
            sitios += [local / "Microsoft/WinGet/Links" / f"{nombre}.exe"]
            sitios += sorted((local / "Microsoft/WinGet/Packages").glob(f"Gyan.FFmpeg*/*/bin/{nombre}.exe"))
        else:
            sitios += [Path("/opt/homebrew/bin") / nombre, Path("/usr/local/bin") / nombre]
        hallado = next((p for p in sitios if p.exists()), None)
        if not hallado:
            return False, f"falta {nombre} (Windows: winget install -e --id Gyan.FFmpeg · Mac: brew install ffmpeg)"
        _pon_env(clave, str(hallado))
    try:
        exe = _env().get("FFMPEG_PATH") or "ffmpeg"
        v = subprocess.run([exe, "-version"], capture_output=True, text=True, timeout=20).stdout.split("\n")[0]
        return True, v[:60]
    except Exception as e:  # noqa: BLE001
        return False, f"ffmpeg no arranca ({e.__class__.__name__})"


def _chromium() -> tuple[bool, str]:
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            ruta = Path(p.chromium.executable_path)
        return (True, "instalado") if ruta.exists() else (False, "falta: python -m playwright install chromium")
    except Exception as e:  # noqa: BLE001
        return False, f"falta Playwright o su Chromium ({str(e)[:80]})"


def main() -> int:
    filas = []
    py = sys.version_info
    filas.append(("Python", py[:2] in ((3, 11), (3, 12), (3, 13)), f"{py[0]}.{py[1]}.{py[2]} ({sys.executable})"))
    faltan = [pip for mod, pip in PAQUETES.items() if importlib.util.find_spec(mod) is None]
    filas.append(("Paquetes", not faltan, "todos" if not faltan else "faltan: " + ", ".join(faltan)))
    ok, txt = _ffmpeg(_env())
    filas.append(("FFmpeg", ok, txt))
    ok, txt = _chromium() if not faltan else (False, "antes, los paquetes")
    filas.append(("Chromium", ok, txt))
    creado = False
    if not ENV.exists() and (RAIZ / ".env.example").exists():   # sin clave también hace falta: marca la instalación hecha
        ENV.write_text((RAIZ / ".env.example").read_text(encoding="utf-8"), encoding="utf-8")
        creado = True
    env = _env()
    filas.append((".env", ENV.exists(), ("creado desde .env.example" if creado else "existe") if ENV.exists()
                  else "falta (copia .env.example como .env)"))
    clave = env.get("ELEVENLABS_API_KEY", "")
    # sin clave no es un fallo: el kit sigue con la voz gratuita de prueba (Edge; si no, la del sistema)
    filas.append(("Voz", True, "ElevenLabs (clave puesta; no se enseña)" if clave else
                  "sin clave de ElevenLabs: voz gratuita de prueba (Microsoft Edge). Para la buena: "
                  "scripts/clave_elevenlabs.py"))
    prod = RAIZ / "brands/ejemplo/config/production.yaml"
    voz = re.search(r'voice_id:\s*"?([A-Za-z0-9]{10,})', prod.read_text(encoding="utf-8")) if prod.exists() else None
    filas.append(("Voz de Pip", bool(voz), voz.group(1) if voz else "falta voice_id en brands/ejemplo/config/production.yaml"))
    ancho = max(len(f[0]) for f in filas)
    for nombre, ok, txt in filas:
        print(f"{'OK ' if ok else 'NO '} {nombre.ljust(ancho)}  {txt}")
    return 0 if all(f[1] for f in filas) else 1


if __name__ == "__main__":
    raise SystemExit(main())
