"""Formato ELIGE UNO: 4 destinos con fotos top, una sola elección, comentan el número.

Hereda la idea del quiz que más alcance ha dado a la cuenta (vuelos ilimitados: 20.441
vistas, visto entero; ese es `formats/quiz.py`, con fondo de stock). Este va con fotos
reales de calidad y el motor `escenas`. ~12-14 s en una sola escena:
  - fotograma 0: cuadrícula 2x2 a sangre con las 4 fotos, número y nombre en cada una,
    y el titular cruzando el centro ("7 DÍAS GRATIS · ELIGE SOLO UNO");
  - cada opción sale de su hueco a pantalla completa cuando la voz la nombra (las
    fotos son 9:16 igual que los huecos, así que solo cambia la escala);
  - al final todas vuelven a la cuadrícula con "¿Cuál eliges? Comenta 1, 2, 3 o 4" y
    el último fotograma se funde con el primero (loop: el zoom de las fotos es
    periódico, así que al volver todo está donde empezó).

Fotos: Wikimedia Commons (Featured/Quality, ver `fotos_commons`), fijadas en el spec
por nombre de archivo, con foco para el recorte vertical. Crédito en la descripción.

Spec (YAML, `<id>.elige.yaml`):
    id, tema, titulo, firma
    gancho: {lineas: ["7 DÍAS GRATIS", "ELIGE SOLO *UNO*"]}
    cierre: {lineas: ["¿Cuál eliges?", "Comenta 1, 2, 3 o 4 👇"]}
    opciones: [{nombre, cc, detalle, foto: "File:…", foco: [x, y], texto_y (px, opcional), autor (opcional)}]  # 4
    video: {voces: {gancho, opciones: [4], cierre}, loop: true, modelo/ajustes/velocidad}
    caption_linea1, pregunta, hashtags, musica
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import yaml

from engine.core.paths import repo_root, salida_pieza
from engine.production import escenas as es
from engine.production import fotos_commons as fc
from engine.production.formats.infografia_temas import tema_de
from engine.production.html_render import esc_html

POS = [(0, 0), (540, 0), (0, 960), (540, 960)]
HUECO = 3  # px de separación entre fotos en la cuadrícula


def _resalta(txt: str) -> str:
    return re.sub(r"[*](.+?)[*]", lambda m: f"<em>{m.group(1)}</em>", esc_html(txt))


def html_escena(spec: dict, t: dict, fotos: list[str], tiempos: dict[str, Any], total: float) -> str:
    ops = spec["opciones"]
    teselas = "".join(
        f'<div class="tile" id="t{k}"><div class="foto"><img src="{fotos[k]}"></div><div class="velo"></div>'
        f'<div class="lab"><div class="num brico">{k + 1}</div>'
        f'<div class="nom brico"><img class="flag" src="{es.bandera_src(o["cc"])}">{esc_html(o["nombre"].upper())}</div>'
        f'<div class="det">{esc_html(o.get("detalle", ""))}</div></div></div>' for k, o in enumerate(ops))
    g = "".join(f"<div>{_resalta(x)}</div>" for x in spec["gancho"]["lineas"])
    c = "".join(f"<div>{_resalta(x)}</div>" for x in spec["cierre"]["lineas"])
    css = f"""
.tile{{position:absolute;left:0;top:0;width:{es.W}px;height:{es.H}px;transform-origin:0 0;overflow:hidden;background:#000}}
.velo{{position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,0) 40%,rgba(0,0,0,.5) 100%)}}
.lab{{position:absolute;left:0;right:0;text-align:center;color:#fff}}
.num{{font-size:230px;line-height:1;color:var(--acento);-webkit-text-stroke:6px rgba(0,0,0,.85);paint-order:stroke fill;
text-shadow:0 10px 40px rgba(0,0,0,.6)}}
.nom{{font-size:150px;line-height:1;margin-top:4px;text-shadow:0 8px 36px rgba(0,0,0,.7);display:flex;align-items:center;
justify-content:center;gap:28px;-webkit-text-stroke:4px rgba(0,0,0,.6);paint-order:stroke fill}}
.nom .flag{{height:96px;border-radius:12px;box-shadow:0 6px 20px rgba(0,0,0,.5)}}
.det{{font-size:52px;font-weight:700;margin-top:22px;text-shadow:0 4px 18px rgba(0,0,0,.9)}}
#oscuro{{position:absolute;inset:0;background:radial-gradient(ellipse 85% 20% at 50% 50%,rgba(0,0,0,.75),rgba(0,0,0,0))}}
.titular{{position:absolute;left:30px;right:30px;top:50%;transform:translateY(-50%);text-align:center;color:#fff;
font-family:'Bricolage';font-weight:800;font-size:112px;line-height:.98;letter-spacing:-.02em;
-webkit-text-stroke:5px rgba(0,0,0,.85);paint-order:stroke fill;text-shadow:0 10px 40px rgba(0,0,0,.7)}}
.titular em{{font-style:normal;color:var(--acento)}}
#cierre div:last-child{{font-size:70px;margin-top:18px}}
"""
    js = f"""
const T = {json.dumps(tiempos)}; const TOTAL = {total:.3f};
const POS = {json.dumps(POS)}; const S0 = ({es.W // 2} - {HUECO} * 2) / {es.W};
const LAB_Y = {json.dumps([int(o.get("texto_y", 980)) for o in ops])};
function escena(t) {{
  const cierre = ease((t - T.cierre) / 0.45);
  for (let k = 0; k < 4; k++) {{
    const el = $('#t' + k);
    const u = ease((t - T.op[k]) / 0.42) * (1 - cierre);
    el.style.transform = `translate(${{lerp(POS[k][0] + {HUECO}, 0, u)}}px, ${{lerp(POS[k][1] + {HUECO}, 0, u)}}px) scale(${{lerp(S0, 1, u)}})`;
    el.style.zIndex = (u > 0.001 ? 20 : 10) + k;   // la que se abre (y las ya abiertas) por encima de la cuadrícula
    // zoom lento y periódico: al final del vídeo vuelve a donde empezó (loop limpio)
    el.querySelector('.foto img').style.transform = `scale(${{1.045 + 0.035 * Math.sin(2 * Math.PI * (t / TOTAL + k / 4))}})`;
    el.querySelector('.lab').style.top = lerp(690, LAB_Y[k], u) + 'px';   // centrado en la cuadrícula; a pantalla completa, donde no tape el sitio
    el.querySelector('.det').style.opacity = clamp((u - 0.6) / 0.4);
    el.querySelector('.velo').style.opacity = u;
  }}
  const g = clamp(1 - (t - (T.op[0] - 0.15)) / 0.2);
  $('#gancho').style.opacity = g;
  const c = clamp((t - T.cierre - 0.25) / 0.3);
  $('#cierre').style.opacity = c;
  $('#cierre').style.transform = `translateY(-50%) scale(${{0.85 + 0.15 * rebote(c)}})`;
  $('#oscuro').style.opacity = Math.max(g, c);
}}
"""
    cuerpo = (f'{teselas}<div id="oscuro" style="z-index:30"></div>'
              f'<div class="titular" id="gancho" style="z-index:31">{g}</div>'
              f'<div class="titular" id="cierre" style="z-index:31;opacity:0">{c}</div>')
    return es.pagina(t, cuerpo, css=css, js=js)


def caption(spec: dict) -> str:
    band = lambda cc: "".join(chr(0x1F1E6 + ord(ch) - ord("a")) for ch in cc.lower())  # noqa: E731
    lineas = [spec.get("caption_linea1") or re.sub(r"[*]", "", spec["titulo"]), ""]
    lineas += [f"{k + 1}. {band(o['cc'])} {o['nombre']}: {o.get('detalle', '')}" for k, o in enumerate(spec["opciones"])]
    lineas += ["", spec.get("pregunta", "Comenta tu número 👇"), "", " ".join(spec.get("hashtags", [])[:5])]
    return "\n".join(lineas)


def producir(spec_path: Path, *, brand: str = "ejemplo", log: Any = None) -> Path:
    spec = yaml.safe_load(Path(spec_path).read_text(encoding="utf-8"))
    vid = spec["id"]
    out_dir = salida_pieza(brand, vid)
    out_dir.mkdir(parents=True, exist_ok=True)
    t = tema_de(spec)
    ops = spec["opciones"]
    if len(ops) != 4:
        raise ValueError("el formato elige-uno lleva 4 opciones")

    fichas = fc.por_titulo([o["foto"] for o in ops], out_dir / "commons")
    fotos = [es.preparar_foto(fichas[o["foto"]]["archivo"], out_dir / "fotos", tuple(o.get("foco", (0.5, 0.5))))
             for o in ops]

    v = spec["video"]["voces"]
    vz = es.voces([v["gancho"], *v["opciones"], v["cierre"]], spec, brand, out_dir)

    # Línea de tiempo: gancho → 4 opciones (mínimo 1,6 s cada una) → cierre
    inicios = [0.05]
    cur = 0.05 + vz[0]["dur"] + 0.15
    op = []
    for k in range(4):
        op.append(round(cur, 3))
        inicios.append(cur)
        cur += max(vz[k + 1]["dur"] + 0.2, 1.5)
    inicios.append(cur)
    total = round(cur + vz[-1]["dur"] + 0.7, 2)

    loop = spec["video"].get("loop", True)
    html = html_escena(spec, t, fotos, {"op": op, "cierre": round(cur, 3)}, total)
    video = out_dir / "_video.mp4"
    # sin barra de progreso: al repetirse se reiniciaría y delataría el loop
    frame0 = es.render([{"html": html, "dur": total, "transicion": "corte"}], video, acento=t["acento"],
                       loop=loop, barra=not loop, log=log)
    portada = out_dir / f"{vid}_portada.png"
    frame0.save(portada)
    final, _, musica = es.montar(video, [(x["clip"], s) for x, s in zip(vz, inicios)], spec, total, out_dir, loop=loop)
    video.unlink(missing_ok=True)

    creditos = fc.credito([{**fichas[o["foto"]], **({"autor": o["autor"]} if o.get("autor") else {})} for o in ops])
    es.publicacion(spec, out_dir, caption(spec), musica, portada=portada, creditos_fotos=creditos)
    if log:
        log.info("elige_uno_ok", extra={"id": vid, "duracion_s": total})
    return final
