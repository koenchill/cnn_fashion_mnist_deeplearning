"""OWASP A05 security headers on API and UI."""

from __future__ import annotations

from fastapi.testclient import TestClient

from backend.app.main import app as backend_app
from frontend.app.main import app as frontend_app

backend = TestClient(backend_app)
frontend = TestClient(frontend_app)


def test_backend_health_sets_security_headers():
    response = backend.get("/health")
    assert response.status_code == 200
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Referrer-Policy"] == "no-referrer"
    assert "default-src 'none'" in response.headers["Content-Security-Policy"]
    assert response.headers["Cache-Control"] == "no-store"
    assert response.headers["X-Request-Id"]
    echoed = backend.get("/health", headers={"X-Request-Id": "client-req-123456"}).headers
    assert echoed["X-Request-Id"] == "client-req-123456"


def test_frontend_index_sets_csp_for_same_origin_ui():
    response = frontend.get("/")
    assert response.status_code == 200
    csp = response.headers["Content-Security-Policy"]
    assert "default-src 'self'" in csp
    assert "script-src 'self'" in csp
    assert "frame-ancestors 'none'" in csp
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Request-Id"]
