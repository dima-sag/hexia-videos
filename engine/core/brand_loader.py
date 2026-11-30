"""Carga la configuración completa de un brand desde sus YAML."""

from __future__ import annotations

from pathlib import Path

import yaml

from engine.core.paths import brands_root


def load_brand(brand_name: str) -> dict:
    """Carga y mergea todos los YAML de `brands/<brand_name>/config/`.

    El dict resultante tiene una key por cada archivo YAML (sin extensión).
    Por ejemplo, `brand.yaml` se expone como `config["brand"]`.

    Args:
        brand_name: slug del brand (nombre de la carpeta bajo `brands/`).

    Returns:
        dict con la config combinada. Estructura típica:
            {
              "brand": {...},
              "channels": {...},
              "monetization": {...},
              "platforms": {...},
              "policies": {...},
            }

    Raises:
        FileNotFoundError: si la carpeta `brands/<brand_name>/config/` no existe.
    """
    config_dir: Path = brands_root() / brand_name / "config"
    if not config_dir.is_dir():
        raise FileNotFoundError(
            f"No existe la carpeta de configuración del brand: {config_dir}"
        )

    merged: dict = {}
    for yaml_path in sorted(config_dir.glob("*.yaml")):
        with yaml_path.open("r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        merged[yaml_path.stem] = data

    if not merged:
        raise FileNotFoundError(
            f"La carpeta de configuración del brand existe pero está vacía: {config_dir}"
        )

    return merged
