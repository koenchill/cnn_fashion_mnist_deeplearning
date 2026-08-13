"""Contract: frontend serves UI and points the browser at /api."""

from __future__ import annotations

from fastapi.testclient import TestClient

from frontend.app.main import app

client = TestClient(app)


def test_frontend_health_role():
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "healthy"
    assert body["role"] == "frontend"
    assert body["api_browser_base"] == "/api"


def test_index_injects_nginx_api_prefix():
    response = client.get("/")
    assert response.status_code == 200
    html = response.text
    assert 'name="api-base"' in html
    assert 'content="/api"' in html
    assert "/static/app.js" in html
    assert 'id="file-input"' in html


def test_static_assets_are_served():
    css = client.get("/static/styles.css")
    js = client.get("/static/app.js")
    assert css.status_code == 200
    assert js.status_code == 200
    assert "${apiBase}/predict" in js.text
    assert "backend.app" not in js.text
