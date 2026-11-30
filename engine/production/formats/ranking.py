"""Formato RANKING con cuenta atrás (motor `escenas`): "¿qué pasaporte abre más puertas?".

Una lista de países (o lo que sea) con un valor; se revela de abajo arriba, cada fila
cuando la voz la nombra (tiempos de Whisper), con su barra creciendo y el número
contando. La gente se queda para ver dónde sale su país y quién es el nº 1, y comenta
el suyo (o el que falta).

Vídeo (~25-35 s):
  1. gancho: el contraste más bestia en el fotograma 0 (p. ej. 🇪🇸 186 frente a 🇨🇺 56),
     el segundo valor entra cuando la voz lo nombra, y la promesa ("Al final: …");
  2. ranking: filas vacías que se van llenando de abajo arriba; marcas por fila que
     entran con una frase concreta (p. ej. "necesita visa para Europa"); etiqueta
     dentro de la barra de las filas destacadas;
  3. cierre: el ranking completo (se guarda) con la llamada a comentar.

Spec (YAML, `<id>.ranking.yaml`):
    id, tema, titulo, subtitulo, firma, unidad
    gancho: {arriba: cc, abajo: cc, titulo, promesa}
    filas: [{cc, nombre, valor, etiqueta (dentro de la barra), color: acento|rojo|blanco, marcas: [clave]}]
    marcas: {clave: {texto, color}}            # p. ej. visa_ue: {texto: "visa para Europa", color: rojo}
    video:
      voces: [{texto, revela: [cc…] | marca: clave}]   # 1ª = gancho; revela = países que nombra (en orden)
      cierre: {texto, revela: [cc…]}, cta
    caption_lineas, pregunta, hashtags, musica, fuentes
"""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path
from typing import Any

import yaml

from engine.core.paths import repo_root, salida_pieza
from engine.production import escenas as es
from engine.production.formats.infografia_temas import tema_de
from engine.production.html_render import esc_html

FILA_Y0, FILA_Y1 = 380, 1490
BARRA_X, BARRA_MAX = 420, 460   # columna de nombres para "R. Dominicana" a 40 px


def _norm(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn").strip(",.:;…¿?¡!")


def _t_palabra(palabras: list[dict], nombre: str, desde: int = 0) -> tuple[float | None, int]:
    """Inicio de la primera palabra del `nombre` en la frase (a partir de la palabra `desde`)."""
    primera = _norm(nombre.split()[0])
    for i in range(desde, len(palabras)):
        if _norm(palabras[i]["text"]).startswith(primera[:5]):
            return palabras[i]["start"], i + 1
    return None, desde


def html_gancho(spec: dict, t: dict, t_revela: float) -> str:
    g = spec["gancho"]
    filas = {f["cc"]: f for f in spec["filas"]}
    a, b = filas[g["arriba"]], filas[g["abajo"]]

    def linea(f, cls, idn):
        return (f'<div class="linea {cls}" id="{idn}"><div class="pais"><img src="{es.bandera_src(f["cc"])}">'
                f'{esc_html(f["nombre"])}</div><div class="cifra brico">{f["valor"]}</div></div>')
    css = """
.cab{position:absolute;top:210px;left:60px;right:60px;text-align:center}
.cab h1{font-family:'Bricolage';font-weight:800;font-size:96px;line-height:1;letter-spacing:-.03em}
.cab h1 em{font-style:normal;color:var(--acento)}
.linea{position:absolute;left:0;right:0;text-align:center}
.pais{display:flex;align-items:center;justify-content:center;gap:24px;font-size:60px;font-weight:700}
.pais img{height:76px;border-radius:10px}
.cifra{font-size:250px;line-height:1;margin-top:6px}
.arriba .cifra{color:var(--acento)} .abajo .cifra{color:var(--rojo)}
#l1{top:560px} #l2{top:1000px}
.uni{position:absolute;top:1430px;left:0;right:0;text-align:center;font-size:44px;color:var(--suave);font-weight:600}
.promesa{position:absolute;top:1520px;left:0;right:0;text-align:center;font-size:48px;font-weight:800;color:var(--acento)}
"""
    titulo = re.sub(r"[*](.+?)[*]", lambda m: f"<em>{m.group(1)}</em>", esc_html(g.get("titulo", spec["titulo"])))
    cuerpo = (f'<div class="cab"><h1>{titulo}</h1></div>{linea(a, "arriba", "l1")}{linea(b, "abajo", "l2")}'
              f'<div class="uni">{esc_html(spec.get("unidad", ""))}</div>'
              f'<div class="promesa">{esc_html(g.get("promesa", ""))}</div>')
    js = f"""
const TR = {t_revela:.3f}, V2 = {b['valor']};
function escena(t) {{
  const u = (t - TR) / 0.8;
  const l2 = $('#l2');
  l2.style.opacity = u > 0 ? 1 : 0;
  l2.style.transform = `translateY(${{(1 - rebote(u * 1.6)) * 60}}px)`;
  l2.querySelector('.cifra').textContent = Math.max(1, Math.round(V2 * ease(u)));
  $('#l1 .cifra').style.transform = `scale(${{1 + 0.05 * (1 - ease(t / 0.3))}})`;
}}
"""
    return es.pagina(t, cuerpo, css=css, js=js)


def html_ranking(spec: dict, t: dict, revela: dict[str, float], marcas_t: dict[str, float], cta_t: float) -> str:
    filas = sorted(spec["filas"], key=lambda f: -f["valor"])
    n = len(filas)
    alto = (FILA_Y1 - FILA_Y0) / n
    vmax = max(f["valor"] for f in filas)
    marcas = spec.get("marcas") or {}
    col = {"acento": "var(--acento)", "rojo": "var(--rojo)", "blanco": "var(--texto)", None: "#5b6b80"}
    html_filas = []
    for k, f in enumerate(filas):
        y = FILA_Y0 + k * alto
        etiqueta = f'<span class="etq">{esc_html(f["etiqueta"])}</span>' if f.get("etiqueta") else ""
        mk = "".join(f'<span class="marca m-{m}" style="color:{col.get(marcas[m].get("color"), marcas[m].get("color"))}">'
                     f'{esc_html(marcas[m]["texto"])}</span>' for m in f.get("marcas", []))
        html_filas.append(
            f'<div class="fila" id="f-{f["cc"]}" style="top:{y:.0f}px;height:{alto:.0f}px">'
            f'<img class="flag" src="{es.bandera_src(f["cc"])}"><div class="nom">{esc_html(f["nombre"])}</div>'
            f'<div class="barra" style="background:{col.get(f.get("color"))}">{etiqueta}</div>'
            f'<div class="val brico"></div>{mk}</div>')
    css = f"""
.cab{{position:absolute;top:190px;left:56px;right:56px}}
.cab h1{{font-family:'Bricolage';font-weight:800;font-size:68px;line-height:1.02;letter-spacing:-.03em}}
.cab h1 em{{font-style:normal;color:var(--acento)}}
.cab .sub{{font-size:30px;color:var(--suave);margin-top:10px;font-weight:500}}
.fila{{position:absolute;left:56px;right:40px;display:flex;align-items:center;opacity:0}}
.fila .flag{{height:{min(46, alto * 0.55):.0f}px;width:{min(46, alto * 0.55) * 1.5:.0f}px;object-fit:cover;border-radius:6px}}
.fila .nom{{position:absolute;left:{min(46, alto * 0.55) * 1.5 + 18:.0f}px;font-size:{min(40, alto * 0.5):.0f}px;font-weight:700;white-space:nowrap}}
.barra{{position:absolute;left:{BARRA_X - 56}px;height:{alto * 0.52:.0f}px;border-radius:12px;width:0;display:flex;align-items:center;
overflow:hidden;white-space:nowrap}}
.etq{{padding-left:14px;font-size:{min(27, alto * 0.34):.0f}px;font-weight:900;color:#0b1420;letter-spacing:-.01em}}
.val{{position:absolute;font-size:{min(46, alto * 0.6):.0f}px}}
.marca{{position:absolute;right:0;font-size:{min(26, alto * 0.34):.0f}px;font-weight:800;opacity:0}}
.cta{{position:absolute;top:1525px;left:0;right:0;text-align:center;font-family:'Bricolage';font-weight:800;font-size:60px;
color:var(--acento);opacity:0}}
.pie{{position:absolute;top:{FILA_Y1 + 4}px;left:56px;font-size:22px;color:var(--tenue)}}
"""
    datos = [{"cc": f["cc"], "v": f["valor"], "t": revela[f["cc"]], "m": f.get("marcas", [])} for f in filas]
    js = f"""
const D = {json.dumps(datos)}, VMAX = {vmax}, BMAX = {BARRA_MAX}, MT = {json.dumps(marcas_t)}, CTA = {cta_t:.3f};
function escena(t) {{
  for (const d of D) {{
    const el = $('#f-' + d.cc), u = (t - d.t) / 0.55;
    el.style.opacity = clamp(u * 4);
    el.style.transform = `translateX(${{(1 - ease(u * 2)) * -30}}px)`;
    const w = BMAX * d.v / VMAX * ease(u);
    el.querySelector('.barra').style.width = w + 'px';
    const val = el.querySelector('.val');
    val.style.left = ({BARRA_X - 56} + w + 16) + 'px';
    val.textContent = u > 0 ? Math.max(1, Math.round(d.v * ease(u))) : '';
    for (const m of d.m) {{ const mk = el.querySelector('.m-' + m); if (mk && MT[m] !== undefined) {{
      const um = (t - MT[m]) / 0.35; mk.style.opacity = clamp(um); mk.style.transform = `scale(${{0.7 + 0.3 * rebote(um)}})`; }} }}
  }}
  const c = clamp((t - CTA) / 0.35);
  $('.cta').style.opacity = c; $('.cta').style.transform = `scale(${{0.8 + 0.2 * rebote(c)}})`;
}}
"""
    titulo = re.sub(r"[*](.+?)[*]", lambda m: f"<em>{m.group(1)}</em>", esc_html(spec["titulo"]))
    cuerpo = (f'<div class="cab"><h1>{titulo}</h1><div class="sub">{esc_html(spec.get("subtitulo", ""))}</div></div>'
              f'{"".join(html_filas)}<div class="pie">{esc_html(spec.get("pie", ""))}</div>'
              f'<div class="cta">{esc_html(spec["video"].get("cta", "¿Y el tuyo? Comenta 👇"))}</div>')
    return es.pagina(t, cuerpo, css=css, js=js)


def caption(spec: dict) -> str:
    band = lambda cc: "".join(chr(0x1F1E6 + ord(ch) - ord("a")) for ch in cc.lower())  # noqa: E731
    lineas = [spec.get("caption_linea1") or re.sub(r"[*]", "", spec["titulo"]), ""]
    lineas += [l for l in spec.get("caption_lineas", [])]
    lineas += [""] + [f"{k + 1}. {band(f['cc'])} {f['nombre']}: {f['valor']}"
                      for k, f in enumerate(sorted(spec["filas"], key=lambda f: -f["valor"]))]
    if spec.get("caption_notas"):
        lineas += [""] + spec["caption_notas"]
    lineas += ["", spec.get("pregunta", "¿Y el tuyo? Comenta 👇"), "", " ".join(spec.get("hashtags", [])[:5])]
    if spec.get("fuentes"):
        lineas += ["", "Fuentes: " + ", ".join(spec["fuentes"])]
    return "\n".join(lineas)


def producir(spec_path: Path, *, brand: str = "ejemplo", log: Any = None) -> Path:
    spec = yaml.safe_load(Path(spec_path).read_text(encoding="utf-8"))
    vid = spec["id"]
    out_dir = salida_pieza(brand, vid)
    out_dir.mkdir(parents=True, exist_ok=True)
    t = tema_de(spec)
    filas = {f["cc"]: f for f in spec["filas"]}
    cfg = spec["video"]
    lineas = cfg["voces"] + [cfg["cierre"]]
    vz = es.voces([l["texto"] for l in lineas], spec, brand, out_dir)

    # Gancho: el segundo país entra cuando la voz lo nombra (o su gentilicio: `gancho.palabra`)
    g = spec["gancho"]
    t_rev, _ = _t_palabra(vz[0]["palabras"], g.get("palabra") or filas[g["abajo"]]["nombre"])
    t_rev = (t_rev if t_rev is not None else 1.2) + 0.05
    d_g = round(max(vz[0]["dur"] + 0.35, t_rev + 1.4), 3)

    # Ranking: cada fila aparece al nombrarla; las que no se nombran, repartidas entre vecinas
    off = 0.25
    inicio, revela, marcas_t = off, {}, {}
    inicios_voz = [0.05]
    for k, l in enumerate(lineas[1:], start=1):
        inicios_voz.append(d_g + inicio)
        desde = 0
        for cc in l.get("revela", []):
            tw, desde = _t_palabra(vz[k]["palabras"], filas[cc].get("voz_nombre") or filas[cc]["nombre"], desde)
            revela[cc] = round(inicio + (tw if tw is not None else 0.3), 3)
        if l.get("marca"):
            marcas_t[l["marca"]] = round(inicio + 0.3, 3)
        inicio += vz[k]["dur"] + 0.2
    orden = sorted(spec["filas"], key=lambda f: f["valor"])          # de abajo arriba
    fijados = [(i, revela[f["cc"]]) for i, f in enumerate(orden) if f["cc"] in revela]
    for i, f in enumerate(orden):
        if f["cc"] in revela:
            continue
        antes = [x for x in fijados if x[0] < i]
        despues = [x for x in fijados if x[0] > i]
        a = antes[-1] if antes else (i - 1, off)
        b = despues[0] if despues else (i + 1, a[1] + 0.6)
        revela[f["cc"]] = round(a[1] + (b[1] - a[1]) * (i - a[0]) / (b[0] - a[0]), 3)
    cta_t = round(inicios_voz[-1] - d_g + 0.2, 3)
    d_r = round(inicio + 1.6, 3)

    escenas = [{"html": html_gancho(spec, t, t_rev), "dur": d_g, "transicion": "corte"},
               {"html": html_ranking(spec, t, revela, marcas_t, cta_t), "dur": d_r, "transicion": "empuje"}]
    video = out_dir / "_video.mp4"
    frame0 = es.render(escenas, video, acento=t["acento"], loop=False, log=log)
    portada = out_dir / f"{vid}_portada.png"
    frame0.save(portada)
    total = d_g + d_r
    final, _, musica = es.montar(video, [(x["clip"], s) for x, s in zip(vz, inicios_voz)], spec, total, out_dir,
                                 loop=False)
    video.unlink(missing_ok=True)
    es.publicacion(spec, out_dir, caption(spec), musica, portada=portada)
    if log:
        log.info("ranking_ok", extra={"id": vid, "duracion_s": round(total, 1)})
    return final
