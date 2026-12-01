"""Comando único para las piezas de cualquier marca (estructura brands/<marca>/piezas/<id>/).

    scripts\\python-gpu.cmd scripts\\pieza.py estado [marca]               # tabla: qué hay, en qué estado y qué falta subir
    scripts\\python-gpu.cmd scripts\\pieza.py previa <marca> <id> [--escenas 1,3]   # fotogramas clave de cada escena en segundos, sin render (explica)
    scripts\\python-gpu.cmd scripts\\pieza.py render <marca> <id>          # renderiza (el formato sale de `formato:` en pieza.yaml)
    scripts\\python-gpu.cmd scripts\\pieza.py rehacer <marca> <id> | --pendientes   # lo editado en el panel (ficha.edicion), sin IA
    scripts\\python-gpu.cmd scripts\\pieza.py textos <marca> <id>          # regenera solo los textos de publicación
    scripts\\python-gpu.cmd scripts\\pieza.py marcar <marca> <id> <canal> <estado> [--url U] [--fecha AAAA-MM-DD] [--via manual|api]
    scripts\\python-gpu.cmd scripts\\pieza.py nueva <marca> <id> --formato explica --titulo "…"   # local: --angulo X (esqueleto del ángulo)
    scripts\\python-gpu.cmd scripts\\pieza.py gestos <marca> [<id>]        # portada: primer gesto de las últimas piezas y los libres
    scripts\\python-gpu.cmd scripts\\pieza.py arranque <marca>            # al empezar una pieza: mascota, voz, mundos, música, CTA, ids

Estados de la pieza (`ficha.estado`): idea → aprobada → produccion → revision → lista → programada → publicada | descartada
Estados por canal (`ficha.canales.<canal>.estado`): pendiente → programado → publicado (o "no" si ese canal no toca).
Publicar por API: scripts/publicar_infografia.py (marca el canal como publicado en la ficha).
"""

from __future__ import annotations

import argparse
import datetime as dt
import importlib
import os
import re
import subprocess
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from dotenv import load_dotenv  # noqa: E402

load_dotenv(_REPO_ROOT / ".env", override=True)

from engine.core import fichas  # noqa: E402

MODULOS = {"elige": "elige_uno", "ranking": "ranking", "lista": "lista_fotos", "meses": "meses",
           "puentes": "puentes", "explica": "explica", "comparativa": "comparativa",
           "largo": "largo",   # largo: vídeo de YouTube 16:9 por capítulos (28-oct-2026)
           "infografia": "infografia",   # restaurantes del censo (7-nov-2026: antes solo con run_infografia.py render)
           "local": "local",   # un solo sitio, 15-25 s, con la mascota (10-nov-2026; formats/LOCAL_SKILL.md)
           "carrusel": "carrusel"}   # carrusel de Instagram 1080x1350, sin vídeo (10-nov-2026; formats/CARRUSEL_SKILL.md)
ESCENAS = {"elige", "ranking", "lista", "meses", "puentes", "explica"}


def cmd_estado(marca: str | None) -> int:
    for m, piezas in fichas.todas(marca).items():
        print(f"\n== {m} ({len(piezas)} piezas)")
        for p in sorted(piezas, key=lambda x: (x["ficha"].get("fecha_prevista") or "9999", x["id"])):
            f = p["ficha"]
            canales = " ".join(f"{c}:{(v or {}).get('estado', '-')[:4]}" for c, v in (f.get("canales") or {}).items())
            print(f"  {str(f.get('fecha_prevista') or '—'):10} {f.get('estado', '?'):10} {p['id']:30} {canales}")
    return 0


def _dibujos_al_dia(marca: str, pid: str) -> None:
    """Si `ilustraciones/_generar.py` es más nuevo que sus .svg, lo vuelve a ejecutar: el render lee los .svg, no el
    generador (5-nov-2026, f29: la tira de papel se quitó en el generador, no se regeneró y salió vacía en el vídeo)."""
    il = fichas.ruta(marca, pid).parent / "ilustraciones"
    gen, svgs = il / "_generar.py", list(il.glob("*.svg"))
    if not gen.exists() or not svgs or gen.stat().st_mtime <= max(s.stat().st_mtime for s in svgs) + 60:
        return
    print(f"{gen.relative_to(_REPO_ROOT)} es más nuevo que sus dibujos: lo vuelvo a ejecutar")
    r = subprocess.run([sys.executable, str(gen)], cwd=_REPO_ROOT)
    if r.returncode:
        raise SystemExit(f"{gen.name} ha fallado ({r.returncode}): arréglalo antes del render")


def cmd_render(marca: str, pid: str) -> int:
    from engine.core.logger import get_logger
    p = fichas.leer(marca, pid)
    fmt = p.get("formato")
    # dos bloques `video:` (la plantilla trae uno con los ajustes de pausas): YAML se queda con el último y el otro se
    # pierde sin avisar
    if len(re.findall(r"(?m)^video:", fichas.ruta(marca, pid).read_text(encoding="utf-8"))) > 1:
        print("pieza.yaml tiene dos bloques `video:`: júntalos en uno (si no, el primero se pierde)")
        return 2
    if fmt not in MODULOS:
        print(f"formato '{fmt}' sin render automático (conocidos: {', '.join(MODULOS)})")
        return 2
    _dibujos_al_dia(marca, pid)
    mod = importlib.import_module(f"engine.production.formats.{MODULOS[fmt]}")
    from engine.core.cerrojo import cerrojo
    with cerrojo("render", f"{marca}/{pid}"):   # un render a la vez aunque haya varias réplicas en marcha
        out = mod.producir(fichas.ruta(marca, pid), brand=marca, log=get_logger(f"production.{MODULOS[fmt]}", brand=marca))
    if (p.get("ficha") or {}).get("estado") in (None, "idea", "aprobada", "produccion"):
        fichas.poner_estado(marca, pid, "revision")
    print(f"OK -> {out}")
    return 0


def cmd_previa(marca: str, pid: str, escenas: str | None) -> int:
    """Vista previa sin render (engine/production/previa.py): antes de cada render completo."""
    if fichas.leer(marca, pid).get("formato") == "carrusel":   # todas las diapositivas a 1x + hoja, en ~15 s
        from engine.production.formats.carrusel import producir
        solo = {int(x) for x in escenas.split(",")} if escenas else None
        dest = producir(fichas.ruta(marca, pid), brand=marca, previa=True, solo=solo)
        print(f"OK -> {dest.relative_to(_REPO_ROOT)} (y cada diapositiva al lado, a tamaño real)")
        return 0
    if fichas.leer(marca, pid).get("formato") != "explica":
        print("previa: de momento solo para el formato explica")
        return 2
    _dibujos_al_dia(marca, pid)
    from engine.production.previa import previa
    solo = {int(x) for x in escenas.split(",")} if escenas else None
    dest = previa(fichas.ruta(marca, pid), marca, solo)
    print(f"OK -> {dest.relative_to(_REPO_ROOT)}\\escenas.png (todas) y escena_NN.png (cada una, más grande)")
    from engine.production import imagen_real   # marcas de ciudad: fotos y vídeo real, no solo dibujo (6-nov-2026)
    for x in imagen_real.avisos(fichas.ruta(marca, pid), marca):
        print(f"AVISO {x}")
    return 0


def cmd_rehacer(marca: str, pid: str) -> int:
    """Rehace SIN IA lo que el autor cambió en el editor del panel (`ficha.edicion`: orden, escenas quitadas, frases,
    velocidad; formats/explica.py `_con_edicion`): render + revisión, y la ficha a `revision` con el resultado en
    `edicion.estado` (en_marcha → hecha | error) para que el panel lo enseñe (6-nov-2026)."""
    ahora = lambda: dt.datetime.now().isoformat(timespec="seconds")  # noqa: E731
    f = fichas.leer(marca, pid).get("ficha") or {}
    ed = f.get("edicion") or {}
    if not ed:
        print(f"{marca}/{pid}: sin edición del panel")
        return 2
    fichas.poner_campos(marca, pid, edicion={**ed, "estado": "en_marcha", "empezada": ahora(), "error": None})
    try:
        if cmd_render(marca, pid):
            raise RuntimeError("el render no salió (mira la pieza)")
        from engine.production.mascotas import comun
        perdidas = sorted(set(comun.ANCLAS_PERDIDAS or []))
        r = subprocess.run([sys.executable, str(_REPO_ROOT / "scripts" / "revisar_pieza.py"), marca, pid],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=_REPO_ROOT,
                           stdin=subprocess.DEVNULL, timeout=900)
        print(r.stdout[-1500:])
        primera = next((ln for ln in r.stdout.splitlines() if ln.startswith(f"{marca}/{pid}")), "")
        # para el autor, corto: la duración y lo que se nota (pausas, volumen, bucle…); los de rótulos son para los agentes
        avisos = [x for x in next((ln[8:] for ln in r.stdout.splitlines() if ln.startswith("AVISOS: ")), "").split("; ")
                  if x and x != "ninguno" and not x.startswith("rótulos")]
        resumen = " · ".join(x for x in (
            primera.split(" · ")[1] if primera.count(" · ") else "",
            f"«{'», «'.join(perdidas)}» ya no se dice: lo que salía ahí sale al empezar la frase" if perdidas else "",
            f"ojo: {'; '.join(avisos)}" if avisos else "") if x)
        ed = {**ed, "estado": "hecha", "hecha": ahora(), "resumen": resumen or None, "error": None}
    except BaseException as e:   # noqa: BLE001 — también un SystemExit de _dibujos_al_dia: que el panel lo vea
        ed = {**ed, "estado": "error", "error": f"{type(e).__name__}: {e}"[:400]}
    f = fichas.leer(marca, pid).get("ficha") or {}
    f["edicion"] = ed
    if ed["estado"] == "hecha":
        f["estado"] = "revision"
        cuantas = len(ed.get("orden") or [])
        nota = (f"[{dt.date.today().isoformat()}] Rehecho sin IA con lo editado en el panel"
                + (f" ({cuantas} escenas" + (f", {len(ed['voz'])} frases cambiadas" if ed.get("voz") else "") + ")" if cuantas else "")
                + (f", velocidad {ed['velocidad']}" if ed.get("velocidad") else "") + ".")
        f["notas"] = ((f.get("notas") or "") + "\n" + nota).strip()
    fichas.escribir_ficha(marca, pid, f)
    print(f"{marca}/{pid}: edición {ed['estado']}" + (f": {ed['error']}" if ed.get("error") else ""))
    return 0 if ed["estado"] == "hecha" else 1


def cmd_rehacer_pendientes() -> int:
    """Las ediciones del panel que esperan (`edicion.estado: pedida`), de una en una. La lanza la sincronización del panel
    en otro proceso; el cerrojo evita dos a la vez."""
    from engine.core.cerrojo import cerrojo
    try:
        with cerrojo("rehacer", "pieza.py rehacer --pendientes", espera_max=0):
            hechas = 0
            while True:
                pend = [(m, p["id"]) for m, ps in fichas.todas().items() for p in ps
                        if ((p["ficha"].get("edicion") or {}).get("estado")) == "pedida"]
                if not pend:
                    break
                cmd_rehacer(*pend[0])
                hechas += 1
            print(f"{hechas} ediciones rehechas" if hechas else "ninguna edición pendiente")
    except TimeoutError:
        print("ya hay otro rehaciendo: sigue él")
    return 0


def cmd_textos(marca: str, pid: str) -> int:
    p = fichas.leer(marca, pid)
    if p.get("formato") not in ESCENAS:
        print("textos-solo disponible para los formatos del motor de escenas; para el resto, render")
        return 2
    from engine.production import escenas
    print(escenas.reescribir_textos(fichas.ruta(marca, pid), marca))
    return 0


def _corta(s: object, n: int) -> str:
    s = " ".join(str(s or "").split())
    return s if len(s) <= n else s[: n - 1].rstrip() + "…"


def cmd_arranque(marca: str) -> int:
    """Todo lo de la marca que un productor buscaba con 3-5 cat/grep/ls al empezar una pieza, en una salida corta
    (14-nov-2026): mascota, voz y estilo, últimos mundos, música sin sonar, CTA y pegatinas, ids y paridad, portadas."""
    import json
    import yaml
    from engine.production.mascotas import portada
    base = _REPO_ROOT / "brands" / marca
    if not base.exists():
        print(f"{marca}: no existe brands/{marca}")
        return 2
    out = [f"# Arranque de pieza · {marca} ({dt.date.today().isoformat()})"]

    # --- mascota, voz y estilo: lo que llevan sus últimas piezas explica (lo que copia el productor) y la config
    sys.path.insert(0, str(_REPO_ROOT / "scripts"))
    try:
        from redaccion import MASCOTA as NOMBRES
    except Exception:  # noqa: BLE001
        NOMBRES = {}
    try:
        from engine.production.formats.local import MASCOTA_MARCA
    except Exception:  # noqa: BLE001
        MASCOTA_MARCA = {}
    ordenadas = portada.piezas_ordenadas(marca)
    masc = portada.mascota_marca(marca) or MASCOTA_MARCA.get(marca)
    out.append(f"mascota: {masc or '—'}" + (f" ({NOMBRES[marca]})" if marca in NOMBRES else "")
               + (f" · en `local`: {MASCOTA_MARCA[marca]}" if marca in MASCOTA_MARCA else ""))
    prod = fichas.cargar_yaml(base / "config" / "production.yaml") if (base / "config" / "production.yaml").exists() else {}
    if prod.get("pieza_base"):   # lo que `pieza.py nueva` ya mete en cada pieza de la marca (kit de vídeos)
        out.append("pieza_base (ya va en cada pieza nueva): " + json.dumps(prod["pieza_base"], ensure_ascii=False))
    voces = {}
    if (base / "voces" / "voces.json").exists():
        try:
            voces = {v.get("voice_id"): k for k, v in json.loads((base / "voces" / "voces.json").read_text(encoding="utf-8")).items()}
        except Exception:  # noqa: BLE001
            pass
    pv = prod.get("voice") or {}
    voces.setdefault(pv.get("voice_id"), pv.get("voice_name"))
    modelo = next((d for d in reversed(ordenadas)
                   if (fichas.cargar_yaml(d / "pieza.yaml") or {}).get("formato") == "explica"), None)
    if modelo:
        y = fichas.cargar_yaml(modelo / "pieza.yaml") or {}
        v, pr = y.get("video") or {}, y.get("presentador") or {}
        aj = v.get("ajustes") or {}
        out.append(f"voz (de {modelo.name}): {v.get('voz')} = {voces.get(v.get('voz'), '?')} · {v.get('modelo')} · "
                   f"velocidad {v.get('velocidad')} · ajustes {json.dumps(aj, ensure_ascii=False)}"
                   f" · pausa_max {v.get('pausa_max')} · cierre {v.get('cierre')}")
        out.append(f"estilo: {y.get('estilo')} · tema: {y.get('tema')} · subtitulos: {y.get('subtitulos')} · firma: "
                   f"{y.get('firma')} · presentador: {json.dumps({k: pr[k] for k in ('mascota', 'pos', 'escala', 'y') if k in pr}, ensure_ascii=False)}")
    out.append(f"config de la marca (production.yaml; manda la voz de la pieza de arriba): {pv.get('voice_name')} {pv.get('model')}"
               + (f" · estilos_explica: {', '.join(prod['estilos_explica'])}" if isinstance(prod.get("estilos_explica"), dict) else ""))

    # --- mundos: las 3 últimas filas
    musica_usada: set[str] = set()
    mundos = base / "mundos.md"
    if mundos.exists():
        filas = [l for l in mundos.read_text(encoding="utf-8").splitlines()
                 if l.startswith("|") and not l.startswith(("| Pieza", "|---", "| ---"))]
        out.append("mundos.md, 3 últimas filas (no repetir escenario, cámara ni música):")
        for f in filas[-3:]:
            c = [x.strip() for x in f.strip().strip("|").split("|")]
            c += [""] * (6 - len(c))
            musica_usada |= set(re.findall(r"[a-z]+_\d+", c[4]))
            out.append(f"  - {_corta(c[0], 70)} · escenario: {_corta(c[1], 110)} · cámara: {_corta(c[2], 70)} · "
                       f"hora/paleta: {_corta(c[3], 50)} · música: {_corta(c[4], 60)} · nuevo: {_corta(c[5], 70)}")
    # (sin mundos.md, nada que decir: las marcas nuevas y los kits no lo llevan)

    # --- música: pistas por tono, marcando las que han sonado en esas 3 filas
    mus = base / "musica"
    if mus.exists():
        tonos: dict[str, list[str]] = {}
        for p in sorted(mus.glob("*.mp3")):
            tonos.setdefault(re.sub(r"_\d+$", "", p.stem), []).append(p.stem)
        libres = [s for v in tonos.values() for s in v if s not in musica_usada]
        out.append(f"música (brands/{marca}/musica; `musica: {{carpeta, tono}}`; * = sonó en las 3 últimas): "
                   + "; ".join(f"{t}: {', '.join(s + ('*' if s in musica_usada else '') for s in v)}" for t, v in tonos.items()))
        out.append(f"  sin sonar en las 3 últimas: {len(libres)} de {sum(len(v) for v in tonos.values())}"
                   + "".join(f" · subcarpeta {d.name}/ (cómica de la mascota, solo humor): "
                             f"{', '.join(p.stem for p in sorted(d.glob('*.mp3')))}" for d in sorted(mus.iterdir()) if d.is_dir()))
    elif any((_REPO_ROOT / "brands" / "_shared" / "musica").glob("*.mp3")):   # la común por tono (kit de vídeos)
        tonos = {}
        for p in sorted((_REPO_ROOT / "brands" / "_shared" / "musica").glob("*.mp3")):
            tonos.setdefault(re.sub(r"_\d+$", "", p.stem), []).append(p.stem)
        out.append("música común (sin crédito): `musica: {carpeta: brands/_shared/musica, tono: <tono>}` con tono "
                   + ", ".join(f"{t} ({len(v)})" for t, v in tonos.items())
                   + " · sin música (la pones al subirlo): `musica: false`")
    else:
        comp = _REPO_ROOT / "brands" / "_shared" / "music"
        carpetas = sorted(d.name for d in comp.iterdir() if d.is_dir() and any(d.glob("*.mp3"))) if comp.exists() else []
        out.append("música: la marca no tiene la suya (brands/<marca>/musica)"
                   + (f"; la común (CC BY, crédito en el post): `musica: {{carpeta: brands/_shared/music/<{'|'.join(carpetas)}>}}`"
                      if carpetas else ""))

    # --- CTA permitidos y sus frases; pegatinas de la marca
    fmts = _REPO_ROOT / "engine" / "production" / "formats"
    ctas = fichas.cargar_yaml(fmts / "ctas.yaml") if (fmts / "ctas.yaml").exists() else {}
    perm = (ctas.get("permitidos") or {}).get(marca) or []
    out.append(f"CTA permitidos (ctas.yaml; uno por vídeo en `cta: {{tipo, voz, texto}}`; reparto: "
               f"`cta.py siguiente {marca}`): {', '.join(perm) or '—'}")
    for t in perm:
        fr = (((ctas.get("tipos") or {}).get(t) or {}).get("frases") or {}).get(marca) or []
        if fr:
            out.append(f"  {t}: " + " | ".join(fr))
    try:   # tipo de contenido y tema (20-nov-2026; docs/CONTENIDO.md): se declara en `contenido: {tipo, tema, caduca}`
        from scripts import contenido as _contenido
        out.append(f"contenido (uno de cada en `contenido: {{tipo, tema, caduca}}`; qué funciona: `contenido.py resumen --marca "
                   f"{marca}`): tipos {', '.join(_contenido.tipos())} · temas {', '.join(_contenido.temas_marca(marca)) or '—'}")
    except ImportError:   # copias del motor sin scripts/contenido.py (los kits)
        pass
    except Exception as e:  # noqa: BLE001
        out.append(f"contenido: no se pudo leer la lista ({str(e)[:80]})")
    peg = fichas.cargar_yaml(fmts / "pegatinas.yaml") if (fmts / "pegatinas.yaml").exists() else {}
    pm = (peg.get("marcas") or {}).get(marca) or {}
    gen = pm.get("genericas") or []
    if peg: out.append(f"pegatinas (pegatinas.yaml; primero el patrón del tipo del vídeo, si no la genérica): estilo "
               f"{pm.get('estilo', '—')} · genéricas: "
               + (" | ".join(f"{g.get('icono')}: {' / '.join(g.get('texto') or [])}" for g in gen) or "ninguna para esta marca"))
    tipos_peg = peg.get("tipos") or {}       # la variante de explica que pone a la marca de ejemplo (explica_legal…)
    tipo_peg = next((k for k in tipos_peg if k.startswith("explica_") and marca in (tipos_peg[k].get("ejemplos") or {})),
                    "explica")
    pat = ((peg.get("tipos") or {}).get(tipo_peg) or {}).get("patrones") or []
    if pat:
        out.append(f"  patrón {tipo_peg}: " + " | ".join(f"{p.get('icono')}: {' / '.join(p.get('texto') or [])}" for p in pat)
                   + f" · otros tipos: {', '.join(k for k in (peg.get('tipos') or {}) if k != tipo_peg)}")

    # --- ids: los 5 últimos y el siguiente número por prefijo (impar = pegatina; par = «Sigue a…»; 29-oct)
    ult = [d.name for d in ordenadas[-5:]]
    out.append(f"últimas piezas: {', '.join(reversed(ult)) or '—'}")
    todas = [d.name for d in (base / "piezas").iterdir() if d.is_dir()] if (base / "piezas").exists() else []
    sig = []
    for pref in dict.fromkeys(re.match(r"([a-z]+)", n).group(1) for n in reversed(ult) if re.match(r"[a-z]+\d", n)):
        nums = [int(m.group(1)) for n in todas if (m := re.match(rf"{pref}(\d+)", n))]
        k = max(nums) + 1 if nums else 1
        sig.append(f"{pref}{k:02d}" + ((f" ({'impar → pegatina' if k % 2 else 'par → sin pegatina, rótulo «Sigue a…»'})") if peg else ""))
    out.append(f"siguiente libre: {', '.join(sig) or '—'}" + (" · regla A/B (explica): impar = `pegatina: <icono>` a mitad, "
               "par = `pegatina: ninguna`; si el encargo trae el id, manda su número" if peg else ""))

    # --- portadas: primer gesto de las 3 últimas y libres (como `pieza.py gestos`)
    if masc:
        rec = portada.gestos_recientes(marca, None, 3)
        out.append(f"portada (primer gesto; no repetir): {', '.join(f'{p}={g}' for p, g in rec) or '—'} · libres: "
                   f"{', '.join(portada.gestos_libres(marca, None, masc))}")
    print("\n".join(out))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("estado"); e.add_argument("marca", nargs="?")
    for n in ("render", "textos"):
        s = sub.add_parser(n); s.add_argument("marca"); s.add_argument("id")
    pv = sub.add_parser("previa"); pv.add_argument("marca"); pv.add_argument("id"); pv.add_argument("--escenas")
    rh = sub.add_parser("rehacer"); rh.add_argument("marca", nargs="?"); rh.add_argument("id", nargs="?")
    rh.add_argument("--pendientes", action="store_true")
    mk = sub.add_parser("marcar")
    mk.add_argument("marca"); mk.add_argument("id"); mk.add_argument("canal"); mk.add_argument("estado")
    mk.add_argument("--url"); mk.add_argument("--fecha"); mk.add_argument("--via")
    gs = sub.add_parser("gestos"); gs.add_argument("marca"); gs.add_argument("id", nargs="?")
    ar = sub.add_parser("arranque"); ar.add_argument("marca")
    nv = sub.add_parser("nueva")
    nv.add_argument("marca"); nv.add_argument("id"); nv.add_argument("--formato", required=True); nv.add_argument("--titulo", required=True)
    nv.add_argument("--angulo", help="formato local: precio|apertura|raro|joya (la pieza nace con el esqueleto del ángulo)")
    a = ap.parse_args()
    if a.cmd == "estado":
        return cmd_estado(a.marca)
    if a.cmd == "render":
        # lanzado en segundo plano (tareas, agentes), FFmpeg se queda leyendo la entrada heredada y el render se
        # cuelga en la mezcla de audio (21-oct, d01): los procesos hijos heredan una entrada vacía
        os.dup2(os.open(os.devnull, os.O_RDONLY), 0)
        return cmd_render(a.marca, a.id)
    if a.cmd == "previa":
        return cmd_previa(a.marca, a.id, a.escenas)
    if a.cmd == "rehacer":
        os.dup2(os.open(os.devnull, os.O_RDONLY), 0)   # como en render: FFmpeg sin entrada heredada
        if a.pendientes:
            return cmd_rehacer_pendientes()
        if not (a.marca and a.id):
            ap.error("rehacer: <marca> <id> o --pendientes")
        return cmd_rehacer(a.marca, a.id)
    if a.cmd == "textos":
        return cmd_textos(a.marca, a.id)
    if a.cmd == "marcar":
        fichas.marcar_canal(a.marca, a.id, a.canal, a.estado, url=a.url,
                            fecha=a.fecha or (dt.date.today().isoformat() if a.estado == "publicado" else None), via=a.via)
        print("ok")
        return 0
    if a.cmd == "gestos":   # la portada es el primer fotograma: gesto temático o al título, sin repetir (10-nov-2026)
        from engine.production.mascotas import portada
        print(portada.informe(a.marca, a.id))
        return 0
    if a.cmd == "arranque":
        return cmd_arranque(a.marca)
    if a.cmd == "nueva":
        print(fichas.nueva(a.marca, a.id, a.formato, a.titulo, angulo=a.angulo))
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
