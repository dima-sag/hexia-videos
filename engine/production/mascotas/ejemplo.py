"""Pip, la mascota de EJEMPLO del motor, en 2.5D: una bola de vinilo turquesa con antena de bombilla, patitas y brazos
de goma con guantes. Comenta el vídeo desde una esquina (presentador). Sirve de plantilla: copia ejemplo.py +
ejemplo.js con el nombre de tu muñeco y cambia el dibujo (MASCOTAS.md explica el contrato y el proceso).

Cómo está hecho (2.5D sobre las primitivas de rig.js):
  - Volumen: degradados radiales con la luz arriba a la izquierda, luz de rebote abajo, brillo especular, oclusión
    ambiental donde el cuerpo toca las patas y contorno oscuro. La cara (ojos, boca, mofletes, barriga, antena) se
    proyecta sobre la esfera: al girar (`giro`, mirar a un lado, negar) se desliza por la superficie y se estrecha.
  - Brazos y patas con IK de 2 segmentos (`rigSolveIK2`) y malla ahusada (`rigTaperedLimb`): relleno, sombra, luz de
    borde y contorno. Guantes blancos con puño amarillo (el color de la bombilla).
  - Muelles deterministas horneados (`bakeMascota`, que capa.py detecta solo): antena que rebota, manos con inercia,
    giro, aplastamiento al saltar y boca suavizada que se abre más cuanto más fuerte suena la voz (energía RMS).
  - Sin borde blanco de pegatina: una sombra ligera (`feDropShadow`) separa el muñeco del fondo y pinta mucho más
    rápido. Nada de innerHTML por fotograma salvo al cambiar de gesto de mano.

Contrato de capa.py: `svg(clase, **pagina)` da el muñeco (un <g> con sus <defs>, suelo en 0,0) y `js()` el código
que lo mueve: rig.js (lo común) + ejemplo.js (crearMascota, EXPR, NEUTRO, bakeMascota).
"""
from __future__ import annotations

import math
from pathlib import Path

AQUI = Path(__file__).parent
OUT = "#1d1b2e"

# Sonido de cada gesto (biblioteca brands/_shared/sfx; se suman a los comunes de mascotas/comun.py). Regla: ningún
# gesto mudo; uno nuevo en EXPR lleva su sonido aquí (y en scripts/generar_sfx.py si no existe).
SONIDOS = {"pensativo": "duda", "miedo": "tiembla", "enfado": "enfado", "asco": "asco", "triste": "trombon",
           "llora": "llanto", "risa": "boing", "senala": "entra", "senalaArriba": "entra", "senalaIzq": "entra",
           "senalaArribaIzq": "entra", "lupa": "lupa", "nono": "error", "niega": "error", "asiente": "correcto",
           "pulgar": "correcto", "veredicto": "veredicto", "susurra": "sigilo", "movil": "notificacion",
           "dolares": "kaching", "euros": "kaching", "saluda": "saludo", "encoge": "encoge",
           # gesto propio de Pip: la antena capta señal
           "senal": "notif_alerta"}
SIN_SONIDO = {"neutro", "mira", "contento"}

# la esfera: centro y radio (el JS usa los mismos números: PP_CY, PP_R)
CY, R = -245, 170


def js() -> str:
    return (AQUI / "rig.js").read_text(encoding="utf-8") + "\n" + (AQUI / "ejemplo.js").read_text(encoding="utf-8")


def _estrella(r: float) -> str:
    pts = [(r if i % 2 == 0 else r * 0.45, -math.pi / 2 + i * math.pi / 5) for i in range(10)]
    return "M" + " L".join(f"{rr * math.cos(a):.1f},{rr * math.sin(a):.1f}" for rr, a in pts) + " Z"


def _defs(p: str) -> str:
    """Degradados, filtro y recortes. Los ids llevan el prefijo `p`; rigAislarDefs los hace únicos por instancia."""
    from engine.production.mascotas import navidad_defs
    rad = lambda i, cx, cy, r, stops, fx="", fy="": (  # noqa: E731
        f'<radialGradient id="{p}{i}" cx="{cx}" cy="{cy}" r="{r}"' + (f' fx="{fx}" fy="{fy}"' if fx else "") + ">"
        + "".join(f'<stop offset="{o}" stop-color="{c}"' + (f' stop-opacity="{a}"' if a is not None else "") + "/>"
                  for o, c, a in stops) + "</radialGradient>")
    lin = lambda i, stops, x1="15%", y1="0%", x2="85%", y2="100%": (  # noqa: E731
        f'<linearGradient id="{p}{i}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}">'
        + "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in stops) + "</linearGradient>")
    return "<defs>" + "".join([
        # separación del fondo sin borde de pegatina
        f'<filter id="{p}sep" x="-18%" y="-18%" width="136%" height="136%">'
        f'<feDropShadow dx="0" dy="5" stdDeviation="4.5" flood-color="#0a0b12" flood-opacity="0.32"/></filter>',
        rad("sh-suelo", "50%", "50%", "50%", [("0%", "#07080d", .5), ("60%", "#07080d", .2), ("100%", "#07080d", 0)]),
        rad("sh-pie", "50%", "50%", "50%", [("0%", "#07080d", .7), ("70%", "#07080d", .2), ("100%", "#07080d", 0)]),
        rad("ao", "50%", "50%", "50%", [("0%", "#06231f", .6), ("65%", "#06231f", .2), ("100%", "#06231f", 0)]),
        # vinilo turquesa: luz arriba a la izquierda
        rad("g-piel", "38%", "30%", "75%", [("0%", "#a8f5e8", None), ("28%", "#5fdcc9", None), ("62%", "#36b9a7", None),
                                            ("88%", "#228a7d", None), ("100%", "#176a61", None)], "30%", "20%"),
        rad("g-barriga", "45%", "30%", "70%", [("0%", "#fbfffe", None), ("55%", "#d6f6ef", None), ("100%", "#9edccf", None)]),
        rad("g-rebote", "50%", "100%", "60%", [("0%", "#b9fff2", .55), ("100%", "#b9fff2", 0)]),
        rad("g-rojo", "38%", "30%", "75%", [("0%", "#ffc4b8", None), ("28%", "#ff7d69", None), ("62%", "#e0483a", None),
                                            ("88%", "#a92b21", None), ("100%", "#7d1c15", None)], "30%", "20%"),
        rad("g-mejilla", "50%", "50%", "50%", [("0%", "#ff8a7a", .8), ("60%", "#ff8a7a", .3), ("100%", "#ff8a7a", 0)]),
        lin("g-parpado", [("0%", "#6fe2d0"), ("100%", "#2fae9d")], "0%", "0%", "0%", "100%"),
        lin("g-brazo", [("0%", "#7de6d6"), ("45%", "#3fc1ae"), ("100%", "#1d7f73")]),
        rad("g-pie", "35%", "25%", "80%", [("0%", "#4cc2b0", None), ("55%", "#23897d", None), ("100%", "#10514a", None)]),
        rad("g-guante", "34%", "26%", "80%", [("0%", "#ffffff", None), ("60%", "#eef1f7", None), ("100%", "#b9c1d3", None)]),
        lin("g-puno", [("0%", "#fff2a8"), ("50%", "#ffd84a"), ("100%", "#c99410")], "0%", "0%", "0%", "100%"),
        rad("g-bombilla", "36%", "30%", "70%", [("0%", "#fffdf0", None), ("35%", "#ffe066", None), ("80%", "#f0b000", None),
                                                ("100%", "#a87400", None)]),
        rad("g-bombilla-roja", "36%", "30%", "70%", [("0%", "#ffe1dc", None), ("40%", "#ff6f61", None),
                                                     ("100%", "#a3201a", None)]),
        rad("g-halo", "50%", "50%", "50%", [("0%", "#fff6b0", .95), ("45%", "#ffe066", .45), ("100%", "#ffe066", 0)]),
        lin("g-tallo", [("0%", "#2c3a4a"), ("50%", "#4f6378"), ("100%", "#1d2633")], "0%", "0%", "100%", "0%"),
        rad("g-zocalo", "40%", "30%", "70%", [("0%", "#8a9bb0", None), ("60%", "#4f6378", None), ("100%", "#26303e", None)]),
        rad("g-esclera", "42%", "40%", "65%", [("0%", "#ffffff", None), ("75%", "#f6f7fb", None), ("100%", "#d3d7e3", None)]),
        rad("g-iris", "40%", "32%", "68%", [("0%", "#b4a6ff", None), ("45%", "#6a55d6", None), ("85%", "#35277e", None),
                                            ("100%", "#1d1546", None)]),
        rad("g-boca", "50%", "30%", "75%", [("0%", "#7a1f3a", None), ("60%", "#4a0f23", None), ("100%", "#22050f", None)]),
        rad("g-lengua", "45%", "30%", "70%", [("0%", "#ffa5b0", None), ("60%", "#ec6577", None), ("100%", "#b8394c", None)]),
        rad("g-gota", "35%", "30%", "70%", [("0%", "#e6f7ff", None), ("50%", "#8fd3ff", None), ("100%", "#3c98d8", None)]),
        rad("g-vapor", "35%", "30%", "75%", [("0%", "#ffffff", None), ("75%", "#f5f7fb", None), ("100%", "#d9dfe9", None)]),
        lin("g-oro", [("0%", "#fff6b8"), ("45%", "#ffd84a"), ("100%", "#e0960c")]),
        lin("g-alerta", [("0%", "#ffe680"), ("55%", "#ffb21e"), ("100%", "#e46a00")], "0%", "0%", "0%", "100%"),
        lin("g-pantalla", [("0%", "#a6dcff"), ("100%", "#3f8fe0")], "0%", "0%", "0%", "100%"),
        f'<radialGradient id="{p}g-cristal" cx="35%" cy="30%" r="70%"><stop offset="0%" stop-color="#ffffff" '
        f'stop-opacity=".8"/><stop offset="100%" stop-color="#9fd4ff" stop-opacity=".35"/></radialGradient>',
        # recortes (los de ojos y boca los mueve el JS)
        f'<clipPath id="{p}clip-esfera"><circle cx="0" cy="{CY}" r="{R - 1}"/></clipPath>',
        f'<clipPath id="{p}clip-ojoL"><ellipse class="pp-ojoL-clip" cx="-56" cy="-289" rx="36" ry="41"/></clipPath>',
        f'<clipPath id="{p}clip-ojoR"><ellipse class="pp-ojoR-clip" cx="56" cy="-289" rx="36" ry="41"/></clipPath>',
        f'<clipPath id="{p}clip-rojo"><path class="pp-rojo-nivel" d="M-200,0 L200,0 L200,1 L-200,1 Z"/></clipPath>',
        f'<clipPath id="{p}clip-boca"><path class="pp-boca-clip" d="M-24,0 Q0,10 24,0 Z"/></clipPath>',
        navidad_defs(p),
    ]) + "</defs>"


def _ojo(lado: str, p: str) -> str:
    """Ojo preconstruido: el JS solo cambia atributos (abierto, cerrado en arco o en X, con €/$)."""
    return f"""<g class="pp-ojo{lado}">
  <g class="pp-ojo-abierto">
    <ellipse class="pp-ojo-esclera" fill="url(#{p}g-esclera)"/>
    <g clip-path="url(#{p}clip-ojo{lado})">
      <ellipse class="pp-ojo-sombra" fill="#1d2a40" opacity="0.16"/>
      <g class="pp-ojo-pupila-g">
        <ellipse class="pp-ojo-iris" fill="url(#{p}g-iris)"/>
        <ellipse class="pp-ojo-pupila" fill="#0d0b16"/>
        <ellipse class="pp-ojo-brillo1" fill="#ffffff"/>
        <circle class="pp-ojo-brillo2" fill="#ffffff" opacity="0.85"/>
      </g>
      <text class="pp-ojo-moneda" text-anchor="middle" font-family="Inter, sans-serif" font-weight="900"
            fill="#1f8a55" stroke="#0f4f30" stroke-width="1.5" style="display:none">€</text>
      <path class="pp-ojo-parp-sup" fill="url(#{p}g-parpado)" style="display:none"/>
      <path class="pp-ojo-parp-inf" fill="url(#{p}g-parpado)" style="display:none"/>
    </g>
    <path class="pp-ojo-linea-sup" fill="none" stroke="{OUT}" stroke-width="4" stroke-linecap="round" style="display:none"/>
    <ellipse class="pp-ojo-contorno" fill="none" stroke="{OUT}" stroke-width="4.5"/>
  </g>
  <path class="pp-ojo-arco" fill="none" stroke="{OUT}" stroke-width="9" stroke-linecap="round" style="display:none"/>
  <path class="pp-ojo-x" fill="none" stroke="{OUT}" stroke-width="10" stroke-linecap="round" style="display:none"/>
</g>"""


def _brazo(lado: str, p: str) -> str:
    return (f'<g class="pp-brazo{lado}">'
            f'<path class="pp-mb-relleno" fill="url(#{p}g-brazo)"/>'
            f'<path class="pp-mb-sombra" fill="#0c3d37" opacity="0.28"/>'
            f'<path class="pp-mb-luz" fill="none" stroke="#d2fff7" stroke-width="4" stroke-linecap="round" opacity="0.5"/>'
            f'<path class="pp-mb-contorno" fill="none" stroke="{OUT}" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<circle class="pp-mb-hombro" fill="url(#{p}g-brazo)"/>'
            f'<g class="pp-mano" stroke="{OUT}" stroke-width="3.5" stroke-linejoin="round" stroke-linecap="round"></g>'
            f'</g>')


def _pata(lado: str, p: str) -> str:
    s = -1 if lado == "L" else 1
    return (f'<g class="pp-pata{lado}">'
            f'<path class="pp-mb-relleno" fill="url(#{p}g-pie)"/>'
            f'<path class="pp-mb-sombra" fill="#06231f" opacity="0.3"/>'
            f'<path class="pp-mb-luz" fill="none" stroke="#bff7ec" stroke-width="3.5" stroke-linecap="round" opacity="0.4"/>'
            f'<path class="pp-mb-contorno" fill="none" stroke="{OUT}" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<g class="pp-pie">'
            f'<ellipse cx="{s * 12}" cy="0" rx="44" ry="20" fill="url(#{p}g-pie)" stroke="{OUT}" stroke-width="4.5"/>'
            f'<path d="M{s * 12 - 30},6 Q{s * 12},14 {s * 12 + 30},6" fill="none" stroke="#06231f" stroke-width="3" '
            f'stroke-linecap="round" opacity="0.35"/>'
            f'<ellipse cx="{s * 4}" cy="-8" rx="18" ry="5.5" fill="#bff7ec" opacity="0.45"/>'
            f'</g></g>')


def _esfera(p: str) -> str:
    """El cuerpo: bola de vinilo con barriga, rebote de luz, rubor (rojo), brillos y contorno."""
    return f"""<g class="pp-esfera">
  <circle cx="0" cy="{CY}" r="{R}" fill="url(#{p}g-piel)"/>
  <circle class="pp-rojo" cx="0" cy="{CY}" r="{R}" fill="url(#{p}g-rojo)" clip-path="url(#{p}clip-rojo)" opacity="0"/>
  <g clip-path="url(#{p}clip-esfera)">
    <ellipse class="pp-barriga" cx="0" cy="-143" rx="104" ry="60" fill="url(#{p}g-barriga)" opacity="0.95"/>
    <ellipse cx="0" cy="{CY + R}" rx="150" ry="70" fill="url(#{p}g-rebote)"/>
    <path d="M58,{CY - R + 18} C178,{CY - 90} 168,{CY + 120} 40,{CY + R - 6} L190,{CY + R} L190,{CY - R} Z" fill="#0b4a43" opacity="0.16"/>
  </g>
  <path d="M{-R + 26},{CY + 70} A{R - 10},{R - 10} 0 0 0 -40,{CY + R - 14}" fill="none" stroke="#d8fff8" stroke-width="7"
        stroke-linecap="round" opacity="0.38"/>
  <ellipse cx="-74" cy="-352" rx="44" ry="22" transform="rotate(-34 -74 -352)" fill="#ffffff" opacity="0.5"/>
  <circle cx="-26" cy="-384" r="8" fill="#ffffff" opacity="0.75"/>
  <circle cx="0" cy="{CY}" r="{R}" fill="none" stroke="{OUT}" stroke-width="6"/>
</g>"""


def _antena(p: str) -> str:
    """Antena con bombilla: el JS curva el tallo y la mueve con un muelle. Halo y rayos para `idea`, ondas para `senal`."""
    ondas = "".join(f'<g class="pp-onda" opacity="0"><path d="M-30,-22 Q-44,0 -30,22 M30,-22 Q44,0 30,22" fill="none" '
                    f'stroke="#ffe066" stroke-width="6" stroke-linecap="round"/></g>' for _ in range(3))
    rayos = "".join(f'<line x1="{38 * math.cos(a):.1f}" y1="{38 * math.sin(a):.1f}" x2="{56 * math.cos(a):.1f}" '
                    f'y2="{56 * math.sin(a):.1f}"/>' for a in (i * math.pi / 4 for i in range(8)))
    return f"""<g class="pp-antena">
  <path class="pp-tallo-borde" fill="none" stroke="{OUT}" stroke-width="15" stroke-linecap="round"/>
  <path class="pp-tallo" fill="none" stroke="url(#{p}g-tallo)" stroke-width="8.5" stroke-linecap="round"/>
  <path class="pp-tallo-luz" fill="none" stroke="#c7d6e6" stroke-width="2.2" stroke-linecap="round" opacity="0.7"/>
  <g class="pp-zocalo"><ellipse cx="0" cy="0" rx="24" ry="11" fill="url(#{p}g-zocalo)" stroke="{OUT}" stroke-width="4"/>
    <ellipse cx="-6" cy="-3" rx="9" ry="3" fill="#ffffff" opacity="0.45"/></g>
  <g class="pp-bombilla">
    <circle class="pp-halo" r="64" fill="url(#{p}g-halo)" opacity="0"/>
    <g class="pp-rayos" opacity="0" stroke="#ffd84a" stroke-width="7" stroke-linecap="round">{rayos}</g>
    {ondas}
    <circle r="22" fill="url(#{p}g-bombilla)" stroke="{OUT}" stroke-width="4.5"/>
    <circle class="pp-bombilla-roja" r="22" fill="url(#{p}g-bombilla-roja)" opacity="0"/>
    <circle r="22" fill="none" stroke="{OUT}" stroke-width="4.5"/>
    <ellipse cx="-7" cy="-9" rx="7" ry="4.5" transform="rotate(-30 -7 -9)" fill="#ffffff" opacity="0.9"/>
  </g>
</g>"""


def _cara(p: str) -> str:
    boca = f"""<g class="pp-boca">
    <ellipse class="pp-boca-menton" cx="0" cy="12" rx="18" ry="4" fill="#0b4a43" opacity="0.18"/>
    <path class="pp-boca-fondo" fill="url(#{p}g-boca)" opacity="0"/>
    <g clip-path="url(#{p}clip-boca)">
      <path class="pp-boca-dientes" fill="#fffdf8" opacity="0"/>
      <path class="pp-boca-sep" d="M-34,0 L34,0 M-15,-14 L-15,14 M0,-14 L0,14 M15,-14 L15,14" fill="none" stroke="{OUT}"
            stroke-width="2.5" opacity="0"/>
      <ellipse class="pp-boca-lengua" fill="url(#{p}g-lengua)" opacity="0"/>
    </g>
    <path class="pp-boca-trazo" fill="none" stroke="{OUT}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>
    <g class="pp-boca-fuera" opacity="0">
      <path d="M-11,4 Q-15,34 2,36 Q19,34 13,4 Z" fill="url(#{p}g-lengua)" stroke="{OUT}" stroke-width="3.5"/>
      <path d="M2,10 L2,26" stroke="#a63646" stroke-width="2.8" stroke-linecap="round"/>
    </g>
  </g>"""
    gota = '<path d="M0,0 C8,12 10,22 0,26 C-10,22 -8,12 0,0 Z" fill="url(#{p}g-gota)" stroke="{o}" stroke-width="3"/>'
    lagrimas = "".join(f'<g class="pp-lagrima">{gota.format(p=p, o=OUT)}</g>' for _ in range(4))
    return f"""<g class="pp-cara">
  <ellipse class="pp-mejillaL" rx="30" ry="17" fill="url(#{p}g-mejilla)" opacity="0.3"/>
  <ellipse class="pp-mejillaR" rx="30" ry="17" fill="url(#{p}g-mejilla)" opacity="0.3"/>
  {_ojo("L", p)}{_ojo("R", p)}
  <path class="pp-cejaL" fill="none" stroke="{OUT}" stroke-width="12" stroke-linecap="round"/>
  <path class="pp-cejaR" fill="none" stroke="{OUT}" stroke-width="12" stroke-linecap="round"/>
  <g class="pp-lagrimas" opacity="0">{lagrimas}</g>
  {boca}
</g>"""


def _efectos(p: str) -> str:
    vapor = "".join(f'<g class="pp-vapor" opacity="0" fill="url(#{p}g-vapor)" stroke="{OUT}" stroke-width="3">'
                    f'<circle cx="-12" cy="2" r="17"/><circle cx="10" cy="-8" r="21"/><circle cx="24" cy="8" r="14"/></g>'
                    for _ in range(3))
    estrellas = "".join(f'<path d="{_estrella(19)}" fill="url(#{p}g-oro)" stroke="{OUT}" stroke-width="3"/>'
                        for _ in range(3))
    excl = ('<path d="M{x},-62 L{x2},-62 L{x3},-14 L{x4},-14 Z" fill="url(#{p}g-alerta)" stroke="{o}" stroke-width="4" '
            'stroke-linejoin="round"/><circle cx="{c}" cy="4" r="9" fill="url(#{p}g-alerta)" stroke="{o}" stroke-width="4"/>')
    signos = "".join(excl.format(x=x, x2=x + 22, x3=x + 16, x4=x + 6, c=x + 11, p=p, o=OUT) for x in (-30, 6))
    return f"""<g class="pp-efectos">
  <g class="pp-signos" opacity="0">{signos}</g>
  <g class="pp-sudor" opacity="0"><path d="M0,-30 C12,-12 15,2 0,8 C-15,2 -12,-12 0,-30 Z" fill="url(#{p}g-gota)" stroke="{OUT}"
     stroke-width="3.5"/><ellipse cx="-4" cy="-6" rx="3" ry="6" fill="#ffffff" opacity="0.8"/></g>
  {vapor}
  <g class="pp-duda" opacity="0"><text x="0" y="0" text-anchor="middle" font-family="Georgia, serif" font-weight="900"
     font-size="118" fill="url(#{p}g-oro)" stroke="{OUT}" stroke-width="8" paint-order="stroke">?</text></g>
  <g class="pp-estrellas" opacity="0">{estrellas}</g>
  <path class="pp-brillo" opacity="0" d="M0,-28 Q5,-5 28,0 Q5,5 0,28 Q-5,5 -28,0 Q-5,-5 0,-28 Z" fill="#fff6c2"
        stroke="{OUT}" stroke-width="3"/>
</g>"""


def svg(clase: str = "mascota", prefijo: str = "pp-", **_pagina) -> str:
    """El muñeco, suelo en (0, 0). `_pagina` no aplica (es para muñecos con algo que enseñar): se acepta por contrato."""
    from engine.production.mascotas import navidad_gorro
    p = prefijo
    return f"""<g class="{clase}">
{_defs(p)}
<g class="pp-mundo">
  <ellipse class="pp-sombra" cx="0" cy="6" rx="165" ry="22" fill="url(#{p}sh-suelo)"/>
  <ellipse class="pp-sombra-pieL" cx="-70" cy="3" rx="50" ry="10" fill="url(#{p}sh-pie)"/>
  <ellipse class="pp-sombra-pieR" cx="70" cy="3" rx="50" ry="10" fill="url(#{p}sh-pie)"/>
  <g class="pp-root" filter="url(#{p}sep)">
    {_pata("L", p)}{_pata("R", p)}
    <g class="pp-cuerpo">
      <ellipse class="pp-ao" cx="0" cy="-84" rx="110" ry="22" fill="url(#{p}ao)"/>
      <g class="pp-brazos-detras"></g>
      {_esfera(p)}
      <g class="pp-cabeza">
        <g class="pp-gorro">{navidad_gorro(p, -60, -380, 0.92, -24)}</g>
        {_antena(p)}
        {_cara(p)}
      </g>
      <g class="pp-brazos-delante">{_brazo("L", p)}{_brazo("R", p)}</g>
      {_efectos(p)}
    </g>
  </g>
</g>
</g>"""
