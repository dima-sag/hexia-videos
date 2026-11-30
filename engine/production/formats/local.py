"""Formato LOCAL (10-nov-2026): reel de UN SOLO SITIO (restaurante, bar, local, experiencia), 15-25 s, para las cuentas
de ciudad, comentado por la mascota de la marca. Es una plantilla: una pieza = un pieza.yaml pequeño + fotos o clips
elegidos. Manual para productores: formats/LOCAL_SKILL.md.

Por qué: las infografías de listas (m30-m32, b18) hicieron 527-2.622 vistas con el 60-70 % fuera en 3 s. En Madrid
gana un sitio por vídeo con precio, novedad, algo raro que se ve o una joya con anzuelo, y comida real en movimiento.

Estructura (todo a sangre, cada imagen con zoom o paneo lento continuo, ninguna quieta):
  gancho (0-2,5 s)   la mejor imagen + texto grande (≤8 palabras) + el elemento del ángulo, visibles en el fotograma 0
  golpes (×3)        una imagen distinta y un hecho por golpe (voz ≤12 palabras), subtítulos palabra a palabra
  donde              barrio y metro + ficha (nombre, nota con un decimal, reseñas redondeadas, precio verificado) y
                     fundido al fotograma 0 del gancho: bucle sin pantalla final
Ángulos (`angulo:`), cada uno con su elemento en el gancho:
  precio    el precio gigante con un trazo debajo (solo si `precio.fuente`)
  apertura  sello rectangular de doble borde «RECIÉN ABIERTO» (o `gancho.sello`)
  raro      visor de cámara (cuatro esquinas) sobre lo raro de la imagen (`gancho.foco`)
  joya      sello redondo con el anzuelo («DESDE / 1973»)
Variación entre piezas: tema de color (infografia_temas, por defecto sale del id), lado de la mascota (izda/dcha, del id)
y su primer gesto (temático según el ángulo y distinto del primero de las 3 piezas anteriores de la marca: `avisos`).

Reutiliza infografia_video (voz cacheada, Whisper, capas HTML, subtítulos, audio a -14 LUFS) y presentador.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import subprocess
from pathlib import Path
from typing import Any

import yaml

from engine.core.paths import brand_root, repo_root, salida_pieza
from engine.production.assembler import ffmpeg_bin, probe_duration
from engine.production.formats import infografia_video as iv
from engine.production.html_render import esc_html

W, H, FPS = iv.W, iv.H, iv.FPS
ANGULOS = ("precio", "apertura", "raro", "joya")
# primer gesto temático por ángulo, por orden de preferencia ("titulo" = señala el título, arriba, hacia el centro)
# (dolares/euros no: a escala 0,55 se leen como ojos de susto; m42, 10-nov-2026)
GESTOS_GANCHO = {"precio": ["titulo", "lupa", "foto"], "apertura": ["titulo", "foto", "entradas"],
                 "raro": ["foto", "lupa", "titulo"], "joya": ["lupa", "titulo", "foto"]}
GESTO_GOLPES = (["come", "imagen", "pulgar"], ["imagen", "come", "asiente"], ["foto", "imagen", "pulgar"])
SUSTO = {"asombro", "horror", "miedo", "exaltado", "dolares", "euros"}
TEMAS_ROTA = ("mar", "carne", "tapas", "barrio", "mundo", "asiatico", "dinero")   # oscuros: el texto va blanco sobre foto
TOP, LADO, DCHA = 236, 70, 140          # zona de textos de arriba (y > 200, x < 950)
SUBT_Y = 870                             # subtítulos: por encima de la cabeza de la mascota (y ≈ 1000)
FUNDIDO, BUCLE = 0.18, 0.45
# Huecos entre frases (10-nov-2026: con 0,12 s de entrada + 0,02 + la cola del clip quedaban ~0,4 s entre frase y frase,
# revisar_pieza avisaba de pausas > 5 % y no se arreglaba desde el yaml). _recorta_silencio deja COLA s detrás de cada
# clip; el siguiente entra ENTRA s después del corte de imagen, y el silencio que queda entre dos frases es HUECO s
# (nunca más que `video.pausa_max`).
COLA, ENTRA, HUECO = 0.12, 0.03, 0.10
# Calidad de cada imagen (el autor, 10-nov-2026: en m44 «la imagen del segundo 18 está súper borrosa»; en m45 «medio plato
# borroso que no tiene ningún sentido»). Se miden lo que se VE: el recorte 1080x1920 con su `foco`.
#   ampliación = cuánto se agranda la foto para llenar la pantalla (sin contar el zoom lento): > AMPLIA_MAX, fuera.
#   nitidez = p75 de la varianza del laplaciano por bloques del recorte visible a 576x1024 (fotos_maps._nitidez, pero
#   sobre el recorte con foco). Calibrado con las de m42-m45 (2048 px): las dos que vio el autor, 12 (m45 «1 pase») y 65
#   (m44, la del «dónde»), y otras blandas (51, 132) por debajo; las buenas de m42 (paellas de estudio con fondo
#   desenfocado 172, cocido 359, sala 2125) por encima.
AMPLIA_MAX = 1.3
NITIDEZ_MIN = 150
# El dónde con la fachada (10-nov-2026: en b23, b26 y m45 el rótulo caía bajo la ficha y cerraban con sala vacía, jamón
# o una barra con precios). El rótulo con el nombre (OCR o `rotulo:`) se mete ENTERO en un hueco libre: debajo de la
# ficha (ficha «arriba», hasta los subtítulos) o arriba del todo con la ficha «abajo» (su base en FICHA_ABAJO, por
# encima de la cabeza de la mascota; en ese caso el dónde va sin subtítulos: la ficha ocupa su sitio). La foto se escala
# (nunca más de AMPLIA_MAX) y se desplaza; lo que no cubre, la misma foto desenfocada y oscurecida (encuadre_donde).
FICHA_ABAJO = 960
ROTULO_X, ROTULO_Y0 = (60, 930), 215     # hueco del rótulo: dentro de la zona segura (botones: x > 950 de y 850 a 1700)
ROTULO_X_ARRIBA = (30, 1050)             # por encima de y = 850 no hay botones: el rótulo puede ir más ancho
ROTULO_MIN = 60                          # px de alto de la línea del nombre en pantalla (se lee en el móvil)
ZOOM_DONDE = 1.04                        # zoom lento del dónde con encuadre, centrado en el rótulo (no se mueve)
CTA_TIPOS = ("enviar", "seguir", "guardar", "comentar")
# gesto de la mascota en la llamada (que case con lo que pide; ninguno de susto)
CTA_GESTO = {"enviar": "movil", "seguir": "saluda", "guardar": "pulgar", "comentar": "pensativo"}
MASCOTA_MARCA: dict = {}   # marca -> mascota en el formato local


def _h(s: str) -> int:
    return int(hashlib.md5(s.encode()).hexdigest(), 16)


# ---------- reglas del autor en funciones ----------

def cifra_redonda(n: int | float, estilo: str = "+") -> str:
    """Cifra del censo redondeada HACIA ABAJO, con «+» o «más de» (el autor): miles desde 10.000 (15.336 → «+15.000»,
    123.456 → «+123.000»), de 500 en 500 entre 1.000 y 10.000 (6.636 → «+6.500»), centenas por debajo (847 → «+800»)
    y decenas por debajo de 100 (63 → «+60»). estilo "+" | "mas" (→ «más de 15.000»)."""
    n = int(n)
    if n < 10:
        r = n
    else:
        paso = 10 if n < 100 else 100 if n < 1000 else 500 if n < 10000 else 1000
        r = n // paso * paso
    txt = f"{r:,}".replace(",", ".")
    return f"más de {txt}" if estilo == "mas" else f"+{txt}"


def _palabras_de(txt: str) -> int:
    return len([p for p in re.split(r"\s+", re.sub(r"\[[^\]]*\]|[*«»\"“”¡!¿?.,:;…]", " ", txt or "")) if p])


def _num(pid: str) -> int:
    m = re.match(r"[a-z]+(\d+)", pid)
    return int(m.group(1)) if m else -1


# primer gesto de cualquier pieza y de las anteriores de la marca: común a todos los formatos (mascotas/portada.py)
from engine.production.mascotas.portada import gestos_recientes, primer_gesto  # noqa: E402,F401


def _lado(pos: Any) -> str:
    x = float(pos if not isinstance(pos, str) else {"dcha": 800, "izda": 200}.get(pos, 540))
    return "dcha" if x > W / 2 else "izda"


def local_anterior(marca: str, pid: str) -> dict | None:
    """Tema, lado de la mascota y ángulo de la pieza `local` anterior de la marca (para no repetirlos)."""
    from engine.production.mascotas.portada import anteriores
    for d in anteriores(marca, pid, formato="local"):
        reg = d / "salida" / "_local.json"
        info = json.loads(reg.read_text(encoding="utf-8")) if reg.exists() else {}
        y = yaml.safe_load((d / "pieza.yaml").read_text(encoding="utf-8")) or {}
        tema = info.get("tema") or y.get("tema")
        pos = info.get("pos", (y.get("presentador") or {}).get("pos"))
        return {"id": d.name, "tema": tema, "lado": _lado(pos) if pos is not None else None, "angulo": y.get("angulo")}
    return None


def avisos_variacion(marca: str, pid: str, tema: str | None = None, pos: Any = None) -> list[str]:
    """Avisa si el tema de color o el lado de la mascota repiten los de la `local` anterior de la marca."""
    if tema is None or pos is None:
        reg = repo_root() / "brands" / marca / "piezas" / pid / "salida" / "_local.json"
        info = json.loads(reg.read_text(encoding="utf-8")) if reg.exists() else {}
        tema, pos = tema or info.get("tema"), info.get("pos") if pos is None else pos
    ant = local_anterior(marca, pid)
    if not ant:
        return []
    av = []
    if tema and tema == ant["tema"]:
        av.append(f"tema «{tema}» igual que la local anterior ({ant['id']}): cambia `tema:`")
    if pos is not None and ant["lado"] and _lado(pos) == ant["lado"]:
        av.append(f"mascota a la {_lado(pos)} igual que en {ant['id']}: cambia `presentador.pos`")
    return av


def _disponibles(mascota: str) -> set[str]:
    js = repo_root() / "engine" / "production" / "mascotas" / f"{mascota}.js"
    if not js.exists():
        return set()
    txt = js.read_text(encoding="utf-8")
    i = txt.find("const EXPR = {")
    return set(re.findall(r"(?m)^  ([A-Za-z]+): \{", txt[i:])) if i >= 0 else set()


def _hacia(pos_x: float, que: str) -> str:
    """'titulo' / 'imagen' → señalar arriba hacia el centro de la pantalla desde el lado de la mascota."""
    return "senalaArribaIzq" if pos_x > W / 2 else "senalaArriba"


def plan_gestos(spec: dict, marca: str, pos_x: float, n_golpes: int) -> tuple[list[dict], list[str]]:
    """Directivas por frase (gancho, golpes, donde y, si hay `cta`, la llamada) y avisos. El primer gesto: el de
    `presentador.lineas[0]` o el primero temático del ángulo que no haya abierto ninguna de las 3 piezas anteriores de
    la marca. La llamada lleva el gesto de su tipo (CTA_GESTO)."""
    from engine.production.mascotas import presentador
    pres = spec.get("presentador") or {}
    masc = pres.get("mascota", "madrono")
    hay = _disponibles(masc)
    recientes = gestos_recientes(marca, spec["id"])
    usados = {g for _, g in recientes}
    avisos = []
    res = lambda g: _hacia(pos_x, g) if g in ("titulo", "imagen") else g  # noqa: E731
    cands = [res(g) for g in GESTOS_GANCHO[spec["angulo"]] if not hay or res(g) in hay]
    primero = next((g for g in cands if g not in usados), cands[0] if cands else "senalaArriba")
    golpes = GESTO_GOLPES[_h(spec["id"]) % len(GESTO_GOLPES)]
    defecto = [{"expr": primero}]
    for k in range(n_golpes):
        g = res(golpes[k % len(golpes)])
        defecto.append({"expr": g if not hay or g in hay else "pulgar"})
    defecto.append({"expr": "metro" if not hay or "metro" in hay else "senala"})
    if spec.get("cta"):
        g = CTA_GESTO.get(spec["cta"].get("tipo"), "pulgar")
        defecto.append({"expr": g if not hay or g in hay else "pulgar"})
    lineas = [dict(d or g) for d, g in zip(presentador.directivas(pres, len(defecto)), defecto)]
    if not lineas[0].get("expr"):
        lineas[0]["expr"] = primero
    g0 = lineas[0]["expr"]
    if g0 in usados:
        avisos.append(f"el primer gesto «{g0}» repite el de " + ", ".join(p for p, g in recientes if g == g0)
                      + f" (3 anteriores: {', '.join(f'{p}={g}' for p, g in recientes)})")
    if g0 in SUSTO:
        avisos.append(f"el primer gesto «{g0}» es de susto: en este formato abre un gesto temático o señalando el título")
    if hay and g0 not in hay:
        avisos.append(f"«{g0}» no es un gesto de {masc}")
    return lineas, avisos


def avisos_spec(spec: dict) -> list[str]:
    """Comprobaciones mecánicas del guion (avisan, no bloquean salvo el precio sin fuente, que para el render)."""
    av = []
    g = spec.get("gancho") or {}
    if _palabras_de(g.get("texto", "")) > 8:
        av.append(f"gancho.texto: {_palabras_de(g['texto'])} palabras (máx. 8)")
    if _palabras_de(g.get("voz", "")) > 14:
        av.append(f"gancho.voz: {_palabras_de(g['voz'])} palabras (máx. 14)")
    golpes = spec.get("golpes") or []
    if len(golpes) != 3:
        av.append(f"{len(golpes)} golpes (la plantilla pide 3)")
    for k, gp in enumerate(golpes, 1):
        if _palabras_de(gp.get("voz", "")) > 12:
            av.append(f"golpe {k}: {_palabras_de(gp['voz'])} palabras de voz (máx. 12)")
    claves = [json.dumps(m, sort_keys=True) for m in _medios_todos(spec)]
    if len(set(claves)) < 5:
        av.append(f"{len(set(claves))} imágenes distintas (mínimo 5)")
    if len(spec.get("hashtags") or []) > 3:
        av.append(f"{len(spec['hashtags'])} hashtags (máx. 3)")
    clave = (spec.get("palabra_clave") or "").lower()
    if clave and clave not in (spec.get("caption_linea1") or "").lower():
        av.append(f"la palabra clave «{clave}» no está en la 1.ª línea del post")
    foco = (spec.get("gancho") or {}).get("foco")
    if spec.get("angulo") == "raro" and foco and caja_visor(foco) != list(foco):
        av.append(f"gancho.foco {foco} se sale de la zona libre del visor {list(VISOR_LIMITE)}: se recorta a {caja_visor(foco)}")
    if spec.get("instagram") and not spec.get("instagram_fuente"):
        av.append("instagram sin `instagram_fuente`: el @ solo va si está verificado (se quita)")
    cta = spec.get("cta")
    if not cta:
        av.append("sin `cta` (enviar|seguir|guardar|comentar): cada local lleva una llamada, para medir cuál funciona")
    else:
        if cta.get("tipo") not in CTA_TIPOS:
            av.append(f"cta.tipo «{cta.get('tipo')}»: opciones {', '.join(CTA_TIPOS)}")
        if _palabras_de(cta.get("voz", "")) > 9:
            av.append(f"cta.voz: {_palabras_de(cta['voz'])} palabras (máx. 9)")
        if len(cta.get("texto") or "") > 26:
            av.append(f"cta.texto: {len(cta['texto'])} caracteres (máx. 26: es un rótulo pequeño)")
    return av


# ---------- medios ----------

def _medios_todos(spec: dict) -> list[Any]:
    out = []
    for seg in [spec.get("gancho") or {}, *(spec.get("golpes") or []), spec.get("donde") or {}]:
        m = seg.get("media")
        out += m if isinstance(m, list) else [m] if m is not None else []
    return out


class _Clip:
    """Lee un clip de vídeo fotograma a fotograma ya recortado a 1080x1920 (cover). Si se acaba, se queda en el último."""

    def __init__(self, ruta: Path, desde: float = 0.0, foco: tuple[float, float] = (0.5, 0.5)):
        self.ruta, self.desde, self.foco = ruta, desde, foco
        self.proc, self.i, self.ultimo = None, -1, None

    def _abrir(self):
        fx, fy = self.foco
        vf = (f"scale={W}:{H}:force_original_aspect_ratio=increase,"
              f"crop={W}:{H}:(iw-{W})*{fx}:(ih-{H})*{fy},fps={FPS},format=rgb24")
        self.proc = subprocess.Popen([ffmpeg_bin(), "-v", "error", "-ss", f"{self.desde:.3f}", "-i", str(self.ruta),
                                      "-an", "-vf", vf, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                                     stdout=subprocess.PIPE, stdin=subprocess.DEVNULL)
        self.i = -1

    def fotograma(self, k: int):
        from PIL import Image
        if self.proc is None or k < self.i:
            if self.proc:
                self.proc.kill()
            self._abrir()
        while self.i < k:
            buf = self.proc.stdout.read(W * H * 3)
            if len(buf) < W * H * 3:
                break
            self.ultimo = Image.frombytes("RGB", (W, H), buf)
            self.i += 1
        if self.ultimo is None:
            raise RuntimeError(f"clip sin fotogramas: {self.ruta}")
        return self.ultimo

    def cerrar(self):
        if self.proc:
            self.proc.kill()


def _resolver_medio(m: Any, fotos: list[dict], pieza_dir: Path) -> dict:
    """int → foto de la hoja de Maps; 'ruta.jpg' / 'ruta.mp4' → archivo de la pieza; dict con foto|archivo|clip."""
    d = m if isinstance(m, dict) else ({"foto": m} if isinstance(m, int) else {"archivo": m})
    if "foto" in d:
        if not fotos:
            raise RuntimeError("media con índice de foto pero no hay fotos de Maps: lanza antes `scripts/local.py fotos`")
        if not 0 <= int(d["foto"]) < len(fotos):
            raise IndexError(f"media: foto #{d['foto']} no existe (la hoja tiene {len(fotos)}, de #0 a #{len(fotos) - 1})")
        f = fotos[int(d["foto"])]
        if f.get("solo_peq"):   # descartada en la criba: solo se bajó la pequeña; el original, ahora (calidad y render)
            from engine.production import fotos_maps
            if not fotos_maps.bajar_original(f, Path(f["peq"]).parent):
                print(f"AVISO foto #{d['foto']}: no se pudo bajar el original; va la versión pequeña")
        if f.get("razon") == "sale gente" or f.get("dudosa"):
            print(f"AVISO foto #{d['foto']}: el filtro ve gente ({f.get('razon')}); mírala: nadie de protagonista")
        # sin `foco` en la pieza, el que propuso `local.py fotos` (centrado en el plato o el sitio: fotos_maps.foco_916)
        return {**d, "_ruta": Path(f["archivo"]), "_clip": False, "_tipo": f.get("tipo"),
                "_foco_auto": tuple(f["foco"]) if f.get("foco") else None, "_n": int(d["foto"])}
    ruta = d.get("clip") or d.get("archivo")
    p = Path(ruta)
    p = p if p.is_absolute() else (pieza_dir / p if (pieza_dir / p).exists() else repo_root() / p)
    if not p.exists():
        raise FileNotFoundError(f"media no encontrada: {ruta}")
    return {**d, "_ruta": p, "_clip": p.suffix.lower() in (".mp4", ".mov", ".webm", ".mkv")}


def _fuente_movil(medio: dict, sentido: int, zoom_in: bool, zoom: tuple[float, float] | None = None, curva: Any = None):
    """Función t∈[0,1] → fotograma 1080x1920 de la imagen con zoom o paneo lento continuo (o el clip). `zoom` y `curva`
    (u → u') para el gancho: zoom que se nota desde el primer medio segundo."""
    from PIL import Image
    if medio["_clip"]:
        clip = _Clip(medio["_ruta"], float(medio.get("desde", 0.0)), tuple(medio.get("foco", (0.5, 0.5))))
        return clip, None
    if (medio.get("_encuadre") or {}).get("modo") == "encuadre":
        return None, _fuente_encuadre(medio, medio["_encuadre"])
    foco = _foco(medio)
    z0, z1 = zoom or ((1.0, 1.10) if zoom_in else (1.10, 1.0))
    if medio.get("zoom"):
        z0, z1 = medio["zoom"]
    esc = max(1.14, z0, z1)    # la fuente, a la resolución del zoom máximo (z es relativo al recorte `cover`)
    src = iv._cubrir(Image.open(medio["_ruta"]).convert("RGB"), W, H, foco).resize((int(W * esc), int(H * esc)),
                                                                                    Image.LANCZOS)
    sw, sh = src.size
    curva = curva or (lambda u: u)

    def foto(u: float):
        cu = curva(u)                 # el paneo sigue la misma curva que el zoom (en el gancho, por delante)
        z = z0 + (z1 - z0) * cu
        bw, bh = sw / z, sh / z
        cx = sw / 2 + sentido * (sw - sw / 1.08) / 2 * (cu - 0.5)
        return src.resize((W, H), Image.BILINEAR, box=iv._caja(cx, sh / 2, bw, bh, sw, sh))
    return None, foto


def lienzo_encuadre(ruta: Path | str, enc: dict, foco: tuple[float, float] = (0.5, 0.5), esc: float = 1.0):
    """La foto colocada según `enc` (encuadre_donde) en un lienzo de W×H·esc; lo que no cubre, la misma foto a sangre,
    desenfocada y oscurecida, con el borde de la nítida fundido (50 px) para que no se vea el corte."""
    import numpy as np
    from PIL import Image, ImageEnhance, ImageFilter
    im = Image.open(ruta).convert("RGB")
    pw, ph = im.size
    cw, ch = int(round(W * esc)), int(round(H * esc))
    s, ox, oy = enc["s"] * esc, enc["ox"] * esc, enc["oy"] * esc
    fondo = iv._cubrir(im, W, H, foco).resize((cw // 10, ch // 10), Image.BILINEAR).filter(ImageFilter.GaussianBlur(4))
    fondo = ImageEnhance.Brightness(fondo.resize((cw, ch), Image.BICUBIC)).enhance(0.62)
    a0, b0 = max(0.0, -ox / s), max(0.0, -oy / s)
    a1, b1 = min(float(pw), (cw - ox) / s), min(float(ph), (ch - oy) / s)
    px, py = int(round(ox + a0 * s)), int(round(oy + b0 * s))
    tw, th = int(round((a1 - a0) * s)), int(round((b1 - b0) * s))
    trozo = im.resize((tw, th), Image.LANCZOS, box=(a0, b0, a1, b1))
    f = 50 * esc
    xs, ys = np.arange(tw, dtype=np.float32), np.arange(th, dtype=np.float32)
    mx, my = np.ones(tw, np.float32), np.ones(th, np.float32)
    if px > 0:
        mx = np.minimum(mx, (xs + 1) / f)
    if px + tw < cw:
        mx = np.minimum(mx, (tw - xs) / f)
    if py > 0:
        my = np.minimum(my, (ys + 1) / f)
    if py + th < ch:
        my = np.minimum(my, (th - ys) / f)
    mascara = Image.fromarray((np.clip(np.outer(my, mx), 0, 1) * 255).astype(np.uint8), "L")
    fondo.paste(trozo, (px, py), mascara)
    return fondo


def _fuente_encuadre(medio: dict, enc: dict):
    """t∈[0,1] → fotograma del dónde con encuadre: zoom lento 1 → ZOOM_DONDE centrado en el rótulo (no se desplaza)."""
    from PIL import Image
    esc = ZOOM_DONDE + 0.02
    lienzo = lienzo_encuadre(medio["_ruta"], enc, _foco(medio), esc)
    x0, y0, x1, y1 = enc["rotulo_px"]
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2

    def foto(u: float):
        z = 1 + (ZOOM_DONDE - 1) * min(max(u, 0.0), 1.0)
        lw, lh = lienzo.size
        caja = (max(0.0, esc * (cx - cx / z)), max(0.0, esc * (cy - cy / z)),
                min(float(lw), esc * (cx + (W - cx) / z)), min(float(lh), esc * (cy + (H - cy) / z)))
        return lienzo.resize((W, H), Image.BILINEAR, box=caja)
    return foto


def _foco(medio: dict) -> tuple[float, float]:
    """`foco` de la pieza; si no, el propuesto al bajar las fotos; si no, el centro (fachadas: algo más arriba)."""
    return tuple(medio.get("foco") or medio.get("_foco_auto")
                 or ((0.5, 0.3) if medio.get("_tipo") == "fachada" else (0.5, 0.5)))


def nitidez_recorte(im: Any, foco: tuple[float, float] = (0.5, 0.5)) -> float:
    """p75 de la varianza del laplaciano por bloques de 128 px del recorte VISIBLE (cover 1080x1920 con `foco`) a
    576x1024: la misma medida que fotos_maps._nitidez, pero de lo que se ve, no del centro."""
    import numpy as np
    from PIL import Image
    a = np.asarray(iv._cubrir(im.convert("L"), W, H, foco).resize((576, 1024), Image.BILINEAR), dtype=np.float32)
    lap = a[1:-1, :-2] + a[1:-1, 2:] + a[:-2, 1:-1] + a[2:, 1:-1] - 4 * a[1:-1, 1:-1]
    bloques = [lap[i:i + 128, j:j + 128].var() for i in range(0, lap.shape[0] - 127, 128)
               for j in range(0, lap.shape[1] - 127, 128)]
    return round(float(np.percentile(bloques, 75)), 1)


def calidad_imagen(ruta: Path | str, foco: tuple[float, float] = (0.5, 0.5)) -> dict:
    """{ancho, alto, ampliacion, nitidez, ok, razon} de una imagen tal como va a salir (ver AMPLIA_MAX y NITIDEZ_MIN).
    Vídeos: solo la resolución."""
    from PIL import Image
    ruta = Path(ruta)
    if ruta.suffix.lower() in (".mp4", ".mov", ".webm", ".mkv"):
        from engine.production.assembler import ffprobe_bin
        r = subprocess.run([ffprobe_bin(), "-v", "error", "-select_streams", "v:0",
                            "-show_entries", "stream=width,height", "-of", "csv=p=0", str(ruta)],
                           capture_output=True, text=True, stdin=subprocess.DEVNULL)
        try:
            w, h = (int(x) for x in r.stdout.strip().split(",")[:2])
        except ValueError:
            return {"ancho": None, "alto": None, "ampliacion": None, "nitidez": None, "ok": True, "razon": "vídeo"}
        nit = None
    else:
        im = Image.open(ruta)
        w, h = im.size
        nit = nitidez_recorte(im.convert("RGB"), foco)
    amp = round(max(W / w, H / h), 2)
    razones = []
    if amp > AMPLIA_MAX:
        razones.append(f"se amplía {amp:.2f}× para llenar la pantalla (máx. {AMPLIA_MAX})")
    if nit is not None and nit < NITIDEZ_MIN:
        razones.append(f"nitidez {nit:.0f} (mín. {NITIDEZ_MIN}): borrosa")
    return {"ancho": w, "alto": h, "ampliacion": amp, "nitidez": nit, "ok": not razones,
            "razon": "; ".join(razones) or "ok"}


def _nombres_seg(spec: dict) -> list[str]:
    n = len(spec.get("golpes") or [])
    return ["gancho", *(f"golpe {k}" for k in range(1, n + 1)), "dónde"]


def comprobar_calidad(spec: dict, fotos: list[dict], pieza_dir: Path) -> list[str]:
    """Una línea por imagen de la pieza que no pasa (vacía = todas valen). La previa y el render se PARAN con esto."""
    malas = []
    for nombre, seg in zip(_nombres_seg(spec), [spec["gancho"], *spec["golpes"], spec["donde"]]):
        for m in _medios_seg(seg):
            medio = _resolver_medio(m, fotos, pieza_dir)
            c = calidad_imagen(medio["_ruta"], _foco(medio))
            if not c["ok"]:
                que = f"foto #{medio['_n']}" if "_n" in medio else str(medio.get("clip") or medio.get("archivo"))
                malas.append(f"{nombre}: {que} ({c['ancho']}×{c['alto']}): {c['razon']}")
    return malas


def comprobar_contenido(spec: dict, fotos: list[dict], pieza_dir: Path) -> tuple[list[str], list[str]]:
    """Reglas de CONTENIDO (fotos_contenido.reglas_pieza, 10-nov-2026): qué enseña cada imagen con el recorte que se
    verá. Devuelve (paradas, avisos). Los clips no se miran."""
    from engine.production import fotos_contenido as fc
    medios, caches = [], {}
    for nombre, seg in zip(_nombres_seg(spec), [spec["gancho"], *spec["golpes"], spec["donde"]]):
        for m in _medios_seg(seg):
            medio = _resolver_medio(m, fotos, pieza_dir)
            if medio["_clip"]:
                continue
            dd = medio["_ruta"].parent
            cache = caches.setdefault(dd, fc.cargar_cache(dd))
            d = fc.segun_angulo(fc.analizar(medio["_ruta"], _foco(medio), cache=cache), spec.get("angulo"))
            if medio.get("pasa"):   # decisión de editor, escrita: `media: {foto: 7, pasa: "…"}`
                print(f"AVISO {nombre}: foto #{medio.get('_n')} ({fc.NOMBRE_CAT.get(d['cat'])}, {d['motivo']}) pasa a "
                      f"mano: «{medio['pasa']}»")
                d = fc.a_mano(d)
            if nombre == "dónde":
                d = info_donde(medio["_ruta"], _foco(medio), d, spec, cache, medio.get("rotulo"))
                spec["_donde_enc"] = d["encuadre"]
            vlm = fotos[medio["_n"]].get("vlm") if medio.get("_n") is not None else None   # fotos_vlm (local.py fotos)
            medios.append((nombre, {**d, "n": medio.get("_n"), "archivo": str(medio.get("archivo") or ""),
                                    "frase": seg.get("voz", ""), **({"vlm": vlm} if vlm else {})}))
    for dd, cache in caches.items():
        fc.guardar_cache(dd, cache)
    cands = fc.resumen_candidatas(fotos, Path(fotos[0]["archivo"]).parent, spec.get("angulo")) if fotos else None
    if cands:
        marcar_donde(spec, cands, fotos)
    return fc.reglas_pieza(spec, medios, cands)


def info_donde(ruta: Path | str, foco: tuple[float, float], d: dict, spec: dict, cache: dict,
               rotulo: list[float] | None = None) -> dict:
    """El análisis `d` de una imagen para el dónde + `rotulo` (el nombre en la foto: `rotulo:` del yaml o el OCR),
    `encuadre` (encuadre_donde con las alturas de ficha de la pieza o unas medias), `precios` y `donde` (fachada,
    ambiente o None: fotos_contenido.valor_donde)."""
    from PIL import Image

    from engine.production import fotos_contenido as fc
    with Image.open(ruta) as im:
        tam = im.size
    if rotulo:
        c = [float(x) for x in rotulo]
        rot = {"caja": c, "leido": spec.get("nombre", ""), "alto": (c[3] - c[1]) * 0.35}   # ~3 líneas en la caja
    else:
        rot = fc.rotulo_nombre((cache.get(f"{Path(ruta).name}|ocr") or {}).get("ocr") or [], spec.get("nombre", ""), tam)
    fichas = spec.get("_ficha_altos") or {"arriba": 720, "abajo": 560}
    enc = encuadre_donde(tam, rot["caja"], foco, fichas, rot["alto"]) if rot else {"modo": "sin_nombre"}
    enc["yaml"] = bool(rotulo)
    out = {**d, "rotulo": rot, "encuadre": enc, "precios": fc.precios_en(d.get("textos") or [])}
    out["donde"] = fc.valor_donde(out)[0]
    return out


def marcar_donde(spec: dict, cands: list[dict], fotos: list[dict]) -> None:
    """Marca en cada candidata de la hoja si vale para el dónde (`donde`: fachada con el nombre entero, ambiente con
    vida o None), con su foco propuesto: para avisar de la fachada si va una de ambiente y para el reparto."""
    from engine.production import fotos_contenido as fc
    dd = Path(fotos[0]["archivo"]).parent
    cache = fc.cargar_cache(dd)
    for c in cands:
        f = fotos[c["n"]]
        c.update(info_donde(f["archivo"], tuple(f.get("foco") or (0.5, 0.5)), c, spec, cache))
        if not (f.get("calidad") or {}).get("ok", True):
            c["donde"] = None


def _parar_si_malas(spec: dict, fotos: list[dict], pieza_dir: Path) -> None:
    malas = comprobar_calidad(spec, fotos, pieza_dir)
    if malas:
        raise RuntimeError("imágenes que no valen (cámbialas por otras que aprueben en la hoja de `local.py fotos`, o "
                           "cambia el hecho para que case con una buena):" + "".join(f"\n  {m}" for m in malas))
    paradas, avisos = comprobar_contenido(spec, fotos, pieza_dir)
    for a in avisos:
        print(f"AVISO {a}")
    if paradas:
        raise RuntimeError("imágenes que no enseñan lo que tienen que enseñar (mira la hoja de `local.py fotos`: "
                           "categoría, nota y APTA; LOCAL_SKILL.md «Elegir imágenes como un editor»):"
                           + "".join(f"\n  {m}" for m in paradas))


# ---------- capas de texto ----------

def _css(t: dict, fuente_css: str) -> str:
    return f"""{fuente_css}
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:{W}px;height:{H}px;background:transparent;font-family:'Inter',sans-serif;color:#fff}}
.ln{{text-shadow:0 3px 22px rgba(0,0,0,.75),0 1px 4px rgba(0,0,0,.6)}}
.blq{{position:absolute;left:{LADO}px;right:{DCHA}px;top:{TOP}px}}
.tit{{font-family:{t['fuente_titulo']};font-weight:{t['peso_titulo']};line-height:1.0;letter-spacing:{t['espaciado_titulo']};
     -webkit-text-stroke:2px rgba(0,0,0,.35);paint-order:stroke fill}}
.tit em,.ac{{font-style:normal;color:{t['acento']}}}
.tit em,.tit .n{{font-family:'Bricolage Grotesque',sans-serif;font-weight:800;letter-spacing:-.02em}}   /* cifras legibles: en DMSerif el 3 parecía un 5 (m42) */
.eti{{font-weight:700;letter-spacing:.2em;text-transform:uppercase;color:{t['acento']}}}
.subt{{position:absolute;left:70px;right:140px;top:{SUBT_Y}px;text-align:center;font-family:'Bricolage Grotesque','Inter',sans-serif;
      font-weight:800;font-size:70px;line-height:1.05;color:#fff;-webkit-text-stroke:3px rgba(0,0,0,.9);paint-order:stroke fill;
      text-shadow:0 6px 24px rgba(0,0,0,.6)}}
.subt b{{color:{t['acento']}}}
"""


def _tit(txt: str) -> str:
    """*x* = acento; las cifras, en Bricolage (con la fuente serif del tema el 3 se leía como un 5: m42, 10-nov-2026)."""
    h = re.sub(r"(\d)\s+(€|%)", "\\1\u00a0\\2", esc_html(txt))   # «12 €» no se parte entre dos líneas
    h = re.sub(r"\*(.+?)\*", r"<em>\1</em>", h)
    return re.sub(r"(?<![\w#&])(\d[\d.,]*)", r'<span class="n">\1</span>', h)


def _sello_rect(texto: str, sub: str, color: str) -> str:
    return (f'<div class="ln" style="display:inline-block;transform:rotate(-6deg);border:7px solid {color};outline:3px solid {color};'
            f'outline-offset:7px;padding:14px 30px 12px;color:{color};font-family:\'Bricolage Grotesque\',sans-serif;'
            f'font-weight:800;font-size:66px;letter-spacing:.06em;line-height:1;text-align:center;'
            f'filter:drop-shadow(0 3px 12px rgba(0,0,0,.55))">{esc_html(texto.upper())}'
            + (f'<div style="font-size:28px;letter-spacing:.14em;margin-top:8px">{esc_html(sub.upper())}</div>' if sub else "")
            + "</div>")


def _sello_redondo(arriba: str, centro: str, color: str) -> str:
    return f"""<svg class="ln" width="330" height="330" viewBox="-165 -165 330 330" style="transform:rotate(-9deg);filter:drop-shadow(0 3px 12px rgba(0,0,0,.6))">
<circle r="150" fill="none" stroke="{color}" stroke-width="9"/><circle r="126" fill="none" stroke="{color}" stroke-width="3"/>
<text y="-40" text-anchor="middle" font-family="Inter" font-weight="800" font-size="36" letter-spacing="6" fill="{color}">{esc_html(arriba.upper())}</text>
<text y="58" text-anchor="middle" font-family="Bricolage Grotesque" font-weight="800" font-size="{108 if len(centro) <= 5 else 70}" fill="{color}">{esc_html(centro)}</text>
<text y="100" text-anchor="middle" font-size="26" fill="{color}">★ ★ ★</text></svg>"""


VISOR_DEFECTO, VISOR_LIMITE = [120, 480, 930, 980], (40, 440, 935, 990)


def caja_visor(foco: list[int] | None) -> list[int]:
    """El visor del ángulo `raro`, metido en la zona libre: debajo del título (y ≥ 440), encima de la cabeza de la
    mascota (y ≤ 990) y sin pasar de x = 935 (zona segura). Previa de prueba, 10-nov-2026: con [150,700,930,1300]
    las esquinas de abajo caían sobre la mascota."""
    x0, y0, x1, y1 = (foco or VISOR_DEFECTO)
    lx0, ly0, lx1, ly1 = VISOR_LIMITE
    return [max(lx0, x0), max(ly0, y0), min(lx1, x1), min(ly1, y1)]


def _visor(caja: list[int], color: str) -> str:
    x0, y0, x1, y1 = caja
    L, g = 90, 10
    trazos = "".join(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{g}" stroke-linecap="round"/>' for d in (
        f"M{x0},{y0 + L} V{y0} H{x0 + L}", f"M{x1 - L},{y0} H{x1} V{y0 + L}",
        f"M{x0},{y1 - L} V{y1} H{x0 + L}", f"M{x1 - L},{y1} H{x1} V{y1 - L}"))
    return (f'<svg class="ln" style="position:absolute;left:0;top:0;filter:drop-shadow(0 2px 8px rgba(0,0,0,.6))" '
            f'width="{W}" height="{H}">{trazos}<circle cx="{x0 + 36}" cy="{y0 + 36}" r="13" fill="#ff3b30"/></svg>')


def html_gancho(spec: dict, head: str, css: str, t: dict) -> str:
    g, ang, ac = spec["gancho"], spec["angulo"], t["acento"]
    txt = g["texto"]
    if ang == "precio":
        precio = spec["precio"]["texto"]
        resto = re.sub(r"\*?" + re.escape(precio) + r"\*?", "", txt).strip(" ·,-")
        cuerpo = (f'<div class="ln tit" style="font-size:84px">{_tit(resto)}</div>'
                  f'<div class="ln" style="font-family:\'Bricolage Grotesque\',sans-serif;font-weight:800;font-size:{300 if len(precio) <= 5 else 210}px;'
                  f'letter-spacing:-.04em;line-height:.95;margin-top:6px;color:{ac};-webkit-text-stroke:3px rgba(0,0,0,.35);paint-order:stroke fill">{esc_html(precio)}</div>'
                  f'<svg class="ln" width="560" height="60" viewBox="0 0 560 60"><path d="M10,40 C140,8 330,10 550,30" '
                  f'fill="none" stroke="{ac}" stroke-width="14" stroke-linecap="round"/></svg>'
                  + (f'<div class="ln" style="font-size:54px;font-weight:700;margin-top:6px">{esc_html(g["condicion"])}</div>'
                     if g.get("condicion") else ""))
    elif ang == "apertura":
        s = g.get("sello") or "Recién abierto"
        cuerpo = (f'<div style="margin:6px 0 34px 8px">{_sello_rect(s, g.get("sello_sub", ""), ac)}</div>'
                  f'<div class="ln tit" style="font-size:96px">{_tit(txt)}</div>')
    elif ang == "joya":
        s = str(g.get("sello") or "")
        arriba, _, centro = s.partition(" ")
        cuerpo = (f'<div style="margin-left:-6px">{_sello_redondo(arriba, centro or arriba, ac)}</div>'
                  f'<div class="ln tit" style="font-size:92px;margin-top:6px">{_tit(txt)}</div>')
    else:   # raro: la imagen manda; título más pequeño arriba y el visor sobre lo raro
        caja = caja_visor(g.get("foco"))
        cuerpo = f'<div class="ln tit" style="font-size:86px">{_tit(txt)}</div>{_visor(caja, ac)}'
    return f'{head}<style>{css}</style></head><body><div class="blq">{cuerpo}</div></body></html>'


def html_golpe(gp: dict, k: int, n: int, head: str, css: str) -> str:
    if not gp.get("texto"):
        return f"{head}<style>{css}</style></head><body></body></html>"
    return (f'{head}<style>{css}</style></head><body><div class="blq">'
            f'<div class="ln eti" style="font-size:28px">{k} / {n}</div>'
            f'<div class="ln tit" style="font-size:{88 if len(gp["texto"]) <= 24 else 74}px;margin-top:12px">{_tit(gp["texto"])}</div></div></body></html>')


def html_ficha(spec: dict, head: str, css: str, abajo: bool = False) -> str:
    """Ficha del «dónde» legible en el móvil (el autor, 10-nov-2026: en m42 salía a 38-44 px y no se leía): ninguna línea
    por debajo de 44 px en 1080×1920; jerarquía nombre (≈130) > nota y reseñas (64) > metro y precio (54). `abajo`:
    con la base en FICHA_ABAJO (el rótulo de la fachada va arriba: encuadre_donde)."""
    f = spec["_ficha"]
    num = "font-family:'Bricolage Grotesque',sans-serif;font-weight:800"
    filas = [f'<div class="ln eti" style="font-size:44px;letter-spacing:.14em">{esc_html(f["etiqueta"])}</div>',
             f'<div class="ln tit" style="font-size:{132 if len(f["nombre"]) <= 14 else 108 if len(f["nombre"]) <= 18 else 88}px;'
             f'margin-top:8px">{_tit(f["nombre"])}</div>']
    if f.get("nota"):
        filas.append(f'<div class="ln" style="font-size:66px;font-weight:700;margin-top:26px;line-height:1.05">'
                     f'<span class="ac">★</span> <span style="{num}">{f["nota"]}</span>'
                     + (f'<span style="opacity:.7;margin:0 18px">·</span><span style="{num}">{f["resenas"]}</span> reseñas'
                        if f.get("resenas") else "") + "</div>")
    fila = 'class="ln" style="font-size:54px;font-weight:600;margin-top:22px;line-height:1.12"'
    if f.get("metro"):
        filas.append(f'<div {fila}><span class="ac" style="font-weight:800">Metro</span> {esc_html(f["metro"])}</div>')
    if f.get("precio"):
        partes = [p.strip() for p in str(f["precio"]).split("·") if p.strip()]
        filas.append(f'<div {fila}><span class="ac" style="font-weight:800;vertical-align:top">Precio</span> '
                     '<span style="display:inline-block;vertical-align:top">' + "<br>".join(esc_html(p) for p in partes)
                     + "</span></div>")
    pos = f' style="top:auto;bottom:{H - FICHA_ABAJO}px"' if abajo else ""
    return f'{head}<style>{css}</style></head><body><div class="blq"{pos}>{"".join(filas)}</div></body></html>'


def altos_ficha(spec: dict, t: dict) -> dict:
    """Dónde acaba la ficha «arriba» (y de su base) y dónde empieza la «abajo» (y de su primera línea), medidas en las
    capas de verdad (sin los 16 px de margen que deja iv._capas)."""
    from engine.production.formats.infografia import _HEAD, _fuente_css
    css = _css(t, _fuente_css())
    arriba, abajo = iv._capas([html_ficha(spec, _HEAD, css), html_ficha(spec, _HEAD, css, abajo=True)])
    return {"arriba": max(y + im.height for im, _, y in arriba) - 16, "abajo": min(y for _, _, y in abajo) + 16}


def encuadre_donde(tam: tuple[int, int], caja: list[float], foco: tuple[float, float], fichas: dict,
                   alto_linea: float | None = None) -> dict:
    """Cómo enseñar ENTERO el rótulo `caja` ([x0,y0,x1,y1] en fracciones de la foto) en el dónde.
    - {modo: cover}: tal cual (recorte a sangre con su foco) ya queda bajo la ficha «arriba», dentro de la pantalla y por
      encima de la mascota (lo de siempre: m42).
    - {modo: encuadre, ficha, s, ox, oy, relleno, rotulo_px}: la foto a escala `s` (px de pantalla por px de foto) en
      (ox, oy). Se prueban los dos huecos, bajo la ficha «arriba» (hasta los subtítulos) y arriba del todo con la ficha
      «abajo», y gana el que deja el rótulo más grande (si se parecen, ±15 %, el que no necesita relleno). En cada
      hueco, la escala más pequeña que cubre la pantalla sin relleno; si no hay, la mayor que cabe, con relleno.
    - {modo: no_cabe, motivo}.
    `alto_linea`: alto de la línea del nombre / alto de la foto (para ROTULO_MIN)."""
    pw, ph = tam
    rx0, ry0, rx1, ry1 = caja[0] * pw, caja[1] * ph, caja[2] * pw, caja[3] * ph
    rw, rh = rx1 - rx0, ry1 - ry0
    linea = (alto_linea or (caja[3] - caja[1])) * ph
    s_cov = max(W / pw, H / ph)
    fx, fy = foco

    def caja_px(s, ox, oy):
        return [round(ox + rx0 * s), round(oy + ry0 * s), round(ox + rx1 * s), round(oy + ry1 * s)]

    ox_c, oy_c = -(pw * s_cov - W) * fx, -(ph * s_cov - H) * fy
    x0, y0, x1, y1 = caja_px(s_cov, ox_c, oy_c)
    if (x0 >= 0 and x1 <= W and y0 >= max(ROTULO_Y0, fichas["arriba"] + 15) and y1 <= 1000
            and linea * s_cov >= ROTULO_MIN):
        return {"modo": "cover", "ficha": "arriba", "rotulo_px": [x0, y0, x1, y1]}

    def intervalo(b0, b1, r0, r1, s, total, lado):
        """oy (u ox) que dejan el rótulo dentro de [b0, b1] (con el margen del zoom) y los que cubren la pantalla."""
        m = (r1 - r0) * s * (ZOOM_DONDE - 1) / 2
        return (b0 + m - r0 * s, b1 - m - r1 * s), (lado - total * s, 0.0)

    def eje(b0, b1, r0, r1, s, total, lado, defecto):
        (a, b), (c, d) = intervalo(b0, b1, r0, r1, s, total, lado)
        if a > b:
            return None, True
        lo, hi = max(a, c), min(b, d)
        if lo <= hi:
            return min(max(defecto, lo), hi), False
        if c > d:                                  # la foto no llega a cubrir este eje: centrada en lo posible
            return min(max((c + d) / 2, a), b), True
        return (b if b < c else a), True          # lo más cerca de cubrir: el menor relleno

    opciones, motivos = [], []
    for ficha, (b0, b1) in (("arriba", (fichas["arriba"] + 30, SUBT_Y - 10)), ("abajo", (ROTULO_Y0, fichas["abajo"] - 30))):
        if b1 - b0 < 60:
            motivos.append(f"ficha {ficha}: no queda hueco")
            continue
        bx = ROTULO_X_ARRIBA if b1 <= 850 else ROTULO_X
        s_max = min(AMPLIA_MAX, (b1 - b0) / (rh * ZOOM_DONDE), (bx[1] - bx[0]) / (rw * ZOOM_DONDE))
        if linea * s_max < ROTULO_MIN:
            motivos.append(f"ficha {ficha}: el nombre saldría a {linea * s_max:.0f} px (mín. {ROTULO_MIN})")
            continue
        elegida = None
        s = max(min(s_cov, s_max), 1e-6)
        pasos = [s] if s < s_cov else [s * (1 + 0.005 * k) for k in range(200) if s * (1 + 0.005 * k) <= s_max] or [s]
        for sp in pasos:
            oy, rell_y = eje(b0, b1, ry0, ry1, sp, ph, H, -(ph * sp - H) * fy)
            ox, rell_x = eje(*bx, rx0, rx1, sp, pw, W, -(pw * sp - W) * fx)
            if oy is None or ox is None:
                continue
            if elegida is None or not (rell_x or rell_y):
                elegida = (sp, ox, oy, rell_x or rell_y)
            if not (rell_x or rell_y):
                break
        if elegida:
            sp, ox, oy, rell = elegida
            opciones.append({"modo": "encuadre", "ficha": ficha, "s": round(sp, 5), "ox": round(ox, 1),
                             "oy": round(oy, 1), "relleno": rell, "rotulo_px": caja_px(sp, ox, oy),
                             "alto": round(rh * sp)})
    if not opciones:
        return {"modo": "no_cabe", "motivo": "; ".join(motivos) or "no hay hueco"}
    mejor = max(o["alto"] for o in opciones)
    return min((o for o in opciones if o["alto"] >= 0.85 * mejor),
               key=lambda o: (o["relleno"], -o["alto"], o["ficha"] != "arriba"))


def _velo_banda(t: dict, y0: int, y1: int, fuerza: int = 215):
    """Degradado del color del tema DETRÁS de la ficha «abajo» (sube desde 220 px por encima y se apaga 260 px por
    debajo), sin oscurecer el rótulo de arriba."""
    from PIL import Image
    r, g, b = t["fondo_rgb"]
    a = Image.new("L", (1, H))
    for y in range(H):
        if y < y0:
            v = max(0.0, 1 - (y0 - y) / 220) ** 1.6
        elif y <= y1:
            v = 1.0
        else:
            v = max(0.0, 1 - (y - y1) / 260) ** 1.2
        a.putpixel((0, y), int(fuerza * v))
    capa = Image.new("RGBA", (W, H), (r, g, b, 0))
    capa.putalpha(a.resize((W, H)))
    return capa


def _velo(t: dict, alto: int = 900, fuerza: int = 175):
    """Degradado del color del tema arriba (para leer el texto sobre la foto), sin caja. La ficha del «dónde» lo
    lleva más largo y más denso (más líneas de datos sobre fachadas claras)."""
    from PIL import Image
    r, g, b = t["fondo_rgb"]
    a = Image.new("L", (1, H))
    for y in range(H):
        a.putpixel((0, y), int(fuerza * max(0.0, 1 - y / alto) ** 1.4))
    capa = Image.new("RGBA", (W, H), (r, g, b, 0))
    capa.putalpha(a.resize((W, H)))
    return capa


# ---------- segmentos ----------

def _segmento(medios: list[dict], d: float, sentido: int, capa_txt, subt, velo, cortes: list[float] | None = None,
              anima: Any = None, zoom: tuple[float, float] | None = None, curva: Any = None, fundido: float = FUNDIDO,
              extra: Any = None):
    """Medios a sangre (uno por tramo, cortes en los comienzos de frase), velo, textos y subtítulos. `extra(fr, tt)`:
    algo más encima (el rótulo de la llamada en el «dónde»)."""
    from PIL import Image
    fuentes = [_fuente_movil(m, sentido * (1 if k % 2 == 0 else -1), (k + sentido) % 2 == 0, zoom, curva)
               for k, m in enumerate(medios)]
    limites = [0.0] + list(cortes or [d * k / len(fuentes) for k in range(1, len(fuentes))]) + [d]
    fuentes = fuentes[: len(limites) - 1]
    texto = iv._Lineas(capa_txt, inicio=-1.0) if anima == "fijo" else iv._Lineas(capa_txt)

    def base(k: int, tt: float):
        clip, foto = fuentes[k]
        a, b = limites[k], limites[k + 1]
        if clip:
            return clip.fotograma(int(round((tt - a) * FPS)))
        return foto(min(1.0, max(0.0, (tt - a) / (b - a))))

    def frame(tt: float):
        k = max(i for i in range(len(fuentes)) if limites[i] <= max(tt, 0.0))
        fr = base(k, tt)
        if k > 0 and tt - limites[k] < fundido:
            fr = Image.blend(base(k - 1, limites[k]), fr, (tt - limites[k]) / fundido)
        fr = Image.alpha_composite(fr.convert("RGBA"), velo).convert("RGB")
        if callable(anima):
            anima(fr, tt)
        else:
            texto.pintar(fr, tt)
        if extra:
            extra(fr, tt)
        if subt:
            subt.pintar(fr, tt)
        return fr

    def cerrar():
        for clip, _ in fuentes:
            if clip:
                clip.cerrar()
    frame.cerrar = cerrar
    return frame


# 10-nov-2026: con 1,12 el gancho de m44 (bodega oscura) casi no se movía en el primer medio segundo; con 1,18 y el
# paneo con la misma curva, a los 0,5 s ya ha hecho ~1,09 (movimiento_gancho lo mide en la previa)
GANCHO_ZOOM, GANCHO_ZOOM_UNA = (1.0, 1.18), (1.0, 1.26)
MOVIMIENTO_MIN = 4.0     # % de diferencia media entre el fotograma 0 y el de 0,5 s (sin textos), en los cuatro ángulos


def _salida_rapida(u: float) -> float:
    """El movimiento delante: a los 0,5 s de un tramo de ~1,7 s ya ha hecho la mitad del zoom."""
    return 1 - (1 - min(max(u, 0.0), 1.0)) ** 2.2


def _seg_gancho(medios: list[dict], d: float, sentido: int, capa, velo, angulo: str):
    """Gancho (el autor, 10-nov-2026: en m42 eran 3,5 s con una foto casi quieta): con dos o más imágenes marcadas, dos,
    con corte a la mitad (fundido de 0,08 s) y zoom 1,00→1,18 en cada una; con una sola, 1,00→1,26. El zoom y el paneo
    van por delante (se notan desde el primer medio segundo) y el texto queda fijo encima."""
    medios = medios[:2]
    dos = len(medios) == 2
    return _segmento(medios, d, sentido, capa, None, velo, [d / 2] if dos else [], anima=_anima_gancho(capa, angulo),
                     zoom=GANCHO_ZOOM if dos else GANCHO_ZOOM_UNA, curva=_salida_rapida, fundido=0.08)


def _anima_gancho(lineas, angulo: str):
    """Texto del gancho fijo desde el fotograma 0 (portada) y el elemento del ángulo que late suave (sin saltos)."""
    from PIL import Image

    def pintar(fr, tt: float):
        for img, x, y in lineas:
            w, h = img.size
            grande = w > 260 and h > 200 and angulo in ("joya", "apertura") and w < 700
            if grande or (angulo == "precio" and h > 200):
                s = 1.0 + 0.035 * (0.5 - 0.5 * math.cos(2 * math.pi * min(tt, 10) / 1.6))
                im = img.resize((int(w * s), int(h * s)), Image.BILINEAR)
                fr.paste(im, (x - (im.width - w) // 2, y - (im.height - h) // 2), im)
            else:
                fr.paste(img, (x, y), img)
    return pintar


def _subtitulos(partes: list[tuple[list[dict], int, float]], capa_sub: dict) -> iv._Subtitulos:
    """Subtítulos palabra a palabra de una o más frases del mismo tramo: [(trozos, nº de frase, cuándo entra)]."""
    estados = []
    for trozos, k, off in partes:
        for j, tr in enumerate(trozos):
            fin = trozos[j + 1]["start"] if j + 1 < len(trozos) else tr["end"] + 0.3
            for a, w in enumerate(tr["words"]):
                hasta = tr["words"][a + 1]["start"] if a + 1 < len(tr["words"]) else fin
                img, x, y = capa_sub[(k, j, a)]
                estados.append((tr["start"] + off, w["start"] + off, hasta + off, img, x, y))
    return iv._Subtitulos(estados)


def movimiento_gancho(medios: list[dict], d: float, sentido: int = 1) -> float:
    """% de diferencia media (gris, 108x192) entre el fotograma 0 y el de 0,5 s del gancho, sin textos ni velo: si no
    llega a MOVIMIENTO_MIN, en el móvil parece una foto quieta (m44, 10-nov-2026)."""
    from PIL import ImageChops, ImageStat
    medios = medios[:2]
    dos = len(medios) == 2
    _, foto = _fuente_movil(medios[0], sentido, True, GANCHO_ZOOM if dos else GANCHO_ZOOM_UNA, _salida_rapida)
    if foto is None:
        return 100.0          # un clip ya se mueve solo
    tramo = d / 2 if dos else d
    a, b = (foto(u).convert("L").resize((108, 192)) for u in (0.0, min(1.0, 0.5 / tramo)))
    return round(ImageStat.Stat(ImageChops.difference(a, b)).mean[0] / 255 * 100, 1)


# ---------- llamada (cta) ----------

_ICONO_CTA = {   # trazos sencillos en 48x48, del color del acento
    "enviar": '<path d="M5 24 L43 6 L33 43 L22 28 Z M22 28 L43 6" fill="none" stroke="{c}" stroke-width="4" stroke-linejoin="round"/>',
    "seguir": '<circle cx="19" cy="15" r="8" fill="none" stroke="{c}" stroke-width="4"/><path d="M4 42 C5 30 33 30 34 42" fill="none" stroke="{c}" stroke-width="4"/><path d="M40 14 V30 M32 22 H48" stroke="{c}" stroke-width="4"/>',
    "guardar": '<path d="M11 5 H37 V44 L24 34 L11 44 Z" fill="none" stroke="{c}" stroke-width="4" stroke-linejoin="round"/>',
    "comentar": '<path d="M6 8 H42 V32 H20 L10 41 V32 H6 Z" fill="none" stroke="{c}" stroke-width="4" stroke-linejoin="round"/>',
}
CTA_Y = 1250                  # rótulo de la llamada: dentro de la zona segura (y < 1450, x < 950), al otro lado de la mascota


def html_cta(cta: dict, head: str, css: str, t: dict, pos_x: float) -> str:
    """Rótulo pequeño de la llamada: icono del tipo + `cta.texto` (o la voz), al lado contrario de la mascota."""
    c = t["acento"]
    icono = _ICONO_CTA.get(cta.get("tipo"), _ICONO_CTA["guardar"]).format(c=c)
    lado = "left:470px" if pos_x < W / 2 else "left:70px"
    txt = cta.get("texto") or re.sub(r"[.!¡]", "", cta.get("voz", ""))
    return (f'{head}<style>{css}</style></head><body><div class="ln" style="position:absolute;{lado};top:{CTA_Y}px;'
            f'max-width:470px;display:flex;align-items:center;gap:16px;padding:16px 26px 16px 20px;border-radius:44px;'
            f'background:rgba(0,0,0,.62);border:3px solid {c};font-family:&#39;Bricolage Grotesque&#39;,sans-serif;'
            f'font-weight:800;font-size:46px;line-height:1.05;color:#fff">'
            f'<svg width="52" height="52" viewBox="0 0 48 48" style="flex:none">{icono}</svg>'
            f'<span>{esc_html(txt)}</span></div></body></html>')


def _pinta_cta(lineas, t0: float):
    """El rótulo entra con un pequeño rebote cuando empieza la llamada y se queda hasta el final."""
    from PIL import Image

    def pintar(fr, tt: float):
        if tt < t0:
            return
        u = min(1.0, (tt - t0) / 0.25)
        s = 0.88 + 0.12 * iv._suave(u)
        for img, x, y in lineas:
            w, h = img.size
            im = img if s >= 0.999 else img.resize((max(1, int(w * s)), max(1, int(h * s))), Image.BILINEAR)
            iv._pegar_fundido(fr, im, x + (w - im.width) // 2, y + (h - im.height) // 2, u)
    return pintar


# ---------- datos ----------

def _ficha_datos(spec: dict) -> dict:
    """Nombre, nota y reseñas: del censo por place_id (o `nota`/`resenas` de la pieza si no está, con su fuente)."""
    fila = {}
    if spec.get("place_id"):
        try:
            from engine.production import censo
            fila = censo.por_place_id([spec["place_id"]]).get(spec["place_id"]) or {}
        except Exception as e:  # noqa: BLE001 — sin censo, lo de la pieza
            print(f"AVISO censo no disponible ({str(e)[:80]}): uso nota/resenas de la pieza")
    nota = spec.get("nota") or fila.get("nota")
    # `resenas: ocultar` (ficha nueva con pocas: «+60 reseñas» resta más que suma); si no, la cifra del censo
    ocultar = spec.get("resenas") is False or str(spec.get("resenas")).lower() in ("ocultar", "no")
    resenas = None if ocultar else spec.get("resenas") or fila.get("resenas")
    precio = spec.get("precio") or {}
    if precio and not precio.get("fuente"):
        raise ValueError("precio sin `fuente`: en este formato el precio solo va si está verificado (quítalo)")
    return {"nombre": spec.get("nombre") or fila.get("nombre"), "ftid": spec.get("ftid") or fila.get("ftid"),
            "nota": f"{float(nota):.1f}".replace(".", ",") if nota else None,
            "resenas": cifra_redonda(resenas) if resenas else None, "precio": precio.get("ficha") or precio.get("texto"),
            "metro": spec.get("metro"), "etiqueta": spec.get("etiqueta") or spec.get("barrio") or spec.get("ciudad", "")}


COMIDA_COCO = {"bowl", "pizza", "cake", "sandwich", "donut", "hot dog", "broccoli", "carrot", "orange", "banana",
               "apple", "cup", "wine glass"}
FOCO_VERSION = 2


def foco_plato(ruta: Path | str, tipo: str | None = None) -> list[float]:
    """`foco` que centra el plato en el recorte vertical: el centro de la caja de comida o cuenco más grande que ve
    RT-DETR (COCO: bowl, pizza, cake…). Sin plato (sala, fachada) o si no ve nada: el centro (fachadas, algo arriba).
    10-nov-2026: probado antes fotos_maps.foco_916 (ventanas + SigLIP) y en platos se iba a un lado (m42 #20: medio
    escalope)."""
    from PIL import Image

    from engine.production.fotos_calidad import _detector
    defecto = [0.5, 0.3] if tipo == "fachada" else [0.5, 0.5]
    if tipo not in (None, "plato", "bebida"):
        return defecto
    import torch
    im = Image.open(ruta).convert("RGB")
    im.thumbnail((1280, 1280))
    model, proc, device = _detector()
    inp = proc(images=im, return_tensors="pt").to(device)
    with torch.no_grad():
        out = model(**inp)
    res = proc.post_process_object_detection(out, target_sizes=[im.size[::-1]], threshold=0.35)[0]
    w, h = im.size
    cajas = [(float(b[2] - b[0]) * float(b[3] - b[1]), b) for s, l, b in zip(res["scores"], res["labels"], res["boxes"])
             if model.config.id2label[int(l)] in COMIDA_COCO]
    if not cajas:
        return defecto
    _, b = max(cajas, key=lambda c: c[0])
    cx, cy = float(b[0] + b[2]) / 2, float(b[1] + b[3]) / 2
    # foco = dónde cae el recorte dentro de lo que sobra: el que deja (cx, cy) en el centro
    cw, ch = (h * 9 / 16, h) if w / h > 9 / 16 else (w, w * 16 / 9)
    fx = 0.5 if w - cw < 1 else min(1.0, max(0.0, (cx - cw / 2) / (w - cw)))
    fy = 0.5 if h - ch < 1 else min(1.0, max(0.0, (cy - ch / 2) / (h - ch)))
    return [round(fx, 2), round(fy, 2)]


def _con_foco(fotos: list[dict]) -> bool:
    """Pone a cada foto el `foco` que centra el plato en el recorte vertical (foco_plato) y su `calidad` con ese foco.
    Devuelve si cambió algo (para guardar la caché). Las que solo tienen la versión pequeña (`solo_peq`: no pasaron la
    criba de contenido y no se bajó el original) se quedan sin `calidad`: se mide sobre el original."""
    cambio = False
    for f in fotos:
        if f.get("foco_v") != FOCO_VERSION:
            try:
                f["foco"] = foco_plato(f.get("peq") or f["archivo"], f.get("tipo"))
            except Exception as e:  # noqa: BLE001 — sin detector, el centro
                print(f"AVISO foco automático no disponible ({str(e)[:80]}): centro")
                f["foco"] = [0.5, 0.5]
            f["foco_v"] = FOCO_VERSION
            cambio = True
        if f.get("solo_peq"):
            cambio = cambio or f.get("calidad") is not None
            f["calidad"] = None
            continue
        c = calidad_imagen(f["archivo"], tuple(f["foco"]))     # siempre de nuevo: los umbrales pueden cambiar
        cambio = cambio or c != f.get("calidad")
        f["calidad"] = c
    return cambio


def hoja_fotos(titulo: str, fotos: list[dict], dest: Path, celda: int = 300, por_fila: int = 5,
               contenido: list[dict] | None = None) -> Path:
    """Hoja de candidatas: cada foto con el recorte vertical que se verá (marco blanco, con el foco propuesto), su
    número, su resolución, cuánto se amplía, su nitidez y APRUEBA (verde) o SUSPENDE (rojo, tachada) la calidad. Debajo,
    el veredicto del filtro de contenido (gente, tipo): verde vale, amarillo mírala, rojo fuera. Elige solo entre las que
    aprueban. Con `contenido` (fotos_contenido.resumen_candidatas) van ordenadas de mejor a peor (aptas primero, por
    nota) y cada una dice su categoría, la nota «apetece» 0-10 y APTA o el motivo por el que no vale.
    10-nov-2026: con `contenido` solo se dibujan las APTAS, más grandes (hoja_aptas); las descartadas van en texto."""
    if contenido:
        return hoja_aptas(titulo, fotos, contenido, dest)
    from PIL import Image, ImageDraw

    from engine.production.fotos_maps import _fuente
    contenido_l = contenido
    alto_celda = int(celda * 4 / 3) + (88 if contenido else 66)
    orden = list(range(len(fotos)))
    if contenido:
        orden.sort(key=lambda j: (not contenido[j]["apta"], "gemela" in contenido[j], -contenido[j]["nota"]))
    f_tit, f_txt, f_big = _fuente(22), _fuente(15), _fuente(17)
    filas = max(1, -(-len(fotos) // por_fila))
    hoja = Image.new("RGB", (por_fila * celda, 40 + filas * alto_celda), "#111")
    dr = ImageDraw.Draw(hoja)
    dr.text((8, 8), f"{titulo[:60]} · " + ("de mejor a peor · APTA = vale (verde)" if contenido else
                                            "verde = aprueba calidad · rojo = suspende (no la uses)"),
            fill="white", font=f_tit)
    for pos, j in enumerate(orden):
        f = fotos[j]
        x, yy = (pos % por_fila) * celda, 40 + (pos // por_fila) * alto_celda
        im = Image.open(f["archivo"]).convert("RGB")
        im.thumbnail((celda - 8, alto_celda - (100 if contenido_l else 76)))
        ox, oy = x + (celda - im.width) // 2, yy + 4
        hoja.paste(im, (ox, oy))
        tw, th = im.size
        fx, fy = f.get("foco") or (0.5, 0.5)
        cw, ch = (th * 9 / 16, th) if tw / th > 9 / 16 else (tw, tw * 16 / 9)
        x0, y0 = ox + (tw - cw) * fx, oy + (th - ch) * fy
        dr.rectangle((x0, y0, x0 + cw, y0 + ch - 1), outline="white", width=2)     # lo que se verá
        c = f.get("calidad") or {}
        ok_c = bool(c.get("ok"))
        col_c = "#3c3" if ok_c else "#e33"
        contenido = str(f.get("razon", "?"))
        if f.get("ok") and not f.get("dudosa"):
            col_f = "#3c3"
        elif f.get("ok") or contenido == "tipo interior":
            col_f = "#fc3"
        else:
            col_f = "#e33"
        veredicto = "APRUEBA" if ok_c else "SUSPENDE"
        dr.rectangle((x, yy + alto_celda - 72, x + celda - 3, yy + alto_celda - 2), fill="#000")
        dr.text((x + 5, yy + alto_celda - 70), f"#{j} {veredicto} · {f.get('tipo', '?')}", fill=col_c, font=f_big)
        dr.text((x + 5, yy + alto_celda - 48),
                f"{c.get('ancho')}×{c.get('alto')} · ×{c.get('ampliacion')} · nit {c.get('nitidez') or 0:.0f}",
                fill=col_c, font=f_txt)
        dr.text((x + 5, yy + alto_celda - 26), f"filtro: {contenido[:22]} · foco {fx:.2f},{fy:.2f}", fill=col_f, font=f_txt)
        if contenido_l:
            cc = contenido_l[j]
            from engine.production.fotos_contenido import NOMBRE_CAT
            txt = (f"APTA · {NOMBRE_CAT.get(cc['cat'], cc['cat'])} · nota {cc['nota']:.1f}"
                   + (f" · =#{cc['gemela']}" if "gemela" in cc else "") if cc["apta"]
                   else f"NO · {NOMBRE_CAT.get(cc['cat'], cc['cat'])} · {cc['motivo'][:26]}")
            dr.rectangle((x, yy + alto_celda - 96, x + celda - 3, yy + alto_celda - 72), fill="#000")
            dr.text((x + 5, yy + alto_celda - 94), txt, fill="#3c3" if cc["apta"] else "#f63", font=f_big)
        if not ok_c or (contenido_l and not contenido_l[j]["apta"]):
            dr.line((ox, oy, ox + tw, oy + th), fill="#e33", width=3)
    dest.parent.mkdir(parents=True, exist_ok=True)
    hoja.save(dest, quality=88)
    return dest


HOJA_ANCHO, HOJA_ALTO = 1600, 2400


def hoja_aptas(titulo: str, fotos: list[dict], cands: list[dict], dest: Path) -> Path:
    """Hoja de las APTAS (10-nov-2026: con 87 fotos la de todas medía 1500×8824 y las miniaturas no se distinguían):
    las HOJA_MAX mejores, lo más grandes que quepan en HOJA_ANCHO×HOJA_ALTO, con su número # (el de `media:`), su
    categoría y nota, su calidad, el recorte vertical que se verá (marco blanco, con el foco propuesto) y, en amarillo,
    los avisos del modelo de visión (caras reconocibles, mesas vacías en primer plano) o «=#N» si es casi igual que otra."""
    from PIL import Image, ImageDraw

    from engine.production import fotos_vlm
    from engine.production.fotos_contenido import NOMBRE_CAT
    from engine.production.fotos_maps import _fuente
    aptas = _orden_aptas(cands)[:HOJA_MAX]
    cab, pie = 44, 62
    n = max(1, len(aptas))
    por_fila = next(k for k in range(2, 9)
                    if k >= 8 or cab + -(-n // k) * (HOJA_ANCHO // k + pie) <= HOJA_ALTO)
    celda = HOJA_ANCHO // por_fila
    alto_celda = celda + pie             # celda cuadrada: caben igual de bien las apaisadas y las verticales
    filas = -(-n // por_fila)
    escala = max(0.7, min(1.4, celda / 320))
    f_tit, f_big, f_txt = _fuente(24), _fuente(int(19 * escala)), _fuente(int(15 * escala))
    hoja = Image.new("RGB", (por_fila * celda, cab + filas * alto_celda), "#111")
    dr = ImageDraw.Draw(hoja)
    resto = sum(c["apta"] for c in cands) - len(aptas)
    dr.text((10, 10), f"{titulo[:40]} · {len(aptas)} aptas de {len(fotos)}, de mejor a peor"
            + (f" (+{resto} en el índice)" if resto > 0 else "") + " · descartadas: en el índice _fotos.md",
            fill="white", font=f_tit)
    if not aptas:
        dr.text((10, cab + 10), "NINGUNA APTA: mira el índice _fotos.md", fill="#e33", font=f_tit)
    for pos, c in enumerate(aptas):
        f = fotos[c["n"]]
        x, yy = (pos % por_fila) * celda, cab + (pos // por_fila) * alto_celda
        with Image.open(f.get("peq") or f["archivo"]) as im0:      # la pequeña basta para mirar
            im = im0.convert("RGB")
        im.thumbnail((celda - 8, alto_celda - pie - 6))
        ox, oy = x + (celda - im.width) // 2, yy + 4
        hoja.paste(im, (ox, oy))
        tw, th = im.size
        fx, fy = f.get("foco") or (0.5, 0.5)
        cw, ch = (th * 9 / 16, th) if tw / th > 9 / 16 else (tw, tw * 16 / 9)
        x0, y0 = ox + (tw - cw) * fx, oy + (th - ch) * fy
        dr.rectangle((x0, y0, x0 + cw, y0 + ch - 1), outline="white", width=2)     # lo que se verá
        # el número, grande, en la esquina de la foto
        dr.rectangle((ox, oy, ox + int(58 * escala), oy + int(34 * escala)), fill="#000")
        dr.text((ox + 6, oy + 4), f"#{c['n']}", fill="#3c3", font=f_big)
        q = f.get("calidad") or {}
        avisos = fotos_vlm.avisos(f.get("vlm"))
        if "gemela" in c:
            avisos.append(f"=#{c['gemela']}")
        dr.rectangle((x, yy + alto_celda - pie, x + celda - 3, yy + alto_celda - 2), fill="#000")
        dr.text((x + 5, yy + alto_celda - pie + 2),
                f"#{c['n']} {NOMBRE_CAT.get(c['cat'], c['cat'])} · nota {c['nota']:.1f}"
                + (" · dónde" if c.get("donde") else ""), fill="#3c3", font=f_big)
        dr.text((x + 5, yy + alto_celda - pie + 4 + int(22 * escala)),
                ("¡" + " · ".join(avisos) + "!") if avisos else
                f"{q.get('ancho')}×{q.get('alto')} · ×{q.get('ampliacion')} · nit {q.get('nitidez') or 0:.0f}",
                fill="#fc3" if avisos else "#bbb", font=f_txt)
    dest.parent.mkdir(parents=True, exist_ok=True)
    hoja.save(dest, quality=88)
    return dest


def _sumar_fuentes(fotos: list[dict], ftid: str, d: Path, *, log: Any = None) -> None:
    """Añade (al final, sin mover los números) las fotos de la ficha, las reseñas y la galería con autor que da
    fotos_maps.fuentes_lugar, a su tamaño original (hasta 4096 px). 10-nov-2026: en la Bodega de los Secretos la vía
    de restaurante daba 11 fotos de 2048 px como mucho y solo 5 aprobaban la calidad; esta da otras ~19, varias de
    4000-5700 px. Si una ya estaba, se queda con la versión más grande en el mismo número."""
    from engine.production import fotos_maps
    from engine.production.fotos_calidad import _dhash
    try:
        fuentes = fotos_maps.fuentes_lugar(ftid, log=log)
    except Exception as e:  # noqa: BLE001 — con las de la ficha basta para seguir
        print(f"AVISO galería con autor no disponible ({str(e)[:100]})")
        return
    hashes = [_dhash(f["archivo"]) for f in fotos]
    for fu in fuentes:
        p = fotos_maps.descargar_una(fu["url"], d, tamano=fotos_maps.TAMANO_LUGAR)
        if not p:
            continue
        h = _dhash(p)
        k = next((j for j, v in enumerate(hashes) if bin(h ^ v).count("1") <= 10), None)
        if k is not None:
            if str(p) != fotos[k]["archivo"] and p.stat().st_size and _area(p) > _area(fotos[k]["archivo"]) * 1.2:
                fotos[k] = {**fotos_maps.clasificar(p), "url": fu["url"], "autor": fu.get("autor") or fotos[k].get("autor"),
                            "origen": fu.get("origen")}
            elif fu.get("autor") and not fotos[k].get("autor"):
                fotos[k]["autor"] = fu["autor"]
            continue
        hashes.append(h)
        fotos.append({**fotos_maps.clasificar(p), "url": fu["url"], "autor": fu.get("autor"), "origen": fu.get("origen")})


def _area(ruta: Path | str) -> int:
    from PIL import Image
    with Image.open(ruta) as im:
        return im.size[0] * im.size[1]


GALERIA_SESION = 80   # fotos de la galería entera de Maps que se miran si hay sesión (scripts/maps_sesion.py login)
HOJA_MAX = 30         # aptas que se dibujan en la hoja (las mejores); el resto, en el índice _fotos.md


def _fuentes_lugar_seguro(ftid: str, log: Any = None) -> list[dict]:
    from engine.production import fotos_maps
    try:
        return fotos_maps.fuentes_lugar(ftid, log=log)
    except Exception as e:  # noqa: BLE001 — con las de la ficha basta para seguir
        print(f"AVISO galería con autor no disponible ({str(e)[:100]})")
        return []


def _original_y_calidad(f: dict, d: Path, fichador: Any = None) -> None:
    """En un hilo: el original de `f` (fotos_maps.bajar_original), su `calidad` (nitidez y ampliación, sobre el original)
    y, si aprueba y hay `fichador` (fotos_vlm), su ficha del modelo de visión (sin gastarla en las que suspenden)."""
    from engine.production import fotos_maps
    if not fotos_maps.bajar_original(f, d):
        return
    f["calidad"] = calidad_imagen(f["archivo"], tuple(f["foco"]))
    if fichador and f["calidad"]["ok"]:
        fichador.pedir(f["peq"])


def _fotos_nuevas(spec: dict, ftid: str, d: Path, *, log: Any = None, vlm: bool = False) -> list[dict]:
    """Fotos de Maps de una ficha bajando primero en pequeño (10-nov-2026; con la galería entera, 87 fotos, la vía de
    antes tardaba 7-8 min). Mismo resultado que fotos_ficha + _sumar_fuentes + _con_foco + la criba de contenido:
      1. URLs: la ficha, la galería pública, la galería con sesión y fuentes_lugar, los tres navegadores a la vez;
      2. versión de 1600 px de todas, a la vez (fotos_maps.TAMANO_PEQ), y duplicados fuera (la huella no cambia);
      3. el OCR en hilos de CPU (fotos_calidad.adelantar_ocr) mientras la gráfica, foto a foto, clasifica (clasificar),
         pone el foco (foco_plato) y criba el contenido (fotos_contenido.analizar) sobre la pequeña;
      4. de las que pasan (y las fachadas: el dónde puede encuadrar un rótulo que el recorte vertical corta), el
         original hasta 4096 px en segundo plano; el análisis se apunta también con su nombre (misma foto, mismas
         fracciones) y la `calidad` (nitidez, ampliación) se mide sobre él, como siempre;
      5. con `vlm`, la ficha del modelo de visión local (fotos_vlm) de cada una que pasa, también en segundo plano.
    Las descartadas se quedan con la pequeña (`solo_peq`): su original se baja si alguien las usa (_resolver_medio)."""
    from concurrent.futures import ThreadPoolExecutor

    from engine.production import fotos_contenido as fc
    from engine.production import fotos_maps, fotos_vlm
    from engine.production.fotos_calidad import _dhash, adelantar_ocr, olvidar_ocr
    d.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=1) as ex:
        f_lugar = ex.submit(_fuentes_lugar_seguro, ftid, log)
        urls = fotos_maps.urls_restaurante(ftid, galeria_sesion=GALERIA_SESION, log=log)
        fuentes = f_lugar.result()
    todas = urls + [fu["url"] for fu in fuentes]
    rutas = fotos_maps.descargar_varias(todas, d)
    unicas: list[dict] = []
    for i, (u, p) in enumerate(zip(todas, rutas)):
        if not p:
            continue
        fu = fuentes[i - len(urls)] if i >= len(urls) else None
        h = _dhash(p)
        k = next((j for j, x in enumerate(unicas) if bin(h ^ x["huella"]).count("1") <= 10), None)
        if k is not None:      # la misma foto con otra URL: bajar_original se queda con el original más grande
            if u != unicas[k]["url"] and u not in unicas[k].setdefault("alt", []):
                unicas[k]["alt"].append(u)
            if fu and fu.get("autor") and not unicas[k].get("autor"):
                unicas[k]["autor"] = fu["autor"]
            continue
        unicas.append({"url": u, "peq": str(p), "huella": h, "_grupo": 0 if fu is None else 1,
                       **({"autor": fu.get("autor"), "origen": fu.get("origen")} if fu else {})})
    pool_ocr = adelantar_ocr([x["peq"] for x in unicas])
    fichador = fotos_vlm.Fichador(d, log=log) if vlm else None
    pool_dl = ThreadPoolExecutor(max_workers=fotos_maps.HILOS_DESCARGA)
    cache = fc.cargar_cache(d)
    fotos, originales, aptas = [], [], []
    try:
        for x in unicas:
            f = {**fotos_maps.clasificar(Path(x["peq"])), **x, "archivo": x["peq"], "solo_peq": True}
            try:
                f["foco"] = foco_plato(f["peq"], f.get("tipo"))
            except Exception as e:  # noqa: BLE001 — sin detector, el centro
                print(f"AVISO foco automático no disponible ({str(e)[:80]}): centro")
                f["foco"] = [0.5, 0.5]
            f["foco_v"] = FOCO_VERSION
            a = fc.segun_angulo(fc.analizar(f["peq"], tuple(f["foco"]), cache=cache), spec.get("angulo"))
            if a["apta"] or a["cat"] == "fachada":
                originales.append((f, pool_dl.submit(_original_y_calidad, f, d, fichador if a["apta"] else None)))
            if a["apta"]:
                aptas.append(f)
            fotos.append(f)
        for _, fut in originales:
            fut.result()
    finally:
        pool_dl.shutdown(wait=True)
        pool_ocr.shutdown(wait=False, cancel_futures=True)
        olvidar_ocr()
    for f, _ in originales:
        if f.get("solo_peq"):        # no bajó: se queda la pequeña (la calidad dirá si vale)
            f.pop("solo_peq", None)
            continue
        peq, gr = Path(f["peq"]).name, Path(f["archivo"]).name
        for suf in ("ocr", f"{float(f['foco'][0]):.2f},{float(f['foco'][1]):.2f}"):
            if f"{peq}|{suf}" in cache:
                cache[f"{gr}|{suf}"] = cache[f"{peq}|{suf}"]
    fc.guardar_cache(d, cache)
    for f in fotos:
        if f.get("solo_peq"):
            f["calidad"] = None
        elif not f.get("calidad"):    # el original no bajó: la calidad de la pequeña (suspenderá si se amplía)
            f["calidad"] = calidad_imagen(f["archivo"], tuple(f["foco"]))
    if fichador:
        res = fichador.terminar()
        for f in aptas:
            if res.get(Path(f["peq"]).name):
                f["vlm"] = res[Path(f["peq"]).name]
    # el orden de siempre: las de fotos_ficha (válidas primero, por nota estética) y detrás las de fuentes_lugar
    fotos = (sorted((f for f in fotos if f["_grupo"] == 0), key=lambda f: (not f["ok"], f["dudosa"], -f["estetica"]))
             + [f for f in fotos if f["_grupo"] == 1])
    for f in fotos:
        f.pop("huella", None)
        f.pop("_grupo", None)
    if log:
        log.info("fotos_local_ok", extra={"ftid": ftid, "urls": len(todas), "unicas": len(fotos),
                                          "originales": len(originales)})
    return fotos


def paso_fotos(spec: dict, out: Path, *, refrescar: bool = False, log: Any = None, vlm: bool = True) -> dict:
    """Todo `local.py fotos`: fotos (fotos_maps_local), candidatas de contenido, dónde, fichas del modelo de visión
    (fotos_vlm, solo de las aptas), la hoja de las aptas `<id>_fotos.jpg` y el índice `<id>_fotos.md`.
    {fotos, cands, hoja, indice}."""
    from engine.production import fotos_contenido as fc
    fotos = fotos_maps_local(spec, out, log=log, refrescar=refrescar, hoja=False, vlm=vlm)
    if not fotos:
        return {"fotos": [], "cands": [], "hoja": None, "indice": None}
    d = Path(fotos[0].get("peq") or fotos[0]["archivo"]).parent
    cands = fc.resumen_candidatas(fotos, d, spec.get("angulo"))
    marcar_donde(spec, cands, fotos)
    if vlm:
        _fichas_vlm(fotos, cands, d, log=log)
    titulo = spec.get("nombre") or spec["id"]
    hoja = hoja_fotos(titulo, fotos, out / f"{spec['id']}_fotos.jpg", contenido=cands)
    indice = indice_fotos(titulo, fotos, cands, out / f"{spec['id']}_fotos.md")
    return {"fotos": fotos, "cands": cands, "hoja": hoja, "indice": indice}


def _fichas_vlm(fotos: list[dict], cands: list[dict], d: Path, *, log: Any = None) -> None:
    """Ficha del modelo de visión local (fotos_vlm) de cada APTA que aún no la tenga (las de una caché anterior), en
    `fotos[n]["vlm"]` (se guarda en _clasif.json). La imagen que se manda: la pequeña si la hay."""
    from engine.production import fotos_vlm
    aptas = [c["n"] for c in cands if c["apta"]]
    ruta = {n: fotos[n].get("peq") or fotos[n]["archivo"] for n in aptas}
    falta = [n for n in aptas if not fotos_vlm.al_dia(fotos[n].get("vlm"))]   # sin ficha o de otra versión
    if not falta:
        return
    res = fotos_vlm.fichas([ruta[n] for n in falta], d, log=log)
    cambio = False
    for n in falta:
        fi = res.get(Path(ruta[n]).name)
        if fi:
            fotos[n]["vlm"] = fi
            cambio = True
    if cambio:
        (d / "_clasif.json").write_text(json.dumps(fotos, ensure_ascii=False, indent=1), encoding="utf-8")


def _orden_aptas(cands: list[dict]) -> list[dict]:
    return sorted((c for c in cands if c["apta"]), key=lambda c: ("gemela" in c, -c["nota"]))


def indice_fotos(titulo: str, fotos: list[dict], cands: list[dict], dest: Path) -> Path:
    """Índice de texto de la hoja (10-nov-2026): una línea por foto APTA (número, categoría de la criba, nota,
    calidad, qué se ve según el modelo de visión, texto legible y avisos) y la lista de descartadas con su motivo.
    Para elegir LEYENDO y abrir solo las 4-5 fotos que se vayan a usar."""
    from engine.production import fotos_vlm
    from engine.production.fotos_contenido import NOMBRE_CAT
    aptas = _orden_aptas(cands)
    lin = [f"# Fotos de {titulo}", "",
           f"{len(aptas)} aptas de {len(fotos)} (en la hoja, las {min(len(aptas), HOJA_MAX)} primeras). En `media:` va el "
           "número #. «Qué se ve» y «texto» son del modelo de visión local: los NOMBRES DE PLATOS que ponga no son "
           "fiables (míralos en la foto); los avisos «caras reconocibles» y «mesas vacías en primer plano» sí: esas "
           "fotos, mejor no.", "", "## Aptas (de mejor a peor)", ""]
    for c in aptas:
        f = fotos[c["n"]]
        q = f.get("calidad") or {}
        v = f.get("vlm") or {}
        av = fotos_vlm.avisos(v)
        if "gemela" in c:
            av.append(f"casi igual que #{c['gemela']}")
        partes = [f"#{c['n']}", NOMBRE_CAT.get(c["cat"], c["cat"]), f"nota {c['nota']:.1f}",
                  f"{q.get('ancho')}×{q.get('alto')} ×{q.get('ampliacion')} nit {q.get('nitidez') or 0:.0f}"]
        if c.get("donde"):
            partes.append(f"vale para el dónde ({c['donde']})")
        linea = "- " + " · ".join(partes)
        if v.get("que_se_ve"):
            linea += f" — {v['que_se_ve']}"
        if v.get("texto_legible"):
            linea += f" · texto: «{v['texto_legible'][:80]}»"
        if av:
            linea += " · AVISO: " + "; ".join(av)
        lin.append(linea)
    if not any(fotos[c["n"]].get("vlm") for c in aptas):
        lin += ["", "(sin fichas del modelo de visión: Ollama no estaba disponible)"]
    lin += ["", "## Descartadas", ""]
    for c in sorted((c for c in cands if not c["apta"]), key=lambda c: c["n"]):
        lin.append(f"- #{c['n']} {NOMBRE_CAT.get(c['cat'], c['cat'])}: {c['motivo']}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text("\n".join(lin) + "\n", encoding="utf-8")
    return dest


BAJAR_EN_PEQUENO = True    # _fotos_nuevas (pequeña primero, 10-nov-2026); False: la vía de antes (todo a 4096 px)


def fotos_maps_local(spec: dict, out_dir: Path, *, log: Any = None, refrescar: bool = False,
                     hoja: bool = True, vlm: bool = False) -> list[dict]:
    """Fotos de la ficha y galería de Maps (perfil restaurante), cacheadas en `_clasif.json`, con su foco propuesto y su
    calidad, y la hoja `<id>_fotos.jpg` (hoja_fotos, sin la criba de contenido; `local.py fotos` la rehace solo con las
    aptas). Con sesión de Google en el Chrome de Maps mira hasta GALERIA_SESION fotos de la galería entera; sin ella,
    las ~20 de la vista limitada. Desde el 10-nov-2026 baja todas en pequeño y el original solo de las que pasan la
    criba (_fotos_nuevas); las descartadas llevan `solo_peq` (su original se baja si alguien las usa: _resolver_medio)."""
    from engine.production import fotos_maps
    if not (spec.get("place_id") or spec.get("ftid")):
        return []
    d = out_dir / "fotos" / (spec.get("place_id") or spec["ftid"].replace(":", "_"))
    cache = d / "_clasif.json"
    ruta_hoja = out_dir / f"{spec['id']}_fotos.jpg"
    if cache.exists() and not refrescar:
        fotos = json.loads(cache.read_text(encoding="utf-8"))
        if _con_foco(fotos):
            cache.write_text(json.dumps(fotos, ensure_ascii=False, indent=1), encoding="utf-8")
        if hoja and not ruta_hoja.exists():
            hoja_fotos(spec.get("nombre") or spec["id"], fotos, ruta_hoja)
        return fotos
    ftid = spec.get("_ftid") or spec.get("ftid") or fotos_maps.ftid_de_place_id(spec["place_id"])
    if not ftid:
        raise RuntimeError("sin ftid: pon `ftid:` en la pieza (0x…:0x…) o busca la ficha con `local.py buscar`")
    if BAJAR_EN_PEQUENO:
        fotos = _fotos_nuevas(spec, ftid, d, log=log, vlm=vlm)
    else:
        fotos = fotos_maps.fotos_ficha(ftid, d, log=log, tamano=fotos_maps.TAMANO_LUGAR,   # originales hasta 4096 px
                                       galeria_sesion=GALERIA_SESION)
        _sumar_fuentes(fotos, ftid, d, log=log)
        _con_foco(fotos)
    d.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(fotos, ensure_ascii=False, indent=1), encoding="utf-8")
    if hoja:
        hoja_fotos(spec.get("nombre") or spec["id"], fotos, ruta_hoja)
    return fotos


def buscar_sitio(ciudad: str, nombre: str, *, maps: bool | None = None) -> list[dict]:
    """La ficha buena de un sitio (10-nov-2026: `censo.lugares` dio antes «La Once Mil Taqueria», 6 reseñas y muerta
    en Maps, que «La Once Mil Madrid», 508): las del censo de MÁS reseñas a menos; si el censo no da ninguna con 20 o
    más (o con `maps=True`), también la búsqueda en Maps (fotos_maps.buscar_en_maps) con las reseñas de cada ficha."""
    from engine.production import censo, fotos_maps
    filas = []
    try:
        filas = censo.lugares(ciudad, nombre, limite=15)
    except Exception as e:  # noqa: BLE001
        print(f"AVISO censo no disponible ({str(e)[:100]}): solo Maps")
    out = [{"origen": "censo", "nombre": f.get("nombre"), "place_id": f.get("place_id"), "ftid": f.get("ftid"),
            "nota": f.get("nota"), "resenas": f.get("resenas") or 0, "direccion": f.get("direccion")} for f in filas]
    out.sort(key=lambda f: -(f["resenas"] or 0))
    if maps or (maps is None and not any((f["resenas"] or 0) >= 20 for f in out)):
        for r in fotos_maps.buscar_en_maps(f"{nombre} {ciudad}", max_resultados=5):
            try:
                pre = fotos_maps.ficha_preview(r["ftid"])
            except Exception:  # noqa: BLE001
                pre = {}
            out.append({"origen": "maps", "nombre": r["nombre"], "place_id": pre.get("place_id"), "ftid": r["ftid"],
                        "nota": None, "resenas": pre.get("resenas") or 0, "direccion": None, "fotos": pre.get("n_fotos")})
    return out


def _cargar(spec_path: Path, brand: str) -> tuple[dict, Path, dict]:
    from engine.production.formats.infografia_temas import TEMAS, tema_de
    spec = yaml.safe_load(Path(spec_path).read_text(encoding="utf-8"))
    if spec.get("angulo") not in ANGULOS:
        raise ValueError(f"angulo: {spec.get('angulo')!r}; opciones: {', '.join(ANGULOS)}")
    if spec["angulo"] == "precio" and not (spec.get("precio") or {}).get("fuente"):
        raise ValueError("angulo precio sin `precio: {texto, fuente}` verificado: usa otro ángulo")
    ant = local_anterior(brand, spec["id"]) or {}   # tema y lado: distintos de la local anterior de la marca
    if not spec.get("tema"):
        k = _h(spec["id"]) % len(TEMAS_ROTA)
        rota = TEMAS_ROTA[k:] + TEMAS_ROTA[:k]
        spec["tema"] = next(x for x in rota if x != ant.get("tema"))
    if spec["tema"] not in TEMAS:
        raise KeyError(spec["tema"])
    pres = dict(spec.get("presentador") or {"mascota": "madrono"})
    if "pos" not in pres:
        lados = (770, 230)[(_h(spec["id"]) >> 3) % 2], (230, 770)[(_h(spec["id"]) >> 3) % 2]
        pres["pos"] = next((p for p in lados if _lado(p) != ant.get("lado")), lados[0])
    pres.setdefault("escala", 0.55)
    if pres.get("mascota", "madrono") == "madrono" and "extra" not in pres:
        dcha = float(pres["pos"] if not isinstance(pres["pos"], str) else {"dcha": 800, "izda": 200}.get(pres["pos"], 540)) > W / 2
        pres["extra"] = {"arbolLado": 1 if dcha else -1, "arbolSep": 250 if dcha else 170}
    spec["presentador"] = pres
    t = tema_de(spec)
    return spec, Path(spec_path).parent, t


def _textos(spec: dict) -> list[str]:
    """Frases de la voz en orden: gancho, golpes, dónde y, si la hay, la llamada (`cta.voz`)."""
    return [spec["gancho"]["voz"], *(g["voz"] for g in spec["golpes"]), spec["donde"]["voz"],
            *([spec["cta"]["voz"]] if (spec.get("cta") or {}).get("voz") else [])]


def _medios_seg(seg: dict) -> list[Any]:
    m = seg.get("media")
    return m if isinstance(m, list) else [m]


# ---------- pieza nueva: esqueleto por ángulo ----------

_GANCHO_ANGULO = {
    "precio": ('gancho:\n'
               '  texto: "… por *NN €*"          # ≤ 8 palabras; el precio entre asteriscos, igual que precio.texto\n'
               '  condicion: "…"                 # cuándo vale ese precio (días, horas)\n'
               '  voz: "NN euros, y …"           # ≤ 14 palabras, el precio en el segundo 0\n'
               '  media: [N, N]                  # las dos fotos más apetecibles\n'),
    "apertura": ('gancho:\n'
                 '  texto: "…"                    # ≤ 8 palabras: qué abre y por qué importa\n'
                 '  sello: "Recién abierto"\n'
                 '  sello_sub: "abrió el D-mes"    # la fecha de la fuente\n'
                 '  voz: "…"                      # ≤ 14 palabras, la novedad en el segundo 0\n'
                 '  media: [N, N]\n'),
    "raro": ('gancho:\n'
             '  texto: "…"                        # ≤ 8 palabras: lo raro\n'
             '  voz: "…"                          # ≤ 14 palabras\n'
             '  foco: [70, 540, 590, 990]         # visor sobre lo raro (px de 1080x1920, dentro de 40-935 × 440-990)\n'
             '  media: [N, N]                     # la foto donde se VE lo raro\n'),
    "joya": ('gancho:\n'
             '  texto: "…"                        # ≤ 8 palabras: el anzuelo\n'
             '  sello: "DESDE 1895"               # primera palabra arriba, el resto en grande\n'
             '  voz: "…"                          # ≤ 14 palabras\n'
             '  media: [N, N]\n'),
}
# Golpe 3 sin precio ni pega (LOCAL_SKILL.md): lo que hay que saber antes de ir, por ángulo
_GOLPE3 = {"precio": "la condición o la pega del precio (tiempo, lo que va aparte, lo que se cobra)",
           "apertura": "precio medio de la fuente, si reservan o no, o lo que aún no tienen",
           "raro": "cuándo ir o cuándo cierra, si hay que reservar, o un dato curioso verificado",
           "joya": "el plato o la regla de la casa que solo saben los de siempre (cómo se pide, cuándo hay)"}
_PRECIO = ('precio: {texto: "NN €", ficha: "NN € … · NN € …", fuente: "<url> (leída el D-mes-AAAA): «cita»"}\n')


def esqueleto(marca: str, pid: str, angulo: str) -> str:
    """Cuerpo de pieza.yaml de una `local` nueva (pieza.py nueva … --formato local --angulo X): un solo `video:`, el
    tema, el lado de la mascota y la llamada ya FIJADOS (10-nov-2026: el lado cambió a mitad de una producción porque
    otra sesión creó otra local) y los huecos «…»/N a rellenar."""
    from engine.production.formats.infografia_temas import TEMAS
    if angulo not in ANGULOS:
        raise ValueError(f"--angulo {angulo!r}; opciones: {', '.join(ANGULOS)}")
    from engine.production.mascotas.portada import anteriores
    previas = []
    for d in anteriores(marca, pid, formato="local")[:3]:
        y = yaml.safe_load((d / "pieza.yaml").read_text(encoding="utf-8")) or {}
        previas.append(y)
    ant = local_anterior(marca, pid) or {}
    k = _h(pid) % len(TEMAS_ROTA)
    tema = next(x for x in TEMAS_ROTA[k:] + TEMAS_ROTA[:k] if x != ant.get("tema") and x in TEMAS)
    pos = 230 if ant.get("lado") == "dcha" else 770
    try:   # la llamada que toca en la marca (todas sus piezas, no solo las locales: scripts/cta.py siguiente, 10-nov-2026)
        from scripts import cta as _cta
        cta = _cta.toca(marca, excluir=pid)
        if cta not in CTA_TIPOS:
            raise ValueError(cta)
    except Exception:  # noqa: BLE001  (como antes: una que no usaron las 3 locales anteriores)
        usados = [((y.get("cta") or {}).get("tipo")) for y in previas]
        cta = next((c for c in CTA_TIPOS if c not in usados), next(c for c in CTA_TIPOS if c != (usados or [None])[0]))
    mascota = MASCOTA_MARCA.get(marca, "madrono")
    video = ('video:\n  voz: 2knAtfaKRxwMzcZVLSWM   # el oso (ElevenLabs «Madrono C»)\n  modelo: eleven_v4\n'
             '  ajustes: {stability: 0.5, similarity_boost: 0.85, style: 0.0, use_speaker_boost: true}\n'
             '  velocidad: 1.12\n' if mascota == "madrono" else
             f'video:\n  velocidad: 1.18             # {mascota.capitalize()}: la voz de la marca\n')
    video += '  pausa_max: 0.2\n  cierre: -0.03\n'
    frase = {"enviar": "Mándaselo a …", "seguir": "Síguenos: te contamos …", "guardar": "Guárdalo para …",
             "comentar": "¿Cuál es tu …? Te leo."}[cta]
    rotulo = {"enviar": "Mándaselo", "seguir": "Síguenos", "guardar": "Guárdalo", "comentar": "Te leo"}[cta]
    return (
        f"# Datos: brands/{marca}/investigacion/… (sección). Copia lo usado, con enlace y cita, en fuentes/datos.md\n"
        f"angulo: {angulo}\n"
        f"tema: {tema}                 # fijado al crear (distinto de la local anterior)\n"
        f"ciudad: {marca.capitalize()}\n"
        'place_id: "ChIJ…"            # scripts\\python-gpu.cmd scripts\\local.py buscar ' + marca + ' "<nombre>": el de MÁS reseñas\n'
        '# ftid: "0x…:0x…"           # solo si la ficha sale de Maps (local.py buscar lo da)\n'
        'nombre: "…"\netiqueta: "Barrio · referencia"\ndireccion: "C. de …, N"\nmetro: "… (LN)"      # sin fuente, quítalo\n'
        + (_PRECIO if angulo == "precio" else '# precio: {texto, ficha, fuente}   # solo con fuente\n')
        + '# resenas: ocultar            # ficha nueva con pocas reseñas\n'
        '# instagram: "cuenta"\n# instagram_fuente: "enlazado desde la web oficial …"\n'
        'palabra_clave: "…"           # tiene que estar en caption_linea1\n'
        + _GANCHO_ANGULO[angulo]
        + 'golpes:                       # 3: qué se come o se ve / lo que sorprende / '
        + _GOLPE3[angulo] + '\n'
        '  - {texto: "… *N …*", voz: "…", media: N}      # texto ≤ ~30 caracteres, voz ≤ 12 palabras\n'
        '  - {texto: "…", voz: "…", media: N}\n'
        '  - {texto: "…", voz: "Ojo, …", media: N}\n'
        'donde:\n  voz: "Calle N, junto a …"   # la última palabra enlaza con la primera del gancho (bucle)\n'
        '  media: [N, N]               # fachada aquí\n'
        f'cta:                          # tipo fijado al crear (el que toca: cta.py siguiente): se mide\n'
        f'  tipo: {cta}\n  voz: "{frase}"   # ≤ 9 palabras, sin tono comercial\n  texto: "{rotulo}"\n'
        'caption_linea1: "… 🍲"\ncaption_datos: ["…"]\nenvio: "📲 Mándaselo a …"\npregunta: "¿… o …? 👇"\n'
        'hashtags: ["#…", "#' + marca + '", "#…"]\n'
        f'musica: {{carpeta: brands/{marca}/musica, tono: guitarra}}\n'
        'pegatina: ninguna\n'
        + video
        + f'presentador:\n  mascota: {mascota}\n  escala: 0.55\n  pos: {pos}                  # fijado al crear (lado contrario a la local anterior)\n'
    )


# ---------- producir ----------

def _tiempos(dur_voz: list[float], nseg: int, hueco: float, con_cta: bool) -> tuple[list[float], list[float], float | None]:
    """Duración de cada tramo de imagen, cuándo entra su voz dentro del tramo y, con llamada, cuándo entra esta en el
    último tramo (el «dónde»). Entre frase y frase quedan `hueco` s de silencio (COLA del clip + lo que falta)."""
    off = [0.0] + [ENTRA] * (nseg - 1)
    ds, t_cta = [], None
    for k in range(nseg):
        if k < nseg - 1:
            ds.append(max(dur_voz[k] + off[k] + hueco - COLA - ENTRA, 1.6))
            continue
        d = off[k] + dur_voz[k]
        if con_cta:
            t_cta = d + max(0.0, hueco - COLA)
            d = t_cta + dur_voz[k + 1]
        ds.append(max(d + 0.6, 3.5))       # la ficha un poco más para leerla; acaba fundiendo al gancho
    return ds, off, t_cta


def producir(spec_path: Path, *, brand: str, log: Any = None) -> Path:
    from PIL import Image

    from engine.core.brand_loader import load_brand
    from engine.production.formats.infografia import _HEAD, _fuente_css
    from engine.production.mascotas import presentador
    from engine.production.musica import _musica

    spec, pieza_dir, t = _cargar(spec_path, brand)
    vid = spec["id"]
    out = salida_pieza(brand, vid)
    avisos = avisos_spec(spec)
    spec["_ficha"] = _ficha_datos(spec)
    spec["_ftid"] = spec["_ficha"]["ftid"]
    fotos = fotos_maps_local(spec, out, log=log) if any(isinstance(m, int) or (isinstance(m, dict) and "foto" in m)
                                                         for m in _medios_todos(spec)) else []
    spec["_ficha_altos"] = altos_ficha(spec, t)
    _parar_si_malas(spec, fotos, pieza_dir)            # antes de gastar voz: ninguna imagen borrosa ni ampliada
    enc = spec.get("_donde_enc") or {}
    abajo = enc.get("modo") == "encuadre" and enc["ficha"] == "abajo"
    if enc.get("modo") == "encuadre":
        print(f"dónde: rótulo encuadrado (ficha {enc['ficha']}, escala {enc['s']:.2f}"
              + (", con relleno" if enc["relleno"] else "") + f"), en pantalla {enc['rotulo_px']}")
    pos_x = presentador.x_pos(spec["presentador"]["pos"], 800)
    lineas, av_g = plan_gestos(spec, brand, pos_x, len(spec["golpes"]))
    avisos += av_g + avisos_variacion(brand, vid, spec["tema"], spec["presentador"]["pos"])

    cfg = spec.get("video") or {}
    voz = load_brand(brand)["production"]["voice"]
    voz = {**voz, **({"voice_id": cfg["voz"]} if cfg.get("voz") else {}), "model": cfg.get("modelo") or voz.get("model"),
           "ajustes": cfg.get("ajustes")}
    vdir = out / "voz"
    vdir.mkdir(parents=True, exist_ok=True)
    textos = _textos(spec)
    vel = float(cfg.get("velocidad", 1.1))
    clips = [iv._tts(x, voz, vdir, vel, cfg.get("pausa_max", 0.2)) for x in textos]   # una toma por frase
    dur_voz = [probe_duration(c) for c in clips]
    trozos = [iv._trozos(iv._palabras(c, x)) for c, x in zip(clips, textos)]

    n = len(spec["golpes"])
    nseg = n + 2                               # tramos de imagen: gancho, golpes y dónde (la llamada va en el dónde)
    con_cta = len(textos) > nseg
    hueco = min(float(cfg.get("hueco", HUECO)), float(cfg.get("pausa_max") or 9.0))
    ds, off, t_cta = _tiempos(dur_voz, nseg, hueco, con_cta)

    css = _css(t, _fuente_css())
    htmls = [html_gancho(spec, _HEAD, css, t), *(html_golpe(g, k, n, _HEAD, css) for k, g in enumerate(spec["golpes"], 1)),
             html_ficha(spec, _HEAD, css, abajo=abajo)]
    if con_cta:
        htmls.append(html_cta(spec["cta"], _HEAD, css, t, pos_x))
    base_sub = len(htmls)
    claves = []
    for k in range(1, len(textos)):            # subtítulos en golpes, dónde y llamada (el gancho lleva su texto grande)
        for j, tr in enumerate(trozos[k]):
            pals = [w["display"] for w in tr["words"]]
            for a in range(len(pals)):
                claves.append((k, j, a))
                htmls.append(f'{_HEAD}<style>{css}</style></head><body><div class="ln subt">'
                             + " ".join(f"<b>{esc_html(p)}</b>" if i == a else esc_html(p) for i, p in enumerate(pals))
                             + "</div></body></html>")
    capas = iv._capas(htmls)
    capa_sub = {c: capas[base_sub + i][0] for i, c in enumerate(claves)}

    velo = _velo(t)
    velo_ficha = _velo_banda(t, spec["_ficha_altos"]["abajo"], FICHA_ABAJO) if abajo else _velo(t, 1150, 215)
    segs_cfg = [spec["gancho"], *spec["golpes"], spec["donde"]]
    segs = []
    for k, seg in enumerate(segs_cfg):
        medios = [_resolver_medio(m, fotos, pieza_dir) for m in _medios_seg(seg)]
        if k == nseg - 1 and enc.get("modo") == "encuadre":
            medios = [{**m, "_encuadre": enc} for m in medios]
        d = ds[k]
        cortes = iv.cortes_en_frases(len(medios), d, [tr["start"] + off[k] for tr in trozos[k]]) if len(medios) > 1 else []
        sentido = 1 if (k + _h(vid)) % 2 == 0 else -1
        if k == 0:
            fn = _seg_gancho(medios, d, sentido, capas[0], velo, spec["angulo"])
        else:
            ultimo = k == nseg - 1
            partes = [(trozos[k], k, off[k])] + ([(trozos[nseg], nseg, t_cta)] if ultimo and con_cta else [])
            # con la ficha «abajo», el dónde va sin subtítulos: la ficha está donde irían
            fn = _segmento(medios, d, sentido, capas[k], None if ultimo and abajo else _subtitulos(partes, capa_sub),
                           velo_ficha if ultimo else velo, cortes,
                           extra=_pinta_cta(capas[nseg], t_cta) if ultimo and con_cta else None)
        segs.append((fn, d, off[k]))

    total = sum(d for _, d, _ in segs)
    voces, t0 = [], 0.0
    for (_, d, o), c in zip(segs, clips):
        voces.append((c, t0 + o))
        t0 += d
    if con_cta:
        voces.append((clips[nseg], total - ds[-1] + t_cta))

    primero = segs[0][0](0.0)
    portada = out / f"{vid}_portada.png"
    primero.save(portada)
    video = out / "_video.mp4"
    ff = subprocess.Popen([ffmpeg_bin(), "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "19",
                           "-pix_fmt", "yuv420p", str(video)], stdin=subprocess.PIPE)
    previo = None
    for s, (fn, d, _) in enumerate(segs):
        nf = int(round(d * FPS))
        for i in range(nf):
            tt = i / FPS
            fr = fn(tt)
            if previo is not None and tt < FUNDIDO:
                fr = Image.blend(previo, fr, tt / FUNDIDO)
            if s == len(segs) - 1 and tt > d - BUCLE:      # bucle: funde al fotograma 0 del gancho
                # completo 0,2 s antes del final (m45, 10-nov-2026: el último fotograma aún arrastraba la ficha)
                fr = Image.blend(fr, primero, iv._suave(min(1.0, (tt - (d - BUCLE)) / (BUCLE - 0.2))))
            ff.stdin.write(fr.tobytes())
            ultimo = fr
        previo = ultimo
        getattr(fn, "cerrar", lambda: None)()
    ff.stdin.close()
    if ff.wait() != 0:
        raise RuntimeError("FFmpeg vídeo falló")

    pres = {**spec["presentador"], "lineas": lineas}
    if pres.get("extra"):
        lineas[0]["extra"] = {**pres["extra"], **(lineas[0].get("extra") or {})}
    from engine.production.escenas import capa_sfx
    lv = presentador.lineas_por_voz(pres, voces)
    # bucle (10-nov-2026): el gesto del «dónde» (metro) o de la llamada en el último fotograma no casaba con el del
    # primero (aviso de bucle ≥ 4 %): en el último medio segundo la mascota vuelve, callada, al gesto de apertura
    lv.append({"t0": max(0.0, total - BUCLE - 0.2), "tv": total, "dur": 0.0, "palabras": [], "clip": None,
               "codi": {"expr": lineas[0]["expr"], "extra": dict(lineas[0].get("extra") or {}), "d": 0.3,
                        "sonidos_auto": False}})
    efectos = presentador.aplicar({**spec, "presentador": pres}, video, lv, total, portada=portada, log=log)
    sfx = capa_sfx(efectos, total, out / "_sfx.wav") if efectos and spec.get("sonidos", True) is not False else None
    if sfx:
        voces = [*voces, (sfx, 0.0)]
    musica = _musica(spec)
    audio = iv._audio(voces, musica, total, out / "_audio.m4a")
    audio_voz = iv._audio(voces, None, total, out / "_audio_voz.m4a")
    final = out / f"{vid}_FINAL.mp4"
    for pista, dest in ((audio, final), (audio_voz, out / f"{vid}_SIN_MUSICA.mp4")):
        r = subprocess.run([ffmpeg_bin(), "-y", "-v", "error", "-i", str(video), "-i", str(pista), "-c:v", "copy",
                            "-c:a", "copy", "-shortest", "-movflags", "+faststart", str(dest)],
                           capture_output=True, text=True, timeout=300, stdin=subprocess.DEVNULL)
        if r.returncode != 0:
            raise RuntimeError(f"FFmpeg mux falló:\n{(r.stderr or '')[-800:]}")
    video.unlink(missing_ok=True)

    if not 15 <= total <= 25:
        avisos.append(f"dura {total:.1f} s (objetivo 15-25 s)")
    textos_publicacion(spec, musica, out, brand)
    (out / "_local.json").write_text(json.dumps({"primer_gesto": lineas[0]["expr"], "tema": spec["tema"],
                                                 "pos": spec["presentador"]["pos"], "angulo": spec["angulo"],
                                                 "cta": (spec.get("cta") or {}).get("tipo"),
                                                 "donde": {k: enc[k] for k in ("modo", "ficha") if k in enc} or None,
                                                 "duracion_s": round(total, 2), "avisos": avisos},
                                                ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"local {vid}: {total:.1f} s · tema {spec['tema']} · mascota en {spec['presentador']['pos']} · abre con "
          f"«{lineas[0]['expr']}» · llamada {(spec.get('cta') or {}).get('tipo') or '—'}")
    for a in avisos:
        print(f"AVISO {a}")
    if log:
        log.info("local_ok", extra={"id": vid, "duracion_s": round(total, 1)})
    return final


# ---------- textos de publicación ----------

def caption(spec: dict, musica: Path | None, con_arroba: bool = True) -> str:
    f = spec["_ficha"]
    cuenta = f" @{spec['instagram']}" if con_arroba and spec.get("instagram") and spec.get("instagram_fuente") else ""
    lineas = [spec.get("caption_linea1") or re.sub(r"\*", "", spec["gancho"]["texto"]), ""]
    lineas.append(f"📍 {f['nombre']}{cuenta}" + (f" · {spec['direccion']}" if spec.get("direccion") else ""))
    if f.get("metro"):
        lineas.append(f"🚇 Metro {f['metro']}")
    lineas += [f"· {x}" for x in (spec.get("caption_datos") or [])]
    if f.get("precio"):
        lineas.append(f"💶 {f['precio']}")
    lineas.append("")
    if spec.get("envio"):
        lineas.append(spec["envio"])
    if spec.get("pregunta"):
        lineas.append(spec["pregunta"])
    lineas += ["", " ".join((spec.get("hashtags") or [])[:3])]
    from engine.production.musica import credito_musica
    cr = credito_musica(musica)
    if cr:
        lineas += ["", cr]
    return "\n".join(lineas).strip()


def extras_reel(spec: dict, brand: str | None) -> dict:
    """Lo que el publicador añade al reel de Instagram (10-nov-2026): `audio_name` de la pieza o, si no, el de la marca
    (brand.yaml), y `location_id` si la pieza trae `ubicacion: {id, nombre}` (scripts/local.py ubicacion)."""
    extra: dict = {}
    audio = spec.get("audio_name")
    if not audio and brand:
        try:
            cfg = yaml.safe_load((brand_root(brand) / "config" / "brand.yaml").read_text(encoding="utf-8")) or {}
            audio = cfg.get("audio_name")
        except Exception:  # noqa: BLE001 — sin nombre de audio el reel sale igual
            audio = None
    if audio:
        extra["audio_name"] = str(audio)
    ub = spec.get("ubicacion") or {}
    if isinstance(ub, dict) and ub.get("id"):
        extra["location_id"] = str(ub["id"])
    return extra


def textos_publicacion(spec: dict, musica: Path | None, out: Path, brand: str | None = None) -> None:
    """_PUBLISH.txt, _TIKTOK.txt (sin @) y _publicar.json, con el mismo esquema que infografía (lo lee el publicador)."""
    vid = spec["id"]
    cap = caption(spec, musica)
    (out / f"{vid}_PUBLISH.txt").write_text(cap + "\n", encoding="utf-8")
    (out / f"{vid}_TIKTOK.txt").write_text(caption(spec, None, con_arroba=False) + "\n", encoding="utf-8")
    ig = spec.get("instagram") if spec.get("instagram_fuente") else None
    meta = {"id": vid, "caption": cap, "user_tags": [ig] if ig else [], "colaboradores": [],
            "video": str(out / f"{vid}_FINAL.mp4"), "video_sin_musica": str(out / f"{vid}_SIN_MUSICA.mp4"),
            "portada": str(out / f"{vid}_portada.png"), "carrusel": [],
            "titulo_youtube": (spec.get("titulo_youtube") or re.sub(r"\*", "", spec["gancho"]["texto"]) + " #shorts")[:100]}
    meta.update(extras_reel(spec, brand))
    (out / f"{vid}_publicar.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")


# ---------- vista previa (sin voz ni mascota) ----------

def previa(spec_path: Path, *, brand: str, out: Path | None = None) -> Path:
    """Sin gastar ElevenLabs (duraciones estimadas a 2,9 palabras/s), en ~15 s:
    - para en seco si alguna imagen no pasa la calidad (comprobar_calidad);
    - `previa/local.png`: fotograma 0 (portada sin mascota) + uno por imagen de cada golpe y de la ficha, con el hueco de
      la mascota y la zona segura pintados;
    - `previa/golpes/<nn>_<tramo>.png`: CADA imagen tal como se va a ver (540x960, sin marcas), una por archivo, para
      mirarla a tamaño real: si el plato sale cortado, descentrado o blando, cambia la foto o ajusta `foco`;
    - el movimiento del gancho en el primer medio segundo (movimiento_gancho)."""
    from PIL import Image, ImageDraw

    from engine.production.formats.infografia import _HEAD, _fuente_css
    from engine.production.mascotas import presentador
    spec, pieza_dir, t = _cargar(spec_path, brand)
    base = Path(out) if out else salida_pieza(brand, spec["id"])   # `out`: pruebas fuera de brands/ (sin crear pieza)
    out = base / "previa"
    golpes_dir = out / "golpes"
    golpes_dir.mkdir(parents=True, exist_ok=True)
    for f in golpes_dir.glob("*.png"):
        f.unlink()
    for a in avisos_spec(spec):
        print(f"AVISO {a}")
    spec["_ficha"] = _ficha_datos(spec)
    spec["_ftid"] = spec["_ficha"]["ftid"]
    fotos = fotos_maps_local(spec, base)
    spec["_ficha_altos"] = altos_ficha(spec, t)
    _parar_si_malas(spec, fotos, pieza_dir)
    enc = spec.get("_donde_enc") or {}
    abajo = enc.get("modo") == "encuadre" and enc["ficha"] == "abajo"
    if enc.get("modo"):
        print(f"dónde: {enc['modo']}" + (f" · ficha {enc['ficha']} · escala {enc['s']:.2f}"
                                         + (" · con relleno" if enc["relleno"] else "") if enc["modo"] == "encuadre" else "")
              + (f" · rótulo en pantalla {enc['rotulo_px']}" if enc.get("rotulo_px") else ""))
    pos_x = presentador.x_pos(spec["presentador"]["pos"], 800)
    lineas, av = plan_gestos(spec, brand, pos_x, len(spec["golpes"]))
    for a in av + avisos_variacion(brand, spec["id"], spec["tema"], spec["presentador"]["pos"]):
        print(f"AVISO {a}")
    print(f"tema {spec['tema']} · mascota en {spec['presentador']['pos']} · abre con «{lineas[0]['expr']}»"
          f" · llamada {(spec.get('cta') or {}).get('tipo') or '—'}")
    css = _css(t, _fuente_css())
    n = len(spec["golpes"])
    htmls = [html_gancho(spec, _HEAD, css, t), *(html_golpe(g, k, n, _HEAD, css) for k, g in enumerate(spec["golpes"], 1)),
             html_ficha(spec, _HEAD, css, abajo=abajo)]
    if spec.get("cta"):
        htmls.append(html_cta(spec["cta"], _HEAD, css, t, pos_x))
    capas = iv._capas(htmls)
    velo = _velo(t)
    velo_ficha = _velo_banda(t, spec["_ficha_altos"]["abajo"], FICHA_ABAJO) if abajo else _velo(t, 1150, 215)
    fotos_out = []
    nombres = ["gancho", *(f"golpe{k}" for k in range(1, n + 1)), "donde"]
    for k, seg in enumerate([spec["gancho"], *spec["golpes"], spec["donde"]]):
        medios = [_resolver_medio(m, fotos, pieza_dir) for m in _medios_seg(seg)]
        if k == n + 1 and enc.get("modo") == "encuadre":
            medios = [{**m, "_encuadre": enc} for m in medios]
        d = max(_palabras_de(seg.get("voz", "")) / 2.9, 2.0)
        ultimo = k == n + 1
        t_cta = None
        if ultimo and spec.get("cta"):
            t_cta = d
            d += _palabras_de(spec["cta"].get("voz", "")) / 2.9
        if k == 0:   # gancho: fotograma 0 (portada) y uno de cada imagen
            fn = _seg_gancho(medios, d, 1, capas[0], velo, spec["angulo"])
            tramos = len(medios[:2])
            tiempos = [0.0] + ([d * 0.75] if tramos > 1 else [])
            mov = movimiento_gancho(medios, d)
            print(f"movimiento del gancho en 0,5 s: {mov:.1f} % (mín. {MOVIMIENTO_MIN})"
                  + ("" if mov >= MOVIMIENTO_MIN else " · AVISO casi quieto: otra imagen con más detalle o `zoom` mayor"))
        else:
            fn = _segmento(medios, d, 1, capas[k], None, velo_ficha if ultimo else velo, None, anima="fijo",
                           extra=_pinta_cta(capas[n + 2], t_cta) if t_cta is not None else None)
            tiempos = [d * (j + 0.5) / len(medios) for j in range(len(medios))]
            if t_cta is not None:
                tiempos.append(d - 0.05)
        for j, tt in enumerate(tiempos):
            fr = fn(tt)
            letra = "" if len(tiempos) == 1 else "_" + "abcdefgh"[j]
            if t_cta is not None and j == len(tiempos) - 1:
                letra = "_cta"
            fr.resize((540, 960), Image.LANCZOS).save(golpes_dir / f"{k:02d}_{nombres[k]}{letra}.png")
            dr = ImageDraw.Draw(fr, "RGBA")
            for z in ((0, 1450, 1080, 1920), (950, 850, 1080, 1700), (0, 0, 1080, 200)):
                dr.rectangle(z, fill=(255, 0, 0, 60), outline=(255, 0, 0, 180), width=3)
            dr.rectangle((pos_x - 165, 1000, pos_x + 165, 1430), outline=(255, 255, 0, 220), width=5)   # hueco de la mascota
            if ultimo and enc.get("rotulo_px"):
                dr.rectangle(tuple(enc["rotulo_px"]), outline=(0, 255, 120, 220), width=4)      # el rótulo que va entero
            fotos_out.append(fr.resize((360, 640)))
        getattr(fn, "cerrar", lambda: None)()
    hoja = Image.new("RGB", (360 * len(fotos_out) + 10 * (len(fotos_out) - 1), 640), "white")
    for k, f in enumerate(fotos_out):
        hoja.paste(f, (k * 370, 0))
    dest = out / "local.png"
    hoja.save(dest)
    print(f"cada imagen a tamaño real: {golpes_dir} (mírala una a una)")
    return dest
