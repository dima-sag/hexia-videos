#!/bin/sh
# Panel del kit (Mac): doble clic. Tu marca, tus videos y tus ideas, en tu navegador (no sale de tu ordenador).
cd "$(dirname "$0")" || exit 1
if [ ! -x .venv/bin/python ]; then echo 'Falta instalar el kit: abre Claude Code en esta carpeta y escribe /empezar'; exit 1; fi
exec .venv/bin/python scripts/panel.py
