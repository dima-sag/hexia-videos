"""Guarda la clave de ElevenLabs en .env sin que pase por el chat: la lee del PORTAPAPELES, la comprueba contra la API y
la escribe en la línea ELEVENLABS_API_KEY= de .env. Nunca la imprime entera (solo el principio y el final).

    scripts\\python-gpu.cmd scripts\\clave_elevenlabs.py            # Windows
    scripts/python-gpu scripts/clave_elevenlabs.py                  # Mac
    ... --comprobar                                                 # solo mira la que ya hay en .env

Antes: en https://elevenlabs.io/app/settings/api-keys → «Create API key» (permiso de Text to Speech y de Voices como
mínimo) → copiar. Luego se lanza esto, que la recoge del portapapeles.
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

import requests

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

RAIZ = Path(__file__).resolve().parents[1]
ENV = RAIZ / ".env"
API = "https://api.elevenlabs.io"


def _portapapeles() -> str:
    if sys.platform == "win32":
        orden = ["powershell", "-NoProfile", "-Command", "Get-Clipboard -Raw"]
    elif sys.platform == "darwin":
        orden = ["pbpaste"]
    else:
        orden = ["xclip", "-selection", "clipboard", "-o"]
    r = subprocess.run(orden, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=15)
    return (r.stdout or "").strip()


def _tapada(k: str) -> str:
    return f"{k[:5]}…{k[-4:]}" if len(k) > 12 else "…"


def comprobar(clave: str) -> tuple[bool, str]:
    """(vale, explicación). Una clave con permisos limitados puede no leer /v1/user: entonces se prueba /v1/voices."""
    h = {"xi-api-key": clave}
    try:
        r = requests.get(f"{API}/v1/user/subscription", headers=h, timeout=20)
    except requests.RequestException as e:
        return False, f"no hay conexión con ElevenLabs ({e.__class__.__name__})"
    if r.status_code == 200:
        d = r.json()
        usados, limite = d.get("character_count", 0), d.get("character_limit", 0)
        return True, (f"plan «{d.get('tier', '?')}»: te quedan {max(limite - usados, 0):,} de {limite:,} créditos este mes"
                      .replace(",", "."))
    if r.status_code == 401 and "invalid" in r.text.lower():
        return False, "ElevenLabs dice que la clave no es válida (¿la copiaste entera?)"
    v = requests.get(f"{API}/v1/voices", headers=h, timeout=20)
    if v.status_code == 200:
        return True, "la clave vale (no tiene permiso para ver tu plan, no pasa nada)"
    return False, f"ElevenLabs responde {v.status_code}: revisa que la clave tenga permiso de Text to Speech y Voices"


def guardar(clave: str) -> None:
    if not ENV.exists():
        ejemplo = RAIZ / ".env.example"
        ENV.write_text(ejemplo.read_text(encoding="utf-8") if ejemplo.exists() else "", encoding="utf-8")
    s = ENV.read_text(encoding="utf-8")
    linea = f"ELEVENLABS_API_KEY={clave}"
    if re.search(r"(?m)^ELEVENLABS_API_KEY=.*$", s):
        s = re.sub(r"(?m)^ELEVENLABS_API_KEY=.*$", lambda _m: linea, s)
    else:
        s = s.rstrip("\n") + "\n" + linea + "\n"
    ENV.write_text(s, encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--comprobar", action="store_true", help="solo comprueba la clave que ya hay en .env")
    a = ap.parse_args()
    if a.comprobar:
        from dotenv import dotenv_values
        clave = (dotenv_values(ENV).get("ELEVENLABS_API_KEY") if ENV.exists() else "") or os.environ.get("ELEVENLABS_API_KEY", "")
        if not clave:
            print("NO: no hay clave de ElevenLabs en .env")
            return 1
        ok, txt = comprobar(clave)
        print(("OK: " if ok else "NO: ") + txt)
        return 0 if ok else 1
    clave = _portapapeles()
    if not re.fullmatch(r"sk_[A-Za-z0-9]{20,}", clave):
        print("NO: en el portapapeles no hay una clave de ElevenLabs (empieza por «sk_»). Cópiala otra vez en "
              "https://elevenlabs.io/app/settings/api-keys y vuelve a lanzarme.")
        return 1
    ok, txt = comprobar(clave)
    if not ok:
        print(f"NO: {txt}. No la he guardado.")
        return 1
    guardar(clave)
    print(f"OK: clave {_tapada(clave)} guardada en .env; {txt}. Ya puedes borrarla del portapapeles (copia cualquier otra cosa).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
