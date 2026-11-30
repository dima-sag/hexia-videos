"""CLI del formato COMPARATIVA de precios entre países (minutos de trabajo con el salario mínimo).

    scripts\\python-gpu.cmd scripts\\run_comparativa.py render --spec brands/mimarca/reviews/pending_scripts/v01_x.comparativa.yaml
    scripts\\python-gpu.cmd scripts\\run_comparativa.py tabla  --spec …   # imprime los minutos calculados (para revisar datos)

Publicar: scripts/publicar_infografia.py (lee el mismo <id>_publicar.json).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from dotenv import load_dotenv  # noqa: E402

load_dotenv(_REPO_ROOT / ".env", override=True)

import yaml  # noqa: E402

from engine.core.logger import get_logger  # noqa: E402
from engine.production.formats import comparativa  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("render", "tabla"))
    ap.add_argument("--spec", required=True)
    ap.add_argument("--brand", default="ejemplo")
    a = ap.parse_args()
    spec_path = Path(a.spec) if Path(a.spec).is_absolute() else _REPO_ROOT / a.spec
    if a.cmd == "tabla":
        spec = yaml.safe_load(spec_path.read_text(encoding="utf-8"))
        paises = {p["cc"]: p for p in spec["paises"]}
        for p in spec["paises"]:
            print(f"{p['cc']}: salario/hora = {comparativa.fmt_local(p['salario_mes'] / comparativa.horas_mes(p), p)}"
                  f"  ({p['horas_semana']} h/sem)")
        items = {i["clave"]: i for i in spec["items"]}
        for clave, fila in comparativa.tabla(spec).items():
            print(f"{clave:10}", " | ".join(f"{cc} {comparativa.fmt_valor(m, items[clave]):>10}" for cc, m in fila.items()))
        return 0
    out = comparativa.producir(spec_path, brand=a.brand, log=get_logger("production.comparativa", brand=a.brand))
    print(f"OK -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
