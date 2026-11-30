"""La ficha del motor para producir sin buscar en el código: docs/MOTOR_REFERENCIA.md, sacada del propio código (6-nov-2026).

el autor, 6-nov-2026: «¿dónde se nos está yendo el tiempo?». En b15 y m29 la mitad del coste fueron pasos de buscar en el
motor con grep y sed (las firmas de los bloques, el JS de las animaciones, los gestos de la mascota, los nombres de los
sonidos): cada paso relee ~145k tokens de contexto. Aquí está todo eso en un archivo, y como sale del código no se queda
viejo: el pre-commit (comprobar_motor.py) avisa si el motor cambió y no se regeneró.

14-nov-2026: la ficha entera eran ~30k tokens que cada productor releía en cada respuesta. Los bloques propios (dos
tercios) pasan a un índice con solo los nombres y un anexo por tema (docs/motor/<tema>.md), y `--ver` saca la firma y
el docstring entero de una función o un gesto, en vez de buscarlos en el motor con grep.

    scripts\\python-gpu.cmd scripts\\referencia_motor.py            # la regenera (principal + anexos)
    scripts\\python-gpu.cmd scripts\\referencia_motor.py --comprobar # ¿está al día? (código 1 si no)
    scripts\\python-gpu.cmd scripts\\referencia_motor.py --ver ajusta vias.autovia codi.lee   # firma + docstring entero
"""
from __future__ import annotations

import argparse
import importlib
import inspect
import json
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
DESTINO = REPO / "docs" / "MOTOR_REFERENCIA.md"
ANEXOS = REPO / "docs" / "motor"     # un anexo por tema de bloques propios (14-nov-2026)
PROD = REPO / "engine" / "production"


def _primera(doc: str | None) -> str:
    """La primera frase del docstring, en una línea."""
    txt = " ".join((doc or "").split())
    m = re.match(r"(.+?\.)(\s|$)", txt)
    s = m.group(1) if m else txt
    return s[:240] + ("…" if len(s) > 240 else "")


def _firma(fn) -> str:
    """Los parámetros con sus valores por defecto, sin tipos (con `from __future__ import annotations` salen como texto
    y solo estorban)."""
    try:
        ps = list(inspect.signature(fn).parameters.values())
    except (TypeError, ValueError):
        return "(…)"
    out, estrella = [], False
    for p in ps:
        if p.kind == p.KEYWORD_ONLY and not estrella:
            out.append("*")
            estrella = True
        s = {p.VAR_POSITIONAL: "*", p.VAR_KEYWORD: "**"}.get(p.kind, "") + p.name
        estrella = estrella or p.kind == p.VAR_POSITIONAL
        if p.default is not p.empty:
            s += "=" + repr(p.default)
        out.append(s)
    return "(" + ", ".join(out) + ")"


def _seccion_docstring(texto: str, desde: str, hasta: str) -> str:
    i, j = texto.find(desde), texto.find(hasta)
    return texto[i:j].rstrip() if 0 <= i < j else ""


def animaciones() -> list[str]:
    doc = (importlib.import_module("engine.production.formats.explica").__doc__ or "")
    sec = _seccion_docstring(doc, "Animaciones (`anim`)", "Spec (YAML")
    js = (PROD / "formats" / "explica.py").read_text(encoding="utf-8")
    efectos = sorted(set(re.findall(r"case '(\w+)'", js)) | set(re.findall(r"a\.efecto === '(\w+)'", js)))
    return ["## Animaciones de `explica` (`anim:` de cada escena)", "",
            "Del docstring de engine/production/formats/explica.py, tal cual:", "", "```", sec, "```", "",
            f"Efectos que entiende el JS: {', '.join(efectos)}.", "",
            "Cada animación puede llevar `sonido: <nombre>` (abajo) y `sonido_db`; `sonido: false` la deja muda.", ""]


def bloques() -> list[str]:
    b = importlib.import_module("engine.production.bloques")
    indice = _seccion_docstring(b.__doc__ or "", "ÍNDICE", "\x00") or (b.__doc__ or "").split("ÍNDICE", 1)[-1]
    out = ["## Bloques (`from engine.production import bloques as B`)", "",
           "El índice de engine/production/bloques.py, tal cual (catálogo visual: brands/_shared/bloques/catalogo.png):", "",
           "```", "ÍNDICE" + indice.rstrip() if not indice.startswith("ÍNDICE") else indice.rstrip(), "```", ""]
    out += ["## Bloques propios (`from engine.production.bloques_propios import <tema>`)", "",
            "Hojas visuales: brands/_shared/bloques/propios_<tema>.png. Aquí solo los nombres; la firma y la primera frase "
            "de cada uno, en el anexo de su tema (léelo solo si el vídeo usa ese tema); el docstring entero, con "
            "`referencia_motor.py --ver <tema>.<nombre>`. Todos se usan también como `B.<nombre>`.", ""]
    for tema, doc, fns in temas_propios():
        out += [f"### {tema} — {_primera(doc)}", "",
                f"{', '.join(n for n, _ in fns)} — detalle: docs/motor/{tema}.md", ""]
    return out


def temas_propios() -> list[tuple[str, str, list]]:
    """(tema, docstring del módulo, [(nombre, función)] en el orden del archivo) de cada engine/production/bloques_propios."""
    res = []
    for p in sorted((PROD / "bloques_propios").glob("*.py")):
        if p.stem.startswith("_"):
            continue
        mod = importlib.import_module(f"engine.production.bloques_propios.{p.stem}")
        fns = [(n, f) for n, f in inspect.getmembers(mod, inspect.isfunction)
               if f.__module__ == mod.__name__ and not n.startswith("_")]
        if fns:
            fns.sort(key=lambda x: inspect.getsourcelines(x[1])[1])
            res.append((p.stem, mod.__doc__ or "", fns))
    return res


def anexos() -> dict[Path, str]:
    """docs/motor/<tema>.md: firma y primera frase de cada bloque del tema (lo que hasta el 14-nov iba en la principal)."""
    out = {}
    for tema, doc, fns in temas_propios():
        lineas = [f"# Bloques propios: {tema}", "",
                  "Generado por `scripts/referencia_motor.py` a partir del código: no se edita a mano. Índice de todos los "
                  "temas en docs/MOTOR_REFERENCIA.md; el docstring entero de uno, con `referencia_motor.py --ver "
                  f"{tema}.<nombre>`.", "",
                  f"`from engine.production.bloques_propios import {tema}` (o `B.<nombre>`: bloques los reexporta). "
                  f"Hoja visual: brands/_shared/bloques/propios_{tema}.png.", "",
                  f"**{tema}** — {_primera(doc)}", ""]
        lineas += [f"- `{n}{_firma(f)}` — {_primera(f.__doc__)}" for n, f in fns]
        out[ANEXOS / f"{tema}.md"] = "\n".join(lineas).rstrip() + "\n"
    return out


def _expr_de(js: str) -> list[str]:
    m = re.search(r"const EXPR = \{(.*?)\n\};", js, re.S)
    return re.findall(r"^\s{2}(\w+):", m.group(1), re.M) if m else []


def mascotas() -> list[str]:
    out = ["## Mascotas: gestos (`codi:` de cada escena: `expr`, `momentos: [{en: palabra, expr}]`, `pos`)", "",
           "Cada gesto lleva su sonido solo (mascotas/comun.py y `SONIDOS` de cada muñeco). Hoja visual de cada una en "
           "brands/<marca>/marca/mascota/prueba/hoja_<nombre>.png.", ""]
    carpeta = PROD / "mascotas"
    todas = {}
    for js in sorted(carpeta.glob("*.js")):
        if js.stem == "rig" or not js.with_suffix(".py").exists():
            continue
        todas[js.stem] = (importlib.import_module(f"engine.production.mascotas.{js.stem}"),
                          _expr_de(js.read_text(encoding="utf-8")))
    comunes = [e for e in next(iter(todas.values()))[1] if all(e in x for _, x in todas.values())] if todas else []
    out += [f"Los de todas: {', '.join(comunes)}.", ""]
    for nombre, (mod, expr) in todas.items():
        propios = [e for e in expr if e not in comunes]
        out.append(f"- **{nombre}** — {_primera(mod.__doc__)} Además: {', '.join(propios) or 'ninguno'}.")
    out.append("")
    return out


def sonidos_y_musica() -> list[str]:
    sfx = REPO / "brands" / "_shared" / "sfx"
    nombres = sorted(p.stem for p in sfx.glob("*.mp3"))
    out = ["## Efectos de sonido (`sonido:` en una animación o una escena; brands/_shared/sfx)", "",
           ", ".join(nombres), "", "Uno que no esté: scripts/generar_sfx.py (no se inventan nombres).", "",
           "## Música (`musica: {carpeta: brands/<marca>/musica, tono: <tono>}`)", ""]
    for d in sorted((REPO / "brands").glob("*/musica")):
        tonos = sorted({re.sub(r"_\d+$", "", p.stem) for p in d.glob("*.mp3")})
        if tonos:
            out.append(f"- {d.parent.name}: {', '.join(tonos)}")
    out.append("")
    return out


def herramientas() -> list[str]:
    out = ["## Órdenes", ""]
    for nombre in ("pieza.py", "revisar_pieza.py", "commons.py", "fotos_lugares.py", "clips.py", "plano_osm.py",
                   "captura_fuente.py", "captura_boe.py", "catalogo_bloques.py", "generar_sfx.py"):
        p = REPO / "scripts" / nombre
        if not p.exists():
            continue
        doc = re.search(r'^"""(.*?)"""', p.read_text(encoding="utf-8"), re.S)
        lineas = (doc.group(1) if doc else "").splitlines()
        usos = [l.strip() for l in lineas if re.match(r"\s*scripts\\\\?python-gpu\.cmd|\s*scripts\\", l)]
        out.append(f"- **{nombre}** — {_primera(doc.group(1) if doc else '')}")
        out += [f"  - `{u}`" for u in usos[:10]]
    out.append("")
    return out


def generar() -> str:
    """El archivo principal (docs/MOTOR_REFERENCIA.md); los anexos, en anexos()."""
    partes = ["# Referencia del motor",
              "",
              "Generada por `scripts/referencia_motor.py` a partir del código: no se edita a mano. Cada respuesta relee todo "
              "el contexto, así que (14-nov-2026):",
              "",
              "1. Lee este archivo entero antes de producir.",
              "2. De «Bloques propios», lee SOLO los anexos docs/motor/<tema>.md de los temas que vaya a usar el vídeo.",
              "3. El detalle de una función o de un gesto: `scripts\\python-gpu.cmd scripts\\referencia_motor.py --ver "
              "ajusta vias.autovia codi.lee` (varios nombres en una orden), nunca grep ni sed al motor.",
              ""]
    for f in (herramientas, animaciones, bloques, mascotas, sonidos_y_musica):
        partes += f()
    return "\n".join(partes).rstrip() + "\n"


def todo() -> dict[Path, str]:
    """Todo lo que se genera: el principal y los anexos."""
    return {DESTINO: generar(), **anexos()}


def desfase() -> list[str]:
    """Lo que no está al día (vacío si todo lo está): archivos distintos o que faltan, y anexos de temas que ya no existen."""
    nuevos = todo()
    malos = [str(p.relative_to(REPO)).replace("\\", "/") for p, txt in nuevos.items()
             if not p.exists() or p.read_text(encoding="utf-8") != txt]
    sobran = [p for p in ANEXOS.glob("*.md") if p not in nuevos] if ANEXOS.exists() else []
    return malos + [f"{str(p.relative_to(REPO)).replace(chr(92), '/')} (tema que ya no existe)" for p in sobran]


def escribir() -> None:
    ANEXOS.mkdir(parents=True, exist_ok=True)
    nuevos = todo()
    for p in ANEXOS.glob("*.md"):
        if p not in nuevos:
            p.unlink()
            print(f"{p.relative_to(REPO)}: borrado (el tema ya no existe)")
    for p, txt in nuevos.items():
        viejo = p.read_text(encoding="utf-8") if p.exists() else None
        if viejo != txt:
            p.write_text(txt, encoding="utf-8")
        print(f"{p.relative_to(REPO)}: {len(txt):,} caracteres".replace(",", ".") + (" (sin cambios)" if viejo == txt else ""))


# --- --ver: firma y docstring entero de una función o un gesto (14-nov-2026), en vez de grep al motor --------------

def _mascotas() -> list[str]:
    return sorted(js.stem for js in (PROD / "mascotas").glob("*.js")
                  if js.stem != "rig" and js.with_suffix(".py").exists())


def _gesto(mascota: str, gesto: str) -> str | None:
    """La entrada de `gesto` en EXPR del .js de la mascota (con sus comentarios) y su sonido; None si no lo tiene."""
    js = (PROD / "mascotas" / f"{mascota}.js").read_text(encoding="utf-8")
    m = re.search(r"const EXPR = \{(.*?)\n\};", js, re.S)
    if not m:
        return None
    lineas = m.group(1).splitlines()
    ini = next((k for k, l in enumerate(lineas) if re.match(rf"\s{{2}}{re.escape(gesto)}:", l)), None)
    if ini is None:
        return None
    fin = ini + 1
    while fin < len(lineas) and not re.match(r"\s{2}(\w+:|//)", lineas[fin]) and lineas[fin].strip() != "":
        fin += 1
    from engine.production.mascotas.presentador import sonidos_de
    mod = importlib.import_module(f"engine.production.mascotas.{mascota}")
    son = sonidos_de(mascota).get(gesto)
    if gesto in getattr(mod, "SIN_SONIDO", set()):
        son_txt = "ninguno (postura de reposo, SIN_SONIDO)"
    else:
        son_txt = f"`{son}` (brands/_shared/sfx/{son}.mp3)" if son else "ninguno (mudo: regla del autor, ningún gesto nuevo va mudo)"
    return "\n".join([f"## {mascota}.{gesto} — gesto de mascota (engine/production/mascotas/{mascota}.js, EXPR)", "",
                      "```js", *lineas[ini:fin], "```", f"Sonido: {son_txt}", ""])


def _funcion(fn, nombre: str) -> str:
    try:
        fuente = inspect.getsourcefile(fn) or ""
        linea = inspect.getsourcelines(fn)[1]
        donde = f"{Path(fuente).resolve().relative_to(REPO)}:{linea}".replace("\\", "/")
    except (TypeError, OSError, ValueError):
        donde = fn.__module__
    doc = inspect.cleandoc(fn.__doc__) if fn.__doc__ else "(sin docstring)"
    return "\n".join([f"## {nombre}{_firma(fn)}", "", f"{donde}", "", doc, ""])


def _modulos_bloques() -> dict[str, object]:
    mods = {"bloques": importlib.import_module("engine.production.bloques")}
    for tema, _, _ in temas_propios():
        mods[tema] = importlib.import_module(f"engine.production.bloques_propios.{tema}")
    return mods


def ver(nombres: list[str]) -> int:
    """Imprime firma + docstring entero de cada nombre: `ajusta`, `B.ajusta`, `vias.autovia`, `codi.lee` (gesto) o
    `engine.production.x.funcion`. Devuelve 1 si alguno no se encuentra."""
    mods = _modulos_bloques()
    mascotas = _mascotas()
    falta = 0
    for nombre in nombres:
        pre, _, base = nombre.rpartition(".")
        pre = {"B": "bloques", "bloques_propios": ""}.get(pre, pre)
        trozos = []
        if pre in mascotas:
            g = _gesto(pre, base)
            trozos += [g] if g else []
        elif pre and pre in mods:
            f = getattr(mods[pre], base, None)
            if inspect.isfunction(f):
                trozos.append(_funcion(f, f"{f.__module__.rsplit('.', 1)[-1]}.{base}"))
        elif pre:
            try:
                f = getattr(importlib.import_module(pre), base, None)
                if callable(f):
                    trozos.append(_funcion(f, nombre))
            except ImportError:
                pass
        else:
            vistos = set()
            for m, mod in mods.items():
                f = getattr(mod, base, None)
                if inspect.isfunction(f) and f.__module__ == mod.__name__ and f not in vistos:
                    vistos.add(f)
                    trozos.append(_funcion(f, base if m == "bloques" else f"{m}.{base}"))
            if not trozos:       # ¿un gesto? en qué mascotas está
                for m in mascotas:
                    g = _gesto(m, base)
                    if g:
                        trozos.append(g)
        if trozos:
            print("\n".join(trozos))
        else:
            falta = 1
            print(f"## {nombre}: no encontrado (ni en bloques, ni en bloques_propios, ni como gesto de "
                  f"{', '.join(mascotas)})\n")
    return falta


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--comprobar", action="store_true")
    ap.add_argument("--ver", nargs="+", metavar="NOMBRE",
                    help="firma y docstring entero: ajusta, B.ajusta, vias.autovia, codi.lee (gesto)…")
    a = ap.parse_args()
    if a.ver:
        return ver(a.ver)
    if a.comprobar:
        malos = desfase()
        if malos:
            print("La referencia del motor no está al día (" + ", ".join(malos) + "): "
                  "scripts\\python-gpu.cmd scripts\\referencia_motor.py")
            return 1
        print("al día")
        return 0
    escribir()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
