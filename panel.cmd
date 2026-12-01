@echo off
rem Panel del kit: tu marca, tus videos y tus ideas, en tu navegador (no sale de tu ordenador).
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Falta instalar el kit: abre Claude Code en esta carpeta y escribe /empezar
  pause
  exit /b 1
)
echo Abriendo el panel... Para cerrarlo, cierra esta ventana.
.venv\Scripts\python.exe scripts\panel.py
pause
