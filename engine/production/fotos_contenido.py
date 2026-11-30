"""Qué ENSEÑA cada foto de un local y si vale para un golpe (10-nov-2026, tras b24 y b25 de Barcelona).

el autor, al ver b24 (Bocata París): «imágenes de mesas vacías, sin platos… cuando habla de carta me pone una mesa con una
carta a lo lejos que no se ve». En b25 (Bosc de les Fades): «una captura de su nombre cortado y la siguiente es su
nombre bien». El filtro técnico (resolución y nitidez, formats/local.calidad_imagen) no ve eso: esto mira el CONTENIDO
del recorte que se va a ver (9:16 con su `foco`), de forma mecánica y local:

  - SigLIP 2 (visual_rank) zero-shot sobre el recorte: categoría (CATEGORIAS) y nota «apetece» 0-10;
  - RT-DETR (fotos_calidad._detector): personas (tamaño en el recorte) y comida (cajas COCO);
  - RapidOCR sobre la foto ENTERA: si un rótulo queda cortado por el borde del recorte y qué texto se lee dentro;
  - embedding de imagen (SigLIP) para duplicados (dos tomas del mismo motivo) y similitud frase↔imagen.

`analizar` deja una entrada por (foto, foco) en `_contenido.json` junto a las fotos (caché; VERSION la invalida).
`reglas_pieza` devuelve (paradas, avisos) de una pieza; formats/local las usa para PARAR la previa y el render.
`reparto` propone imagen→golpe a partir de las frases. Umbrales calibrados el 10-nov-2026 con las 8 piezas `local`
(m42-m45, b23-b26): ver los comentarios de cada constante.
"""
from __future__ import annotations

import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path
from typing import Any

VERSION = "2026-11-10h"
W, H = 1080, 1920

# Categorías: varias frases por categoría; la de la categoría es la máxima de sus frases (softmax entre todas).
CATEGORIAS: dict[str, list[str]] = {
    "plato": ["a close-up photo of a plate of food", "a close-up photo of tapas, a sandwich or a dish of food",
              "a close-up of a dessert or a cake on a plate"],
    "bebida": ["a close-up photo of a drink, a glass of wine, a beer or a cocktail",
               "a cocktail glass on a bar counter"],
    "ambiente": ["a lively bar or restaurant interior with people in the background and warm lights",
                 "a cozy atmospheric bar with rich decoration and warm light",
                 "a magical themed interior full of decoration, trees, lamps and lights"],
    "sala_vacia": ["an empty restaurant dining room with empty tables and chairs and nobody",
                   "a table with cutlery, napkins and a menu but no food on it",
                   "empty plates and glasses on a table after a meal"],
    "texto": ["a menu card, a poster or a document full of small text", "a restaurant menu lying on a table",
              "a logo on a plain background"],
    "fachada": ["the outside facade and entrance of a restaurant seen from the street",
                "a shop sign with the name of a bar hanging on a wall"],
    "persona": ["a person posing for the camera, a selfie or a portrait",
                "people sitting at a table, their faces, arms and hands in the foreground"],
    "otra": ["a blurry photo of something unrecognizable", "a photo of a street, a car or a building"],
}
NOMBRE_CAT = {"plato": "plato", "bebida": "bebida", "ambiente": "ambiente", "sala_vacia": "sala vacía",
              "texto": "carta/texto", "fachada": "fachada", "persona": "persona", "otra": "otra"}
_APETECE = {   # (positivo, negativo) por familia de categoría
    "comida": ("a professional, appetizing, well-lit close-up food photograph that makes you hungry",
               "an amateur, dark, messy, unappetizing phone photo of a half-eaten meal"),
    "sitio": ("a beautiful, inviting, atmospheric photograph of a place you want to visit",
              "a dull, dark, ugly amateur phone photo of a boring room"),
}
_CERCA = ("a close-up photo where the food or the drink fills the whole frame",
          "a wide photo of a table seen from afar, with small things on it")
COMIDA_COCO = {"bowl", "pizza", "cake", "sandwich", "donut", "hot dog", "broccoli", "carrot", "orange", "banana",
               "apple", "cup", "wine glass"}

# --- umbrales (calibrados el 10-nov-2026 con las 8 piezas local; ver informe en LOCAL_SKILL.md) ---
PERSONA_AREA = 0.14      # una persona que ocupa ≥14 % del recorte es protagonista (b24 #1, b25 #10 la selfie)
CERCA_MIN = 0.0          # logit «llena el cuadro» − «mesa vista de lejos»: < 0 = plato o carta lejos (b24 #7, #8)
NOTA_MIN = 4.0           # nota «apetece» 0-10 por debajo: sosa (no vale para ningún golpe)
TEXTO_LEGIBLE = 0.022    # alto de la línea de texto/recorte para leerse en el móvil (una carta: 2,2 % ≈ 42 px de 1920)
DUP_SIM = 0.90           # coseno de embeddings SigLIP: ≥ misma toma o mismo plato (m43 #1/#11 0,92; dos tacos distintos 0,86)
SALA_RARO = 4.5          # ángulo raro: una sala sin gente vale si la sala ES lo raro y apetece (m44 hornacinas 4,9-5,6)
CASA_FRASE = 0.30        # percentil de la imagen para su frase entre las candidatas aptas: por debajo no casan (aviso)
MIN_APTAS = 5
MIN_COMIDA = 3
# el dónde (10-nov-2026, b23/b26/m45 cerraban con sala vacía, jamón y barra con precios): fachada con el NOMBRE que lee
# el OCR (o `rotulo:` en el yaml) y, si no hay, ambiente con vida; nunca sala vacía, comida ni cartel de precios
NOMBRE_SIM = 0.75        # parecido OCR↔palabra del nombre (difflib): «balacatin»~«malacatin» 0,89, «gullleretes» 0,86
PRECIOS_MAX = 3          # ≥ 3 cifras sueltas (no años) en el recorte: cartel o pizarra de precios (m45 #8)
_GENERICAS = {"bar", "can", "casa", "cafe", "restaurante", "restaurant", "taberna", "la", "el", "los", "las", "de",
              "del", "les", "els", "y", "i", "the"}


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", str(s).lower())
    return re.sub(r"[^a-z0-9 ]+", " ", "".join(c for c in s if not unicodedata.combining(c))).strip()


@lru_cache(maxsize=1)
def _modelo():
    from engine.production import visual_rank
    return visual_rank._load_model()


def _emb_img(ims: list) -> Any:
    import torch
    model, proc, device = _modelo()
    inp = proc(images=ims, return_tensors="pt").to(device)
    with torch.no_grad():
        e = model.get_image_features(**inp)
    e = getattr(e, "pooler_output", e)
    return torch.nn.functional.normalize(e.float(), dim=-1).cpu()


@lru_cache(maxsize=512)
def _emb_txt_uno(t: str) -> Any:
    import torch
    model, proc, device = _modelo()
    inp = proc(text=[t], return_tensors="pt", padding="max_length", max_length=64, truncation=True).to(device)
    with torch.no_grad():
        e = model.get_text_features(**inp)
    e = getattr(e, "pooler_output", e)
    return torch.nn.functional.normalize(e.float(), dim=-1).cpu()[0]


def _logits(ei: Any, textos: list[str]) -> Any:
    """Logits SigLIP (imagen ya embebida) contra varias frases: escala y sesgo del modelo."""
    import torch
    model, _, _ = _modelo()
    et = torch.stack([_emb_txt_uno(t) for t in textos])
    return (ei @ et.T) * float(model.logit_scale.exp()) + float(model.logit_bias)


def _recorte(im: Any, foco: tuple[float, float]) -> tuple[Any, tuple[float, float, float, float]]:
    """Recorte 9:16 visible y su caja en fracciones de la foto entera."""
    sw, sh = im.size
    esc = max(W / sw, H / sh)
    cw, ch = W / esc, H / esc
    x0, y0 = (sw - cw) * foco[0], (sh - ch) * foco[1]
    return im.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))), (x0 / sw, y0 / sh, (x0 + cw) / sw, (y0 + ch) / sh)


def _ocr_entera(im: Any, ruta: Path | str | None = None) -> list[dict]:
    """Líneas de texto de la foto entera, con su caja en fracciones (0-1). Con `ruta`, usa el OCR adelantado en hilos
    si lo hay (fotos_calidad.adelantar_ocr: el mismo cálculo)."""
    import numpy as np

    from engine.production.fotos_calidad import _ocr, ocr_foto
    previo = ocr_foto(ruta, 1600) if ruta is not None else None
    if previo is not None:
        res, (pw, ph) = previo
    else:
        p = im.copy()
        p.thumbnail((1600, 1600))
        res, _ = _ocr()(np.asarray(p)[:, :, ::-1].copy())
        pw, ph = p.width, p.height
    out = []
    for r in res or []:
        if not r or float(r[2]) < 0.6 or len(r[1].strip()) < 2:
            continue
        xs, ys = [q[0] for q in r[0]], [q[1] for q in r[0]]
        out.append({"t": r[1].strip(), "caja": [min(xs) / pw, min(ys) / ph, max(xs) / pw, max(ys) / ph]})
    return out


def _detr_recorte(rec: Any) -> dict:
    import torch

    from engine.production.fotos_calidad import _detector
    p = rec.copy()
    p.thumbnail((1024, 1024))
    model, proc, device = _detector()
    inp = proc(images=p, return_tensors="pt").to(device)
    with torch.no_grad():
        out = model(**inp)
    res = proc.post_process_object_detection(out, target_sizes=[p.size[::-1]], threshold=0.4)[0]
    area = p.width * p.height
    pers, comida = [], 0.0
    for s, l, b in zip(res["scores"], res["labels"], res["boxes"]):
        a = max(0.0, float(b[2] - b[0])) * max(0.0, float(b[3] - b[1])) / area
        lab = model.config.id2label[int(l)]
        if lab == "person" and float(s) >= 0.5:
            pers.append(round(a, 3))
        elif lab in COMIDA_COCO:
            comida += a
    return {"persona_max": max(pers, default=0.0), "personas": len(pers), "comida_area": round(min(comida, 1.0), 3)}


def _texto_en(ocr: list[dict], caja: tuple[float, float, float, float], im_h_frac: float) -> dict:
    """Texto dentro del recorte y si algún rótulo queda cortado por su borde. `im_h_frac` = alto del recorte / alto de
    la foto (para medir la línea respecto a lo que se ve)."""
    x0, y0, x1, y1 = caja
    dentro, cortado = [], []
    for o in ocr:
        a0, b0, a1, b1 = o["caja"]
        ix = max(0.0, min(a1, x1) - max(a0, x0)) * max(0.0, min(b1, y1) - max(b0, y0))
        ar = max(1e-6, (a1 - a0) * (b1 - b0))
        alto = (b1 - b0) / max(1e-6, im_h_frac)
        if ix / ar >= 0.97:
            dentro.append({"t": o["t"], "alto": round(alto, 4), "y": [round((b0 - y0) / max(1e-6, y1 - y0), 3),
                                                                      round((b1 - y0) / max(1e-6, y1 - y0), 3)]})
        elif ix / ar > 0.08 and alto >= 0.02:     # una línea grande que el borde parte: rótulo cortado
            cortado.append(o["t"])
    altos = sorted(d["alto"] for d in dentro)
    return {"textos": [d["t"] for d in dentro][:12], "texto_alto": altos[len(altos) // 2] if altos else 0.0,
            "texto_n": len(dentro), "cortado": cortado,
            # las líneas del rótulo principal (≥ 60 % de la más alta): son las que no puede tapar la ficha del dónde
            "texto_y": [d["y"] for d in dentro if d["alto"] >= max(TEXTO_LEGIBLE, 0.6 * (altos[-1] if altos else 0))]}


def _parece(a: str, b: str) -> bool:
    from difflib import SequenceMatcher
    return a == b or (len(a) >= 3 and len(b) >= 3 and SequenceMatcher(None, a, b).ratio() >= NOMBRE_SIM)


def rotulo_nombre(ocr: list[dict], nombre: str, tam: tuple[int, int]) -> dict | None:
    """El rótulo con el NOMBRE en la foto entera (OCR): la línea más alta que contiene una palabra propia del nombre
    (no «bar», «casa», «can»…) y las líneas pegadas a ella que también son del nombre («bar» encima de «GROS»).
    Devuelve {caja: [x0,y0,x1,y1] en fracciones de la foto, leido, alto: alto de la línea principal / alto de la foto}
    o None. `tam` = (ancho, alto) de la foto, para medir las distancias en píxeles."""
    pals = [p for p in _norm(nombre).split() if p]
    propias = [p for p in pals if p not in _GENERICAS and (len(p) >= 3 or p.isdigit())] or pals

    def casa(t: str, cuales: list[str]) -> bool:
        return any(_parece(w, p) for w in _norm(t).split() for p in cuales)

    pw, ph = tam
    letras = [p for p in propias if not p.isdigit()]
    cands = ([o for o in ocr if letras and casa(o["t"], letras)]       # «PRECIADOS» antes que la placa del «33» (m42)
             or [o for o in ocr if casa(o["t"], propias)])
    if not cands:
        return None
    ancla = max(cands, key=lambda o: o["caja"][3] - o["caja"][1])
    x0, y0, x1, y1 = ancla["caja"]
    alto_px = (y1 - y0) * ph
    leido = [ancla["t"]]
    for o in ocr:
        if o is ancla or not casa(o["t"], pals):
            continue
        a0, b0, a1, b1 = o["caja"]
        hueco_v = max(0.0, max(b0 - y1, y0 - b1)) * ph
        solapa_h = min(a1, x1) - max(a0, x0) > 0
        if solapa_h and hueco_v < 0.5 * alto_px:
            x0, y0, x1, y1 = min(x0, a0), min(y0, b0), max(x1, a1), max(y1, b1)
            leido.append(o["t"])
    return {"caja": [x0, y0, x1, y1], "leido": " ".join(leido), "alto": round(ancla["caja"][3] - ancla["caja"][1], 4)}


def precios_en(textos: list[str]) -> int:
    """Cifras sueltas que no son años (1786, 1895…) entre los textos del recorte: ≥ PRECIOS_MAX = cartel de precios."""
    return sum(1 for t in textos if re.search(r"\d", t) and not re.fullmatch(r"\s*(1[6-9]|20)\d\d\s*", t))


def _cache_path(ruta: Path) -> Path:
    return Path(ruta).parent / "_contenido.json"


def _clave(ruta: Path, foco: tuple[float, float]) -> str:
    return f"{Path(ruta).name}|{foco[0]:.2f},{foco[1]:.2f}"


def analizar(ruta: Path | str, foco: tuple[float, float] = (0.5, 0.5), *, cache: dict | None = None) -> dict:
    """Señales de lo que se VE de una foto (su recorte 9:16 con `foco`): categoría y probabilidades, nota apetece, cerca,
    personas, comida, texto legible/cortado y embedding. Con `cache` (dict de _contenido.json) la reusa y la rellena."""
    from PIL import Image
    ruta = Path(ruta)
    foco = (float(foco[0]), float(foco[1]))
    k = _clave(ruta, foco)
    if cache is not None and (cache.get(k) or {}).get("v") == VERSION:
        return cache[k]
    im = Image.open(ruta).convert("RGB")
    rec, caja = _recorte(im, foco)
    peq = rec.copy()
    peq.thumbnail((768, 768))
    ei = _emb_img([peq])[0]
    frases = [t for ts in CATEGORIAS.values() for t in ts]
    lg = _logits(ei, frases)
    import torch
    pr = torch.softmax(lg * 1.0, 0)
    probs, j = {}, 0
    for c, ts in CATEGORIAS.items():
        probs[c] = round(float(pr[j:j + len(ts)].sum()), 3)
        j += len(ts)
    ap = _logits(ei, [*_APETECE["comida"], *_APETECE["sitio"], *_CERCA])
    d = {"v": VERSION, "probs": probs, "apetece_comida": round(float(ap[0] - ap[1]), 2),
         "apetece_sitio": round(float(ap[2] - ap[3]), 2), "cerca": round(float(ap[4] - ap[5]), 2),
         **_detr_recorte(rec)}
    okey = f"{ruta.name}|ocr"
    if cache is not None and (cache.get(okey) or {}).get("v") == VERSION:
        ocr = cache[okey]["ocr"]
    else:
        ocr = _ocr_entera(im, ruta)
        if cache is not None:
            cache[okey] = {"v": VERSION, "ocr": ocr}
    d.update(_texto_en(ocr, caja, caja[3] - caja[1]))
    d["emb"] = [round(float(x), 4) for x in ei.tolist()]
    d.update(veredicto(d))
    if cache is not None:
        cache[k] = d
    return d


def veredicto(d: dict) -> dict:
    """Categoría final, nota 0-10 y si es APTA (y por qué no) a partir de las señales de `analizar`."""
    p = d["probs"]
    cat = max(p, key=p.get)
    # personas por tamaño (RT-DETR, más fiable que SigLIP para «alguien de protagonista»)
    if d.get("persona_max", 0) >= PERSONA_AREA:
        cat = "persona"
    elif cat == "persona":      # SigLIP ve gente pero ninguna grande: sala con vida si es interior, si no lo segundo
        resto = {c: v for c, v in p.items() if c != "persona"}
        cat = max(resto, key=resto.get)
        if cat == "sala_vacia" and d.get("personas", 0):
            cat = "ambiente"
    if cat == "sala_vacia" and d.get("personas", 0) >= 2:
        cat = "ambiente"                                # sala con gente de fondo: vida
    comida = cat in ("plato", "bebida")
    bruto = d["apetece_comida"] if comida else d["apetece_sitio"]
    # 7 + 0,6·logit: el filete de b24 #3 (-3,8, bueno) ≈ 4,7; el brownie oscuro #6 (-5,8) ≈ 3,5; el bocata #0 ≈ 6,9
    nota = round(max(0.0, min(10.0, 7.0 + bruto * 0.6)), 1)
    motivo = ""
    if cat == "sala_vacia":
        motivo = "mesas o sala vacías"
    elif cat == "persona":
        motivo = "persona de protagonista"
    elif cat == "otra":
        motivo = "no se sabe qué enseña"
    elif cat == "texto" and d.get("texto_alto", 0) < TEXTO_LEGIBLE:
        motivo = "texto pequeño o lejano: no se lee"
    elif comida and d["cerca"] < CERCA_MIN and d.get("comida_area", 0) < 0.15:
        motivo = "plato pequeño y lejano"
    elif nota < NOTA_MIN:
        motivo = f"sosa (nota {nota:.1f} < {NOTA_MIN})"
    elif cat == "fachada" and d.get("cortado"):
        motivo = f"rótulo cortado («{d['cortado'][0][:18]}»)"
    return {"cat": cat, "nota": nota, "apta": not motivo, "motivo": motivo or "ok"}


def cargar_cache(dir_fotos: Path) -> dict:
    p = Path(dir_fotos) / "_contenido.json"
    try:
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    except (OSError, ValueError):
        return {}


def guardar_cache(dir_fotos: Path, cache: dict) -> None:
    (Path(dir_fotos) / "_contenido.json").write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")


def similitud(a: dict, b: dict) -> float:
    return float(sum(x * y for x, y in zip(a["emb"], b["emb"])))


def casa_frase(d: dict, frase: str) -> float:
    import torch
    return float(_logits(torch.tensor(d["emb"]), [frase])[0])


# ---------- reglas de una pieza ----------

_PALABRAS_CARTA = ("carta",)   # «menú del día» no: vale un plato del menú
_PALABRAS_TERRAZA = ("terraza",)
_PALABRAS_BARRA = ("barra",)


def pide(frase: str) -> str | None:
    """Qué tiene que verse por la frase (si nombra algo concreto que no sea comida): carta, terraza, barra."""
    f = f" {_norm(frase)} "
    if any(f" {w} " in f for w in _PALABRAS_CARTA):
        return "carta"
    if any(f" {w} " in f for w in _PALABRAS_TERRAZA):
        return "terraza"
    return None


def _ordenar(cands: list[dict]) -> list[dict]:
    pri = {"plato": 0, "bebida": 1, "ambiente": 2, "fachada": 3, "texto": 4, "sala_vacia": 5, "persona": 6, "otra": 7}
    return sorted(cands, key=lambda c: (not c["apta"], pri.get(c["cat"], 9), -c["nota"]))


def segun_angulo(d: dict, angulo: str | None) -> dict:
    """En el ángulo raro la sala puede ser lo raro (las hornacinas de m44): sin gente vale si apetece (SALA_RARO)."""
    if angulo == "raro" and d["cat"] == "sala_vacia" and d["nota"] >= SALA_RARO:
        return {**d, "apta": True, "motivo": "ok (raro: la sala es lo que se cuenta)"}
    return d


def a_mano(d: dict) -> dict:
    """`pasa:` en el medio (decisión de editor con su motivo, p. ej. b23 #7: la ensaladilla sujeta con las manos, la
    única foto del plato del que va la pieza; b26 #5: la puerta del «tiren» de la que habla la frase): apta, no cuenta
    como segunda fachada, y si la tapaba «persona», la categoría siguiente de SigLIP. Sigue contando para duplicados."""
    cat = d["cat"]
    if cat == "persona":
        resto = {c: v for c, v in d["probs"].items() if c != "persona"}
        cat = max(resto, key=resto.get)
    return {**d, "cat": cat, "apta": True, "motivo": "ok (a mano)", "pasa": True}


def resumen_candidatas(fotos: list[dict], dir_fotos: Path, angulo: str | None = None) -> list[dict]:
    """Analiza todas las fotos de la hoja con su foco propuesto y devuelve [{n, cat, nota, apta, motivo, …}] (en el
    orden de la hoja). Guarda la caché. Una foto que suspende la calidad técnica no es apta."""
    cache = cargar_cache(dir_fotos)
    out = []
    for n, f in enumerate(fotos):
        d = segun_angulo(analizar(f["archivo"], tuple(f.get("foco") or (0.5, 0.5)), cache=cache), angulo)
        c = f.get("calidad") or {}
        apta, motivo = d["apta"], d["motivo"]
        if not c.get("ok", True):
            apta, motivo = False, ("calidad: " + str(c.get("razon"))[:40]) if d["apta"] else motivo
        out.append({**d, "n": n, "apta": apta, "motivo": motivo})
    guardar_cache(dir_fotos, cache)
    # duplicados entre aptas: la de peor nota se marca (sigue apta, pero no con su gemela)
    aptas = sorted([c for c in out if c["apta"]], key=lambda c: -c["nota"])
    for i, a in enumerate(aptas):
        for b in aptas[:i]:
            if similitud(a, b) >= DUP_SIM:
                a["gemela"] = b["n"]
                break
    return out


def aptas_distintas(cands: list[dict]) -> list[dict]:
    return [c for c in cands if c["apta"] and "gemela" not in c]


def es_comida_local(spec: dict) -> bool:
    """¿Restaurante o bar (cuentan platos y bebidas) o el ángulo raro / sitio que no es de comer (cuenta el elemento)?"""
    return spec.get("angulo") != "raro" and not spec.get("no_comida")


def _imagen(d: dict) -> Any:
    """Qué imagen es (para contar imágenes distintas): el número de la hoja o, si va por archivo (`media: "fotos/x.jpg"`
    o `{archivo: …}`), el archivo. 10-nov-2026: con `d.get("n", id(d))` las de archivo llevaban n=None y contaban todas
    como una sola («solo 1 imágenes aptas»)."""
    if d.get("n") is not None:
        return ("n", d["n"])
    return ("archivo", d.get("archivo") or id(d))


def reglas_pieza(spec: dict, medios: list[tuple[str, dict]], cands: list[dict] | None = None) -> tuple[list[str], list[str]]:
    """`medios`: [(tramo, analisis)] de cada imagen de la pieza en orden (tramo = «gancho», «golpe 1»…, «dónde»;
    análisis con `n` si es de la hoja y `frase` la voz del tramo). Devuelve (paradas, avisos)."""
    paradas, avisos = [], []
    for tramo, d in medios:
        que = f"foto #{d['n']}" if d.get("n") is not None else d.get("archivo", "imagen")
        if not d["apta"] and tramo != "dónde":   # el dónde, abajo
            paradas.append(f"{tramo}: {que} ({NOMBRE_CAT.get(d['cat'], d['cat'])}): {d['motivo']}")
        if d.get("cortado") and d["cat"] != "fachada" and tramo != "dónde":
            avisos.append(f"{tramo}: {que} lleva un texto grande cortado por el borde («{d['cortado'][0][:20]}»): si es "
                          "el nombre o un rótulo, otra foto o mueve `foco`")
        # el modelo de visión local (fotos_vlm, 10-nov-2026): dos cosas que el autor rechaza y que esta criba no ve. AVISO,
        # no parada (puede equivocarse; la última palabra es de quien monta)
        v = d.get("vlm") or {}
        if v.get("caras_reconocibles"):
            avisos.append(f"{tramo}: {que}: el modelo de visión ve caras reconocibles («{v.get('que_se_ve', '')[:60]}»): "
                          "mírala; si se reconoce a alguien, otra foto o mueve `foco`")
        if v.get("mesas_vacias_en_primer_plano"):
            avisos.append(f"{tramo}: {que}: el modelo de visión ve mesas vacías en primer plano "
                          f"(«{v.get('que_se_ve', '')[:60]}»): mírala; mejor otra")
        req = pide(d.get("frase", ""))
        if tramo.startswith("golpe") and req == "carta" and not (d["cat"] == "texto" and d.get("texto_alto", 0) >= TEXTO_LEGIBLE):
            paradas.append(f"{tramo}: la voz nombra la carta y {que} no enseña una carta que se lea: cambia la "
                           "frase o la foto")
        if tramo.startswith("golpe") and req == "terraza" and casa_frase(d, "an outdoor terrace with tables on the street") < -8:
            paradas.append(f"{tramo}: la voz nombra la terraza y {que} no la enseña: cambia la frase o la foto")
    # el dónde: UNA imagen; 1.º la fachada con el nombre entero y legible, 2.º una de ambiente con vida (valor_donde)
    donde = [d for t, d in medios if t == "dónde"]
    if len(donde) > 1:
        paradas.append(f"dónde: {len(donde)} imágenes; va UNA (fachada con el nombre entero o una de ambiente)")
    for d in donde:
        que = f"foto #{d['n']}" if d.get("n") is not None else d.get("archivo", "imagen")
        tipo, motivo = valor_donde(d)
        if not tipo:
            paradas.append(f"dónde: {que}: {motivo}. {sugerencia_donde(cands)}")
        elif tipo == "ambiente" and cands:
            fach = [c for c in cands if c.get("donde") == "fachada" and c.get("n") != d.get("n")]
            if fach:
                avisos.append(f"dónde: va una de ambiente y la foto #{fach[0]['n']} es la fachada con el nombre "
                              f"(«{fach[0]['rotulo']['leido'][:24]}») entera: va primero la fachada")
    # al menos 3 de comida/bebida en primer plano (restaurante o bar)
    if es_comida_local(spec):
        n_com = len({_imagen(d) for _, d in medios if d["cat"] in ("plato", "bebida") and d["apta"]})
        if n_com < MIN_COMIDA:
            paradas.append(f"solo {n_com} imágenes de comida o bebida en primer plano (mín. {MIN_COMIDA})")
    else:
        clave = spec.get("palabra_clave") or (spec.get("gancho") or {}).get("texto", "")
        elem = {_imagen(d) for _, d in medios
                if d["apta"] and d["cat"] in ("ambiente", "sala_vacia", "plato", "bebida", "texto")}
        if len(elem) < MIN_COMIDA:
            paradas.append(f"solo {len(elem)} imágenes aptas de «{clave}» (mín. {MIN_COMIDA})")
    # el mismo motivo: una sola fachada o rótulo por pieza (b25: el nombre cortado y luego el nombre bien)
    fach = [(t, d) for t, d in medios if d["cat"] == "fachada" and not d.get("pasa")]
    if len({_imagen(d) for _, d in fach}) > 1:
        paradas.append("dos imágenes de la fachada o el rótulo (" + ", ".join(f"{t} #{d.get('n')}" for t, d in fach)
                       + "): va una sola, entera y legible, en el dónde")
    # duplicados
    vistos: list[tuple[str, dict]] = []
    for tramo, d in medios:
        for t2, d2 in vistos:
            if d.get("n") is not None and d.get("n") == d2.get("n"):
                paradas.append(f"{tramo}: foto #{d['n']} repetida (ya va en {t2})")
                break
            if similitud(d, d2) >= DUP_SIM:
                paradas.append(f"{tramo}: foto #{d.get('n')} casi igual o del mismo motivo que #{d2.get('n')} "
                               f"({t2}, similitud {similitud(d, d2):.2f}): quita una")
                break
        vistos.append((tramo, d))
    # la frase y su imagen: aviso si la imagen queda en la cola de las candidatas para esa frase
    if cands:
        aptas = [c for c in cands if c["apta"]]
        for tramo, d in medios:
            fr = d.get("frase")
            if not fr or tramo == "dónde" or len(aptas) < 4:
                continue
            s = casa_frase(d, fr)
            otras = sorted(casa_frase(c, fr) for c in aptas)
            pct = sum(x < s for x in otras) / len(otras)
            if pct < CASA_FRASE:
                mejor = max(aptas, key=lambda c: casa_frase(c, fr))
                avisos.append(f"{tramo}: foto #{d.get('n')} casa poco con «{fr[:50]}» (percentil {pct:.0%}); la que "
                              f"más casa es la #{mejor['n']}")
    return paradas, avisos


def valor_donde(d: dict) -> tuple[str | None, str]:
    """¿Vale para el dónde? ("fachada" | "ambiente" | None, motivo). Necesita lo que añade formats/local al análisis:
    `encuadre` (modo cover|encuadre = el rótulo con el nombre entero y fuera de la ficha, la mascota y la llamada;
    no_cabe; sin = no se lee el nombre), `rotulo` y `precios`. `pasa:` no vale aquí."""
    enc = d.get("encuadre") or {}
    if d["cat"] == "fachada" or enc.get("yaml"):
        if enc.get("modo") in ("cover", "encuadre"):
            return "fachada", "ok"
        if enc.get("modo") == "no_cabe":
            return None, f"el rótulo «{(d.get('rotulo') or {}).get('leido', '')[:24]}» no cabe entero y legible ({enc.get('motivo')})"
        return None, ("fachada sin el nombre legible (el OCR no lo lee; si se ve entero, márcalo en el medio con "
                      "`rotulo: [x0, y0, x1, y1]` en fracciones de la foto)")
    if d.get("precios", 0) >= PRECIOS_MAX:
        return None, "cartel o pizarra con precios"
    if d["cat"] == "ambiente" and d["apta"] and not d.get("pasa"):
        return "ambiente", "ok"
    if d["cat"] == "sala_vacia" and d["apta"] and not d.get("pasa"):      # solo en `raro`: la sala ES lo que se cuenta
        return "ambiente", "ok (raro)"
    return None, (f"es {NOMBRE_CAT.get(d['cat'], d['cat'])}" + (f" ({d['motivo']})" if d["motivo"] != "ok" and not d.get("pasa") else "")
                  + ": en el dónde va la fachada con el nombre o una de ambiente con vida (nunca sala o mesas vacías, "
                  "un plato de cerca ni un cartel de precios)")


def sugerencia_donde(cands: list[dict] | None) -> str:
    if not cands:
        return ""
    fach = [c for c in cands if c.get("donde") == "fachada"]
    amb = [c for c in cands if c.get("donde") == "ambiente"]
    if fach:
        return "Fachada con el nombre entero: " + ", ".join(f"#{c['n']} («{c['rotulo']['leido'][:20]}»)" for c in fach[:3])
    if amb:
        return ("No hay fachada con el nombre legible; de ambiente con vida: "
                + ", ".join(f"#{c['n']}" for c in sorted(amb, key=lambda c: -c["nota"])[:3]))
    return ("NINGUNA foto de la hoja vale para el dónde (ni fachada con el nombre ni ambiente con vida): busca más "
            "(`local.py fotos --refrescar`), pon un archivo propio o marca el rótulo a mano con `rotulo:`")


def reparto(spec: dict, cands: list[dict]) -> dict[str, list[int]]:
    """Propuesta imagen→golpe: el gancho, la apta más apetecible (comida si es de comer); cada golpe, la apta libre que
    más casa con su voz; el dónde, la mejor fachada con el nombre entero (o la mejor de ambiente)."""
    aptas = [c for c in cands if c["apta"]]
    usadas: list[dict] = []

    def libre(c: dict) -> bool:
        return all(c["n"] != u["n"] and similitud(c, u) < DUP_SIM for u in usadas)

    out: dict[str, list[int]] = {}
    comida = es_comida_local(spec)
    g = [c for c in aptas if (c["cat"] in ("plato", "bebida")) == comida or not comida]
    g = sorted(g or aptas, key=lambda c: -(c["nota"] + 2 * casa_frase(c, (spec.get("gancho") or {}).get("voz", "")) / 10))
    for c in g[:2]:
        if libre(c) and c["cat"] != "fachada":
            usadas.append(c)
            out.setdefault("gancho", []).append(c["n"])
    for k, gp in enumerate(spec.get("golpes") or [], 1):
        fr = gp.get("voz", "")
        libres = [c for c in aptas if libre(c) and c["cat"] != "fachada"] or [c for c in aptas if libre(c)]
        if not libres:
            out[f"golpe {k}"] = []
            continue
        c = max(libres, key=lambda c: casa_frase(c, fr) + c["nota"] / 5)
        usadas.append(c)
        out[f"golpe {k}"] = [c["n"]]
    if any("donde" in c for c in cands):      # marcadas por formats/local.marcar_donde (nombre legible y encuadre)
        fach = ([c for c in cands if c.get("donde") == "fachada" and libre(c)]
                or [c for c in cands if c.get("donde") == "ambiente" and libre(c)])
    else:
        fach = ([c for c in aptas if c["cat"] == "fachada" and libre(c) and not c.get("cortado")]
                or [c for c in aptas if c["cat"] == "ambiente" and libre(c)])
    out["dónde"] = [max(fach, key=lambda c: c["nota"])["n"]] if fach else []
    return out
