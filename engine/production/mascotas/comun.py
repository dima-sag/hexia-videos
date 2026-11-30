"""Lo común a todas las mascotas presentadoras que no es dibujo: el sonido de cada gesto y dónde suena una palabra
en la frase (para cambiar de expresión justo en ella). Lo usan el presentador y el formato «codi»."""
from __future__ import annotations

import re
import unicodedata

# sonido que acompaña a cada gesto (biblioteca brands/_shared/sfx; se apaga con `sonidos_auto: false` en la frase).
# Cada muñeco suma los suyos en `SONIDOS` de su módulo.
SONIDO_EXPR = {"asombro": "asombro", "horror": "asombro", "exaltado": "vapor", "alto": "rascar", "facepalm": "zas",
               "idea": "idea", "duda": "duda", "desmayo": "desmayo", "aplaude": "aplauso", "picaro": "guino",
               "sentencia": "mazo", "consulta": "hojea"}

# una frase cambiada en el editor del panel, sin IA (formats/explica.py, `ficha.edicion`; 6-nov-2026): si una animación o un
# gesto esperaba una palabra que ya no se dice, sale al empezar la frase y la palabra se apunta aquí (None: no se tolera)
ANCLAS_PERDIDAS: list[str] | None = None


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFD", s.lower())
    return re.sub(r"[^a-zñ0-9]", "", "".join(c for c in s if unicodedata.category(c) != "Mn"))


def _en(palabras: list[dict], palabra: str, t0: float) -> float:
    """Segundo (absoluto) en que suena `palabra` en la frase: primero igual, si no, por prefijo. Un número son segundos
    desde `t0` (las reacciones del clip comentado, 16-nov-2026)."""
    if isinstance(palabra, (int, float)) and not isinstance(palabra, bool):
        return round(t0 + float(palabra), 3)
    obj = _norm(palabra)
    for exacta in (True, False):
        for w in palabras:
            n = _norm(w.get("text") or w.get("display") or "")
            if (n == obj) if exacta else n.startswith(obj):
                return round(t0 + w["start"], 3)
    if ANCLAS_PERDIDAS is not None:
        ANCLAS_PERDIDAS.append(palabra)
        return round(t0, 3)
    raise ValueError(f"«{palabra}» no está en la frase: {' '.join(w.get('text', '') for w in palabras)}")
