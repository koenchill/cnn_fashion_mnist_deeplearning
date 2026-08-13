"""Same-origin API proxy so the browser never holds API_TOKEN or WORKLOAD_ID."""

from __future__ import annotations

import hashlib
import hmac
import os
import re
import time
import uuid

import httpx
from fastapi import HTTPException, Request
from fastapi.responses import Response

_TIMEOUT = httpx.Timeout(90.0)
_REQUEST_ID_RE = re.compile(r"^[A-Za-z0-9._-]{8,128}$")
_DEFAULT_MAX_UPLOAD = 1_048_576


def backend_base() -> str:
    return os.getenv("BACKEND_BASE", "").rstrip("/")


def _server_token() -> str:
    return os.getenv("API_TOKEN", "").strip()


def _workload_id() -> str:
    return os.getenv("WORKLOAD_ID", "").strip()


def _max_upload_bytes() -> int:
    raw = os.getenv("MAX_UPLOAD_BYTES", "").strip()
    if not raw:
        return _DEFAULT_MAX_UPLOAD
    try:
        value = int(raw)
    except ValueError:
        return _DEFAULT_MAX_UPLOAD
    return value if value > 0 else _DEFAULT_MAX_UPLOAD


def _httpx_client() -> httpx.AsyncClient:
    kwargs: dict = {"timeout": _TIMEOUT}
    ca = os.getenv("BACKEND_TLS_CA", "").strip()
    cert = os.getenv("BACKEND_TLS_CERT", "").strip()
    key = os.getenv("BACKEND_TLS_KEY", "").strip()
    if ca:
        kwargs["verify"] = ca
    if cert and key:
        kwargs["cert"] = (cert, key)
    return httpx.AsyncClient(**kwargs)


def _forward_client_ip(request: Request, headers: dict[str, str]) -> None:
    forwarded = request.headers.get("x-forwarded-for", "").strip()
    real_ip = request.headers.get("x-real-ip", "").strip()
    if forwarded:
        headers["X-Forwarded-For"] = forwarded
    elif request.client and request.client.host:
        headers["X-Forwarded-For"] = request.client.host
    if real_ip:
        headers["X-Real-IP"] = real_ip


def _request_id(request: Request) -> str:
    existing = getattr(request.state, "request_id", "")
    if existing:
        return str(existing)
    offered = request.headers.get("x-request-id", "").strip()
    rid = offered if offered and _REQUEST_ID_RE.fullmatch(offered) else uuid.uuid4().hex
    request.state.request_id = rid
    return rid


def _attach_request_mac(headers: dict[str, str], token: str, workload: str) -> None:
    if not token:
        return
    timestamp = str(int(time.time()))
    payload = f"{timestamp}:{workload}".encode("utf-8")
    headers["X-Request-Ts"] = timestamp
    headers["X-Request-Mac"] = hmac.new(token.encode("utf-8"), payload, hashlib.sha256).hexdigest()


def _enforce_upload_ceiling(request: Request, body: bytes | None) -> None:
    ceiling = _max_upload_bytes() + 4096
    content_length = request.headers.get("content-length", "").strip()
    if content_length:
        try:
            declared = int(content_length)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid Content-Length") from exc
        if declared < 0 or declared > ceiling:
            raise HTTPException(status_code=413, detail="Upload too large")
    if body is not None and len(body) > ceiling:
        raise HTTPException(status_code=413, detail="Upload too large")


async def forward(request: Request, backend_path: str, *, inject_token: bool) -> Response:
    base = backend_base()
    if not base:
        raise HTTPException(status_code=503, detail="API upstream is not configured")

    headers: dict[str, str] = {}
    body = None
    if request.method not in {"GET", "HEAD"}:
        content_type = request.headers.get("content-type")
        if content_type:
            headers["content-type"] = content_type
        body = await request.body()
        if inject_token:
            _enforce_upload_ceiling(request, body)
    _forward_client_ip(request, headers)
    headers["X-Request-Id"] = _request_id(request)
    workload = _workload_id()
    if workload:
        headers["X-Workload-Id"] = workload
    if inject_token:
        token = _server_token()
        if token:
            headers["X-API-Key"] = token
            _attach_request_mac(headers, token, workload)

    try:
        async with _httpx_client() as client:
            upstream = await client.request(
                request.method,
                f"{base}{backend_path}",
                content=body,
                headers=headers,
            )
    except httpx.RequestError:
        raise HTTPException(status_code=503, detail="API upstream is unavailable") from None

    media = upstream.headers.get("content-type") or "application/json"
    response = Response(content=upstream.content, status_code=upstream.status_code, media_type=media)
    response.headers["X-Request-Id"] = headers["X-Request-Id"]
    return response
