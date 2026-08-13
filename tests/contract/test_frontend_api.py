"""Contract: frontend serves UI and points the browser at /api."""

from __future__ import annotations

from fastapi.testclient import TestClient

from frontend.app.main import app, templates

client = TestClient(app)


def test_frontend_health_status_only():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_frontend_metrics_exposes_up_gauge_only():
    response = client.get("/metrics")
    assert response.status_code == 200
    assert "fashion_mnist_up 1" in response.text
    assert "API_TOKEN" not in response.text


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
    assert "function formatDetail" in js.text
    assert "backend.app" not in js.text
    assert "X-API-Key" not in js.text
    assert "Authorization" not in js.text
    assert "--bg: #f4ede4" in css.text
    assert "#111318" not in css.text
    assert "id=\"file-input\"" in client.get("/").text


def test_index_template_failure_does_not_leak(monkeypatch):
    def boom(*_args, **_kwargs):
        raise RuntimeError("secret /etc/passwd leaked")

    monkeypatch.setattr(templates, "TemplateResponse", boom)
    response = client.get("/")
    assert response.status_code == 500
    assert response.text == "Internal server error"
    assert "passwd" not in response.text
    assert response.headers["X-Content-Type-Options"] == "nosniff"
