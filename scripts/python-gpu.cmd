@echo off
rem Python del motor: el de la variable CE_PYTHON si existe; si no, el del entorno virtual .venv de esta carpeta.
rem Uso: scripts\python-gpu.cmd scripts\pieza.py render <marca> <id>
if defined CE_PYTHON (
  "%CE_PYTHON%" %*
) else (
  "%~dp0..\.venv\Scripts\python.exe" %*
)
