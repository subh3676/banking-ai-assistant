"""Structured JSON logging helpers."""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone
from typing import Any, Optional


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        for key in ("user_id", "query", "latency", "tokens", "retrieval_score", "event"):
            if hasattr(record, key):
                payload[key] = getattr(record, key)
        if record.exc_info:
            payload["exc_info"] = self.formatException(record.exc_info)
        return json.dumps(payload, default=str)


def setup_logging(level: int = logging.INFO) -> logging.Logger:
    logger = logging.getLogger("banking_ai")
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(JsonFormatter())
        logger.addHandler(handler)
    logger.setLevel(level)
    logger.propagate = False
    return logger


logger = setup_logging()


def log_event(
    event: str,
    *,
    user_id: Optional[int] = None,
    query: str = "",
    latency: float = 0.0,
    tokens: int = 0,
    retrieval_score: Optional[float] = None,
    **extra: Any,
) -> None:
    logger.info(
        event,
        extra={
            "event": event,
            "user_id": user_id,
            "query": query,
            "latency": latency,
            "tokens": tokens,
            "retrieval_score": retrieval_score,
            **extra,
        },
    )
