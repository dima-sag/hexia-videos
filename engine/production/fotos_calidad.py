"""Filtros locales de calidad de fotos (GPU ligera, sin API), comunes a las fuentes de fotos (Commons, Maps…):
huella perceptual para quitar duplicados (`_dhash`), detector de personas RT-DETR (`_detector`, `_personas`), OCR
(`_ocr`) y SigLIP zero-shot (`_siglip`, el modelo de visual_rank). Antes vivían en fotos_maps.py (que los importa).
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

_DETR_ID = "PekingU/rtdetr_r18vd_coco_o365"


def _dhash(path: Path) -> int:
    from PIL import Image
    im = Image.open(path).convert("L").resize((17, 16), Image.BILINEAR)
    px = list(im.getdata())
    return sum(1 << i for i in range(256) if px[(i // 16) * 17 + i % 16] > px[(i // 16) * 17 + i % 16 + 1])


@lru_cache(maxsize=1)
def _detector():
    import torch
    from transformers import RTDetrForObjectDetection, RTDetrImageProcessorPil

    device = "cuda" if torch.cuda.is_available() else "cpu"
    proc = RTDetrImageProcessorPil.from_pretrained(_DETR_ID)
    model = RTDetrForObjectDetection.from_pretrained(_DETR_ID).to(device).eval()
    return model, proc, device


@lru_cache(maxsize=1)
def _ocr():
    from rapidocr_onnxruntime import RapidOCR
    return RapidOCR()


# OCR adelantado (formato local, 10-nov-2026): RapidOCR va en CPU y era ~90 s de los 4 min de `local.py fotos` con 87
# fotos. `adelantar_ocr` lo lanza en hilos para una lista de fotos mientras la gráfica clasifica; `ocr_foto` da el
# resultado si se adelantó (esperándolo si aún no ha acabado) o None, y quien llama lo calcula como siempre. Mismo
# cálculo exacto que hacían fotos_maps.clasificar (miniatura de 1280) y fotos_contenido._ocr_entera (1600).
_OCR_PREVIO: dict = {}


def _ocr_lado(ruta: str, lado: int) -> tuple[list, tuple[int, int]]:
    import numpy as np
    from PIL import Image
    with Image.open(ruta) as im0:
        im = im0.convert("RGB")
    im.thumbnail((lado, lado))
    res, _ = _ocr()(np.asarray(im)[:, :, ::-1].copy())   # BGR, como espera RapidOCR
    return res or [], im.size


def _clave_ocr(ruta, lado: int) -> tuple:
    p = Path(ruta)
    try:
        return (str(p.resolve()), lado, p.stat().st_mtime_ns)
    except OSError:
        return (str(p), lado, 0)


def adelantar_ocr(rutas: list, lados: tuple[int, ...] = (1280, 1600), hilos: int = 2):
    """Lanza en `hilos` el OCR de cada foto a cada lado de `lados`, en ese orden; devuelve el ThreadPoolExecutor
    (al acabar: `.shutdown(wait=False, cancel_futures=True)` y `olvidar_ocr()`)."""
    from concurrent.futures import ThreadPoolExecutor
    _ocr()                                   # el modelo, cargado una vez antes de los hilos
    ex = ThreadPoolExecutor(max_workers=hilos)
    for r in rutas:
        for lado in lados:
            k = _clave_ocr(r, lado)
            if k not in _OCR_PREVIO:
                _OCR_PREVIO[k] = ex.submit(_ocr_lado, str(r), lado)
    return ex


def ocr_foto(ruta, lado: int) -> tuple[list, tuple[int, int]] | None:
    """(resultado crudo de RapidOCR, tamaño de la miniatura) si se adelantó con adelantar_ocr; si no, None."""
    fut = _OCR_PREVIO.get(_clave_ocr(ruta, lado))
    if fut is None or fut.cancelled():
        return None
    try:
        return fut.result()
    except Exception:  # noqa: BLE001 — quien llama lo calcula como siempre
        return None


def olvidar_ocr() -> None:
    _OCR_PREVIO.clear()


def _personas(im) -> list[float]:
    import torch
    model, proc, device = _detector()
    inp = proc(images=im, return_tensors="pt").to(device)
    with torch.no_grad():
        out = model(**inp)
    res = proc.post_process_object_detection(out, target_sizes=[im.size[::-1]], threshold=0.4)[0]
    return [round(float(s), 2) for s, l in zip(res["scores"], res["labels"])
            if model.config.id2label[int(l)] == "person"]


def _personas_cajas(im, umbral: float = 0.4) -> list[dict]:
    """Cada persona que ve RT-DETR, con su caja en fracciones de la imagen (0-1): confianza, área, alto y ancho
    relativos y si toca el borde. Para el criterio por tamaño de las fotos de lugares (fotos_maps, 26-oct-2026):
    una figurita lejana no es lo mismo que alguien en primer plano."""
    import torch
    model, proc, device = _detector()
    inp = proc(images=im, return_tensors="pt").to(device)
    with torch.no_grad():
        out = model(**inp)
    res = proc.post_process_object_detection(out, target_sizes=[im.size[::-1]], threshold=umbral)[0]
    w, h = im.size
    cajas = []
    for s, l, b in zip(res["scores"], res["labels"], res["boxes"]):
        if model.config.id2label[int(l)] != "person":
            continue
        x0, y0, x1, y1 = (max(0.0, float(b[0])) / w, max(0.0, float(b[1])) / h, min(float(b[2]), w) / w, min(float(b[3]), h) / h)
        cajas.append({"conf": round(float(s), 2), "area": round((x1 - x0) * (y1 - y0), 4), "alto": round(y1 - y0, 3),
                      "ancho": round(x1 - x0, 3), "caja": [round(x0, 3), round(y0, 3), round(x1, 3), round(y1, 3)],
                      "borde": x0 < 0.01 or y0 < 0.01 or x1 > 0.99 or y1 > 0.99})
    return cajas


def _siglip(im, textos: list[str]):
    import torch

    from engine.production import visual_rank
    model, processor, device = visual_rank._load_model()
    inp = processor(text=textos, images=[im], return_tensors="pt", padding="max_length",
                    truncation=True).to(device)
    with torch.no_grad():
        return model(**inp).logits_per_image.float().cpu()[0]
