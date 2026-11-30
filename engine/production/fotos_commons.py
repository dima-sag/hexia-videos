"""Fotos de lugares de Wikimedia Commons, solo de calidad contrastada.

Regla del autor: fotos top, nada de banco de imágenes cutre. Commons tiene dos
sellos que vota la comunidad de fotógrafos: **Featured pictures** (las mejores del
archivo) y **Quality images** (técnicamente impecables, revisadas a mano). Se busca
solo dentro de esas dos categorías, con licencia libre y con autor para el crédito.

Después cada foto pasa por un filtro local (como `fotos_maps`):
  - resolución: lado corto ≥ 1.400 px (el vídeo es 1080x1920 y se recorta en vertical);
  - gente: RT-DETR; fuera si alguien ocupa más del 2 % de la imagen (en paisajes,
    figuritas lejanas no molestan; caras y grupos sí);
  - OCR: marcas de agua, firmas y URLs → fuera;
  - SigLIP 2: nota estética (foto de viaje espectacular vs. foto plana).

Licencias: CC0, dominio público, CC BY y CC BY-SA (Commons no admite NC ni ND). El
crédito (autor + licencia) va en la descripción con `credito()`.
"""

from __future__ import annotations

import hashlib
import html
import re
import time
from functools import lru_cache
from pathlib import Path
from typing import Any

import requests

API = "https://commons.wikimedia.org/w/api.php"
# Wikimedia pide un User-Agent identificable (sin él limita o bloquea)
_UA = "content-engine/1.0 (https://ejemplo.com)"
CATEGORIAS = {
    "featured": "Featured_pictures_on_Wikimedia_Commons",
    "quality": "Quality_images",
    "todas": None,   # sin sello: solo para lugares sin fotos premiadas, y siempre revisadas a ojo
}
ANCHO_DESCARGA = 3840          # miniatura estándar de Commons; de un apaisado salen ≥2.000 px de alto
MIN_LADO = 1400
MAX_AREA_PERSONA = 0.02
_LICENCIA_OK = re.compile(r"^(cc0|public domain|pd|cc by(-sa)? \d)", re.I)
_MARCA_AGUA = re.compile(r"©|\(c\)|@|www\.|https?:|\.com\b|\.org\b|photo|foto", re.I)
_MONTAJE = re.compile(r"photo ?montage|composite|fotomontaje|digitally (added|combined)|shot separately", re.I)
_ESTETICA = ("a stunning award-winning professional travel photograph, beautiful light",
             "a dull amateur snapshot, flat light, boring composition")


def _limpia(txt: str | None) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", txt or ""))).strip()


_II = {"prop": "imageinfo", "iiprop": "url|size|extmetadata", "iiurlwidth": str(ANCHO_DESCARGA),
       "iiextmetadatafilter": "LicenseShortName|Artist|Credit|ImageDescription|DateTimeOriginal"}


def _ficha(p: dict, sello: str) -> dict[str, Any] | None:
    ii = (p.get("imageinfo") or [{}])[0]
    meta = ii.get("extmetadata") or {}
    lic = _limpia((meta.get("LicenseShortName") or {}).get("value"))
    if not _LICENCIA_OK.match(lic):
        return None
    return {
        "titulo": p["title"], "sello": sello,
        "url": ii.get("thumburl") or ii.get("url"), "pagina": ii.get("descriptionurl"),
        "ancho": ii.get("width"), "alto": ii.get("height"), "licencia": lic,
        "autor": _limpia((meta.get("Artist") or {}).get("value"))[:80] or "autor desconocido",
        "descripcion": _limpia((meta.get("ImageDescription") or {}).get("value"))[:200],
    }


def buscar(consulta: str, *, calidad: tuple[str, ...] = ("featured", "quality"), n: int = 40,
           en_titulo: bool = False, extra: str = "", timeout: int = 30) -> list[dict[str, Any]]:
    """Fotos de Commons para `consulta` dentro de las categorías de calidad, con URL de
    descarga, tamaño, licencia y autor. Las Featured primero. Con `en_titulo`, la
    consulta tiene que estar en el nombre del archivo (para lugares concretos: la
    búsqueda libre mezcla cosas sin relación, p. ej. "La Pelosa" → una polilla)."""
    out: dict[str, dict[str, Any]] = {}
    q = (f'intitle:"{consulta}"' if en_titulo else consulta) + (f" {extra}" if extra else "")
    for sello in calidad:
        params = {"action": "query", "format": "json", "formatversion": "2",
                  "generator": "search", "gsrnamespace": "6", "gsrlimit": str(min(n, 50)),
                  "gsrsearch": f'{q} filemime:image/jpeg' + (f' incategory:{CATEGORIAS[sello]}' if CATEGORIAS[sello] else ''),
                  **_II}
        r = requests.get(API, params=params, headers={"User-Agent": _UA}, timeout=timeout)
        r.raise_for_status()
        paginas = sorted((r.json().get("query") or {}).get("pages", []), key=lambda p: p.get("index", 0))
        for p in paginas:
            f = None if p["title"] in out else _ficha(p, sello)
            if f:
                out[p["title"]] = f
        time.sleep(0.5)
    return list(out.values())


def por_titulo(titulos: list[str], dest_dir: Path, *, timeout: int = 30) -> dict[str, dict[str, Any]]:
    """Fotos concretas (las que fija un spec) por su nombre "File:…": ficha + descarga.
    Devuelve {titulo: ficha con `archivo`}. Falla si alguna no existe o no es libre."""
    out: dict[str, dict[str, Any]] = {}
    for i in range(0, len(titulos), 40):
        params = {"action": "query", "format": "json", "formatversion": "2",
                  "titles": "|".join(titulos[i:i + 40]), **_II}
        r = requests.get(API, params=params, headers={"User-Agent": _UA}, timeout=timeout)
        r.raise_for_status()
        for p in (r.json().get("query") or {}).get("pages", []):
            f = _ficha(p, "fijada") if "imageinfo" in p else None
            if f:
                out[p["title"]] = f
    faltan = [t for t in titulos if t not in out]
    if faltan:
        raise ValueError(f"fotos de Commons no encontradas o sin licencia libre: {faltan}")
    return {f["titulo"]: f for f in descargar(list(out.values()), dest_dir)}


def descargar(fotos: list[dict[str, Any]], dest_dir: Path, *, timeout: int = 60) -> list[dict[str, Any]]:
    """Descarga cada foto (miniatura de 3.840 px o el original si es menor). Cachea
    por URL. Añade `archivo` a cada dict; las que fallan se quedan fuera."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    out = []
    for f in fotos:
        dest = dest_dir / (hashlib.md5(f["url"].encode()).hexdigest()[:16] + ".jpg")
        if not (dest.exists() and dest.stat().st_size > 4096):
            try:
                r = requests.get(f["url"], headers={"User-Agent": _UA}, timeout=timeout)
            except requests.RequestException:
                continue
            if r.status_code != 200 or not r.headers.get("content-type", "").startswith("image"):
                continue
            dest.write_bytes(r.content)
            time.sleep(0.3)
        out.append({**f, "archivo": str(dest)})
    return out


@lru_cache(maxsize=1)
def _detector():
    from engine.production.fotos_calidad import _detector as det
    return det()


def _personas(im) -> list[tuple[float, float]]:
    """(confianza, fracción del área de la imagen) de cada persona detectada."""
    import torch
    model, proc, device = _detector()
    inp = proc(images=im, return_tensors="pt").to(device)
    with torch.no_grad():
        res = proc.post_process_object_detection(model(**inp), target_sizes=[im.size[::-1]], threshold=0.45)[0]
    area = im.size[0] * im.size[1]
    return [(round(float(s), 2), round(float((b[2] - b[0]) * (b[3] - b[1]) / area), 4))
            for s, l, b in zip(res["scores"], res["labels"], res["boxes"])
            if model.config.id2label[int(l)] == "person"]


def clasificar(foto: dict[str, Any]) -> dict[str, Any]:
    """Veredicto de una foto descargada (mismas claves que `fotos_maps.clasificar`,
    así sirve `fotos_maps.hoja_contacto` para revisarlas a ojo)."""
    import numpy as np
    from PIL import Image

    from engine.production.fotos_calidad import _ocr, _siglip

    im = Image.open(foto["archivo"]).convert("RGB")
    w, h = im.size
    d = {**foto, "ancho_px": w, "alto_px": h, "tipo": foto.get("sello", "commons")}
    e = _siglip(im, list(_ESTETICA))
    d["estetica"] = round(float(e[0] - e[1]), 2)
    # En Featured hay grabados y pinturas (Hokusai sale buscando "Fuji"): solo fotos
    ilu = _siglip(im, ["a photograph", "a painting, drawing, woodblock print or illustration"])
    d["ilustracion"] = bool(ilu[1] > ilu[0])
    d["personas"] = _personas(im)
    peque = im.copy()
    peque.thumbnail((1600, 1600))
    res, _ = _ocr()(np.asarray(peque)[:, :, ::-1].copy())
    d["textos"] = [r[1] for r in (res or []) if r and float(r[2]) >= 0.7 and len(r[1].strip()) >= 3]
    razon = ""
    if min(w, h) < MIN_LADO:
        razon = "baja resolución"
    elif d["ilustracion"]:
        razon = "ilustración"
    elif _MONTAJE.search(f"{foto.get('titulo', '')} {foto.get('descripcion', '')}"):
        razon = "fotomontaje"  # en una cuenta de viajes no se enseña lo que no existe
    elif max(w, h) / min(w, h) >= 2.2:
        razon = "panorámica"
    elif any(a > MAX_AREA_PERSONA for _, a in d["personas"]):
        razon = "sale gente"
    elif any(_MARCA_AGUA.search(t) for t in d["textos"]):
        razon = "marca de agua / texto"
    d["ok"] = not razon
    d["razon"] = razon or "ok"
    d["dudosa"] = d["ok"] and bool(d["personas"])
    return d


def fotos_lugar(consulta: str, dest_dir: Path, *, n: int = 40, en_titulo: bool = False, extra: str = "",
                calidad: tuple[str, ...] = ("featured", "quality"), log: Any = None) -> list[dict[str, Any]]:
    """Busca, descarga y clasifica; válidas primero (Featured antes que Quality a igual
    nota) y sin duplicados casi idénticos."""
    from engine.production.fotos_calidad import _dhash

    fotos, vistos = [], []
    for f in descargar(buscar(consulta, n=n, en_titulo=en_titulo, extra=extra, calidad=calidad), dest_dir):
        hsh = _dhash(Path(f["archivo"]))
        if any(bin(hsh ^ v).count("1") <= 10 for v in vistos):
            continue
        vistos.append(hsh)
        fotos.append(clasificar(f))
    fotos.sort(key=lambda f: (not f["ok"], f["dudosa"], -(f["estetica"] + (0.5 if f["sello"] == "featured" else 0))))
    if log:
        log.info("fotos_commons_ok", extra={"consulta": consulta, "total": len(fotos), "validas": sum(f["ok"] for f in fotos)})
    return fotos


def credito(fotos: list[dict[str, Any]]) -> str:
    """Una línea corta de créditos (CC BY y BY-SA exigen autor y licencia):
    "📷 Fotos: Autor 1, Autor 2… (CC BY-SA / CC BY, Wikimedia Commons)"."""
    autores = list(dict.fromkeys(re.split(r"[,;(]| - ", f["autor"])[0].strip() for f in fotos))
    def _lic(lic: str) -> str:
        lic = lic.upper()
        if lic.startswith("CC0"):
            return "CC0"
        if lic.startswith(("PUBLIC DOMAIN", "PD")):
            return "dominio público"
        return re.sub(r"\s+\d(\.\d)?.*$", "", lic)          # "CC BY-SA 4.0" → "CC BY-SA"
    licencias = sorted({_lic(f["licencia"]) for f in fotos})
    return f"📷 Fotos: {', '.join(autores)} ({' / '.join(licencias)}, Wikimedia Commons)" if autores else ""
