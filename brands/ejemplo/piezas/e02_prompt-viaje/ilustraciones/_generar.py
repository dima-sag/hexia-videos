"""Ilustraciones de e02_prompt-viaje (explica, estilo noche): el mundo es DENTRO del chat de una IA, en un móvil gigante.
Pip a la izquierda (x 200) salvo en e3-e4, que cruza a la derecha (x 800); su hueco (330 x 480 sobre y=1430) queda libre.
"""
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(RAIZ))
from engine.production import bloques as B  # noqa: E402

AQUI = Path(__file__).resolve().parent
NAR, TIN, GRIS, BLANCO, ROJO, VERDE = "#ffb347", "#1b1b22", "#8a8f99", "#ffffff", "#e2574c", "#2e9e6b"
PANT = "#f3f1ec"


def movil():
    """El móvil gigante con la cabecera del chat (igual en todas las escenas: el mundo sigue)."""
    return (f'<rect x="70" y="380" width="940" height="1700" rx="72" fill="#0d0f13" stroke="#3a3f4a" stroke-width="6"/>'
            f'<rect x="100" y="410" width="880" height="1650" rx="50" fill="{PANT}"/>'
            f'<rect x="100" y="410" width="880" height="96" rx="50" fill="#e7e3da"/>'
            f'<rect x="100" y="470" width="880" height="36" fill="#e7e3da"/>'
            f'<circle cx="170" cy="458" r="30" fill="{NAR}"/>'
            + B.t(170, 471, 30, "IA", TIN, 900, 0, "middle")
            + B.t(218, 472, 38, "Asistente IA", TIN, 800, -1))


def burbuja_usuario(y, lineas, ident, tam=40):
    w = max(B.ancho(l, tam, 700) for l in lineas) + 64
    h = 30 + len(lineas) * (tam + 14) + 10
    x = 940 - w
    txt = "".join(B.t(x + 32, y + 26 + (i + 1) * (tam + 8), tam, B.esc(l), TIN, 700, -0.5) for i, l in enumerate(lineas))
    return B.g(ident, f'<rect x="{x:.0f}" y="{y}" width="{w:.0f}" height="{h}" rx="30" fill="{NAR}"/>' + txt), h


def burbuja_ia(y, filas, ident, w=640, tam=40, paso=64, pref="f"):
    """Burbuja de la IA con filas (hora, texto); cada fila es un grupo {pref}{k} para animarla."""
    h = 40 + len(filas) * paso
    cuerpo = f'<rect x="130" y="{y}" width="{w}" height="{h}" rx="30" fill="{BLANCO}" stroke="#dcd6ca" stroke-width="3"/>'
    for k, (hora, txt) in enumerate(filas):
        yy = y + 30 + (k + 1) * paso - 18
        cuerpo += B.g(f"{pref}{k}", B.t(165, yy, tam, hora, GRIS, 700, 0) + B.t(305, yy, tam, B.esc(txt), TIN, 800, -0.5))
    return B.g(ident, cuerpo), h


def museo(cx, base, ident="museo"):
    """Fachada de museo (frontón, 4 columnas, puerta cerrada)."""
    w = 440
    x0 = cx - w / 2
    s = f'<path d="M{x0 - 20} {base - 300} L{cx} {base - 400} L{x0 + w + 20} {base - 300} Z" fill="#d9d2c3" stroke="{TIN}" stroke-width="6" stroke-linejoin="round"/>'
    s += f'<rect x="{x0}" y="{base - 300}" width="{w}" height="26" fill="#cfc6b4" stroke="{TIN}" stroke-width="6"/>'
    for i in range(4):
        xc = x0 + 30 + i * (w - 60) / 3
        s += f'<rect x="{xc - 22}" y="{base - 274}" width="44" height="244" fill="#ebe5d8" stroke="{TIN}" stroke-width="5"/>'
    s += f'<rect x="{x0 - 30}" y="{base - 30}" width="{w + 60}" height="30" fill="#cfc6b4" stroke="{TIN}" stroke-width="6"/>'
    s += f'<rect x="{cx - 50}" y="{base - 170}" width="100" height="140" fill="#6b5a45" stroke="{TIN}" stroke-width="5"/>'
    return B.g(ident, s)


def cartel_cerrado(cx, cy, ident="cerrado"):
    return B.g(ident, B.sello(cx, cy, "CERRADO", color=ROJO, tam=74, giro=-8))


def dots(ident="puntos"):
    """«Escribiendo…» de la IA: tres puntos que flotan (algo se mueve siempre)."""
    return B.g(ident, "".join(f'<circle cx="{170 + i * 34}" cy="0" r="11" fill="{GRIS}"/>' for i in range(3)))


def chat_gancho(sello=True):
    """Escena 1 (y la última, para el bucle): pides el viaje y la IA te da un plan con un museo."""
    ub, h = burbuja_usuario(540, ["Organízame el viaje"], "u1", 44)
    ia, h2 = burbuja_ia(540 + h + 30, [("09:00", "Desayuno"), ("10:00", "Museo"), ("13:00", "Comida"), ("16:00", "Paseo")], "ia1", pref="g")
    return (B.DEFS + movil() + ub + ia
            + f'<g transform="translate(0 {540 + h + 30 + h2 + 50})">{dots()}</g>'
            + museo(675, 1400) + (cartel_cerrado(675, 1170) if sello else ""))


escenas = {}
escenas["e1"] = chat_gancho()

# Escena 2: una frase sola → la IA rellena a ciegas
ub, h = burbuja_usuario(540, ["Organízame el viaje"], "u1", 44)
ia, h2 = burbuja_ia(540 + h + 30, [("¿?:¿?", "¿Museo?"), ("¿?:¿?", "¿Comida?"), ("¿?:¿?", "¿Paseo?"), ("¿?:¿?", "¿Hotel?")], "ia2", pref="q")
x_sub = 940 - (B.ancho("Organízame el viaje", 44, 700) + 64) + 32
escenas["e2"] = (B.DEFS + movil() + ub + B.subrayado(x_sub, 540 + h + 4, B.ancho("Organízame el viaje", 44, 700), "sub1", NAR, 10)
                 + ia
                 + "".join(B.g(f"int{i}", B.t(x, y, tam, "?", NAR, 900, 0, "middle", contorno=(TIN, 10)))
                           for i, (x, y, tam) in enumerate([(560, 1300, 230), (730, 1220, 300), (880, 1340, 190)])))

# Escena 3: los 6 datos del prompt (Pip a la derecha)
filas = ["Destino y fechas", "Cuántos sois", "Presupuesto al día", "Dónde dormís", "Cómo os movéis", "Qué os gusta"]
card = (f'<rect x="130" y="530" width="800" height="490" rx="34" fill="{BLANCO}" stroke="{NAR}" stroke-width="5"/>'
        + B.antetitulo(170, 590, "TU PROMPT DE VIAJE", 32, NAR))
for k, f in enumerate(filas):
    y = 655 + k * 62
    card += B.g(f"d{k}", f'<circle cx="190" cy="{y - 14}" r="24" fill="{NAR}"/>' + B.t(190, y - 2, 32, str(k + 1), TIN, 900, 0, "middle")
                + B.t(235, y, 42, B.esc(f), TIN, 800, -0.5))
escenas["e3"] = (B.DEFS + movil() + card
                 + B.t(150, 1340, 300, "6", NAR, 900, -4, ident="seis", contorno=(TIN, 14))
                 + B.t(345, 1250, 80, "DATOS", TIN, 900, 2)
                 + B.t(345, 1335, 52, "y la IA", GRIS, 800, 0) + B.t(345, 1395, 52, "no adivina", GRIS, 800, 0))

# Escena 4: agrupar por barrios (mapa)
mapa = (f'<rect x="130" y="530" width="800" height="440" rx="34" fill="#e3ecd9" stroke="#c9d6bb" stroke-width="4"/>'
        f'<path id="rio" d="M130 800 C 300 760, 420 880, 600 830 S 860 760, 930 790" fill="none" stroke="#8fc1e3" stroke-width="26" stroke-dasharray="40 18"/>'
        f'<path d="M300 530 L330 970 M130 660 L930 690 M640 530 L600 970" stroke="#ffffff" stroke-width="16" fill="none"/>')
# puntos dispersos y a dónde van (tres barrios)
pts = [(200, 600), (860, 920), (520, 900), (780, 580), (250, 930), (700, 760), (430, 610), (880, 700), (360, 760)]
dest = [(250, 640), (780, 870), (600, 880), (800, 630), (300, 690), (700, 870), (210, 600), (850, 590), (240, 720)]
col = [NAR, "#4c6ef5", "#4c6ef5", "#d6336c", NAR, "#4c6ef5", NAR, "#d6336c", NAR]
zig = "M" + " L".join(f"{x} {y}" for x, y in pts)
mapa += f'<path id="zig" d="{zig}" fill="none" stroke="{ROJO}" stroke-width="8" stroke-dasharray="18 12" stroke-linecap="round"/>'
for k, ((x, y), c) in enumerate(zip(pts, col)):
    mapa += B.g(f"p{k}", f'<circle cx="{x}" cy="{y}" r="22" fill="{c}" stroke="#fff" stroke-width="5"/>')
mapa += (B.g("b0", f'<circle cx="250" cy="660" r="105" fill="none" stroke="{NAR}" stroke-width="8"/>')
         + B.g("b1", f'<circle cx="700" cy="870" r="115" fill="none" stroke="#4c6ef5" stroke-width="8"/>')
         + B.g("b2", f'<circle cx="825" cy="610" r="80" fill="none" stroke="#d6336c" stroke-width="8"/>'))
escenas["e4"] = (B.DEFS + movil() + mapa
                 + B.t(150, 1170, 96, "POR", TIN, 900, -2) + B.t(150, 1280, 96, "BARRIOS", NAR, 900, -2, contorno=(TIN, 8))
                 + B.subrayado(150, 1305, B.ancho("BARRIOS", 96, 900, -2), "sub4", NAR, 12)
                 + B.t(150, 1385, 44, "sin cruzar la ciudad", GRIS, 800, -0.5))

# Escena 5: la frase clave (marca lo que no ha podido comprobar) y el aviso
ub, h = burbuja_usuario(530, ["Marca lo que no hayas", "podido comprobar"], "u5", 44)
ia, h2 = burbuja_ia(530 + h + 30, [("10:00", "Museo"), ("13:00", "Restaurante"), ("16:00", "Mirador")], "ia5", w=780, pref="r")
y_ia = 530 + h + 30
tags = "".join(B.g(f"tag{i}", f'<circle cx="{620}" cy="{y_ia + 30 + (k + 1) * 64 - 32}" r="20" fill="{NAR}"/>'
                   + B.t(620, y_ia + 30 + (k + 1) * 64 - 20, 30, "!", TIN, 900, 0, "middle")
                   + B.t(652, y_ia + 30 + (k + 1) * 64 - 20, 30, "SIN COMPROBAR", "#c2410c", 900, 1))
               for i, k in enumerate([0, 2]))
tri = (f'<path d="M675 1020 L860 1340 L490 1340 Z" fill="{NAR}" stroke="{TIN}" stroke-width="10" stroke-linejoin="round"/>'
       + B.t(675, 1300, 220, "!", TIN, 900, 0, "middle"))
escenas["e5"] = B.DEFS + movil() + ub + ia + tags + B.g("aviso", tri) + B.t(675, 1405, 46, "Compruébalo", TIN, 900, -0.5, "middle", ident="compru")

# Escena 6: la web oficial de cada sitio
web = (f'<rect x="130" y="530" width="800" height="420" rx="30" fill="{BLANCO}" stroke="#dcd6ca" stroke-width="3"/>'
       f'<rect x="160" y="560" width="740" height="70" rx="35" fill="#ece8df"/>'
       + B.candado(205, 595, 0.45)
       + B.t(240, 609, 36, "web oficial del museo", TIN, 700, -0.5)
       + B.t(170, 705, 54, "Horario", TIN, 900, -1)
       + B.g("h0", B.t(170, 775, 44, "Lunes", GRIS, 800, 0) + B.t(860, 775, 44, "Cerrado", ROJO, 900, 0, "end"))
       + B.g("h1", B.t(170, 840, 44, "Festivos", GRIS, 800, 0) + B.t(860, 840, 44, "Consultar", TIN, 900, 0, "end"))
       + f'<path d="M170 870 H860" stroke="#e5e0d6" stroke-width="4"/>'
       + B.g("h2", B.t(170, 920, 44, "Entradas", GRIS, 800, 0) + B.t(860, 920, 44, "Precio real", VERDE, 900, 0, "end")))
avion = "<g transform=\"translate(560 1260)\">" + B.g("avion", f'<path d="M0 0 L120 -50 L70 40 L50 10 Z" fill="{NAR}" stroke="{TIN}" stroke-width="6" stroke-linejoin="round"/>'
               f'<path d="M50 10 L120 -50" stroke="{TIN}" stroke-width="5"/>') + "</g>"
escenas["e6"] = (B.DEFS + movil() + web + B.check(830, 690, 40, "ok6") + avion
                 + B.t(700, 1360, 46, "al que organiza", TIN, 800, -0.5, "middle", ident="org"))

# Escena 7: vuelve al gancho (bucle: último fotograma = primero)
escenas["e7"] = chat_gancho(sello=False)

B.guardar(AQUI, escenas, limpiar=True)
