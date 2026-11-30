"""Clips de VÍDEO REAL de bancos libres para el fondo de las escenas (engine/production/fondo_video.py).

el autor (27-oct-2026): vídeos de lugares de Madrid con el oso narrando, «con imágenes y vídeos de calidad combinados con
ilustraciones: imágenes de los sitios e ilustraciones de calidad de cómo llegar». La referencia (Ddvhz0WgHA2) corta a
un clip real del sitio cada ~2 s.

    # 1) buscar: candidatos de Pexels y Pixabay (y Wikimedia Commons con --commons), hoja de contacto numerada
    scripts\\python-gpu.cmd scripts\\clips.py buscar <marca> <pieza> "toledo spain" [--slug toledo] [--n 8] [--vertical] [--min-alto 1080] [--commons] [--sin-filtro]
    #    mirar fotos/_clips_<slug>.jpg (duración, resolución, fuente, autor y avisos de gente o texto) y elegir:
    # 2) bajar los elegidos (mejor resolución hasta 4K, sin audio) a fotos/<slug>_N.mp4, con su ficha en fotos/_clips.json
    scripts\\python-gpu.cmd scripts\\clips.py bajar <marca> <pieza> --slug toledo --elegir 0,3
    # 3) (opcional) qué recorte 9:16 da cada `foco`: fotos/_encuadre_<clip>.jpg
    scripts\\python-gpu.cmd scripts\\clips.py encuadre <marca> <pieza> fotos/toledo_1.mp4 [--focos 0,0.25,0.5,0.75,1]

Qué mira `buscar` de cada candidato (con una vista previa pequeña, sin bajar el clip entero):
  - gente en primer plano: un fotograma por segundo por el detector de personas (RT-DETR de fotos_calidad, con el
    cerrojo «gpu»), con los umbrales de las fotos de lugares (fotos_maps: ≥1 % del cuadro, ≥8 % del alto, o cortado
    por el borde con ≥0,4 %). Sale en rojo en la hoja con los segundos en que aparece;
  - marcas de agua y texto sobreimpreso: OCR (RapidOCR) en tres fotogramas;
  - resolución útil en vertical: alto del recorte 9:16 (un 1920x1080 horizontal da 1080 px y se amplía 1,8x: blando;
    un 4K horizontal da 2160; un vertical 1080x1920, 1920);
  - Pixabay marca los generados con IA: fuera.
Licencias: Pexels License y Pixabay Content License permiten uso comercial sin atribución obligatoria; Commons, la de
cada archivo (CC BY / BY-SA: atribución obligatoria). Se apunta siempre fuente, página, autor y licencia en
fotos/_clips.json, y el formato lo pone en el texto del post («🎥 Vídeos: …»).
Caché (fuera de git) en brands/_shared/cache/clips/<fuente>_<id>/: vista previa, fotogramas y análisis.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from dotenv import load_dotenv  # noqa: E402

load_dotenv(_REPO_ROOT / ".env", override=True)

import requests  # noqa: E402

from engine.core.paths import brands_root, pieza_dir  # noqa: E402
from engine.production.assembler import ffmpeg_bin  # noqa: E402

CACHE = brands_root() / "_shared" / "cache" / "clips"
UA = {"User-Agent": "content-engine/1.0 (videos cortos; clips de bancos libres)"}
LADO_MAX = 4096                   # hasta 4K: más no aporta en 1080x1920 y pesa mucho
LICENCIAS = {"pexels": ("Pexels License", "https://www.pexels.com/license/"),
             "pixabay": ("Pixabay Content License", "https://pixabay.com/service/license-summary/")}
# gente en primer plano: los umbrales del perfil «lugar» de engine/production/fotos_maps.py (26-oct-2026)
CONF_PERSONA, AREA_GRANDE, ALTO_GRANDE, AREA_BORDE = 0.5, 0.01, 0.08, 0.004
_MARCA_AGUA = re.compile(r"©|@|www\.|https?:|\.com\b|\.es\b|pexels|pixabay|shutterstock|getty|istock|storyblocks|"
                         r"envato|pond5|adobe ?stock", re.I)


def _norm(txt: str) -> str:
    t = unicodedata.normalize("NFKD", txt or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "_", t).strip("_")


def _autor(nombre: str) -> str:
    """Nombre del autor para el crédito: sin emojis ni el eslogan de detrás de «|» («Mike Art 🎥 Visual Creator |
    Photography and Video 📸» → «Mike Art Visual Creator»)."""
    limpio = "".join(ch for ch in (nombre or "").split("|")[0] if ord(ch) < 0x2000 or ch.isalpha())
    return re.sub(r"\s+", " ", limpio).strip(" ·-") or (nombre or "").strip()


def _get(url: str, **kw: Any) -> requests.Response:
    r = requests.get(url, timeout=kw.pop("timeout", 30), headers={**UA, **kw.pop("headers", {})}, **kw)
    r.raise_for_status()
    return r


# ---------- buscar en cada banco ----------

def _archivo(url: str, w: Any, h: Any, fps: Any = None, tam: Any = None) -> dict[str, Any]:
    return {"url": url, "ancho": int(w or 0), "alto": int(h or 0), "fps": float(fps or 0) or None, "bytes": tam}


def _pexels(q: str, n: int, vertical: bool) -> list[dict[str, Any]]:
    clave = os.environ.get("PEXELS_API_KEY")
    if not clave:
        print("Pexels: falta PEXELS_API_KEY en .env")
        return []
    params = {"query": q, "per_page": min(80, max(15, n * 3))}
    if vertical:
        params["orientation"] = "portrait"
    datos = _get("https://api.pexels.com/videos/search", headers={"Authorization": clave}, params=params).json()
    out = []
    for v in datos.get("videos", []):
        arch = [_archivo(f["link"], f.get("width"), f.get("height"), f.get("fps")) for f in v.get("video_files", [])
                if f.get("link") and (f.get("file_type") or "video/mp4").startswith("video/")]
        if not arch:
            continue
        titulo = re.sub(r"-\d+/?$", "", v.get("url", "").rstrip("/").rsplit("/", 1)[-1]).replace("-", " ")
        out.append({"fuente": "pexels", "id": str(v["id"]), "pagina": v.get("url"), "titulo": titulo,
                    "autor": (v.get("user") or {}).get("name", "").strip(), "autor_url": (v.get("user") or {}).get("url"),
                    "dur": float(v.get("duration") or 0), "archivos": arch, "ia": False,
                    "miniatura": v.get("image")})
    return out


def _pixabay(q: str, n: int, vertical: bool) -> list[dict[str, Any]]:
    clave = os.environ.get("PIXABAY_API_KEY")
    if not clave:
        print("Pixabay: falta PIXABAY_API_KEY en .env")
        return []
    datos = _get("https://pixabay.com/api/videos/", params={"key": clave, "q": q[:100], "per_page": min(200, max(10, n * 3)),
                                                             "safesearch": "true"}).json()
    # Pixabay devuelve también lo que solo casa con una palabra («toledo spain» trae olas de Lanzarote): se quedan los
    # que llevan todas las palabras de la consulta en sus etiquetas (o, si no queda ninguno, la primera)
    palabras = [w for w in _norm(q).split("_") if len(w) >= 3]
    hits = datos.get("hits", [])
    for exigir in (palabras, palabras[:1]):
        casan = [h for h in hits if all(w in _norm(h.get("tags", "")).split("_") for w in exigir)]
        if casan:
            break
    out = []
    for h in casan:
        vids = h.get("videos") or {}
        arch = [_archivo(x["url"], x.get("width"), x.get("height"), None, x.get("size"))
                for x in vids.values() if x and x.get("url") and x.get("width")]
        if not arch:
            continue
        out.append({"fuente": "pixabay", "id": str(h["id"]), "pagina": h.get("pageURL"), "titulo": h.get("tags", ""),
                    "autor": (h.get("user") or "").strip(), "autor_url": h.get("userURL"),
                    "dur": float(h.get("duration") or 0), "archivos": arch, "ia": bool(h.get("isAiGenerated")),
                    "miniatura": (vids.get("tiny") or {}).get("thumbnail")})
    return out


def _commons(q: str, n: int) -> list[dict[str, Any]]:
    """Vídeos de Wikimedia Commons (licencia por archivo; casi todos ≤1080p, largos y con gente: rara vez sirven)."""
    datos = _get("https://commons.wikimedia.org/w/api.php", params={
        "action": "query", "format": "json", "generator": "search", "gsrsearch": f"{q} filetype:video",
        "gsrnamespace": "6", "gsrlimit": str(min(50, max(10, n * 3))), "prop": "videoinfo",
        "viprop": "url|size|mime|extmetadata|derivatives"}).json()
    out = []
    for p in sorted(((datos.get("query") or {}).get("pages") or {}).values(), key=lambda p: p.get("index", 999)):
        vi = (p.get("videoinfo") or [{}])[0]
        dur = float(vi.get("duration") or 0)
        if not dur or dur > 180:          # entrevistas, paseos de una hora…
            continue
        meta = vi.get("extmetadata") or {}
        autor = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", (meta.get("Artist") or {}).get("value", ""))).strip()
        arch = [_archivo(vi["url"], vi.get("width"), vi.get("height"))] + [
            _archivo(d["src"], d.get("width"), d.get("height")) for d in vi.get("derivatives") or [] if d.get("src")]
        out.append({"fuente": "commons", "id": p["title"].removeprefix("File:"), "pagina": vi.get("descriptionurl"),
                    "titulo": p["title"].removeprefix("File:"), "autor": autor[:80] or "Wikimedia Commons",
                    "autor_url": None, "dur": dur, "archivos": arch, "ia": False,
                    "licencia": (meta.get("LicenseShortName") or {}).get("value", ""),
                    "licencia_url": (meta.get("LicenseUrl") or {}).get("value", "")})
    return out


def _mejor(c: dict[str, Any]) -> dict[str, Any]:
    """El archivo más grande que no pase de 4K (lado largo)."""
    validos = [a for a in c["archivos"] if max(a["ancho"], a["alto"]) <= LADO_MAX] or c["archivos"]
    return max(validos, key=lambda a: (a["ancho"] * a["alto"], a["fps"] or 0))


def _previa(c: dict[str, Any]) -> dict[str, Any]:
    """El archivo pequeño para mirar el clip (lado corto ≥360 px): el menor que llegue."""
    ok = [a for a in c["archivos"] if min(a["ancho"], a["alto"]) >= 360]
    return min(ok or c["archivos"], key=lambda a: a["ancho"] * a["alto"])


def _alto_916(a: dict[str, Any]) -> int:
    """Alto del recorte 9:16 que da el archivo (lo que se amplía hasta 1920)."""
    return int(min(a["alto"], a["ancho"] * 16 / 9))


# ---------- mirar cada candidato (vista previa, gente, texto) ----------

def _carpeta(c: dict[str, Any]) -> Path:
    return CACHE / f"{c['fuente']}_{_norm(c['id'])[:60]}"


def _fotogramas(c: dict[str, Any]) -> list[tuple[float, Path]]:
    """Baja la vista previa y saca un fotograma por segundo (como mucho 30, repartidos), a 640 px de ancho."""
    d = _carpeta(c)
    d.mkdir(parents=True, exist_ok=True)
    marca = d / "_fotogramas.json"
    if marca.exists():
        return [(t, d / n) for t, n in json.loads(marca.read_text(encoding="utf-8"))]
    previa = d / "previa.bin"
    if not previa.exists():
        r = requests.get(_previa(c)["url"], timeout=120, headers=UA, stream=True)
        r.raise_for_status()
        with open(previa.with_suffix(".part"), "wb") as f:
            for trozo in r.iter_content(1 << 16):
                f.write(trozo)
        previa.with_suffix(".part").replace(previa)
    cada = max(1.0, (c["dur"] or 1) / 30)
    for p in d.glob("f_*.jpg"):
        p.unlink()
    subprocess.run([ffmpeg_bin(), "-y", "-v", "error", "-i", str(previa), "-vf", f"fps=1/{cada:.3f},scale=640:-2",
                    "-q:v", "3", str(d / "f_%03d.jpg")], capture_output=True, timeout=300, stdin=subprocess.DEVNULL)
    fotos = sorted(d.glob("f_*.jpg"))
    lista = [(round(i * cada, 1), p.name) for i, p in enumerate(fotos)]
    marca.write_text(json.dumps(lista), encoding="utf-8")
    return [(t, d / n) for t, n in lista]


def _analizar(c: dict[str, Any], fotos: list[tuple[float, Path]]) -> dict[str, Any]:
    """Gente (todos los fotogramas) y texto (tres): {gente: [{t, area, alto, caja, grande}], segundos_gente, textos}.
    Va dentro del cerrojo «gpu» (lo pone quien llama)."""
    import numpy as np
    from PIL import Image

    from engine.production.fotos_calidad import _ocr, _personas_cajas
    d = _carpeta(c)
    cache = d / "_analisis.json"
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    gente, textos = [], []
    for t, p in fotos:
        im = Image.open(p).convert("RGB")
        for caja in _personas_cajas(im):
            if caja["conf"] < CONF_PERSONA:
                continue
            caja["grande"] = (caja["area"] >= AREA_GRANDE or caja["alto"] >= ALTO_GRANDE
                              or (caja["borde"] and caja["area"] >= AREA_BORDE))
            gente.append({"t": t, **caja})
    for t, p in [fotos[0], fotos[len(fotos) // 2], fotos[-1]] if fotos else []:
        res, _ = _ocr()(np.asarray(Image.open(p).convert("RGB"))[:, :, ::-1].copy())   # BGR, como espera RapidOCR
        # con letras o cifras latinas: sobre tejados y piedra el OCR a veces «lee» caracteres chinos que no están
        textos += [r[1].strip() for r in (res or []) if r and float(r[2]) >= 0.6 and len(re.findall(r"[A-Za-z0-9]", r[1])) >= 3]
    a = {"gente": gente, "segundos_gente": sorted({g["t"] for g in gente if g["grande"]}),
         "textos": list(dict.fromkeys(textos))[:8], "marca_agua": any(_MARCA_AGUA.search(x) for x in textos)}
    cache.write_text(json.dumps(a, ensure_ascii=False), encoding="utf-8")
    return a


def _repetidos(cands: list[dict[str, Any]]) -> None:
    """El mismo clip subido a dos bancos (pasa: La Doncella tiene Toledo en Pexels y en Pixabay): huella del fotograma
    del medio y duración parecida → `repetido_de` en el segundo."""
    from engine.production.fotos_calidad import _dhash
    huellas = []
    for c in cands:
        f = c.get("_fotos") or []
        huellas.append(_dhash(Path(f[len(f) // 2][1])) if f else None)
    for j, c in enumerate(cands):
        for i in range(j):
            if huellas[i] is not None and huellas[j] is not None and abs(cands[i]["dur"] - c["dur"]) <= 1.5 \
                    and bin(huellas[i] ^ huellas[j]).count("1") <= 12:
                c["repetido_de"] = i
                break


def _avisos(c: dict[str, Any]) -> list[str]:
    av = [f"= #{c['repetido_de']} (el mismo clip en otro banco)"] if c.get("repetido_de") is not None else []
    if c.get("ia"):
        av.append("generado con IA")
    seg = c.get("segundos_gente") or []
    if seg:
        av.append(f"GENTE en primer plano ({len(seg)} de {c.get('n_fotos', '?')} fotogramas: {seg[0]:g}-{seg[-1]:g} s)")
    elif c.get("gente"):
        av.append("gente lejana")
    if c.get("marca_agua"):
        av.append("MARCA DE AGUA")
    elif c.get("textos"):
        av.append("texto: " + " · ".join(c["textos"])[:60])
    if c["alto_916"] < 1700:   # 1080 (un 1920x1080 horizontal) se ve blando; 1440, aceptable
        av.append(f"{'blando' if c['alto_916'] < 1300 else 'justo'} en 9:16 ({c['alto_916']} px → se amplía "
                  f"{1920 / max(1, c['alto_916']):.1f}x)")
    return av


# ---------- hoja de contacto ----------

def _fuente(tam: int):
    from PIL import ImageFont
    for nombre in ("arialbd.ttf", "arial.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(nombre, tam)
        except OSError:
            continue
    return ImageFont.load_default()


def hoja(cands: list[dict[str, Any]], dest: Path, caja: int = 330, por_fila: int = 2) -> Path:
    """Cada candidato: tres fotogramas (inicio, mitad, final) con el recorte 9:16 centrado en blanco y la gente en rojo
    (grande) o naranja (lejana), el número grande y debajo duración, resolución, fps, alto del 9:16, fuente, autor y
    avisos."""
    from PIL import Image, ImageDraw
    pad, alto_txt = 10, 84
    ancho_c = 3 * caja + 4 * pad

    def alto_img(c: dict[str, Any]) -> int:   # lo que ocupan sus fotogramas (horizontales: menos que la caja)
        f = c.get("_fotos") or []
        if not f:
            return caja // 2
        w, h = Image.open(f[0][1]).size
        return int(h * min(caja / w, caja / h))
    filas = [cands[i:i + por_fila] for i in range(0, len(cands), por_fila)]
    altos = [max(alto_img(c) for c in fila) + alto_txt + 2 * pad for fila in filas]
    out = Image.new("RGB", (por_fila * ancho_c, max(1, sum(altos))), (24, 24, 28))
    f_num, f_txt, f_peq = _fuente(46), _fuente(19), _fuente(16)
    for n, c in enumerate(cands):
        fila = n // por_fila
        x0, y0 = (n % por_fila) * ancho_c, sum(altos[:fila])
        caja_y = altos[fila] - alto_txt - 2 * pad
        fotos = [Path(p) for _, p in c.get("_fotos", [])]
        elegidas = [fotos[0], fotos[len(fotos) // 2], fotos[-1]] if fotos else []
        tiempos = [t for t, _ in c.get("_fotos", [])]
        for j, p in enumerate(elegidas):
            im = Image.open(p).convert("RGB")
            w, h = im.size
            esc = min(caja / w, caja_y / h)
            im = im.resize((max(1, int(w * esc)), max(1, int(h * esc))))
            d = ImageDraw.Draw(im)
            iw, ih = im.size
            if iw / ih > 9 / 16 + 0.02:          # recorte 9:16 centrado
                cw = ih * 9 / 16
                d.rectangle([(iw - cw) / 2, 0, (iw + cw) / 2, ih - 1], outline=(255, 255, 255), width=2)
            t = tiempos[[0, len(fotos) // 2, len(fotos) - 1][j]]
            for g in c.get("gente") or []:
                if abs(g["t"] - t) < 0.05:
                    a, b, cc, dd = g["caja"]
                    d.rectangle([a * iw, b * ih, cc * iw, dd * ih], outline=(255, 40, 40) if g["grande"] else (255, 160, 0),
                                width=3 if g["grande"] else 2)
            d.text((5, ih - 22), f"{t:g} s", fill=(255, 255, 255), font=f_peq, stroke_width=2, stroke_fill=(0, 0, 0))
            out.paste(im, (x0 + pad + j * (caja + pad) + (caja - iw) // 2, y0 + pad + (caja_y - ih) // 2))
        d = ImageDraw.Draw(out)
        d.text((x0 + pad + 6, y0 + pad + 2), f"{n}", fill=(255, 220, 60), font=f_num, stroke_width=3, stroke_fill=(0, 0, 0))
        m = c["mejor"]
        ty = y0 + pad + caja_y + 6
        fps = f" · {m['fps']:g} fps" if m.get("fps") else ""
        d.text((x0 + pad, ty), f"#{n}  {c['fuente']} · {c['dur']:.0f} s · {m['ancho']}x{m['alto']}{fps} · "
                               f"9:16 → {c['alto_916']} px", fill=(235, 235, 235), font=f_txt)
        d.text((x0 + pad, ty + 25), f"{c['autor'][:40]} · {c['titulo'][:60]}", fill=(170, 170, 180), font=f_peq)
        av = _avisos(c)
        grave = any(x.startswith(("GENTE", "MARCA", "generado")) for x in av)
        d.text((x0 + pad, ty + 48), (" · ".join(av) or "sin avisos")[:120],
               fill=(255, 90, 90) if grave else ((240, 200, 90) if av else (110, 220, 140)), font=f_peq)
    dest.parent.mkdir(parents=True, exist_ok=True)
    out.save(dest, quality=88)
    return dest


# ---------- comandos ----------

def _intercalar(listas: list[list[dict[str, Any]]], n: int) -> list[dict[str, Any]]:
    out, i = [], 0
    while len(out) < n and any(i < len(lst) for lst in listas):
        for lst in listas:
            if i < len(lst) and len(out) < n:
                out.append(lst[i])
        i += 1
    return out


def cmd_buscar(a: argparse.Namespace) -> int:
    from engine.core.cerrojo import cerrojo
    pdir = pieza_dir(a.marca, a.pieza)
    if not pdir.exists():
        raise SystemExit(f"no existe la pieza {pdir}")
    slug = a.slug or _norm(a.consulta)[:24] or "clip"
    listas, ia = [], 0
    for nombre, fn in (("pexels", lambda: _pexels(a.consulta, a.n, a.vertical)),
                       ("pixabay", lambda: _pixabay(a.consulta, a.n, a.vertical)),
                       *((("commons", lambda: _commons(a.consulta, a.n)),) if a.commons else ())):
        try:
            cands = fn()
        except requests.RequestException as e:
            print(f"{nombre}: falló la búsqueda ({type(e).__name__})")
            cands = []
        buenos = []
        for c in cands:
            c["mejor"] = _mejor(c)
            c["alto_916"] = _alto_916(c["mejor"])
            if c["ia"]:
                ia += 1
                continue
            if c["mejor"]["alto"] < a.min_alto or (a.vertical and c["mejor"]["alto"] <= c["mejor"]["ancho"]):
                continue
            buenos.append(c)
        print(f"{nombre}: {len(cands)} resultados, {len(buenos)} pasan (alto ≥ {a.min_alto}"
              f"{', verticales' if a.vertical else ''})")
        listas.append(buenos)
    if ia:
        print(f"fuera {ia} generados con IA (Pixabay los marca)")
    cands = _intercalar(listas, a.n)
    if not cands:
        print("ningún candidato: prueba otra consulta (en inglés suele haber más: «toledo spain», «segovia aqueduct»)")
        return 1
    def _fotogramas_o_nada(c: dict[str, Any]) -> list[tuple[float, Path]]:
        # Pixabay devuelve 429 a ratos: ese candidato se cae de la hoja en vez de tumbar la búsqueda entera
        for espera in (0, 5, 15):
            time.sleep(espera)
            try:
                return _fotogramas(c)
            except requests.HTTPError as e:
                if e.response is None or e.response.status_code != 429:
                    raise
        print(f"  {c['fuente']} {c['id']}: 429 (demasiadas peticiones), fuera de la hoja")
        return []

    with ThreadPoolExecutor(6) as ex:                       # vistas previas y fotogramas, en paralelo
        fotos = list(ex.map(_fotogramas_o_nada, cands))
    quedan = [(c, f) for c, f in zip(cands, fotos) if f]
    cands, fotos = [c for c, _ in quedan], [f for _, f in quedan]
    for c, f in zip(cands, fotos):
        c["_fotos"] = [(t, str(p)) for t, p in f]
        c["n_fotos"] = len(f)
    _repetidos(cands)
    if not a.sin_filtro:
        with cerrojo("gpu", f"clips {a.marca}/{a.pieza} {slug}"):
            for c, f in zip(cands, fotos):
                c.update(_analizar(c, f))
    fdir = pdir / "fotos"
    destino = hoja(cands, fdir / f"_clips_{slug}.jpg")
    guardar = [{k: v for k, v in c.items() if k != "_fotos"} | {"_fotos": c["_fotos"], "consulta": a.consulta}
               for c in cands]
    (fdir / f"_clips_{slug}.json").write_text(json.dumps(guardar, ensure_ascii=False, indent=1), encoding="utf-8")
    for n, c in enumerate(cands):
        m = c["mejor"]
        print(f"  {n:2d} {c['fuente']:8} {c['dur']:5.0f} s {m['ancho']}x{m['alto']:<5} 9:16→{c['alto_916']:<5} "
              f"{c['autor'][:22]:22} {c['titulo'][:40]:40} {' · '.join(_avisos(c))}")
    print(f"\nHoja: {destino.relative_to(_REPO_ROOT)}\nBajar: scripts\\python-gpu.cmd scripts\\clips.py bajar "
          f"{a.marca} {a.pieza} --slug {slug} --elegir 0,1")
    return 0


def _bajar_archivo(url: str, dest: Path) -> None:
    r = requests.get(url, timeout=600, headers=UA, stream=True)
    r.raise_for_status()
    with open(dest, "wb") as f:
        for trozo in r.iter_content(1 << 20):
            f.write(trozo)


def _sin_audio(src: Path, dest: Path, recodificar: bool) -> None:
    """Deja el clip sin audio en MP4: copia del vídeo tal cual (los de Pexels y Pixabay ya son H.264) o, si no se
    puede (webm de Commons), a H.264 con calidad alta."""
    base = [ffmpeg_bin(), "-y", "-v", "error", "-i", str(src), "-map", "0:v:0", "-an", "-movflags", "+faststart"]
    if not recodificar:
        r = subprocess.run(base + ["-c:v", "copy", str(dest)], capture_output=True, text=True, timeout=600,
                           stdin=subprocess.DEVNULL)
        if r.returncode == 0:
            return
    r = subprocess.run(base + ["-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p", str(dest)],
                       capture_output=True, text=True, timeout=3600, stdin=subprocess.DEVNULL)
    if r.returncode != 0:
        raise RuntimeError(f"FFmpeg no pudo dejar el clip en MP4: {(r.stderr or '')[-400:]}")


def cmd_bajar(a: argparse.Namespace) -> int:
    from engine.production.fondo_video import info
    fdir = pieza_dir(a.marca, a.pieza) / "fotos"
    cand_json = fdir / f"_clips_{a.slug}.json"
    if not cand_json.exists():
        raise SystemExit(f"no hay búsqueda con --slug {a.slug} ({cand_json.name}): primero `buscar`")
    cands = json.loads(cand_json.read_text(encoding="utf-8"))
    reg_p = fdir / "_clips.json"
    reg = json.loads(reg_p.read_text(encoding="utf-8")) if reg_p.exists() else {}
    for idx in [int(x) for x in a.elegir.split(",") if x.strip()]:
        if not 0 <= idx < len(cands):
            print(f"#{idx}: no está en la hoja (0-{len(cands) - 1})")
            continue
        c = cands[idx]
        ya = next((k for k, v in reg.items() if v.get("fuente") == c["fuente"] and v.get("id") == c["id"]
                   and (fdir / k).exists()), None)
        if ya:
            print(f"#{idx}: ya bajado como fotos/{ya}")
            continue
        k = 1
        while (fdir / f"{a.slug}_{k}.mp4").exists():
            k += 1
        dest = fdir / f"{a.slug}_{k}.mp4"
        m = c["mejor"]
        tmp = fdir / f"_bajando_{a.slug}_{k}.part"
        print(f"#{idx}: {c['fuente']} {m['ancho']}x{m['alto']} → fotos/{dest.name} …", flush=True)
        try:
            _bajar_archivo(m["url"], tmp)
            _sin_audio(tmp, dest, recodificar=c["fuente"] == "commons")
        finally:
            tmp.unlink(missing_ok=True)
        inf = info(dest)
        lic, lic_url = LICENCIAS.get(c["fuente"], (c.get("licencia", ""), c.get("licencia_url", "")))
        reg[dest.name] = {"fuente": c["fuente"], "id": c["id"], "pagina": c.get("pagina"), "titulo": c.get("titulo"),
                          "autor": _autor(c.get("autor", "")), "autor_url": c.get("autor_url"), "licencia": lic,
                          "licencia_url": lic_url, "descarga": m["url"], "ancho": inf["ancho"], "alto": inf["alto"],
                          "fps": inf["fps"], "duracion": round(inf["dur"], 2), "consulta": c.get("consulta"),
                          "hoja": f"_clips_{a.slug}.jpg #{idx}", "avisos": _avisos(c),
                          "fecha": dt.date.today().isoformat()}
        mb = dest.stat().st_size / 1e6
        print(f"   ok: {inf['ancho']}x{inf['alto']} · {inf['fps']:g} fps · {inf['dur']:.1f} s · {mb:.0f} MB · "
              f"{c.get('autor')} ({lic})")
        print(f"   en la pieza:  fondo: {{video: fotos/{dest.name}, desde: 0, foco: 0.5}}")
    reg_p.write_text(json.dumps(reg, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Ficha de cada clip (autor y licencia para el post): {reg_p.relative_to(_REPO_ROOT)}")
    return 0


def cmd_encuadre(a: argparse.Namespace) -> int:
    """Recortes 9:16 del clip con varios `foco` en tres momentos: para elegir el foco a ojo."""
    from io import BytesIO

    from PIL import Image, ImageDraw

    from engine.production.fondo_video import _encuadre, info
    pdir = pieza_dir(a.marca, a.pieza)
    clip = Path(a.clip) if Path(a.clip).is_absolute() else pdir / a.clip
    inf = info(clip)
    focos = [float(x) for x in a.focos.split(",")]
    ts = [inf["dur"] * x for x in (0.1, 0.5, 0.9)]
    alto_c = 400
    ancho_c = alto_c * 9 // 16
    out = Image.new("RGB", (len(focos) * (ancho_c + 8) + 8, len(ts) * (alto_c + 8) + 40), (24, 24, 28))
    d = ImageDraw.Draw(out)
    f = _fuente(20)
    for j, fo in enumerate(focos):
        d.text((8 + j * (ancho_c + 8), 8), f"foco {fo:g}", fill=(255, 220, 60), font=f)
    for i, t in enumerate(ts):
        r = subprocess.run([ffmpeg_bin(), "-v", "error", "-ss", f"{t:.2f}", "-i", str(clip), "-frames:v", "1", "-f",
                            "image2pipe", "-c:v", "png", "-"], capture_output=True, timeout=120, stdin=subprocess.DEVNULL)
        im = Image.open(BytesIO(r.stdout)).convert("RGB")
        for j, fo in enumerate(focos):
            cw, ch, x, y = _encuadre(im.width, im.height, a.zoom, fo, 0.5)
            rec = im.crop((x, y, x + cw, y + ch)).resize((ancho_c, alto_c))
            out.paste(rec, (8 + j * (ancho_c + 8), 40 + i * (alto_c + 8)))
    dest = pdir / "fotos" / f"_encuadre_{clip.stem}.jpg"
    out.save(dest, quality=88)
    print(f"{dest.relative_to(_REPO_ROOT)}  ({inf['ancho']}x{inf['alto']}, {inf['dur']:.1f} s, zoom {a.zoom:g})")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("buscar")
    b.add_argument("marca")
    b.add_argument("pieza")
    b.add_argument("consulta")
    b.add_argument("--slug", help="nombre corto (toledo): la hoja y luego los clips, fotos/<slug>_N.mp4")
    b.add_argument("--n", type=int, default=8, help="candidatos en la hoja (entre todos los bancos)")
    b.add_argument("--vertical", action="store_true", help="solo clips verticales")
    b.add_argument("--min-alto", type=int, default=1080, help="alto mínimo del archivo más grande")
    b.add_argument("--commons", action="store_true", help="también vídeos de Wikimedia Commons")
    b.add_argument("--sin-filtro", action="store_true", help="sin detector de personas ni OCR")
    j = sub.add_parser("bajar")
    j.add_argument("marca")
    j.add_argument("pieza")
    j.add_argument("--slug", required=True)
    j.add_argument("--elegir", required=True, help="índices de la hoja: 0,3")
    e = sub.add_parser("encuadre")
    e.add_argument("marca")
    e.add_argument("pieza")
    e.add_argument("clip", help="fotos/toledo_1.mp4 (relativo a la pieza)")
    e.add_argument("--focos", default="0,0.25,0.5,0.75,1")
    e.add_argument("--zoom", type=float, default=1.0)
    a = ap.parse_args()
    return {"buscar": cmd_buscar, "bajar": cmd_bajar, "encuadre": cmd_encuadre}[a.cmd](a)


if __name__ == "__main__":
    raise SystemExit(main())
