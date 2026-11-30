"""Toda la revisión de un vídeo renderizado en UNA orden (el autor, 26-oct-2026: «reducir pasos y tokens con la misma calidad»).
Antes, el agente que producía hacía cada hoja y cada medida con una orden suelta (10-15 pasos que arrastraban ~135k tokens
de contexto cada uno). Esto lo hace todo de una vez y devuelve un resumen corto con los avisos; el agente solo mira las
imágenes que hacen falta.

    scripts\\python-gpu.cmd scripts\\revisar_pieza.py <marca> <id> [--sin-medir] [--fotos 32]

Deja en brands/<marca>/piezas/<id>/salida/revision/:
    primeros.png        los 2 primeros segundos (0,0-2,0 s cada 0,2 s): el gancho
    hoja_contacto.png   N fotogramas repartidos (32 por defecto), con su segundo
    zona_segura.png     12 fotogramas con lo que tapa la app pintado en rojo
    primero_ultimo.png  el primer y el último fotograma juntos (bucle) y su diferencia
y mide el FINAL con analizar_referencia.py (Whisper: voz desde, palabras/s, pausas) salvo con --sin-medir, más el
volumen (EBU R128). Los avisos salen de las reglas de docs/REPLICAR_REFERENCIA.md y docs/ANALISIS_REFERENCIAS.md.
Desde el 27-oct-2026 también mide los rótulos en los SVG (engine/production/revisar_textos.py): texto que se sale de su
caja o del borde, en la banda de subtítulos o con letra pequeña.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from io import BytesIO
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from engine.production.assembler import ffmpeg_bin, probe_duration  # noqa: E402

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageStat  # noqa: E402

ZONAS = [(0, 1450, 1080, 1920), (950, 850, 1080, 1700), (0, 0, 1080, 200)]   # igual que hoja_zona_segura.py


def fotograma(video: Path, t: float) -> Image.Image:
    """El fotograma en t; si el vídeo acaba antes que el audio (la duración del contenedor es la del audio), el de un
    poco antes."""
    for k in range(8):
        r = subprocess.run([ffmpeg_bin(), "-v", "error", "-ss", f"{max(0.0, t - 0.15 * k):.3f}", "-i", str(video),
                            "-frames:v", "1", "-f", "image2pipe", "-c:v", "png", "-"], capture_output=True,
                           stdin=subprocess.DEVNULL)
        if r.stdout:
            return Image.open(BytesIO(r.stdout)).convert("RGB")
    raise RuntimeError(f"no saco fotograma de {video.name} en {t:.2f} s")


def fotogramas(video: Path, tiempos: list[float]) -> dict[float, Image.Image]:
    """Los de `tiempos` en una sola pasada de FFmpeg (engine/production/previa.fotogramas, 6-nov-2026: uno por orden eran
    ~55 FFmpeg y ~20 s); si algo no cuadra, uno a uno como antes."""
    from engine.production.previa import fotogramas as en_una_pasada
    return en_una_pasada(video, tiempos) or {t: fotograma(video, t) for t in tiempos}


def _fuente(tam: int):
    try:
        return ImageFont.truetype("arial.ttf", tam)
    except OSError:
        return ImageFont.load_default()


def hoja(fotos: list[tuple[float, Image.Image]], cols: int, ancho: int, zonas: bool = False) -> Image.Image:
    alto = ancho * 16 // 9
    filas = (len(fotos) + cols - 1) // cols
    out = Image.new("RGB", (cols * ancho, filas * alto), "white")
    f = _fuente(max(12, ancho // 11))
    for n, (t, im) in enumerate(fotos):
        if zonas:
            capa = Image.new("RGBA", im.size)
            d = ImageDraw.Draw(capa)
            for z in ZONAS:
                d.rectangle(z, fill=(255, 0, 0, 70), outline=(255, 0, 0, 200), width=4)
            im = Image.alpha_composite(im.convert("RGBA"), capa).convert("RGB")
        im = im.resize((ancho, alto))
        ImageDraw.Draw(im).text((6, 4), f"{t:.1f}", fill=(255, 40, 40), font=f, stroke_width=2, stroke_fill="white")
        out.paste(im, ((n % cols) * ancho, (n // cols) * alto))
    return out


def volumen(video: Path) -> tuple[float | None, float | None]:
    r = subprocess.run([ffmpeg_bin(), "-hide_banner", "-nostats", "-i", str(video), "-af", "ebur128=peak=true", "-f", "null",
                        "-"], capture_output=True, text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL)
    i = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    p = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r.stderr)
    return (float(i[-1]) if i else None, float(p[-1]) if p else None)


def medir(video: Path, nombre: str) -> dict:
    """analizar_referencia.py sobre el FINAL y lo que importa de su analisis.md."""
    subprocess.run([sys.executable, str(REPO / "scripts" / "analizar_referencia.py"), str(video), "--nombre", nombre],
                   capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=REPO, stdin=subprocess.DEVNULL,
                   timeout=1200)
    md = REPO / "brands" / "_shared" / "referencias" / nombre / "analisis.md"
    txt = md.read_text(encoding="utf-8") if md.exists() else ""
    out: dict = {"analisis": md}
    if m := re.search(r"([\d.]+) palabras/s del vídeo \(([\d.]+) mientras habla\); primera palabra en ([\d.]+) s", txt):
        out |= {"pal_s": float(m.group(1)), "pal_s_habla": float(m.group(2)), "voz_desde": float(m.group(3))}
    if m := re.search(r"Pausas de ≥[\d.]+ s: (\d+), suman ([\d.]+) s \((\d+) % del vídeo\)", txt):
        out |= {"pausas": int(m.group(1)), "pausas_s": float(m.group(2)), "pausas_pct": int(m.group(3))}
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("marca")
    ap.add_argument("id")
    ap.add_argument("--sin-medir", action="store_true", help="sin Whisper (solo hojas y volumen)")
    ap.add_argument("--fotos", type=int, default=32)
    a = ap.parse_args()
    salida = REPO / "brands" / a.marca / "piezas" / a.id / "salida"
    video = salida / f"{a.id}_FINAL.mp4"
    if not video.exists():
        raise SystemExit(f"no está el FINAL: {video}")
    rev = salida / "revision"
    rev.mkdir(exist_ok=True)
    dur = probe_duration(video)
    fin = max(0.0, dur - 0.05)

    ts = [round(fin * k / max(1, a.fotos - 1), 2) for k in range(a.fotos)]
    gancho = [t / 10 for t in range(0, 21, 2)]
    fotos = fotogramas(video, sorted({*ts, *gancho}))
    # gancho: 0,0-2,0 s cada 0,2 s
    hoja([(t, fotos[t]) for t in gancho], 6, 300).save(rev / "primeros.png")
    # hoja de contacto: N repartidos
    hoja([(t, fotos[t]) for t in ts], 8, 200).save(rev / "hoja_contacto.png")
    # zona segura: 12 de los mismos
    zs = ts[:: max(1, len(ts) // 12)][:12]
    hoja([(t, fotos[t]) for t in zs], 6, 270, zonas=True).save(rev / "zona_segura.png")
    # bucle: primero y último
    p0, p1 = fotos[ts[0]], fotos[ts[-1]]
    dif = ImageStat.Stat(ImageChops.difference(p0.convert("L").resize((108, 192)),
                                               p1.convert("L").resize((108, 192)))).mean[0] / 255 * 100
    hoja([(0.0, p0), (fin, p1)], 2, 400).save(rev / "primero_ultimo.png")

    lufs, pico = volumen(video)
    # las piezas semanales llevan el mismo id en varias marcas (wNN_planes-finde-… en madrid, barcelona y malaga): con el
    # id solo, cada revisión pisaba el análisis de la otra ciudad (14-nov-2026)
    repetido = any((d / "piezas" / a.id).is_dir() for d in (REPO / "brands").iterdir() if d.is_dir() and d.name != a.marca)
    m = {} if a.sin_medir else medir(video, f"{a.marca}-{a.id}_nuestro" if repetido else f"{a.id}_nuestro")

    avisos = []
    try:   # una ficha que no se lee rompe la sincronización del panel (26-oct, k08: «notas: … : …» sin comillas)
        import yaml
        yaml.safe_load((salida.parent / "pieza.yaml").read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        avisos.append(f"pieza.yaml no se puede leer (pon entre comillas los textos con «: »): {str(e).splitlines()[0][:120]}")
    try:
        import yaml
        fmt = (yaml.safe_load((salida.parent / "pieza.yaml").read_text(encoding="utf-8")) or {}).get("formato")
    except Exception:  # noqa: BLE001
        fmt = None
    lo, hi = (15, 25) if fmt == "local" else (25, 40)   # local: un solo sitio, 15-25 s (formats/LOCAL_SKILL.md)
    if not lo <= dur <= hi:
        avisos.append(f"dura {dur:.1f} s (objetivo {lo}-{hi} s)")
    if fmt == "local":   # primer gesto (portada) distinto de las 3 piezas anteriores y avisos del guion
        import json
        reg = salida / "_local.json"
        if reg.exists():   # los del primer gesto y la variación se recalculan abajo (sin duplicar)
            avisos += [x for x in json.loads(reg.read_text(encoding="utf-8")).get("avisos", [])
                       if not x.startswith(("dura ", "el primer gesto", "tema «", "mascota a la "))]
        try:   # tema de color y lado de la mascota distintos de la local anterior de la marca
            from engine.production.formats import local as _local
            avisos += _local.avisos_variacion(a.marca, a.id)
        except Exception as e:  # noqa: BLE001
            avisos.append(f"variación: no se pudo comprobar ({str(e)[:100]})")
    try:   # portada = primer fotograma: gesto de la mascota temático o al título, sin repetir (todos los formatos, 10-nov-2026)
        from engine.production.mascotas import portada
        avisos += portada.avisos(a.marca, a.id, susto_siempre=fmt == "local")
    except Exception as e:  # noqa: BLE001
        avisos.append(f"portada: no se pudo comprobar ({str(e)[:100]})")
    try:   # la llamada: cada vídeo declara UNA de la lista, y en una marca de finanzas y una marca de derecho nada comercial (10-nov-2026; docs/CTA.md)
        import yaml
        from scripts import cta as _cta
        avisos += [f"llamada, {x}" for x in _cta.avisos_pieza(
            a.marca, yaml.safe_load((salida.parent / "pieza.yaml").read_text(encoding="utf-8")) or {})]
    except Exception as e:  # noqa: BLE001
        avisos.append(f"llamada: no se pudo comprobar ({str(e)[:100]})")
    try:   # con enlace de afiliado, siempre «Comenta X y te mando el enlace» (el autor, 22-nov-2026; docs/CTA.md). Este frena
        import yaml
        from scripts import cta as _cta
        avisos += [f"afiliado, {x}" for x in _cta.avisos_afiliado(
            a.marca, yaml.safe_load((salida.parent / "pieza.yaml").read_text(encoding="utf-8")) or {})]
    except Exception as e:  # noqa: BLE001
        avisos.append(f"afiliado: no se pudo comprobar ({str(e)[:100]})")
    try:   # qué es y de qué va: cada vídeo declara tipo de contenido y tema (20-nov-2026; docs/CONTENIDO.md)
        import yaml
        from scripts import contenido as _contenido
        avisos += [f"contenido, {x}" for x in _contenido.avisos_pieza(
            a.marca, yaml.safe_load((salida.parent / "pieza.yaml").read_text(encoding="utf-8")) or {})]
    except ImportError:   # copias del motor sin scripts/contenido.py (los kits): no aplica
        pass
    except Exception as e:  # noqa: BLE001
        avisos.append(f"contenido: no se pudo comprobar ({str(e)[:100]})")
    try:   # ley electoral: encuestas los 5 días antes y pedir el voto el día de reflexión (21-nov-2026; docs/LINEA_EDITORIAL.md)
        import yaml
        from scripts import linea_editorial as _linea
        avisos += [f"ley electoral, {x}" for x in _linea.avisos_pieza(
            a.marca, yaml.safe_load((salida.parent / "pieza.yaml").read_text(encoding="utf-8")) or {})]
    except ImportError:   # copias del motor sin scripts/linea_editorial.py (los kits): no aplica
        pass
    except Exception as e:  # noqa: BLE001
        avisos.append(f"ley electoral: no se pudo comprobar ({str(e)[:100]})")
    if m.get("voz_desde", 0) > 0.3:
        avisos.append(f"la voz empieza en {m['voz_desde']:.2f} s (tiene que ser desde el 0)")
    if m.get("pausas_pct", 0) > 5:
        avisos.append(f"pausas {m['pausas_pct']} % (máximo 5 %)")
    if m.get("pal_s_habla") and m["pal_s_habla"] < 3.5:
        avisos.append(f"ritmo {m['pal_s_habla']:.2f} palabras/s hablando (objetivo ≥3,5)")
    if lufs is not None and not -15.0 <= lufs <= -13.0:
        avisos.append(f"volumen {lufs:.1f} LUFS (objetivo -14 ±1)")
    if pico is not None and pico > -1.0:
        avisos.append(f"pico {pico:.1f} dBFS (que no pase de -1)")
    if dif > 4:
        avisos.append(f"el último fotograma no se parece al primero ({dif:.1f} % de diferencia): ¿bucle?")
    try:   # rótulos medidos en los SVG (27-oct-2026: «texto descuadrado y mal ajustado»; ESCENAS_SKILL.md)
        from engine.production.revisar_textos import revisar as revisar_textos
        avisos += [f"rótulos, {x}" for x in revisar_textos(salida.parent / "pieza.yaml")]
    except Exception as e:  # noqa: BLE001  (la comprobación de rótulos no tumba la revisión)
        avisos.append(f"rótulos: no se pudieron comprobar ({str(e)[:100]})")
    try:   # marcas de ciudad: fotos y vídeo real, no solo dibujo (el autor, 6-nov-2026; engine/production/imagen_real.py)
        from engine.production import imagen_real
        avisos += imagen_real.avisos(salida.parent / "pieza.yaml", a.marca)
    except Exception as e:  # noqa: BLE001
        avisos.append(f"imagen real: no se pudo comprobar ({str(e)[:100]})")
    try:   # marcas de ciudad: toda pieza con `enlaces:` y un sitio solo con noticia (`sitio.noticia`); plan de ciudades,
        # el autor 15-nov-2026 (docs/ARRANQUE_CIUDADES.md, formats/LOCAL_SKILL.md). Avisan, no paran nada
        from engine.production import imagen_real
        avisos += imagen_real.avisos_plan_ciudad(salida.parent / "pieza.yaml", a.marca)
    except Exception as e:  # noqa: BLE001
        avisos.append(f"ciudad: no se pudieron comprobar enlaces y sitio ({str(e)[:100]})")

    try:   # clip comentado (16-nov-2026, formats/COMENTADO_SKILL.md): proporción, fragmentos largos, fuente y crédito
        import yaml
        from engine.production import clip_comentado
        avisos += clip_comentado.avisos(yaml.safe_load((salida.parent / "pieza.yaml").read_text(encoding="utf-8")) or {},
                                        salida.parent, dur)
    except Exception as e:  # noqa: BLE001
        avisos.append(f"clip comentado: no se pudo comprobar ({str(e)[:100]})")

    print(f"{a.marca}/{a.id} · {dur:.1f} s"
          + (f" · voz desde {m['voz_desde']:.2f} s · {m['pal_s_habla']:.2f} pal/s hablando" if "voz_desde" in m else "")
          + (f" · pausas {m['pausas_pct']} % ({m['pausas']})" if "pausas_pct" in m else "")
          + (f" · {lufs:.1f} LUFS" if lufs is not None else "") + f" · bucle: diferencia {dif:.1f} %")
    print("AVISOS: " + ("; ".join(avisos) if avisos else "ninguno"))
    # el resultado, guardado: lo lee scripts/semanales.py para decidir si una pieza de un automático semanal se puede
    # publicar sin que la vea el autor (14-nov-2026); `video_mtime` dice a qué render corresponde
    import datetime as _dt
    import json as _json
    (rev / "revision.json").write_text(_json.dumps(
        {"fecha": _dt.datetime.now().astimezone().isoformat(timespec="seconds"), "video_mtime": video.stat().st_mtime,
         "duracion": round(dur, 2), "medido": not a.sin_medir, "avisos": avisos}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Mira: {rev.relative_to(REPO)}\\primeros.png (gancho), hoja_contacto.png, zona_segura.png, primero_ultimo.png"
          + (f"; medida completa en {Path(m['analisis']).relative_to(REPO)}" if m.get("analisis") else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
