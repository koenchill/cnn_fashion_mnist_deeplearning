"""Same-origin API proxy so the browser never holds API_TOKEN or WORKLOAD_ID."""

from __future__ import annotations

import os

import httpx
from fastapi import HTTPException, Request
from fastapi.responses import Response

_TIMEOUT = httpx.Timeout(90.0)


def backend_base() -> str:
    return os.getenv("BACKEND_BASE", "").rstrip("/")


def _server_token() -> str:
    return os.getenv("API_TOKEN", "").strip()


def _workload_id() -> str:
    return os.getenv("WORKLOAD_ID", "").strip()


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
    workload = _workload_id()
    if workload:
        headers["X-Workload-Id"] = workload
    if inject_token:
        token = _server_token()
        if token:
            headers["X-API-Key"] = token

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
    return Response(content=upstream.content, status_code=upstream.status_code, media_type=media)
