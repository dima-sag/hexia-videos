"""Content Engine — motor agnóstico al brand.

Importar siempre por subpaquete (engine.core, engine.intelligence, ...).
Ninguna función del engine debe contener strings hardcodeados de un brand:
todo el contexto específico viene vía `brand_config: dict`.
"""
