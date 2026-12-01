"""Panel local del kit: tu marca (colores, mascota, música, voz), tus vídeos (verlos, descargarlos, copiar el texto del
post) y tus ideas. Se abre en tu navegador y no sale de tu ordenador: escucha solo en 127.0.0.1, sin subir nada.

    doble clic en panel.cmd (Windows) o panel.command (Mac)
    scripts\\python-gpu.cmd scripts\\panel.py [--puerto 8790] [--sin-abrir]

Lo que cambias en «Mi marca» se guarda en brands/<marca>/config/ (brand.yaml y production.yaml: `pieza_base`,
`estilos_explica`, `voice`) y vale para los vídeos NUEVOS. Escribir guiones y dibujar sigue siendo cosa del chat
(Claude Code o Antigravity): desde «Ideas» se copia la orden para pegarla allí.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import mimetypes
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import unicodedata
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "scripts"))

import yaml  # noqa: E402

BRANDS = RAIZ / "brands"
ACTIVA = BRANDS / "_activa.txt"
PALETAS = BRANDS / "_shared" / "paletas.yaml"
MUSICA = BRANDS / "_shared" / "musica"
CACHE = RAIZ / "salida" / "panel"
HTML = Path(__file__).with_suffix(".html")
SERVIBLE = ("brands/", "salida/")                 # lo único que el panel sirve como archivo
NO_MASCOTA = {"rig", "presentador", "comun", "capa", "portada", "__init__"}
NOMBRE_MASCOTA = {"ejemplo": "Pip"}
# estilos del motor que se ofrecen además de las paletas (los demás son de marcas concretas)
MOTOR = {"noche": ("Noche", "Gris noche y naranja: el de Pip"), "pizarra": ("Pizarra", "Verde pizarra y tiza amarilla"),
         "pop": ("Pop", "Colores vivos, desenfadado")}
_cerrojo = threading.Lock()
_voces_edge: list[dict] | None = None
_version: dict = {"n": 0, "titulos": [], "mirado": False}


def mira_version() -> None:
    """En segundo plano al abrir el panel: ¿hay versión nueva del kit en GitHub? (scripts/actualizar.py)"""
    if (_env().get("CE_KIT_SIN_AVISOS") or os.environ.get("CE_KIT_SIN_AVISOS", "")).strip() in ("1", "si", "sí", "true"):
        _version["mirado"] = True
        return
    try:
        import actualizar
        n, titulos = actualizar.novedades()
        _version.update(n=n, titulos=titulos[:8])
    except Exception:  # noqa: BLE001  (sin internet o sin git: no se avisa)
        pass
    _version["mirado"] = True


# ---------- utilidades ----------

def _yaml(p: Path) -> dict:
    return (yaml.safe_load(p.read_text(encoding="utf-8")) or {}) if p.exists() else {}


def _guarda_yaml(p: Path, datos: dict, cabecera: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(cabecera + yaml.safe_dump(datos, allow_unicode=True, sort_keys=False, width=110,
                                            default_flow_style=None), encoding="utf-8")
    tmp.replace(p)


def _slug(texto: str) -> str:
    s = unicodedata.normalize("NFKD", texto.lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:40] or "mi-marca"


def _marcas() -> list[dict]:
    out = []
    for d in sorted(BRANDS.iterdir()):
        if d.is_dir() and not d.name.startswith("_") and (d / "config").exists():
            out.append({"slug": d.name, "nombre": _yaml(d / "config" / "brand.yaml").get("name") or d.name})
    return out


def _activa() -> str:
    try:
        s = ACTIVA.read_text(encoding="utf-8").strip()
    except OSError:
        s = ""
    return s if s and (BRANDS / s / "config").exists() else "ejemplo"


def _marca_valida(m: str) -> str:
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", m or "") or not (BRANDS / m / "config").exists():
        raise ValueError(f"no existe la marca «{m}»")
    return m


def _paletas() -> dict[str, dict]:
    return _yaml(PALETAS).get("paletas") or {}


def _mascotas() -> list[dict]:
    d = RAIZ / "engine" / "production" / "mascotas"
    ids = sorted(p.stem for p in d.glob("*.py") if p.stem not in NO_MASCOTA and (d / f"{p.stem}.js").exists())
    return [{"id": i, "nombre": NOMBRE_MASCOTA.get(i, i.capitalize())} for i in ids]


def _musica() -> dict[str, list[str]]:
    tonos: dict[str, list[str]] = {}
    for p in sorted(MUSICA.glob("*.mp3")):
        tonos.setdefault(re.sub(r"_\d+$", "", p.stem), []).append(f"brands/_shared/musica/{p.name}")
    return tonos


def _env() -> dict[str, str]:
    try:
        from dotenv import dotenv_values
        return {k: v or "" for k, v in dotenv_values(RAIZ / ".env").items()} if (RAIZ / ".env").exists() else {}
    except ImportError:
        return {}


def _abrir(ruta: Path) -> None:
    if sys.platform == "win32":
        os.startfile(str(ruta))  # noqa: S606
    else:
        subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(ruta)])


# ---------- datos para la página ----------

def estado(marca: str | None) -> dict:
    m = _marca_valida(marca) if marca else _activa()
    base = BRANDS / m / "config"
    prod = _yaml(base / "production.yaml")
    from engine.production import voice
    e = _env()
    return {
        "activa": _activa(), "marca": m, "marcas": _marcas(),
        "brand": _yaml(base / "brand.yaml"),
        "voice": prod.get("voice") or {}, "pieza_base": prod.get("pieza_base") or {},
        "estilos_marca": list((prod.get("estilos_explica") or {}).keys()),
        "hashtags": prod.get("hashtags") or [],
        "paletas": [{"id": k, "nombre": v.get("nombre", k), "desc": v.get("desc", "")} for k, v in _paletas().items()],
        "motor": [{"id": k, "nombre": n, "desc": dsc} for k, (n, dsc) in MOTOR.items()],
        "mascotas": _mascotas(), "musica": _musica(), "plantillas": plantillas(m),
        "edge": {"voz": e.get("CE_VOZ_EDGE") or voice.EDGE_VOZ, "tono": e.get("CE_VOZ_EDGE_TONO") or voice.EDGE_TONO,
                 "ritmo": e.get("CE_VOZ_EDGE_RITMO") or voice.EDGE_RITMO},
        "hay_clave": bool(e.get("ELEVENLABS_API_KEY") or os.environ.get("ELEVENLABS_API_KEY")),
        "clave_tapada": _tapada(e.get("ELEVENLABS_API_KEY") or os.environ.get("ELEVENLABS_API_KEY", "")),
    }


def _tapada(k: str) -> str:
    """Solo el principio y el final de la clave: nunca sale entera del servidor."""
    return f"{k[:5]}…{k[-4:]}" if len(k) > 12 else ""


def guardar_clave(clave: str) -> dict:
    """La clave de ElevenLabs pegada en el panel: se comprueba contra ElevenLabs y va a .env (como clave_elevenlabs.py)."""
    import clave_elevenlabs as ce
    clave = (clave or "").strip()
    if not re.fullmatch(r"sk_[A-Za-z0-9]{20,}", clave):
        raise ValueError("eso no parece una clave de ElevenLabs (empieza por «sk_»): cópiala entera con su botón")
    ok, texto = ce.comprobar(clave)
    if not ok:
        raise ValueError(f"no la he guardado: {texto}")
    with _cerrojo:
        ce.guardar(clave)
    os.environ["ELEVENLABS_API_KEY"] = clave   # para este panel; el motor la lee de .env
    return {"ok": True, "texto": texto, "tapada": _tapada(clave)}


def videos() -> list[dict]:
    out = []
    for mp4 in BRANDS.glob("*/piezas/*/salida/*_FINAL.mp4"):
        pieza = mp4.parents[1]
        if pieza.parents[1].name.startswith("_"):
            continue
        spec = _yaml(pieza / "pieza.yaml")
        pub = mp4.parent / f"{pieza.name}_PUBLISH.txt"
        texto = pub.read_text(encoding="utf-8") if pub.exists() else (spec.get("caption_texto") or "")
        portada = mp4.parent / f"{pieza.name}_portada.png"
        rel = lambda p: p.relative_to(RAIZ).as_posix()  # noqa: E731
        out.append({"marca": pieza.parents[1].name, "id": pieza.name, "titulo": str(spec.get("titulo") or pieza.name).replace("*", ""),
                    "video": rel(mp4), "portada": rel(portada) if portada.exists() else "",
                    "fecha": mp4.stat().st_mtime, "mb": round(mp4.stat().st_size / 1e6, 1), "texto": texto,
                    "musica": spec.get("musica") is not False, "carpeta": rel(mp4.parent)})
    return sorted(out, key=lambda v: -v["fecha"])


def ideas(marca: str) -> list[dict]:
    m = _marca_valida(marca)
    lista = _yaml(BRANDS / m / "ideas" / "ideas.yaml").get("ideas") or []
    return [{**i, "orden": orden(m, i)} for i in lista]


# ---------- cambios ----------

def guardar(d: dict) -> dict:
    m = _marca_valida(d.get("marca", ""))
    base = BRANDS / m / "config"
    with _cerrojo:
        b = _yaml(base / "brand.yaml")
        for k in ("name", "tipo", "mission", "audience", "tone", "language", "primary_market", "web"):
            if k in (d.get("brand") or {}):
                b[k] = str(d["brand"][k]).strip()
        for k in ("temas", "temas_no", "reglas", "canales"):
            if k in (d.get("brand") or {}):
                v = d["brand"][k]
                b[k] = [x.strip() for x in (v.split(",") if isinstance(v, str) else v) if x.strip()]
        b["slug"] = m
        _guarda_yaml(base / "brand.yaml", b, "# Quién es la marca (lo editan /marca y el panel). La IA lo lee antes de "
                                            "cada idea y cada guion.\n")
        p = _yaml(base / "production.yaml")
        pb = dict(p.get("pieza_base") or {})
        est = d.get("estilo") or {}
        if est.get("id"):
            if est.get("tipo") == "paleta":
                pal = _paletas().get(est["id"])
                if not pal:
                    raise ValueError(f"no hay paleta «{est['id']}»")
                p.setdefault("estilos_explica", {})[est["id"]] = pal["estilo"]
            elif est.get("tipo") == "motor":
                if est["id"] not in MOTOR:
                    raise ValueError(f"no hay estilo «{est['id']}»")
            elif est["id"] not in (p.get("estilos_explica") or {}):
                raise ValueError(f"la marca no tiene el estilo «{est['id']}»")
            pb["estilo"] = est["id"]
        if "mascota" in d:
            mas = d["mascota"] or {}
            if mas.get("id"):
                if mas["id"] not in {x["id"] for x in _mascotas()}:
                    raise ValueError(f"no hay mascota «{mas['id']}»")
                pb["presentador"] = {**(pb.get("presentador") or {"escala": 0.66, "y": 1430}),
                                     "mascota": mas["id"], "pos": "dcha" if mas.get("pos") == "dcha" else "izda"}
            else:
                pb.pop("presentador", None)
        if "musica" in d:
            tono = d["musica"]
            pb["musica"] = {"carpeta": "brands/_shared/musica", "tono": tono} if tono else False
        vid = dict(pb.get("video") or {})
        if d.get("velocidad"):
            vid["velocidad"] = round(float(d["velocidad"]), 2)
        vid.setdefault("loop", True)
        pb["video"] = vid
        p["pieza_base"] = pb
        v = d.get("voice") or {}
        if v:
            pv = dict(p.get("voice") or {"provider": "elevenlabs"})
            for k in ("voice_id", "voice_name", "model"):
                if k in v:
                    pv[k] = str(v[k]).strip()
            p["voice"] = pv
        if "hashtags" in d:
            h = d["hashtags"]
            p["hashtags"] = [x.strip() for x in (h.split(",") if isinstance(h, str) else h) if x.strip()]
        _guarda_yaml(base / "production.yaml", p,
                     "# Cómo se ven y suenan los vídeos de la marca (lo editan /marca y el panel).\n"
                     "# pieza_base: lo que lleva cada pieza NUEVA · estilos_explica: sus paletas · voice: ElevenLabs\n")
        ed = d.get("edge") or {}
        if ed.get("voz"):
            import voces
            voces._escribe_env({"CE_VOZ_EDGE": ed["voz"], "CE_VOZ_EDGE_TONO": ed.get("tono") or "+0Hz",
                                "CE_VOZ_EDGE_RITMO": ed.get("ritmo") or "+0%"})
        if d.get("activar", True):
            ACTIVA.write_text(m + "\n", encoding="utf-8")
    return {"ok": True}


def nueva_marca(nombre: str) -> dict:
    nombre = (nombre or "").strip()
    if not nombre:
        raise ValueError("ponle un nombre")
    slug = _slug(nombre)
    if (BRANDS / slug).exists():
        raise ValueError(f"ya hay una marca «{slug}»")
    shutil.copytree(BRANDS / "_plantilla", BRANDS / slug)
    b = _yaml(BRANDS / slug / "config" / "brand.yaml")
    b.update({"name": nombre, "slug": slug})
    _guarda_yaml(BRANDS / slug / "config" / "brand.yaml", b, "# Quién es la marca (lo editan /marca y el panel).\n")
    p = _yaml(BRANDS / slug / "config" / "production.yaml")
    p["pieza_base"] = {"estilo": "noche", "video": {"velocidad": 1.06, "loop": True},
                       "presentador": {"mascota": "ejemplo", "pos": "izda", "escala": 0.66, "y": 1430},
                       "musica": {"carpeta": "brands/_shared/musica", "tono": "alegre"}}
    # sin voz propia aún: la de ejemplo (de serie de ElevenLabs) para que funcione desde el principio
    p["voice"] = {**(p.get("voice") or {}), **(_yaml(BRANDS / "ejemplo" / "config" / "production.yaml").get("voice") or {})}
    _guarda_yaml(BRANDS / slug / "config" / "production.yaml", p, "# Cómo se ven y suenan los vídeos de la marca.\n")
    ACTIVA.write_text(slug + "\n", encoding="utf-8")
    return {"ok": True, "marca": slug}


VIDEO_URL = re.compile(r"(?i)^https?://([a-z0-9-]+\.)*(instagram\.com|tiktok\.com|youtube\.com|youtu\.be|facebook\.com|fb\.watch)/")


def plantillas(marca: str | None = None) -> list[dict]:
    """Para elegir en «Ideas»: primero las plantillas propias de la marca (brands/<marca>/plantillas/<id>/plantilla.yaml,
    las crea /plantilla a partir de vídeos que funcionan; id `marca:<id>`) y luego los tipos listos del catálogo
    (engine/production/formats/catalogo.yaml)."""
    propias = []
    if marca:
        for f in sorted((BRANDS / marca / "plantillas").glob("*/plantilla.yaml")):
            d = _yaml(f)
            propias.append({"id": f"marca:{f.parent.name}", "nombre": f"★ {d.get('nombre') or f.parent.name}",
                            "desc": d.get("desc", ""), "duracion": d.get("duracion", ""), "propia": True})
    cat = _yaml(RAIZ / "engine" / "production" / "formats" / "catalogo.yaml").get("tipos") or []
    return propias + [{"id": t["id"], "nombre": t.get("nombre", t["id"]), "desc": t.get("descripcion", ""),
                       "duracion": t.get("duracion", "")} for t in cat if t.get("estado") == "listo"]


def tipo_url(url: str) -> str:
    return "video" if VIDEO_URL.match(url) else "noticia"


def orden(marca: str, idea: dict) -> str:
    """La orden para pegar en el chat (Claude Code o Antigravity) con lo que se apuntó en el panel."""
    nombres = {t["id"]: t["nombre"].lstrip("★ ") for t in plantillas(marca)}
    f = str(idea.get("formato") or "")
    if f.startswith("marca:"):
        plantilla = (f"Plantilla de mi marca: {nombres.get(f, f[6:])} "
                     f"(brands/{marca}/plantillas/{f[6:]}/plantilla.yaml y su pieza modelo).")
    elif f:
        plantilla = f"Plantilla: {nombres.get(f, f)} (tipo `{f}` del catálogo)."
    else:
        plantilla = "Plantilla: elígela tú (las de mi marca primero, si encaja alguna; si no, el catálogo) y dime por qué."
    giro = f" Giro o dato: {idea['angulo']}." if idea.get("angulo") else ""
    extra = f" Lo que quiero contar: {idea['titulo']}." if idea.get("titulo") and idea.get("titulo_propio") else ""
    if idea.get("referencia"):
        base = f"/video Replica este vídeo para la marca {marca}: {idea['referencia']}"
    elif idea.get("noticia"):
        base = f"/video Haz un vídeo comentando esta noticia para la marca {marca}: {idea['noticia']}"
    else:
        base = f"/video Haz el vídeo de mi idea «{idea.get('titulo', '')}» para la marca {marca}"
        extra = ""
    sep = " —" if idea.get("referencia") or idea.get("noticia") else "."   # sin un punto pegado al enlace
    return f"{base}{sep}{extra}{giro} {plantilla} (Idea {idea.get('id', '')} de brands/{marca}/ideas/ideas.yaml.)"


def nueva_idea(marca: str, titulo: str, angulo: str, url: str = "", formato: str = "") -> dict:
    m = _marca_valida(marca)
    titulo, angulo, url, formato = titulo.strip(), angulo.strip(), url.strip(), formato.strip()
    if url and not re.match(r"(?i)^https?://\S+$", url):
        raise ValueError("el enlace tiene que empezar por http:// o https://")
    if not titulo and not url:
        raise ValueError("escribe la idea o pega un enlace")
    if formato and formato not in {t["id"] for t in plantillas(m)}:
        raise ValueError(f"no hay plantilla «{formato}»")
    tipo = tipo_url(url) if url else "idea"
    p = BRANDS / m / "ideas" / "ideas.yaml"
    with _cerrojo:
        d = _yaml(p)
        lista = d.get("ideas") or []
        d["ideas"] = lista
        usados = {str(i.get("id")) for i in lista}
        n = len(lista) + 1
        while f"i{n:02d}" in usados:
            n += 1
        idea = {"id": f"i{n:02d}",
                "titulo": titulo or ("Réplica de " if tipo == "video" else "Noticia: ") + re.sub(r"(?i)^https?://(www\.)?", "", url)[:60],
                "estado": "aprobada", "tipo": tipo}
        if titulo and url:
            idea["titulo_propio"] = True
        if url:
            idea["referencia" if tipo == "video" else "noticia"] = url
        if formato:
            idea["formato"] = formato
        if angulo:
            idea["angulo"] = angulo
        idea["origen"] = "panel"
        lista.append(idea)
        _guarda_yaml(p, d, "# Ideas de la marca: propuesta | aprobada | descartada (las del panel entran aprobadas).\n"
                           "# tipo: idea | video (referencia: URL a replicar) | noticia (noticia: URL) · formato: la plantilla\n"
                           "# del catálogo (sin él, la elige la IA)\n")
    return {"ok": True, "orden": orden(m, idea), "tipo": tipo}


def estado_idea(marca: str, indice: int, nuevo: str) -> dict:
    if nuevo not in ("propuesta", "aprobada", "descartada"):
        raise ValueError("estado no válido")
    p = BRANDS / _marca_valida(marca) / "ideas" / "ideas.yaml"
    with _cerrojo:
        d = _yaml(p)
        d["ideas"][indice]["estado"] = nuevo
        _guarda_yaml(p, d, "# Ideas de la marca: propuesta | aprobada | descartada.\n")
    return {"ok": True}


def voces_edge() -> list[dict]:
    global _voces_edge
    if _voces_edge is None:
        import edge_tts
        todas = asyncio.run(edge_tts.list_voices())
        _voces_edge = sorted(({"id": v["ShortName"], "pais": v["Locale"], "genero": v["Gender"]}
                              for v in todas if v["Locale"].startswith("es-")), key=lambda v: (v["pais"], v["id"]))
    return _voces_edge


def muestra_edge(voz: str, tono: str, ritmo: str, texto: str) -> dict:
    import edge_tts
    if not re.fullmatch(r"[a-z]{2}-[A-Z]{2}-\w+", voz):
        raise ValueError("voz no válida")
    dest = CACHE / "voces" / f"{voz}_{re.sub(r'[^0-9a-z+-]', '', tono + ritmo)}_{int(time.time())}.mp3"
    dest.parent.mkdir(parents=True, exist_ok=True)
    asyncio.run(edge_tts.Communicate(texto[:300], voz, rate=ritmo, pitch=tono).save(str(dest)))
    return {"ok": True, "audio": dest.relative_to(RAIZ).as_posix()}


def voces_eleven() -> list[dict]:
    import requests
    clave = _env().get("ELEVENLABS_API_KEY") or os.environ.get("ELEVENLABS_API_KEY", "")
    if not clave:
        return []
    r = requests.get("https://api.elevenlabs.io/v1/voices", headers={"xi-api-key": clave}, timeout=30)
    r.raise_for_status()
    out = []
    for v in r.json().get("voices", []):
        et = v.get("labels") or {}
        out.append({"id": v["voice_id"], "nombre": v.get("name", "?"), "muestra": v.get("preview_url") or "",
                    "desc": ", ".join(str(et[k]) for k in ("gender", "age", "accent", "descriptive") if et.get(k))})
    return sorted(out, key=lambda v: v["nombre"])


def png_mascota(nombre: str) -> Path:
    if nombre not in {x["id"] for x in _mascotas()}:
        raise ValueError("mascota no válida")
    import muestra_marca
    js = RAIZ / "engine" / "production" / "mascotas" / f"{nombre}.js"
    dest = CACHE / f"mascota_{nombre}_{int(js.stat().st_mtime)}.png"
    with _cerrojo:
        if not dest.exists():
            muestra_marca.png_mascota(nombre, dest)
    return dest


def muestra(marca: str, tipo: str, ident: str, mascota: str, lado: str) -> str:
    import muestra_marca
    from engine.production.formats import explica
    if tipo == "paleta":
        est = (_paletas().get(ident) or {}).get("estilo")
        if not est:
            raise ValueError("paleta no válida")
    else:
        est = explica._estilo(ident, _marca_valida(marca))
    img = f"/mascota.png?nombre={urllib.parse.quote(mascota)}" if mascota else None
    nombre = (_yaml(BRANDS / marca / "config" / "brand.yaml").get("name") if marca else "") or "tu marca"
    return muestra_marca._pagina(est, "El *truco* que nadie te cuenta", f"en {nombre}", None, lado,
                                 mascota_img=img, fuentes="/archivo?ruta=brands/_shared/fonts")


# ---------- servidor ----------

class Servidor(ThreadingHTTPServer):
    # En Windows, SO_REUSEADDR deja que dos programas escuchen en el MISMO puerto (el panel se montaba encima de otro
    # servidor local en vez de pasar al siguiente libre): sin él, un puerto ocupado da error y se prueba el siguiente
    allow_reuse_address = sys.platform != "win32"
    daemon_threads = True


class Panel(BaseHTTPRequestHandler):
    def log_message(self, *a: Any) -> None:  # sin ruido en la consola
        pass

    def _envia(self, cuerpo: bytes, tipo: str, codigo: int = 200, extra: dict | None = None) -> None:
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(cuerpo)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(cuerpo)

    def _json(self, datos: Any, codigo: int = 200) -> None:
        self._envia(json.dumps(datos, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8", codigo)

    def _archivo(self, rel: str, descargar: bool) -> None:
        rel = rel.replace("\\", "/").lstrip("/")
        ruta = (RAIZ / rel).resolve()
        if not rel.startswith(SERVIBLE) or RAIZ.resolve() not in ruta.parents or not ruta.is_file():
            return self._envia(b"no", "text/plain", 404)
        tam = ruta.stat().st_size
        tipo = mimetypes.guess_type(ruta.name)[0] or "application/octet-stream"
        extra = {"Accept-Ranges": "bytes"}
        if descargar:
            extra["Content-Disposition"] = f"attachment; filename=\"{ruta.name}\""
        rango = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range", "") or "")
        with ruta.open("rb") as f:
            if rango and (rango.group(1) or rango.group(2)):
                ini = int(rango.group(1)) if rango.group(1) else max(tam - int(rango.group(2)), 0)
                fin = min(int(rango.group(2)), tam - 1) if rango.group(1) and rango.group(2) else tam - 1
                f.seek(ini)
                extra["Content-Range"] = f"bytes {ini}-{fin}/{tam}"
                return self._envia(f.read(fin - ini + 1), tipo, 206, extra)
            return self._envia(f.read(), tipo, 200, extra)

    def do_GET(self) -> None:  # noqa: N802
        u = urllib.parse.urlparse(self.path)
        q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
        try:
            if u.path == "/":
                return self._envia(HTML.read_bytes(), "text/html; charset=utf-8")
            if u.path == "/api/estado":
                return self._json(estado(q.get("marca")))
            if u.path == "/api/videos":
                return self._json(videos())
            if u.path == "/api/ideas":
                return self._json(ideas(q.get("marca", "")))
            if u.path == "/api/version":
                return self._json(_version)
            if u.path == "/api/voces_edge":
                return self._json(voces_edge())
            if u.path == "/api/voces_eleven":
                return self._json(voces_eleven())
            if u.path == "/muestra":
                return self._envia(muestra(q.get("marca", ""), q.get("tipo", "paleta"), q.get("id", ""),
                                           q.get("mascota", ""), q.get("lado", "izda")).encode("utf-8"),
                                   "text/html; charset=utf-8")
            if u.path == "/mascota.png":
                return self._envia(png_mascota(q.get("nombre", "")).read_bytes(), "image/png")
            if u.path == "/archivo":
                return self._archivo(q.get("ruta", ""), q.get("descargar") == "1")
            return self._envia(b"no", "text/plain", 404)
        except Exception as e:  # noqa: BLE001
            return self._json({"error": str(e)[:300]}, 400)

    def do_POST(self) -> None:  # noqa: N802
        if self.headers.get("Origin") not in (None, f"http://127.0.0.1:{self.server.server_port}",
                                              f"http://localhost:{self.server.server_port}"):
            return self._json({"error": "origen no permitido"}, 403)
        try:
            d = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
            ruta = urllib.parse.urlparse(self.path).path
            if ruta == "/api/guardar":
                return self._json(guardar(d))
            if ruta == "/api/activa":
                ACTIVA.write_text(_marca_valida(d.get("marca", "")) + "\n", encoding="utf-8")
                return self._json({"ok": True})
            if ruta == "/api/clave":
                return self._json(guardar_clave(d.get("clave", "")))
            if ruta == "/api/nueva_marca":
                return self._json(nueva_marca(d.get("nombre", "")))
            if ruta == "/api/idea":
                return self._json(nueva_idea(d.get("marca", ""), d.get("titulo", ""), d.get("angulo", ""),
                                             d.get("url", ""), d.get("formato", "")))
            if ruta == "/api/idea_estado":
                return self._json(estado_idea(d.get("marca", ""), int(d.get("indice", -1)), d.get("estado", "")))
            if ruta == "/api/muestra_edge":
                return self._json(muestra_edge(d.get("voz", ""), d.get("tono", "+0Hz"), d.get("ritmo", "+0%"),
                                               d.get("texto", "") or "Hola, así sonarán tus vídeos."))
            if ruta == "/api/abrir":
                rel = str(d.get("ruta", "")).replace("\\", "/")
                destino = (RAIZ / rel).resolve()
                if not rel.startswith(SERVIBLE) or RAIZ.resolve() not in destino.parents or not destino.exists():
                    raise ValueError("ruta no válida")
                _abrir(destino)
                return self._json({"ok": True})
            return self._json({"error": "no existe"}, 404)
        except Exception as e:  # noqa: BLE001
            return self._json({"error": str(e)[:300]}, 400)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--puerto", type=int, default=int(os.environ.get("CE_PANEL_PUERTO", 8790)))
    ap.add_argument("--sin-abrir", action="store_true", help="no abre el navegador")
    a = ap.parse_args()
    srv = None
    for puerto in range(a.puerto, a.puerto + 10):
        try:
            srv = Servidor(("127.0.0.1", puerto), Panel)
            break
        except OSError:
            continue
    if srv is None:
        print("NO: no hay ningún puerto libre entre", a.puerto, "y", a.puerto + 9)
        return 1
    url = f"http://127.0.0.1:{srv.server_port}/"
    print(f"Panel en {url}  (solo en este ordenador). Para cerrarlo, cierra esta ventana o pulsa Ctrl+C.", flush=True)
    threading.Thread(target=mira_version, daemon=True).start()
    if not a.sin_abrir:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
