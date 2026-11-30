"""Portada = primer fotograma: con qué gesto abre la mascota cada pieza, en cualquier formato (10-nov-2026, el autor).

La mascota salía casi siempre con el mismo gesto de susto en la portada. Regla para todos los formatos con mascota:
el primer gesto es temático de la mascota o señala el título (`senalaArriba` / `senalaArribaIzq`) y no repite el de
las 3 piezas anteriores de la marca. Solo LEE guiones (y `salida/_local.json`); no cambia ningún render.

  explica y derivados (motor de escenas)  `codi.expr` de la primera escena (o el primer `momentos`, o `presentador.expr`)
  infografia                              `presentador.lineas[0].expr` (sin él, «asombro», el de infografia_video._gestos)
  local                                   lo que eligió el render (`salida/_local.json`) o `presentador.lineas[0].expr`
  carrusel                                `mascota.portada` (la diapositiva 1)
Sin mascota → None (no aplica).

Orden de las piezas: el de creación de su carpeta (las series de una marca mezclan prefijos: f35 y n02 en una marca de finanzas).
Orden: scripts\\python-gpu.cmd scripts\\pieza.py gestos <marca> [<id>]
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path

import yaml

from engine.core.paths import repo_root

SUSTO = {"asombro", "horror", "miedo", "exaltado"}
SENALA_TITULO = ("senalaArriba", "senalaArribaIzq")
# temáticos que no sirven de portada (dormido, escondido, borracho, quemado…)
NO_PORTADA = {"duerme", "aburrido", "escondido", "achispado", "varada", "arde", "vacio", "frio", "calor", "escupe",
              "tiznado", "desmayo", "camufla", "lengua", "metro",
              "dolares"}   # a escala pequeña los ojos de dólar parecen de susto (m42)
_MASCOTAS = repo_root() / "engine" / "production" / "mascotas"


def _yaml(p: Path) -> dict:
    # 14-nov-2026: con yaml.safe_load (Python puro) y cada pieza.yaml leída varias veces, `pieza.py arranque` tardaba
    # 23 s; fichas.cargar_yaml usa libyaml y lee cada archivo una vez mientras no cambie (aquí solo se lee, sin copia)
    try:
        from engine.core.fichas import cargar_yaml
        return cargar_yaml(Path(p), copia=False) or {}
    except Exception:  # noqa: BLE001
        return {}


def mascota_de(d: dict) -> str | None:
    pres = d.get("presentador") or {}
    if pres:
        return pres.get("mascota") or "codi"
    esc = d.get("escenas") or []
    if esc and isinstance(esc[0], dict) and esc[0].get("codi"):
        return "codi"
    return None


def _primera_escena(d: dict) -> dict:
    esc = [e for e in (d.get("escenas") or []) if isinstance(e, dict)]
    orden = ((d.get("ficha") or {}).get("edicion") or {}).get("orden")   # reordenado en el panel
    if orden and 1 <= int(orden[0]) <= len(esc):
        return esc[int(orden[0]) - 1]
    return esc[0] if esc else {}


def primer_gesto(pieza_dir: Path) -> str | None:
    """Con qué gesto abre la mascota la pieza (lo que sale en la portada). None si no lleva mascota."""
    p = Path(pieza_dir) / "pieza.yaml"
    if not p.exists():
        return None
    d = _yaml(p)
    pres = d.get("presentador") or {}
    lin = pres.get("lineas") or []
    lin0 = (lin[0] if isinstance(lin, list) and lin else (lin.get(0) or lin.get("0") if isinstance(lin, dict) else None)) or {}
    fmt = d.get("formato")
    if fmt == "local":
        reg = Path(pieza_dir) / "salida" / "_local.json"
        if reg.exists():
            try:
                return json.loads(reg.read_text(encoding="utf-8")).get("primer_gesto")
            except Exception:  # noqa: BLE001
                pass
        return lin0.get("expr")
    if fmt == "carrusel":   # la mascota fija de la portada (formats/carrusel.py)
        m = d.get("mascota")
        return (m.get("portada") or "senalaArribaIzq") if isinstance(m, dict) else ("senalaArribaIzq" if m else None)
    if fmt == "infografia":
        return (lin0.get("expr") or pres.get("expr") or "asombro") if pres else None
    e0 = _primera_escena(d)
    cd = e0.get("codi")
    if not (cd or pres) or cd is False:
        return None
    cd = cd if isinstance(cd, dict) else {}
    mom = [m for m in (cd.get("momentos") or []) if isinstance(m, dict) and m.get("expr")]
    return cd.get("expr") or (mom[0]["expr"] if mom else None) or pres.get("expr") or "neutro"


def _nacida(d: Path) -> float:
    st = os.stat(d)
    return getattr(st, "st_birthtime", st.st_ctime)


def _num(pid: str) -> int:
    m = re.match(r"[a-z]+(\d+)", pid)
    return int(m.group(1)) if m else -1


def piezas_ordenadas(marca: str) -> list[Path]:
    """Carpetas de pieza de la marca, de la más antigua a la más nueva (sin descartadas)."""
    base = repo_root() / "brands" / marca / "piezas"
    if not base.exists():
        return []
    ds = [d for d in base.iterdir() if d.is_dir() and not d.name.startswith((".", "_")) and (d / "pieza.yaml").exists()]
    ds = [d for d in ds if ((_yaml(d / "pieza.yaml").get("ficha") or {}).get("estado")) != "descartada"]
    return sorted(ds, key=lambda d: (_nacida(d), _num(d.name), d.name))


def anteriores(marca: str, pid: str | None = None, *, formato: str | None = None) -> list[Path]:
    """Piezas anteriores a `pid` (más reciente primero). Si `pid` no existe todavía: las últimas de la marca."""
    todas = piezas_ordenadas(marca)
    nombres = [d.name for d in todas]
    previas = todas[: nombres.index(pid)] if pid in nombres else [d for d in todas if d.name != pid]
    previas = list(reversed(previas))
    if formato:
        previas = [d for d in previas if _yaml(d / "pieza.yaml").get("formato") == formato]
    return previas


def gestos_recientes(marca: str, pid: str | None = None, n: int = 3) -> list[tuple[str, str]]:
    """(pieza, primer gesto) de las `n` piezas anteriores de la marca con mascota, más reciente primero."""
    out = []
    for d in anteriores(marca, pid):
        g = primer_gesto(d)
        if g:
            out.append((d.name, g))
        if len(out) >= n:
            break
    return out


def disponibles(mascota: str) -> list[str]:
    js = _MASCOTAS / f"{mascota}.js"
    if not js.exists():
        return []
    txt = js.read_text(encoding="utf-8")
    i = txt.find("const EXPR = {")
    return re.findall(r"(?m)^  ([A-Za-z]+): \{", txt[i:]) if i >= 0 else []


def _comunes() -> set[str]:
    conj = [set(disponibles(p.stem)) for p in _MASCOTAS.glob("*.js") if p.stem not in ("rig", "codi")]
    conj = [c for c in conj if c]
    return set.intersection(*conj) if conj else set()


def tematicos(mascota: str) -> list[str]:
    """Gestos propios de la mascota (no los comunes a todas) que valen de portada."""
    com = _comunes()
    return [g for g in disponibles(mascota) if g not in com and g not in NO_PORTADA]


def mascota_marca(marca: str, pid: str | None = None) -> str | None:
    if pid:
        p = repo_root() / "brands" / marca / "piezas" / pid / "pieza.yaml"
        if p.exists():
            m = mascota_de(_yaml(p))
            if m:
                return m
    for d in reversed(piezas_ordenadas(marca)):
        m = mascota_de(_yaml(d / "pieza.yaml"))
        if m:
            return m
    return None


def gestos_libres(marca: str, pid: str | None = None, mascota: str | None = None, k: int = 3) -> list[str]:
    """2-3 gestos de portada libres: temáticos de la mascota que no abrieron las últimas piezas (los menos usados
    primero, rotando por id) y señalar el título."""
    mascota = mascota or mascota_marca(marca, pid) or "codi"
    usados3 = {g for _, g in gestos_recientes(marca, pid, 3)}
    usados10 = [g for _, g in gestos_recientes(marca, pid, 10)]
    tem = [g for g in tematicos(mascota) if g not in usados3]
    giro = int(hashlib.md5((pid or marca).encode()).hexdigest(), 16) % max(1, len(tem))
    tem = tem[giro:] + tem[:giro]
    tem.sort(key=lambda g: usados10.count(g))       # estable: los menos usados primero, con el giro dentro
    senala = [g for g in SENALA_TITULO if g not in usados3]
    return (tem[: k - 1] + senala[:1])[:k] if senala else tem[:k]


def avisos(marca: str, pid: str, *, gesto: str | None = None, susto_siempre: bool = False) -> list[str]:
    """Avisos (no bloquean) sobre el primer gesto de `pid`: repite el de alguna de las 3 anteriores, o es de susto
    y alguna de las anteriores también (`susto_siempre`: avisa de cualquier susto, como en `local`)."""
    pdir = repo_root() / "brands" / marca / "piezas" / pid
    g0 = gesto or primer_gesto(pdir)
    if not g0:
        return []
    rec = gestos_recientes(marca, pid, 3)
    out = []
    libres = ", ".join(gestos_libres(marca, pid))
    rep = [p for p, g in rec if g == g0]
    if rep:
        out.append(f"portada: el primer gesto «{g0}» repite el de {', '.join(rep)}; libres: {libres}")
    if g0 in SUSTO and (susto_siempre or any(g in SUSTO for _, g in rec)) and not rep:
        sus = [f"{p}={g}" for p, g in rec if g in SUSTO]
        out.append(f"portada: abre con susto («{g0}»)" + (f" y {', '.join(sus)} también" if sus else "")
                   + f"; mejor temático o señalando el título: {libres}")
    return out


def informe(marca: str, pid: str | None = None, n: int = 6) -> str:
    """Texto para la orden `pieza.py gestos`: primer gesto de las últimas piezas y los gestos libres."""
    masc = mascota_marca(marca, pid)
    if not masc:
        return f"{marca}: sus piezas no llevan mascota (no aplica)"
    rec = gestos_recientes(marca, pid, n)
    lin = [f"{marca} · mascota {masc}" + (f" · antes de {pid}" if pid else "") + " · portada = primer fotograma"]
    for k, (p, g) in enumerate(rec):
        marca_txt = " (susto)" if g in SUSTO else ""
        lin.append(f"  {'*' if k < 3 else ' '} {p}: {g}{marca_txt}")
    lin.append("  (* = las 3 que no se repiten)")
    lin.append(f"libres: {', '.join(gestos_libres(marca, pid, masc))}")
    lin.append(f"temáticos de {masc}: {', '.join(tematicos(masc)) or '—'}")
    if pid:
        g = primer_gesto(repo_root() / "brands" / marca / "piezas" / pid)
        if g:
            lin.append(f"{pid} abre con «{g}»" + ("" if not avisos(marca, pid) else " → " + "; ".join(avisos(marca, pid))))
    return "\n".join(lin)
