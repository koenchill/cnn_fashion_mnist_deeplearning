"""Browser-facing security headers for the FastAPI UI."""

from __future__ import annotations

import re
import uuid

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
