"""Actualiza el kit a la última versión sin perder lo tuyo, y sin IA. Solo se actualiza cuando tú lo pides.

    doble clic en actualizar.cmd (Windows) o actualizar.command (Mac)
    scripts\\python-gpu.cmd scripts\\actualizar.py              # actualizar (pregunta si has cambiado código del kit)
    scripts\\python-gpu.cmd scripts\\actualizar.py --si         # sin preguntar (lo usa la IA tras tu OK)
    scripts\\python-gpu.cmd scripts\\actualizar.py --comprobar  # solo mirar si hay versión nueva (no cambia nada)
    scripts\\python-gpu.cmd scripts\\actualizar.py --deshacer   # volver a como estaba antes de la última actualización

Qué pasa con lo tuyo:
- tus marcas, piezas, vídeos, ideas, plantillas, mascotas y archivos nuevos (los que el kit no trae): no se tocan;
- tu `.env` (la clave) y tu marca activa: no se tocan;
- los archivos del kit que hayas cambiado: antes de nada se copian en `.copias/<fecha>/`. Se aparta el cambio, se baja
  lo nuevo y se te devuelve. Si el kit cambió esas mismas líneas:
    · en tus DATOS (marcas, configuración, textos: .yaml, .md, .txt…) gana TU versión; la nueva queda en la copia;
    · en el CÓDIGO (.py, .js, .html…, y todo engine/ y scripts/) gana la versión NUEVA, que es la que encaja con el
      resto del kit; la tuya queda en la copia y `REAPLICAR.md` dice cómo pedirle a la IA que vuelva a ponerla.
Después reinstala los paquetes si han cambiado y lanza la comprobación del kit. Para no ver el aviso de versión nueva
en el panel: `CE_KIT_SIN_AVISOS=1` en `.env`.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

RAIZ = Path(__file__).resolve().parents[1]
COPIAS = RAIZ / ".copias"
CODIGO = {".py", ".js", ".html", ".css", ".cmd", ".command", ".ps1", ".sh"}


def git(*args: str, check: bool = False) -> subprocess.CompletedProcess:
    r = subprocess.run(["git", "-C", str(RAIZ), *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if check and r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {(r.stderr or r.stdout).strip()[:400]}")
    return r


def es_codigo(ruta: str) -> bool:
    return Path(ruta).suffix.lower() in CODIGO or ruta.startswith(("engine/", "scripts/")) or ruta == "scripts/python-gpu"


def _huella(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else ""


def _rama() -> str:
    return git("rev-parse", "--abbrev-ref", "HEAD", check=True).stdout.strip() or "main"


def novedades(traer: bool = True) -> tuple[int, list[str]]:
    """(cuántos cambios nuevos hay en GitHub, sus títulos). Con traer=False, sin conexión (lo último que se bajó)."""
    rama = _rama()
    if traer:
        git("fetch", "--quiet", "origin", rama, check=True)
    n = int(git("rev-list", "--count", f"HEAD..origin/{rama}", check=True).stdout.strip() or 0)
    titulos = git("log", "--format=%s", f"HEAD..origin/{rama}").stdout.splitlines() if n else []
    return n, titulos


def _modificados() -> list[str]:
    """Archivos del kit que el usuario ha cambiado (no los suyos nuevos, que git no sigue)."""
    out = []
    for linea in git("status", "--porcelain", "--untracked-files=no").stdout.splitlines():
        ruta = linea[3:].strip().strip('"')
        out.append(ruta.split(" -> ")[-1])
    return out


def _stash_ref(sha: str) -> str | None:
    for i, s in enumerate(git("stash", "list", "--format=%H").stdout.splitlines()):
        if s.strip() == sha:
            return f"stash@{{{i}}}"
    return None


def _pregunta(texto: str) -> bool:
    if not sys.stdin or not sys.stdin.isatty():
        return False
    try:
        return input(texto).strip().lower() in ("s", "si", "sí", "y", "yes")
    except EOFError:
        return False


def actualizar(si: bool) -> int:
    if not (RAIZ / ".git").exists():
        print("NO: esta carpeta no es una copia de git del kit (¿la descargaste en .zip?). Vuelve a instalarlo con la frase "
              "del README; tus marcas puedes copiarlas luego a mano.")
        return 1
    rama = _rama()
    print("Buscando la versión nueva…")
    try:
        n, titulos = novedades()
    except RuntimeError as e:
        print(f"NO: no he podido mirar en GitHub ({e}). ¿Hay internet?")
        return 1
    if not n:
        print("OK: ya tienes la última versión del kit.")
        return 0
    print(f"Hay {n} cambio(s) nuevo(s):")
    for t in titulos[:15]:
        print(f"  · {t}")

    mods = _modificados()
    codigo = [m for m in mods if es_codigo(m)]
    if codigo and not si:
        print(f"\nHas cambiado {len(codigo)} archivo(s) de código del kit: " + ", ".join(codigo[:8])
              + (" …" if len(codigo) > 8 else ""))
        print("Si actualizas y la versión nueva cambió esas mismas líneas, se queda la nueva y la tuya se guarda en .copias/"
              " para que tu IA la vuelva a aplicar (MIS_CAMBIOS.md le ayuda). Si prefieres seguir con tu versión, di que no.")
        if not _pregunta("¿Actualizar? (s/n): "):
            print("No he cambiado nada. (Para actualizar sin preguntar: actualizar.py --si)")
            return 2

    sello = dt.datetime.now().strftime("%Y-%m-%d_%H%M%S")
    copia = COPIAS / sello
    copia.mkdir(parents=True, exist_ok=True)
    antes = git("rev-parse", "HEAD", check=True).stdout.strip()
    sha = None
    if mods:
        print(f"Guardando una copia de {len(mods)} archivo(s) del kit que has cambiado en .copias/{sello}/ …")
        for r in mods:
            o = RAIZ / r
            if o.is_file():
                (copia / r).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(o, copia / r)
        git("stash", "push", "-m", f"hexia-videos: antes de actualizar {sello}", check=True)
        sha = git("rev-parse", "stash@{0}", check=True).stdout.strip()
    (copia / "estado.json").write_text(json.dumps({"antes": antes, "cambiados": mods, "stash": sha}, indent=1),
                                       encoding="utf-8")

    req_antes = _huella(RAIZ / "requirements.txt")
    r = git("merge", "--ff-only", f"origin/{rama}")
    if r.returncode != 0 and "would be overwritten" in (r.stderr + r.stdout):
        # archivos tuyos con el mismo nombre que uno nuevo del kit: se apartan a la copia y se vuelve a intentar
        apartar = [ln.strip() for ln in (r.stderr + r.stdout).splitlines() if ln.startswith(("\t", "        "))]
        for a in apartar:
            o = RAIZ / a
            if o.exists():
                (copia / "_apartados" / a).parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(o), copia / "_apartados" / a)
        print(f"Aparté {len(apartar)} archivo(s) tuyo(s) que chocaban con archivos nuevos del kit: .copias/{sello}/_apartados/")
        r = git("merge", "--ff-only", f"origin/{rama}")
    if r.returncode != 0:
        r = git("merge", "--no-edit", f"origin/{rama}")      # si alguien hizo commits en su copia
        if r.returncode != 0:
            git("merge", "--abort")
            if sha and (ref := _stash_ref(sha)):
                git("stash", "pop", ref)
            print("NO: no se ha podido actualizar sin tocar lo tuyo, y lo he dejado todo como estaba. Dile a la IA "
                  "«actualiza el kit» y que lea este error:\n" + (r.stderr or r.stdout)[:600])
            return 1
    print("OK: kit actualizado.")

    reaplicar = []
    if sha:
        r = git("stash", "apply", sha)
        conflictos = git("diff", "--name-only", "--diff-filter=U").stdout.split()
        if r.returncode != 0 or conflictos:
            suyos = []
            for c in conflictos:
                if es_codigo(c):                      # código: la nueva; la suya, para reaplicar
                    git("checkout", f"origin/{rama}", "--", c)
                    reaplicar.append(c)
                else:                                 # datos: la suya; la nueva, al lado
                    nueva = copia / (c + ".version-nueva")
                    nueva.parent.mkdir(parents=True, exist_ok=True)
                    nueva.write_text(git("show", f"origin/{rama}:{c}").stdout, encoding="utf-8")
                    if (copia / c).exists():
                        shutil.copy2(copia / c, RAIZ / c)
                    suyos.append(c)
                git("reset", "-q", "--", c)
            git("reset", "-q")                        # nada «preparado» a medias
            if suyos:
                print(f"En {len(suyos)} archivo(s) de datos que también cambió el kit he dejado TU versión; la nueva está "
                      f"en .copias/{sello}/ (acaba en .version-nueva): " + ", ".join(suyos))
            print("Tus cambios siguen además guardados en git (git stash list), por si hiciera falta.")
        else:
            if ref := _stash_ref(sha):
                git("stash", "drop", ref)
            print("OK: tus cambios en archivos del kit, devueltos.")
    if reaplicar:
        (copia / "REAPLICAR.md").write_text(
            "# Cambios tuyos para volver a aplicar\n\n"
            f"La actualización del {sello} cambió estas mismas líneas de código, así que se ha quedado la versión nueva.\n"
            "Tu versión de cada archivo está en esta carpeta, con la misma ruta:\n\n"
            + "".join(f"- `{c}`\n" for c in reaplicar)
            + "\nPídele a la IA: «vuelve a aplicar mis cambios de "
            f".copias/{sello} sobre la versión nueva del kit (mira MIS_CAMBIOS.md y REAPLICAR.md)».\n", encoding="utf-8")
        print(f"\nEn {len(reaplicar)} archivo(s) de código que también cambió el kit se ha quedado la versión NUEVA: "
              + ", ".join(reaplicar))
        print(f"Tu versión está en .copias/{sello}/. Para recuperar tu función, dile a la IA: «vuelve a aplicar mis "
              f"cambios de .copias/{sello} sobre la versión nueva (mira MIS_CAMBIOS.md)».")

    if _huella(RAIZ / "requirements.txt") != req_antes:
        print("Han cambiado los paquetes: instalando (unos minutos)…")
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-r", str(RAIZ / "requirements.txt")], check=False)
        subprocess.run([sys.executable, "-m", "playwright", "install", "chromium"], check=False)
    print("\nComprobando el kit:")
    ok = subprocess.run([sys.executable, str(RAIZ / "scripts" / "comprobar_kit.py")], check=False).returncode == 0
    if not ok:
        print(f"\nAlgo no va después de actualizar. Dile a la IA: «el kit falla después de actualizar; revisa "
              f".copias/{sello}» o, para volver a como estabas: actualizar.py --deshacer")
    print("\nListo. Si tenías el panel abierto, ciérralo y vuelve a abrirlo (panel.cmd) para ver lo nuevo.")
    return 0


def deshacer() -> int:
    """Vuelve a la versión de antes de la última actualización, con tus archivos como estaban entonces."""
    copias = sorted(p for p in COPIAS.glob("*/estado.json")) if COPIAS.exists() else []
    if not copias:
        print("NO: no hay ninguna actualización que deshacer (.copias/ está vacía).")
        return 1
    ultima = copias[-1].parent
    estado = json.loads(copias[-1].read_text(encoding="utf-8"))
    print(f"Volviendo a como estaba antes de la actualización del {ultima.name}…")
    # lo cambiado desde entonces, por si acaso, a otra copia
    resguardo = COPIAS / (ultima.name + "_deshecho")
    for r in _modificados():
        if (RAIZ / r).is_file():
            (resguardo / r).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(RAIZ / r, resguardo / r)
    git("checkout", "--", ".")
    r = git("reset", "-q", "--keep", estado["antes"])
    if r.returncode != 0:
        print("NO: no he podido volver atrás: " + (r.stderr or r.stdout)[:400])
        return 1
    for c in estado.get("cambiados") or []:
        if (ultima / c).is_file():
            (RAIZ / c).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ultima / c, RAIZ / c)
    ultima.rename(COPIAS / (ultima.name + "_deshecha"))
    print("OK: estás en la versión de antes, con tus cambios. (Lo que tenías justo ahora quedó en "
          f".copias/{resguardo.name}/.) Para volver a actualizar más adelante: actualizar.cmd")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--comprobar", action="store_true", help="solo dice si hay versión nueva")
    ap.add_argument("--si", action="store_true", help="no preguntar aunque hayas cambiado código del kit")
    ap.add_argument("--deshacer", action="store_true", help="volver a como estaba antes de la última actualización")
    a = ap.parse_args()
    if a.deshacer:
        return deshacer()
    if a.comprobar:
        try:
            n, titulos = novedades()
        except RuntimeError as e:
            print(f"NO: no he podido mirar en GitHub ({e})")
            return 1
        print(f"Hay {n} cambio(s) nuevo(s): " + "; ".join(titulos[:10]) if n else "Ya tienes la última versión.")
        return 10 if n else 0
    return actualizar(a.si)


if __name__ == "__main__":
    raise SystemExit(main())
