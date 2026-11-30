"""Turno entre procesos para lo que no puede ir en paralelo: un render a la vez (pieza.py render) y Whisper en la GPU
(analizar_referencia.py). Desde el 24-oct-2026 la tarea replicar-referencias produce varias réplicas a la vez y cada una
lanza su render: el cerrojo los pone en fila en vez de confiar en que el agente mire los procesos.

    with cerrojo("render", "una marca de finanzas/f09"):   # espera a que acabe el que lo tenga; si ese proceso muere, el sistema lo suelta
        …

Es un bloqueo del sistema sobre brands/_shared/cache/cerrojos/<nombre>.lock (msvcrt en Windows, fcntl en el resto):
no se queda colgado si el proceso que lo tenía se cae. El archivo apunta quién lo tiene, para el mensaje de espera.
"""
from __future__ import annotations

import datetime as dt
import os
import sys
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

CARPETA = Path(__file__).resolve().parents[2] / "brands" / "_shared" / "cache" / "cerrojos"


def _intentar(fd: int) -> bool:
    try:
        if sys.platform == "win32":
            import msvcrt
            os.lseek(fd, 0, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except OSError:
        return False


def _soltar(fd: int) -> None:
    try:
        if sys.platform == "win32":
            import msvcrt
            os.lseek(fd, 0, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(fd, fcntl.LOCK_UN)
    except OSError:
        pass


def ocupado(nombre: str) -> str | None:
    """Quién tiene ahora el turno «nombre» (lo que apuntó al cogerlo) o None si está libre. No lo coge: lo prueba y lo
    suelta. Lo usa tarea_replicar para no arrancar mientras un vídeo largo tiene el render (29-oct-2026)."""
    ruta = CARPETA / f"{nombre}.lock"
    if not ruta.exists():
        return None
    fd = os.open(ruta, os.O_RDWR)
    try:
        if _intentar(fd):
            _soltar(fd)
            return None
        try:   # el byte 0 está bloqueado; quién lo tiene va detrás
            with open(ruta, "rb") as f:
                f.seek(1)
                return f.read().decode("utf-8", "replace").strip() or "otro proceso"
        except OSError:
            return "otro proceso"
    finally:
        os.close(fd)


# turnos que tiene ESTE proceso ahora mismo (nombre → (fd, quien)), para poder cederlos un rato con `ceder`
_TENIDOS: dict[str, tuple[int, str]] = {}


def _esperar(fd: int, nombre: str, ruta: Path, quien: str, espera_max: float, cada: float) -> None:
    t0, avisado = time.monotonic(), False
    while not _intentar(fd):
        if time.monotonic() - t0 > espera_max:
            raise TimeoutError(f"el turno de «{nombre}» lleva ocupado más de {espera_max / 3600:.0f} h")
        if not avisado:
            try:   # el byte 0 está bloqueado (en Windows ni se puede leer); quién lo tiene va detrás
                with open(ruta, "rb") as f:
                    f.seek(1)
                    otro = f.read().decode("utf-8", "replace").strip()
            except OSError:
                otro = ""
            print(f"[cerrojo] «{nombre}» ocupado ({otro or 'otro proceso'}); espero mi turno…", flush=True)
            avisado = True
        time.sleep(cada)
    os.lseek(fd, 1, os.SEEK_SET)
    os.write(fd, f"{quien} · pid {os.getpid()} · {dt.datetime.now():%H:%M}".encode("utf-8")[:118].ljust(120))


@contextmanager
def cerrojo(nombre: str, quien: str = "", espera_max: float = 4 * 3600, cada: float = 5) -> Iterator[None]:
    CARPETA.mkdir(parents=True, exist_ok=True)
    ruta = CARPETA / f"{nombre}.lock"
    fd = os.open(ruta, os.O_RDWR | os.O_CREAT)
    try:
        _esperar(fd, nombre, ruta, quien, espera_max, cada)
        _TENIDOS[nombre] = (fd, quien)
        try:
            yield
        finally:
            _TENIDOS.pop(nombre, None)
            _soltar(fd)
    finally:
        os.close(fd)


@contextmanager
def ceder(nombre: str, espera_max: float = 4 * 3600, cada: float = 5) -> Iterator[None]:
    """Suelta un rato el turno «nombre» si este proceso lo tiene y lo recupera al salir (esperando, si otro lo cogió).
    Si no lo tiene, no hace nada. Para el avatar (el autor, 17-nov-2026: «ir preparando uno mientras la gráfica está en
    uso»): mientras ComfyUI genera, el render cede «render» y otro vídeo puede montarse en la CPU. Ojo: no esperar otro
    turno teniendo este (se ceden ANTES de pedir el otro) para que no se crucen dos procesos esperándose."""
    if nombre not in _TENIDOS:
        yield
        return
    fd, quien = _TENIDOS.pop(nombre)
    _soltar(fd)
    print(f"[cerrojo] cedo «{nombre}» mientras tanto", flush=True)
    try:
        yield
    finally:
        _esperar(fd, nombre, CARPETA / f"{nombre}.lock", quien, espera_max, cada)
        _TENIDOS[nombre] = (fd, quien)
        print(f"[cerrojo] «{nombre}» recuperado", flush=True)
