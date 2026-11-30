"""Objetos y relojes (m09, k07ab-a, k08m, x07, x04, x10, x11, x15, x16, k07, n01, f04): reloj con franjas, tira de la
semana, mes, cronómetro, flecha gorda, interrogante, maleta, termómetro, camiseta, paquete, portátil, cámara de
vigilancia, prohibido, corazón, estallido, cuchillo, bate, nota musical, avión, cartas y taza."""
from __future__ import annotations

import math

from ._comun import (ACENTO, CARCASA, LINEA, MARINO, ORO, PANEL, PAPEL, ROJO, TENUE, TINTA,
                     ajusta, ancho, bloque, en, esc, f, g, gi, mezcla, t)

DIAS = "LMXJVSD"


# ------------------------------------------------------------------------------------------------ tiempo
def _ang(hora):
    return math.radians((hora % 12) / 12 * 360 - 90)


@bloque("objetos", "reloj, hora, horario, franja horaria, a qué hora, tiempo, agujas, de 6 a 8",
        "clock, time, opening hours, time slot, schedule, clock hands",
        lambda: reloj(540, 900, 150, franjas=((6, 8, ROJO), (5, 7, ORO)), agujas=((6, 0, "ag1"),)), origen="m09")
def reloj(cx: float, cy: float, r: float = 148, franjas=(), agujas=((10, 10, None),), numeros: bool = True,
          pref: str = "arc", ident=None) -> str:
    """Reloj de pared (m09): esfera de papel con filo de tinta, marcas, 12-3-6-9 y franjas de color por dentro del
    borde (`franjas` = [(hora_ini, hora_fin, color)], cada una en <g id="{pref}{k}"> → `dibuja`/`aparece`).
    `agujas` = [(hora, minuto, id)]: varios juegos de agujas, cada uno en su <g id> (→ `aparece`/`sale` para que
    «salten» de hora). Centrado en (cx, cy)."""
    k = r / 148
    marcas = ""
    for h in range(12):
        a = _ang(h)
        lg = (16 if h % 3 == 0 else 8) * k
        marcas += (f'<line x1="{f(cx + (r - 8 * k) * math.cos(a))}" y1="{f(cy + (r - 8 * k) * math.sin(a))}" '
                   f'x2="{f(cx + (r - 8 * k - lg) * math.cos(a))}" y2="{f(cy + (r - 8 * k - lg) * math.sin(a))}" '
                   f'stroke="{TINTA}" stroke-width="{f(4 * k)}" stroke-linecap="round"/>')
    nums = "".join(t(cx + (r - 46 * k) * math.cos(_ang(h)), cy + (r - 46 * k) * math.sin(_ang(h)) + 10 * k, round(28 * k),
                     str(h or 12), mezcla(TINTA, PAPEL, 80), 800, 0, "middle") for h in (0, 3, 6, 9)) if numeros else ""
    out = [f'<circle cx="{f(cx)}" cy="{f(cy + 8 * k)}" r="{f(r)}" fill="{TINTA}" opacity=".08"/>'
           f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r)}" fill="{PAPEL}" stroke="{TINTA}" stroke-width="{f(5 * k)}"/>', marcas, nums]
    for i, (h1, h2, col) in enumerate(franjas):
        rr, w = r - (22 + 26 * i) * k, (20 - 4 * min(i, 2)) * k
        a1, a2 = _ang(h1), _ang(h2)
        grande = 1 if ((h2 - h1) % 12) > 6 else 0
        out.append(gi(f"{pref}{i}" if pref else None,
                      f'<path d="M{f(cx + rr * math.cos(a1))},{f(cy + rr * math.sin(a1))} A{f(rr)},{f(rr)} 0 {grande} 1 '
                      f'{f(cx + rr * math.cos(a2))},{f(cy + rr * math.sin(a2))}" fill="none" stroke="{col}" '
                      f'stroke-width="{f(w)}" stroke-linecap="round"/>'))
    for hora, minuto, ida in agujas:
        ah, am = _ang(hora + minuto / 60), math.radians(minuto / 60 * 360 - 90)
        out.append(gi(ida, f'<line x1="{f(cx)}" y1="{f(cy)}" x2="{f(cx + r * .5 * math.cos(ah))}" y2="{f(cy + r * .5 * math.sin(ah))}" '
                           f'stroke="{TINTA}" stroke-width="{f(11 * k)}" stroke-linecap="round"/>'
                           f'<line x1="{f(cx)}" y1="{f(cy)}" x2="{f(cx + r * .74 * math.cos(am))}" y2="{f(cy + r * .74 * math.sin(am))}" '
                           f'stroke="{TINTA}" stroke-width="{f(7 * k)}" stroke-linecap="round"/>'))
    out.append(f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(9 * k)}" fill="{ROJO}" stroke="{TINTA}" stroke-width="{f(3 * k)}"/>')
    return gi(ident, "".join(out))


@bloque("objetos", "semana, días de la semana, lunes a domingo, horario semanal, abre, cierra, cerrado",
        "week, weekdays, Monday to Sunday, weekly schedule, open days, closed",
        lambda: semana(300, 900, "LMXJV", "D", 80, 32, ids={6: "dom"}), origen="m09")
def semana(x0: float, y: float, encendidos: str = "LMXJV", cerrados: str = "", paso: float = 60, r: float = 22,
           color=ROJO, ids=None, tam: int | None = None, ident=None) -> str:
    """Tira de días L M X J V S D (m09): encendido = círculo lleno del color con la letra en blanco; apagado = solo
    el contorno; cerrado = tachado en rojo. `ids` = {índice 0-6: id} para animar el tachón de un día (`dibuja`).
    Desde el centro del lunes en (x0, y)."""
    tam = tam or int(r * 1.05)
    out = ""
    for k, d in enumerate(DIAS):
        x = x0 + k * paso
        if d in encendidos:
            out += (f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(r)}" fill="{color}" stroke="{TINTA}" stroke-width="2.5"/>'
                    + t(x, y + tam * .36, tam, d, "#ffffff", 800, 0, "middle"))
        else:
            out += (f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(r)}" fill="{PAPEL}" stroke="{TENUE}" stroke-width="2.5"/>'
                    + t(x, y + tam * .36, tam, d, TENUE, 700, 0, "middle"))
        if d in cerrados:
            q = r * .95
            out += gi((ids or {}).get(k), f'<line x1="{f(x - q)}" y1="{f(y + q)}" x2="{f(x + q)}" y2="{f(y - q)}" '
                                          f'stroke="{ROJO}" stroke-width="{f(max(3, r / 5))}" stroke-linecap="round"/>')
    return gi(ident, out)


@bloque("objetos", "calendario del mes, mes, días, vacaciones, festivos, cuadrícula de días, marcar días",
        "month calendar, monthly calendar, days grid, holidays, mark days",
        lambda: mes_calendario(250, 640, 31, 2, marcados=range(10, 17), pref="d"), celda=(1, 2), origen="x07")
def mes_calendario(x: float, y: float, dias: int = 31, primero: int = 0, marcados=(), cw: float = 72, ch: float = 64,
                   hueco: float = 10, cabecera: bool = True, pref: str | None = "d", ident=None) -> str:
    """Mes en cuadrícula de 7 columnas (x07): cabecera L M X J V S D, un papel por día y los `marcados` (números de
    día) en color de acento. `primero`: columna del día 1 (0 = lunes). Ids: cada día marcado en <g id="{pref}{día}">
    (encima del normal) → `pop` uno a uno; todos en `ident` → `rellena`."""
    out, enc = [], []
    y0 = y + (44 if cabecera else 0)
    if cabecera:
        out += [t(x + c * (cw + hueco) + cw / 2, y + 26, 26, d, TENUE, 800, 1, "middle") for c, d in enumerate(DIAS)]
    tam = round(ch * .5)
    for dia in range(1, dias + 1):
        fi, c = divmod(dia - 1 + primero, 7)
        xx, yy = x + c * (cw + hueco), y0 + fi * (ch + hueco)
        out.append(f'<rect x="{f(xx)}" y="{f(yy)}" width="{f(cw)}" height="{f(ch)}" rx="12" fill="{PAPEL}" stroke="{LINEA}" '
                   'stroke-width="2"/>' + t(xx + cw / 2, yy + ch / 2 + tam * .36, tam, str(dia), TINTA, 800, -1, "middle"))
        if dia in set(marcados):
            enc.append(gi(f"{pref}{dia}" if pref else None,
                          f'<rect x="{f(xx)}" y="{f(yy)}" width="{f(cw)}" height="{f(ch)}" rx="12" fill="{ACENTO}"/>'
                          + t(xx + cw / 2, yy + ch / 2 + tam * .36, tam, str(dia), "#ffffff", 800, -1, "middle")))
    return f'<g filter="url(#sombra2)">{"".join(out)}</g>' + g(ident, "".join(enc))


MESES_ES = ("ENERO", "FEBRERO", "MARZO", "ABRIL", "MAYO", "JUNIO", "JULIO", "AGOSTO", "SEPTIEMBRE", "OCTUBRE",
            "NOVIEMBRE", "DICIEMBRE")


@bloque("objetos", "calendario de precios, precios por día, vuelos baratos, días baratos, chollo, mes con precios, tarifas",
        "price calendar, cheapest days, flight prices per day, fare calendar, cheap flights month",
        lambda: calendario_precios(62, 560, 2026, 11, {d: p for d, p in zip(range(2, 31), [92, 75, 75, 75, 59, 28, 25, 41, 36, 36,
                                   36, 47, 22, 19, 31, 44, 60, 35, 25, 18, 29, 33, 41, 36, 27, 15, 16, 14, 24])}, pref="cp"),
        origen="chollos (31-oct)")
def calendario_precios(x: float, y: float, anio: int, mes: int, precios: dict[int, float], baratos: int = 5,
                       cw: float = 128, ch: float = 112, hueco: float = 8, titulo: str | None = None, moneda: str = "€",
                       pref: str | None = "cp", ident=None) -> str:
    """Mes con el precio de cada día (chollos, 31-oct-2026): cabecera con el mes y el año, L M X J V S D, y en cada
    día su número pequeño arriba y el precio abajo; sin dato, la celda apagada. Los `baratos` más baratos van en verde
    (OK) encima, cada uno en <g id="{pref}{día}"> → `pop` uno a uno; todos en `ident` → `rellena`. Ancho = 7·cw + 6·hueco
    (942 con lo de por defecto: x = 69 lo centra). Los precios, de un dato con fuente (Travelpayouts, la búsqueda
    comprobada): nunca inventados."""
    import calendar
    primero, dias = calendar.monthrange(anio, mes)   # primero: 0 = lunes
    w = 7 * cw + 6 * hueco
    titulo = titulo or f"{MESES_ES[mes - 1]} {anio}"
    out = [t(x + w / 2, y + 52, ajusta(titulo, 54, w - 40, 800, 2), esc(titulo), TINTA, 800, 2, "middle"),
           *[t(x + c * (cw + hueco) + cw / 2, y + 112, 28, d, TENUE, 800, 1, "middle") for c, d in enumerate(DIAS)]]
    y0 = y + 136
    filas = (primero + dias + 6) // 7
    fondo = f'<rect x="{f(x - 22)}" y="{f(y - 8)}" width="{f(w + 44)}" height="{f(y0 - y + filas * (ch + hueco) + 22)}" rx="34" fill="{PAPEL}"/>'
    con_dato = sorted((p, d) for d, p in precios.items() if p is not None and 1 <= d <= dias)
    verdes = {d for _, d in con_dato[:baratos]}
    enc = []
    for dia in range(1, dias + 1):
        fi, c = divmod(dia - 1 + primero, 7)
        xx, yy = x + c * (cw + hueco), y0 + fi * (ch + hueco)
        p = precios.get(dia)
        num = t(xx + 16, yy + 32, 26, str(dia), TENUE if p is None else TINTA, 700, 0)
        if p is None:
            out.append(f'<rect x="{f(xx)}" y="{f(yy)}" width="{f(cw)}" height="{f(ch)}" rx="16" fill="{mezcla(LINEA, PAPEL, 45)}"/>' + num)
            continue
        txt = f"{p:g}{moneda}"
        tam = ajusta(txt, 44, cw - 18, 800, -1)
        out.append(f'<rect x="{f(xx)}" y="{f(yy)}" width="{f(cw)}" height="{f(ch)}" rx="16" fill="{PAPEL}" stroke="{LINEA}" '
                   f'stroke-width="2.5"/>' + num + t(xx + cw / 2, yy + ch - 22, tam, esc(txt), TINTA, 800, -1, "middle"))
        if dia in verdes:
            enc.append(gi(f"{pref}{dia}" if pref else None,
                          f'<rect x="{f(xx)}" y="{f(yy)}" width="{f(cw)}" height="{f(ch)}" rx="16" fill="{OK_VERDE}"/>'
                          + t(xx + 16, yy + 32, 26, str(dia), "#ffffff", 700, 0)
                          + t(xx + cw / 2, yy + ch - 22, tam, esc(txt), "#ffffff", 800, -1, "middle")))
    return f'<g filter="url(#sombra2)">{fondo}</g>' + "".join(out) + g(ident, "".join(enc))


OK_VERDE = "var(--ok, #2e9e6b)"


@bloque("objetos", "cronómetro, tiempo, cuenta atrás, plazo, prisa, segundos, contrarreloj",
        "stopwatch, timer, countdown, deadline, seconds, time running out",
        lambda: cronometro(540, 900, 110, id_aguja="aguja"), origen="k07ab-a")
def cronometro(cx: float, cy: float, r: float = 92, id_aguja="aguja", ident=None, giro_aguja: float = 0) -> str:
    """Cronómetro (k07ab-a): esfera de papel con aro oscuro, corona y botón arriba, marcas cada 30° y la aguja en
    `giro_aguja` grados. Ids: `id_aguja` → `gira` (corre) o `mueve` con `giro` (el grupo lleva un círculo invisible
    centrado en el eje, así gira sobre él)."""
    k = r / 92
    marcas = "".join(
        f'<line x1="{f(cx + (r - 14 * k) * math.sin(math.radians(a)))}" y1="{f(cy - (r - 14 * k) * math.cos(math.radians(a)))}" '
        f'x2="{f(cx + (r - 26 * k) * math.sin(math.radians(a)))}" y2="{f(cy - (r - 26 * k) * math.cos(math.radians(a)))}" '
        f'stroke="{TINTA}" stroke-width="{f((6 if a % 90 == 0 else 3) * k)}" stroke-linecap="round"/>' for a in range(0, 360, 30))
    a = math.radians(giro_aguja)
    return gi(ident, f'<g filter="url(#sombra)"><rect x="{f(cx - 14 * k)}" y="{f(cy - r - 30 * k)}" width="{f(28 * k)}" height="{f(26 * k)}" '
                     f'rx="{f(6 * k)}" fill="{TENUE}"/>'
                     f'<rect x="{f(cx - 30 * k)}" y="{f(cy - r - 44 * k)}" width="{f(60 * k)}" height="{f(18 * k)}" rx="{f(8 * k)}" fill="{TENUE}"/>'
                     f'<rect x="{f(cx + 62 * k)}" y="{f(cy - r + 4 * k)}" width="{f(26 * k)}" height="{f(20 * k)}" rx="{f(6 * k)}" '
                     f'fill="{TENUE}" transform="rotate(40 {f(cx + 75 * k)} {f(cy - r + 14 * k)})"/>'
                     f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r)}" fill="{PAPEL}" stroke="{CARCASA}" stroke-width="{f(12 * k)}"/></g>{marcas}'
                     + g(id_aguja, f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(66 * k)}" fill="none"/>'
                                   f'<line x1="{f(cx)}" y1="{f(cy)}" x2="{f(cx + 64 * k * math.sin(a))}" y2="{f(cy - 64 * k * math.cos(a))}" '
                                   f'stroke="{ROJO}" stroke-width="{f(8 * k)}" stroke-linecap="round"/>')
                     + f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(10 * k)}" fill="{TINTA}"/>')


# ------------------------------------------------------------------------------------------------ señales sueltas
@bloque("objetos", "flecha gorda, flecha, dirección, apartarse, a la izquierda, a la derecha, indicar",
        "bold arrow, thick arrow, direction, move left, move right, pointer",
        lambda: flecha_gorda(400, 900, "izq") + flecha_gorda(680, 900, "der") + flecha_gorda(540, 780, "arriba", s=.8),
        origen="k08m")
def flecha_gorda(cx: float, cy: float, dir: str = "der", largo: float = 120, s: float = 1.0, color=ORO, borde=MARINO,
                 ident=None) -> str:
    """Flecha gorda de color con borde oscuro (k08m): se lee sobre asfalto, coches o fondo claro. dir: der | izq |
    arriba | abajo. Centrada en (cx, cy). Ids: `ident` → `pop`, `entra_*`, `flota`."""
    L, a, c = largo * s, 26 * s, 18 * s
    d = (f"M{f(-L / 2)} {f(-c / 2)} L{f(L / 2 - a)} {f(-c / 2)} L{f(L / 2 - a)} {f(-c / 2 - 16 * s)} L{f(L / 2)} 0 "
         f"L{f(L / 2 - a)} {f(c / 2 + 16 * s)} L{f(L / 2 - a)} {f(c / 2)} L{f(-L / 2)} {f(c / 2)} Z")
    giro = {"der": 0, "izq": 180, "arriba": -90, "abajo": 90}[dir]
    return gi(ident, f'<g transform="translate({f(cx)} {f(cy)}) rotate({giro})"><path d="{d}" fill="{color}" stroke="{borde}" '
                     f'stroke-width="{f(6 * s)}" stroke-linejoin="round"/></g>')


@bloque("objetos", "interrogante, pregunta, duda, signo de interrogación, ¿qué pasa?, misterio",
        "question mark, question, doubt, mystery, unknown",
        lambda: interrogante(540, 900, 70, "q1"), origen="k08m")
def interrogante(cx: float, cy: float, r: float = 44, ident=None, color=ORO, borde=MARINO) -> str:
    """Círculo de color con borde oscuro y un «?» (k08m). Ids: `ident` → `pop`, `late`."""
    return gi(ident, f'<g filter="url(#sombra2)"><circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r)}" fill="{color}" stroke="{borde}" '
                     f'stroke-width="{f(6 * r / 44)}"/></g>' + t(cx, cy + r * .57, round(r * 1.6), "?", borde, 800, 0, "middle"))


@bloque("objetos", "prohibido, señal de prohibido, no se puede, prohibición, no permitido, vetado",
        "forbidden, prohibited, no sign, not allowed, ban, prohibition sign",
        lambda: prohibido(540, 900, en(0, 0, 1, _picto_movil()), 100, "no1"), origen="x11")
def prohibido(cx: float, cy: float, dibujo: str = "", r: float = 84, ident=None) -> str:
    """Señal de prohibido (x11): círculo de papel con un dibujo dentro (`dibujo`, en coordenadas del lienzo o puesto
    con un transform) y encima el aro y la barra rojos."""
    d = r * .7071
    dib = f'<g transform="translate({f(cx)} {f(cy)}) scale({r / 84:.3f})">{dibujo}</g>' if dibujo else ""
    return gi(ident, f'<g filter="url(#sombra2)"><circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r)}" fill="{PAPEL}"/>{dib}'
                     f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r - 7)}" fill="none" stroke="{ROJO}" stroke-width="{f(r / 6)}"/>'
                     f'<line x1="{f(cx - d + 5)}" y1="{f(cy - d + 5)}" x2="{f(cx + d - 5)}" y2="{f(cy + d - 5)}" stroke="{ROJO}" '
                     f'stroke-width="{f(r / 6)}"/></g>')


def _picto_movil():
    return (f'<rect x="-24" y="-42" width="48" height="84" rx="9" fill="{TINTA}"/>'
            f'<rect x="-18" y="-34" width="36" height="62" rx="4" fill="{PANEL}"/>')


@bloque("objetos", "estallido, explosión, boom, impacto, sorpresa, bum, choque",
        "burst, explosion, boom, impact, bang, surprise, starburst",
        lambda: estallido(540, 900, 140, "boom"), origen="n01")
def estallido(cx: float, cy: float, r: float = 120, ident=None, color=ACENTO, centro="#efbf45") -> str:
    """Estallido de cómic (n01): estrella de 12 puntas del acento y otra de 8 dentro, con filo de tinta. Ids:
    `ident` → `pop`, `late`."""
    def pts(n, r1, r2, a0=0.0):
        return " ".join(f"{f(cx + (r1 if i % 2 == 0 else r2) * math.cos(math.pi * 2 * i / n + a0))},"
                        f"{f(cy + (r1 if i % 2 == 0 else r2) * math.sin(math.pi * 2 * i / n + a0))}" for i in range(n))
    return gi(ident, f'<polygon points="{pts(24, r, r * .52)}" fill="{color}" stroke="{TINTA}" stroke-width="5" stroke-linejoin="round"/>'
                     f'<polygon points="{pts(16, r * .62, r * .3, .2)}" fill="{centro}" stroke="{TINTA}" stroke-width="4" '
                     'stroke-linejoin="round"/>')


@bloque("objetos", "corazón, salud, latido, vida, electrocardiograma, sanidad, amor",
        "heart, health, heartbeat, life, ECG, healthcare, love",
        lambda: corazon(540, 900, 1.6, "cor"), origen="k07")
def corazon(cx: float, cy: float, s: float = 1.0, ident=None, latido: bool = True, color=ROJO) -> str:
    """Corazón (k07) con la línea de un latido en blanco (`latido`), ~160x125 a escala 1. Ids: `ident` → `late`."""
    lat = ('<path d="M-50 -30 l20 0 l12 -26 l16 50 l12 -24 l40 0" fill="none" stroke="#fff" stroke-width="7" '
           'stroke-linejoin="round" stroke-linecap="round"/>') if latido else ""
    return gi(ident, f'<g transform="translate({f(cx)} {f(cy)}) scale({s:g})" filter="url(#sombra2)">'
                     f'<path d="M0 48 C-80 -6 -70 -74 -26 -74 C-10 -74 0 -60 0 -48 C0 -60 10 -74 26 -74 C70 -74 80 -6 0 48 Z" '
                     f'fill="{color}"/>{lat}</g>')


# ------------------------------------------------------------------------------------------------ cosas
@bloque("objetos", "maleta, viaje, vacaciones, equipaje, irse de viaje, turismo",
        "suitcase, luggage, travel, holidays, trip, baggage",
        lambda: maleta(420, 700, 1.0, "maleta"), origen="x07")
def maleta(x: float, y: float, s: float = 1.0, ident=None, color="#c8553d") -> str:
    """Maleta de viaje (x07): asa, dos correas, pegatinas del acento y ruedas; 240x360 a escala 1 desde (x, y)."""
    oscuro = mezcla(color, "#000000", 78)
    return gi(ident, f'<g filter="url(#sombra)"><g transform="translate({f(x)} {f(y)}) scale({s:g}) rotate(-6 120 160)">'
                     f'<path d="M82 40 v-26 a14 14 0 0 1 14 -14 h48 a14 14 0 0 1 14 14 v26" fill="none" stroke="{CARCASA}" stroke-width="14"/>'
                     f'<rect x="0" y="40" width="240" height="290" rx="30" fill="{color}"/>'
                     f'<rect x="0" y="40" width="240" height="290" rx="30" fill="none" stroke="{oscuro}" stroke-width="6"/>'
                     f'<rect x="52" y="40" width="22" height="290" fill="{oscuro}"/><rect x="166" y="40" width="22" height="290" fill="{oscuro}"/>'
                     f'<circle cx="150" cy="150" r="38" fill="{PAPEL}"/><path d="M128 150 a22 22 0 0 1 44 0" fill="none" '
                     f'stroke="{ACENTO}" stroke-width="9"/>'
                     f'<rect x="20" y="225" width="96" height="58" rx="10" fill="{ACENTO}" transform="rotate(-8 68 254)"/>'
                     f'<circle cx="40" cy="344" r="14" fill="{CARCASA}"/><circle cx="200" cy="344" r="14" fill="{CARCASA}"/></g></g>')


@bloque("objetos", "termómetro, fiebre, baja médica, enfermo, temperatura, calor, salud",
        "thermometer, fever, sick leave, illness, temperature, heat",
        lambda: termometro(505, 700, 1.0, "termo"), origen="x07")
def termometro(x: float, y: float, s: float = 1.0, ident=None, nivel: float = .75) -> str:
    """Termómetro de cristal con la columna roja (x07; `nivel` 0-1), 104x316 a escala 1 desde (x, y).
    Ids: `ident` → `late`, `pop`."""
    top = 250 - 190 * nivel + 10
    return gi(ident, f'<g transform="translate({f(x)} {f(y)}) scale({s:g})" filter="url(#sombra2)">'
                     f'<rect x="0" y="0" width="70" height="250" rx="35" fill="{PAPEL}" stroke="{LINEA}" stroke-width="4"/>'
                     f'<circle cx="35" cy="262" r="52" fill="{PAPEL}" stroke="{LINEA}" stroke-width="4"/>'
                     f'<rect x="12" y="240" width="46" height="30" fill="{PAPEL}"/>'
                     f'<rect x="22" y="{f(top)}" width="26" height="{f(260 - top)}" rx="13" fill="{ROJO}"/>'
                     f'<circle cx="35" cy="262" r="36" fill="{ROJO}"/>'
                     '<circle cx="24" cy="250" r="9" fill="#fff" opacity=".45"/>'
                     + "".join(f'<rect x="50" y="{40 + k * 34}" width="14" height="5" rx="2" fill="{LINEA}"/>' for k in range(5))
                     + '</g>')


@bloque("objetos", "camiseta, ropa, compra online, devolución, prenda, moda, talla",
        "t-shirt, shirt, clothes, online shopping, return, garment, fashion",
        lambda: camiseta(470, 820, ACENTO, 1.2, "cami"), origen="x04")
def camiseta(x: float, y: float, color=ACENTO, s: float = 1.0, ident=None) -> str:
    """Camiseta plana (x04), ~190x190 a escala 1: (x, y) = el centro del cuello."""
    return gi(ident, f'<g transform="translate({f(x)} {f(y)}) scale({s:g})" filter="url(#sombra2)">'
                     '<path d="M0 0 q43 34 86 0 l62 26 l-22 62 l-30 -12 v122 h-106 v-122 l-30 12 l-22 -62 z" '
                     f'fill="{color}" stroke="{mezcla(color, "#000000", 85)}" stroke-width="5" stroke-linejoin="round"/>'
                     f'<path d="M8 6 q35 26 70 0" fill="none" stroke="#fff" stroke-width="7" stroke-linecap="round" opacity=".55"/></g>')


@bloque("objetos", "paquete, caja de cartón, envío, pedido, compra online, devolución, mudanza",
        "package, parcel, cardboard box, shipping, delivery, online order, box",
        lambda: paquete(375, 700, 1.0, "paquete"), origen="x04")
def paquete(x: float, y: float, s: float = 1.0, ident=None) -> str:
    """Caja de cartón en perspectiva isométrica con su cinta (x04), 330x360 a escala 1 desde (x, y)."""
    return gi(ident, f'<g filter="url(#sombra)"><g transform="translate({f(x)} {f(y)}) scale({s:g})">'
                     '<path d="M0 72 l165 -72 l165 72 l-165 72 z" fill="#e8bd7f"/>'
                     '<path d="M0 72 v215 l165 72 v-215 z" fill="#cb9154"/>'
                     '<path d="M330 72 v215 l-165 72 v-215 z" fill="#b07a42"/>'
                     '<path d="M82 36 l165 72 v70" fill="none" stroke="#f4dcae" stroke-width="22"/>'
                     '<path d="M0 72 l165 72 l165 -72 M165 144 v215" fill="none" stroke="#8a5d30" stroke-width="3" opacity=".5"/></g></g>')


@bloque("objetos", "portátil, ordenador, trabajo, teletrabajo, oficina, pantalla, correo del jefe",
        "laptop, computer, work, remote work, office, screen, notebook",
        lambda: portatil(540, 960, 1.4, ident="pc"), origen="x10")
def portatil(cx: float, cy: float, s: float = 1.0, pantalla: str = "", ident=None) -> str:
    """Portátil de frente (x10): (cx, cy) = centro del borde de la base; pantalla de 272x172 (de x −136 a 136 y de
    y −188 a −16 en coordenadas locales) para meter `pantalla`."""
    return gi(ident, f'<g transform="translate({f(cx)} {f(cy)}) scale({s:g})" filter="url(#sombra2)">'
                     f'<rect x="-150" y="-200" width="300" height="196" rx="16" fill="{CARCASA}"/>'
                     '<rect x="-136" y="-188" width="272" height="172" rx="8" fill="url(#pantalla)"/>'
                     f'{pantalla}'
                     f'<path d="M-185 0 h370 l-20 22 h-330 z" fill="{mezcla(PANEL, CARCASA, 80)}"/>'
                     f'<rect x="-40" y="0" width="80" height="8" rx="4" fill="{LINEA}"/></g>')


@bloque("objetos", "cámara de vigilancia, videovigilancia, CCTV, cámara de seguridad, vigilar, control",
        "security camera, CCTV, surveillance camera, video surveillance, monitoring",
        lambda: camara_cctv(600, 860, -20, 1.0, "cam"), origen="x11")
def camara_cctv(x: float, y: float, ang: float = -20, s: float = 1.0, ident=None) -> str:
    """Cámara de vigilancia de pared (x11): soporte hacia la derecha (la pared) y el objetivo a la izquierda, girada
    `ang` grados. (x, y) = el eje del giro. Ids: `ident` → `balancea` (barre la sala)."""
    claro = mezcla(PAPEL, PANEL, 50)
    return gi(ident, f'<g filter="url(#sombra)"><g transform="translate({f(x)} {f(y)}) scale({s:g})">'
                     f'<path d="M40 -40 H150" fill="none" stroke="{LINEA}" stroke-width="24" stroke-linecap="round"/>'
                     f'<rect x="138" y="-110" width="44" height="130" rx="12" fill="{LINEA}"/>'
                     f'<g transform="rotate({ang:g})">'
                     f'<rect x="-150" y="-52" width="240" height="104" rx="26" fill="{claro}" stroke="{LINEA}" stroke-width="4"/>'
                     f'<path d="M-176 -64 h252 a14 14 0 0 1 14 14 v8 h-280 z" fill="{LINEA}"/>'
                     f'<rect x="-182" y="-44" width="48" height="88" rx="14" fill="{CARCASA}"/>'
                     f'<circle cx="-180" cy="0" r="30" fill="{CARCASA}"/>'
                     '<circle cx="-182" cy="0" r="18" fill="#1d3766"/><circle cx="-188" cy="-6" r="6" fill="#ffffff" opacity=".75"/>'
                     f'<circle cx="60" cy="0" r="9" fill="{ROJO}"/></g></g></g>')


@bloque("objetos", "cuchillo, arma blanca, navaja, amenaza, cocina",
        "knife, blade, weapon, threat, kitchen knife",
        lambda: cuchillo(540, 900, 1.3, -10, "cuch"), origen="k07ab-a")
def cuchillo(cx: float, cy: float, s: float = 1.0, giro: float = 0, ident=None) -> str:
    """Cuchillo de cocina tumbado, hoja a la derecha (k07ab-a), ~270x34 a escala 1 centrado en (cx, cy)."""
    return gi(ident, f'<g transform="translate({f(cx)} {f(cy)}) rotate({giro:g}) scale({s:g})" filter="url(#sombra2)">'
                     '<path d="M-30 -16 H96 Q132 -14 150 6 Q120 18 -30 16 Z" fill="#e3e8f1" stroke="#9aa6bd" stroke-width="4"/>'
                     '<path d="M-24 -9 H90" stroke="#ffffff" stroke-width="5" stroke-linecap="round" opacity=".8"/>'
                     '<rect x="-120" y="-17" width="96" height="34" rx="14" fill="#2b2f3a"/>'
                     + "".join(f'<circle cx="{x}" cy="0" r="5" fill="#9aa6bd"/>' for x in (-98, -72, -46)) + '</g>')


@bloque("objetos", "bate, bate de béisbol, palo, defenderse, arma, golpe",
        "baseball bat, bat, club, self-defense, weapon",
        lambda: bate(540, 900, 1.3, -10, "bate"), origen="k07ab-a")
def bate(cx: float, cy: float, s: float = 1.0, giro: float = 0, ident=None) -> str:
    """Bate de madera tumbado, punta gorda a la derecha (k07ab-a), ~265x56 a escala 1 centrado en (cx, cy)."""
    return gi(ident, f'<g transform="translate({f(cx)} {f(cy)}) rotate({giro:g}) scale({s:g})" filter="url(#sombra2)">'
                     '<path d="M-118 -9 L40 -22 Q130 -28 132 0 Q130 28 40 22 L-118 9 Z" fill="#c08a52" stroke="#6e4a26" stroke-width="4"/>'
                     '<path d="M-40 -10 L100 -18" stroke="#ffffff" stroke-width="5" stroke-linecap="round" opacity=".35"/>'
                     '<rect x="-132" y="-15" width="16" height="30" rx="7" fill="#9a6838" stroke="#6e4a26" stroke-width="3"/>'
                     '<path d="M-112 -9 L-70 -12 M-112 9 L-70 12" stroke="#6e4a26" stroke-width="3" opacity=".7"/></g>')


@bloque("objetos", "nota musical, música, ruido, fiesta, sonido, vecino ruidoso, canción",
        "musical note, music, noise, party, sound, song",
        lambda: nota_musical(470, 960, 1.4) + nota_musical(620, 900, 1.0, 12, ORO), origen="x15")
def nota_musical(x: float, y: float, k: float = 1.0, giro: float = -10, color=ACENTO, ident=None) -> str:
    """Corchea (x15): cabeza, plica y bandera; (x, y) = centro de la cabeza; ~70x100 a escala 1. Ids: `ident` →
    `flota`, `pop`."""
    return gi(ident, f'<g transform="translate({f(x)} {f(y)}) rotate({giro:g}) scale({k:g})">'
                     f'<ellipse cx="0" cy="0" rx="22" ry="16" fill="{color}" transform="rotate(-20)"/>'
                     f'<rect x="15" y="-82" width="8" height="82" rx="3" fill="{color}"/>'
                     f'<path d="M23 -82 q34 16 26 52 q-8 -26 -26 -28 z" fill="{color}"/></g>')


@bloque("objetos", "avión, vuelo, viajar, aeropuerto, avión desde arriba, volar",
        "airplane, plane, flight, travel, airport, aircraft top view",
        lambda: avion_cenital(540, 900, 1.6, -30, "avion"), origen="x16")
def avion_cenital(x: float, y: float, s: float = 1.0, rot: float = 0, ident=None, color=MARINO) -> str:
    """Avión visto desde arriba, morro a la derecha (x16), ~195x156 a escala 1 centrado en (x, y); `rot` grados.
    Ids: `ident` → `ruta` (con `orienta: true`), `entra_*`."""
    return gi(ident, f'<g transform="translate({f(x)} {f(y)}) rotate({rot:g}) scale({s:g})" filter="url(#sombra2)">'
                     f'<path d="M-14 -8 L-40 -78 L-58 -78 L-40 -8 Z M-14 8 L-40 78 L-58 78 L-40 8 Z" fill="{color}"/>'
                     f'<path d="M-66 -7 L-84 -34 L-96 -34 L-86 -7 Z M-66 7 L-84 34 L-96 34 L-86 7 Z" fill="{color}"/>'
                     f'<path d="M-86 -11 L58 -11 Q92 -11 98 0 Q92 11 58 11 L-86 11 Q-96 11 -96 0 Q-96 -11 -86 -11 Z" fill="{color}"/>'
                     '<path d="M70 -6 Q84 -6 88 0 L70 0 Z" fill="#ffffff" opacity=".55"/></g>')


# ------------------------------------------------------------------------------------------------ cartas
PALOS = {
    "corazon": ("M0,26 C-20,10 -32,-2 -32,-13 C-32,-24 -24,-30 -16,-30 C-8,-30 -2,-25 0,-19 C2,-25 8,-30 16,-30 "
                "C24,-30 32,-24 32,-13 C32,-2 20,10 0,26 Z"),
    "diamante": "M0,-32 C7,-19 15,-9 25,0 C15,9 7,19 0,32 C-7,19 -15,9 -25,0 C-15,-9 -7,-19 0,-32 Z",
    "pica": ("M0,-32 C-10,-18 -32,-8 -32,6 C-32,16 -24,22 -16,22 C-9,22 -4,18 -2,14 C-3,20 -6,26 -12,30 L12,30 "
             "C6,26 3,20 2,14 C4,18 9,22 16,22 C24,22 32,16 32,6 C32,-8 10,-18 0,-32 Z"),
    "trebol": ('M-3,8 C-3,20 -7,26 -12,30 L12,30 C7,26 3,20 3,8 Z', (0, -15, 14), (-15, 5, 14), (15, 5, 14)),
}


def _palo(nombre, cx, cy, s, color):
    p = PALOS[nombre]
    cuerpo = (f'<path d="{p[0]}"/>' + "".join(f'<circle cx="{a}" cy="{b}" r="{r}"/>' for a, b, r in p[1:])
              if isinstance(p, tuple) else f'<path d="{p}"/>')
    return f'<g transform="translate({f(cx)} {f(cy)}) scale({s:.3f})" fill="{color}">{cuerpo}</g>'


@bloque("objetos", "carta, naipe, baraja, póker, as, juego de cartas, probabilidad, azar",
        "playing card, card, deck, poker, ace, card game, probability, chance",
        lambda: (carta_baraja(440, 900, "A", "pica", 170, -8) + carta_baraja(560, 890, "K", "corazon", 170, 4)
                 + dorso_carta(680, 900, 170, 10)), celda=(2, 1), origen="n01")
def carta_baraja(cx: float, cy: float, rango: str = "A", palo: str = "corazon", w: float = 150, giro: float = 0,
                 ident=None, sombra: bool = True) -> str:
    """Carta de la baraja francesa de cara (n01): blanca con filo de tinta, índice (valor + palo) arriba a la izquierda
    y abajo a la derecha girado, y el palo grande en el centro (J, Q, K: la letra). palo: corazon | diamante | pica |
    trebol. Alto = w·1,4; centrada en (cx, cy), girada `giro`."""
    h, s = w * 1.4, w / 150
    col = ROJO if palo in ("corazon", "diamante") else TINTA
    indice = (t(-w / 2 + 25 * s, -h / 2 + 46 * s, round(40 * s), esc(rango), col, 800, -2, "middle")
              + _palo(palo, -w / 2 + 25 * s, -h / 2 + 70 * s, .4 * s, col))
    centro = (t(0, 36 * s, round(104 * s), esc(rango), col, 800, -4, "middle") if rango in ("J", "Q", "K")
              else _palo(palo, 0, 4 * s, (1.75 if rango == "A" else 1.3) * s, col))
    cuerpo = (f'<rect x="{f(-w / 2)}" y="{f(-h / 2)}" width="{f(w)}" height="{f(h)}" rx="{f(14 * s)}" fill="#fffdf8" '
              f'stroke="{TINTA}" stroke-width="{f(4.5 * s)}"/>'
              f'<rect x="{f(-w / 2 + 9 * s)}" y="{f(-h / 2 + 9 * s)}" width="{f(w - 18 * s)}" height="{f(h - 18 * s)}" '
              f'rx="{f(8 * s)}" fill="none" stroke="{col}" stroke-opacity=".14" stroke-width="{f(2 * s)}"/>'
              + indice + f'<g transform="rotate(180)">{indice}</g>' + centro)
    return g(ident, f'<g transform="translate({f(cx)} {f(cy)}) rotate({giro:g})">{cuerpo}</g>',
             'filter="url(#sombra2)"' if sombra else "")


@bloque("objetos", "dorso de carta, reverso, baraja boca abajo, carta tapada, mazo",
        "card back, face-down card, deck back, hidden card",
        lambda: dorso_carta(540, 900, 200, -6, "dorso"), origen="n01")
def dorso_carta(cx: float, cy: float, w: float = 150, giro: float = 0, ident=None, simbolo: str = "") -> str:
    """Dorso de carta (n01): del color de acento con celosía, filo claro y un medallón en el centro (`simbolo`: SVG
    en coordenadas del medallón, radio ~31·w/150; vacío = un rombo). Alto = w·1,4."""
    from ._comun import defs
    h, s = w * 1.4, w / 150
    r = 31 * s
    med = simbolo or f'<path d="M0 {f(-r * .55)} L{f(r * .42)} 0 L0 {f(r * .55)} L{f(-r * .42)} 0 Z" fill="{ACENTO}"/>'
    cuerpo = (f'<rect x="{f(-w / 2)}" y="{f(-h / 2)}" width="{f(w)}" height="{f(h)}" rx="{f(14 * s)}" fill="{ACENTO}" '
              f'stroke="{TINTA}" stroke-width="{f(4.5 * s)}"/>'
              f'<rect x="{f(-w / 2 + 10 * s)}" y="{f(-h / 2 + 10 * s)}" width="{f(w - 20 * s)}" height="{f(h - 20 * s)}" '
              f'rx="{f(8 * s)}" fill="url(#bp_rombos) {ACENTO}" stroke="{PAPEL}" stroke-width="{f(3.2 * s)}"/>'
              f'<circle r="{f(r)}" fill="{PAPEL}" stroke="{TINTA}" stroke-width="{f(r * .09)}"/>{med}')
    return defs("rombos") + g(ident, f'<g transform="translate({f(cx)} {f(cy)}) rotate({giro:g})">{cuerpo}</g>',
                              'filter="url(#sombra2)"')


@bloque("objetos", "taza, café, café al día, desayuno, gasto pequeño, hábito, vapor",
        "coffee cup, mug, coffee, daily coffee, breakfast, small expense, steam",
        lambda: taza(440, 800, 1.0, "taza", "vapor"), origen="f04")
def taza(x: float, y: float, s: float = 1.0, ident=None, id_vapor=None, vapor: bool = True, color=PAPEL) -> str:
    """Taza de café con vapor (f04), ~250x250 a escala 1 desde (x, y) (el borde de arriba de la taza; el vapor sube
    160 px por encima). Ids: `id_vapor` → `flota`, `aparece`."""
    v = (gi(id_vapor, f'<path d="M56 -40 q-18 -30 0 -60 q18 -30 0 -60 M106 -40 q-18 -30 0 -60 q18 -30 0 -60 M156 -40 q-18 -30 0 -60" '
                      f'fill="none" stroke="{TENUE}" stroke-width="8" stroke-linecap="round" opacity=".55"/>') if vapor else "")
    return gi(ident, f'<g transform="translate({f(x)} {f(y)}) scale({s:g})">{v}<g filter="url(#sombra2)">'
                     f'<path d="M192 51 a46 46 0 0 1 0 92" fill="none" stroke="{TINTA}" stroke-width="26"/>'
                     f'<path d="M192 51 a46 46 0 0 1 0 92" fill="none" stroke="{color}" stroke-width="16"/>'
                     f'<path d="M6 16 h190 l-22 200 a30 30 0 0 1 -30 26 h-86 a30 30 0 0 1 -30 -26 z" fill="{color}" '
                     f'stroke="{TINTA}" stroke-width="5" stroke-linejoin="round"/>'
                     f'<rect y="0" width="202" height="26" rx="13" fill="{mezcla(CARCASA, "#7a4a2a", 30)}" stroke="{TINTA}" stroke-width="5"/>'
                     f'<rect x="40" y="96" width="122" height="14" rx="7" fill="{ACENTO}" opacity=".85"/></g></g>')




# ------------------------------------------------------------------------------------------------ el móvil por dentro
# k16 (27-oct-2026): el vídeo pasa DENTRO del móvil, a pantalla completa. Interfaz genérica (sin marcas: ni logo ni
# colores de ninguna app), en blanco sobre la imagen, como la ve quien graba.
@bloque("objetos", "visor de cámara, grabar, grabando, rec, cámara del móvil, vídeo, filmar, grabar con el móvil, encuadre",
        "camera viewfinder, recording, rec, phone camera, filming, video, frame, shoot",
        lambda: visor_camara(70, 420, 1010, 1400, "rec", "tc", "foco", foco=(540, 900, 200)), origen="k16")
def visor_camara(x0: float, y0: float, x1: float, y1: float, id_rec=None, id_tc=None, id_foco=None, tc: str = "0:10",
                 foco=None, id_barra=None, barra_y: float = 1430, zoom: str = "1x") -> str:
    """Visor de la cámara del móvil (k16): esquinas de encuadre en (x0, y0)-(x1, y1), punto rojo REC con su texto y el
    contador de tiempo arriba a la izquierda, `foco=(cx, cy, lado)` el cuadro de enfoque amarillo y, debajo de
    `barra_y`, la barra de la cámara (modos, botón de grabar rojo y selector de zoom), a sangre hasta abajo (la mascota
    pisa su borde de arriba). Va ENCIMA de la imagen que se graba, sin fondo detrás del texto. `tc` = «M:SS» (los
    segundos, en su propio <text>, para `cuenta` con `desde`). Ids: `id_rec` (el punto) → `parpadea`; `id_tc` (los
    segundos) → `cuenta`; `id_foco` → `late`, `pop`; `id_barra` (la barra entera) → `sale`, `entra_abajo`."""
    L, gr, bl = 74, 9, "#ffffff"
    esq = "".join(f'<path d="M{f(x)} {f(y + L * sy)} V{f(y)} H{f(x + L * sx)}" fill="none" stroke="{bl}" '
                  f'stroke-width="{gr}" stroke-linecap="round" stroke-linejoin="round" opacity=".92"/>'
                  for x, y, sx, sy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)))
    mm, ss = (tc.split(":") + ["00"])[:2]
    sombra = 'style="paint-order:normal" filter="url(#sombra2)"'
    rec = (gi(id_rec, f'<circle cx="{f(x0 + 46)}" cy="{f(y0 + 52)}" r="15" fill="#ff3b30"/>')
           + f'<g {sombra}>' + t(x0 + 76, y0 + 66, 40, "REC", bl, 800, 2)
           + t(x0 + 190, y0 + 66, 40, f"{mm}:", bl, 700, 1) + t(x0 + 190 + ancho(f"{mm}:", 40, 700, 1) + 4, y0 + 66, 40, ss,
                                                                 bl, 700, 1, ident=id_tc) + '</g>')
    fc = ""
    if foco:
        cx, cy, lado = foco
        h, k = lado / 2, lado / 4
        fc = gi(id_foco, "".join(f'<path d="M{f(cx + sx * h)} {f(cy + sy * (h - k))} V{f(cy + sy * h)} H{f(cx + sx * (h - k))}" '
                                 f'fill="none" stroke="#ffd54a" stroke-width="5" stroke-linecap="round"/>'
                                 for sx in (-1, 1) for sy in (-1, 1)))
    by = barra_y
    modos = (t(540 - 170, by + 92, 30, "FOTO", "#ffffff", 700, 2, "middle", extra="opacity:.6")
             + t(540, by + 92, 30, "VÍDEO", "#ffd54a", 800, 2, "middle")
             + t(540 + 170, by + 92, 30, "LENTO", "#ffffff", 700, 2, "middle", extra="opacity:.6"))
    zooms = "".join(
        f'<circle cx="{f(540 + dx)}" cy="{f(by - 54)}" r="{30 if z == zoom else 24}" fill="#0b1226" opacity="{.75 if z == zoom else .5}"/>'
        + t(540 + dx, by - 54 + (11 if z == zoom else 9), 30 if z == zoom else 24, z, "#ffd54a" if z == zoom else "#ffffff",
            800, 0, "middle") for dx, z in ((-80, ".5"), (0, "1x"), (80, "2")))
    barra = gi(id_barra, f'<rect x="-200" y="{f(by)}" width="1480" height="{f(2120 - by)}" fill="#05080f" opacity=".82"/>'
                         f'<rect x="-200" y="{f(by)}" width="1480" height="4" fill="#ffffff" opacity=".18"/>'
                         + modos
                         + f'<circle cx="540" cy="{f(by + 230)}" r="74" fill="none" stroke="#ffffff" stroke-width="10"/>'
                           f'<rect x="508" y="{f(by + 198)}" width="64" height="64" rx="14" fill="#ff3b30"/>'
                         + f'<rect x="150" y="{f(by + 186)}" width="92" height="92" rx="18" fill="#2a3352" stroke="#ffffff" '
                           f'stroke-width="4" opacity=".9"/>'
                         + f'<circle cx="884" cy="{f(by + 232)}" r="46" fill="#2a3352" opacity=".9"/>'
                           f'<path d="M864 {f(by + 220)} a22 22 0 1 1 -2 22 m2 -22 l-10 -2 m10 2 l2 -10" fill="none" '
                           f'stroke="#ffffff" stroke-width="6" stroke-linecap="round"/>')
    return esq + fc + rec + zooms + barra


@bloque("objetos", "publicar, botón de publicar, subir vídeo, subida, compartir en redes, redes sociales, colgar, difundir",
        "publish button, upload, uploading, post, share on social media, social network",
        lambda: boton_publicar(540, 1000, 620, "pub", "subida", "vistas", vistas="12.400"), origen="k16")
def boton_publicar(cx: float, cy: float, w: float = 620, ident=None, id_barra=None, id_vistas=None,
                   texto: str = "PUBLICAR", vistas: str = "", color=ORO, tinta="#0b1226", id_rojo=None) -> str:
    """Botón de publicar de una red genérica (k16): pastilla del color `color` con «PUBLICAR» y una flecha de subida,
    debajo la barra de subida (vacía, gris; la llena `id_barra` → `subraya` en su `dur`) y, si `vistas`, el contador
    de vistas con un ojo (`id_vistas` en el <text> → `cuenta`). Centrado en (cx, cy); alto ~220 con vistas.
    Ids: `ident` (el botón) → `pop`, `late`; `id_rojo` → la misma barra en rojo, oculta (→ `enciende`: la subida que
    «pone en peligro»)."""
    h = 118
    x0 = cx - w / 2
    flecha = (f'<path d="M{f(x0 + 70)} {f(cy + 22)} v-44 m-20 20 l20 -20 l20 20" fill="none" stroke="{tinta}" '
              f'stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/>')
    boton = gi(ident, f'<g filter="url(#sombra2)"><rect x="{f(x0)}" y="{f(cy - h / 2)}" width="{f(w)}" height="{f(h)}" '
                      f'rx="{f(h / 2)}" fill="{color}"/></g>' + flecha
               + t(cx + 30, cy + 20, ajusta(texto, 58, w - 170, 800, 3), esc(texto), tinta, 800, 3, "middle"))
    by = cy + h / 2 + 46
    barra = (f'<rect x="{f(x0)}" y="{f(by)}" width="{f(w)}" height="16" rx="8" fill="#ffffff" opacity=".22"/>'
             + gi(id_barra, f'<rect x="{f(x0)}" y="{f(by)}" width="{f(w)}" height="16" rx="8" fill="#ffffff"/>')
             + (gi(id_rojo, f'<rect x="{f(x0)}" y="{f(by)}" width="{f(w)}" height="16" rx="8" fill="#ff3b30"/>',
                   'opacity="0"') if id_rojo else ""))
    ojo = ""
    if vistas:
        oy = by + 84
        ojo = (f'<path d="M{f(x0 + 4)} {f(oy - 14)} q30 -30 60 0 q-30 30 -60 0 z" fill="none" stroke="#ffffff" stroke-width="6"/>'
               f'<circle cx="{f(x0 + 34)}" cy="{f(oy - 14)}" r="9" fill="#ffffff"/>'
               + t(x0 + 84, oy, 46, esc(vistas), "#ffffff", 800, 0, ident=id_vistas)
               + t(x0 + w, oy, 34, "vistas", "#ffffff", 600, 1, "end", extra="opacity:.7"))
    return boton + barra + ojo


# ------------------------------------------------------------------------------------------------ subasta (f30)
@bloque("objetos", "mazo de subasta, martillo, mazo, adjudicado, subasta, juez, martillazo",
        "auction gavel, gavel, hammer, sold, auction, judge",
        lambda: mazo_subasta(560, 940, 3.0), origen="f30")
def mazo_subasta(px: float, py: float, s: float = 1.0, ident=None) -> str:
    """Mazo de madera del subastador (f30), EN ALTO, con la mano en (px, py) y la cabeza arriba a la izquierda.
    Lleva una caja invisible centrada en la mano, así que `mueve` con `giro` lo hace girar sobre la mano: giro -35 =
    el golpe (la cabeza baja ~40 px a escala 1), +35 = lo vuelve a subir. Para el golpe y la vuelta, anida dos o tres <g> con id (cada efecto, el suyo)."""
    ang = math.degrees(math.atan2(-26, -62))
    k = (f'<rect x="-95" y="-60" width="190" height="120" fill="#000" opacity="0"/>'
         f'<path d="M0 0 L-62 -26" stroke="#7a4a26" stroke-width="10" stroke-linecap="round"/>'
         f'<path d="M0 0 L-62 -26" stroke="#b07a45" stroke-width="4" stroke-linecap="round"/>'
         f'<g transform="translate(-62 -26) rotate({ang:.1f})">'
         f'<rect x="-15" y="-30" width="30" height="60" rx="9" fill="#9a5f30" stroke="{TINTA}" stroke-width="4"/>'
         f'<rect x="-15" y="-30" width="30" height="11" rx="5" fill="#e2b85a" stroke="{TINTA}" stroke-width="3"/>'
         f'<rect x="-15" y="19" width="30" height="11" rx="5" fill="#e2b85a" stroke="{TINTA}" stroke-width="3"/></g>')
    return gi(ident, en(px, py, s, k))
