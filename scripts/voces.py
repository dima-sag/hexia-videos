"""Elegir la voz de la marca: escuchar voces y dejar fijada la elegida. Sin enseñar ni pedir claves.

Voz gratuita (Microsoft Edge; la que suena si no hay clave de ElevenLabs):
    scripts\\python-gpu.cmd scripts\\voces.py edge lista [--idioma es-MX]       # voces en español (o de un país)
    scripts\\python-gpu.cmd scripts\\voces.py edge muestra <voz> "texto" [--tono +10Hz] [--ritmo +5%]
    scripts\\python-gpu.cmd scripts\\voces.py edge fija <voz> [--tono +10Hz] [--ritmo +5%]   # la deja en .env
    scripts\\python-gpu.cmd scripts\\voces.py edge actual

ElevenLabs (con la clave en .env; cada muestra gasta créditos, unos 100 por frase):
    scripts\\python-gpu.cmd scripts\\voces.py eleven lista                      # las voces de tu cuenta (Voices)
    scripts\\python-gpu.cmd scripts\\voces.py eleven muestra <voice_id> "texto" [--modelo eleven_v3]

Las muestras quedan en salida/voces_prueba/ (fuera de git). En Mac, `scripts/python-gpu` en vez de
`scripts\\python-gpu.cmd`. La voz de ElevenLabs de la marca va en `brands/<marca>/config/production.yaml` (`voice:`).
"""
from __future__ import annotations

import argparse
import asyncio
import os
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
ENV = RAIZ / ".env"
SALIDA = RAIZ / "salida" / "voces_prueba"
CLAVES_EDGE = ("CE_VOZ_EDGE", "CE_VOZ_EDGE_TONO", "CE_VOZ_EDGE_RITMO")


def _env() -> dict[str, str]:
    from dotenv import dotenv_values
    return {k: v or "" for k, v in dotenv_values(ENV).items()} if ENV.exists() else {}


def _escribe_env(valores: dict[str, str]) -> None:
    """Cambia (o añade) solo esas líneas de .env; el resto, tal cual. Nunca lo imprime."""
    if not ENV.exists():
        ejemplo = RAIZ / ".env.example"
        ENV.write_text(ejemplo.read_text(encoding="utf-8") if ejemplo.exists() else "", encoding="utf-8")
    s = ENV.read_text(encoding="utf-8")
    for k, v in valores.items():
        linea = f"{k}={v}"
        if re.search(rf"(?m)^#?\s*{k}=.*$", s):
            s = re.sub(rf"(?m)^#?\s*{k}=.*$", lambda _m, li=linea: li, s, count=1)
        else:
            s = s.rstrip("\n") + "\n" + linea + "\n"
    ENV.write_text(s, encoding="utf-8")


def _nombre_archivo(*partes: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]+", "_", "_".join(p for p in partes if p)).strip("_")[:80] + ".mp3"


# ---------- Edge ----------

def edge_lista(idioma: str) -> int:
    import edge_tts
    voces = asyncio.run(edge_tts.list_voices())
    pref = idioma if "-" in idioma else f"{idioma}-"
    sel = sorted((v for v in voces if v["Locale"].startswith(pref)), key=lambda v: (v["Locale"], v["Gender"], v["ShortName"]))
    if not sel:
        print(f"No hay voces de Edge para «{idioma}» (prueba con es, es-ES, es-MX, es-AR, es-CO, es-US…).")
        return 1
    print(f"{len(sel)} voces ({idioma}). Mujer = Female, hombre = Male.")
    for v in sel:
        estilo = ", ".join((v.get("VoiceTag") or {}).get("VoicePersonalities") or [])
        print(f"  {v['ShortName']:<32} {v['Gender']:<7} {v['FriendlyName'].split(' - ')[-1]}" + (f" · {estilo}" if estilo else ""))
    return 0


def edge_muestra(voz: str, texto: str, tono: str, ritmo: str) -> int:
    import edge_tts
    SALIDA.mkdir(parents=True, exist_ok=True)
    dest = SALIDA / _nombre_archivo("edge", voz, tono, ritmo)
    asyncio.run(edge_tts.Communicate(texto, voz, rate=ritmo, pitch=tono).save(str(dest)))
    print(f"OK: {dest}")
    return 0


def edge_fija(voz: str, tono: str, ritmo: str) -> int:
    _escribe_env({"CE_VOZ_EDGE": voz, "CE_VOZ_EDGE_TONO": tono, "CE_VOZ_EDGE_RITMO": ritmo})
    print(f"OK: voz gratuita fijada en .env: {voz} (tono {tono}, ritmo {ritmo}). Vale para los vídeos sin clave de "
          "ElevenLabs; las frases ya hechas con otra voz se rehacen solas.")
    return 0


def edge_actual() -> int:
    from engine.production import voice
    e = _env()
    print(f"voz gratuita: {e.get('CE_VOZ_EDGE') or voice.EDGE_VOZ} · tono {e.get('CE_VOZ_EDGE_TONO') or voice.EDGE_TONO} "
          f"· ritmo {e.get('CE_VOZ_EDGE_RITMO') or voice.EDGE_RITMO}"
          + (" · hay clave de ElevenLabs: los vídeos usan ElevenLabs" if e.get("ELEVENLABS_API_KEY") else ""))
    return 0


# ---------- ElevenLabs ----------

def _clave() -> str:
    clave = _env().get("ELEVENLABS_API_KEY") or os.environ.get("ELEVENLABS_API_KEY", "")
    if not clave:
        raise SystemExit("NO: no hay clave de ElevenLabs en .env (scripts/clave_elevenlabs.py la guarda).")
    return clave


def eleven_lista() -> int:
    import requests
    r = requests.get("https://api.elevenlabs.io/v1/voices", headers={"xi-api-key": _clave()}, timeout=30)
    if r.status_code != 200:
        print(f"NO: ElevenLabs responde {r.status_code} (¿la clave tiene permiso de Voices?)")
        return 1
    voces = r.json().get("voices", [])
    print(f"{len(voces)} voces en tu cuenta (para más: elevenlabs.io → Voices → Explore → «Add to my voices»).")
    for v in sorted(voces, key=lambda v: (v.get("category") != "premade", v.get("name", ""))):
        et = v.get("labels") or {}
        desc = ", ".join(str(et[k]) for k in ("gender", "age", "accent", "descriptive", "use_case") if et.get(k))
        print(f"  {v['voice_id']}  {v.get('name', '?'):<28} {desc}")
    return 0


def eleven_muestra(voice_id: str, texto: str, modelo: str) -> int:
    from engine.production import voice
    SALIDA.mkdir(parents=True, exist_ok=True)
    dest = SALIDA / _nombre_archivo("eleven", voice_id, modelo)
    voice.synthesize(texto, voice_id, dest, model_id=modelo, api_key=_clave())
    print(f"OK: {dest}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    prov = ap.add_subparsers(dest="prov", required=True)
    e = prov.add_parser("edge").add_subparsers(dest="cmd", required=True)
    el = e.add_parser("lista")
    el.add_argument("--idioma", default="es")
    for nombre in ("muestra", "fija"):
        x = e.add_parser(nombre)
        x.add_argument("voz")
        if nombre == "muestra":
            x.add_argument("texto")
        x.add_argument("--tono", default="+0Hz", help="más aguda +10Hz, más grave -10Hz")
        x.add_argument("--ritmo", default="+0%", help="más rápida +10%%, más lenta -10%%")
    e.add_parser("actual")
    k = prov.add_parser("eleven").add_subparsers(dest="cmd", required=True)
    k.add_parser("lista")
    km = k.add_parser("muestra")
    km.add_argument("voice_id")
    km.add_argument("texto")
    km.add_argument("--modelo", default="eleven_v3")
    a = ap.parse_args()
    if a.prov == "edge":
        if a.cmd == "lista":
            return edge_lista(a.idioma)
        if a.cmd == "muestra":
            return edge_muestra(a.voz, a.texto, a.tono, a.ritmo)
        if a.cmd == "fija":
            return edge_fija(a.voz, a.tono, a.ritmo)
        return edge_actual()
    if a.cmd == "lista":
        return eleven_lista()
    return eleven_muestra(a.voice_id, a.texto, a.modelo)


if __name__ == "__main__":
    raise SystemExit(main())
