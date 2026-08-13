"""Error-handling checkpoints: mapped failures, no internal leaks."""

from __future__ import annotations

import numpy as np
import pytest
from fastapi.testclient import TestClient

from backend.app.core.config import reset_settings, settings_from_env
from backend.app.core.errors import InvalidImageError
from backend.app.main import app, create_app
from backend.app.services.inference import preprocess_image
from tests.conftest import FakeInterpreter, png_bytes


@pytest.fixture
def client():
    return TestClient(app)


def _production_client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("API_TOKEN", "dast-not-for-production")
    monkeypatch.setenv("EXPECTED_WORKLOAD_ID", "fashion-mnist-frontend")
    monkeypatch.setenv("ALLOW_ANON_PREDICT", "false")
    monkeypatch.setenv("CORS_ORIGINS", "https://ui.example.com")
    monkeypatch.setenv("TRUSTED_HOSTS", "api.example.com,testserver,localhost,127.0.0.1")
    reset_settings()
    return TestClient(create_app())


def test_truncated_png_is_invalid_image():
    payload = b"\x89PNG\r\n\x1a\n" + b"not-a-complete-png"
    with pytest.raises(InvalidImageError):
        preprocess_image(payload)


def test_predict_rejects_truncated_png_as_400(client: TestClient):
    payload = b"\x89PNG\r\n\x1a\n" + b"not-a-complete-png"
    response = client.post(
        "/predict",
        files={"file": ("broken.png", payload, "image/png")},
    )
    assert response.status_code == 400
    assert "Invalid image format" in response.json()["detail"]


def test_invalid_model_output_is_500_not_400(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
):
    fake = FakeInterpreter(np.zeros((1, 3), dtype=np.float32))
    monkeypatch.setattr(
        "backend.app.services.inference.get_interpreter",
        lambda: (fake, [{"index": 0}], [{"index": 0}]),
    )
    response = client.post(
        "/predict",
        files={"file": ("shirt.png", png_bytes(), "image/png")},
    )
    assert response.status_code == 500
    detail = response.json()["detail"]
    assert "Invalid image format" not in detail
    assert "Inference failed" in detail or "invalid" in detail.lower()


def test_production_unhandled_error_does_not_leak(
    monkeypatch: pytest.MonkeyPatch,
):
    def boom(_file_bytes: bytes) -> dict:
        raise RuntimeError("secret /etc/passwd leaked")

    monkeypatch.setattr("backend.app.main.predict_bytes", boom)
    client = _production_client(monkeypatch)
    response = client.post(
        "/predict",
        files={"file": ("shirt.png", png_bytes(), "image/png")},
        headers={
            "X-API-Key": "dast-not-for-production",
            "X-Workload-Id": "fashion-mnist-frontend",
        },
    )
    assert response.status_code == 500
    detail = response.json()["detail"]
    assert detail == "Internal server error"
    assert "passwd" not in detail.lower()
    assert "RuntimeError" not in detail


def test_production_model_error_is_generic(monkeypatch: pytest.MonkeyPatch):
    client = _production_client(monkeypatch)
    response = client.post(
        "/predict",
        files={"file": ("shirt.png", png_bytes(), "image/png")},
        headers={
            "X-API-Key": "dast-not-for-production",
            "X-Workload-Id": "fashion-mnist-frontend",
        },
    )
    assert response.status_code == 500
    detail = response.json()["detail"]
    assert detail == "Model unavailable"
    assert "artifacts" not in detail.lower()
    assert "traceback" not in detail.lower()


def test_bad_numeric_settings_fail_closed(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("MAX_UPLOAD_BYTES", "not-a-number")
    with pytest.raises(ValueError, match="MAX_UPLOAD_BYTES"):
        settings_from_env()
    monkeypatch.setenv("MAX_UPLOAD_BYTES", "1048576")
    monkeypatch.setenv("RATE_LIMIT_PER_MINUTE", "nope")
    with pytest.raises(ValueError, match="RATE_LIMIT_PER_MINUTE"):
        settings_from_env()


def test_health_is_liveness_only_and_keeps_headers(monkeypatch: pytest.MonkeyPatch):
    class BoomPath:
        name = "model_dynamic_quant.tflite"

        def exists(self) -> bool:
            raise RuntimeError("secret /etc/passwd leaked")

    monkeypatch.setattr("backend.app.services.inference.MODEL_PATH", BoomPath())
    response = TestClient(app).get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}
    assert "passwd" not in response.text
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"


def test_error_responses_keep_security_headers(client: TestClient):
    response = client.post("/predict")
    assert response.status_code == 422
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert "default-src 'none'" in response.headers["Content-Security-Policy"]
