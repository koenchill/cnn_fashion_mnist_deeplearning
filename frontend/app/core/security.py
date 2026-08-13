"""Browser-facing security headers for the FastAPI UI."""

from __future__ import annotations

import ipaddress
import os
import re
import threading
import time
import uuid

from fastapi import HTTPException, Request
from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from frontend.app.core.config import API_BROWSER_BASE


def content_security_policy() -> str:
    connect = "'self'"
    base = API_BROWSER_BASE
    if base.startswith("http://") or base.startswith("https://"):
        connect = f"'self' {base}"
    return (
        "default-src 'self'; "
        f"connect-src {connect}; "
        "img-src 'self' blob: data:; "
        "style-src 'self'; "
        "script-src 'self'; "
        "object-src 'none'; "
        "frame-ancestors 'none'; "
        "base-uri 'self'; "
        "form-action 'self'"
    )


_REQUEST_ID_RE = re.compile(r"^[A-Za-z0-9._-]{8,128}$")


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


_DEFAULT_TRUSTED_PROXIES = (
    "127.0.0.1/32",
    "::1/128",
    "10.0.0.0/8",
    "172.16.0.0/12",
    "192.168.0.0/16",
    "testserver",
    "localhost",
)


def _parse_csv(raw: str | None) -> tuple[str, ...]:
    if not raw:
        return ()
    return tuple(part.strip() for part in raw.split(",") if part.strip())


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _peer_is_trusted(peer: str, trusted: tuple[str, ...]) -> bool:
    if peer in trusted:
        return True
    try:
        ip = ipaddress.ip_address(peer)
    except ValueError:
        return False
    for item in trusted:
        try:
            if ip in ipaddress.ip_network(item, strict=False):
                return True
        except ValueError:
            continue
    return False


def client_rate_limit_key(request: Request) -> str:
    peer = request.client.host if request.client else "unknown"
    trusted = _parse_csv(os.getenv("TRUSTED_PROXY_CIDRS")) or _DEFAULT_TRUSTED_PROXIES
    if _env_bool("TRUST_FORWARDED_CLIENT", default=True) and _peer_is_trusted(peer, trusted):
        forwarded = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
        real_ip = request.headers.get("x-real-ip", "").strip()
        return forwarded or real_ip or peer
    return peer


def _rate_limit_key(request: Request) -> str:
    return client_rate_limit_key(request)


def enforce_predict_rate_limit(request: Request) -> None:
    raw = os.getenv("RATE_LIMIT_PER_MINUTE", "60").strip() or "60"
    try:
        limit = int(raw)
    except ValueError:
        limit = 60
    if limit <= 0:
        limit = 60
    if not _rate_limiter.allow(_rate_limit_key(request), limit):
        raise HTTPException(status_code=429, detail="Rate limit exceeded")

_SECURITY_HEADERS = (
    ("X-Content-Type-Options", "nosniff"),
    ("X-Frame-Options", "DENY"),
    ("Referrer-Policy", "no-referrer"),
    ("Permissions-Policy", "camera=(), microphone=(), geolocation=()"),
    ("Cache-Control", "no-store"),
)


class SecurityHeadersMiddleware:
    """Pure ASGI wrapper so FastAPI exception handlers still run (no BaseHTTPMiddleware)."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app
        self.csp = content_security_policy()

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        offered = ""
        for key, value in scope.get("headers", []):
            if key == b"x-request-id":
                offered = value.decode("latin-1").strip()
                break
        request_id = offered if offered and _REQUEST_ID_RE.fullmatch(offered) else uuid.uuid4().hex
        scope.setdefault("state", {})["request_id"] = request_id

        async def send_with_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(raw=message.setdefault("headers", []))
                for name, value in _SECURITY_HEADERS:
                    headers.setdefault(name, value)
                headers.setdefault("Content-Security-Policy", self.csp)
                headers.setdefault("X-Request-Id", request_id)
            await send(message)

        await self.app(scope, receive, send_with_headers)
