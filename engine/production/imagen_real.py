"""¿Lleva imagen real? En las marcas de ciudad (`network: ciudades` en brand.yaml: Madrid, Barcelona…) el explicativo va
con fotos o vídeo real top del sitio, no solo dibujo (el autor, 6-nov-2026, b03 búnkers y b14 luces: «para cosas de ciudad
debemos agregar imágenes top siempre»): el gancho con imagen real y al menos la mitad de las escenas. Lo avisan
`pieza.py previa` y scripts/revisar_pieza.py; el listón de las fotos, en formats/ESCENAS_SKILL.md. Desde el 15-nov-2026,
también los avisos del plan de ciudades (enlaces y `sitio.noticia`: `avisos_plan_ciudad`)."""
from __future__ import annotations

import re
from pathlib import Path

from engine.core import fichas

REPO = Path(__file__).resolve().parents[2]
# foto real metida en el propio dibujo (b15: la del concierto, en base64), no el plano de fuentes/
_FOTO_EN_SVG = re.compile(r'<image\b[^>]*?\bhref="(?:data:image/(?:jpeg|jpg|webp)|[^"]*fotos/)', re.I)


def de_ciudad(marca: str) -> bool:
    p = REPO / "brands" / marca / "config" / "brand.yaml"
    return p.exists() and (fichas.cargar_yaml(p) or {}).get("network") == "ciudades"


def escena_real(e: dict, spec: dict, base: Path) -> bool:
    """Foto o vídeo real en la escena: de fondo (`video`, `videos`, `imagen` en modo foto) o dentro del SVG."""
    if isinstance(e.get("clip"), dict):   # clip comentado: vídeo real (16-nov-2026)
        return True
    f = e["fondo"] if "fondo" in e else spec.get("fondo")
    if isinstance(f, dict) and (f.get("video") or f.get("videos") or (f.get("imagen") and f.get("modo") == "foto")):
        return True
    svg = e.get("svg") or ""
    if not svg and e.get("svg_archivo") and (base / e["svg_archivo"]).exists():
        svg = (base / e["svg_archivo"]).read_text(encoding="utf-8", errors="replace")
    return bool(_FOTO_EN_SVG.search(svg))


def avisos(spec_path: Path, marca: str) -> list[str]:
    if not de_ciudad(marca):
        return []
    spec = fichas.cargar_yaml(Path(spec_path)) or {}
    if spec.get("formato") != "explica":
        return []
    escs = spec.get("escenas") or []
    orden = ((spec.get("ficha") or {}).get("edicion") or {}).get("orden")   # lo reordenado en el editor del panel
    if orden:
        escs = [escs[n - 1] for n in orden if 1 <= n <= len(escs)]
    if not escs:
        return []
    reales = [escena_real(e, spec, Path(spec_path).parent) for e in escs]
    out = []
    if not reales[0]:
        out.append("marca de ciudad: el gancho va sin foto ni vídeo real del sitio (fotograma 0 con imagen real top)")
    if sum(reales) * 2 < len(reales):
        out.append(f"marca de ciudad: solo {sum(reales)} de {len(reales)} escenas con foto o vídeo real (mínimo la mitad)")
    return out


def avisos_plan_ciudad(spec_path: Path, marca: str) -> list[str]:
    """Plan de ciudades (el autor, 15-nov-2026; docs/ARRANQUE_CIUDADES.md): toda pieza de ciudad lleva `enlaces:` (Barcelona,
    con ellos, saca 30-50 clics al día en la bio; Madrid, sin ellos, 10-18) y un `formato: local` solo se hace si el sitio
    es noticia (`sitio.noticia`; formats/LOCAL_SKILL.md). Avisos de scripts/revisar_pieza.py, no paran nada."""
    if not de_ciudad(marca):
        return []
    spec = fichas.cargar_yaml(Path(spec_path)) or {}
    out = []
    enl = spec.get("enlaces")
    if not (enl.get("lista") if isinstance(enl, dict) else enl):
        out.append("ciudad sin enlaces: falta `enlaces:` (la web oficial de lo que cuenta y, si encaja, afiliado de la "
                   "ciudad por /go; scripts/enlaces.py)")
    sitio = spec.get("sitio")
    if spec.get("formato") == "local" and not (isinstance(sitio, dict) and sitio.get("noticia")):
        out.append("local sin noticia: falta `sitio.noticia` (un sitio, solo con noticia: apertura con algo más, fecha, "
                   "precio o gratis, algo raro; formats/LOCAL_SKILL.md)")
    return out
