"""Rate limit on /predict (AC-7 / SC-5 analog)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from starlette.requests import Request

from backend.app.core.config import reset_settings, settings_from_env
from backend.app.core.security import client_rate_limit_key, reset_rate_limiter
from backend.app.main import app
from tests.conftest import png_bytes


def _request(peer: str, headers: dict[str, str]) -> Request:
    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "POST",
        "scheme": "http",
        "path": "/predict",
        "raw_path": b"/predict",
        "query_string": b"",
        "headers": [(key.lower().encode("latin-1"), value.encode("latin-1")) for key, value in headers.items()],
        "client": (peer, 12345),
        "server": ("testserver", 80),
    }
    return Request(scope)


def test_predict_rate_limit_returns_429(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("RATE_LIMIT_PER_MINUTE", "2")
    reset_settings()
    reset_rate_limiter()
    client = TestClient(app)
    files = {"file": ("shirt.png", png_bytes(), "image/png")}
    assert client.post("/predict", files=files).status_code != 429
    assert client.post("/predict", files=files).status_code != 429
    blocked = client.post("/predict", files=files)
    assert blocked.status_code == 429
    assert blocked.json()["detail"] == "Rate limit exceeded"


def test_rate_limit_keys_forwarded_ip_from_trusted_proxy(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("TRUST_FORWARDED_CLIENT", "true")
    settings = settings_from_env()
    trusted = _request("testserver", {"X-Forwarded-For": "203.0.113.10, 10.0.0.2"})
    other = _request("testserver", {"X-Forwarded-For": "203.0.113.11"})
    assert client_rate_limit_key(trusted, settings) == "203.0.113.10"
    assert client_rate_limit_key(other, settings) == "203.0.113.11"


def test_rate_limit_ignores_forwarded_ip_from_untrusted_peer(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("TRUST_FORWARDED_CLIENT", "true")
    monkeypatch.setenv("TRUSTED_PROXY_CIDRS", "10.0.0.0/8")
    settings = settings_from_env()
    spoofed = _request("198.51.100.20", {"X-Forwarded-For": "203.0.113.10"})
    assert client_rate_limit_key(spoofed, settings) == "198.51.100.20"
