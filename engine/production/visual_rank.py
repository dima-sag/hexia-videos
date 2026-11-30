"""Ranking semántico de candidatos visuales con SigLIP 2 (local, GPU si hay).

El fix del problema nº1 del motor: el stock por keyword devolvía "un pueblo
cualquiera" (Zermatt por Ponga, Civita por Albarracín) porque se descargaban
los primeros resultados de la API sin mirar. Aquí se puntúa CADA candidato
(su thumbnail) contra la frase narrada + query, y se descargan los mejores.

Diseño lazy y degradable:
- Si torch/transformers no están instalados (fase V3 pendiente), `available()`
  es False y `rank_candidates()` devuelve None → el pipeline usa el orden de
  la API, exactamente el comportamiento v1. Cero dependencias duras.
- Modelo: google/siglip2-base-patch16-256 (multilingüe: la frase en español
  funciona directamente; <2GB, milisegundos por imagen en la RTX 5060 Ti).
"""

from __future__ import annotations

import hashlib
from functools import lru_cache
from pathlib import Path
from typing import Any

import requests

_MODEL_ID = "google/siglip2-base-patch16-256"
_THUMB_TIMEOUT = 15


def available() -> bool:
    try:
        import torch  # noqa: F401
        import transformers  # noqa: F401
        return True
    except ImportError:
        return False


@lru_cache(maxsize=1)
def _load_model():
    import torch
    from transformers import AutoModel, AutoProcessor

    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = AutoModel.from_pretrained(_MODEL_ID, torch_dtype=torch.float16 if device == "cuda" else torch.float32)
    model = model.to(device).eval()
    processor = AutoProcessor.from_pretrained(_MODEL_ID)
    return model, processor, device


def _thumb_to_disk(url: str, cache_dir: Path) -> Path | None:
    cache_dir.mkdir(parents=True, exist_ok=True)
    dest = cache_dir / (hashlib.md5(url.encode()).hexdigest()[:16] + ".jpg")
    if dest.exists() and dest.stat().st_size > 512:
        return dest
    try:
        r = requests.get(
            url, timeout=_THUMB_TIMEOUT,
            headers={"User-Agent": "content-engine/1.0 (contacto contacto@ejemplo.com)"},
        )
        if r.status_code != 200 or len(r.content) < 512:
            return None
        dest.write_bytes(r.content)
        return dest
    except requests.RequestException:
        return None


def rank_candidates(
    text: str,
    candidates: list[dict[str, Any]],
    *,
    cache_dir: Path,
    min_score: float | None = None,
    log: Any = None,
) -> list[dict[str, Any]] | None:
    """Ordena candidatos por afinidad semántica imagen↔texto (desc).

    Añade a cada candidato `_score` (0-1, sigmoid de SigLIP) y `_thumb_local`.
    Los candidatos sin thumbnail descargable van al FINAL con score None (mejor
    un candidato sin puntuar que perderlo si no hay alternativas).
    Devuelve None si el stack local no está instalado (fallback v1 del caller).
    """
    if not candidates:
        return []
    if not available():
        if log:
            log.warning(
                "visual_rank_unavailable",
                extra={"hint": "instala el venv GPU (GUIA_GPU.md) para activar el ranking SigLIP"},
            )
        return None

    import torch
    from PIL import Image

    model, processor, device = _load_model()

    with_img: list[tuple[dict[str, Any], Path]] = []
    without_img: list[dict[str, Any]] = []
    for c in candidates:
        thumb_url = c.get("thumb") or ""
        local = _thumb_to_disk(thumb_url, cache_dir) if thumb_url else None
        if local is not None:
            with_img.append((c, local))
        else:
            without_img.append({**c, "_score": None})

    if not with_img:
        return [dict(c) for c in candidates]

    images = []
    kept: list[tuple[dict[str, Any], Path]] = []
    for c, p in with_img:
        try:
            images.append(Image.open(p).convert("RGB"))
            kept.append((c, p))
        except Exception:
            without_img.append({**c, "_score": None})

    inputs = processor(
        text=[text], images=images, return_tensors="pt",
        padding="max_length", truncation=True,
    ).to(device)
    with torch.no_grad():
        out = model(**inputs)
    # logits_per_image: [n_images, 1] → sigmoid = prob. de que el par (img, texto) case
    scores = torch.sigmoid(out.logits_per_image.squeeze(-1)).float().cpu().tolist()
    if isinstance(scores, float):
        scores = [scores]

    scored = []
    for (c, p), s in zip(kept, scores):
        scored.append({**c, "_score": round(float(s), 4), "_thumb_local": str(p)})
    scored.sort(key=lambda x: x["_score"], reverse=True)

    if min_score is not None:
        good = [c for c in scored if c["_score"] >= min_score]
        # Solo aplicar el umbral si sobrevive algo: mejor plano flojo que negro.
        if good:
            dropped = len(scored) - len(good)
            if dropped and log:
                log.info("visual_rank_threshold_dropped", extra={"dropped": dropped, "min_score": min_score})
            scored = good

    if log:
        top = [(c.get("_query", "")[:30], c["_score"]) for c in scored[:3]]
        log.info("visual_rank_done", extra={"n": len(scored), "top3": top, "text": text[:70]})
    return scored + without_img


def dedup_by_embedding(
    candidates: list[dict[str, Any]], *, threshold: float = 0.93, log: Any = None
) -> list[dict[str, Any]]:
    """Quita candidatos casi idénticos entre sí (mismo plano de otra URL, tomas
    clavadas): cos-sim de embeddings de imagen > threshold → fuera el peor.
    Requiere _thumb_local (haber pasado por rank_candidates)."""
    if not available() or len(candidates) < 2:
        return candidates

    import torch
    from PIL import Image

    model, processor, device = _load_model()
    paths = [c.get("_thumb_local") for c in candidates]
    images, idxs = [], []
    for i, p in enumerate(paths):
        if p and Path(p).exists():
            try:
                images.append(Image.open(p).convert("RGB"))
                idxs.append(i)
            except Exception:
                pass
    if len(images) < 2:
        return candidates

    inputs = processor(images=images, return_tensors="pt").to(device)
    with torch.no_grad():
        emb = model.get_image_features(**inputs)
    emb = torch.nn.functional.normalize(emb.float(), dim=-1)
    sim = emb @ emb.T

    drop: set[int] = set()
    for a in range(len(idxs)):
        if idxs[a] in drop:
            continue
        for b in range(a + 1, len(idxs)):
            if float(sim[a, b]) >= threshold:
                drop.add(idxs[b])  # candidatos ya ordenados por score: cae el peor
    if drop and log:
        log.info("visual_dedup_dropped", extra={"dropped": len(drop)})
    return [c for i, c in enumerate(candidates) if i not in drop]
