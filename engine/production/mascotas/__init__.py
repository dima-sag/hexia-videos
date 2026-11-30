"""Mascotas animadas para el motor de escenas (fotograma a fotograma): lo común a todos los muñecos.

`DEFS` (borde blanco de pegatina), sellos de veredicto (`sello_svg`) y la boca con la voz (`visemas_es`). El rig
de animación es rig.js; cada muñeco es un módulo <nombre>.py + <nombre>.js (contrato en capa.py). Mascota de
ejemplo: Pip (ejemplo.py + ejemplo.js); cómo crear la tuya, en MASCOTAS.md.
"""
from __future__ import annotations

import math
import re
import unicodedata
from html import escape
from pathlib import Path

AQUI = Path(__file__).parent
OUT = "#1d1b2e"

DEFS = ('<defs><filter id="c-pegatina" x="-15%" y="-15%" width="130%" height="130%">'
        '<feMorphology in="SourceAlpha" operator="dilate" radius="7" result="d"/><feFlood flood-color="#ffffff"/>'
        '<feComposite in2="d" operator="in" result="borde"/>'
        '<feMerge><feMergeNode in="borde"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>')


def _estrella(r: float) -> str:
    pts = [(r if i % 2 == 0 else r * 0.45, -math.pi / 2 + i * math.pi / 5) for i in range(10)]
    return "M" + " L".join(f"{rr * math.cos(a):.1f},{rr * math.sin(a):.1f}" for rr, a in pts) + " Z"


SELLOS = {"ILEGAL": "#e2574c", "LEGAL": "#2e9e6b", "DEPENDE": "#e0a020", "PENDIENTE": "#e0a020", "MITO": "#e2574c",
          "LEY": "#2e9e6b", "INCUMPLE": "#e2574c", "RENTABLE": "#2e9e6b", "RUINA": "#e2574c"}
SELLO_VERDE = "#2e9e6b"   # los sellos verdes suenan a acierto; el resto, a error


def sello_svg(clase: str, texto: str, sub: str = "", *, color: str | None = None, x: int = 540, y: int = 780,
              giro: float = -12) -> str:
    """Sello de veredicto («ILEGAL», «LEGAL», «DEPENDE»…) para estampar sobre la escena con `estampar()` (codi.js)."""
    col = color or SELLOS.get(texto.upper(), "#e2574c")
    # el ancho lo marca el texto grande o el pequeño (sub en mayúsculas a 30 px: ~23 px por letra), el que sea más largo
    ancho = max(380, 62 * len(texto) + 90, 23 * len(sub) + 100)
    return (f'<g class="{clase}" data-x="{x}" data-y="{y}" data-r="{giro}" opacity="0" transform="translate({x},{y}) rotate({giro})">'
            f'<rect x="{-ancho / 2}" y="-86" width="{ancho}" height="172" rx="24" fill="rgba(255,255,255,.9)" stroke="{col}" stroke-width="14"/>'
            f'<rect x="{-ancho / 2 + 18}" y="-68" width="{ancho - 36}" height="136" rx="15" fill="none" stroke="{col}" stroke-width="5"/>'
            f'<text x="0" y="{8 if sub else 30}" text-anchor="middle" font-family="Bricolage, sans-serif" font-weight="800" '
            f'font-size="96" letter-spacing="6" fill="{col}">{escape(texto.upper())}</text>'
            + (f'<text x="0" y="52" text-anchor="middle" font-family="Inter, sans-serif" font-weight="800" font-size="30" '
               f'letter-spacing="3" fill="{col}">{escape(sub.upper())}</text>' if sub else "") + "</g>")


_UNIDADES = ("cero uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince dieciséis diecisiete "
             "dieciocho diecinueve veinte veintiuno veintidós veintitrés veinticuatro veinticinco veintiséis veintisiete "
             "veintiocho veintinueve").split()
_DECENAS = {3: "treinta", 4: "cuarenta", 5: "cincuenta", 6: "sesenta", 7: "setenta", 8: "ochenta", 9: "noventa"}
_CENTENAS = {1: "cien", 2: "doscientos", 3: "trescientos", 4: "cuatrocientos", 5: "quinientos", 6: "seiscientos",
             7: "setecientos", 8: "ochocientos", 9: "novecientos"}


def _num_es(n: int) -> str:
    """Entero -> palabras en castellano (2027 -> «dos mil veintisiete»)."""
    if n < 30:
        return _UNIDADES[n]
    if n < 100:
        d, u = divmod(n, 10)
        return _DECENAS[d] + (f" y {_UNIDADES[u]}" if u else "")
    if n < 1000:
        c, r = divmod(n, 100)
        return ("ciento" if c == 1 and r else _CENTENAS[c]) + (f" {_num_es(r)}" if r else "")
    if n < 1_000_000:
        m, r = divmod(n, 1000)
        return ("mil" if m == 1 else f"{_num_es(m)} mil") + (f" {_num_es(r)}" if r else "")
    m, r = divmod(n, 1_000_000)
    return ("un millón" if m == 1 else f"{_num_es(m)} millones") + (f" {_num_es(r)}" if r else "")


def _hablado(txt: str) -> str:
    """Cifras y símbolos como se dicen («2027» -> «dos mil veintisiete», «85.000 €» -> «ochenta y cinco mil euros»,
    «1,5 %» -> «uno coma cinco por ciento»): la boca tiene que moverse también en los números (antes se quedaba cerrada)."""
    def num(m: re.Match) -> str:
        entero, _, dec = m.group(0).replace(".", "").partition(",")
        return _num_es(int(entero)) + (f" coma {_num_es(int(dec))}" if dec else "")
    txt = re.sub(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:,\d+)?", lambda m: f" {num(m)} ", txt)
    return txt.replace("%", " por ciento ").replace("€", " euros ").replace("$", " dólares ")


_PASO_VOZ = 0.02     # s por ventana de energía


def _voz_activa(clip: Path) -> list[bool]:
    """Cuándo suena la voz del clip, en ventanas de 20 ms: energía por encima del 12 % del percentil 95. Se rellenan
    los huecos de menos de 80 ms (consonantes sordas: si no, la boca castañetea) y se quitan los chasquidos sueltos."""
    import subprocess

    import numpy as np

    from engine.production.assembler import ffmpeg_bin
    raw = subprocess.run([ffmpeg_bin(), "-v", "error", "-i", str(clip), "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                         capture_output=True, check=True, timeout=60, stdin=subprocess.DEVNULL).stdout
    x = np.frombuffer(raw, dtype=np.int16).astype(np.float32)
    v = int(16000 * _PASO_VOZ)
    n = len(x) // v
    if not n:
        return []
    rms = np.sqrt((x[:n * v].reshape(n, v) ** 2).mean(axis=1))
    on = list(rms > 0.12 * max(np.percentile(rms, 95), 1.0))
    for valor, maximo in ((False, 4), (True, 2)):          # huecos < 80 ms fuera; luego chasquidos < 40 ms fuera
        i = 0
        while i < n:
            j = i
            while j < n and on[j] == valor:
                j += 1
            if j > i and j - i < maximo and i > 0 and j < n:
                on[i:j] = [not valor] * (j - i)
            i = max(j, i + 1)
    return on


def energia_voz(clips_t: list[tuple[Path, float]], dur_total: float, paso: float = _PASO_VOZ) -> dict:
    """Envolvente de energía RMS (0..1), voz activa y acentos cada `paso` s para toda la línea de tiempo.
    Lo usan las mascotas 2.5D para modular la apertura de boca, gesticulación y micro-asentimientos."""
    if not clips_t or dur_total <= 0:
        return {}
    import subprocess

    import numpy as np

    from engine.production.assembler import ffmpeg_bin
    sr = 16000
    n_muestras = int(math.ceil((dur_total + 0.25) * sr))
    v = max(1, int(sr * paso))
    n = n_muestras // v
    if n < 2:
        return {}
    buf = np.zeros(n * v, dtype=np.float32)
    hay = False
    for clip, ini in clips_t:
        if not clip or not Path(clip).exists():
            continue
        try:
            raw = subprocess.run(
                [ffmpeg_bin(), "-v", "error", "-i", str(clip), "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"],
                capture_output=True, check=True, timeout=60, stdin=subprocess.DEVNULL,
            ).stdout
        except Exception:
            continue
        x = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
        i0 = max(0, int(round(float(ini) * sr)))
        if i0 >= len(buf) or not len(x):
            continue
        i1 = min(len(buf), i0 + len(x))
        buf[i0:i1] += x[:i1 - i0]
        hay = True
    if not hay:
        return {}
    rms_raw = np.sqrt((buf.reshape(n, v) ** 2).mean(axis=1))
    activas_raw = rms_raw[rms_raw > 1e-4]
    p95 = float(max(np.percentile(activas_raw, 95) if len(activas_raw) else 0.0, 1e-4))
    norm = np.clip(rms_raw / p95, 0.0, 1.35)
    norm = np.tanh(norm * 1.15) / np.tanh(1.35 * 1.15)
    rms_suave = np.convolve(norm, np.array([0.2, 0.6, 0.2], dtype=np.float32), mode="same")
    on = list(rms_raw > 0.11 * p95)
    for valor, maximo in ((False, 4), (True, 2)):
        i = 0
        while i < n:
            j = i
            while j < n and on[j] == valor:
                j += 1
            if j > i and j - i < maximo and i > 0 and j < n:
                on[i:j] = [not valor] * (j - i)
            i = max(j, i + 1)
    diff = np.maximum(0.0, np.diff(rms_suave, prepend=rms_suave[0]))
    acento = np.zeros_like(rms_suave)
    val_a = 0.0
    for i in range(n):
        val_a = max(float(diff[i]) * 2.6, val_a * 0.82)
        acento[i] = min(1.0, val_a)
    return {
        "paso": paso,
        "rms": [round(float(val), 4) for val in rms_suave],
        "activa": [1 if a else 0 for a in on],
        "acento": [round(float(val), 4) for val in acento],
    }


def visemas_es(palabras: list[dict], offset: float = 0.0, clip: Path | None = None, *,
               adelanto_s: float = 0.040) -> list[list]:
    """Palabras con tiempos (Whisper: {text|display, start, end}) -> [[t, forma], ...] para la boca de la mascota.
    Fonética real de castellano (h muda, u muda en que/qui/gue/gui, ü sonora, dígrafos ch/ll/rr, vocales con 2,35x
    peso acústico frente a consonantes, anticipación visual de 40 ms y puente de co-articulación < 70 ms).
    Con `clip` (el audio de esa frase), la boca sigue además a la voz real: cerrada en los silencios y abierta mientras
    suena aunque Whisper dé la palabra por acabada (vocales que se alargan: «solo…»); las letras dan la forma."""
    letras = _visemas_letras(palabras, offset, adelanto_s=adelanto_s)
    if clip is None:
        return letras
    out, ult, k = [], "C", 0
    activa = _voz_activa(clip)
    for i, suena in enumerate(activa):
        t = offset + i * _PASO_VOZ
        t_vis = t + adelanto_s * 0.5
        while k + 1 < len(letras) and letras[k + 1][0] <= t_vis:
            k += 1
        f = letras[k][1] if letras and letras[0][0] <= t_vis else "X"
        if not suena:
            f = "X"
        elif f == "X":
            f = ult                                       # sigue sonando: se queda la última forma abierta
        elif f != "A":
            ult = f
        if not out or out[-1][1] != f:
            out.append([round(t, 3), f])
    out.append([round(offset + len(activa) * _PASO_VOZ, 3), "X"])
    return out


_MAPA_ACENTO_ES = str.maketrans("áéíóúÁÉÍÓÚ", "aeiouAEIOU")


def _limpiar_es(texto: str) -> str:
    """Minúsculas en español preservando `ñ` y `ü` (para distinguir `gue` mudo vs `güe` sonoro)."""
    t = texto.lower().translate(_MAPA_ACENTO_ES)
    out = []
    for ch in t:
        if ch in ("ñ", "ü"):
            out.append(ch)
        else:
            out.append("".join(c for c in unicodedata.normalize("NFD", ch) if unicodedata.category(c) != "Mn"))
    return re.sub(r"[^a-zñü]", "", "".join(out))


def _fonemas_visema_es(palabra: str) -> list[tuple[str, float]]:
    """Palabra española -> [(visema, peso_duracion), ...] con fonética real (sin h/u mudas, con dígrafos)."""
    w = _limpiar_es(palabra)
    if not w:
        return []
    res: list[tuple[str, float]] = []
    i, n = 0, len(w)
    while i < n:
        ch = w[i]
        nxt = w[i + 1] if i + 1 < n else ""
        nxt2 = w[i + 2] if i + 2 < n else ""
        if ch == "c" and nxt == "h":
            res.append(("B", 0.72)); i += 2; continue
        if ch == "h":                                     # h muda en castellano
            i += 1; continue
        if ch in ("q", "g") and nxt == "u" and nxt2 in ("e", "i"):   # u muda en que/qui/gue/gui (güe lleva ü)
            res.append(("B", 0.72)); i += 2; continue
        if (ch == "l" and nxt == "l") or (ch == "r" and nxt == "r"):
            res.append(("H", 0.85)); i += 2; continue
        if ch == "a":
            res.append(("D", 2.35))
        elif ch == "e":
            res.append(("C", 2.35))
        elif ch == "i":
            res.append(("B", 2.15))
        elif ch == "o":
            res.append(("E", 2.35))
        elif ch in ("u", "ü"):
            res.append(("F", 2.15))
        elif ch == "y":
            es_vocal = (i == n - 1) or (nxt not in "aeiouü")
            res.append(("B", 2.10 if es_vocal else 0.72))
        elif ch in ("m", "b", "p", "v"):
            res.append(("A", 0.85))
        elif ch == "f":
            res.append(("G", 1.00))
        elif ch in ("l", "n", "ñ", "r"):
            res.append(("H", 0.85))
        elif ch == "w":
            res.append(("F", 2.00))
        elif ch in ("s", "z", "j", "x"):
            res.append(("B", 1.00))
        else:
            res.append(("B", 0.72))
        i += 1
    compact: list[tuple[str, float]] = []
    for vis, peso in res:
        if compact and compact[-1][0] == vis:
            compact[-1] = (vis, compact[-1][1] + peso * 0.65)
        else:
            compact.append((vis, peso))
    return compact


def _visemas_letras(palabras: list[dict], offset: float, *, adelanto_s: float = 0.040,
                    hueco_coart: float = 0.070) -> list[list]:
    valid: list[tuple[float, float, list[tuple[str, float]]]] = []
    for w in palabras:
        txt = _hablado(w.get("text") or w.get("display") or "")
        fons: list[tuple[str, float]] = []
        for tok in re.split(r"\s+", txt.strip()):
            if tok:
                fons.extend(_fonemas_visema_es(tok))
        if fons:
            valid.append((float(w["start"]) + offset, float(w["end"]) + offset, fons))
    out: list[list] = []
    for idx, (ini, fin, fons) in enumerate(valid):
        peso_tot = sum(p for _, p in fons) or 1.0
        cur = max(offset, ini - adelanto_s)
        fin_adj = max(cur + 0.04, fin - adelanto_s * 0.45)
        escala = (fin_adj - cur) / peso_tot
        t = cur
        for vis, peso in fons:
            ts = round(t, 3)
            if not out or out[-1][1] != vis:
                if out and ts <= out[-1][0]:
                    ts = round(out[-1][0] + 0.015, 3)
                out.append([ts, vis])
            t += peso * escala
        prox_ini = valid[idx + 1][0] if idx + 1 < len(valid) else 1e9
        if prox_ini - fin > hueco_coart:
            t_cierre = round(max(fin_adj, out[-1][0] + 0.02), 3)
            if out[-1][1] != "X":
                out.append([t_cierre, "X"])
    return out


def navidad_defs(p: str) -> str:
    """Gradientes 2.5D compartidos para el pack estacional de Navidad/invierno (`navidad: 1`)."""
    return (
        f'<linearGradient id="{p}xred" x1="15%" y1="0%" x2="85%" y2="100%">'
        f'<stop offset="0%" stop-color="#ff4d5a"/><stop offset="50%" stop-color="#d61f33"/>'
        f'<stop offset="100%" stop-color="#870e1c"/></linearGradient>'
        f'<linearGradient id="{p}xfur" x1="0%" y1="0%" x2="0%" y2="100%">'
        f'<stop offset="0%" stop-color="#ffffff"/><stop offset="65%" stop-color="#f2ece2"/>'
        f'<stop offset="100%" stop-color="#d5cab8"/></linearGradient>'
        f'<linearGradient id="{p}xscarf" x1="0%" y1="0%" x2="100%" y2="0%">'
        f'<stop offset="0%" stop-color="#e82e3f"/><stop offset="50%" stop-color="#c4192a"/>'
        f'<stop offset="100%" stop-color="#8f101d"/></linearGradient>'
    )


def navidad_gorro(p: str, x: float, y: float, sc: float = 1.0, rot: float = 0.0) -> str:
    """Gorro navideño 2.5D acoplado a la cabeza (oculto por defecto; se activa con `navidad: 1`)."""
    return (
        f'<g class="ce-nav-gorro" opacity="0" transform="translate({x:g},{y:g}) rotate({rot:g}) scale({sc:g})">'
        f'<path d="M-86,6 C-62,-82 14,-118 82,-72 C108,-54 118,-26 112,-2 C92,-16 74,-34 54,-38 C16,-44 -20,-18 -46,8 Z" '
        f'fill="url(#{p}xred)" stroke="#240c10" stroke-width="3.6" stroke-linejoin="round"/>'
        f'<path d="M-66,-18 C-40,-76 14,-98 62,-72" fill="none" stroke="#ff9aa2" stroke-width="6" stroke-linecap="round" opacity="0.52"/>'
        f'<circle cx="114" cy="4" r="21" fill="url(#{p}xfur)" stroke="#240c10" stroke-width="3.4"/>'
        f'<ellipse cx="108" cy="-3" rx="7" ry="5" fill="#fff" opacity="0.8"/>'
        f'<path d="M-96,10 C-98,-14 -48,-24 2,-22 C52,-20 96,-8 94,14 C92,34 46,36 0,34 C-46,32 -94,30 -96,10 Z" '
        f'fill="url(#{p}xfur)" stroke="#240c10" stroke-width="3.6" stroke-linejoin="round"/>'
        f'<path d="M-74,4 Q0,-10 72,4" fill="none" stroke="#fff" stroke-width="5" stroke-linecap="round" opacity="0.72"/>'
        f'</g>'
    )


def navidad_bufanda(p: str, x: float, y: float, sx: float = 1.0, sy: float = 1.0) -> str:
    """Bufanda navideña 2.5D acoplada al cuello/torso (oculta por defecto; se activa con `navidad: 1`)."""
    return (
        f'<g class="ce-nav-bufanda" opacity="0" transform="translate({x:g},{y:g}) scale({sx:g},{sy:g})">'
        f'<path d="M-74,10 C-88,52 -96,108 -86,144 L-40,148 C-44,108 -36,56 -24,14 Z" '
        f'fill="url(#{p}xscarf)" stroke="#240c10" stroke-width="3.5" stroke-linejoin="round"/>'
        f'<path d="M-83,108 L-41,112 M-84,126 L-41,130" stroke="#ffd86b" stroke-width="6" stroke-linecap="round"/>'
        f'<path d="M-82,146 L-86,164 M-68,148 L-70,166 M-54,149 L-54,167 M-42,148 L-40,165" stroke="#f5e9d2" stroke-width="5" stroke-linecap="round"/>'
        f'<path d="M-96,-14 C-42,16 42,16 96,-14 C104,6 98,26 84,32 C34,54 -34,54 -84,32 C-98,26 -104,6 -96,-14 Z" '
        f'fill="url(#{p}xscarf)" stroke="#240c10" stroke-width="3.6" stroke-linejoin="round"/>'
        f'<path d="M-76,4 Q0,30 76,4" fill="none" stroke="#ffd86b" stroke-width="5" stroke-linecap="round" opacity="0.88"/>'
        f'<path d="M-72,-4 Q0,20 72,-4" fill="none" stroke="#ff9aa2" stroke-width="3.5" stroke-linecap="round" opacity="0.48"/>'
        f'</g>'
    )


try:   # mascota «codi» (un libro), si está instalada: se reexporta por compatibilidad
    from engine.production.mascotas.codi import codi_js, codi_svg  # noqa: E402,F401
except ImportError:
    pass
