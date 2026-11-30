"""CLI: produce un short de formato QUIZ desde un spec YAML.

Uso:
    python scripts/run_quiz.py --brand mimarca \
        --spec brands/mimarca/reviews/pending_scripts/05_quiz-paises.quiz.yaml

El spec YAML define el CONTENIDO (título, opciones, voz, fondo); el estilo
(colores, fuente, voz, export) sale del brand_config (config/production.yaml).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import yaml  # noqa: E402
from dotenv import load_dotenv  # noqa: E402

load_dotenv(_REPO_ROOT / ".env")

from engine.core.brand_loader import load_brand  # noqa: E402
from engine.core.logger import get_logger  # noqa: E402
from engine.core.paths import brand_data_path  # noqa: E402
from engine.production.formats import produce_quiz  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description="Produce un short de formato Quiz.")
    ap.add_argument("--brand", required=True)
    ap.add_argument("--spec", required=True, help="Ruta al .quiz.yaml")
    args = ap.parse_args()

    spec_path = Path(args.spec)
    if not spec_path.is_absolute():
        spec_path = _REPO_ROOT / spec_path
    spec = yaml.safe_load(spec_path.read_text(encoding="utf-8"))
    script_id = spec.get("script_id") or spec_path.stem.replace(".quiz", "")

    brand_cfg = load_brand(args.brand)
    log = get_logger("production.quiz", brand=args.brand)
    out_dir = brand_data_path(args.brand, "assets") / script_id

    print(f"Produciendo quiz '{script_id}'...")
    out = produce_quiz(brand_cfg, spec, out_dir, log=log)

    # Publish pack mínimo (caption para IG/TikTok/YT)
    pub = spec.get("publish", {})
    hashtags = pub.get("hashtags") or brand_cfg.get("production", {}).get("hashtags", [])
    publish_txt = out_dir / f"{script_id}_PUBLISH.txt"
    sep = "─" * 56
    lines = [
        "═" * 56, f"  {script_id}", "═" * 56, "",
        sep, "  YOUTUBE", sep, "",
        "[TÍTULO]", pub.get("title_yt", spec.get("title_lines", ["Quiz"])[0]), "",
        "[DESCRIPCIÓN]", pub.get("desc_yt", spec.get("voice_text", "")), "",
        " ".join(["#shorts"] + hashtags), "",
        sep, "  INSTAGRAM (caption)", sep, "",
        pub.get("caption_ig", spec.get("voice_text", "")), "",
        " ".join(hashtags), "",
        sep, "  TIKTOK (caption)", sep, "",
        pub.get("caption_tiktok", spec.get("voice_text", "")), "",
        " ".join(["#fyp", "#parati"] + hashtags),
    ]
    publish_txt.write_text("\n".join(lines), encoding="utf-8")

    print(f"DONE: {out}")
    print(f"Publish: {publish_txt}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
