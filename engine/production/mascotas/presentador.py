"""Presentador: la mascota pequeña en una esquina que comenta el vídeo de detrás, en CUALQUIER formato del motor de
escenas (explica, lista, elige, ranking, meses, puentes…). Se pinta aparte y se pega encima (`capa.superponer`).

Spec de la pieza:
    presentador: {mascota: ejemplo, pos: dcha|izda|centro|<x>, escala: 0.62, y: 1430, expr: neutro, pagina: {…},
                  lineas: [ {…}, … ] o {<nº de frase>: {…}}}
`lineas` va por frase de la voz, en el orden en que suenan (en explica, cada escena lleva su `codi:` y no hace falta).
Cada una (todo opcional):
    pos      dcha|izda|centro|<x>: si cambia, cruza andando al empezar la frase (`anda_dur`, 0,9 s)
    expr     expresión de partida (EXPR del muñeco) + `extra` (ajustes sueltos de la pose) + `d` (transición, 0,25 s)
    momentos [{en: palabra, expr, extra, d, abre, cierra}]: cambia justo cuando la voz dice la palabra
    abre / cierra   (mascotas con libro) abre o cierra el libro
    sello    {texto, sub, en, hasta_en | dura, x, y}: sello de goma (ILEGAL, LEGAL, MITO…)
    sonidos_auto: false  (por defecto cada expresión con sonido lo pone: `sonidos_de(mascota)`)
ZONA SEGURA (el autor, 22-oct-2026: «no puede estar escondido»). En Reels, TikTok y Shorts la interfaz tapa el vídeo:
- abajo, de y≈1450 hacia abajo: la descripción, el nombre del canal y el audio;
- a la derecha, en x > ~950 (de y≈850 a 1700): los botones;
- arriba, en y < ~200: las pestañas.
Por eso los pies de la mascota no bajan de Y_MAX y su x queda entre X_MIN y X_MAX. Las piezas que pidan otra cosa se
recortan a la zona segura, con aviso.
El dibujo de la escena debe dejarle libre su hueco, en el lado donde esté: unos 330 x 480 px a escala 0,62 por encima
de y=1430.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

POS = {"dcha": 800, "izda": 200, "centro": 540}
Y_MAX, X_MIN, X_MAX = 1430, 180, 810      # zona segura (ver arriba): pies por encima de la descripción, lejos de botones
# Mascotas con silueta más ancha a la derecha (una cola o algo en la mano): margen extra antes de x=950
_X_DCHA_MASCOTA: dict = {}   # mascota -> x máxima a la derecha
# La de un vídeo horizontal de YouTube (formats/largo.py, 28-oct-2026): no hay botones ni descripción encima; solo se
# deja un margen al borde (la barra del reproductor sale al pasar el ratón y se va)
ZONA_VERTICAL = {"pos": POS, "y_max": Y_MAX, "x_min": X_MIN, "x_max": X_MAX}
ZONA_16_9 = {"pos": {"dcha": 1690, "izda": 230, "centro": 960}, "y_max": 1050, "x_min": 170, "x_max": 1750}


def x_pos(valor: Any, actual: float, zona: dict | None = None, *, mascota: str | None = None) -> float:
    z = zona or ZONA_VERTICAL
    if valor == "dcha" and z is ZONA_VERTICAL and mascota in _X_DCHA_MASCOTA:
        x = float(_X_DCHA_MASCOTA[mascota])
    else:
        x = actual if valor is None else float(z["pos"].get(valor, valor))
    x_max = _X_DCHA_MASCOTA[mascota] if (z is ZONA_VERTICAL and mascota in _X_DCHA_MASCOTA) else z["x_max"]
    return min(max(x, z["x_min"]), x_max)


def y_pies(pres: dict, zona: dict | None = None) -> float:
    y_max = (zona or ZONA_VERTICAL)["y_max"]
    y = float(pres.get("y", y_max))
    if y > y_max:
        print(f"presentador: y={y:g} queda debajo de la zona segura → {y_max}")
    return min(y, y_max)


def sonidos_de(mascota: str) -> dict[str, str]:
    """Sonido de cada expresión: los comunes (SONIDO_EXPR) + los propios del muñeco (`SONIDOS` de su módulo)."""
    import importlib

    from engine.production.mascotas.comun import SONIDO_EXPR
    return {**SONIDO_EXPR, **getattr(importlib.import_module(f"engine.production.mascotas.{mascota}"), "SONIDOS", {})}


def directivas(pres: dict, n: int) -> list[dict]:
    """`presentador.lineas` (lista o {índice: …}) → una directiva por frase."""
    lin = pres.get("lineas") or []
    if isinstance(lin, dict):
        return [lin.get(i) or lin.get(str(i)) or {} for i in range(n)]
    return [(lin[i] if i < len(lin) else None) or {} for i in range(n)]


_PALABRAS_ENFASIS = {
    "gratis", "gratuito", "gratuita", "ojo", "cuidado", "truco", "secreto", "prohibido",
    "ilegal", "multa", "chollo", "nuevo", "nueva", "nunca", "nadie", "siempre",
    "euros", "ciento", "rebaja", "descuento", "solo", "primero", "record", "brutal", "locura",
}
_GESTOS_FUERTES = {"asombro", "horror", "idea", "exaltado", "risa", "salta", "celebra", "sello", "veredicto"}
_ETIQUETAS_TONO = {
    "laughs": "risa", "chuckles": "contento", "whispers": "susurra",
    "surprised": "asombro", "gasps": "asombro", "mischievously": "picaro",
    "excited": "exaltado", "sighs": "triste",
}


def enriquecer_pistas(
    pres: dict,
    lineas: list[dict],
    keys: list[dict],
    audio: dict | None = None,
    *,
    zona: dict | None = None,
) -> list[dict]:
    """Auto-acting determinista ($0 IA): añade mirada contextual al contenido, micro-gestos ligeros en frases
    planas `neutro`, reacciones a puntuación/etiquetas de tono, picos RMS y anticipación de 70 ms antes de gestos
    fuertes. Nunca pisa `expr`, `momentos:` ni `miraX`/`miraY` explícitos del guionista."""
    import re

    from engine.production.mascotas import portada
    from engine.production.mascotas.comun import _norm

    z = zona or ZONA_VERTICAL
    centro_x = float(z["pos"].get("centro", 540.0))
    mascota = pres["mascota"]
    disp = set(portada.disponibles(mascota))
    out = [dict(k, extra=dict(k.get("extra") or {})) for k in keys]
    base_keys = list(out)
    x_cur = x_pos(pres.get("pos", "dcha"), z["pos"]["dcha"], z, mascota=mascota)
    escala_base = float(pres.get("escala", 0.62))
    auto_gestos = bool(pres.get("auto_gestos", True))
    nav = 1 if pres.get("navidad") else 0

    def cerca(t: float, margen: float = 0.30) -> bool:
        return any(abs(float(k.get("t", -99)) - t) < margen for k in base_keys)

    def push(item: dict) -> None:
        if nav:
            item.setdefault("extra", {})["navidad"] = 1
        out.append(item)

    # 1. Entrada opcional en t=0 (`presentador.entra: asoma | salta`)
    entra = pres.get("entra")
    if entra and out:
        k0 = out[0]
        if entra == "asoma":
            k_in = {
                "t": 0.0, "d": 0.0, "ex": k0.get("ex", "neutro"),
                "x": k0.get("x", x_cur), "y": float(k0.get("y", z["y_max"])) + 160,
                "escala": float(k0.get("escala", escala_base)) * 0.88,
                "extra": {**(k0.get("extra") or {}), "estira": 0.08, "miraX": 0.0, "miraY": 0.0},
            }
            out.insert(0, k_in)
            k0["t"], k0["d"], k0["e"] = 0.04, 0.34, "rebote"
        elif entra == "salta":
            k_in = {
                "t": 0.0, "d": 0.0, "ex": k0.get("ex", "neutro"),
                "x": k0.get("x", x_cur), "y": float(k0.get("y", z["y_max"])),
                "escala": float(k0.get("escala", escala_base)) * 0.72,
                "extra": {**(k0.get("extra") or {}), "estira": -0.10, "bob": 18},
            }
            out.insert(0, k_in)
            k0["t"], k0["d"], k0["e"] = 0.04, 0.32, "rebote"

    # 2. Anticipación de 70 ms (micro-squash) antes de gestos fuertes
    for k in base_keys:
        tk = float(k.get("t", 0.0))
        if k.get("ex") in _GESTOS_FUERTES and tk >= 0.30:
            t_ant = round(tk - 0.075, 3)
            if not cerca(t_ant, 0.05):
                push({"t": t_ant, "d": 0.07, "extra": {"estira": -0.055, "bob": 10}})

    rms_acento = (audio or {}).get("acento") or []
    rms_paso = float((audio or {}).get("paso", 0.02))

    # 3. Mirada contextual, puntuación, etiquetas de tono y picos RMS por frase
    for ln in lineas:
        cd = ln.get("codi") or {}
        if cd.get("pos") is not None:
            x_cur = x_pos(cd.get("pos"), x_cur, z, mascota=mascota)
        dir_cont = -1.0 if x_cur >= centro_x else 1.0
        tv, dur = float(ln["tv"]), float(ln.get("dur", 0.0))
        pal = ln.get("palabras") or []
        voz_raw = str(ln.get("voz") or "")
        ex_frase = cd.get("expr") or pres.get("expr") or "neutro"

        tags = re.findall(r"\[([a-zA-Z]+)\]", voz_raw)
        if tags and ex_frase == "neutro":
            for tg in tags:
                g_tag = _ETIQUETAS_TONO.get(tg.lower())
                if g_tag and g_tag in disp and not cerca(tv + 0.05, 0.20):
                    push({"t": round(tv, 3), "d": 0.22, "ex": g_tag, "extra": {"gesticula": 0.78}})
                    break

        if "miraX" not in (cd.get("extra") or {}):
            t_eye = round(tv + 0.08, 3)
            if not cerca(t_eye, 0.14):
                push({"t": t_eye, "d": 0.18, "extra": {"miraX": 0.0, "miraY": 0.0, "ladeo": 0.0}})

        ultima_reac = tv - 1.0
        for w in pal:
            txt_w = str(w.get("text") or w.get("display") or "").strip()
            wt = tv + float(w.get("start", 0.0))
            if wt - ultima_reac < 0.95 or wt > tv + dur - 0.15:
                continue
            nw = _norm(txt_w)
            es_preg = ("¿" in txt_w or "?" in txt_w)
            es_excl = ("¡" in txt_w or "!" in txt_w)
            es_num = bool(re.search(r"\d|€|%", txt_w))
            es_kw = nw in _PALABRAS_ENFASIS

            if es_num or es_kw:
                if not cerca(wt, 0.25):
                    item: dict[str, Any] = {
                        "t": round(max(tv, wt - 0.06), 3), "d": 0.20,
                        "extra": {
                            "miraX": round(dir_cont * 0.54, 2), "miraY": -0.22,
                            "cejaY": -13, "cejaAsim": 0.55,
                            "ladeo": round(dir_cont * 5.5, 1), "gesticula": 0.92,
                        },
                    }
                    if auto_gestos and ex_frase == "neutro" and not cd.get("momentos"):
                        g_dir = "senalaIzq" if dir_cont < 0 else "senala"
                        if g_dir in disp:
                            item["ex"] = g_dir
                    if es_num:
                        item["escala"] = round(escala_base * 1.055, 3)
                        push({"t": round(wt + 0.55, 3), "d": 0.26, "escala": escala_base,
                              "extra": {"miraX": 0.0, "miraY": 0.0, "cejaY": -4, "ladeo": 0.0, "gesticula": 0.65}})
                    else:
                        push({"t": round(wt + 0.70, 3), "d": 0.24,
                              "extra": {"miraX": 0.0, "miraY": 0.0, "cejaY": -4, "ladeo": 0.0, "gesticula": 0.65}})
                    push(item)
                    ultima_reac = wt
            elif es_preg:
                if not cerca(wt, 0.25):
                    q_item: dict[str, Any] = {
                        "t": round(max(tv, wt - 0.05), 3), "d": 0.22,
                        "extra": {
                            "cejaAsim": 0.80, "cejaY": -12, "ladeo": round(-dir_cont * 7.5, 1),
                            "miraX": 0.0, "miraY": -0.06, "gesticula": 0.85,
                        },
                    }
                    if auto_gestos and ex_frase == "neutro" and not cd.get("momentos") and "pensativo" in disp:
                        q_item["ex"] = "pensativo"
                    push(q_item)
                    push({"t": round(wt + 0.75, 3), "d": 0.26,
                          "extra": {"cejaAsim": 0.25, "cejaY": -4, "ladeo": 0.0, "gesticula": 0.65}})
                    ultima_reac = wt
            elif es_excl:
                if not cerca(wt, 0.25):
                    push({"t": round(max(tv, wt - 0.05), 3), "d": 0.18, "e": "rebote",
                          "extra": {"cejaY": -16, "estira": 0.045, "gesticula": 0.95, "miraX": 0.0}})
                    push({"t": round(wt + 0.55, 3), "d": 0.25,
                          "extra": {"cejaY": -4, "estira": 0.0, "gesticula": 0.65}})
                    ultima_reac = wt

        if dur >= 2.2 and ultima_reac < tv and rms_acento:
            i0 = max(0, int((tv + 0.45) / rms_paso))
            i1 = min(len(rms_acento) - 1, int((tv + dur - 0.45) / rms_paso))
            if i1 > i0:
                best_i = max(range(i0, i1 + 1), key=lambda i: rms_acento[i])
                if rms_acento[best_i] >= 0.48:
                    tp = round(best_i * rms_paso, 3)
                    if not cerca(tp, 0.30):
                        push({"t": max(tv, round(tp - 0.05, 3)), "d": 0.22,
                              "extra": {"miraX": round(dir_cont * 0.46, 2), "miraY": -0.18,
                                        "cejaY": -11, "ladeo": round(dir_cont * 4.5, 1), "gesticula": 0.88}})
                        push({"t": round(min(tv + dur - 0.05, tp + 0.72), 3), "d": 0.25,
                              "extra": {"miraX": 0.0, "miraY": 0.0, "cejaY": -4, "ladeo": 0.0, "gesticula": 0.62}})

    out.sort(key=lambda k: float(k.get("t", 0.0)))
    return out


def pistas(pres: dict, lineas: list[dict], zona: dict | None = None, *, audio: dict | None = None):
    """Pistas en segundos ABSOLUTOS para `capa.superponer`: (keys, habla, andares, sellos, efectos).
    `lineas`: por frase {t0: cuándo empieza su tramo (cambios de pose y paseos), tv: cuándo empieza la voz, dur,
    palabras (con `start` relativo a tv), codi: directiva de esa frase}. `zona`: ZONA_VERTICAL (por defecto) o
    ZONA_16_9. Una frase puede cambiar el tamaño del muñeco con `escala:` (crece o mengua en `d`)."""
    from engine.production.mascotas import visemas_es
    from engine.production.mascotas.comun import _en
    mascota = pres["mascota"]
    SONIDO_EXPR = sonidos_de(mascota)
    esc_c, y = float(pres.get("escala", 0.62)), y_pies(pres, zona)
    x = x_pos(pres.get("pos", "dcha"), (zona or ZONA_VERTICAL)["pos"]["dcha"], zona, mascota=mascota)
    base_extra = {"navidad": 1} if pres.get("navidad") else {}
    keys, habla, andares, sellos, efectos = [], [], [], [], []
    for k, ln in enumerate(lineas):
        cd, c0, tv, pal = ln.get("codi") or {}, ln["t0"], ln["tv"], ln.get("palabras") or []
        habla.append([round(tv, 3), round(tv + ln["dur"], 3), visemas_es(pal, tv, clip=ln.get("clip"))])
        nx = x_pos(cd.get("pos"), x, zona, mascota=mascota)
        if nx != x:                                     # cruza andando al empezar el tramo
            dw = float(cd.get("anda_dur", 0.9))
            andares.append({"t0": round(c0, 3), "t1": round(c0 + dw, 3), "x0": x, "x1": nx})
            keys.append({"t": round(c0 + dw, 3), "d": 0, "x": nx})
            efectos.append(("pasos", c0, -4))
        clave = {"t": round(c0, 3) if k else 0.0, "d": cd.get("d", 0.25) if k else 0,
                 "ex": cd.get("expr", pres.get("expr", "neutro")),
                 "extra": {"gesticula": 0.6, **base_extra, **(cd.get("extra") or {})}}
        if k == 0:
            clave.update(x=x, y=y, escala=float(cd.get("escala", esc_c)))
        elif cd.get("escala"):
            clave["escala"] = float(cd["escala"])
        if cd.get("abre"):                              # abierto ocupa 300 más a su izquierda: que no se salga
            clave.update(tapa=1, d=0.55, **({"x": nx + 300 * esc_c} if nx < 540 else {}))
            efectos.append(("libro_abre", c0, 0))
        if cd.get("cierra"):
            clave.update(tapa=0, x=nx, d=0.45)
            efectos.append(("libro_cierra", c0, 0))
        keys.append(clave)
        if clave["ex"] in SONIDO_EXPR and cd.get("sonidos_auto", True):
            efectos.append((SONIDO_EXPR[clave["ex"]], c0, -2))
        for m in cd.get("momentos") or []:
            tm = _en(pal, m["en"], tv) - 0.05
            km = {"t": round(tm, 3), "d": m.get("d", 0.22), "ex": m.get("expr"),
                  "extra": {"gesticula": 0.6, **base_extra, **(m.get("extra") or {})}}
            if m.get("abre"):
                km.update(tapa=1, d=0.55, **({"x": nx + 300 * esc_c} if nx < 540 else {}))
                efectos.append(("libro_abre", tm, 0))
            if m.get("cierra"):
                km.update(tapa=0, x=nx, d=0.45)
                efectos.append(("libro_cierra", tm, 0))
            keys.append(km)
            if m.get("expr") in SONIDO_EXPR:
                efectos.append((SONIDO_EXPR[m["expr"]], tm, -2))
        if cd.get("sello"):
            s = cd["sello"]
            ts = _en(pal, s["en"], tv) if s.get("en") else tv + 0.3
            hasta = _en(pal, s["hasta_en"], tv) if s.get("hasta_en") else ts + float(s.get("dura", 2.5))
            sellos.append({"id": f"sello{k}", "t": round(ts, 3), "t1": round(hasta, 3), "texto": s["texto"],
                           "sub": s.get("sub", ""), "x": s.get("x", 540), "y": s.get("y", 760)})
            from engine.production.mascotas import SELLO_VERDE, SELLOS
            acierto = (s.get("color") or SELLOS.get(s["texto"].upper())) == SELLO_VERDE   # LEGAL, LEY, RENTABLE…
            efectos += [("sello", ts + 0.12, 2), ("correcto" if acierto else "error", ts + 0.25, -2)]
        x = nx
    keys.sort(key=lambda k: k["t"])
    if pres.get("auto_acting", True):
        keys = enriquecer_pistas(pres, lineas, keys, audio=audio, zona=zona)
    return keys, habla, andares, sellos, efectos


def lineas_por_voz(pres: dict, voces_t: list[tuple[Path, float]]) -> list[dict]:
    """Tramos por defecto (formatos que no son explica): uno por frase, empieza 0,1 s antes de la voz. Las palabras
    salen de la caché de Whisper que deja `escenas.voces` junto a cada clip (<clip>.palabras.json)."""
    from engine.production.assembler import probe_duration
    out = []
    for (clip, ini), cd in zip(voces_t, directivas(pres, len(voces_t))):
        cache = Path(clip).with_suffix(".palabras.json")
        pal = json.loads(cache.read_text(encoding="utf-8")) if cache.exists() else []
        out.append({"t0": max(0.0, ini - 0.1), "tv": ini, "dur": probe_duration(clip), "palabras": pal, "codi": cd, "clip": clip})
    return out


def aplicar(spec: dict, video: Path, lineas: list[dict], total: float, *, portada: Path | None = None,
            log: Any = None) -> list[tuple[str, float, float]]:
    """Pinta el presentador encima de `video` (lo reemplaza) y devuelve sus efectos de sonido. Si hay `portada`,
    la rehace con el primer fotograma (para que salga la mascota)."""
    if (spec.get("presentador") or {}).get("avatar"):   # avatar humano de vídeo (16-nov-2026): solo en frases marcadas
        from engine.production.mascotas import avatar_video
        return avatar_video.aplicar(spec, video, lineas, total, portada=portada, log=log)
    import subprocess

    from engine.production.assembler import ffmpeg_bin
    from engine.production.mascotas import energia_voz
    from engine.production.mascotas.capa import superponer
    pres = spec["presentador"]
    audio = energia_voz([(ln["clip"], ln["tv"]) for ln in lineas if ln.get("clip")], total)
    keys, habla, andares, sellos, efectos = pistas(pres, lineas, audio=audio)
    base = video.with_name(video.stem + "_base" + video.suffix)
    video.replace(base)
    superponer(base, video, total, keys, habla, andares=andares, sellos=sellos, pagina=pres.get("pagina"),
               mascota=pres["mascota"], audio=audio, log=log)
    base.unlink(missing_ok=True)
    if portada:
        subprocess.run([ffmpeg_bin(), "-y", "-v", "error", "-i", str(video), "-frames:v", "1", str(portada)],
                       capture_output=True, timeout=60, stdin=subprocess.DEVNULL)
    return efectos
