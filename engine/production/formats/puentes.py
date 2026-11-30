"""Formato PUENTES (motor `escenas`): el año entero en un calendario y zoom a cada puente.

"Puentes 2027: con 9 días de vacaciones, 31 días libres". El fotograma 0 ya es el
calendario completo con los festivos, los días a pedir y los días libres marcados (lo
que se guarda), con el titular encima. Luego la cámara entra en cada puente (el mes o
los meses que toca) mientras la voz dice cuántos días pedir y cuántos salen, y al
final vuelve a la vista del año con la llamada a guardar.

Los días libres y los de vacaciones se CALCULAN de los festivos (fines de semana +
festivos dentro del tramo = libres; laborables = a pedir) y se comprueba que cuadran
con lo que dice el texto de cada puente: aquí un número mal es un fallo gordo.

Spec (YAML, `<id>.puentes.yaml`):
    id, tema, anio, titulo, firma, pie
    gancho: {lineas: ["9 días de vacaciones", "= *31 días libres*"], voz}
    festivos: [YYYY-MM-DD, …]              # fiestas comunes (BOE)
    puentes: [{nombre, desde, hasta, pide, libres, texto, voz}]
    cierre: {voz}, cta
    Opcional (rediseño con fotos, 16-nov-2026; sin estos campos el vídeo es el de siempre):
    entrada: {foto, foco: [x, y], calendario: 1.6}   # foto + promesa en el fotograma 0; el año entra N s antes del
                                                     # primer puente y la entrada vuelve al final (empalma)
    puentes[k]: foto, foco, disposicion (arriba|abajo|tira|tira_abajo), entrada_tarjeta (sube|dcha|pop|izda)
    contador: true                                   # «Pides X · Libres Y» que suma de puente en puente
"""

from __future__ import annotations

import calendar
import json
import re
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import yaml

from engine.core.paths import repo_root, salida_pieza
from engine.production import escenas as es
from engine.production.formats.infografia_temas import tema_de
from engine.production.html_render import esc_html

MESES = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre",
         "Noviembre", "Diciembre"]


def _d(x) -> date:
    return x if isinstance(x, date) else date.fromisoformat(str(x))


def calcular(spec: dict) -> tuple[dict[date, str], set[date], list[dict]]:
    """Clasifica cada día de los puentes (festivo / pedir / libre) y comprueba los
    números del spec. Devuelve (clase por día, festivos, puentes con lo calculado)."""
    fest = {_d(f) for f in spec["festivos"]}
    clase: dict[date, str] = {f: "fest" for f in fest}
    out = []
    for p in spec["puentes"]:
        a, b = _d(p["desde"]), _d(p["hasta"])
        dias = [a + timedelta(i) for i in range((b - a).days + 1)]
        pedir = [d for d in dias if d.weekday() < 5 and d not in fest]
        if len(dias) != p["libres"] or len(pedir) != p["pide"]:
            raise ValueError(f"{p['nombre']}: el spec dice pide {p['pide']} / libres {p['libres']}, "
                             f"el calendario da pide {len(pedir)} / libres {len(dias)}")
        for d in dias:
            clase[d] = "fest" if d in fest else ("pide" if d in pedir else "libre")
        out.append({**p, "meses": sorted({d.month for d in dias})})
    return clase, fest, out


DIAS_C = ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"]
MESES_C = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
ETIQ = {"fest": "festivo", "pide": "PIDE", "libre": "libre"}


def _em(txt: str) -> str:
    return re.sub(r"[*](.+?)[*]", lambda mm: f"<em>{mm.group(1)}</em>", esc_html(txt))


def disposiciones(spec: dict, puentes: list[dict]) -> list[str]:
    """Composición de cada puente con fotos (`disposicion:` en el puente o automática): `arriba` (texto arriba y el mes
    debajo), `abajo` (el mes arriba y el texto debajo), `tira` (los días del puente en grande, texto arriba) y
    `tira_abajo`. Los que cruzan dos meses van en tira; los de una frase con avatar, en `tira` (deja libre su esquina:
    abajo a la izquierda); los demás alternan arriba/abajo y tira/tira_abajo para que no se repita la composición."""
    pres = spec.get("presentador") or {}
    from engine.production.mascotas.presentador import directivas
    marc = ([bool(d.get("avatar")) for d in directivas(pres, len(puentes) + 2)[1:len(puentes) + 1]]
            if pres.get("avatar") else [False] * len(puentes))
    out, n_mes, n_tira = [], 0, 0
    for p, av in zip(puentes, marc):
        d = p.get("disposicion")
        if av and d not in (None, "tira"):
            raise ValueError(f"{p['nombre']}: con avatar solo cabe `disposicion: tira` (su esquina queda libre)")
        if not d:
            if av:
                d = "tira"
            elif len(p["meses"]) > 1:
                d = ("tira", "tira_abajo")[n_tira % 2]
            else:
                d = ("arriba", "abajo")[n_mes % 2]
        if d in ("arriba", "abajo"):
            n_mes += 1
        elif not av:                 # la tira forzada por el avatar no cuenta para alternar
            n_tira += 1
        out.append(d)
    return out


def _capa_fotos(spec: dict, clase: dict[date, str], puentes: list[dict], tramos: list[tuple[float, float]],
                t_cta: float, total: float, fotos: dict) -> tuple[str, str, str]:
    """Rediseño con fotos (16-nov-2026, tras la v1 de Málaga: «el comienzo no se entiende… todo muy igual»). Capa
    encima del calendario de siempre, solo si el spec trae `foto:` en los puentes (y opcional `entrada:`, `contador:`):
      - entrada: foto real a sangre con la promesa en grande (las `gancho.lineas`) y el título; la vista del año entra
        al final del gancho (`entrada.calendario` s antes del primer puente) y la entrada vuelve en el último medio
        segundo para que el vídeo empalme consigo mismo;
      - cada puente: su foto a sangre con movimiento lento (zoom o desplazamiento, alternando), velo para leer, y el
        mes en una tarjeta clara o los días del puente en una tira grande, con «PIDE» en los días a pedir;
      - contador: ficha abajo a la derecha que suma «Pides X · Libres Y» de puente en puente.
    Devuelve (css, html, js); el JS envuelve `escena(t)` sin tocar el del calendario."""
    anio = int(spec["anio"])
    disp = disposiciones(spec, puentes)
    ent = spec.get("entrada") or {}
    css = """
.cab h1{font-size:86px} .cab .gan{font-size:60px;margin-top:10px}
.ph{position:absolute;inset:0;overflow:hidden;opacity:0}
.ph img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;transform-origin:50% 50%}
.ph .vl{position:absolute;inset:0;background:linear-gradient(180deg,rgba(6,10,18,.72) 0,rgba(6,10,18,.38) 26%,
rgba(6,10,18,.30) 50%,rgba(6,10,18,.42) 72%,rgba(6,10,18,.70) 100%)}
#ph_e .vl{background:linear-gradient(180deg,rgba(6,10,18,.80) 0,rgba(6,10,18,.62) 38%,rgba(6,10,18,.18) 62%,
rgba(6,10,18,.10) 78%,rgba(6,10,18,.45) 100%)}
#ent{position:absolute;top:235px;left:56px;right:56px;text-align:center;color:#fff;opacity:0}
#ent .k{display:inline-block;font-family:'Bricolage';font-weight:800;font-size:46px;letter-spacing:.06em;padding:12px 30px;
border-radius:999px;background:rgba(255,255,255,.16);border:2px solid rgba(255,255,255,.55)}
#ent .k em{font-style:normal;color:#ffd23f}
#ent .pr{font-family:'Bricolage';font-weight:800;font-size:134px;line-height:1.0;letter-spacing:-.035em;margin-top:56px;
text-shadow:0 8px 40px rgba(0,0,0,.55)}
#ent .pr em{font-style:normal;color:#ffd23f}
.pz{position:absolute;left:44px;right:44px;top:215px;display:flex;flex-direction:column;align-items:center;gap:42px;opacity:0}
.pz.abajo,.pz.tira_abajo{flex-direction:column-reverse;justify-content:flex-end}
.pz.tira,.pz.tira_abajo{top:250px}
.pz .cp{text-align:center;color:#fff;text-shadow:0 4px 18px rgba(0,0,0,.75),0 2px 4px rgba(0,0,0,.6)}
.pz.abajo .cp{text-align:left;align-self:stretch;padding-left:6px}
.pz .cp .n{font-family:'Bricolage';font-weight:800;font-size:96px;line-height:1;letter-spacing:-.03em}
.pz .cp .x{font-family:'Bricolage';font-weight:800;font-size:58px;margin-top:14px;line-height:1.08}
.pz .cp em{font-style:normal;color:#ffd23f}
.tj{width:900px;background:rgba(255,255,255,.95);border-radius:40px;padding:30px 34px 26px;color:#14213d;
box-shadow:0 30px 80px rgba(0,0,0,.45)}
.tj .h{display:flex;justify-content:space-between;align-items:baseline;margin-bottom:10px}
.tj .h b{font-family:'Bricolage';font-weight:800;font-size:62px;letter-spacing:-.02em}
.tj .h span{font-size:34px;font-weight:800;color:#9aa3b2}
.tj .dn,.tj .gg{display:grid;grid-template-columns:repeat(7,1fr);gap:8px}
.tj .dn b{text-align:center;font-size:24px;font-weight:800;color:#9aa3b2;padding-bottom:4px}
.tj .gg i{font-style:normal;height:78px;border-radius:16px;display:flex;flex-direction:column;align-items:center;
justify-content:center;font-size:38px;font-weight:800;color:#c3c9d3;line-height:1}
.tj .gg i.fin{color:#a9b1be}
.tj .gg i.fest{background:var(--festivo);color:#fff}
.tj .gg i.pide{background:var(--pide);color:#1a1a1a;box-shadow:inset 0 0 0 4px rgba(0,0,0,.22)}
.tj .gg i.libre{background:var(--libre);color:#fff}
.tj .gg i small{font-size:15px;font-weight:900;letter-spacing:.08em;margin-top:5px}
.ly{display:flex;gap:26px;justify-content:center;font-size:28px;font-weight:800;margin-top:18px}
.ly span::before{content:'';display:inline-block;width:24px;height:24px;border-radius:7px;margin-right:9px;
vertical-align:-3px;background:var(--c)}
.ly.osc{color:#fff;background:rgba(6,10,18,.62);padding:12px 26px;border-radius:999px;margin-top:0}
.tr{display:flex;gap:10px;justify-content:center}
.tr .d{width:var(--w);border-radius:22px;display:flex;flex-direction:column;align-items:center;padding:16px 0 14px;
background:rgba(255,255,255,.94);color:#14213d;box-shadow:0 20px 50px rgba(0,0,0,.4)}
.tr .d .s{font-size:var(--fs);font-weight:800;color:#6b7383;text-transform:uppercase}
.tr .d b{font-family:'Bricolage';font-weight:800;font-size:var(--fb);line-height:1.05}
.tr .d .m{font-size:var(--fs);font-weight:800;color:#6b7383}
.tr .d .t{margin-top:8px;font-size:var(--ft);font-weight:900;letter-spacing:.06em;padding:4px 10px;border-radius:999px}
.tr .d.fest{background:var(--festivo);color:#fff} .tr .d.fest .s,.tr .d.fest .m{color:rgba(255,255,255,.85)}
.tr .d.libre{background:var(--libre);color:#fff} .tr .d.libre .s,.tr .d.libre .m{color:rgba(255,255,255,.85)}
.tr .d.pide{background:var(--pide);color:#1a1a1a;box-shadow:inset 0 0 0 5px rgba(0,0,0,.25),0 20px 50px rgba(0,0,0,.4)}
.tr .d.pide .t{background:#1a1a1a;color:var(--pide)}
.tr .d .t:empty{display:none}
.vis{display:flex;flex-direction:column;align-items:center;gap:22px}
#cnt{position:absolute;left:430px;width:510px;top:1296px;height:144px;border-radius:32px;display:flex;align-items:center;
justify-content:space-around;background:rgba(6,10,18,.78);border:2px solid rgba(255,255,255,.18);color:#fff;opacity:0;
box-shadow:0 20px 50px rgba(0,0,0,.35)}
#cnt .c{display:flex;flex-direction:column;align-items:center;position:relative}
#cnt .c span{font-size:26px;font-weight:800;letter-spacing:.1em;color:rgba(255,255,255,.75)}
#cnt .c b{font-family:'Bricolage';font-weight:800;font-size:80px;line-height:.95;display:inline-block}
#cnt .p b{color:var(--pide)} #cnt .l b{color:#4fe08f}
#cnt .sep{width:2px;height:90px;background:rgba(255,255,255,.2)}
#cnt .mas{position:absolute;right:-50px;top:34px;font-family:'Bricolage';font-weight:800;font-size:40px;opacity:0}
#cnt .p .mas{color:var(--pide)} #cnt .l .mas{color:#4fe08f}
"""
    html = []
    if fotos.get("entrada"):
        lin = "".join(f"<div>{_em(x)}</div>" for x in spec["gancho"]["lineas"])
        html.append(f'<div class="ph" id="ph_e"><img src="{fotos["entrada"]}"><div class="vl"></div></div>'
                    f'<div id="ent"><div class="k">{_em(spec["titulo"])}</div><div class="pr">{lin}</div></div>')
    for k, p in enumerate(puentes):
        html.append(f'<div class="ph" id="ph{k}"><img src="{fotos["puentes"][k]}"><div class="vl"></div></div>')
    for k, (p, d) in enumerate(zip(puentes, disp)):
        a, b = _d(p["desde"]), _d(p["hasta"])
        dias = [a + timedelta(i) for i in range((b - a).days + 1)]
        if d.startswith("tira"):
            n = len(dias)
            w = min(190, int((992 - 10 * (n - 1)) / n))
            esc = w / 190
            celdas = "".join(
                f'<div class="d {clase[x]}"><span class="s">{DIAS_C[x.weekday()]}</span><b>{x.day}</b>'
                f'{f"<span class=m>{MESES_C[x.month - 1]}</span>" if n <= 5 else ""}'
                f'<span class="t">{"PIDE" if clase[x] == "pide" else (ETIQ[clase[x]] if n <= 5 else "")}</span></div>'
                for x in dias)
            vis = (f'<div class="vis"><div class="tr" style="--w:{w}px;--fb:{int(96 * max(esc, .62))}px;'
                   f'--fs:{int(28 * max(esc, .75))}px;--ft:{int(22 * max(esc, .8))}px">{celdas}</div>'
                   f'<div class="ly osc">{_leyenda()}</div></div>')
        else:
            m = max(set(x.month for x in dias), key=lambda mm: sum(x.month == mm for x in dias))
            primero, nd = calendar.monthrange(anio, m)
            cel = ['<i></i>'] * primero
            for dn in range(1, nd + 1):
                x = date(anio, m, dn)
                c = clase.get(x) if x in dias else ("fin" if x.weekday() >= 5 else "")
                cel.append(f'<i class="{c}">{dn}{"<small>PIDE</small>" if c == "pide" else ""}</i>')
            vis = (f'<div class="tj"><div class="h"><b>{MESES[m - 1]}</b><span>{anio}</span></div><div class="dn">'
                   f'{"".join(f"<b>{x}</b>" for x in "LMXJVSD")}</div><div class="gg">{"".join(cel)}</div>'
                   f'<div class="ly">{_leyenda()}</div></div>')
        cp = f'<div class="cp"><div class="n">{esc_html(p["nombre"])}</div><div class="x">{_em(p["texto"])}</div></div>'
        html.append(f'<div class="pz {d}" id="pz{k}">{cp}{vis}</div>')
    cum, sp, sl = [], 0, 0
    for p in puentes:
        sp, sl = sp + int(p["pide"]), sl + int(p["libres"])
        cum.append([sp, sl])
    if spec.get("contador"):
        html.append('<div id="cnt"><div class="c p"><span>PIDES</span><b id="cnp">0</b><i class="mas" id="cmp"></i></div>'
                    '<div class="sep"></div><div class="c l"><span>LIBRES</span><b id="cnl">0</b>'
                    '<i class="mas" id="cml"></i></div></div>')
    # entrada de la tarjeta, distinta de un puente a otro (sube, desde la derecha, crece, desde la izquierda)
    entradas = [p.get("entrada_tarjeta") or ("sube", "dcha", "pop", "izda")[k % 4] for k, p in enumerate(puentes)]
    t0 = tramos[0][0]
    ye = max(0.0, min(float(ent.get("calendario", 1.6)), t0 - 0.5)) if fotos.get("entrada") else 0.0
    js = f"""
const FX = {json.dumps({"T0": t0, "CTA": t_cta, "TOTAL": total, "ENT": bool(fotos.get("entrada")), "YE": ye,
                        "N": len(puentes), "CUM": cum, "IN": entradas, "CNT": bool(spec.get("contador"))})};
function fxKB(i, t) {{   // movimiento lento de la foto i: zoom de entrada, desplazamiento, zoom de salida, desplazamiento
  const a = TR[i][0], b = (i + 1 < FX.N ? TR[i + 1][0] : FX.CTA) + 0.45, u = suave((t - a) / (b - a));
  const m = i % 4;
  if (m === 0) return `scale(${{lerp(1.04, 1.14, u)}})`;
  if (m === 2) return `scale(${{lerp(1.15, 1.05, u)}})`;
  const s = m === 1 ? 1 : -1;
  return `scale(1.13) translateX(${{s * lerp(-3.2, 3.2, u)}}%)`;
}}
function fx(t) {{
  let k = -1, t0 = 0;
  TR.forEach(([a, b], i) => {{ if (t >= a) {{ k = i; t0 = a; }} }});
  if (t >= FX.CTA) k = -1;
  for (let i = 0; i < FX.N; i++) {{
    let o = 0;
    if (t < FX.CTA) {{ if (i === k) o = clamp((t - t0) / 0.45); else if (k >= 0 && i === k - 1) o = 1; }}
    else if (i === FX.N - 1) o = 1 - clamp((t - FX.CTA) / 0.45);
    const el = $('#ph' + i); el.style.opacity = o;
    if (o > 0) el.firstChild.style.transform = fxKB(i, t);
  }}
  if (FX.ENT) {{   // la entrada: hasta que entra la vista del año, y otra vez al final (el vídeo empalma consigo mismo)
    let oe = t < FX.T0 ? 1 - clamp((t - (FX.T0 - FX.YE)) / 0.4) : 0;
    if (t >= FX.TOTAL - 0.8) oe = clamp((t - (FX.TOTAL - 0.8)) / 0.45);
    $('#ph_e').style.opacity = oe; $('#ent').style.opacity = oe;
    $('#ph_e').firstChild.style.transform = `scale(${{t < FX.T0 ? lerp(1.03, 1.10, suave(t / FX.T0)) : 1.03}})`;
    if (t >= FX.CTA) $('.cta').style.opacity = 0;   // «Guárdalo» iba por debajo de la zona segura
  }}
  $$('.cap').forEach(el => {{ el.style.opacity = 0; }});
  $$('.pz').forEach((el, i) => {{
    const on = i === k ? clamp((t - t0 - 0.15) / 0.3) : 0;
    el.style.opacity = on;
    if (!on) return;
    const cp = el.querySelector('.cp'), v = el.children[1], u = ease((t - t0 - 0.3) / 0.5);
    cp.style.transform = `translateY(${{(1 - ease((t - t0 - 0.15) / 0.4)) * 30}}px)`;
    v.style.opacity = clamp(u * 2);
    const tipo = FX.IN[i];
    v.style.transform = tipo === 'sube' ? `translateY(${{(1 - u) * 160}}px)`
      : tipo === 'dcha' ? `translateX(${{(1 - u) * 260}}px) rotate(${{(1 - u) * 4}}deg)`
      : tipo === 'izda' ? `translateX(${{-(1 - u) * 260}}px) rotate(${{-(1 - u) * 4}}deg)`
      : `scale(${{0.6 + 0.4 * rebote(clamp((t - t0 - 0.3) / 0.5))}})`;
  }});
  if (FX.CNT) {{   // contador: aparece con el primer puente y suma al poco de entrar cada uno
    let o = t >= FX.T0 ? clamp((t - FX.T0 - 0.3) / 0.35) : 0;
    if (t >= FX.CTA) o *= 1 - clamp((t - FX.CTA) / 0.3);
    const c = $('#cnt'); c.style.opacity = o; c.style.transform = `translateY(${{(1 - ease(o)) * 40}}px)`;
    let j = -1; TR.forEach(([a], i) => {{ if (t >= a + 0.7) j = i; }});
    const [p, l] = j >= 0 ? FX.CUM[j] : [0, 0], [pp, pl] = j > 0 ? FX.CUM[j - 1] : [0, 0];
    $('#cnp').textContent = p; $('#cnl').textContent = l;
    const d = j >= 0 ? clamp((t - TR[j][0] - 0.7) / 0.45) : 1, bump = 1 + 0.32 * Math.sin(d * Math.PI);
    for (const [b, m, dv] of [['#cnp', '#cmp', p - pp], ['#cnl', '#cml', l - pl]]) {{
      $(b).style.transform = `scale(${{dv > 0 ? bump : 1}})`;
      const ma = $(m); ma.textContent = dv > 0 ? '+' + dv : '';
      ma.style.opacity = dv > 0 && d < 1 ? 1 - d : 0; ma.style.transform = `translateY(${{-d * 40}}px)`;
    }}
  }}
}}
{{ const base = escena; escena = t => {{ base(t); fx(t); }}; }}
"""
    return css, "".join(html), js


def _leyenda() -> str:
    return ('<span style="--c:var(--festivo)">festivo</span><span style="--c:var(--pide)">pides</span>'
            '<span style="--c:var(--libre)">libre</span>')


def html_calendario(spec: dict, t: dict, clase: dict[date, str], puentes: list[dict],
                    tramos: list[tuple[float, float]], t_cta: float, *, total: float | None = None,
                    fotos: dict | None = None) -> str:
    anio = int(spec["anio"])
    pres = spec.get("presentador")
    meses = []
    for m in range(1, 13):
        celdas = []
        primero, n = calendar.monthrange(anio, m)
        celdas += ['<i></i>'] * primero
        for dnum in range(1, n + 1):
            d = date(anio, m, dnum)
            c = clase.get(d) or ("fin" if d.weekday() >= 5 else "")
            celdas.append(f'<i class="{c}">{dnum}</i>')
        meses.append(f'<div class="mes" id="m{m}"><h3>{MESES[m - 1]}</h3><div class="dn">'
                     f'{"".join(f"<b>{x}</b>" for x in "LMXJVSD")}</div><div class="g">{"".join(celdas)}</div></div>')
    cap = "".join(f'<div class="cap" id="c{k}"><div class="n brico">{esc_html(p["nombre"])}</div>'
                  f'<div class="x">{re.sub(r"[*](.+?)[*]", lambda mm: f"<em>{mm.group(1)}</em>", esc_html(p["texto"]))}</div></div>'
                  for k, p in enumerate(puentes))
    g = "".join(f"<div>{re.sub(r'[*](.+?)[*]', lambda mm: f'<em>{mm.group(1)}</em>', esc_html(x))}</div>"
                for x in spec["gancho"]["lineas"])
    titulo = re.sub(r"[*](.+?)[*]", lambda mm: f"<em>{mm.group(1)}</em>", esc_html(spec["titulo"]))
    css = """
.cab{position:absolute;top:170px;left:40px;right:40px;text-align:center}
.cab h1{font-family:'Bricolage';font-weight:800;font-size:120px;line-height:.95;letter-spacing:-.03em}
.cab h1 em,.gan em{font-style:normal;color:var(--acento)} .cap em{font-style:normal;color:var(--cap-em,var(--acento))}
.gan{font-family:'Bricolage';font-weight:800;font-size:66px;line-height:1.05;margin-top:18px}
#cal{position:absolute;top:600px;left:24px;width:1032px;display:grid;grid-template-columns:repeat(4,1fr);gap:26px 16px;
transform-origin:0 0}
.mes h3{font-family:'Bricolage';font-weight:800;font-size:32px;margin-bottom:6px;letter-spacing:-.01em}
.dn,.g{display:grid;grid-template-columns:repeat(7,1fr);gap:3px}
.dn b{font-size:15px;color:var(--tenue);text-align:center;font-weight:800}
.g i{font-style:normal;font-size:20px;font-weight:700;color:var(--suave);height:36px;display:flex;align-items:center;
justify-content:center;border-radius:7px}
.g i.fin{color:var(--tenue)}
.g i.fest{background:var(--festivo);color:#fff}
.g i.pide{background:var(--pide);color:#1a1a1a}
.g i.libre{background:var(--libre);color:#0b1420}
.ley{position:absolute;top:1525px;left:40px;right:40px;display:flex;gap:26px;justify-content:center;font-size:30px;font-weight:700}
.ley span::before{content:'';display:inline-block;width:26px;height:26px;border-radius:7px;margin-right:10px;vertical-align:-5px;
background:var(--c)}
.pie{position:absolute;top:1575px;left:40px;right:40px;text-align:center;font-size:22px;color:var(--tenue);line-height:1.3}
#velo{position:absolute;left:0;right:0;top:0;height:640px;opacity:0;
background:linear-gradient(180deg,var(--velo,var(--fondo)) 0,var(--velo,var(--fondo)) 440px,rgba(0,0,0,0) 640px)}
.cap{position:absolute;top:190px;left:40px;right:40px;text-align:center;opacity:0;color:var(--cap,var(--texto));text-shadow:0 6px 30px rgba(0,0,0,.6)}
.cap .n{font-size:104px;line-height:1;letter-spacing:-.03em}
.cap .x{font-size:64px;font-weight:800;margin-top:14px;font-family:'Bricolage'}
.cta{position:absolute;top:1640px;left:0;right:0;text-align:center;font-family:'Bricolage';font-weight:800;font-size:56px;
color:var(--acento);opacity:0}
"""
    # Vista del año y encuadre de los zooms: [arriba del calendario, centro y alto de la zona del zoom]
    top, zona_y, zona_h = 600, 1060, 900
    lados: list[str] = []                       # lado de la mascota en cada puente (frase k+1; la 0 es el gancho)
    zonas: list = []                            # [centro, alto] del zoom de un puente si no es el general (avatar)
    if pres:
        # Con mascota (pies en y=1430, zona segura) el 4x3 a todo el ancho queda tapado abajo por ella (y lo que lleve):
        # 5 columnas y 3 huecos vacíos en la fila de abajo, del lado donde empieza; leyenda bajo el gancho, la fuente
        # bajo noviembre y diciembre, y los zooms en la franja libre entre el texto del puente y su cabeza.
        from engine.production.mascotas.presentador import x_pos
        dcha = x_pos(pres.get("pos", "dcha"), 880) >= 540
        huecos = ['<div class="mes"></div>'] * 3
        meses = meses + huecos if dcha else meses[:10] + huecos + meses[10:]
        top, zona_y, zona_h = 510, 690, 540
        from engine.production.mascotas.presentador import POS, directivas
        x = x_pos(pres.get("pos", "dcha"), POS["dcha"])
        for d in directivas(pres, len(puentes) + 2)[:len(puentes) + 1]:
            x = x_pos(d.get("pos"), x)
            lados.append("dcha" if x >= 540 else "izda")
        lados = lados[1:]
        if pres.get("avatar"):   # avatar humano: solo ocupa su esquina en las frases marcadas; en las demás, zoom grande
            marc = [bool(d.get("avatar")) for d in directivas(pres, len(puentes) + 2)[1:len(puentes) + 1]]
            zonas = [None if m else [1040, 860] for m in marc]
            lados = [la if m else None for la, m in zip(lados, marc)]
        css += (f"#cal{{top:{top}px;grid-template-columns:repeat(5,1fr);gap:22px 12px}}"
                ".mes h3{font-size:27px;margin-bottom:4px} .dn b{font-size:12px} .dn,.g{gap:2px}"
                ".g i{font-size:17px;height:31px;border-radius:6px}"
                ".ley{top:452px;font-size:26px;gap:22px}"
                f".pie{{top:1352px;font-size:20px;{'left:140px;text-align:left' if dcha else 'right:140px;text-align:right'};"
                f"{'right' if dcha else 'left'}:auto;width:420px}}"
                "#velo{height:440px;background:linear-gradient(180deg,var(--velo,var(--fondo)) 0,var(--velo,var(--fondo)) 380px,rgba(0,0,0,0) 440px)}\n")
    # Fondo con vida (engine/production/fondos.py, si la marca lo tiene): cada puente, el color y el dibujo de su mes
    # (el del primer festivo) o los suyos (`escena:` en el puente), con fundido; textos y velo se adaptan a la escena
    from engine.production import fondos
    cfg_f, fe = t.get("fondo_cfg") or {}, []
    if cfg_f and cfg_f.get("escenas", True):
        for k, p in enumerate(puentes):
            a, b = _d(p["desde"]), _d(p["hasta"])
            dias = [a + timedelta(i) for i in range((b - a).days + 1)]
            mes = next((d.month for d in dias if clase.get(d) == "fest"), a.month)
            e = fondos.escena_de(mes, p.get("escena"))
            tinta = e.get("tinta", "claro")
            fe.append({"de": e["de"], **fondos.TINTAS[tinta], "html": fondos.capa_escena(f"fe{k}", e),
                       "em": e.get("em") or ("#ffe27a" if tinta == "claro" else "#5a1a0a")})
    base = {"texto": t["texto"], "suave": t["suave"], "tenue": t["tenue"], "fondo": t["fondo"], "acento": t["acento"]}
    cuerpo = (f'{"".join(e["html"] for e in fe)}<div class="cab" id="cab"><h1>{titulo}</h1><div class="gan">{g}</div></div>'
              f'<div id="cal">{"".join(meses)}</div><div id="velo"></div>{cap}'
              f'<div class="ley" id="ley"><span style="--c:var(--festivo)">festivo</span><span style="--c:var(--pide)">'
              f'pide vacaciones</span><span style="--c:var(--libre)">libre</span></div>'
              f'<div class="pie" id="pie">{esc_html(spec.get("pie", ""))}</div>'
              f'<div class="cta">{esc_html((spec["cta"].get("texto") if isinstance(spec.get("cta"), dict) else spec.get("cta")) or "Guárdalo 📌")}</div>')
    js = f"""
const TR = {json.dumps(tramos)}, MS = {json.dumps([p["meses"] for p in puentes])}, CTA = {t_cta:.3f};
const TOP = {top}, ZY = {zona_y}, ZH = {zona_h}, LADO = {json.dumps(lados)}, ZONA = {json.dumps(zonas)};
const CAB_FIN = {json.dumps(bool((spec.get("cierre") or {}).get("cabecera")))};   // el titular vuelve en el plano final
const FE = {json.dumps([{c: v for c, v in e.items() if c != "html"} for e in fe])}, BASE = {json.dumps(base)};
let R = null;
function cajas() {{  // posición de cada mes sin zoom (se mide una vez)
  R = {{}}; const cal = $('#cal'); const c0 = cal.getBoundingClientRect();
  for (let m = 1; m <= 12; m++) {{ const r = $('#m' + m).getBoundingClientRect();
    R[m] = [r.left - c0.left, r.top - c0.top, r.width, r.height]; }}
}}
function vista(k) {{  // [escala, x, y] que encuadra los meses del puente k en la zona central
  if (k < 0) return [1, 24, TOP];
  const ms = MS[k].map(m => R[m]);
  const x0 = Math.min(...ms.map(r => r[0])), y0 = Math.min(...ms.map(r => r[1]));
  const x1 = Math.max(...ms.map(r => r[0] + r[2])), y1 = Math.max(...ms.map(r => r[1] + r[3]));
  if (LADO[k] && y1 - y0 > 1.5 * R[1][3]) {{     // dos filas (octubre y noviembre): alto, en la mitad libre de la mascota
    const s = Math.min(660 / (x1 - x0), 1000 / (y1 - y0), 3.2), cx = LADO[k] === 'dcha' ? 370 : 710;
    return [s, cx - s * (x0 + x1) / 2, 925 - s * (y0 + y1) / 2];
  }}
  const [zy, zh] = ZONA[k] || [ZY, ZH];
  const s = Math.min(980 / (x1 - x0), zh / (y1 - y0), 3.2);
  return [s, 540 - s * (x0 + x1) / 2, zy - s * (y0 + y1) / 2];
}}
function escena(t) {{
  if (!R) cajas();
  let k = -1, t0 = 0;
  TR.forEach(([a, b], i) => {{ if (t >= a) {{ k = i; t0 = a; }} }});
  if (t >= CTA) {{ k = -1; t0 = CTA; }}
  const prev = k >= 0 ? (k > 0 ? k - 1 : -1) : (t >= CTA ? TR.length - 1 : -1);
  const u = ease((t - t0) / 0.7);
  if (FE.length) {{   // color de la escena: entra en 0,45 s y cruza con el de la anterior; textos y velo, a juego
    const v = clamp((t - t0) / 0.45), RS = document.documentElement.style, e = k >= 0 ? FE[k] : null;
    FE.forEach((x, i) => {{ $('#fe' + i).style.opacity = i === k ? v : (i === prev ? 1 - v : 0); }});
    for (const c of ['texto', 'suave', 'tenue']) RS.setProperty('--' + c, e ? e[c] : BASE[c]);
    RS.setProperty('--velo', e ? e.de : BASE.fondo); RS.setProperty('--cap', e ? '#fff' : BASE.texto);
    RS.setProperty('--cap-em', e ? e.em : BASE.acento);
  }}
  const [s0, x0, y0] = vista(t < TR[0][0] ? -1 : prev), [s1, x1, y1] = vista(k);
  const s = lerp(s0, s1, u), x = lerp(x0, x1, u), y = lerp(y0, y1, u);
  $('#cal').style.transform = `translate(${{x - 24}}px, ${{y - TOP}}px) scale(${{s}})`;
  // meses que no tocan, atenuados durante el zoom; velo arriba para leer el texto
  const zoom = clamp((s - 1) / 0.6);
  for (let m = 1; m <= 12; m++) {{ const on = k >= 0 && MS[k].includes(m), antes = prev < 0 || MS[prev].includes(m);
    const a = k >= 0 ? (on ? 1 : (antes ? lerp(1, 0.12, u) : 0.12)) : lerp(0.12, 1, t >= CTA ? u : 1);
    $('#m' + m).style.opacity = t < TR[0][0] ? 1 : a; }}
  $('#velo').style.opacity = zoom;
  const fuera = k >= 0 ? (k === 0 ? 1 - u : 0) : (t >= CTA ? u : 1);   // leyenda: fuera durante los zooms
  $('#cab').style.opacity = Math.max(clamp(1 - (t - TR[0][0]) / 0.3), CAB_FIN && t >= CTA ? u : 0);
  $('#ley').style.opacity = fuera; $('#pie').style.opacity = fuera;
  $$('.cap').forEach((el, i) => {{ const on = i === k ? clamp((t - t0 - 0.25) / 0.3) : 0;
    el.style.opacity = on; el.style.transform = `translateY(${{(1 - on) * 30}}px)`; }});
  const c = clamp((t - CTA - 0.4) / 0.3); $('.cta').style.opacity = c;
  $('.cta').style.transform = `scale(${{0.85 + 0.15 * rebote(c)}})`;
}}
"""
    if fotos:   # rediseño con fotos (opcional): capa encima, el calendario de debajo no cambia
        c2, h2, j2 = _capa_fotos(spec, clase, puentes, tramos, t_cta, float(total or 0), fotos)
        css, cuerpo, js = css + c2, cuerpo + h2, js + j2
    return es.pagina(t, cuerpo, css=css, js=js)


def caption(spec: dict, puentes: list[dict]) -> str:
    lineas = [spec.get("caption_linea1") or re.sub(r"[*]", "", spec["titulo"]), ""]
    for p in puentes:
        a, b = _d(p["desde"]), _d(p["hasta"])
        lineas.append(f"📅 {p['nombre']}: del {a.day}/{a.month} al {b.day}/{b.month} → pide {p['pide']}, "
                      f"{p['libres']} días libres")
    if spec.get("caption_notas"):
        lineas += [""] + spec["caption_notas"]
    lineas += ["", spec.get("pregunta", "¿Cuál vas a coger? 👇"), "", " ".join(spec.get("hashtags", [])[:5])]
    if spec.get("fuentes"):
        lineas += ["", "Fuente: " + ", ".join(spec["fuentes"])]
    return "\n".join(lineas)


def _fotos(spec: dict, base: Path, puentes: list[dict], out_dir: Path) -> tuple[dict | None, str]:
    """Fotos del rediseño (`entrada.foto` y `foto:` en cada puente, rutas relativas al spec; `foco:` [x, y] o el de
    fotos/_fotos.json): recortadas a vertical en <salida>/_fotos. Devuelve ({entrada, puentes}, línea de créditos del
    post con autor y licencia de fotos/_fotos.json) o (None, "") si el spec no lleva fotos."""
    con = [bool(p.get("foto")) for p in puentes]
    ent = spec.get("entrada") or {}
    if not any(con) and not ent:
        return None, ""
    if not all(con):
        raise ValueError(f"puentes sin `foto:` ({[p['nombre'] for p, c in zip(puentes, con) if not c]}): con fotos, "
                         "todos la llevan")
    reg: dict = {}
    usadas = []

    def prep(ruta: str, foco) -> str:
        src = (base / ruta).resolve()
        if not src.exists():
            raise FileNotFoundError(f"no existe la foto {src}")
        rp = src.parent / "_fotos.json"
        if rp not in reg:
            reg[rp] = json.loads(rp.read_text(encoding="utf-8")) if rp.exists() else {}
        ficha = reg[rp].get(src.name) or {}
        usadas.append(ficha)
        f = tuple(foco or ficha.get("foco") or (0.5, 0.5))
        return es.preparar_foto(src, out_dir / "_fotos", f, escala=1.2)

    fx = {"entrada": prep(ent["foto"], ent.get("foco")) if ent.get("foto") else None,
          "puentes": [prep(p["foto"], p.get("foco")) for p in puentes]}
    from engine.production import fotos_commons as fc
    fichas = [{"autor": f["autor"], "licencia": (f.get("fuente") or "").split(", ", 1)[-1]}
              for f in usadas if f.get("autor")]
    return fx, fc.credito(fichas)


def producir(spec_path: Path, *, brand: str = "ejemplo", log: Any = None) -> Path:
    spec = yaml.safe_load(Path(spec_path).read_text(encoding="utf-8"))
    vid = spec["id"]
    out_dir = salida_pieza(brand, vid)
    out_dir.mkdir(parents=True, exist_ok=True)
    t = tema_de(spec, brand)
    clase, _, puentes = calcular(spec)
    vz = es.voces([spec["gancho"]["voz"]] + [p["voz"] for p in puentes] + [spec["cierre"]["voz"]], spec, brand, out_dir)
    # silencio entre frases: antes de la voz de cada puente (mientras entra el zoom) y después. `pausas` en el spec
    # lo acorta (el autor, 23-oct: «hace muchas pausas»)
    pa = spec.get("pausas") or {}
    antes, despues = float(pa.get("antes", 0.35)), float(pa.get("despues", 0.3))
    inicios, tramos = [0.05], []
    cur = 0.05 + vz[0]["dur"] + float(pa.get("gancho", 0.25))
    for k in range(len(puentes)):
        inicios.append(cur + antes)
        tramos.append((round(cur, 3), round(cur + antes + vz[k + 1]["dur"] + despues, 3)))
        cur = tramos[-1][1]
    inicios.append(cur + 0.2)
    total = round(cur + 0.2 + vz[-1]["dur"] + 1.5, 3)
    fx, creditos = _fotos(spec, Path(spec_path).parent, puentes, out_dir)
    html = html_calendario(spec, t, clase, puentes, tramos, round(cur, 3), total=total, fotos=fx)
    video = out_dir / "_video.mp4"
    frame0 = es.render([{"html": html, "dur": total, "transicion": "corte"}], video, acento=t["acento"], loop=False, log=log)
    portada = out_dir / f"{vid}_portada.png"
    frame0.save(portada)
    # `sfx_zoom: <efecto>` (opcional): un sonido al entrar en cada puente (piezas sin mascota no tienen los de sus gestos)
    efectos = [(str(spec["sfx_zoom"]), a + 0.05, -8) for a, _ in tramos] if spec.get("sfx_zoom") else None
    final, _, musica = es.montar(video, [(x["clip"], s) for x, s in zip(vz, inicios)], spec, total, out_dir, loop=False,
                                 efectos=efectos)
    video.unlink(missing_ok=True)
    es.publicacion(spec, out_dir, caption(spec, puentes), musica, portada=portada, creditos_fotos=creditos)
    if log:
        log.info("puentes_ok", extra={"id": vid, "duracion_s": total})
    return final
