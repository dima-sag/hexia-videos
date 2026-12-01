"""Ficha de estado de cada pieza y lista de ideas de cada marca.

Cada pieza vive en `brands/<marca>/piezas/<id>/pieza.yaml`: arriba `formato` y `ficha` (estado,
fecha prevista, canales con su estado/URL), debajo el guion del formato. La ficha se reescribe
sin tocar el resto del archivo (comentarios incluidos).

Las ideas de cada marca están en `brands/<marca>/ideas/ideas.yaml` (lista de propuestas con
estado propuesta | aprobada | descartada). El panel de claude.ai muestra ambas cosas; lo que se
marca allí (aprobar una idea, "ya lo he subido") vuelve aquí con `aplicar_panel`.
"""

from __future__ import annotations

import copy
import datetime as dt
import os
import re
import sys
import threading
import time
from contextlib import contextmanager, redirect_stdout
from pathlib import Path
from typing import Any

import yaml

from engine.core.paths import brand_root, brands_root

ESTADOS = ["idea", "aprobada", "produccion", "revision", "lista", "programada", "publicada", "descartada"]
ESTADOS_CANAL = ["pendiente", "programado", "publicado", "no"]

# 6-nov-2026: cada sincronización del panel tardaba ~95 s aunque no hubiera nada, casi todo leyendo YAML con el lector en
# Python (las 148 fichas, 9 veces por pasada). Con el de C (libyaml, el mismo resultado: comprobado en todas) y cada
# archivo leído una vez mientras no cambie, son unos segundos
_LECTOR = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
_LEIDOS: dict[Path, tuple[int, int, Any]] = {}


def cargar_yaml(p: Path, copia: bool = True) -> Any:
    """El YAML de `p`, leído una vez mientras no cambien su fecha ni su tamaño. Devuelve una copia (quien lo recibe puede
    tocarlo); `copia=False` solo si no se va a tocar."""
    st = p.stat()
    c = _LEIDOS.get(p)
    if not c or c[:2] != (st.st_mtime_ns, st.st_size):
        c = (st.st_mtime_ns, st.st_size, yaml.load(p.read_text(encoding="utf-8"), Loader=_LECTOR))
        _LEIDOS[p] = c
    return copy.deepcopy(c[2]) if copia else c[2]


def ruta(marca: str, pid: str) -> Path:
    return brand_root(marca) / "piezas" / pid / "pieza.yaml"


def leer(marca: str, pid: str) -> dict[str, Any]:
    return cargar_yaml(ruta(marca, pid)) or {}


def _canales_marca(marca: str) -> list[str]:
    cfg = brand_root(marca) / "config" / "brand.yaml"
    datos = cargar_yaml(cfg) if cfg.exists() else {}
    return list((datos or {}).get("canales") or ["instagram", "tiktok", "youtube"])


def escribir_ficha(marca: str, pid: str, ficha: dict[str, Any]) -> None:
    """Sustituye el bloque `ficha:` (líneas indentadas que le siguen) por la ficha nueva."""
    p = ruta(marca, pid)
    texto = p.read_text(encoding="utf-8")
    nuevo = yaml.safe_dump({"ficha": ficha}, allow_unicode=True, sort_keys=False, width=200).rstrip("\n")
    # `\n+`: unas notas con DOS líneas en blanco seguidas (un párrafo separado con «\n\n») cortaban el bloque a medias y el
    # resto de la ficha vieja se quedaba pegado debajo de la nueva, repetido (h03, 25-nov-2026)
    m = re.search(r"^ficha:\n(?:[ \t]+.*\n|\n+(?=[ \t]))*", texto, flags=re.M)
    if m:
        texto = texto[:m.start()] + nuevo + "\n" + texto[m.end():]
    else:
        texto = nuevo + "\n\n" + texto
    p.write_text(texto, encoding="utf-8")
    _LEIDOS.pop(p, None)


def poner_estado(marca: str, pid: str, estado: str) -> None:
    if estado not in ESTADOS:
        raise ValueError(f"estado '{estado}' (válidos: {', '.join(ESTADOS)})")
    f = leer(marca, pid).get("ficha") or {}
    f["estado"] = estado
    escribir_ficha(marca, pid, f)


def marcar_canal(marca: str, pid: str, canal: str, estado: str, *, url: str | None = None,
                 fecha: str | None = None, via: str | None = None,
                 extra: dict[str, Any] | None = None) -> dict[str, Any]:
    """Actualiza un canal. Si todos los canales quedan publicados (o "no"), la pieza pasa
    a publicada; si alguno está programado y ninguno pendiente, a programada (y vuelve a lista
    si se cancela). `extra`: más campos del canal (cuando, prueba…); None borra el campo."""
    if estado not in ESTADOS_CANAL:
        raise ValueError(f"estado de canal '{estado}' (válidos: {', '.join(ESTADOS_CANAL)})")
    f = leer(marca, pid).get("ficha") or {}
    canales = f.setdefault("canales", {})
    c = canales.setdefault(canal, {})
    c["estado"] = estado
    for k, v in (("url", url), ("fecha", fecha), ("via", via)):
        if v:
            c[k] = v
    for k, v in (extra or {}).items():
        if v is None:
            c.pop(k, None)
        else:
            c[k] = v
    estados = [(v or {}).get("estado", "pendiente") for v in canales.values()]
    if f.get("estado") in ("descartada", "publicada"):
        pass   # publicada se queda así aunque se le añada una red después (Facebook con lo ya subido, 30-oct-2026)
    elif all(e in ("publicado", "no") for e in estados):
        f["estado"] = "publicada"
    elif "pendiente" not in estados and "programado" in estados:
        f["estado"] = "programada"
    elif f.get("estado") == "programada":
        f["estado"] = "lista"
    escribir_ficha(marca, pid, f)
    return f


def poner_campos(marca: str, pid: str, **campos: Any) -> None:
    """Cambia campos sueltos de la ficha (fecha_prevista, estado_previo…); None los borra."""
    f = leer(marca, pid).get("ficha") or {}
    for k, v in campos.items():
        if v is None:
            f.pop(k, None)
        else:
            f[k] = v
    escribir_ficha(marca, pid, f)


def nueva(marca: str, pid: str, formato: str, titulo: str, *, angulo: str | None = None) -> Path:
    """Crea brands/<marca>/piezas/<pid>/pieza.yaml con la ficha. Formato `local` (10-nov-2026): con el esqueleto del
    ángulo (formats/local.py, esqueleto), con el tema, el lado de la mascota y la llamada ya fijados."""
    p = ruta(marca, pid)
    if p.exists():
        raise FileExistsError(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    ficha = {"titulo": titulo, "estado": "produccion", "fecha_prevista": None,
             # un vídeo largo (16:9, minutos) no cabe en un reel de Facebook (3-90 s)
             # un carrusel (imágenes) solo va a Instagram
             "canales": {c: {"estado": "no" if (formato == "largo" and c == "facebook")
                             or (formato == "carrusel" and c != "instagram") else "pendiente"}
                         for c in _canales_marca(marca)}, "notas": ""}
    # lo que la marca quiere en todas sus piezas (`pieza_base:` en su config/production.yaml: estilo, presentador,
    # música, voz…; lo escribe /marca en el kit de vídeos, 1-dic-2026). Sin `pieza_base`, la pieza sale como siempre
    prod = brand_root(marca) / "config" / "production.yaml"
    base = dict((cargar_yaml(prod) or {}).get("pieza_base") or {}) if prod.exists() else {}
    video = {"cierre": -0.03, "pausa_max": 0.2, **(base.pop("video", None) or {})}
    cuerpo = (f"# Pieza {pid} · formato {formato}\nformato: {formato}\n"
              + yaml.safe_dump({"ficha": ficha}, allow_unicode=True, sort_keys=False, width=200)
              + f'\nid: "{pid}"\ntitulo: "{titulo}"\n'
              # sin pausas muertas, por defecto en las piezas nuevas (el autor, 24-oct-2026): hueco entre escenas (explica y
              # codi) y silencios de dentro de cada frase. La voz, el modelo, la velocidad y el bucle van en este mismo
              # bloque: un segundo `video:` lo pisaría entero (pieza.py render lo avisa)
              + yaml.safe_dump({"video": video}, allow_unicode=True, sort_keys=False, width=200)
              + (f"# de la marca (pieza_base en brands/{marca}/config/production.yaml)\n"
                 + yaml.safe_dump(base, allow_unicode=True, sort_keys=False, width=200, default_flow_style=None)
                 if base else "")
              + f"# … guion del formato (ver engine/production/formats/{formato}.py)\n")
    try:   # toda pieza nueva declara UNA llamada de la lista, la que toca (el autor, 10-nov-2026; docs/CTA.md)
        from scripts import cta as _cta
        cuerpo += "" if formato == "local" else _cta.bloque_yaml(marca, pid, formato)   # local: en su esqueleto
    except Exception as e:  # noqa: BLE001  (sin la llamada, revisar_pieza lo avisa)
        cuerpo += f"# cta: {{tipo, voz, texto}}   (no se pudo fijar: {str(e)[:80]}; usa scripts/cta.py siguiente {marca})\n"
    try:   # y qué es y de qué va, para medir qué contenido funciona (el autor, 20-nov-2026; docs/CONTENIDO.md)
        from scripts import contenido as _contenido
        cuerpo += _contenido.bloque_yaml(marca)
    except ImportError:   # copias del motor sin scripts/contenido.py (los kits): no se declara
        pass
    except Exception as e:  # noqa: BLE001  (sin el bloque, revisar_pieza lo avisa)
        cuerpo += f"# contenido: {{tipo, tema, caduca}}   (no se pudo leer la lista: {str(e)[:80]}; scripts/contenido.py lista {marca})\n"
    if formato == "local":   # un solo bloque `video:` (el de arriba chocaba con el de la guía) y los huecos a rellenar
        from engine.production.formats.local import esqueleto
        cuerpo = cuerpo[: cuerpo.index("video:\n")] + esqueleto(marca, pid, angulo or "precio")
    p.write_text(cuerpo, encoding="utf-8")
    return p


def todas(marca: str | None = None) -> dict[str, list[dict[str, Any]]]:
    """{marca: [{id, formato, ficha, ruta}]} de todas las marcas (o de una)."""
    out: dict[str, list[dict[str, Any]]] = {}
    marcas = [marca] if marca else sorted(d.name for d in brands_root().iterdir() if d.is_dir() and not d.name.startswith("_"))
    for m in marcas:
        piezas = []
        for p in sorted((brand_root(m) / "piezas").glob("*/pieza.yaml")):
            d = cargar_yaml(p, copia=False) or {}
            piezas.append({"id": p.parent.name, "formato": d.get("formato"), "ficha": copy.deepcopy(d.get("ficha") or {}),
                           "titulo": d.get("titulo"), "caption_texto": d.get("caption_texto"),
                           "contenido": copy.deepcopy(d.get("contenido")), "ruta": p})   # tipo y tema: scripts/contenido.py
        if piezas or (brand_root(m) / "ideas").exists():
            out[m] = piezas
    return out


# ---------- ideas ----------

def ruta_ideas(marca: str) -> Path:
    return brand_root(marca) / "ideas" / "ideas.yaml"


def ideas(marca: str) -> list[dict[str, Any]]:
    p = ruta_ideas(marca)
    return (cargar_yaml(p) or {}).get("ideas", []) if p.exists() else []


# TURNO DE ideas.yaml (25-nov-2026, cola dual Claude Code + Antigravity): el panel (cada minuto), las tareas de Claude
# y las sesiones de Antigravity leen y reescriben el mismo ideas.yaml. Leer-cambiar-escribir va con el cerrojo
# `ideas_<marca>` (engine/core/cerrojo.py, entre procesos) y la escritura es atómica (.tmp + replace), para que nadie
# pise el cambio de otro ni lea el archivo a medio escribir. Reentrante en el mismo hilo: actualizar_idea → guardar_ideas.
_TURNOS_IDEAS = threading.local()


@contextmanager
def turno_ideas(marca: str):
    """Turno exclusivo sobre brands/<marca>/ideas/ideas.yaml. Para leer, cambiar y guardar sin que otro proceso escriba
    entre medias: `with fichas.turno_ideas(m): lista = fichas.ideas(m); …; fichas.guardar_ideas(m, lista)`."""
    nombre = f"ideas_{marca}"
    tenidos = _TURNOS_IDEAS.__dict__.setdefault("tenidos", {})
    if tenidos.get(nombre):
        tenidos[nombre] += 1
        try:
            yield
        finally:
            tenidos[nombre] -= 1
        return
    from engine.core.cerrojo import cerrojo
    turno = cerrojo(nombre, f"ideas.yaml de {marca}", espera_max=300, cada=0.2)
    with redirect_stdout(sys.stderr):   # el «espero mi turno» no puede ensuciar una salida JSON (referencias.py siguientes)
        turno.__enter__()
    tenidos[nombre] = 1
    try:
        yield
    finally:
        tenidos.pop(nombre, None)
        turno.__exit__(None, None, None)


def _escribir_atomico(p: Path, texto: str) -> None:
    tmp = p.with_name(f"{p.name}.{os.getpid()}.tmp")
    tmp.write_text(texto, encoding="utf-8")
    for intento in range(20):   # en Windows, replace falla si otro proceso tiene el archivo abierto justo en ese momento
        try:
            os.replace(tmp, p)
            return
        except PermissionError:
            if intento == 19:
                tmp.unlink(missing_ok=True)
                raise
            time.sleep(0.1)


def guardar_ideas(marca: str, lista: list[dict[str, Any]], cabecera: str = "") -> None:
    p = ruta_ideas(marca)
    p.parent.mkdir(parents=True, exist_ok=True)
    with turno_ideas(marca):
        previa = ""
        if p.exists():
            previa = "".join(l for l in p.read_text(encoding="utf-8").splitlines(keepends=True) if l.startswith("#"))
        _escribir_atomico(p, (cabecera or previa) + yaml.safe_dump({"ideas": lista}, allow_unicode=True, sort_keys=False,
                                                                     width=200))
        _LEIDOS.pop(p, None)


ESTADOS_IDEA = ["propuesta", "aprobada", "descartada", "a_producir", "en_produccion", "producida",
                # «Replicar vídeo» del panel (ideas con `referencia: <url>`, scripts/referencias.py; 24-oct-2026):
                # primero se miden (por_medir → medida) y solo pasan a la cola de creación cuando el autor lo pide
                "por_medir", "medida", "replicar", "replicando", "sin_plantilla", "crear_plantilla", "error",
                # vídeo largo de YouTube (29-oct-2026): el esquema por capítulos espera el OK del autor antes de producir
                "esquema",
                # noticia o web pegada en el panel (5-nov-2026, scripts/dossier_noticia.py): se analiza antes de gastar en el
                # vídeo y, si no cuadra, el dossier espera al autor
                "investigar", "investigando", "dossier",
                # «Vídeo de chollos» de un clic (6-nov-2026, scripts/chollos_auto.py): el PC comprueba los precios y luego a_producir
                "comprobando"]


def actualizar_idea(marca: str, idea_id: str, **campos: Any) -> None:
    """Cambia campos de una idea (estado, tipo, indicaciones, pieza…); None los borra."""
    if "estado" in campos and campos["estado"] not in ESTADOS_IDEA:
        raise ValueError(f"estado de idea '{campos['estado']}' (válidos: {', '.join(ESTADOS_IDEA)})")
    with turno_ideas(marca):   # leer y guardar en el mismo turno: nadie escribe entre medias
        lista = ideas(marca)
        for i in lista:
            if i["id"] == idea_id:
                for k, v in campos.items():
                    if v is None:
                        i.pop(k, None)
                    else:
                        i[k] = v
        guardar_ideas(marca, lista)


def tipos() -> list[dict[str, Any]]:
    """Catálogo de tipos de vídeo (engine/production/formats/catalogo.yaml)."""
    p = Path(__file__).resolve().parents[1] / "production" / "formats" / "catalogo.yaml"
    return (cargar_yaml(p) or {}).get("tipos", [])


def tipo_por_defecto(marca: str, formato: str | None) -> str | None:
    """Tipo del catálogo que corresponde al `formato` de una idea en esa marca."""
    candidatos = []
    for t in tipos():
        d = t.get("desde_idea") or []
        if isinstance(d, dict):
            if formato in (d.get(marca) or []):
                return t["id"]
        elif formato in d and marca in (t.get("marcas") or []):
            candidatos.append(t["id"])
    return candidatos[0] if candidatos else None


def decidir_idea(marca: str, idea_id: str, estado: str, comentario: str = "") -> None:
    with turno_ideas(marca):
        lista = ideas(marca)
        for i in lista:
            if i["id"] == idea_id:
                i["estado"] = estado
                i["decidida"] = dt.date.today().isoformat()
                if comentario:
                    i["comentario"] = comentario
        guardar_ideas(marca, lista)
