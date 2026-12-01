#!/bin/sh
# Actualiza el kit (Mac): doble clic. No toca lo tuyo (tus marcas, videos, ideas y tu clave).
cd "$(dirname "$0")" || exit 1
if [ ! -x .venv/bin/python ]; then echo 'Falta instalar el kit: abre Claude Code en esta carpeta y escribe /empezar'; exit 1; fi
.venv/bin/python scripts/actualizar.py
printf 'Pulsa Intro para cerrar'; read _
