"""Zero Trust request controls: identity, rate limit, headers, token compare."""

from __future__ import annotations

import hashlib
import hmac
import ipaddress
import json
import logging
import re
import threading
import time
import uuid

from fastapi import HTTPException, Request
from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from backend.app.core.config import Settings, get_settings

logger = logging.getLogger("fashion_mnist.audit")

API_CSP = "default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"

_REQUEST_ID_RE = re.compile(r"^[A-Za-z0-9._-]{8,128}$")

_SECURITY_HEADERS = (
    ("X-Content-Type-Options", "nosniff"),
    ("X-Frame-Options", "DENY"),
    ("Referrer-Policy", "no-referrer"),
    ("Permissions-Policy", "camera=(), microphone=(), geolocation=()"),
    ("X-DNS-Prefetch-Control", "off"),
    ("Cache-Control", "no-store"),
)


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


class MacReplayCache:
    def __init__(self) -> None:
        self._seen: dict[str, float] = {}
        self._lock = threading.Lock()

    def reset(self) -> None:
        with self._lock:
            self._seen.clear()

    def remember_or_reject(self, mac: str, ttl_sec: float) -> bool:
        now = time.monotonic()
        with self._lock:
            self._seen = {key: exp for key, exp in self._seen.items() if exp > now}
            if mac in self._seen:
                return False
            self._seen[mac] = now + ttl_sec
            return True


_mac_replay_cache = MacReplayCache()


def reset_rate_limiter() -> None:
    _rate_limiter.reset()


def reset_mac_replay_cache() -> None:
    _mac_replay_cache.reset()


def valid_request_id(value: str) -> bool:
    return bool(value) and _REQUEST_ID_RE.fullmatch(value) is not None


def resolve_request_id(request: Request) -> str:
    existing = getattr(request.state, "request_id", "")
    if existing:
        return str(existing)
    offered = request.headers.get("x-request-id", "").strip()
    rid = offered if valid_request_id(offered) else uuid.uuid4().hex
    request.state.request_id = rid
    return rid


def bind_request_id(scope: Scope) -> str:
    state = scope.setdefault("state", {})
    existing = state.get("request_id")
    if existing:
        return str(existing)
    offered = ""
    for key, value in scope.get("headers", []):
        if key == b"x-request-id":
            offered = value.decode("latin-1").strip()
            break
    rid = offered if valid_request_id(offered) else uuid.uuid4().hex
    state["request_id"] = rid
    return rid


def extract_workload_id(request: Request) -> str:
    return request.headers.get("x-workload-id", "").strip()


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
    if not _tokens_match(offered, expected):
        raise HTTPException(status_code=401, detail="Authentication required")
    if cfg.expected_workload_id and not _tokens_match(
        extract_workload_id(request), cfg.expected_workload_id
    ):
        raise HTTPException(status_code=401, detail="Authentication required")
    _require_request_mac(request, cfg)


def build_request_mac(token: str, timestamp: str, workload_id: str) -> str:
    payload = f"{timestamp}:{workload_id}".encode("utf-8")
    return hmac.new(token.encode("utf-8"), payload, hashlib.sha256).hexdigest()


def _require_request_mac(request: Request, settings: Settings) -> None:
    if not settings.require_request_mac:
        return
    timestamp = request.headers.get("x-request-ts", "").strip()
    offered = request.headers.get("x-request-mac", "").strip()
    if not timestamp.isdigit():
        raise HTTPException(status_code=401, detail="Authentication required")
    age = abs(time.time() - int(timestamp))
    if age > settings.request_mac_max_age_sec:
        raise HTTPException(status_code=401, detail="Authentication required")
    expected = build_request_mac(settings.api_token, timestamp, extract_workload_id(request))
    if not _tokens_match(offered, expected):
        raise HTTPException(status_code=401, detail="Authentication required")
    if not _mac_replay_cache.remember_or_reject(offered, float(settings.request_mac_max_age_sec)):
        raise HTTPException(status_code=401, detail="Authentication required")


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


def client_rate_limit_key(request: Request, settings: Settings) -> str:
    peer = request.client.host if request.client else "unknown"
    if settings.trust_forwarded_client and _peer_is_trusted(peer, settings.trusted_proxy_cidrs):
        forwarded = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
        real_ip = request.headers.get("x-real-ip", "").strip()
        return forwarded or real_ip or peer
    return peer


def _tokens_match(offered: str, expected: str) -> bool:
    if not offered or not expected:
        return False
    try:
        return hmac.compare_digest(offered, expected)
    except (TypeError, ValueError):
        return False


def enforce_predict_rate_limit(request: Request, settings: Settings | None = None) -> None:
    cfg = settings or get_settings()
    client = client_rate_limit_key(request, cfg)
    if not _rate_limiter.allow(client, cfg.rate_limit_per_minute):
        raise HTTPException(status_code=429, detail="Rate limit exceeded")


def audit_predict(
    *,
    client: str,
    filename: str,
    size: int,
    class_id: int | None,
    request_id: str = "-",
) -> None:
    logger.info(
        json.dumps(
            {
                "event": "predict",
                "client": client,
                "bytes": size,
                "filename": filename,
                "class_id": class_id,
                "request_id": request_id,
            },
            separators=(",", ":"),
        )
    )


class SecurityHeadersMiddleware:
    """Pure ASGI wrapper so FastAPI exception handlers still run (no BaseHTTPMiddleware)."""

    def __init__(self, app: ASGIApp, csp: str = API_CSP) -> None:
        self.app = app
        self.csp = csp

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request_id = bind_request_id(scope)

        async def send_with_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(raw=message.setdefault("headers", []))
                for name, value in _SECURITY_HEADERS:
                    headers.setdefault(name, value)
                headers.setdefault("Content-Security-Policy", self.csp)
                headers.setdefault("X-Request-Id", request_id)
            await send(message)

        await self.app(scope, receive, send_with_headers)
