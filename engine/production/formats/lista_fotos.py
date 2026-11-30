"""Formato LISTA CON FOTOS (motor `escenas`): un sitio por escena a pantalla completa.

Para "multas que te pueden poner de turista", "pueblos que en invierno…", etc. Sigue la
estructura v2 aprendida con r01: imagen real a sangre desde el fotograma 0, el dato
fuerte en grande, sin tarjetas ni cajas detrás del texto (degradado oscuro abajo para
leer), una pieza por escena con contador "3/8" y una lista final que se guarda.

Escenas:
  1. gancho: la mejor foto a pantalla completa con el titular gigante (p. ej. "MULTAS DE
     HASTA 60.000 €") y la promesa; la voz arranca con ese dato;
  2. un ítem por escena: fotos con zoom lento (si hay varias, cambian al empezar frase),
     lugar con bandera, título, la CIFRA enorme (cuenta hacia arriba cuando la voz dice
     el número) y una nota corta;
  3. cierre: lista completa sobre el fondo del tema (lo que se guarda) + llamada a comentar.

Fotos de Wikimedia Commons fijadas por nombre ("File:…") con foco; crédito automático.

Spec (YAML, `<id>.lista.yaml`):
    id, tema, titulo, firma
    gancho: {foto, foco, lineas: ["…", "*60.000 €*"], promesa, voz}
    items: [{lugar, cc, etiqueta, titulo, cifra, cifra_pre ("hasta"), contar (false = sin cuenta), cifra_cierre (en la
             lista final, si la cifra sola no se entiende: «12» → «12 M luces»), nota, nota_caption,
             fotos: [{foto, foco}], voz, texto_y (opcional)}]
      `cc` (bandera) es opcional desde el 26-oct-2026: en una lista de sitios de una misma ciudad la bandera no dice
      nada. En su lugar (o además) `etiqueta`, un texto corto en una pastilla del color de acento: el barrio
      («Moncloa»), «GRATIS»… Sin ninguno de los dos, solo el nombre del sitio.
    cierre: {titulo, voz}, cta
    caption_linea1, caption_notas, pregunta, hashtags, fuentes, musica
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

_NUMEROS = re.compile(r"^(\d|cien|ciento|doscient|trescient|cuatrocient|quinient|seiscient|setecient|ochocient|"
                      r"novecient|mil|diez|veinte|treinta|cuarenta|cincuenta|sesenta|setenta|ochenta|noventa|"
                      r"once|doce|quince|uno|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|enero|febrero|marzo|"
                      r"abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)", re.I)


def _resalta(txt: str) -> str:
    return re.sub(r"[*](.+?)[*]", lambda m: f"<em>{m.group(1)}</em>", esc_html(txt))


def _t_cifra(palabras: list[dict], defecto: float = 0.6) -> float:
    """Cuándo dice la voz el número (primera palabra numérica o de fecha), para que la
    cifra salte en pantalla a la vez."""
    for w in palabras:
        if _NUMEROS.match(w["text"].strip(",.:;…¿?¡!")):
            return w["start"]
    return defecto


CSS_FOTO = """
.grad{position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,.35) 0%,rgba(0,0,0,0) 22%,
rgba(0,0,0,0) 45%,rgba(0,0,0,.78) 82%,rgba(0,0,0,.85) 100%)}
.cont{position:absolute;right:56px;top:190px;font-family:'Bricolage';font-weight:800;font-size:54px;color:#fff;
text-shadow:0 4px 20px rgba(0,0,0,.6)}
.txt{position:absolute;left:60px;right:120px;color:#fff;text-shadow:0 4px 24px rgba(0,0,0,.65)}
.lugar{display:flex;align-items:center;gap:18px;font-size:46px;font-weight:800;letter-spacing:.02em;text-transform:uppercase}
.lugar img{height:50px;width:75px;object-fit:cover;border-radius:7px;box-shadow:0 4px 14px rgba(0,0,0,.5)}
.tit{font-family:'Bricolage';font-weight:800;font-size:76px;line-height:1.0;letter-spacing:-.02em;margin-top:14px}
.cifra{font-family:'Bricolage';font-weight:800;font-size:200px;line-height:.95;letter-spacing:-.03em;color:var(--acento);
margin-top:10px;-webkit-text-stroke:4px rgba(0,0,0,.55);paint-order:stroke fill}
.cifra .pre{font-size:64px;color:#fff;-webkit-text-stroke:0;letter-spacing:0}
.nota{font-size:38px;font-weight:600;color:#e8e8e8;margin-top:8px}
.titular{position:absolute;left:50px;right:50px;text-align:center;color:#fff;font-family:'Bricolage';font-weight:800;
font-size:118px;line-height:.98;letter-spacing:-.03em;-webkit-text-stroke:5px rgba(0,0,0,.8);paint-order:stroke fill;
text-shadow:0 10px 40px rgba(0,0,0,.7)}
.titular em{font-style:normal;color:var(--acento)}
.promesa{position:absolute;left:0;right:0;text-align:center;font-size:48px;font-weight:800;color:var(--acento);
text-shadow:0 4px 20px rgba(0,0,0,.9)}
"""


# Pastilla de `etiqueta` (barrio, «GRATIS»…), solo si algún ítem la lleva: el CSS de las piezas con bandera no cambia
_CSS_ETQ = """
.etq{display:inline-block;background:var(--acento);color:#111;font-size:30px;font-weight:800;letter-spacing:.03em;
padding:6px 16px 7px;border-radius:12px;text-shadow:none;box-shadow:0 4px 14px rgba(0,0,0,.45);white-space:nowrap}
.f .etq{font-size:22px;padding:4px 10px;border-radius:9px;min-width:69px;text-align:center}
"""


def _marca_lugar(it: dict) -> str:
    """Bandera (`cc`) y/o pastilla (`etiqueta`) delante del nombre del sitio; nada si no hay ninguna (26-oct-2026)."""
    marca = f'<img src="{es.bandera_src(it["cc"])}">' if it.get("cc") else ""
    if it.get("etiqueta"):
        marca += f'<span class="etq">{esc_html(it["etiqueta"])}</span>'
    return marca


def _fotos_html(fotos: list[str]) -> str:
    return "".join(f'<div class="foto" id="ph{k}"><img src="{u}"></div>' for k, u in enumerate(fotos))


JS_FOTOS = """
function fotos(t, dur, cortes) {   // zoom lento continuo; las siguientes entran con fundido corto en sus cortes
  $$('.foto').forEach((el, k) => {
    const t0 = k === 0 ? 0 : cortes[k - 1];
    el.style.opacity = k === 0 ? 1 : clamp((t - t0) / 0.25);
    el.querySelector('img').style.transform = `scale(${lerp(1.0, 1.09, suave((t - t0 + 0.6) / (dur + 0.6)))})`;
  });
}
"""


def _lados(spec: dict, n: int) -> list[str | None]:
    """Lado de la mascota (presentador) en cada una de las `n` frases: None sin presentador, 'dcha' o 'izda'."""
    pres = spec.get("presentador")
    if not pres:
        return [None] * n
    from engine.production.mascotas.presentador import POS, directivas, x_pos
    x, out = x_pos(pres.get("pos", "dcha"), POS["dcha"]), []
    for d in directivas(pres, n):
        x = x_pos(d.get("pos"), x)
        out.append("dcha" if x >= 540 else "izda")
    return out


def _css_lado(lado: str | None) -> str:
    """Con presentador: la app tapa lo de debajo de y≈1450 y los botones (x > ~950 desde y≈850), y la mascota ocupa su
    esquina por encima (pies en y=1430). El texto del sitio sube y se queda en la otra mitad, con el degradado más arriba
    para que se lea sobre la foto (22-oct-2026)."""
    if not lado:
        return ""
    margen = "right:420px" if lado == "dcha" else "left:420px;right:150px"
    return (f".txt{{{margen}}}"
            ".grad{background:linear-gradient(180deg,rgba(0,0,0,.35) 0%,rgba(0,0,0,0) 16%,rgba(0,0,0,.2) 30%,"
            "rgba(0,0,0,.72) 52%,rgba(0,0,0,.82) 100%)}")


_CSS_CAL = """
.calg{display:flex;justify-content:center;gap:14px;margin-top:26px;-webkit-text-stroke:0;text-shadow:none}
.calg .d{width:132px;border-radius:22px;padding:10px 0 12px;background:rgba(255,255,255,.14);box-shadow:0 10px 30px rgba(0,0,0,.45)}
.calg .s{font-family:Inter,sans-serif;font-size:30px;font-weight:800;letter-spacing:.04em;opacity:.85}
.calg .n{font-size:86px;line-height:1;letter-spacing:-.02em}
.calg .fest{background:var(--festivo)} .calg .pide{background:var(--pide);color:#1a1a1a} .calg .libre{background:var(--libre);color:#0b1420}
.calnota{font-family:Inter,sans-serif;font-size:32px;font-weight:700;letter-spacing:0;line-height:1.2;margin-top:16px;
-webkit-text-stroke:0;text-shadow:0 3px 14px rgba(0,0,0,.9)}
"""


def _calendario(g: dict) -> str:
    """Tira de días del gancho (`gancho.calendario: {dias: [{d: 5, s: "S", c: libre|fest|pide}], nota}`): se ve desde el
    fotograma 0, como el calendario de los puentes (lo que se guarda)."""
    cal = g.get("calendario")
    if not cal:
        return ""
    dias = "".join(f'<div class="d {esc_html(x.get("c", ""))}"><div class="s">{esc_html(x.get("s", ""))}</div>'
                   f'<div class="n">{esc_html(str(x["d"]))}</div></div>' for x in cal["dias"])
    nota = f'<div class="calnota">{_resalta(cal["nota"])}</div>' if cal.get("nota") else ""
    return f'<div class="calg">{dias}</div>{nota}'


def html_gancho(spec: dict, t: dict, foto: str, dur: float) -> str:
    g = spec["gancho"]
    lineas = "".join(f"<div>{_resalta(x)}</div>" for x in g["lineas"]) + _calendario(g)
    promesa = esc_html(g.get("promesa", ""))
    if spec.get("presentador"):   # con mascota: la promesa va justo debajo del titular (sigue su alto), no fija en y=960,
        # que con un titular de 3 líneas caía detrás de la cabeza de la mascota (a05, 23-oct-2026)
        cuerpo = (f'{_fotos_html([foto])}<div class="grad"></div><div class="titular" id="tit" style="top:{int(g.get("y", 380))}px">'
                  f'{lineas}' + (f'<div class="promesa" style="position:static;margin-top:30px;-webkit-text-stroke:0;'
                                 f'font-family:Inter,sans-serif;letter-spacing:0;line-height:1.15">{promesa}</div>' if promesa else "")
                  + '</div>')
    else:
        cuerpo = (f'{_fotos_html([foto])}<div class="grad"></div><div class="titular" id="tit" style="top:700px">{lineas}</div>'
                  f'<div class="promesa" style="top:1300px">{promesa}</div>')
    js = JS_FOTOS + f"""
function escena(t) {{ fotos(t, {dur:.3f}, []);
  $('#tit').style.transform = `scale(${{1 + 0.04 * (1 - ease(t / 0.4))}})`; }}
"""
    return es.pagina(t, cuerpo, css=CSS_FOTO + _CSS_CAL, js=js)


def html_item(it: dict, t: dict, fotos: list[str], dur: float, cortes: list[float], t_cifra: float,
              n: int, total_n: int, lado: str | None = None) -> str:
    y = int(it.get("texto_y", 720 if lado else 1000))
    cifra = it.get("cifra", "")
    m = re.match(r"^(\D*?)([\d.]+)(.*)$", cifra) if it.get("contar", True) else None
    pre, num, post = (m.group(1), m.group(2), m.group(3)) if m else ("", "", cifra)
    if it.get("cifra_pre") and len(it["cifra_pre"]) <= 2:  # símbolo ("≈"): al tamaño de la cifra
        pre = esc_html(it["cifra_pre"]) + esc_html(pre)
    elif it.get("cifra_pre"):  # "hasta" en pequeño delante de la cifra
        pre = f'<span class="pre">{esc_html(it["cifra_pre"])} </span>' + esc_html(pre)
    else:
        pre = esc_html(pre)
    cuerpo = (f'{_fotos_html(fotos)}<div class="grad"></div><div class="cont">{n}/{total_n}</div>'
              f'<div class="txt" style="top:{y}px">'
              f'<div class="lugar" id="lug">{_marca_lugar(it)}{esc_html(it["lugar"])}</div>'
              f'<div class="tit" id="tit">{_resalta(it["titulo"])}</div>'
              f'<div class="cifra" id="cif">{pre}<span id="num"></span>{esc_html(post)}</div>'
              f'<div class="nota" id="nota">{esc_html(it.get("nota", ""))}</div></div>')
    js = JS_FOTOS + f"""
const NUM = {json.dumps(num)}, TC = {t_cifra:.3f};
const VAL = parseFloat(NUM.replace(/\\./g, '')) || 0, DEC = 0;
function escena(t) {{
  fotos(t, {dur:.3f}, {json.dumps(cortes)});
  entra($('#lug'), t, 0.05, 0.35, 30); entra($('#tit'), t, 0.15, 0.35, 40);
  const u = (t - TC) / 0.5;
  const c = $('#cif'); c.style.opacity = clamp(u * 4); c.style.transform = `scale(${{0.7 + 0.3 * rebote(u)}})`;
  c.style.transformOrigin = 'left center';
  $('#num').textContent = NUM ? (u >= 1 ? NUM : num(Math.round(VAL * ease(u)))) : '';
  entra($('#nota'), t, TC + 0.35, 0.35, 20);
}}
"""
    return es.pagina(t, cuerpo, css=CSS_FOTO + _css_lado(lado) + (_CSS_ETQ if it.get("etiqueta") else ""), js=js)


def _icono_cierre(it: dict) -> str:
    """En la lista final, la bandera; sin bandera, la etiqueta en pequeño; si no, nada."""
    if it.get("cc"):
        return f'<img src="{es.bandera_src(it["cc"])}">'
    return f'<span class="etq">{esc_html(it["etiqueta"])}</span>' if it.get("etiqueta") else ""


def html_cierre(spec: dict, t: dict, t_cta: float) -> str:
    items = spec["items"]
    filas = "".join(
        f'<div class="f" id="r{k}">{_icono_cierre(it)}<div class="q"><b>{esc_html(it["lugar"])}</b>'
        f'<span>{esc_html(re.sub(r"[*]", "", it["titulo"]))}</span></div><div class="c brico">{esc_html(it.get("cifra_cierre") or it.get("cifra", ""))}</div></div>'
        for k, it in enumerate(items))
    css = f"""
.cab{{position:absolute;top:190px;left:56px;right:56px;font-family:'Bricolage';font-weight:800;font-size:72px;line-height:1;
letter-spacing:-.03em}}
.cab em{{font-style:normal;color:var(--acento)}}
.lista{{position:absolute;top:{330 if len(items) <= 8 else 310}px;left:56px;right:{150 if spec.get("presentador") else 56}px}}
.f{{display:flex;align-items:center;gap:22px;height:{min(140, 1150 // max(1, len(items)))}px;border-bottom:1px solid rgba(255,255,255,.08)}}
.f img{{height:46px;width:69px;object-fit:cover;border-radius:6px}}
.f .q{{flex:1;display:flex;flex-direction:column;line-height:1.12}}
.f .q b{{font-size:34px;text-transform:uppercase;letter-spacing:.02em}}
.f .q span{{font-size:30px;color:var(--suave)}}
.f .c{{font-size:52px;color:var(--acento);white-space:nowrap}}
.cta{{position:absolute;top:1525px;left:0;right:0;text-align:center;font-family:'Bricolage';font-weight:800;font-size:58px;
color:var(--acento)}}
"""
    js = f"""
function escena(t) {{ $$('.f').forEach((el, k) => entra(el, t, 0.05 + k * 0.06, 0.3, 24));
  const c = clamp((t - {t_cta:.3f}) / 0.3); $('.cta').style.opacity = c;
  $('.cta').style.transform = `scale(${{0.85 + 0.15 * rebote(c)}})`; }}
"""
    cuerpo = (f'<div class="cab">{_resalta(spec["cierre"].get("titulo", spec["titulo"]))}</div><div class="lista">{filas}</div>'
              f'<div class="cta">{esc_html((spec["cta"].get("texto") if isinstance(spec.get("cta"), dict) else spec.get("cta")) or "¿Conocías alguna? Comenta 👇")}</div>')
    if any(it.get("etiqueta") and not it.get("cc") for it in items):
        css += _CSS_ETQ
    return es.pagina(t, cuerpo, css=css, js=js)


def caption(spec: dict) -> str:
    # sin `cc` (sitios de una misma ciudad), una chincheta en vez de la bandera
    band = lambda cc: "".join(chr(0x1F1E6 + ord(ch) - ord("a")) for ch in cc.lower()) if cc else "📍"  # noqa: E731
    lineas = [spec.get("caption_linea1") or re.sub(r"[*]", "", spec["titulo"]), ""]
    for it in spec["items"]:
        nota = f" ({it['nota_caption']})" if it.get("nota_caption") else (f" ({it['nota']})" if it.get("nota") else "")
        lineas.append(f"{band(it.get('cc'))} {it['lugar']}: {re.sub(r'[*]', '', it['titulo'])} → {it.get('cifra', '')}{nota}")
    if spec.get("caption_notas"):
        lineas += [""] + spec["caption_notas"]
    lineas += ["", spec.get("pregunta", "¿Conocías alguna? Comenta 👇"), "", " ".join(spec.get("hashtags", [])[:5])]
    if spec.get("fuentes"):
        lineas += ["", "Fuentes: " + ", ".join(spec["fuentes"])]
    return "\n".join(lineas)


def producir(spec_path: Path, *, brand: str = "ejemplo", log: Any = None) -> Path:
    spec = yaml.safe_load(Path(spec_path).read_text(encoding="utf-8"))
    vid = spec["id"]
    out_dir = salida_pieza(brand, vid)
    out_dir.mkdir(parents=True, exist_ok=True)
    t = tema_de(spec)
    items = spec["items"]
    g = spec["gancho"]
    # la lista final pone a cada sitio su cifra: sin ella la fila sale en blanco (pasó en a02 con Peñíscola y Setenil).
    # Se para antes de gastar voces; si el sitio no tiene número, un dato corto en `cifra_cierre` («1294», «bajo la roca»)
    vacios = [it["titulo"] for it in items if not str(it.get("cifra_cierre") or it.get("cifra") or "").strip()]
    if vacios:
        raise ValueError(f"{vid}: sin cifra para la lista final: {', '.join(vacios)}. Pon `cifra` o `cifra_cierre`")

    titulos = [g["foto"]] + [f["foto"] for it in items for f in it["fotos"]]
    # fotos propias o de otro banco con licencia libre (p. ej. un fotograma 4K de un vídeo de Pexels): "local:<ruta del
    # repo>" y su crédito en `fotos_locales: {"local:…": {autor, fuente}}`; el resto, de Commons por su nombre
    locales = {ti: {"archivo": str(repo_root() / ti.removeprefix("local:")), **(spec.get("fotos_locales") or {}).get(ti, {})}
               for ti in titulos if ti.startswith("local:")}
    fichas = {**fc.por_titulo(list(dict.fromkeys(ti for ti in titulos if ti not in locales)), out_dir / "commons"), **locales}
    prep = lambda f: es.preparar_foto(fichas[f["foto"]]["archivo"], out_dir / "fotos", tuple(f.get("foco", (0.5, 0.5))))  # noqa: E731

    vz = es.voces([g["voz"]] + [it["voz"] for it in items] + [spec["cierre"]["voz"]], spec, brand, out_dir)
    off = 0.15
    escenas, inicios = [], []
    d_g = round(vz[0]["dur"] + 0.2, 3)
    escenas.append({"html": html_gancho(spec, t, prep({"foto": g["foto"], "foco": g.get("foco", (0.5, 0.5))}), d_g),
                    "dur": d_g, "transicion": "corte"})
    inicios.append(0.05)
    acum = d_g
    lados = _lados(spec, len(items) + 2)   # gancho, sitios y cierre
    # cola tras la voz de cada sitio: 0,3 s; `video.cierre` la acorta (m10, 26-oct-2026: con 0,3 fijos, pausas del 9 %)
    cierre = (spec.get("video") or {}).get("cierre")
    cola = 0.3 if cierre is None else max(0.05, 0.3 + float(cierre))
    for k, it in enumerate(items):
        v = vz[k + 1]
        d = round(max(v["dur"] + off + cola, 2.3), 3)
        fotos = [prep(f) for f in it["fotos"]]
        # varias fotos: cambian al empezar frase (si no hay frases, a partes iguales)
        frases = [tr["start"] + off for tr in v["trozos"][1:]]
        cortes = [round(frases[min(len(frases) - 1, int(j * len(frases) / len(fotos)))], 3) if frases
                  else round(d * j / len(fotos), 3) for j in range(1, len(fotos))]
        escenas.append({"html": html_item(it, t, fotos, d, cortes, _t_cifra(v["palabras"]) + off, k + 1, len(items),
                                          lado=lados[k + 1]),
                        "dur": d, "transicion": "empuje"})
        inicios.append(acum + off)
        acum += d
    vc = vz[-1]
    d_c = round(vc["dur"] + off + 1.4, 3)
    escenas.append({"html": html_cierre(spec, t, off + vc["dur"] * 0.4), "dur": d_c, "transicion": "empuje"})
    inicios.append(acum + off)
    total = acum + d_c

    video = out_dir / "_video.mp4"
    # bucle (video.loop): el final se funde con el fotograma 0 y sin barra de progreso (la frase del cierre enlaza con
    # la del gancho), como en explica
    bucle = bool((spec.get("video") or {}).get("loop", False))
    frame0 = es.render(escenas, video, acento=t["acento"], loop=bucle, barra=not bucle, log=log)
    portada = out_dir / f"{vid}_portada.png"
    frame0.save(portada)
    final, _, musica = es.montar(video, [(x["clip"], s) for x, s in zip(vz, inicios)], spec, total, out_dir, loop=bucle)
    video.unlink(missing_ok=True)
    creditos = fc.credito([{**fichas[ti], **({"autor": spec.get("autores", {}).get(ti)} if spec.get("autores", {}).get(ti) else {})}
                           for ti in dict.fromkeys(titulos) if ti not in locales])
    otras = list(dict.fromkeys(f"{v.get('autor', '?')} ({v.get('fuente', '')})".replace(" ()", "") for v in locales.values()))
    if otras:
        creditos = (creditos + " · " if creditos else "📷 ") + ", ".join(otras)
    es.publicacion(spec, out_dir, caption(spec), musica, portada=portada, creditos_fotos=creditos)
    if log:
        log.info("lista_fotos_ok", extra={"id": vid, "duracion_s": round(total, 1)})
    return final
