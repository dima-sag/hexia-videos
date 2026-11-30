"""Formato CUÁNDO IR (motor `escenas`): calendario mapa de calor destinos × meses.

"El mejor mes para viajar a 8 destinos": cada fila un destino, cada columna un mes;
verde = mejor época, ámbar = con matices, rojo = evitar. El color sale de datos
oficiales (normales climatológicas 1991-2020 y temporadas publicadas: lluvias, monzón,
huracanes, tsuyu, calor extremo) y va escrito en el spec con su motivo; cada celda
muestra la temperatura máxima media del mes, para que el dato esté a la vista.

Vídeo (~25-30 s), una escena:
  - fotograma 0: la tabla completa ya visible (es lo que se guarda) con el titular;
  - la voz recorre los destinos: la fila que suena se resalta y las demás se atenúan;
  - cierre: todo encendido + llamada a guardar/comentar.

Spec (YAML, `<id>.meses.yaml`):
    id, tema, titulo, subtitulo, firma, leyenda, pie
    destinos: [{nombre, cc, tmax: [12], meses: "VVAAR…" (12 letras V/A/R), iconos: {mes(1-12): emoji}, voz}]
    video: {gancho: voz, cierre: voz, cta}
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import yaml

from engine.core.paths import repo_root, salida_pieza
from engine.production import escenas as es
from engine.production.formats.infografia_temas import tema_de
from engine.production.html_render import esc_html

MESES = ["E", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"]
COLOR = {"V": "#2ec47a", "A": "#e8a028", "R": "#e64848"}


def html_tabla(spec: dict, t: dict, focos: list[tuple[float, float]], t_cta: float) -> str:
    ds = spec["destinos"]
    n = len(ds)
    alto = min(112, 900 // n)   # deja sitio a leyenda, pie y llamada final por encima de la interfaz de Instagram
    pres = spec.get("presentador")
    top_t = 430 if n <= 8 else 400
    if pres:   # con mascota: la tabla acaba por encima de ella (pies en y=1430, ~400 px de alto) y lejos de los botones
        top_t = 330
        alto = min(alto, (1020 - top_t - 50) // n - 6)
    filas = []
    for k, d in enumerate(ds):
        if len(d["meses"]) != 12 or len(d["tmax"]) != 12:
            raise ValueError(f"{d['nombre']}: hacen falta 12 meses y 12 temperaturas")
        iconos = d.get("iconos") or {}
        celdas = "".join(
            f'<div class="c" style="background:{COLOR[m]}"><span>{round(tm)}°</span>'
            + (f'<img class="ic" src="{es.emoji_src(iconos[j + 1])}">' if iconos.get(j + 1) else "") + "</div>"
            for j, (m, tm) in enumerate(zip(d["meses"], d["tmax"])))
        filas.append(f'<div class="f" id="f{k}" style="height:{alto}px"><div class="d"><img src="{es.bandera_src(d["cc"])}">'
                     f'<b>{esc_html(d["nombre"])}</b></div>{celdas}</div>')
    cab = "".join(f"<div>{m}</div>" for m in MESES)
    titulo = re.sub(r"[*](.+?)[*]", lambda m: f"<em>{m.group(1)}</em>", esc_html(spec["titulo"]))
    css = f"""
.cab{{position:absolute;top:180px;left:44px;right:44px}}
.cab h1{{font-family:'Bricolage';font-weight:800;font-size:74px;line-height:1;letter-spacing:-.03em}}
.cab h1 em{{font-style:normal;color:var(--acento)}}
.cab .sub{{font-size:30px;color:var(--suave);margin-top:12px}}
.tabla{{position:absolute;top:{top_t}px;left:24px;right:24px}}
.meses,.f{{display:grid;grid-template-columns:292px repeat(12,1fr);column-gap:4px;align-items:center}}
.meses div{{text-align:center;font-weight:800;font-size:30px;color:var(--suave);padding-bottom:10px}}
.f{{margin-bottom:6px;transform-origin:20% 50%}}
.d{{display:flex;align-items:center;gap:12px}}
.d img{{height:38px;width:57px;object-fit:cover;border-radius:5px}}
.d b{{font-size:{32 if n <= 8 else 28}px;font-weight:800;white-space:nowrap;letter-spacing:-.01em}}
.c{{height:{alto - 10}px;border-radius:12px;display:flex;flex-direction:column;align-items:center;justify-content:center;
color:#0b1420;font-weight:800;font-size:24px;letter-spacing:-.02em;position:relative}}
.c .ic{{height:28px;width:28px;margin-top:3px}}
.ley{{position:absolute;top:{top_t + 50 + n * (alto + 6) + 18}px;left:44px;right:44px;display:flex;gap:26px;font-size:28px;
font-weight:700;color:var(--suave);flex-wrap:wrap}}
.ley span::before{{content:'';display:inline-block;width:26px;height:26px;border-radius:7px;margin-right:10px;vertical-align:-5px;
background:var(--c)}}
.pie{{position:absolute;top:{top_t + 50 + n * (alto + 6) + 70}px;left:44px;right:44px;font-size:21px;color:var(--tenue);line-height:1.3}}
.cta{{position:absolute;top:1560px;left:0;right:0;text-align:center;font-family:'Bricolage';font-weight:800;font-size:58px;
color:var(--acento);opacity:0}}
"""
    if pres:   # zona segura (22-oct-2026): tabla más compacta y sin llegar a los botones (x > ~950); leyenda y pie, bajo
        # la tabla en la mitad contraria a la mascota
        from engine.production.mascotas.presentador import POS, x_pos
        dcha = x_pos(pres.get("pos", "dcha"), POS["dcha"]) >= 540
        css += (".tabla{right:150px} .meses,.f{grid-template-columns:262px repeat(12,1fr)} .d b{font-size:28px}"
                f" .c{{font-size:20px;border-radius:10px}} .c .ic{{height:22px;width:22px;margin-top:1px}}"
                f" .ley,.pie{{{'right' if dcha else 'left'}:420px}}"
                + ("" if dcha else " .ley{justify-content:flex-end} .pie{text-align:right}") + "\n")
    ley = "".join(f'<span style="--c:{COLOR[k]}">{esc_html(v)}</span>' for k, v in
                  (spec.get("leyenda") or {"V": "mejor época", "A": "con matices", "R": "evitar"}).items())
    cuerpo = (f'<div class="cab"><h1>{titulo}</h1><div class="sub">{esc_html(spec.get("subtitulo", ""))}</div></div>'
              f'<div class="tabla"><div class="meses"><div></div>{cab}</div>{"".join(filas)}</div>'
              f'<div class="ley">{ley}</div><div class="pie">{esc_html(spec.get("pie", ""))}</div>'
              f'<div class="cta">{esc_html(spec["video"].get("cta", "Guárdalo para tu próximo viaje 📌"))}</div>')
    js = f"""
const FOCOS = {json.dumps(focos)}, CTA = {t_cta:.3f};
function escena(t) {{
  let act = -1;
  FOCOS.forEach(([a, b], k) => {{ if (t >= a && t < b) act = k; }});
  const fin = clamp((t - CTA) / 0.3);
  $$('.f').forEach((el, k) => {{
    const on = act === -1 || act === k;
    el.style.opacity = on ? 1 : lerp(0.28, 1, fin);
  }});
  $('.cta').style.opacity = fin; $('.cta').style.transform = `scale(${{0.85 + 0.15 * rebote(fin)}})`;
}}
"""
    return es.pagina(t, cuerpo, css=css, js=js)


def caption(spec: dict) -> str:
    band = lambda cc: "".join(chr(0x1F1E6 + ord(ch) - ord("a")) for ch in cc.lower())  # noqa: E731
    lineas = [spec.get("caption_linea1") or re.sub(r"[*]", "", spec["titulo"]), ""]
    lineas += [f"{band(d['cc'])} {d['nombre']}: {d.get('caption', '')}" for d in spec["destinos"]]
    if spec.get("caption_notas"):
        lineas += [""] + spec["caption_notas"]
    lineas += ["", spec.get("pregunta", "¿Cuál te falta? Comenta 👇"), "", " ".join(spec.get("hashtags", [])[:5])]
    if spec.get("fuentes"):
        lineas += ["", "Fuentes: " + ", ".join(spec["fuentes"])]
    return "\n".join(lineas)


def producir(spec_path: Path, *, brand: str = "ejemplo", log: Any = None) -> Path:
    spec = yaml.safe_load(Path(spec_path).read_text(encoding="utf-8"))
    vid = spec["id"]
    out_dir = salida_pieza(brand, vid)
    out_dir.mkdir(parents=True, exist_ok=True)
    t = tema_de(spec)
    ds = spec["destinos"]
    cfg = spec["video"]
    vz = es.voces([cfg["gancho"]] + [d["voz"] for d in ds] + [cfg["cierre"]], spec, brand, out_dir)
    inicios, focos = [0.05], []
    cur = 0.05 + vz[0]["dur"] + 0.15
    for k in range(len(ds)):
        inicios.append(cur)
        fin = cur + vz[k + 1]["dur"] + 0.12
        focos.append((round(cur - 0.1, 3), round(fin, 3)))
        cur = fin
    inicios.append(cur)
    total = round(cur + vz[-1]["dur"] + 1.6, 3)
    video = out_dir / "_video.mp4"
    frame0 = es.render([{"html": html_tabla(spec, t, focos, cur + 0.2), "dur": total, "transicion": "corte"}], video,
                       acento=t["acento"], loop=False, log=log)
    portada = out_dir / f"{vid}_portada.png"
    frame0.save(portada)
    final, _, musica = es.montar(video, [(x["clip"], s) for x, s in zip(vz, inicios)], spec, total, out_dir, loop=False)
    video.unlink(missing_ok=True)
    es.publicacion(spec, out_dir, caption(spec), musica, portada=portada)
    if log:
        log.info("meses_ok", extra={"id": vid, "duracion_s": total})
    return final
