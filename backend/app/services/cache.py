"""In-memory cache with optional Redis backend."""

from __future__ import annotations

import hashlib
import json
import time
from typing import Any, Optional

from app.config import get_settings

settings = get_settings()


class CacheService:
    def __init__(self) -> None:
        self._memory: dict[str, tuple[float, Any]] = {}
        self._redis = None
        if settings.redis_enabled and settings.redis_url:
            try:
                import redis

                self._redis = redis.from_url(settings.redis_url, decode_responses=True)
                self._redis.ping()
            except Exception:  # noqa: BLE001
                self._redis = None

    @staticmethod
    def make_key(prefix: str, payload: str) -> str:
        digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        return f"{prefix}:{digest}"

    def get(self, key: str) -> Optional[Any]:
        if self._redis is not None:
            raw = self._redis.get(key)
            if raw is None:
                return None
            return json.loads(raw)

        item = self._memory.get(key)
        if not item:
            return None
        expires_at, value = item
        if expires_at < time.time():
            self._memory.pop(key, None)
            return None
        return value

    def set(self, key: str, value: Any, ttl_seconds: int = 300) -> None:
        if self._redis is not None:
            self._redis.setex(key, ttl_seconds, json.dumps(value))
            return
        self._memory[key] = (time.time() + ttl_seconds, value)

    def delete(self, key: str) -> None:
        if self._redis is not None:
            self._redis.delete(key)
        self._memory.pop(key, None)


cache_service = CacheService()
