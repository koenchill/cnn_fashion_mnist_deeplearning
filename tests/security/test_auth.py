"""Production predict requires a workload token (IA-2 / AC-3)."""

from __future__ import annotations

import time

import pytest
from fastapi.testclient import TestClient

from backend.app.core.config import reset_settings
from backend.app.main import create_app
from tests.conftest import png_bytes, predict_auth_headers


def _production_client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("API_TOKEN", "dast-not-for-production")
    monkeypatch.setenv("EXPECTED_WORKLOAD_ID", "fashion-mnist-frontend")
    monkeypatch.setenv("ALLOW_ANON_PREDICT", "false")
    monkeypatch.setenv("CORS_ORIGINS", "https://ui.example.com")
    monkeypatch.setenv("TRUSTED_HOSTS", "api.example.com,testserver,localhost,127.0.0.1")
    reset_settings()
    return TestClient(create_app())


def test_health_allows_compose_bff_host():
    reset_settings()
    client = TestClient(create_app())
    response = client.get("/health", headers={"Host": "fashion-mnist-api"})
    assert response.status_code == 200


def test_health_rejects_unknown_host():
    reset_settings()
    client = TestClient(create_app())
    response = client.get("/health", headers={"Host": "evil.example"})
    assert response.status_code == 400


def test_production_health_is_public(monkeypatch: pytest.MonkeyPatch):
    client = _production_client(monkeypatch)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_production_ready_is_not_auth_gated(monkeypatch: pytest.MonkeyPatch):
    client = _production_client(monkeypatch)
    response = client.get("/ready")
    assert response.status_code != 401
    assert response.status_code in {200, 503}


def test_production_predict_without_token_is_401(monkeypatch: pytest.MonkeyPatch):
    client = _production_client(monkeypatch)
    response = client.post(
        "/predict",
        files={"file": ("shirt.png", png_bytes(), "image/png")},
    )
    assert response.status_code == 401


def test_production_predict_with_token_passes_auth(monkeypatch: pytest.MonkeyPatch):
    client = _production_client(monkeypatch)
    response = client.post(
        "/predict",
        files={"file": ("shirt.png", png_bytes(), "image/png")},
        headers=predict_auth_headers(),
    )
    assert response.status_code != 401
    assert response.status_code in {200, 500}


def test_production_predict_token_without_mac_is_401(monkeypatch: pytest.MonkeyPatch):
    client = _production_client(monkeypatch)
    response = client.post(
        "/predict",
        files={"file": ("shirt.png", png_bytes(), "image/png")},
        headers={
            "X-API-Key": "dast-not-for-production",
            "X-Workload-Id": "fashion-mnist-frontend",
        },
    )
    assert response.status_code == 401


def test_production_predict_replayed_mac_is_401(monkeypatch: pytest.MonkeyPatch):
    client = _production_client(monkeypatch)
    headers = predict_auth_headers()
    files = {"file": ("shirt.png", png_bytes(), "image/png")}
    first = client.post("/predict", files=files, headers=headers)
    replay = client.post("/predict", files=files, headers=headers)
    assert first.status_code != 401
    assert replay.status_code == 401


def test_production_predict_stale_mac_is_401(monkeypatch: pytest.MonkeyPatch):
    client = _production_client(monkeypatch)
    response = client.post(
        "/predict",
        files={"file": ("shirt.png", png_bytes(), "image/png")},
        headers=predict_auth_headers(timestamp=str(int(time.time()) - 200)),
    )
    assert response.status_code == 401


def test_production_predict_with_token_but_wrong_workload_is_401(
    monkeypatch: pytest.MonkeyPatch,
):
    client = _production_client(monkeypatch)
    response = client.post(
        "/predict",
        files={"file": ("shirt.png", png_bytes(), "image/png")},
        headers={"X-API-Key": "dast-not-for-production"},
    )
    assert response.status_code == 401


def test_production_hides_openapi(monkeypatch: pytest.MonkeyPatch):
    client = _production_client(monkeypatch)
    assert client.get("/docs").status_code == 404
    assert client.get("/openapi.json").status_code == 404
