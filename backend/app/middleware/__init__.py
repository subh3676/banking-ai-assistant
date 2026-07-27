"""Rate limiting and request timing middleware."""

from __future__ import annotations

import time
from collections import defaultdict, deque
from typing import Callable, Deque

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from app.config import get_settings
from app.security.guardrails import detect_prompt_injection

settings = get_settings()


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app):
        super().__init__(app)
        self.hits: dict[str, Deque[float]] = defaultdict(deque)

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        client = request.client.host if request.client else "unknown"
        now = time.time()
        window = settings.rate_limit_window_seconds
        limit = settings.rate_limit_requests
        q = self.hits[client]
        while q and now - q[0] > window:
            q.popleft()
        if len(q) >= limit:
            return JSONResponse(status_code=429, content={"detail": "Rate limit exceeded"})
        q.append(now)
        return await call_next(request)


class TimingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        start = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = (time.perf_counter() - start) * 1000
        response.headers["X-Response-Time-Ms"] = f"{elapsed_ms:.2f}"
        return response


class PromptInjectionMiddleware(BaseHTTPMiddleware):
    """Lightweight body scan for known injection phrases on chat endpoints."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        if request.method == "POST" and request.url.path.endswith("/chat/query"):
            body = await request.body()
            text = body.decode("utf-8", errors="ignore")
            check = detect_prompt_injection(text)
            if check.is_injection:
                return JSONResponse(
                    status_code=400,
                    content={
                        "detail": "Prompt injection detected",
                        "pattern": check.matched_pattern,
                    },
                )

            async def receive():
                return {"type": "http.request", "body": body, "more_body": False}

            request = Request(request.scope, receive)
        return await call_next(request)
