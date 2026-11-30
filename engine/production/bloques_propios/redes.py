"""Llamadas disimuladas a ENVIAR y GUARDAR (el autor, 29-oct-2026: «mostrar alguna animación que apunte a guardar o reenviar
para algún amigo, algo disimulado y que incite a hacerlo»).

Por qué así: según Adam Mosseri (Instagram, ene-2025, recogido por la prensa del sector), los envíos por mensaje directo
son la señal que más pesa para llegar a quien no te sigue, y el tiempo de visionado, la primera; una llamada hablada al
final rompe el bucle y un «compártelo» genérico es lo que Meta trata como «engagement bait». Así que nada de pedirlo:
el icono y un DESTINATARIO concreto («Para quien dice que en Madrid no hay nada gratis»), unos 2 s hacia la mitad, sin
voz, fuera de la columna de botones (x > 950, y 850-1700), de la banda de subtítulos y de lo que tapa la app (y > 1450).
Más iconos y frases para las cuatro marcas (el autor, 29-oct-2026: «alguna genérica, y otras enfocadas al vídeo en sí»):
`pegatina` y formats/pegatinas.yaml. Reglas y prueba A/B: formats/ESCENAS_SKILL.md, «Que lo envíen y lo guarden».
"""
from __future__ import annotations

from ._comun import ACENTO, PAPEL, TINTA, ajusta, ancho, bloque, f, gi, t

BLANCO = "#ffffff"


def _avion(cx: float, cy: float, s: float, color: str, borde: str) -> str:
    """El avión de papel del botón de enviar, mirando arriba a la derecha (unos 80x80 a escala 1)."""
    p = (f"M{f(cx - 38 * s)},{f(cy + 2 * s)} L{f(cx + 38 * s)},{f(cy - 34 * s)} L{f(cx + 10 * s)},{f(cy + 38 * s)} "
         f"L{f(cx)},{f(cy + 8 * s)} Z")
    return (f'<path d="{p}" fill="{color}" stroke="{borde}" stroke-width="{f(5 * s)}" stroke-linejoin="round"/>'
            f'<path d="M{f(cx)},{f(cy + 8 * s)} L{f(cx + 38 * s)},{f(cy - 34 * s)}" stroke="{borde}" '
            f'stroke-width="{f(4 * s)}" stroke-linecap="round"/>')


def _grupo(cx: float, cy: float, s: float, color: str, fondo: str) -> str:
    """Dos personas (cabeza y hombros), la de delante recortada con el color del fondo: «el grupo», «los amigos»."""
    def persona(x, y, k):
        return (f'<circle cx="{f(x)}" cy="{f(y - 14 * k)}" r="{f(11 * k)}" fill="{color}" stroke="{fondo}" '
                f'stroke-width="{f(4 * s)}"/>'
                f'<path d="M{f(x - 20 * k)},{f(y + 22 * k)} Q{f(x - 20 * k)},{f(y)} {f(x)},{f(y)} '
                f'Q{f(x + 20 * k)},{f(y)} {f(x + 20 * k)},{f(y + 22 * k)} Z" fill="{color}" stroke="{fondo}" '
                f'stroke-width="{f(4 * s)}" stroke-linejoin="round"/>')
    return persona(cx + 13 * s, cy - 4 * s, 0.85 * s) + persona(cx - 9 * s, cy + 4 * s, s)


def _calendario(cx: float, cy: float, s: float, color: str, fondo: str) -> str:
    """Hoja de calendario con las dos anillas y un día marcado: «apunta las fechas»."""
    w, h = 50 * s, 46 * s
    x0, y0 = cx - w / 2, cy - h / 2 + 3 * s
    dias = "".join(f'<rect x="{f(x0 + (8 + 12.5 * c) * s)}" y="{f(y0 + (19 + 10 * r) * s)}" width="{f(8 * s)}" '
                   f'height="{f(6 * s)}" rx="{f(1.5 * s)}" fill="{fondo}" opacity="{1 if (c, r) == (2, 1) else .35}"/>'
                   for r in range(2) for c in range(3))
    return (f'<rect x="{f(x0)}" y="{f(y0)}" width="{f(w)}" height="{f(h)}" rx="{f(7 * s)}" fill="{color}"/>'
            f'<rect x="{f(x0)}" y="{f(y0 + 11 * s)}" width="{f(w)}" height="{f(3.5 * s)}" fill="{fondo}"/>'
            + "".join(f'<rect x="{f(cx + dx * s - 3 * s)}" y="{f(y0 - 7 * s)}" width="{f(6 * s)}" height="{f(13 * s)}" '
                      f'rx="{f(3 * s)}" fill="{color}" stroke="{fondo}" stroke-width="{f(2.5 * s)}"/>' for dx in (-13, 13))
            + dias)


def _pin(cx: float, cy: float, s: float, color: str, fondo: str) -> str:
    """La chincheta del mapa: «para cuando vayas»."""
    d = (f"M{f(cx)},{f(cy + 28 * s)} C{f(cx - 6 * s)},{f(cy + 17 * s)} {f(cx - 20 * s)},{f(cy + 6 * s)} "
         f"{f(cx - 20 * s)},{f(cy - 7 * s)} A{f(20 * s)},{f(20 * s)} 0 1 1 {f(cx + 20 * s)},{f(cy - 7 * s)} "
         f"C{f(cx + 20 * s)},{f(cy + 6 * s)} {f(cx + 6 * s)},{f(cy + 17 * s)} {f(cx)},{f(cy + 28 * s)} Z")
    return (f'<path d="{d}" fill="{color}"/>'
            f'<circle cx="{f(cx)}" cy="{f(cy - 7 * s)}" r="{f(7.5 * s)}" fill="{fondo}"/>')


def _bocadillo(cx: float, cy: float, s: float, color: str, fondo: str) -> str:
    """Bocadillo de comentario con tres puntos: una pregunta de verdad sobre el vídeo («¿cuál falta?»)."""
    w, h = 56 * s, 40 * s
    x0, y0 = cx - w / 2, cy - h / 2 - 4 * s
    cola = (f'<path d="M{f(x0 + 12 * s)},{f(y0 + h - 2 * s)} L{f(x0 + 8 * s)},{f(y0 + h + 14 * s)} '
            f'L{f(x0 + 26 * s)},{f(y0 + h - 2 * s)} Z" fill="{color}"/>')
    puntos = "".join(f'<circle cx="{f(cx + dx * s)}" cy="{f(y0 + h / 2)}" r="{f(4.5 * s)}" fill="{fondo}"/>'
                     for dx in (-14, 0, 14))
    return f'<rect x="{f(x0)}" y="{f(y0)}" width="{f(w)}" height="{f(h)}" rx="{f(13 * s)}" fill="{color}"/>' + cola + puntos


def _marcador(cx: float, cy: float, s: float, color: str, fondo: str) -> str:
    """El marcador de guardar de las apps, pequeño y lleno."""
    w, h, m = 36 * s, 48 * s, 13 * s
    return (f'<path d="M{f(cx - w / 2)},{f(cy - h / 2)} H{f(cx + w / 2)} V{f(cy + h / 2)} L{f(cx)},{f(cy + h / 2 - m)} '
            f'L{f(cx - w / 2)},{f(cy + h / 2)} Z" fill="{color}" stroke="{color}" stroke-width="{f(4 * s)}" '
            'stroke-linejoin="round"/>')


ICONOS = {"avion": lambda cx, cy, col: _avion(cx - 2, cy, 0.78, BLANCO, BLANCO),
          "grupo": lambda cx, cy, col: _grupo(cx, cy, 1.0, BLANCO, col),
          "calendario": lambda cx, cy, col: _calendario(cx, cy, 1.0, BLANCO, col),
          "pin": lambda cx, cy, col: _pin(cx, cy, 1.0, BLANCO, col),
          "bocadillo": lambda cx, cy, col: _bocadillo(cx, cy, 1.0, BLANCO, col),
          "marcador": lambda cx, cy, col: _marcador(cx, cy, 1.0, BLANCO, col)}


@bloque("redes", "pegatina, enviar, guardar, comentar, para quien, para el grupo, para cuando vayas, apunta las fechas, "
        "llamada disimulada, destinatario",
        "sticker, send, save, comment, for someone who, for the group chat, save the date, call to action",
        lambda: pegatina(520, 900, ["Para el grupo que lleva", "un año diciendo «este verano sí»"], icono="grupo"),
        origen="29-oct-2026")
def pegatina(cx: float, cy: float, lineas, icono: str = "avion", color=ACENTO, w_max: float = 720, ident: str = "peg",
             id_icono: str | None = None) -> str:
    """Pegatina de llamada disimulada: círculo del color con un icono blanco y, a su derecha, una o dos líneas (medidas
    con ajusta, 24 px de margen) sobre papel, centrada en (cx, cy). `icono`: avion (envíaselo a…), grupo (para el
    grupo de…), calendario (apunta las fechas), pin (para cuando vayas a…), bocadillo (una pregunta de verdad sobre el
    vídeo) o marcador (guárdalo para…). Las frases, por marca y por tipo de vídeo: formats/pegatinas.yaml. Sin
    «comparte», «etiqueta a» ni «comenta SÍ». Ids: `ident` (aparece/pop y sale a los ~2 s) e `id_icono` (por defecto
    `ident`_ic: balancea o late)."""
    if icono not in ICONOS:
        raise ValueError(f"pegatina: icono {icono!r} no existe ({', '.join(ICONOS)})")
    lineas = [lineas] if isinstance(lineas, str) else list(lineas)
    r = 46
    tam = ajusta(lineas, 40, w_max - 2 * r - 3 * 24, 800, -1, minimo=30)
    ancho_txt = max(ancho(ln, tam, 800, -1) for ln in lineas)
    w = 2 * r + 24 + ancho_txt + 2 * 24
    h = max(2 * r + 24, len(lineas) * tam * 1.2 + 2 * 22)
    x0, y0 = cx - w / 2, cy - h / 2
    fondo = (f'<rect x="{f(x0)}" y="{f(y0)}" width="{f(w)}" height="{f(h)}" rx="{f(h / 2)}" fill="{PAPEL}" '
             f'stroke="{TINTA}" stroke-opacity=".18" stroke-width="3"/>'
             f'<circle cx="{f(x0 + 12 + r)}" cy="{f(cy)}" r="{r}" fill="{color}"/>')
    dibujo = gi(id_icono or f"{ident}_ic", ICONOS[icono](x0 + 12 + r, cy, color))
    tx = x0 + 12 + 2 * r + 24
    y = cy - (len(lineas) - 1) * tam * 1.2 / 2 + tam * 0.36
    texto = "".join(t(tx, y + k * tam * 1.2, tam, ln, TINTA, 800, -1, "start") for k, ln in enumerate(lineas))
    return gi(ident, fondo + dibujo + texto, 'filter="url(#sombra)"')


@bloque("redes", "enviar, mándaselo, compartir, reenviar, avión de papel, para un amigo, mensaje directo, llamada a enviar",
        "send, share, forward, paper plane, send to a friend, DM, call to action",
        lambda: envio(520, 900, ["Para quien dice que en Madrid", "no hay nada gratis"]), origen="29-oct-2026")
def envio(cx: float, cy: float, lineas, color=ACENTO, w_max: float = 720, ident: str = "env") -> str:
    """Pegatina de «envíaselo»: la `pegatina` con el avión de papel (el botón de enviar) y un destinatario concreto. Sin
    la palabra «comparte»: el destinatario concreto es lo que hace que lo manden. Ids: `ident` (aparece/pop y sale a
    los ~2 s) y `ident`_av (el avión: balancea o mueve un poco hacia arriba a la derecha)."""
    return pegatina(cx, cy, lineas, "avion", color, w_max, ident, id_icono=f"{ident}_av")


@bloque("redes", "guardar, guárdalo, marcador, favoritos, para luego, lista para guardar, llamada a guardar",
        "save, bookmark, save for later, saved, call to action",
        lambda: marcador_guardar(540, 900, texto="la lista entera"), origen="29-oct-2026")
def marcador_guardar(cx: float, cy: float, s: float = 1.0, color=ACENTO, texto: str | None = None, ident: str = "guar") -> str:
    """Marcador de «guardar» (el icono de las apps) que se RELLENA: contorno de tinta y, encima, el relleno del color en
    su propio grupo. Para el fotograma que merece guardarse (la lista o el resumen final). Con `texto`, una línea corta
    debajo («la lista entera»). Ids: `ident` (aparece/pop) y `ident`_lleno (aparece: se rellena)."""
    w, h, muesca = 56 * s, 72 * s, 20 * s
    d = (f"M{f(cx - w / 2)},{f(cy - h / 2)} H{f(cx + w / 2)} V{f(cy + h / 2)} L{f(cx)},{f(cy + h / 2 - muesca)} "
         f"L{f(cx - w / 2)},{f(cy + h / 2)} Z")
    contorno = f'<path d="{d}" fill="{PAPEL}" stroke="{TINTA}" stroke-width="{f(6 * s)}" stroke-linejoin="round"/>'
    lleno = gi(f"{ident}_lleno", f'<path d="{d}" fill="{color}" stroke="{TINTA}" stroke-width="{f(6 * s)}" '
                                 'stroke-linejoin="round"/>')
    pie = (t(cx, cy + h / 2 + 50 * s, ajusta(texto, 34 * s, 420 * s, 800, -0.5, minimo=30), texto, TINTA, 800, -0.5,
             "middle", contorno=(PAPEL, 10)) if texto else "")
    return gi(ident, contorno + lleno + pie)
