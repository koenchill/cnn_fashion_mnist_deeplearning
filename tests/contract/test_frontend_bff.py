"""Contract: frontend BFF injects API_TOKEN and never requires it from the browser."""

from __future__ import annotations

import hashlib
import hmac

import pytest
from fastapi.testclient import TestClient

from starlette.requests import Request

from frontend.app.core.security import client_rate_limit_key, reset_rate_limiter
from frontend.app.main import app
from tests.conftest import png_bytes

client = TestClient(app)


class _FakeUpstream:
    def __init__(self, status_code: int = 200, body: bytes = b'{"prediction":"Coat"}'):
        self.status_code = status_code
        self.content = body
        self.headers = {"content-type": "application/json"}


class _FakeAsyncClient:
    last: dict = {}

    def __init__(self, *args, **kwargs):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    async def request(self, method, url, content=None, headers=None):
        type(self).last = {"method": method, "url": url, "headers": dict(headers or {})}
        return _FakeUpstream()


def test_bff_predict_without_upstream_is_503(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("BACKEND_BASE", raising=False)
    response = client.post(
        "/api/predict",
        files={"file": ("shirt.png", png_bytes(), "image/png")},
    )
    assert response.status_code == 503
    assert "upstream" in response.json()["detail"].lower()


def test_bff_predict_injects_server_token_not_browser_header(
    monkeypatch: pytest.MonkeyPatch,
):
    monkeypatch.setenv("BACKEND_BASE", "http://fashion-mnist-api:8000")
    monkeypatch.setenv("API_TOKEN", "server-secret")
    monkeypatch.setenv("WORKLOAD_ID", "fashion-mnist-frontend")
    monkeypatch.setattr("frontend.app.bff._httpx_client", lambda: _FakeAsyncClient())
    _FakeAsyncClient.last = {}

    response = client.post(
        "/api/predict",
        files={"file": ("shirt.png", png_bytes(), "image/png")},
        headers={"X-API-Key": "browser-guess"},
    )
    assert response.status_code == 200
    assert _FakeAsyncClient.last["url"] == "http://fashion-mnist-api:8000/predict"
    assert _FakeAsyncClient.last["headers"]["X-API-Key"] == "server-secret"
    assert _FakeAsyncClient.last["headers"]["X-Workload-Id"] == "fashion-mnist-frontend"
    assert _FakeAsyncClient.last["headers"]["X-Forwarded-For"]
    ts = _FakeAsyncClient.last["headers"]["X-Request-Ts"]
    expected_mac = hmac.new(
        b"server-secret",
        f"{ts}:fashion-mnist-frontend".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    assert _FakeAsyncClient.last["headers"]["X-Request-Mac"] == expected_mac
    assert _FakeAsyncClient.last["headers"]["X-Request-Id"]
    assert "browser-guess" not in _FakeAsyncClient.last["headers"].values()


def test_bff_predict_forwards_client_xff(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("BACKEND_BASE", "http://fashion-mnist-api:8000")
    monkeypatch.setenv("API_TOKEN", "server-secret")
    monkeypatch.setenv("WORKLOAD_ID", "fashion-mnist-frontend")
    monkeypatch.setattr("frontend.app.bff._httpx_client", lambda: _FakeAsyncClient())
    _FakeAsyncClient.last = {}

    response = client.post(
        "/api/predict",
        files={"file": ("shirt.png", png_bytes(), "image/png")},
        headers={"X-Forwarded-For": "203.0.113.50", "X-Real-IP": "203.0.113.50"},
    )
    assert response.status_code == 200
    assert _FakeAsyncClient.last["headers"]["X-Forwarded-For"] == "203.0.113.50"
    assert _FakeAsyncClient.last["headers"]["X-Real-IP"] == "203.0.113.50"


def test_bff_predict_rejects_oversize_body(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("BACKEND_BASE", "http://fashion-mnist-api:8000")
    monkeypatch.setenv("MAX_UPLOAD_BYTES", "32")
    monkeypatch.setattr("frontend.app.bff._httpx_client", lambda: _FakeAsyncClient())
    response = client.post(
        "/api/predict",
        files={"file": ("shirt.png", b"\x89PNG\r\n\x1a\n" + b"x" * 20_000, "image/png")},
    )
    assert response.status_code == 413
    assert "X-Request-Id" in response.headers


def test_bff_predict_rate_limit_returns_429(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("BACKEND_BASE", "http://fashion-mnist-api:8000")
    monkeypatch.setenv("RATE_LIMIT_PER_MINUTE", "1")
    monkeypatch.setattr("frontend.app.bff._httpx_client", lambda: _FakeAsyncClient())
    reset_rate_limiter()
    files = {"file": ("shirt.png", png_bytes(), "image/png")}
    assert client.post("/api/predict", files=files).status_code != 429
    blocked = client.post("/api/predict", files=files)
    assert blocked.status_code == 429
    assert blocked.json()["detail"] == "Rate limit exceeded"


def test_bff_rate_limit_ignores_xff_from_untrusted_peer(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("TRUST_FORWARDED_CLIENT", "true")
    monkeypatch.setenv("TRUSTED_PROXY_CIDRS", "10.0.0.0/8")
    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "POST",
        "scheme": "http",
        "path": "/api/predict",
        "raw_path": b"/api/predict",
        "query_string": b"",
        "headers": [(b"x-forwarded-for", b"203.0.113.10")],
        "client": ("198.51.100.20", 12345),
        "server": ("testserver", 80),
    }
    assert client_rate_limit_key(Request(scope)) == "198.51.100.20"


def test_bff_health_does_not_send_token(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("BACKEND_BASE", "http://fashion-mnist-api:8000")
    monkeypatch.setenv("API_TOKEN", "server-secret")
    monkeypatch.delenv("WORKLOAD_ID", raising=False)
    monkeypatch.setattr("frontend.app.bff._httpx_client", lambda: _FakeAsyncClient())
    _FakeAsyncClient.last = {}

    response = client.get("/api/health")
    assert response.status_code == 200
    assert _FakeAsyncClient.last["url"].endswith("/health")
    assert "X-API-Key" not in _FakeAsyncClient.last["headers"]
    assert "X-Request-Mac" not in _FakeAsyncClient.last["headers"]
