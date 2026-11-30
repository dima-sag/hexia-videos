"""Segunda mirada a las fotos APTAS de un local con un modelo de visión LOCAL (Ollama, en la gráfica), 10-nov-2026.

La criba mecánica (fotos_maps.clasificar + fotos_contenido) dio por buenas en Casa Pepe una terraza con mesas vacías
delante y dos camareros reconocibles detrás de una vitrina: dos cosas que el autor rechaza. Probado gemma4:12b-it-qat con
9 fotos (~6 s por foto, 11 GB de gráfica): ACIERTA en qué se ve (una frase), el texto que se lee (rótulos, carteles,
cartas con precios), si hay caras reconocibles y si hay mesas vacías en primer plano; FALLA en los nombres de los
platos («patatas bravas con queso» por unos huevos rotos con morcilla), en la nota de «apetece» (8 a todo), en el tipo
de foto y en «personas: fondo». Por eso la ficha solo guarda lo que acierta:

    {que_se_ve, texto_legible, caras_reconocibles, mesas_vacias_en_primer_plano}

`fichas(fotos, dir_cache)` mira cada foto (las aptas: lo decide quien llama), cachea en `_vlm.json` junto a las fotos
(clave: archivo + modelo + VERSION de la pregunta) y, al acabar, descarga el modelo de la gráfica (keep_alive 0) para
no dejar 11 GB ocupados mientras se renderiza. Si Ollama no responde o el modelo no está: un aviso de una línea y {}.
Nunca para nada. Los nombres de platos que pueda poner en `que_se_ve` NO son fiables.
"""
from __future__ import annotations

import base64
import io
import json
import os
import threading
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

OLLAMA = os.environ.get("OLLAMA_HOST_URL", "http://127.0.0.1:11434")
MODELO = os.environ.get("FOTOS_VLM_MODELO", "gemma4:12b-it-qat")
VERSION = "2026-11-10b"          # cambia si cambian PREGUNTA o ESQUEMA: rehace la caché
LADO = 1024                      # lado largo de la imagen que se manda
TIMEOUT = 180
CACHE = "_vlm.json"

ESQUEMA = {
    "type": "object",
    "properties": {
        "que_se_ve": {"type": "string"},
        "texto_legible": {"type": "string"},
        "caras_reconocibles": {"type": "boolean"},
        "mesas_vacias_en_primer_plano": {"type": "boolean"},
    },
    "required": ["que_se_ve", "texto_legible", "caras_reconocibles", "mesas_vacias_en_primer_plano"],
}
PREGUNTA = (   # 10-nov-2026 «b»: con «si delante hay mesas o sillas vacías» marcaba también jarras en la barra (Casa Pepe)
    "Eres el editor de fotos de un vídeo corto sobre un bar o restaurante. Mira esta foto de Google Maps y rellena la "
    "ficha en español, solo con lo que SE VE (no inventes). «que_se_ve»: una frase corta. «texto_legible»: el texto que "
    "se lee (rótulos, carteles, cartas, pizarras, jarras), o vacío. «caras_reconocibles»: true si se distingue la cara "
    "de alguien. «mesas_vacias_en_primer_plano»: true solo si lo principal de la foto son mesas o sillas de clientes "
    "vacías, sin nadie y sin comida (una sala o una terraza vacía); una barra, un mostrador o una mesa con un plato o "
    "una bebida delante NO cuentan.")


def _jpg_b64(ruta: Path, lado: int = LADO) -> str:
    from PIL import Image
    with Image.open(ruta) as im:
        im = im.convert("RGB")
        im.thumbnail((lado, lado))
        b = io.BytesIO()
        im.save(b, "JPEG", quality=88)
    return base64.b64encode(b.getvalue()).decode()


def _post(ruta: str, cuerpo: dict, timeout: int = TIMEOUT) -> dict:
    req = urllib.request.Request(OLLAMA + ruta, data=json.dumps(cuerpo).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def disponible(modelo: str = MODELO) -> str | None:
    """None si Ollama responde y tiene el modelo; si no, el motivo (una línea)."""
    try:
        with urllib.request.urlopen(OLLAMA + "/api/tags", timeout=5) as r:
            nombres = {m.get("name") for m in json.loads(r.read()).get("models", [])}
    except (OSError, ValueError) as e:
        return f"Ollama no responde en {OLLAMA} ({str(e)[:60]})"
    if modelo not in nombres:
        return f"Ollama no tiene el modelo {modelo}"
    return None


def preguntar(ruta: Path | str, modelo: str = MODELO, keep_alive: str | int = "2m") -> dict:
    """Ficha de una foto (lanza si Ollama falla o el JSON no cuadra con el esquema)."""
    d = _post("/api/chat", {"model": modelo, "stream": False, "think": False, "format": ESQUEMA,
                            "keep_alive": keep_alive, "options": {"temperature": 0},
                            "messages": [{"role": "user", "content": PREGUNTA, "images": [_jpg_b64(Path(ruta))]}]})
    f = json.loads(d["message"]["content"])
    una = lambda x: " / ".join(t.strip() for t in str(x or "").splitlines() if t.strip())   # noqa: E731 — una línea
    return {"que_se_ve": una(f.get("que_se_ve")),
            "texto_legible": una(f.get("texto_legible")),
            "caras_reconocibles": bool(f.get("caras_reconocibles")),
            "mesas_vacias_en_primer_plano": bool(f.get("mesas_vacias_en_primer_plano"))}


def descargar_modelo(modelo: str = MODELO) -> None:
    """Saca el modelo de la gráfica ya (keep_alive 0)."""
    try:
        _post("/api/generate", {"model": modelo, "keep_alive": 0}, timeout=30)
    except (OSError, ValueError):
        pass


def _clave(ruta: Path | str, modelo: str) -> str:
    return f"{Path(ruta).name}|{modelo}|{VERSION}"


def cargar_cache(dir_cache: Path) -> dict:
    p = Path(dir_cache) / CACHE
    try:
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    except (OSError, ValueError):
        return {}


def ficha_de(ruta: Path | str, cache: dict, modelo: str = MODELO) -> dict | None:
    """La ficha cacheada de una foto (o None)."""
    return cache.get(_clave(ruta, modelo))


class Fichador:
    """Fichas en segundo plano mientras sigue la criba (formats/local._fotos_nuevas): `pedir(ruta)` en cuanto una foto
    pasa, `terminar()` al final (espera, guarda la caché, descarga el modelo de la gráfica y vuelve {archivo: ficha}).
    Dos peticiones a la vez: con gemma4 12B, 2,8 s por foto en vez de 3,9 (10-nov-2026). Sin Ollama o sin el modelo:
    avisa una vez y solo devuelve lo que haya en caché."""

    def __init__(self, dir_cache: Path, *, modelo: str = MODELO, hilos: int = 2, log: Any = None,
                 avisar: Any = print) -> None:
        from concurrent.futures import ThreadPoolExecutor
        self.dir, self.modelo, self.log, self.avisar = Path(dir_cache), modelo, log, avisar
        self.cache = cargar_cache(self.dir)
        self.out: dict[str, dict] = {}
        self.futuros: dict[str, Any] = {}
        self.errores = 0
        self.motivo: str | None = None
        self.comprobado = False
        self.ex = ThreadPoolExecutor(max_workers=hilos)
        self.cerrojo = threading.Lock()      # pedir() se llama desde los hilos de descarga

    def _una(self, r: Path) -> dict | None:
        if self.errores >= 3:          # Ollama caído a mitad: no se insiste
            return None
        try:
            f = preguntar(r, self.modelo)
        except (OSError, ValueError, KeyError) as e:
            self.errores += 1
            if self.log:
                self.log.warning("fotos_vlm_error", extra={"archivo": r.name, "err": str(e)[:120]})
            if self.errores == 3:
                self.avisar(f"AVISO fichas de visión (Ollama) cortadas tras 3 fallos ({str(e)[:80]}); sigo sin el resto")
            return None
        f["modelo"], f["v"] = self.modelo, VERSION
        return f

    def pedir(self, ruta: Path | str) -> None:
        with self.cerrojo:
            self._pedir(Path(ruta))

    def _pedir(self, r: Path) -> None:
        if r.name in self.out or r.name in self.futuros:
            return
        f = ficha_de(r, self.cache, self.modelo)
        if f:
            self.out[r.name] = f
            return
        if not self.comprobado:
            self.comprobado, self.motivo = True, disponible(self.modelo)
            if self.motivo:
                self.avisar(f"AVISO fichas de visión (Ollama) no disponibles: {self.motivo}; sigo sin ellas")
        if self.motivo:
            return
        self.futuros[r.name] = self.ex.submit(self._una, r)

    def terminar(self) -> dict[str, dict]:
        try:
            for nombre, fut in self.futuros.items():
                f = fut.result()
                if f:
                    self.out[nombre] = f
                    self.cache[f"{nombre}|{self.modelo}|{VERSION}"] = f
        finally:
            self.ex.shutdown(wait=True)
            if self.futuros:
                descargar_modelo(self.modelo)
                self.dir.mkdir(parents=True, exist_ok=True)
                (self.dir / CACHE).write_text(json.dumps(self.cache, ensure_ascii=False, indent=1), encoding="utf-8")
            self.futuros = {}
        return self.out


def fichas(rutas: list[Path | str], dir_cache: Path, *, modelo: str = MODELO, log: Any = None,
           avisar: Any = print) -> dict[str, dict]:
    """{nombre de archivo: ficha} de las fotos dadas (las aptas). Usa y rellena la caché `_vlm.json` de `dir_cache`.
    Sin Ollama o sin el modelo: avisa en una línea y devuelve lo que haya en caché. Al acabar descarga el modelo."""
    fi = Fichador(dir_cache, modelo=modelo, log=log, avisar=avisar)
    for r in rutas:
        fi.pedir(r)
    return fi.terminar()


def al_dia(f: dict | None, modelo: str = MODELO) -> bool:
    """¿La ficha es de este modelo y de esta versión de la pregunta?"""
    return bool(f) and f.get("modelo") == modelo and f.get("v") == VERSION


def avisos(f: dict | None) -> list[str]:
    """Avisos de una ficha para quien elige (no paran nada)."""
    if not f:
        return []
    out = []
    if f.get("caras_reconocibles"):
        out.append("caras reconocibles")
    if f.get("mesas_vacias_en_primer_plano"):
        out.append("mesas vacías en primer plano")
    return out
