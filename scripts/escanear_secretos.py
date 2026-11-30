"""Busca credenciales en lo que se va a commitear (o en un commit ya hecho) y sale con código 1 si encuentra alguna.

uso:
    scripts\\python-gpu.cmd scripts\\escanear_secretos.py            # cambios preparados (git add)
    scripts\\python-gpu.cmd scripts\\escanear_secretos.py HEAD       # un commit concreto

Ignora el base64 de las imágenes embebidas (data:...;base64,...): las capturas del BOE y las fotos de los SVG
generan coincidencias falsas (p. ej. «AKIA» o «EAA…» por azar). Tampoco mira el `tfs=` de las búsquedas de Google
Flights (de las ofertas de chollos), que es base64 y a veces empieza por «EAA». Nunca imprime el valor encontrado:
solo el archivo y el tipo de credencial.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REPO = Path(__file__).resolve().parents[1]
PATRONES = {
    "token de GitHub": re.compile(r"github_pat_[A-Za-z0-9_]{20,}|gh[pousr]_[A-Za-z0-9]{30,}"),
    # sin una letra o cifra delante: «ask-for-follow-…» de una URL no es una clave (1-nov-2026)
    "clave de OpenAI/Anthropic": re.compile(r"(?<![A-Za-z0-9])sk-(?:ant-|proj-)?[A-Za-z0-9_-]{20,}"),
    "clave de AWS": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "token de Instagram": re.compile(r"\bIGAA[A-Za-z0-9]{20,}"),
    "token de Meta/Facebook": re.compile(r"\bEAA[A-Za-z0-9]{20,}"),
    "token de Google OAuth": re.compile(r"\bya29\.[A-Za-z0-9_-]{20,}|\b1//0[A-Za-z0-9_-]{20,}"),
    "clave privada": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
}
BASE64 = re.compile(r"base64,[A-Za-z0-9+/=]{100,}")
GOOGLE_FLIGHTS = re.compile(r"(google\.[a-z.]+/travel/flights[^\s\"']*?[?&]tfs=)[A-Za-z0-9_-]+")


def _diff(commit: str | None) -> str:
    cmd = ["git", "-C", str(REPO)]
    cmd += ["show", commit, "--format=", "-U0", "--no-color"] if commit else ["diff", "--cached", "-U0", "--no-color"]
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", check=True).stdout


def escanear(commit: str | None = None) -> list[tuple[str, str]]:
    hallazgos: list[tuple[str, str]] = []
    archivo = "?"
    for linea in _diff(commit).splitlines():
        if linea.startswith("+++ "):
            archivo = linea[6:] if linea.startswith("+++ b/") else linea[4:]
            continue
        if not linea.startswith("+"):
            continue
        limpia = GOOGLE_FLIGHTS.sub(r"\1", BASE64.sub("base64,", linea))
        for nombre, patron in PATRONES.items():
            if patron.search(limpia):
                hallazgos.append((archivo, nombre))
    return hallazgos


def main() -> int:
    commit = sys.argv[1] if len(sys.argv) > 1 else None
    hallazgos = sorted(set(escanear(commit)))
    if not hallazgos:
        print("sin secretos")
        return 0
    print("SECRETO DETECTADO: no commitees esto")
    for archivo, nombre in hallazgos:
        print(f"  {archivo}: {nombre}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
