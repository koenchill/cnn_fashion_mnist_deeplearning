"""Contract: backend health and predict checkpoints."""

from __future__ import annotations

import numpy as np
import pytest
from fastapi.testclient import TestClient

from backend.app.core.config import CLASS_NAMES
from backend.app.main import app
from tests.conftest import FakeInterpreter, png_bytes


@pytest.fixture
def client():
    return TestClient(app)


def test_health_reports_status_only(client: TestClient):
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body == {"status": "healthy"}


def test_metrics_exposes_up_gauge_only(client: TestClient):
    response = client.get("/metrics")
    assert response.status_code == 200
    assert "fashion_mnist_up 1" in response.text
    assert "tflite" not in response.text.lower()
    assert "passwd" not in response.text.lower()


def test_ready_without_interpreter_is_503(client: TestClient):
    response = client.get("/ready")
    assert response.status_code == 503
    detail = response.json()["detail"]
    assert "Model" in detail or "TensorFlow" in detail or "TFLite" in detail or "ready" in detail.lower()


def test_ready_with_mocked_interpreter_is_200(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
):
    fake = FakeInterpreter(np.zeros((1, 10), dtype=np.float32))
    monkeypatch.setattr(
        "backend.app.main.get_interpreter",
        lambda: (fake, [{"index": 0}], [{"index": 0}]),
    )
    response = client.get("/ready")
    assert response.status_code == 200
    body = response.json()
    assert body == {"status": "ready"}


def test_predict_without_model_returns_500(client: TestClient):
    response = client.post(
        "/predict",
        files={"file": ("shirt.png", png_bytes(), "image/png")},
    )
    assert response.status_code == 500
    detail = response.json()["detail"]
    assert "Model missing" in detail or "TensorFlow" in detail or "TFLite" in detail


def test_predict_with_mocked_interpreter_returns_class_contract(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
):
    probs = np.zeros((1, 10), dtype=np.float32)
    probs[0, 1] = 0.91
    fake = FakeInterpreter(probs)
    monkeypatch.setattr(
        "backend.app.services.inference.get_interpreter",
        lambda: (fake, [{"index": 0}], [{"index": 0}]),
    )

    response = client.post(
        "/predict",
        files={"file": ("pair.png", png_bytes(), "image/png")},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["prediction"] == CLASS_NAMES[1]
    assert body["class_id"] == 1
    assert body["confidence"] == 0.91
    assert body["filename"] == "pair.png"
    assert fake.last_input is not None
    assert fake.last_input.shape == (1, 28, 28, 1)
