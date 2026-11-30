"""Diseña voces nuevas con ElevenLabs (Voice Design) a partir de una descripción y guarda las muestras.

Cada llamada da ~3 candidatas que leen el mismo texto. Con --guardar las crea como voces de la cuenta
(«<nombre> A/B/C») y apunta sus ids en brands/<marca>/voces/voces.json para elegir de oído.
uso:
    scripts\\python-gpu.cmd scripts\\disenar_voz.py --marca mimarca --nombre Pip --descripcion "..." --texto "..." [--guardar]
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REPO = Path(__file__).resolve().parents[1]
API = "https://api.elevenlabs.io/v1"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--marca", required=True)
    ap.add_argument("--nombre", required=True)
    ap.add_argument("--descripcion", required=True)
    ap.add_argument("--texto", required=True, help="100-1000 caracteres: lo que leerán las candidatas")
    ap.add_argument("--modelo", default="eleven_ttv_v3")
    ap.add_argument("--guardar", action="store_true")
    a = ap.parse_args()
    load_dotenv(REPO / ".env", override=True)
    clave = os.environ.get("ELEVENLABS_API_KEY")
    if not clave:
        print("Falta ELEVENLABS_API_KEY en .env")
        return 1
    h = {"xi-api-key": clave, "Content-Type": "application/json"}
    r = requests.post(f"{API}/text-to-voice/design", headers=h, timeout=300,
                      json={"voice_description": a.descripcion, "model_id": a.modelo, "text": a.texto,
                            "guidance_scale": 5, "loudness": 0.5})
    if r.status_code != 200:
        print(f"design: {r.status_code} {r.text[:300]}")
        return 1
    destino = REPO / "brands" / a.marca / "voces"
    destino.mkdir(parents=True, exist_ok=True)
    registro_p = destino / "voces.json"
    registro = json.loads(registro_p.read_text(encoding="utf-8")) if registro_p.exists() else {}
    for i, pv in enumerate(r.json()["previews"]):
        letra = "ABCDEFG"[i]
        mp3 = destino / f"{a.nombre.lower()}_{letra}.mp3"
        mp3.write_bytes(base64.b64decode(pv["audio_base_64"]))
        fila = {"muestra": mp3.name, "duracion": round(pv.get("duration_secs") or 0, 1), "descripcion": a.descripcion}
        if a.guardar:
            g = requests.post(f"{API}/text-to-voice", headers=h, timeout=120,
                              json={"voice_name": f"{a.nombre} {letra}", "voice_description": a.descripcion,
                                    "generated_voice_id": pv["generated_voice_id"]})
            if g.status_code == 200:
                fila["voice_id"] = g.json().get("voice_id")
            else:
                fila["error"] = f"{g.status_code} {g.text[:150]}"
        registro[f"{a.nombre} {letra}"] = fila
        print(f"{a.nombre} {letra}: {mp3.name} ({fila['duracion']} s){' guardada' if fila.get('voice_id') else ''}")
    registro_p.write_text(json.dumps(registro, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
