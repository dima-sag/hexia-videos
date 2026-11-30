"""Música propia por marca con Eleven Music (instrumental, autorizada para uso comercial en redes; sin crédito).

Cada pista se genera una vez y queda en brands/<marca>/musica/<nombre>.mp3 (+ .json con el prompt). El nombre es
`<tono>_N`: las piezas la piden por el tono del vídeo con `musica: {carpeta: brands/<marca>/musica, tono: tension}`
(engine/production/musica.py: una de las `tension_N` de la carpeta y sus subcarpetas), o fija con `musica: {archivo: …}`.
Desde el 27-oct-2026 cada pista NUEVA se marca `"solo_con_tono": true` en su .json: no entra en el reparto por id de las
piezas sin `tono` (`musica: {carpeta: …}` a secas), que así conservan su pista de siempre.
uso:
    scripts\\python-gpu.cmd scripts\\generar_musica.py                 # genera las que falten del catálogo
    scripts\\python-gpu.cmd scripts\\generar_musica.py --solo una marca de finanzas/tension_1 madrid/navidad_1
    scripts\\python-gpu.cmd scripts\\generar_musica.py --rehacer mimarca/calma_1
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests
from dotenv import load_dotenv

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REPO = Path(__file__).resolve().parents[1]
MODELO = "music_v2_5"
SEGUNDOS = 50   # los vídeos duran 30-40 s; si alguno es más largo, la pista se repite en la mezcla

CATALOGO = {
    # marca -> {nombre de pista: prompt}. Pistas de ejemplo: cámbialas por las de tu marca (o pide a Claude que te
    # proponga prompts según el tono). Música divertida y constante desde el primer segundo, sin intro ni fundidos,
    # que no tape la voz y que empalme consigo misma (los vídeos van en bucle).
    "ejemplo": {
        "alegre_1": "Playful upbeat cartoon background music for a short social media video with an animated mascot: "
                    "plucky ukulele, whistled hook, handclaps, xylophone and bouncy bass. Cheerful and catchy, starts "
                    "right on the beat with no intro, steady around 118 BPM, constant energy, light enough to sit under "
                    "a voiceover, seamless loop, no vocals.",
    },
}


def generar(marca: str, nombre: str, prompt: str, clave: str) -> Path:
    for intento in range(8):   # el plan Creator admite 2 peticiones a la vez (y las voces de otra sesión cuentan)
        r = requests.post("https://api.elevenlabs.io/v1/music", params={"output_format": "mp3_44100_128"},
                          headers={"xi-api-key": clave, "Content-Type": "application/json"},
                          json={"prompt": prompt, "music_length_ms": SEGUNDOS * 1000, "model_id": MODELO,
                                "force_instrumental": True}, timeout=600)
        if r.status_code != 429 or intento == 7:
            break
        time.sleep(15)
    if r.status_code != 200:
        raise RuntimeError(f"{marca}/{nombre}: {r.status_code} {r.text[:300]}")
    carpeta = REPO / "brands" / marca / "musica"
    carpeta.mkdir(parents=True, exist_ok=True)
    dest = carpeta / f"{nombre}.mp3"          # nombre con subcarpeta («codi/travieso_1») = música de un formato
    dest.parent.mkdir(parents=True, exist_ok=True)
    meta = carpeta / f"{nombre}.json"
    # las de antes del 27-oct-2026 (sin la marca) siguen en el reparto por id al rehacerlas; las nuevas, solo por tono
    previo = json.loads(meta.read_text(encoding="utf-8")) if meta.exists() else None
    solo_con_tono = bool(previo.get("solo_con_tono")) if previo is not None else True
    dest.write_bytes(r.content)
    meta.write_text(json.dumps(
        {"generador": "ElevenLabs Eleven Music", "modelo": MODELO, "prompt": prompt, "segundos": SEGUNDOS,
         "fecha": dt.date.today().isoformat(), "tono": nombre.split("/")[-1].rsplit("_", 1)[0],
         "solo_con_tono": solo_con_tono,
         "licencia": "uso comercial en redes según los términos de Eleven Music; sin atribución"},
        ensure_ascii=False, indent=1), encoding="utf-8")
    return dest


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rehacer", nargs="*", default=[], help="marca/nombre")
    ap.add_argument("--solo", nargs="*", default=[], help="marca/nombre: solo estas (las que falten, o las de --rehacer)")
    a = ap.parse_args()
    load_dotenv(REPO / ".env", override=True)
    clave = os.environ.get("ELEVENLABS_API_KEY")
    if not clave:
        print("Falta ELEVENLABS_API_KEY en .env")
        return 1
    pendientes = [(marca, nombre, prompt) for marca, pistas in CATALOGO.items() for nombre, prompt in pistas.items()
                  if (not a.solo or f"{marca}/{nombre}" in a.solo)
                  and (not (REPO / "brands" / marca / "musica" / f"{nombre}.mp3").exists()
                       or f"{marca}/{nombre}" in a.rehacer)]

    def una(p):
        marca, nombre, prompt = p
        try:
            return f"ok {generar(marca, nombre, prompt, clave).relative_to(REPO).as_posix()}"
        except Exception as e:  # noqa: BLE001 (una que falla no tira las demás)
            return f"FALLO {marca}/{nombre}: {e}"
    with ThreadPoolExecutor(max_workers=2) as pool:    # el plan Creator admite 2 a la vez
        resultados = list(pool.map(una, pendientes))
    print("\n".join(resultados) or "nada que generar")
    return 1 if any(r.startswith("FALLO") for r in resultados) else 0


if __name__ == "__main__":
    raise SystemExit(main())
