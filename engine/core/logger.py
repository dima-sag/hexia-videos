"""Logger estructurado JSON, una línea por evento.

Uso:
    from engine.core.logger import get_logger
    log = get_logger("intelligence", brand="ejemplo")
    log.info("outlier_detected", extra={"video_id": "abc", "ratio": 5.4})
"""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone
from typing import Any


class _JsonFormatter(logging.Formatter):
    """Formatter que serializa cada record a una línea JSON."""

    _RESERVED = {
        "name", "msg", "args", "levelname", "levelno", "pathname", "filename",
        "module", "exc_info", "exc_text", "stack_info", "lineno", "funcName",
        "created", "msecs", "relativeCreated", "thread", "threadName",
        "processName", "process", "message", "taskName",
    }

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "event": record.getMessage(),
        }
        # Cualquier campo extra que el llamador haya pasado vía `extra={}`
        for key, value in record.__dict__.items():
            if key in self._RESERVED or key.startswith("_"):
                continue
            payload[key] = value

        if record.exc_info:
            payload["exc"] = self.formatException(record.exc_info)

        return json.dumps(payload, ensure_ascii=False, default=str)


class _MergingAdapter(logging.LoggerAdapter):
    """LoggerAdapter que MERGEA sus extras con los del llamador.

    El LoggerAdapter por defecto reemplaza `kwargs["extra"]` con `self.extra`,
    descartando cualquier extra pasado en la llamada (`log.info("x", extra={...})`).
    Esto rompe el patrón JSON estructurado. Aquí mergamos: extras del adapter
    se preservan, extras de la llamada pisan keys colisionantes.
    """

    def process(
        self, msg: Any, kwargs: dict[str, Any]
    ) -> tuple[Any, dict[str, Any]]:
        existing_extra = kwargs.get("extra") or {}
        kwargs["extra"] = {**(self.extra or {}), **existing_extra}
        return msg, kwargs


def get_logger(name: str, brand: str | None = None) -> logging.LoggerAdapter:
    """Devuelve un LoggerAdapter con formato JSON a stdout.

    Args:
        name: nombre lógico del logger (ej. "intelligence", "ideation").
        brand: slug del brand activo, se añade a cada línea como campo `brand`.

    Returns:
        LoggerAdapter listo para `.info/.warning/.error` con `extra={}`.
    """
    logger = logging.getLogger(f"content_engine.{name}")
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(_JsonFormatter())
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        logger.propagate = False

    extras: dict[str, Any] = {}
    if brand is not None:
        extras["brand"] = brand
    return _MergingAdapter(logger, extras)
