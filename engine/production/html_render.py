"""Render de HTML/CSS a PNG (transparente) vía Playwright/Chromium.

Helper común para que cualquier formato genere overlays/cards/miniaturas con
acabado de diseño real (gradientes, glassmorphism, Google Fonts, badges) en vez
de Pillow. Devuelve el PNG a tamaño exacto WxH.
"""

from __future__ import annotations

from pathlib import Path


def render_html_to_png(html: str, out_path: Path, width: int, height: int, scale: int = 2, transparent: bool = True) -> Path:
    """Renderiza un string HTML a PNG de tamaño width x height.

    `transparent`: True = fondo transparente (overlays/banners/cards). False = fondo
    opaco (miniaturas con imagen de fondo). `scale` = device_scale_factor (2 = retina).
    Lanza si Playwright/Chromium no está → el caller hace fallback.
    """
    from PIL import Image
    from playwright.sync_api import sync_playwright

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=scale)
        page.set_content(html, wait_until="networkidle")
        # Esperar a que las webfonts (Anton/Poppins) estén realmente cargadas antes
        # del screenshot (evita que un glyph use la fuente fallback a tamaño raro).
        try:
            page.evaluate("async () => { await document.fonts.ready; }")
        except Exception:
            pass
        page.wait_for_timeout(600)
        page.screenshot(path=str(out_path), omit_background=transparent)
        browser.close()

    img = Image.open(out_path)
    if img.size != (width, height):
        img.resize((width, height), Image.LANCZOS).save(out_path)
    return out_path


def hex_or_default(val, default: str) -> str:
    """Devuelve un color CSS (#RRGGBB). `val` puede ser '#RRGGBB' o None."""
    if not val:
        return default
    s = str(val)
    return s if s.startswith("#") else f"#{s}"


def esc_html(s) -> str:
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
