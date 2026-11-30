"""Fotos de Wikimedia Commons para una pieza: buscar, mirar en una hoja de contacto y elegir (sitios concretos).

Lo que `scripts/clips.py` hace con los vídeos de Pexels y Pixabay, con fotos de Commons (`engine/production/
fotos_commons.py`). En y01 (28-oct-2026) se hizo con dos scripts sueltos; Crear → Replicar para vídeos largos
(docs/REPLICAR_LARGO.md, fase B) usa este.

    # 1) buscar: candidatas de Commons (Featured y Quality primero; con «todas», también sin sello), hoja numerada
    scripts\\python-gpu.cmd scripts\\commons.py buscar <marca> <pieza> "Pedra de Lume" --slug pedra_lume [--n 16] [--calidad featured,quality,todas] [--en-titulo] [--min-lado 1000]
    #    mirar fotos/_commons/_hoja_<slug>.jpg (tamaño, sello, licencia y título; si la pieza es vertical, el recorte
    #    9:16 centrado en blanco) y elegir:
    # 2) copiar las elegidas a fotos/<nombre>.jpg con su ficha en fotos/_fotos.json
    scripts\\python-gpu.cmd scripts\\commons.py elegir <marca> <pieza> --slug pedra_lume --elegir 7,8 [--nombres pedra_lume_1,pedra_lume_2] [--foco 0.5,0.55] [--pisar]

`buscar`:
  - baja las candidatas (miniatura de 3.840 px o el original si es menor) a fotos/_commons/<slug>/, con sus fichas en
    _fichas.json; fuera las de lado corto < --min-lado (1.000 px). El orden: Featured, Quality y luego sin sello;
  - si Commons responde 429 (demasiadas peticiones), 5xx o se cae la red, espera y reintenta, también las descargas;
  - no mira gente ni marcas de agua (eso es `fotos_commons.fotos_lugar`, para listas de destinos): se elige a ojo;
  - `--en-titulo`: la consulta tiene que estar en el nombre del archivo (la búsqueda libre mezcla: «La Pelosa» → una
    polilla).
`elegir`:
  - copia cada elegida a fotos/<nombre>.jpg (sin --nombres: <slug>_1.jpg, <slug>_2.jpg…, el siguiente libre) y apunta
    en fotos/_fotos.json autor, fuente («Wikimedia Commons, CC BY-SA 4.0»), página, título y foco. De ahí lo leen
    `fondo_video.foto_a_clip` (el foco) y `fondo_video.creditos` (el «📷 Fotos: …» del post);
  - el autor, limpio: sin «(If you can improve this photo…)», «from San Francisco, United States» ni «This photo was
    taken by …»;
  - una foto ya elegida no se vuelve a copiar ni se toca su ficha (un autor corregido a mano se queda): cambiar la
    fecha del archivo invalida la caché foto → clip (`foto_a_clip` usa el mtime) y obliga a rehacer capítulos enteros.
    Con --foco sí cambia su foco. Para poner OTRA foto en un nombre ya usado: --pisar;
  - --foco: un par x,y (0-1) para todas, o uno por foto repitiendo --foco. Sin él, el centro (0.5,0.5).
Licencias: las de `fotos_commons` (CC0, dominio público, CC BY y CC BY-SA). CC BY y BY-SA obligan a citar autor y
licencia: va en la ficha y de ahí al post. fotos/_commons/ queda fuera de git (pesa: ~400 MB en y01).
"""

from __future__ import annotations

import argparse
import datetime as dt
import filecmp
import json
import re
import shutil
import sys
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any, TypeVar

for _s in (sys.stdout, sys.stderr):              # stderr también: los SystemExit llevan tildes
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import requests  # noqa: E402

from engine.core.paths import pieza_dir  # noqa: E402
from engine.production import fotos_commons as fc  # noqa: E402

T = TypeVar("T")
REINTENTAR = (429, 500, 502, 503, 504)
# ruido que Commons mete en «Artist»: la petición del fotógrafo entre paréntesis (a veces cortada a 80 caracteres), la
# ciudad de las fotos importadas de Flickr y el texto pegado detrás del nombre («Jesse AllenImage created using…»)
_RUIDO_AUTOR = (re.compile(r"\s*\((?:if you|please|ask |contact|e-?mail|si |merci)[^)]*\)?", re.I),
                re.compile(r"\s+from\s+[A-ZÀ-Þ].*$"),
                re.compile(r"(?<=[a-z])(?:Image|Photo)\s+(?:created|taken|by)\b.*$"))
_TOMADA_POR = re.compile(r"^(?:this\s+)?(?:photo|picture|image)(?:graph)?\s+(?:was\s+)?(?:taken|made|created)\s+by\s+"
                         r"([^.,;:()]+)", re.I)


def _autor(txt: str) -> str:
    """Nombre para el crédito: «Jérémie Silvestro (If you can improve…)» → «Jérémie Silvestro»; «Ben Ramirez from San
    Francisco, United States» → «Ben Ramirez»; «This photo was taken by Anton Zelenov. Please credit…» → «Anton
    Zelenov»."""
    a = (txt or "").strip()
    m = _TOMADA_POR.match(a)
    if m:
        a = m.group(1)
    for r in _RUIDO_AUTOR:
        a = r.sub("", a)
    return re.sub(r"\s+", " ", a).strip(" ,;:·-") or (txt or "").strip() or "autor desconocido"


def _reintentando(fn: Callable[[], T], que: str, intentos: int = 4) -> T:
    """`fn()` con reintentos si Commons limita (429), falla (5xx) o se cae la red; respeta Retry-After."""
    for i in range(intentos):
        try:
            return fn()
        except requests.HTTPError as e:
            cod = e.response.status_code if e.response is not None else 0
            if cod not in REINTENTAR or i == intentos - 1:
                raise
            ra = (e.response.headers.get("Retry-After") or "") if e.response is not None else ""
            espera = min(120, int(ra)) if ra.isdigit() else 20 * (i + 1)
            motivo = str(cod)
        except (requests.ConnectionError, requests.Timeout) as e:
            if i == intentos - 1:
                raise
            espera, motivo = 15 * (i + 1), type(e).__name__
        print(f"{que}: Commons dio {motivo}; reintento en {espera} s", flush=True)
        time.sleep(espera)
    raise AssertionError("no llega")


def _descargar(fotos: list[dict[str, Any]], d: Path) -> list[dict[str, Any]]:
    """`fotos_commons.descargar` deja fuera, sin avisar, las que fallan (un 429 de upload.wikimedia.org también):
    se reintentan dos veces y se devuelven en el orden de la búsqueda."""
    bajadas = fc.descargar(fotos, d)
    for i in range(2):
        ya = {b["url"] for b in bajadas}
        faltan = [f for f in fotos if f["url"] not in ya]
        if not faltan:
            break
        print(f"{len(faltan)} sin bajar (429 o red): reintento en {15 * (i + 1)} s", flush=True)
        time.sleep(15 * (i + 1))
        bajadas += fc.descargar(faltan, d)
    orden = {f["url"]: k for k, f in enumerate(fotos)}
    return sorted(bajadas, key=lambda b: orden[b["url"]])


def _vertical(pdir: Path) -> bool:
    """La pieza sale en 9:16 (todas menos `formato: largo`, que es 16:9)."""
    import yaml
    try:
        return (yaml.safe_load((pdir / "pieza.yaml").read_text(encoding="utf-8")) or {}).get("formato") != "largo"
    except (OSError, yaml.YAMLError):
        return True


def _alto_916(f: dict[str, Any]) -> int:
    """Alto del recorte 9:16 que da la foto (lo que se amplía hasta 1920)."""
    return int(min(f.get("alto") or 0, (f.get("ancho") or 0) * 16 / 9))


def _titulo(f: dict[str, Any]) -> str:
    return re.sub(r"\.(jpe?g|png|tiff?)$", "", f["titulo"].removeprefix("File:"), flags=re.I)


# ---------- hoja de contacto ----------

def _fuente(tam: int):
    from PIL import ImageFont
    for nombre in ("arialbd.ttf", "arial.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(nombre, tam)
        except OSError:
            continue
    return ImageFont.load_default()


def hoja(fotos: list[dict[str, Any]], dest: Path, vertical: bool, tw: int = 400, th: int = 260,
         por_fila: int = 4) -> Path:
    """Cada candidata en pequeño con su número; debajo tamaño, sello, licencia y título. Si la pieza es vertical, el
    recorte 9:16 centrado en blanco y su alto en px (en rojo si se amplía a 1920 más de un 13 %, como en clips.py)."""
    from PIL import Image, ImageDraw, ImageOps
    pie = 52
    out = Image.new("RGB", (por_fila * tw, max(1, (len(fotos) + por_fila - 1) // por_fila) * (th + pie)), "#15171d")
    d = ImageDraw.Draw(out)
    f_num, f_txt, f_peq = _fuente(40), _fuente(17), _fuente(15)
    for i, f in enumerate(fotos):
        x, y = i % por_fila * tw, i // por_fila * (th + pie)
        im = ImageOps.exif_transpose(Image.open(f["archivo"])).convert("RGB")
        im.thumbnail((tw - 8, th - 8))
        iw, ih = im.size
        if vertical:
            di = ImageDraw.Draw(im)
            if iw / ih > 9 / 16 + 0.02:
                cw = ih * 9 / 16
                di.rectangle([(iw - cw) / 2, 0, (iw + cw) / 2, ih - 1], outline=(255, 255, 255), width=2)
            di.text((5, ih - 22), f"9:16 → {_alto_916(f)} px", fill=(255, 255, 255) if _alto_916(f) >= 1700 else
                    (255, 120, 90), font=f_peq, stroke_width=2, stroke_fill=(0, 0, 0))
        out.paste(im, (x + (tw - iw) // 2, y + (th - ih) // 2))
        d.text((x + 10, y + 6), str(i), fill=(255, 210, 63), font=f_num, stroke_width=3, stroke_fill=(0, 0, 0))
        info = f"{f.get('ancho')}x{f.get('alto')} · {f.get('sello')} · {f['licencia']}"
        d.text((x + 6, y + th + 3), info[:46], fill=(225, 225, 225), font=f_txt)
        d.text((x + 6, y + th + 27), _titulo(f)[:48], fill=(150, 170, 185), font=f_peq)
    dest.parent.mkdir(parents=True, exist_ok=True)
    out.save(dest, quality=85)
    return dest


# ---------- comandos ----------

def cmd_buscar(a: argparse.Namespace) -> int:
    pdir = pieza_dir(a.marca, a.pieza)
    if not pdir.exists():
        raise SystemExit(f"no existe la pieza {pdir}")
    calidad = tuple(c.strip() for c in a.calidad.split(",") if c.strip())
    malas = [c for c in calidad if c not in fc.CATEGORIAS]
    if malas:
        raise SystemExit(f"--calidad: {malas} no existe (vale: {', '.join(fc.CATEGORIAS)})")
    fotos = _reintentando(lambda: fc.buscar(a.consulta, calidad=calidad, n=a.n, en_titulo=a.en_titulo),
                          f"buscar «{a.consulta}»")
    total = len(fotos)
    fotos = [f for f in fotos if min(f.get("ancho") or 0, f.get("alto") or 0) >= a.min_lado][:a.n]
    print(f"Commons: {total} con licencia libre, {len(fotos)} con lado corto ≥ {a.min_lado} px")
    carpeta = pdir / "fotos" / "_commons"
    d = carpeta / a.slug
    fotos = _descargar(fotos, d)
    for f in fotos:
        f["archivo"] = Path(f["archivo"]).name          # relativo a la carpeta del slug
        f["consulta"] = a.consulta
    (d / "_fichas.json").write_text(json.dumps(fotos, ensure_ascii=False, indent=1), encoding="utf-8")
    if not fotos:
        print("ninguna: prueba otra consulta (en inglés o en el idioma del sitio), sin --en-titulo o con "
              "--calidad featured,quality,todas")
        return 1
    vertical = _vertical(pdir)
    destino = hoja([{**f, "archivo": d / f["archivo"]} for f in fotos], carpeta / f"_hoja_{a.slug}.jpg", vertical)
    for i, f in enumerate(fotos):
        print(f"  {i:2d} {f['ancho']}x{f['alto']:<5} {f['sello']:8} {f['licencia'][:14]:14} "
              f"{_autor(f['autor'])[:24]:24} {_titulo(f)[:50]}")
    print(f"\nHoja: {destino.relative_to(_REPO_ROOT)}\nElegir: scripts\\python-gpu.cmd scripts\\commons.py elegir "
          f"{a.marca} {a.pieza} --slug {a.slug} --elegir 0,1")
    return 0


def _focos(lista: list[str] | None, n: int) -> list[list[float] | None]:
    """--foco: ninguno (None: el que haya o el centro), uno para todas o uno por foto."""
    if not lista:
        return [None] * n
    focos = []
    for txt in lista:
        try:
            x, y = (float(v) for v in txt.split(","))
        except ValueError:
            raise SystemExit(f"--foco {txt}: tiene que ser x,y (0-1), p. ej. 0.5,0.55") from None
        if not (0 <= x <= 1 and 0 <= y <= 1):
            raise SystemExit(f"--foco {txt}: x e y van de 0 a 1")
        focos.append([x, y])
    if len(focos) == 1:
        return focos * n
    if len(focos) != n:
        raise SystemExit(f"--foco: {len(focos)} focos para {n} fotos (uno para todas o uno por foto)")
    return focos


def cmd_elegir(a: argparse.Namespace) -> int:
    from PIL import Image
    fdir = pieza_dir(a.marca, a.pieza) / "fotos"
    carpeta = fdir / "_commons" / a.slug
    fichas_p = carpeta / "_fichas.json"
    if not fichas_p.exists():
        raise SystemExit(f"no hay búsqueda con --slug {a.slug} ({fichas_p.relative_to(_REPO_ROOT)}): primero `buscar`")
    fichas = json.loads(fichas_p.read_text(encoding="utf-8"))
    indices = [int(x) for x in a.elegir.split(",") if x.strip()]
    fuera = [i for i in indices if not 0 <= i < len(fichas)]
    if fuera:
        raise SystemExit(f"--elegir {fuera}: no están en la hoja (0-{len(fichas) - 1})")
    nombres = [re.sub(r"\.jpe?g$", "", n.strip(), flags=re.I) for n in (a.nombres or "").split(",") if n.strip()]
    if nombres and len(nombres) != len(indices):
        raise SystemExit(f"--nombres: {len(nombres)} nombres para {len(indices)} fotos")
    if len(set(nombres)) != len(nombres):
        raise SystemExit("--nombres: hay nombres repetidos")
    focos = _focos(a.foco, len(indices))
    reg_p = fdir / "_fotos.json"
    reg = json.loads(reg_p.read_text(encoding="utf-8")) if reg_p.exists() else {}
    cambios = 0
    for k, (idx, foco) in enumerate(zip(indices, focos)):
        f = fichas[idx]
        src = carpeta / Path(f["archivo"]).name             # en y01 las fichas guardan la ruta entera
        if not src.exists():
            print(f"#{idx}: falta {src.relative_to(_REPO_ROOT)} (¿se borró?): vuelve a `buscar` con el mismo --slug")
            continue
        if nombres:
            nombre = f"{nombres[k]}.jpg"
        else:
            ya = next((n for n, v in reg.items() if v.get("titulo") == f["titulo"] and (fdir / n).exists()), None)
            if ya:
                nombre = ya
            else:
                j = 1
                while f"{a.slug}_{j}.jpg" in reg or (fdir / f"{a.slug}_{j}.jpg").exists():
                    j += 1
                nombre = f"{a.slug}_{j}.jpg"
        dest = fdir / nombre
        ficha = reg.get(nombre) or {}
        misma = dest.exists() and (ficha.get("titulo") == f["titulo"] or filecmp.cmp(src, dest, shallow=False))
        if misma and ficha:
            # ya elegida: ni se copia (el mtime es la clave de la caché foto → clip) ni se toca el autor
            nota = "ya estaba"
            if foco is not None and ficha.get("foco") != foco:
                ficha["foco"] = foco
                nota += f"; foco → {foco[0]:g},{foco[1]:g}"
                cambios += 1
            print(f"#{idx}: fotos/{nombre} {nota}")
            continue
        if misma:
            print(f"#{idx}: fotos/{nombre} es esta foto, pero sin ficha en _fotos.json: se apunta (sin copiarla)")
        elif dest.exists() and not a.pisar:
            print(f"#{idx}: fotos/{nombre} ya es OTRA foto ({ficha.get('titulo', 'sin ficha')}): elige otro nombre o "
                  "--pisar")
            continue
        else:
            shutil.copyfile(src, dest)                      # fecha nueva: si pisa otra foto, su clip se rehace
        reg[nombre] = {"autor": _autor(f["autor"]), "fuente": f"Wikimedia Commons, {f['licencia']}",
                       "pagina": f["pagina"], "titulo": f["titulo"], "foco": foco or [0.5, 0.5],
                       "hoja": f"_commons/_hoja_{a.slug}.jpg #{idx}", "fecha": dt.date.today().isoformat()}
        cambios += 1
        with Image.open(dest) as im:
            giro = im.getexif().get(0x0112, 1)
        aviso = f"  ¡OJO: orientación EXIF {giro}, el vídeo la usa sin girar!" if giro not in (0, 1) else ""
        print(f"#{idx} → fotos/{nombre}  {f['ancho']}x{f['alto']} {f['sello']} · {reg[nombre]['autor']} "
              f"({f['licencia']}){aviso}")
        print(f"   en la pieza: {{imagen: fotos/{nombre}}}")
    if cambios:
        reg_p.write_text(json.dumps(reg, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"Fichas (autor y licencia para el post): {reg_p.relative_to(_REPO_ROOT)}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("buscar")
    b.add_argument("marca")
    b.add_argument("pieza")
    b.add_argument("consulta")
    b.add_argument("--slug", required=True, help="nombre corto (pedra_lume): carpeta fotos/_commons/<slug>/ y la hoja")
    b.add_argument("--n", type=int, default=16, help="candidatas en la hoja")
    b.add_argument("--calidad", default="featured,quality,todas",
                   help="sellos, en orden: featured (las mejores), quality (revisadas), todas (sin sello)")
    b.add_argument("--en-titulo", action="store_true", help="la consulta, en el nombre del archivo")
    b.add_argument("--min-lado", type=int, default=1000, help="lado corto mínimo en px")
    e = sub.add_parser("elegir")
    e.add_argument("marca")
    e.add_argument("pieza")
    e.add_argument("--slug", required=True)
    e.add_argument("--elegir", required=True, help="índices de la hoja: 0,3")
    e.add_argument("--nombres", help="fotos/<nombre>.jpg de cada una, en el mismo orden: pedra_lume_1,pedra_lume_2")
    e.add_argument("--foco", action="append", help="x,y (0-1) del recorte: uno para todas o uno por foto (repetido)")
    e.add_argument("--pisar", action="store_true", help="si el nombre ya es otra foto, cambiarla por esta")
    a = ap.parse_args()
    return {"buscar": cmd_buscar, "elegir": cmd_elegir}[a.cmd](a)


if __name__ == "__main__":
    raise SystemExit(main())
