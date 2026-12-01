@echo off
rem Actualiza el kit a la ultima version sin tocar lo tuyo (tus marcas, videos, ideas y tu clave).
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Falta instalar el kit: abre Claude Code en esta carpeta y escribe /empezar
  pause
  exit /b 1
)
.venv\Scripts\python.exe scripts\actualizar.py
pause
