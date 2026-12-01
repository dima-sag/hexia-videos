"""Actualiza el kit a la última versión SIN tocar lo tuyo, y sin IA.

    doble clic en actualizar.cmd (Windows) o actualizar.command (Mac)
    scripts\\python-gpu.cmd scripts\\actualizar.py              # actualizar
    scripts\\python-gpu.cmd scripts\\actualizar.py --comprobar  # solo mirar si hay versión nueva (no cambia nada)

Lo tuyo se queda como está:
- tus marcas, piezas, vídeos, ideas, plantillas y mascotas nuevas (archivos que el kit no trae): no se tocan;
- tu `.env` (la clave) y tu marca activa: no van en git, no se tocan;
- los archivos del kit que hayas cambiado (p. ej. la marca de prueba guardada desde el panel): antes de nada se copian
  en `.copias/<fecha>/`; se aparta el cambio, se baja lo nuevo y se te devuelve. Si el kit también cambió ese archivo,
  gana TU versión, y la nueva queda al lado en `.copias/<fecha>/` para que la mires.
Después reinstala los paquetes si han cambiado y lanza la comprobación del kit.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

RAIZ = Path(__file__).resolve().parents[1]
COPIAS = RAIZ / ".copias"


def git(*args: str, check: bool = False) -> subprocess.CompletedProcess:
    r = subprocess.run(["git", "-C", str(RAIZ), *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if check and r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {(r.stderr or r.stdout).strip()[:400]}")
    return r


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
        if " -> " in ruta:
            ruta = ruta.split(" -> ")[-1]
        out.append(ruta)
    return out


def _stash_ref(sha: str) -> str | None:
    for i, s in enumerate(git("stash", "list", "--format=%H").stdout.splitlines()):
        if s.strip() == sha:
            return f"stash@{{{i}}}"
    return None


def actualizar() -> int:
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

    sello = dt.datetime.now().strftime("%Y-%m-%d_%H%M%S")
    copia = COPIAS / sello
    mods = _modificados()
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

    if sha:
        r = git("stash", "apply", sha)
        conflictos = git("diff", "--name-only", "--diff-filter=U").stdout.split()
        if r.returncode != 0 or conflictos:
            for c in conflictos:
                nueva = copia / (c + ".version-nueva")
                nueva.parent.mkdir(parents=True, exist_ok=True)
                git_show = git("show", f"origin/{rama}:{c}")
                nueva.write_text(git_show.stdout, encoding="utf-8")
                if (copia / c).exists():
                    shutil.copy2(copia / c, RAIZ / c)        # gana la tuya
                git("reset", "-q", "--", c)
            print(f"En {len(conflictos)} archivo(s) que también cambió el kit he dejado TU versión; la nueva está al lado, "
                  f"en .copias/{sello}/ (acaba en .version-nueva): " + ", ".join(conflictos))
            print("Tus cambios siguen además guardados en git (git stash list), por si hiciera falta.")
            git("reset", "-q")          # nada «preparado» a medias: lo tuyo queda como cambios normales
        else:
            if ref := _stash_ref(sha):
                git("stash", "drop", ref)
            print("OK: tus cambios en archivos del kit, devueltos.")

    if _huella(RAIZ / "requirements.txt") != req_antes:
        print("Han cambiado los paquetes: instalando (unos minutos)…")
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-r", str(RAIZ / "requirements.txt")], check=False)
        subprocess.run([sys.executable, "-m", "playwright", "install", "chromium"], check=False)
    print("\nComprobando el kit:")
    subprocess.run([sys.executable, str(RAIZ / "scripts" / "comprobar_kit.py")], check=False)
    print("\nListo. Si tenías el panel abierto, ciérralo y vuelve a abrirlo (panel.cmd) para ver lo nuevo.")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--comprobar", action="store_true", help="solo dice si hay versión nueva")
    a = ap.parse_args()
    if a.comprobar:
        try:
            n, titulos = novedades()
        except RuntimeError as e:
            print(f"NO: no he podido mirar en GitHub ({e})")
            return 1
        print(f"Hay {n} cambio(s) nuevo(s): " + "; ".join(titulos[:10]) if n else "Ya tienes la última versión.")
        return 10 if n else 0
    return actualizar()


if __name__ == "__main__":
    raise SystemExit(main())
