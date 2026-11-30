"""Música de fondo de una pieza (`musica:` en el spec) y su crédito cuando la licencia lo pide (CC BY).

    musica: {archivo: brands/<marca>/musica/x.mp3}       # una pista fija
    musica: {carpeta: brands/<marca>/musica, tono: tension}
                                                         # música propia POR TONO (27-oct-2026): una de las pistas
                                                         # `<tono>_N.mp3` de la carpeta Y sus subcarpetas, fija por pieza
                                                         # (elegida por su id). Si no hay ninguna de ese tono, como sin `tono`
    musica: {carpeta: brands/<marca>/musica}             # música propia de la marca (scripts/generar_musica.py): una
                                                         # pista fija por pieza, elegida por su id, solo de esa carpeta
    musica: {mood: chill}                                # biblioteca brands/_shared/music/<mood> (CC BY, con crédito)

El tono es el nombre de la pista sin el `_N`: tension, misterio, solemne, emotivo, epica, calma, cuenta, lofi, noche,
navidad, invierno, otono, cinematica… y los de cada marca (castizo, travieso, andino…). El catálogo de cada marca está en
scripts/generar_musica.py. Se escribe con o sin tildes ni eñes (`tensión` = `tension`, `otoño` = `otono`). Para que
busque en todas, la carpeta es la raíz de la marca (`brands/<marca>/musica`), no la de la mascota.
Sin `tono` todo sigue como antes: las pistas que llevan `"solo_con_tono": true` en su .json (las generadas desde el
27-oct-2026) no entran en ese reparto por id, así las piezas que ya existían conservan su pista.
Antes vivía en formats/infografia.py (que la sigue importando).
"""
from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

from engine.core.paths import repo_root


def _sin_tildes(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", str(texto).strip().lower()) if not unicodedata.combining(c))


def _solo_con_tono(pista: Path) -> bool:
    """La pista solo sale pedida por su tono (marca `solo_con_tono` en su .json, scripts/generar_musica.py)."""
    meta = pista.with_suffix(".json")
    try:
        return bool(json.loads(meta.read_text(encoding="utf-8")).get("solo_con_tono")) if meta.exists() else False
    except (OSError, ValueError):
        return False


def _por_id(pistas: list[Path], vid: str) -> Path | None:
    return pistas[sum(map(ord, vid)) % len(pistas)] if pistas else None


def _musica(spec: dict) -> Path | None:
    if spec.get("musica") is False:   # sin música (tipo `actualidad` con víctimas, 28-oct-2026): solo voz
        return None
    m = spec.get("musica") or {}
    if m.get("archivo"):
        return repo_root() / m["archivo"]
    # `carpeta`: música propia de la marca (Eleven Music, sin crédito; scripts/generar_musica.py)
    base = repo_root() / m["carpeta"] if m.get("carpeta") else repo_root() / "brands" / "_shared" / "music" / m.get("mood", "chill")
    if m.get("tono"):
        patron = re.compile(rf"{re.escape(_sin_tildes(m['tono']))}_\d+")
        de_tono = sorted((p for p in base.rglob("*.mp3") if patron.fullmatch(p.stem.lower())),
                         key=lambda p: p.relative_to(base).as_posix())
        if de_tono:
            return _por_id(de_tono, spec["id"])
    pistas = sorted(base.glob("*.mp3"))
    return _por_id([p for p in pistas if not _solo_con_tono(p)] or pistas, spec["id"])


def volumen(spec: dict, pista: Path | None) -> float | None:
    """Volumen de la música en la mezcla si alguien lo fija: `musica: {volumen: 0.4}` en la pieza o `"volumen"` en el
    .json de la pista (19-nov-2026: cada pista lleva el suyo para que todas suenen igual de fuertes bajo la voz
    de una persona, más bajas que con las mascotas). Sin ninguno, None: el de siempre del formato (0,6 en los cortos)."""
    m = spec.get("musica") if isinstance(spec.get("musica"), dict) else {}
    if m.get("volumen") is not None:
        return float(m["volumen"])
    meta = pista.with_suffix(".json") if pista else None
    try:
        v = json.loads(meta.read_text(encoding="utf-8")).get("volumen") if meta and meta.exists() else None
    except (OSError, ValueError):
        v = None
    return float(v) if v is not None else None


def credito_musica(musica: Path | None) -> str:
    """Crédito corto que exige CC BY: '🎵 «Título», Autor (fuente) · CC BY 4.0'.
    Si el .attribution.txt no sigue el formato de incompetech, se usa tal cual."""
    attr = musica.parent / (musica.stem + ".attribution.txt") if musica else None
    if not (attr and attr.exists()):
        return ""
    raw = attr.read_text(encoding="utf-8").strip()
    m = re.search(r'"(.+?)" by (.+?) \((.+?)\)\..*?Attribution (\d\.\d)', raw, re.S)
    return f"🎵 «{m.group(1)}», {m.group(2)} ({m.group(3)}) · CC BY {m.group(4)}" if m else raw
