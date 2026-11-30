"""Gestión de tipografías compartidas entre brands.

Función pública: `ensure_font(font_name) -> Path` (auto-descarga de Google Fonts).
El render de texto vive en assembler.py (drawtext/ASS) y html_render.py (HTML→PNG).
"""

from __future__ import annotations

import urllib.request
from pathlib import Path
from typing import Any



# Path donde guardar tipografías compartidas entre brands — anclado a la raíz
# del repo, NO al cwd del proceso (los subprocess de FFmpeg corren con otro cwd).
from engine.core.paths import repo_root

DEFAULT_FONTS_DIR = repo_root() / "brands" / "_shared" / "fonts"

# URLs de descarga directa desde el repo oficial de Google Fonts
FONT_URLS = {
    "Anton-Regular": "https://github.com/google/fonts/raw/main/ofl/anton/Anton-Regular.ttf",
    "Montserrat-Black": "https://github.com/google/fonts/raw/main/ofl/montserrat/static/Montserrat-Black.ttf",
    "Montserrat-ExtraBold": "https://github.com/google/fonts/raw/main/ofl/montserrat/static/Montserrat-ExtraBold.ttf",
    "BebasNeue-Regular": "https://github.com/google/fonts/raw/main/ofl/bebasneue/BebasNeue-Regular.ttf",
    # Serif editorial del formato compilación (el viral de 2023 usaba una serif fina)
    "DMSerifDisplay-Regular": "https://github.com/google/fonts/raw/main/ofl/dmserifdisplay/DMSerifDisplay-Regular.ttf",
}
ANTON_URL = FONT_URLS["Anton-Regular"]  # alias retro-compat


def ensure_font(font_name: str = "Montserrat-Black", url: str | None = None) -> Path:
    """Devuelve Path a la fuente. Auto-descarga desde Google Fonts si no existe.

    Args:
        font_name: nombre del archivo sin extensión. Si no se pasa url, debe estar
            en FONT_URLS.
        url: override de URL. Si None, usa FONT_URLS[font_name].
    """
    fonts_dir = DEFAULT_FONTS_DIR
    fonts_dir.mkdir(parents=True, exist_ok=True)
    font_path = fonts_dir / f"{font_name}.ttf"
    if not font_path.exists():
        download_url = url or FONT_URLS.get(font_name)
        if not download_url:
            raise FileNotFoundError(
                f"Fuente '{font_name}' no encontrada y sin URL de descarga"
            )
        urllib.request.urlretrieve(download_url, font_path)
    return font_path
