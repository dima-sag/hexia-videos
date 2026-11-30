"""CTA de cada vídeo (comentar, enviar, guardar, seguir…): lo apunta en `ficha.cta` y mide qué consigue cada uno.

el autor, 10-nov-2026: «todos los vídeos deben tener un CTA de una lista predefinida, y saber qué CTA tiene cada vídeo
para analizar si ha afectado en visitas, comentarios, seguidores… y la media de los que no tienen».
La lista y las frases de cada marca: engine/production/formats/ctas.yaml. Sin IA: reglas.

    scripts\\python-gpu.cmd scripts\\cta.py clasificar [--marca M] [--hacer]   # deduce y (con --hacer) escribe ficha.cta
    scripts\\python-gpu.cmd scripts\\cta.py ver <marca>                         # pieza → tipo, forma, texto
    scripts\\python-gpu.cmd scripts\\cta.py siguiente <marca>                   # qué tipo toca en la próxima pieza
    scripts\\python-gpu.cmd scripts\\cta.py resumen [--marca M] [--red youtube] # qué consigue cada tipo (medianas)

`docs_cta(piezas, hist)` es lo que engancha scripts/estadisticas.py (doc `_cta` del panel): solo usa la biblioteca
estándar, para que funcione también en el servidor del panel.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import statistics
import sys
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

_REPO = Path(__file__).resolve().parents[1]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

TIPOS = ["enviar", "guardar", "seguir", "comentar", "palabra", "enlace", "ninguno"]
FORMAS = ["voz", "rotulo", "pegatina", "post"]
PEGATINA_TIPO = {"avion": "enviar", "grupo": "enviar", "pin": "guardar", "marcador": "guardar", "calendario": "guardar",
                 "bocadillo": "comentar"}
SIN_COMERCIAL: set = set()   # marcas que no pueden llevar palabra ni enlace (ctas.yaml, permitidos)
SALTAR: dict = {}   # las clasifica la sesión del formato local (10-nov-2026)
EDAD_MIN_H = 48

# --- reglas (orden = prioridad dentro de un mismo texto cuando se solapan) ---
_I = re.I
PATRONES: list[tuple[str, re.Pattern[str]]] = [
    ("palabra", re.compile(r"\bcomenta\b[^.?!\n]{0,60}?(?:te (?:lo |la |los |las )?(?:mando|envío|paso)|por (?:privado|mensaje|md|dm)\b)", _I)),
    ("enlace", re.compile(r"\b(?:enlaces?|links?)\b[^.\n]{0,40}?\b(?:perfil|bio)\b|\ben (?:el de )?mi perfil\b|\blink in bio\b"
                          r"", _I)),
    ("seguir", re.compile(r"\bs[ií]gue(?:me|nos)\b|\bsuscr[ií]bete\b|\b[Ss]igue a (?=@|[A-ZÁÉÍÓÚ])")),
    ("enviar", re.compile(r"\b(?:m[aá]nd|p[aá]s|env[ií])a(?:se|te|nos)?l[oa]s?\b|\bcomp[aá]rtel[oa]s?\b|\breenv[ií]a(?:l[oa])?\b", _I)),
    ("guardar", re.compile(r"\bgu[aá]rda(?:te|se)?l[oa]s?\b|\bgu[aá]rdat[eo]\b", _I)),
    ("comentar", re.compile(r"\bcomenta\b|\bte leo\b|\bcu[eé]ntame(?:lo)?\b|\bdime\b", _I)),
]
_PREGUNTA = re.compile(r"¿[^¿?]{3,200}\?")
_TU = re.compile(r"\b(?:t[uú]|te|ti|tus|contigo|os|vosotros)\b|\w+r[ií]as\b|\s+o\s+"   # a quien mira, o una elección
                 r"|^¿\s*(?:y\s+)?(?:cu[aá]l|cu[aá]nt|qu[eé]|d[oó]nde|con qui[eé]n|c[oó]mo)", _I)
_ETIQUETA = re.compile(r"\[[a-z ]+\]\s*")


def _limpio(t: Any) -> str:
    return _ETIQUETA.sub("", str(t or "")).replace("...", "…").replace("*", "").strip()   # *…*: realce del rótulo


def _frase(t: str, ini: int, fin: int) -> str:
    """La frase entera que contiene t[ini:fin] (10-nov-2026: antes se cortaba a 140 caracteres)."""
    a = max(t.rfind(c, 0, ini) for c in ".!?\n") + 1
    b = [t.find(c, fin) for c in ".!?\n" if t.find(c, fin) >= 0]
    return t[a:(min(b) + 1) if b else len(t)].strip(" \n·-")


def _sin_cerrar(v: Any) -> bool:
    """La voz acaba sin punto (o en «…», «:»): empalma con el arranque del vídeo (bucle)."""
    t = _limpio(v)
    return bool(t) and not t.endswith((".", "!", "?", "»", '"'))


def _arranque(v: Any) -> str:
    """La primera frase de la voz del gancho (con la que se cierra el bucle)."""
    t = _limpio(v)
    b = [t.find(c) for c in ".!?" if t.find(c) >= 0]
    return t[:(min(b) + 1) if b else len(t)].strip()


def tipos_en(texto: Any, *, preguntas: bool = False, dudas: list[str] | None = None,
             fuerza: bool = False) -> list[tuple]:
    """[(posición, tipo, frase)] de las llamadas que hay en un texto, por orden de aparición. Con `preguntas`, una
    pregunta a quien mira cuenta como «comentar» si cierra el texto o empalma con el bucle (…, :); si sigue una
    respuesta, es retórica y no cuenta (va a `dudas`). Con `fuerza`, cada tupla lleva un 4.º campo: True si es una
    llamada explícita (mándaselo, guárdalo, síguenos, comenta…), False si es solo una pregunta."""
    t = _limpio(texto)
    if not t:
        return []
    hallado: list[tuple[int, int, str]] = []
    for tipo, pat in PATRONES:
        for m in pat.finditer(t):
            if any(a <= m.start() < b for a, b, _ in hallado):   # dentro de otra (p. ej. «comenta» en una palabra)
                continue
            if tipo == "comentar" and m.group(0).lower() == "dime" and "?" not in t[m.end():] \
                    and not re.match(r"\s+(?:cu[aá]nt|qu[eé]|cu[aá]l|d[oó]nde|c[oó]mo)", t[m.end():], _I):
                if dudas is not None:
                    dudas.append(f"«dime» sin pregunta detrás: {_frase(t, m.start(), m.end())}")
            hallado.append((m.start(), m.end(), tipo))
    if preguntas:
        for m in _PREGUNTA.finditer(t):
            if any(a <= m.start() < b or m.start() <= a < m.end() for a, b, _ in hallado):
                continue
            tras = t[m.end():].strip()
            cuenta = (not tras or tras.endswith(("…", "...", ":")) or not tras.endswith((".", "!", "?"))
                      or any(m.end() <= a for a, _, _ in hallado))
            if not cuenta:
                if dudas is not None:
                    dudas.append(f"pregunta con respuesta detrás (¿retórica?): {m.group(0)}")
                continue
            if not _TU.search(m.group(0)) and not any(x[2] == "palabra" for x in hallado) and dudas is not None:
                dudas.append(f"pregunta sin «tú» (¿a quien mira?): {m.group(0)}")
            hallado.append((m.start(), m.end(), "comentar?"))   # «?»: pregunta, no llamada explícita
    hallado.sort()
    if any(x[2] == "palabra" for x in hallado):   # «¿Desde dónde sales? Comenta tu ciudad y te mando…» = palabra
        hallado = [x for x in hallado if x[2] not in ("comentar", "comentar?")]
    # la frase entera; la de una pregunta acaba en su «?» (lo que sigue es otra frase)
    out = [(a, tipo.rstrip("?"), _frase(t, a, b - 1 if tipo.endswith("?") else b), not tipo.endswith("?"))
           for a, b, tipo in hallado]
    return out if fuerza else [x[:3] for x in out]


def _post(d: dict[str, Any]) -> list[tuple[str, str]]:
    """Llamadas del texto de publicación: caption_texto (sin la 1.ª línea, que es el gancho) + pregunta y envio."""
    out: list[tuple[str, str]] = []
    lineas = [x.strip() for x in str(d.get("caption_texto") or "").split("\n")]
    for ln in lineas[1:]:
        if not ln:
            continue
        ts = tipos_en(ln)
        if not ts and _PREGUNTA.search(ln) and ("👇" in ln or "💬" in ln or ln.startswith("¿")):
            ts = [(0, "comentar", ln)]
        out += [(tipo, fr) for _, tipo, fr in ts]
    if d.get("envio"):
        out.append(("enviar", _limpio(d["envio"])))
    if d.get("pregunta"):
        out.append(("comentar", _limpio(d["pregunta"])))
    return out


def _escenas(d: dict[str, Any]) -> list[dict[str, Any]]:
    for k in ("escenas", "capitulos"):
        v = d.get(k)
        if isinstance(v, list) and v and isinstance(v[-1], dict):
            if k == "capitulos" and isinstance(v[-1].get("escenas"), list):   # largo: capítulos con sus escenas
                return [e for c in v if isinstance(c, dict) for e in (c.get("escenas") or []) if isinstance(e, dict)]
            return v
    return []


def _textos_svg(carpeta: Path | None, esc: list[dict[str, Any]]) -> list[str]:
    """Lo que pone en pantalla cada ilustración de las escenas (el rótulo «Sigue a @…» o «COMENTA TOUR» va dibujado
    en el SVG de su escena, no en el YAML)."""
    if not carpeta:
        return []
    out = []   # uno por escena, en orden ("" si no tiene dibujo)
    for e in esc:
        f = e.get("svg_archivo")
        if not isinstance(f, str) or not (carpeta / f).is_file():
            out.append("")
            continue
        try:
            svg = (carpeta / f).read_text(encoding="utf-8", errors="replace")
        except OSError:
            out.append("")
            continue
        txt = " ".join(x.strip() for x in re.findall(r">([^<>]+)<", re.sub(r"<(style|script)[^>]*>.*?</\1>", "", svg, flags=re.S))
                       if x.strip())
        out.append(re.sub(r"\s+", " ", txt))
    return out


def clasificar_pieza(marca: str, d: dict[str, Any], carpeta: Path | None = None) -> tuple[dict[str, Any], list[str]]:
    """(cta, dudas) de una pieza (el YAML entero; `carpeta`, la de la pieza, para leer los rótulos de sus SVG)."""
    dudas: list[str] = []
    video = d.get("video") if isinstance(d.get("video"), dict) else {}
    cierre_v, cierre = video.get("cierre"), d.get("cierre")
    cand: list[tuple[str, str, str]] = []   # (tipo, forma, texto) en orden de prioridad
    declarado = d.get("cta") if isinstance(d.get("cta"), dict) and d["cta"].get("tipo") else None
    if declarado:
        tipo = str(declarado["tipo"]).strip().lower()
        if tipo not in TIPOS:
            dudas.append(f"cta declarado con tipo fuera de la lista: {tipo}")
        else:
            tx = declarado.get("texto")
            tx = " ".join(str(x) for x in tx) if isinstance(tx, list) else tx
            if declarado.get("forma") == "etiqueta" and tx:   # etiqueta al final, sin voz
                cand.append((tipo, "etiqueta", _limpio(tx)))
            else:
                cand.append((tipo, "voz" if declarado.get("voz") else "rotulo", _limpio(declarado.get("voz") or tx)))
    # 1) voz del final: última escena y cierres
    voces = []
    esc = _escenas(d)
    if esc:
        voces.append(esc[-1].get("voz"))
    for c in (cierre_v, cierre):
        if isinstance(c, str):
            voces.append(c)
        elif isinstance(c, dict):
            voces.append(c.get("voz"))
    debiles: list[tuple[str, str, str]] = []   # preguntas: pierden ante una llamada explícita del final (10-nov-2026)
    for i, v in enumerate(voces):
        for _, tipo, fr, fuerte in tipos_en(v, preguntas=True, dudas=dudas, fuerza=True):
            if i == 0 and esc and _sin_cerrar(v) and _limpio(v).endswith(fr):   # el bucle: «Guárdalo, que estos son
                base, gancho = fr.rstrip(" …."), _arranque(esc[0].get("voz"))  # los… ¡Museos gratis en Madrid!»
                fr = f"{base}{' ' if base.endswith(':') else '… '}{gancho}".strip()
                if "?" in gancho:   # «Así que dime: … ¿Te deben dinero?»: la pregunta está en el gancho
                    dudas[:] = [x for x in dudas if not x.startswith("«dime»")]
            (cand if fuerte else debiles).append((tipo, "voz", fr))
    # 2) rótulos: el `cta:` de texto (explica antiguo, lista, puentes), video.cta / cta_final, textos del cierre
    rotulos = []
    if isinstance(d.get("cta"), str):
        rotulos.append(d["cta"])
    for k in ("cta", "cta_final"):
        if isinstance(video.get(k), str):
            rotulos.append(video[k])
    for c in (cierre_v, cierre):
        if isinstance(c, dict):
            rotulos.append(c.get("texto"))
            if isinstance(c.get("lineas"), list):
                rotulos.append(" ".join(str(x) for x in c["lineas"]))
    for r in rotulos:
        for _, tipo, fr, fuerte in tipos_en(r, preguntas=True, fuerza=True):
            (cand if fuerte else debiles).append((tipo, "rotulo", fr))
    # en los dibujos, las preguntas son títulos: solo llamadas explícitas, y solo las de la última escena. El rótulo
    # pequeño «Sigue a @cuenta» dibujado a mitad de vídeo (~2 s, sin voz) es una firma, no la llamada: va a `otros`
    medio = []
    svgs = _textos_svg(carpeta, esc)
    for k, r in enumerate(svgs):
        hay = tipos_en(r)
        if k == len(svgs) - 1:
            cand += [(tipo, "rotulo", fr) for _, tipo, fr in hay]
        else:
            medio += [tipo for _, tipo, _ in hay]
    cand += debiles
    # 3) pegatina
    peg = str(d.get("pegatina") or "").strip().lower()
    if peg and peg not in ("ninguna", "no", "none"):
        if peg in PEGATINA_TIPO:
            cand.append((PEGATINA_TIPO[peg], "pegatina", f"pegatina {peg}"))
        else:
            dudas.append(f"pegatina desconocida: {peg}")
    # 4) a mitad de vídeo, dicho por la mascota (sin preguntas: ahí suelen ser retóricas)
    for e in esc[:-1]:
        medio += [tipo for _, tipo, _ in tipos_en(e.get("voz"))]
    post = _post(d)
    if marca in SIN_COMERCIAL:   # un enlace de venta en el pie no es la llamada del post (se avisa aparte)
        post = [x for x in post if x[0] != "enlace"]
    if cand:
        tipo, forma, texto = cand[0]
    else:
        tipo, forma, texto = "ninguno", None, None
    otros = list(dict.fromkeys(t for t, _, _ in cand[1:] + [(m, "", "") for m in medio] if t != tipo))
    cta = {"tipo": tipo, "forma": forma, "texto": texto, "origen": "declarado" if declarado else "deducido",
           "otros": otros, "post": post[0][0] if post else None}
    if marca in SIN_COMERCIAL:
        malos = {t for t in [tipo, *otros] if t in ("palabra", "enlace")}
        if malos:
            dudas.append(f"{marca} sin nada comercial, y el vídeo lleva {', '.join(sorted(malos))}")
    return cta, dudas


def _pieza_yaml(ruta: Path) -> dict[str, Any]:
    from engine.core import fichas
    return fichas.cargar_yaml(ruta) or {}


def _saltar(marca: str, pid: str) -> bool:
    return pid.startswith(SALTAR.get(marca, ()))


def _piezas(marca: str | None) -> list[tuple[str, dict[str, Any]]]:
    from engine.core import fichas
    return [(m, p) for m, ps in fichas.todas(marca).items() for p in ps]


def clasificar(marca: str | None = None, hacer: bool = False, saltar: list[str] | None = None) -> dict[str, Any]:
    """`saltar`: «marca/prefijo» de piezas que no se escriben (p. ej. las que otra sesión está haciendo)."""
    from engine.core import fichas
    cuenta: dict[str, dict[str, int]] = {}
    revisar: list[tuple[str, str, str]] = []
    avisos_post: dict[str, int] = {}
    n_escritas = 0
    for m, p in _piezas(marca):
        if _saltar(m, p["id"]):
            continue
        d = _pieza_yaml(p["ruta"])
        previo = (p["ficha"] or {}).get("cta")
        if isinstance(previo, dict) and previo.get("origen") == "manual":
            cta, dudas = previo, []
        else:
            cta, dudas = clasificar_pieza(m, d, p["ruta"].parent)
        if m in SIN_COMERCIAL and any(t == "enlace" for t, _ in _post(d)):
            avisos_post[m] = avisos_post.get(m, 0) + 1
        cuenta.setdefault(m, {}).setdefault(cta["tipo"], 0)
        cuenta[m][cta["tipo"]] += 1
        for x in dudas:
            revisar.append((m, p["id"], x))
        if hacer and previo != cta and not any(f"{m}/{p['id']}".startswith(x) for x in saltar or []):
            fichas.poner_campos(m, p["id"], cta=cta)
            n_escritas += 1
    print(f"{'marca':18}" + "".join(f"{t:>9}" for t in TIPOS) + "    total")
    for m, c in sorted(cuenta.items()):
        print(f"{m:18}" + "".join(f"{c.get(t, 0):>9}" for t in TIPOS) + f"{sum(c.values()):>9}")
    tot = {t: sum(c.get(t, 0) for c in cuenta.values()) for t in TIPOS}
    print(f"{'TOTAL':18}" + "".join(f"{tot[t]:>9}" for t in TIPOS) + f"{sum(tot.values()):>9}")
    if revisar:
        print(f"\nPara revisar ({len(revisar)} avisos en {len({(a, b) for a, b, _ in revisar})} piezas; si la regla se "
              "equivoca, corrige ficha.cta a mano con origen: manual):")
        for m, pid, x in revisar:
            print(f"  {m}/{pid}: {x}")
    for m, n in avisos_post.items():
        print(f"\nAviso: {n} piezas de {m} llevan un enlace comercial en el texto de publicación "
              "(un enlace de venta en el pie).")
    if hacer:
        print(f"\n{n_escritas} fichas escritas (ficha.cta).")
    return {"cuenta": cuenta, "revisar": revisar}


def ver(marca: str) -> None:
    from engine.core import fichas
    for m, p in _piezas(marca):
        c = (p["ficha"] or {}).get("cta")
        if not c:
            d = _pieza_yaml(p["ruta"])
            c, _ = clasificar_pieza(m, d, p["ruta"].parent) if not _saltar(m, p["id"]) else ({"tipo": "?"}, [])
            c = {**c, "origen": (c.get("origen") or "") + " (sin escribir)"}
        otros = ("+" + ",".join(c["otros"])) if c.get("otros") else ""
        print(f"{p['id'][:40]:40} {c.get('tipo', '?'):9} {str(c.get('forma') or '-'):9} {otros:16} "
              f"post:{str(c.get('post') or '-'):9} {str(c.get('texto') or '')[:70]}")
    _ = fichas


def _fecha_pieza(f: dict[str, Any]) -> str:
    fechas = [str(c.get("fecha") or c.get("cuando") or "")[:10] for c in (f.get("canales") or {}).values()
              if isinstance(c, dict) and (c.get("fecha") or c.get("cuando"))]
    return min(fechas) if fechas else str(f.get("fecha_prevista") or "9999")


def toca(marca: str, n: int = 8, excluir: str | None = None) -> str:
    """Lo mismo que `siguiente`, sin imprimir (para `pieza.py nueva` y el esqueleto de `local`)."""
    import contextlib
    import io
    with contextlib.redirect_stdout(io.StringIO()):
        return siguiente(marca, n, excluir=excluir)


def frases(marca: str, tipo: str) -> list[str]:
    """Las frases modelo de ctas.yaml para ese tipo y marca."""
    try:
        import yaml
        cfg = yaml.safe_load((_REPO / "engine/production/formats/ctas.yaml").read_text(encoding="utf-8"))
        return list(((cfg["tipos"].get(tipo) or {}).get("frases") or {}).get(marca) or [])
    except Exception:  # noqa: BLE001
        return []


def bloque_yaml(marca: str, pid: str, formato: str) -> str:
    """El bloque `cta:` con el que nace una pieza nueva (scripts/pieza.py nueva): el tipo que toca y su frase modelo."""
    tipo = toca(marca, excluir=pid)
    fr = (frases(marca, tipo) or ["…"])[0].replace('"', "'")
    donde = {"infografia": "la voz del cierre (si no hay video.cierre)",
             "carrusel": "no se dice: el `texto` va en la última diapositiva"}.get(
        formato, "la frase de la última escena que la dice (va en su `voz`)")
    return ("cta:                          # la llamada: tipo fijado al crear con `cta.py siguiente`; se mide\n"
            f"  tipo: {tipo}\n  voz: \"{fr}\"   # {donde}\n"
            f"  texto: \"{fr if formato == 'carrusel' else ''}\"   # rótulo final (opcional en explica)\n"
            + ("" if True or marca in SIN_PALABRA or formato == "carrusel" else
               "# ¿La pieza lleva algún enlace con afiliado (`enlaces:` con `programa:` Fever, Civitatis, Skyscanner…)? Entonces la\n"
               "# llamada es SIEMPRE `tipo: palabra` («Comenta X y te mando el enlace») con `chollo_md: {palabra: X, que: \"…\"}`,\n"
               "# diga lo que diga la rotación (docs/CTA.md, «Con afiliado»); revisar_pieza.py lo exige.\n"))


# --- con afiliado, siempre «Comenta X» (el autor, 22-nov-2026) ---
SIN_PALABRA = SIN_COMERCIAL | {"un canal de IA"}   # un canal de IA: «Comenta X» solo con recurso propio (docs/RECURSO_PROPIO.md)


def afiliados(d: dict[str, Any]) -> list[str]:
    """Los programas de afiliado de los enlaces del pieza.yaml `d` (un enlace sin programa, o con «otro», no lo es)."""
    en = d.get("enlaces") or {}
    lista = en.get("lista") if isinstance(en, dict) else en
    return sorted({str(e["programa"]) for e in lista or [] if isinstance(e, dict) and e.get("programa") and e["programa"] != "otro"})


def avisos_afiliado(marca: str, d: dict[str, Any]) -> list[str]:
    """Lo que le falta a una pieza con enlace de afiliado para que el enlace llegue por mensaje privado. el autor,
    22-nov-2026: «todo lo que sea de apps que tengamos afiliación hay que meterle siempre comentarios y le pasamos enlace
    de la nueva forma» (m63, EVA por Fever, salió con «Sigue a la mascota» porque tocaba `seguir` en la rotación). Estos
    avisos SÍ frenan: la pieza no se programa sola hasta que los cumple. No aplica en una marca de finanzas ni una marca de derecho (nada comercial),
    ni en un canal de IA (su «Comenta X» va con recurso propio), ni a lo que ya está publicado."""
    progs = afiliados(d)
    canales = ((d.get("ficha") or {}).get("canales") or {}).values()
    if not progs or marca in SIN_PALABRA or d.get("formato") == "carrusel" or any((c or {}).get("estado") == "publicado" for c in canales):
        return []
    c, cm = d.get("cta") if isinstance(d.get("cta"), dict) else {}, d.get("chollo_md") or {}
    palabras = [str(x) for x in [cm.get("palabra"), *(cm.get("palabras") or [])] if x]
    lleva = f"lleva enlace de {', '.join(progs)}"
    out = []
    if str(c.get("tipo") or "").strip().lower() != "palabra":
        out.append(f"{lleva} y la llamada es «{c.get('tipo') or 'ninguna'}»: tiene que ser `cta.tipo: palabra` («Comenta X y te mando "
                   "el enlace», dicho en la voz del cierre y en su rótulo), no la de la rotación (docs/CTA.md, «Con afiliado»)")
    if not palabras:
        out.append(f"{lleva} y falta `chollo_md: {{palabra: X, que: \"…\"}}`: sin él nadie recibe el enlace por privado")
    else:
        dicho = _llano(f"{c.get('voz') or ''} {c.get('texto') or ''}")
        if cm.get("palabra") and str(c.get("tipo") or "").lower() == "palabra" and _llano(str(cm["palabra"])) not in dicho:
            out.append(f"la palabra de `chollo_md` («{cm['palabra']}») no sale en `cta.voz` ni en `cta.texto`")
        if not cm.get("que") and not (isinstance(d.get("enlaces"), dict) and (d["enlaces"].get("chollo") or {})):
            out.append("falta `chollo_md.que` (acaba la frase del mensaje: «Aquí tienes <que>»); sin él el mensaje habla de un chollo de vuelos")
        if cm.get("solo_palabra"):
            out.append("quita `chollo_md.solo_palabra`: el vídeo pide comentar, así que el enlace va a todo el que comenta")
    return out


def _llano(t: str) -> str:
    import unicodedata
    return "".join(ch for ch in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(ch) != "Mn")


def avisos_pieza(marca: str, d: dict[str, Any]) -> list[str]:
    """Avisos (no bloquean) de la llamada declarada en el pieza.yaml `d`: toda pieza nueva declara UNA de la lista con
    `cta: {tipo, voz, texto}` ; las marcas de SIN_COMERCIAL, nada comercial."""
    c = d.get("cta")
    if not (isinstance(c, dict) and c.get("tipo")):
        return [f"sin llamada declarada: pon `cta: {{tipo, voz, texto}}` con el tipo que diga "
                f"`scripts\\python-gpu.cmd scripts\\cta.py siguiente {marca}`"]
    tipo = str(c["tipo"]).strip().lower()
    if tipo not in TIPOS:
        return [f"cta.tipo «{tipo}» no está en la lista ({', '.join(TIPOS)})"]
    if marca in SIN_COMERCIAL and tipo in ("palabra", "enlace"):
        return [f"cta.tipo «{tipo}» en {marca}: sin nada comercial (solo enviar, guardar, seguir o comentar)"]
    if tipo == "ninguno":
        return ["cta.tipo «ninguno»: desde el 10-nov-2026 cada vídeo nuevo lleva una llamada de la lista"]
    if tipo not in _permitidos(marca):
        return [f"cta.tipo «{tipo}» no permitido en {marca} (formats/ctas.yaml)"]
    return []


def siguiente(marca: str, n: int = 8, excluir: str | None = None) -> str:
    """El tipo menos usado como principal en las `n` últimas piezas de la marca (por fecha de publicación o prevista),
    dentro de lo permitido; en empate, el que hace más que no sale. `excluir`: el id de la pieza que se está creando."""
    permitidos = _permitidos(marca, rotacion=True)
    filas = []
    for m, p in _piezas(marca):
        f = p["ficha"] or {}
        if f.get("estado") in ("descartada", "idea") or p["id"] == excluir:
            continue
        c = f.get("cta") or clasificar_pieza(m, _pieza_yaml(p["ruta"]), p["ruta"].parent)[0]
        filas.append((_fecha_pieza(f), p["id"], c.get("tipo")))
    filas.sort()
    ultimas = filas[-n:]
    usos = {t: sum(1 for _, _, x in ultimas if x == t) for t in permitidos}
    hace = {t: next((i for i, (_, _, x) in enumerate(reversed(filas)) if x == t), 10 ** 6) for t in permitidos}
    elegido = min(permitidos, key=lambda t: (usos[t], -hace[t], permitidos.index(t)))
    print(f"Últimas {len(ultimas)} piezas de {marca}: " + ", ".join(f"{pid.split('_')[0]}={t}" for _, pid, t in ultimas))
    print("Usos: " + ", ".join(f"{t} {usos[t]}" for t in permitidos))
    print(f"Toca: {elegido}")
    try:
        import yaml
        frases = (yaml.safe_load((_REPO / "engine/production/formats/ctas.yaml").read_text(encoding="utf-8"))["tipos"]
                  [elegido].get("frases") or {}).get(marca) or []
        for fr in frases:
            print(f"  · {fr}")
    except Exception:  # noqa: BLE001
        pass
    if marca not in SIN_PALABRA:
        print("OJO: si la pieza lleva enlace con afiliado (Fever, Civitatis, Skyscanner…), NO vale la rotación: la llamada es "
              "`palabra` («Comenta X y te mando el enlace») con `chollo_md` (docs/CTA.md, «Con afiliado»).")
    return elegido


def _permitidos(marca: str, rotacion: bool = False) -> list[str]:
    """Tipos que puede usar la marca (ctas.yaml, permitidos); con `rotacion`, solo los que se reparten (sin palabra ni
    enlace, que van cuando hay algo que mandar)."""
    try:
        import yaml
        cfg = yaml.safe_load((_REPO / "engine/production/formats/ctas.yaml").read_text(encoding="utf-8"))
        tipos = list((cfg.get("permitidos") or {}).get(marca) or cfg["orden"][:-1])
        if rotacion:
            tipos = [t for t in cfg.get("rotacion") or tipos if t in tipos]
        return tipos
    except Exception:  # noqa: BLE001
        return ["enviar", "guardar", "seguir", "comentar"] if rotacion or marca in SIN_COMERCIAL else TIPOS[:-1]


# ---------------------------------------------------------------- medición (solo biblioteca estándar)

def _ts(t: str | None) -> dt.datetime | None:
    if not t:
        return None
    try:
        d = dt.datetime.fromisoformat(str(t).replace("Z", "+00:00").replace("+0000", "+00:00"))
    except ValueError:
        return None
    return d if d.tzinfo else d.replace(tzinfo=dt.timezone.utc)


def _med(xs: list[float]) -> float | None:
    xs = [x for x in xs if x is not None]
    return round(statistics.median(xs), 3) if xs else None


def _filas(piezas: dict[str, list[dict[str, Any]]], hist: Path, red: str) -> list[dict[str, Any]]:
    """Una fila por pieza con CTA y datos de `red` de 48 h o más (la última foto)."""
    ahora = dt.datetime.now(dt.timezone.utc)
    out = []
    for marca, ps in piezas.items():
        r = Path(hist) / f"{marca}.json"
        if not r.exists():
            continue
        h = json.loads(r.read_text(encoding="utf-8"))
        for p in ps:
            cta = ((p.get("ficha") or {}).get("cta"))
            c = (h.get(p["id"]) or {}).get("canales", {}).get(red)
            if not isinstance(cta, dict) or not c or not c.get("fotos"):
                continue
            pub = _ts(c.get("publicado") or c.get("fecha"))
            if not pub or ahora - pub < dt.timedelta(hours=EDAD_MIN_H):
                continue
            f = c["fotos"][-1]
            carrusel = (p.get("formato") or cta.get("formato")) == "carrusel"
            if f.get("vistas") is None and not (carrusel and f.get("alcance") is not None):
                continue
            out.append({"marca": marca, "id": p["id"], "titulo": (p.get("ficha") or {}).get("titulo") or p["id"],
                        "tipo": cta.get("tipo") or "ninguno", "forma": cta.get("forma") or "ninguna",
                        "carrusel": carrusel, **f})
    return out


def _agregar(filas: list[dict[str, Any]], clave: str, red: str) -> dict[str, dict[str, Any]]:
    grupos: dict[str, list[dict[str, Any]]] = {}
    for f in filas:
        grupos.setdefault(f[clave], []).append(f)
    base = "alcance" if red == "instagram" else "vistas"   # YouTube no da alcance: por cada 100 vistas

    def por100(g: list[dict[str, Any]], k: str) -> float | None:
        return _med([100 * x[k] / x[base] for x in g if x.get(k) is not None and x.get(base)])

    out = {}
    for k, g in sorted(grupos.items(), key=lambda kv: (TIPOS.index(kv[0]) if kv[0] in TIPOS else 99, kv[0])):
        top = sorted(g, key=lambda x: -(x.get("vistas") or 0))[:3]
        vistas = [x["vistas"] for x in g if x.get("vistas") is not None]
        # la mediana sola esconde los virales (el autor, 10-nov-2026: «sin CTA» tiene 3.535 de mediana y el vídeo de los
        # puentes, 2,24 M): al lado van la media y cuántos pasan de 10.000
        out[k] = {"n": len(g), "vistas": _med([x.get("vistas") for x in g]), "alcance": _med([x.get("alcance") for x in g]),
                  "vistas_media": round(sum(vistas) / len(vistas)) if vistas else None,
                  "sobre_10k": sum(v >= 10000 for v in vistas),
                  "compartidos_100": por100(g, "compartidos"), "guardados_100": por100(g, "guardados"),
                  "comentarios_100": por100(g, "comentarios"), "me_gusta_100": por100(g, "me_gusta"),
                  "visto_pct": _med([x.get("visto_pct") for x in g]), "salto_pct": _med([x.get("salto_pct") for x in g]),
                  "top": [{"marca": x["marca"], "id": x["id"], "titulo": x["titulo"], "vistas": x.get("vistas")} for x in top]}
        if red != "instagram":   # seguidores ganados por vídeo: YouTube (subscribersGained) y Facebook; IG no lo da
            out[k]["subs_1000"] = _med([1000 * x["subs"] / x["vistas"] for x in g if x.get("subs") is not None and x.get("vistas")])
    return out


def resumen(piezas: dict[str, list[dict[str, Any]]], hist: Path, redes: tuple[str, ...] = ("instagram", "youtube")
            ) -> dict[str, Any]:
    """{red: {"todas": {por_tipo, por_forma, n}, "marcas": {marca: {por_tipo, por_forma, n}}}} con medianas."""
    out: dict[str, Any] = {}
    for red in redes:
        todas = _filas(piezas, hist, red)
        # los carruseles (imágenes) no se comparan con los reels: van aparte, en `carruseles` (10-nov-2026). Instagram
        # les da vistas, alcance, me gusta, comentarios, guardados y compartidos (IG_OTRO), sin % visto ni salto
        filas = [f for f in todas if not f["carrusel"]]
        carr = [f for f in todas if f["carrusel"]]
        if not todas:
            continue
        bloque = {"todas": {"n": len(filas), "por_tipo": _agregar(filas, "tipo", red), "por_forma": _agregar(filas, "forma", red)},
                  "marcas": {}}
        for m in sorted({f["marca"] for f in filas}):
            fm = [f for f in filas if f["marca"] == m]
            bloque["marcas"][m] = {"n": len(fm), "por_tipo": _agregar(fm, "tipo", red), "por_forma": _agregar(fm, "forma", red)}
        if carr:
            bloque["carruseles"] = {"n": len(carr), "por_tipo": _agregar(carr, "tipo", red),
                                    "por_forma": _agregar(carr, "forma", red)}
            bloque["carruseles_marcas"] = {m: {"n": len(fm), "por_tipo": _agregar(fm, "tipo", red),
                                               "por_forma": _agregar(fm, "forma", red)}
                                           for m in sorted({f["marca"] for f in carr})
                                           for fm in [[f for f in carr if f["marca"] == m]]}
        out[red] = bloque
    return out


def docs_cta(piezas: dict[str, list[dict[str, Any]]], hist: Path | None) -> dict[str, dict[str, Any]]:
    """Doc `_cta` del panel (colección stats). {} si ninguna pieza tiene ficha.cta todavía (p. ej. en el servidor del
    panel antes de que sus piezas traigan el campo): así no se publica una tabla con todo en «ninguno»."""
    if not hist or not any(isinstance((p.get("ficha") or {}).get("cta"), dict) for ps in piezas.values() for p in ps):
        return {}
    r = resumen(piezas, hist)
    n = {red: b["todas"]["n"] for red, b in r.items()}
    clasificadas = sum(1 for ps in piezas.values() for p in ps if isinstance((p.get("ficha") or {}).get("cta"), dict))
    return {"_cta": {"redes": r, "edad_min_h": EDAD_MIN_H, "clasificadas": clasificadas,
                     "actualizado": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                     "nota": ("Medianas (no medias) de la última foto de cada vídeo con 48 h o más; tasas por cada 100 de "
                              "alcance en Instagram y por cada 100 vistas en YouTube. Piezas con datos: "
                              + ", ".join(f"{red} {k}" for red, k in n.items())
                              + ". Con pocas piezas por tipo y temas distintos es orientativo: lo fiable es repartir los "
                              "tipos con `cta.py siguiente`. Seguidores por vídeo solo en YouTube (subs_1000): la API de "
                              "Instagram no da `follows` para reels.")}}


def _imprimir(r: dict[str, Any], marca: str | None) -> None:
    for red, b in r.items():
        bloques = ([(marca, b["marcas"][marca])] if marca in b["marcas"] else []) if marca else \
            [("TODAS (reels)", b["todas"]), *b["marcas"].items()]
        if b.get("carruseles"):
            bloques += ([("CARRUSELES", b["carruseles"])] if not marca else
                        [(f"{marca} carruseles", x) for m, x in b["carruseles_marcas"].items() if m == marca])
        base = "alcance" if red == "instagram" else "vistas"
        for nombre, x in bloques:
            print(f"\n== {red} · {nombre} · {x['n']} piezas (≥{EDAD_MIN_H} h) · medianas; tasas por 100 de {base}")
            cab = f"{'':10}{'n':>4}{'vistas':>9}{'alcance':>9}{'comp':>7}{'guard':>7}{'coment':>7}{'megus':>7}{'visto%':>8}{'salto%':>8}"
            cab += f"{'subs/1k':>8}" if red != "instagram" else ""
            for titulo, clave in (("por tipo", "por_tipo"), ("por forma", "por_forma")):
                print(f"-- {titulo}\n{cab}")
                for k, v in x[clave].items():
                    def f(z: Any, w: int = 7, dec: int = 2) -> str:
                        return f"{'-' if z is None else f'{z:.{dec}f}':>{w}}"
                    lin = (f"{k:10}{v['n']:>4}{f(v['vistas'], 9, 0)}{f(v['alcance'], 9, 0)}{f(v['compartidos_100'])}"
                           f"{f(v['guardados_100'])}{f(v['comentarios_100'])}{f(v['me_gusta_100'])}{f(v['visto_pct'], 8, 1)}"
                           f"{f(v['salto_pct'], 8, 1)}")
                    lin += f(v.get("subs_1000"), 8) if red != "instagram" else ""
                    print(lin)
                    if clave == "por_tipo":
                        print("            top: " + " · ".join(f"{t['marca'][:3]}/{t['id'].split('_')[0]} {t['vistas']}" for t in v["top"]))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("clasificar")
    c.add_argument("--marca")
    c.add_argument("--hacer", action="store_true", help="escribe ficha.cta (sin esto, solo enseña)")
    c.add_argument("--saltar", action="append", help="marca/prefijo de piezas que no se escriben (se puede repetir)")
    v = sub.add_parser("ver")
    v.add_argument("marca")
    s = sub.add_parser("siguiente")
    s.add_argument("marca")
    s.add_argument("--n", type=int, default=8)
    r = sub.add_parser("resumen")
    r.add_argument("--marca")
    r.add_argument("--red", action="append", help="instagram (por defecto) y youtube")
    a = ap.parse_args()
    if a.cmd == "clasificar":
        clasificar(a.marca, a.hacer, a.saltar)
    elif a.cmd == "ver":
        ver(a.marca)
    elif a.cmd == "siguiente":
        siguiente(a.marca, a.n)
    else:
        from engine.core import fichas
        from engine.core.paths import brands_root
        res = resumen(fichas.todas(), brands_root() / "_shared" / "cache" / "estadisticas",
                      tuple(a.red or ("instagram", "youtube")))
        _imprimir(res, a.marca)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
