"""CLI de los formatos del motor de ESCENAS (vídeo HTML fotograma a fotograma).

El formato sale del nombre del spec:
    <id>.elige.yaml    → formats/elige_uno.py   (quiz "elige uno" con 4 fotos)
    <id>.ranking.yaml  → formats/ranking.py     (ranking con cuenta atrás, p. ej. pasaportes)
    <id>.lista.yaml    → formats/lista_fotos.py (un sitio por escena con foto a sangre, p. ej. multas, pueblos)
    <id>.meses.yaml    → formats/meses.py       (calendario mapa de calor destinos × meses)
    <id>.puentes.yaml  → formats/puentes.py     (año entero con zoom a cada puente)

    scripts\\python-gpu.cmd scripts\\run_escenas.py --spec brands/mimarca/reviews/pending_scripts/q01_x.elige.yaml

Publicar: scripts/publicar_infografia.py (lee el mismo <id>_publicar.json).
"""

from __future__ import annotations

import argparse
import importlib
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from dotenv import load_dotenv  # noqa: E402

load_dotenv(_REPO_ROOT / ".env", override=True)

from engine.core.logger import get_logger  # noqa: E402

FORMATOS = {"elige": "elige_uno", "ranking": "ranking", "lista": "lista_fotos", "meses": "meses", "puentes": "puentes",
            "explica": "explica"}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--brand", default="ejemplo")
    ap.add_argument("--solo-textos", action="store_true", help="regenera solo los textos de publicación (caption_texto)")
    a = ap.parse_args()
    spec_path = Path(a.spec) if Path(a.spec).is_absolute() else _REPO_ROOT / a.spec
    if a.solo_textos:
        from engine.production import escenas
        print(escenas.reescribir_textos(spec_path, a.brand))
        return 0
    tipo = spec_path.name.split(".")[-2]
    if tipo not in FORMATOS:
        print(f"formato desconocido '{tipo}' (conocidos: {', '.join(FORMATOS)})")
        return 2
    mod = importlib.import_module(f"engine.production.formats.{FORMATOS[tipo]}")
    out = mod.producir(spec_path, brand=a.brand, log=get_logger(f"production.{FORMATOS[tipo]}", brand=a.brand))
    print(f"OK -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
