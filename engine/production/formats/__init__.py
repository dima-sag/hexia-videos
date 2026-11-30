"""Formatos de contenido (ramas) — módulos genéricos, brand-agnostic.

Cada formato recibe `brand_config` (estilo/voz/export de la cuenta) + un `spec`
con el contenido concreto, y produce el MP4. Reutilizable por cualquier marca
(una marca de viajes, una marca de derecho, una web de ciudad...) cambiando solo su brand_config.
"""

from engine.production.formats.oferta import produce_oferta
from engine.production.formats.quiz import produce_quiz

__all__ = ["produce_quiz", "produce_oferta"]
