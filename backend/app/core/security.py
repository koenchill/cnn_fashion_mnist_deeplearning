"""Zero Trust request controls: identity, rate limit, headers, token compare."""

from __future__ import annotations

import hmac
import logging
import threading
import time
from collections.abc import Callable

from fastapi import HTTPException, Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

from backend.app.core.config import Settings, get_settings

logger = logging.getLogger("fashion_mnist.audit")

API_CSP = "default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"


class RateLimiter:
    def __init__(self) -> None:
        self._hits: dict[str, list[float]] = {}
        self._lock = threading.Lock()

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()

    def allow(self, key: str, limit: int, window_sec: float = 60.0) -> bool:
        now = time.monotonic()
        with self._lock:
            stamps = [stamp for stamp in self._hits.get(key, []) if now - stamp < window_sec]
            if len(stamps) >= limit:
                self._hits[key] = stamps
                return False
            stamps.append(now)
            self._hits[key] = stamps
            return True


_rate_limiter = RateLimiter()


def reset_rate_limiter() -> None:
    _rate_limiter.reset()


def extract_api_token(request: Request) -> str:
    header = request.headers.get("x-api-key", "").strip()
    if header:
        return header
    auth = request.headers.get("authorization", "")
    prefix = "bearer "
    if auth.lower().startswith(prefix):
        return auth[len(prefix) :].strip()
    return ""


def require_predict_auth(request: Request, settings: Settings | None = None) -> None:
    cfg = settings or get_settings()
    if cfg.allow_anon_predict:
        return
    offered = extract_api_token(request)
    expected = cfg.api_token
    if not expected or not offered or not hmac.compare_digest(offered, expected):
        raise HTTPException(status_code=401, detail="Authentication required")


def enforce_predict_rate_limit(request: Request, settings: Settings | None = None) -> None:
    cfg = settings or get_settings()
    client = request.client.host if request.client else "unknown"
    if not _rate_limiter.allow(client, cfg.rate_limit_per_minute):
        raise HTTPException(status_code=429, detail="Rate limit exceeded")


def audit_predict(*, client: str, filename: str, size: int, class_id: int | None) -> None:
    logger.info(
        "predict client=%s bytes=%s filename=%s class_id=%s",
        client,
        size,
        filename,
        class_id if class_id is not None else "-",
    )


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, csp: str = API_CSP) -> None:
        super().__init__(app)
        self.csp = csp

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        response.headers.setdefault(
            "Permissions-Policy",
            "camera=(), microphone=(), geolocation=()",
        )
        response.headers.setdefault("X-DNS-Prefetch-Control", "off")
        response.headers.setdefault("Cache-Control", "no-store")
        response.headers.setdefault("Content-Security-Policy", self.csp)
        return response
