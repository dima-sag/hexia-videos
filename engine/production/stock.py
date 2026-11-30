"""Stock video search and download desde Pexels + Pixabay.

Función pública: `find_and_download(queries, output_path) -> Path | None`.
- Itera la lista de queries (cada una con provider + query string).
- Para cada query: busca, filtra por duración mínima y orientación, descarga el mejor.
- Cache local de búsquedas para no re-llamar APIs.
- Devuelve None si ninguna query produce resultados → el caller hace fallback a Sora 2.

Limitaciones:
- Pexels Videos API: 200 req/h, 20k/mes free tier
- Pixabay Videos API: 100 req/min, free
- Cache se guarda en brands/<brand>/data/assets/stock_cache.json
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any

import requests


class StockError(RuntimeError):
    """Error específico de search/download de stock."""


# ------------------- Búsqueda de candidatos SIN descargar (V2) -------------------
# El pipeline v2 separa buscar de descargar: primero se obtienen candidatos con
# su thumbnail, se rankean con SigLIP (visual_rank) y/o se verifican con el
# gate VLM (visual_gate), y solo se descargan los ganadores.

def search_candidates(
    queries: list[dict[str, Any]],
    *,
    kind: str = "video",  # "video" | "photo"
    min_duration: float = 2.0,
    cache_path: Path | None = None,
    log: Any = None,
) -> list[dict[str, Any]]:
    """Busca candidatos en todos los providers de las queries, sin descargar.

    Devuelve dicts {url, thumb, duration?, resolution, source, _query, ...},
    dedup por URL, en el orden crudo de las APIs (el ranking es cosa del caller).
    """
    cache = _load_cache(cache_path) if cache_path else {}
    cache_changed = False
    all_candidates: list[dict[str, Any]] = []
    seen_urls: set[str] = set()

    for q in queries:
        provider = q.get("provider")
        query = q.get("query", "")
        orientation = q.get("orientation", "portrait")
        q_min_dur = float(q.get("min_duration", min_duration))
        prefix = "PHOTO:" if kind == "photo" else "VID2:"
        cache_key = _cache_key(provider, prefix + query, orientation, q_min_dur)
        if cache_key in cache:
            candidates = cache[cache_key]
        else:
            try:
                if kind == "photo":
                    if provider == "pexels":
                        candidates = _search_pexels_photos(query, orientation)
                    elif provider == "pixabay":
                        candidates = _search_pixabay_photos(query, orientation)
                    elif provider == "commons":
                        candidates = _search_commons_photos(query)
                    else:
                        continue
                else:
                    if provider == "pexels":
                        candidates = _search_pexels(query, orientation, q_min_dur)
                    elif provider == "pixabay":
                        candidates = _search_pixabay(query, orientation, q_min_dur)
                    else:
                        continue
                cache[cache_key] = candidates
                cache_changed = True
            except StockError as e:
                if log:
                    log.warning("stock_search_failed", extra={"query": query, "error": str(e)})
                continue
        for c in candidates:
            if c["url"] not in seen_urls:
                seen_urls.add(c["url"])
                all_candidates.append({**c, "_query": query})

    if cache_changed and cache_path:
        _save_cache(cache_path, cache)
    return all_candidates


def download_candidates(
    candidates: list[dict[str, Any]],
    output_dir: Path,
    base_name: str,
    n_max: int,
    *,
    ext: str = ".mp4",
    exclude_urls: set[str] | None = None,
    log: Any = None,
) -> list[Path]:
    """Descarga los primeros n_max candidatos que funcionen (mismo contrato de
    dedup global por exclude_urls que find_and_download_multi)."""
    downloaded: list[Path] = []
    for cand in candidates:
        if len(downloaded) >= n_max:
            break
        if exclude_urls is not None and cand["url"] in exclude_urls:
            continue
        dest = output_dir / f"{base_name}_{len(downloaded) + 1:02d}{ext}"
        if dest.exists() and dest.stat().st_size > 1024:
            downloaded.append(dest)
            if exclude_urls is not None:
                exclude_urls.add(cand["url"])
            continue
        try:
            _download_url(cand["url"], dest)
            downloaded.append(dest)
            if exclude_urls is not None:
                exclude_urls.add(cand["url"])
            if log:
                log.info(
                    "stock_downloaded_ranked",
                    extra={
                        "base": base_name, "n": len(downloaded),
                        "score": cand.get("_score"), "query": cand.get("_query"),
                        "source": cand.get("source"), "file": dest.name,
                    },
                )
        except StockError:
            continue
    return downloaded


def find_and_download_multi(
    queries: list[dict[str, Any]],
    output_dir: Path,
    base_name: str,
    n_clips: int,
    min_duration: float = 2.0,
    cache_path: Path | None = None,
    exclude_urls: set[str] | None = None,
    log: Any = None,
) -> list[Path]:
    """Descarga hasta N clips DISTINTOS para una escena (cortes dinámicos).

    Acumula candidatos de todas las queries (dedup por url) y descarga los
    primeros N que funcionen. Esto permite mostrar varios ángulos del mismo
    sitio con cortes rápidos en lugar de un único clip estático.

    Args:
        exclude_urls: URLs ya usadas por OTRAS escenas. Se saltan para no
            repetir el mismo clip entre escenas (dedup GLOBAL). La función
            añade a este set las URLs que descarga, de modo que el caller
            puede pasar el mismo set en cada escena y acumular el estado.

    Returns:
        Lista de Paths descargados (puede ser < n_clips si no hay suficientes).
        Lista vacía si ninguna query produjo resultados.
    """
    cache = _load_cache(cache_path) if cache_path else {}
    cache_changed = False
    all_candidates: list[dict[str, Any]] = []
    seen_urls: set[str] = set()

    for q in queries:
        provider = q.get("provider")
        query = q.get("query", "")
        orientation = q.get("orientation", "portrait")
        q_min_dur = float(q.get("min_duration", min_duration))
        cache_key = _cache_key(provider, query, orientation, q_min_dur)
        if cache_key in cache:
            candidates = cache[cache_key]
        else:
            try:
                if provider == "pexels":
                    candidates = _search_pexels(query, orientation, q_min_dur)
                elif provider == "pixabay":
                    candidates = _search_pixabay(query, orientation, q_min_dur)
                else:
                    continue
                cache[cache_key] = candidates
                cache_changed = True
            except StockError as e:
                if log:
                    log.warning("stock_search_failed", extra={"query": query, "error": str(e)})
                continue
        for c in candidates:
            if c["url"] not in seen_urls:
                seen_urls.add(c["url"])
                all_candidates.append({**c, "_query": query})

    if cache_changed and cache_path:
        _save_cache(cache_path, cache)

    downloaded: list[Path] = []
    for cand in all_candidates:
        if len(downloaded) >= n_clips:
            break
        # Dedup GLOBAL: no reutilizar un clip ya usado por otra escena
        if exclude_urls is not None and cand["url"] in exclude_urls:
            continue
        dest = output_dir / f"{base_name}_{len(downloaded) + 1:02d}.mp4"
        if dest.exists() and dest.stat().st_size > 1024:
            downloaded.append(dest)
            if exclude_urls is not None:
                exclude_urls.add(cand["url"])
            continue
        try:
            _download_url(cand["url"], dest)
            downloaded.append(dest)
            if exclude_urls is not None:
                exclude_urls.add(cand["url"])
            if log:
                log.info(
                    "stock_clip_downloaded",
                    extra={"base": base_name, "n": len(downloaded), "duration": cand.get("duration"), "res": cand.get("resolution"), "query": cand.get("_query"), "file": dest.name},
                )
        except StockError:
            continue

    return downloaded


def find_and_download(
    queries: list[dict[str, Any]],
    output_path: Path,
    min_duration: float = 3.0,
    cache_path: Path | None = None,
    log: Any = None,
) -> Path | None:
    """Busca un clip que cumpla la primera query con resultado válido y lo descarga.

    Args:
        queries: lista de dicts {provider, query, orientation, min_duration}.
        output_path: ruta donde guardar el .mp4 descargado.
        min_duration: descartar clips más cortos que esto (segundos).
        cache_path: JSON para cachear búsquedas. Si None, no cache.
        log: logger opcional.

    Returns:
        Path al clip descargado, o None si ninguna query produjo resultado.
    """
    cache = _load_cache(cache_path) if cache_path else {}
    cache_changed = False

    for q in queries:
        provider = q.get("provider")
        query = q.get("query", "")
        orientation = q.get("orientation", "portrait")
        q_min_dur = float(q.get("min_duration", min_duration))

        cache_key = _cache_key(provider, query, orientation, q_min_dur)
        candidates: list[dict[str, Any]]
        if cache_key in cache:
            candidates = cache[cache_key]
        else:
            try:
                if provider == "pexels":
                    candidates = _search_pexels(query, orientation, q_min_dur)
                elif provider == "pixabay":
                    candidates = _search_pixabay(query, orientation, q_min_dur)
                else:
                    if log:
                        log.warning("unknown_stock_provider", extra={"provider": provider})
                    continue
                cache[cache_key] = candidates
                cache_changed = True
            except StockError as e:
                if log:
                    log.warning("stock_search_failed", extra={"provider": provider, "query": query, "error": str(e)})
                continue

        if not candidates:
            if log:
                log.info("stock_no_results", extra={"provider": provider, "query": query})
            continue

        # Descargar el primer candidato (los devolvemos ordenados por calidad)
        best = candidates[0]
        try:
            _download_url(best["url"], output_path)
            if log:
                log.info(
                    "stock_downloaded",
                    extra={
                        "provider": provider,
                        "query": query,
                        "url": best["url"][:100],
                        "duration": best.get("duration"),
                        "resolution": best.get("resolution"),
                    },
                )
            if cache_changed and cache_path:
                _save_cache(cache_path, cache)
            return output_path
        except StockError as e:
            if log:
                log.warning("stock_download_failed", extra={"url": best["url"][:100], "error": str(e)})
            continue

    if cache_changed and cache_path:
        _save_cache(cache_path, cache)
    return None


# ----------------------------- Fotos (sitios icónicos) -----------------------------

def find_photos_multi(
    queries: list[dict[str, Any]],
    output_dir: Path,
    base_name: str,
    n_photos: int,
    cache_path: Path | None = None,
    exclude_urls: set[str] | None = None,
    log: Any = None,
) -> list[Path]:
    """Descarga hasta N FOTOS distintas de un sitio concreto.

    Para monumentos/sitios icónicos donde el vídeo stock no existe o devuelve
    clips genéricos (Templo de Debod, Palacio de Cristal, Giralda...). Las fotos
    del sitio exacto sí abundan; el caller las convierte a clips con Ken Burns.
    Misma lógica de dedup/cache que `find_and_download_multi`.
    """
    cache = _load_cache(cache_path) if cache_path else {}
    cache_changed = False
    all_candidates: list[dict[str, Any]] = []
    seen_urls: set[str] = set()

    for q in queries:
        provider = q.get("provider")
        query = q.get("query", "")
        orientation = q.get("orientation", "portrait")
        cache_key = _cache_key(provider, "PHOTO:" + query, orientation, 0.0)
        if cache_key in cache:
            candidates = cache[cache_key]
        else:
            try:
                if provider == "pexels":
                    candidates = _search_pexels_photos(query, orientation)
                elif provider == "pixabay":
                    candidates = _search_pixabay_photos(query, orientation)
                elif provider == "commons":
                    candidates = _search_commons_photos(query)
                else:
                    continue
                cache[cache_key] = candidates
                cache_changed = True
            except StockError as e:
                if log:
                    log.warning("stock_photo_search_failed", extra={"query": query, "error": str(e)})
                continue
        for c in candidates:
            if c["url"] not in seen_urls:
                seen_urls.add(c["url"])
                all_candidates.append({**c, "_query": query})

    if cache_changed and cache_path:
        _save_cache(cache_path, cache)

    downloaded: list[Path] = []
    for cand in all_candidates:
        if len(downloaded) >= n_photos:
            break
        if exclude_urls is not None and cand["url"] in exclude_urls:
            continue
        dest = output_dir / f"{base_name}_{len(downloaded) + 1:02d}.jpg"
        if dest.exists() and dest.stat().st_size > 1024:
            downloaded.append(dest)
            if exclude_urls is not None:
                exclude_urls.add(cand["url"])
            continue
        try:
            _download_url(cand["url"], dest)
            downloaded.append(dest)
            if exclude_urls is not None:
                exclude_urls.add(cand["url"])
            if log:
                log.info(
                    "stock_photo_downloaded",
                    extra={"base": base_name, "n": len(downloaded), "res": cand.get("resolution"), "query": cand.get("_query"), "file": dest.name},
                )
        except StockError:
            continue

    return downloaded


import re as _re


def _search_commons_photos(query: str) -> list[dict[str, Any]]:
    """Fotos de Wikimedia Commons (categorizadas por sujeto = precisas para monumentos).

    Usa el buscador de Commons en el namespace File (6). Los nombres de archivo
    y categorías de Commons son descriptivos del sujeto real, así que para un
    monumento concreto ("Templo de Debod") devuelve fotos del sitio exacto, no
    cityscapes genéricos como el stock por palabra clave.

    Devuelve {url, resolution, source, attribution} — la atribución es necesaria
    para cumplir las licencias CC-BY-SA de Commons (se añade a la descripción).
    """
    r = requests.get(
        "https://commons.wikimedia.org/w/api.php",
        params={
            "action": "query",
            "format": "json",
            "generator": "search",
            "gsrsearch": query,
            "gsrnamespace": "6",        # File:
            "gsrlimit": "30",
            "prop": "imageinfo",
            "iiprop": "url|extmetadata|size|mime",
            "iiurlwidth": "2400",       # thumb 2400px: nítido para Ken Burns a 1080x1920 (zoom 1.16x)
        },
        headers={"User-Agent": "content-engine/1.0 (faceless content; contacto contacto@ejemplo.com)"},
        timeout=20,
    )
    if r.status_code != 200:
        raise StockError(f"Commons status {r.status_code}: {r.text[:200]}")
    pages = (r.json().get("query") or {}).get("pages") or {}
    out: list[dict[str, Any]] = []
    # Orden por índice de búsqueda (relevancia) si está disponible
    for page in sorted(pages.values(), key=lambda p: (p.get("index", 999))):
        info = (page.get("imageinfo") or [{}])[0]
        mime = info.get("mime", "")
        if mime not in ("image/jpeg", "image/png"):  # nada de svg/tif/gif
            continue
        url = info.get("thumburl") or info.get("url")
        if not url:
            continue
        meta = info.get("extmetadata") or {}
        artist = _strip_html(((meta.get("Artist") or {}).get("value")) or "")
        lic = ((meta.get("LicenseShortName") or {}).get("value")) or ""
        attribution = " · ".join(x for x in [artist, lic] if x) or "Wikimedia Commons"
        out.append({
            "url": url,
            "thumb": url,
            "resolution": f"{info.get('thumbwidth') or info.get('width')}x{info.get('thumbheight') or info.get('height')}",
            "source": "commons",
            "attribution": attribution,
            "title": page.get("title"),
        })
    return out


def _strip_html(s: str) -> str:
    """Quita tags HTML del campo Artist de Commons y normaliza espacios."""
    txt = _re.sub(r"<[^>]+>", "", s or "")
    return _re.sub(r"\s+", " ", txt).strip()


def _search_pexels_photos(query: str, orientation: str) -> list[dict[str, Any]]:
    """Fotos de Pexels. Devuelve {url, resolution, source}. url = large2x (~1880px)."""
    api_key = os.environ.get("PEXELS_API_KEY")
    if not api_key:
        return []
    r = requests.get(
        "https://api.pexels.com/v1/search",
        headers={"Authorization": api_key},
        params={"query": query, "orientation": orientation, "per_page": 15, "size": "large"},
        timeout=15,
    )
    if r.status_code != 200:
        raise StockError(f"Pexels photos status {r.status_code}: {r.text[:200]}")
    out: list[dict[str, Any]] = []
    for ph in r.json().get("photos", []):
        src = ph.get("src", {})
        url = src.get("original") or src.get("large2x") or src.get("large")
        if not url:
            continue
        out.append({
            "url": url,
            "thumb": src.get("medium") or url,
            "resolution": f"{ph.get('width')}x{ph.get('height')}",
            "source": "pexels",
            "id": ph.get("id"),
        })
    return out


def _search_pixabay_photos(query: str, orientation: str) -> list[dict[str, Any]]:
    """Fotos de Pixabay. url = largeImageURL."""
    api_key = os.environ.get("PIXABAY_API_KEY")
    if not api_key:
        return []
    pixabay_orientation = {
        "portrait": "vertical", "vertical": "vertical",
        "landscape": "horizontal", "horizontal": "horizontal",
    }.get(orientation, "all")
    r = requests.get(
        "https://pixabay.com/api/",
        params={"key": api_key, "q": query, "image_type": "photo",
                "orientation": pixabay_orientation, "per_page": 15, "safesearch": "true"},
        timeout=15,
    )
    if r.status_code != 200:
        raise StockError(f"Pixabay photos status {r.status_code}: {r.text[:200]}")
    out: list[dict[str, Any]] = []
    for hit in r.json().get("hits", []):
        url = hit.get("largeImageURL") or hit.get("webformatURL")
        if not url:
            continue
        out.append({
            "url": url,
            "thumb": hit.get("webformatURL") or url,
            "resolution": f"{hit.get('imageWidth')}x{hit.get('imageHeight')}",
            "source": "pixabay",
            "id": hit.get("id"),
        })
    return out


# ----------------------------- Pexels -----------------------------

def _search_pexels(query: str, orientation: str, min_duration: float) -> list[dict[str, Any]]:
    """Devuelve lista ordenada por calidad. Cada item: {url, duration, resolution, source}."""
    api_key = os.environ.get("PEXELS_API_KEY")
    if not api_key:
        return []

    r = requests.get(
        "https://api.pexels.com/videos/search",
        headers={"Authorization": api_key},
        params={
            "query": query,
            "orientation": orientation,  # portrait | landscape | square
            "per_page": 15,
            "size": "medium",
        },
        timeout=15,
    )
    if r.status_code != 200:
        raise StockError(f"Pexels status {r.status_code}: {r.text[:200]}")

    data = r.json()
    candidates: list[dict[str, Any]] = []
    for video in data.get("videos", []):
        duration = video.get("duration", 0)
        if duration < min_duration:
            continue
        # video_files es lista con varias calidades. Picamos la mejor que sea HD
        best_file = _pick_best_pexels_file(video.get("video_files", []))
        if not best_file:
            continue
        candidates.append(
            {
                "url": best_file["link"],
                "thumb": video.get("image"),
                "duration": duration,
                "resolution": f"{best_file.get('width')}x{best_file.get('height')}",
                "source": "pexels",
                "id": video.get("id"),
            }
        )
    return candidates


def _pick_best_pexels_file(files: list[dict[str, Any]], target_long_side: int = 2160) -> dict[str, Any] | None:
    """Elige resolución para un short 1080x1920 de calidad.

    target 2160 = prefiere ~1440p/UHD cuando existe (crop vertical desde landscape
    queda nítido); si no, cae al mejor disponible (nunca peor que 1080p).
    Estrategia: el archivo de menor lado-largo que aún sea >= target_long_side.
    """
    video_files = [
        f for f in files
        if f.get("link") and f.get("file_type", "").startswith("video/")
    ]
    if not video_files:
        video_files = [f for f in files if f.get("link")]
    if not video_files:
        return None

    def long_side(f: dict[str, Any]) -> int:
        return max(int(f.get("width") or 0), int(f.get("height") or 0))

    enough = [f for f in video_files if long_side(f) >= target_long_side]
    if enough:
        return min(enough, key=long_side)
    return max(video_files, key=long_side)


# ----------------------------- Pixabay -----------------------------

def _search_pixabay(query: str, orientation: str, min_duration: float) -> list[dict[str, Any]]:
    """Devuelve lista ordenada por calidad."""
    api_key = os.environ.get("PIXABAY_API_KEY")
    if not api_key:
        return []

    # Pixabay usa orientation: all|horizontal|vertical
    pixabay_orientation = {
        "portrait": "vertical",
        "vertical": "vertical",
        "landscape": "horizontal",
        "horizontal": "horizontal",
    }.get(orientation, "all")

    r = requests.get(
        "https://pixabay.com/api/videos/",
        params={
            "key": api_key,
            "q": query,
            "orientation": pixabay_orientation,
            "per_page": 15,
            "safesearch": "true",
        },
        timeout=15,
    )
    if r.status_code != 200:
        raise StockError(f"Pixabay status {r.status_code}: {r.text[:200]}")

    data = r.json()
    candidates: list[dict[str, Any]] = []
    for hit in data.get("hits", []):
        duration = hit.get("duration", 0)
        if duration < min_duration:
            continue
        videos = hit.get("videos", {})
        best = _pick_best_pixabay_file(videos)
        if not best:
            continue
        candidates.append(
            {
                "url": best["url"],
                "thumb": (videos.get("medium") or {}).get("thumbnail") or best.get("thumbnail"),
                "duration": duration,
                "resolution": f"{best.get('width')}x{best.get('height')}",
                "source": "pixabay",
                "id": hit.get("id"),
            }
        )
    return candidates


def _pick_best_pixabay_file(videos: dict[str, Any], target_long_side: int = 1920) -> dict[str, Any] | None:
    """videos es dict {large, medium, small, tiny}. Elige el de menor lado-largo
    que aún sea suficiente para 1080x1920 (Pixabay tope ~1920)."""
    candidates = [v for v in videos.values() if v and v.get("url")]
    if not candidates:
        return None

    def long_side(v: dict[str, Any]) -> int:
        return max(int(v.get("width") or 0), int(v.get("height") or 0))

    enough = [v for v in candidates if long_side(v) >= target_long_side]
    if enough:
        return min(enough, key=long_side)
    return max(candidates, key=long_side)


# ----------------------------- Common -----------------------------

def _download_url(url: str, output_path: Path) -> None:
    """Descarga binary stream a output_path.

    Manda User-Agent: Wikimedia (upload.wikimedia.org) devuelve 403 sin él; los
    demás CDNs lo ignoran sin problema.
    """
    r = requests.get(
        url, stream=True, timeout=120,
        headers={"User-Agent": "content-engine/1.0 (faceless content; contacto contacto@ejemplo.com)"},
    )
    if r.status_code != 200:
        raise StockError(f"Download status {r.status_code}: {url[:120]}")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("wb") as f:
        for chunk in r.iter_content(chunk_size=8192):
            if chunk:
                f.write(chunk)


def _cache_key(provider: str | None, query: str, orientation: str, min_duration: float) -> str:
    raw = f"{provider}|{query}|{orientation}|{min_duration}"
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()


def _load_cache(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        with path.open("r", encoding="utf-8") as f:
            return json.load(f) or {}
    except (json.JSONDecodeError, OSError):
        return {}


def _save_cache(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    try:
        with tmp.open("w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
    except Exception:
        try:
            tmp.unlink()
        except OSError:
            pass
        raise
