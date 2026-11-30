"""Centraliza el cálculo de rutas del repo con pathlib.

La raíz del repo se infiere a partir de la ubicación de este archivo:
    engine/core/paths.py  → repo_root() = <repo>/
"""

from __future__ import annotations

from pathlib import Path


def repo_root() -> Path:
    """Devuelve la raíz del repo (carpeta que contiene `engine/` y `brands/`)."""
    # engine/core/paths.py  →  parents[2] == repo root
    return Path(__file__).resolve().parents[2]


def brands_root() -> Path:
    """Devuelve la carpeta `brands/` del repo."""
    return repo_root() / "brands"


def brand_root(brand: str) -> Path:
    """Devuelve la carpeta del brand: `brands/<brand>/`."""
    return brands_root() / brand


def brand_data_path(brand: str, sub: str) -> Path:
    """Devuelve `brands/<brand>/data/<sub>/`, creándola si no existe.

    Args:
        brand: slug del brand.
        sub: subcarpeta dentro de `data/` (ej. "competitors", "ideas", "logs").

    Returns:
        Path a la carpeta. La carpeta se crea con `mkdir(parents=True, exist_ok=True)`.
    """
    path = brand_root(brand) / "data" / sub
    path.mkdir(parents=True, exist_ok=True)
    return path


def pieza_dir(brand: str, pieza_id: str) -> Path:
    """Carpeta de una pieza en la estructura nueva: `brands/<brand>/piezas/<id>/`
    (guion `pieza.yaml`, ilustraciones y, en `salida/`, todo lo renderizado)."""
    return brand_root(brand) / "piezas" / pieza_id


def salida_pieza(brand: str, pieza_id: str) -> Path:
    """Dónde van los vídeos, voces y textos de una pieza: `piezas/<id>/salida/` si la
    pieza ya está en la estructura nueva; si no (piezas antiguas), `data/assets/<id>/`."""
    nueva = pieza_dir(brand, pieza_id)
    destino = nueva / "salida" if nueva.exists() else brand_root(brand) / "data" / "assets" / pieza_id
    destino.mkdir(parents=True, exist_ok=True)
    return destino


def brand_review_path(brand: str, queue: str) -> Path:
    """Devuelve `brands/<brand>/reviews/<queue>/`, creándola si no existe.

    Args:
        brand: slug del brand.
        queue: cola de revisión (ej. "pending_ideas", "pending_scripts",
            "pending_videos").

    Returns:
        Path a la carpeta. La carpeta se crea con `mkdir(parents=True, exist_ok=True)`.
    """
    path = brand_root(brand) / "reviews" / queue
    path.mkdir(parents=True, exist_ok=True)
    return path
