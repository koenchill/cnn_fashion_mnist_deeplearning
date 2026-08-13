"""Security: reject garbage uploads before inference."""

from __future__ import annotations

from fastapi.testclient import TestClient

from backend.app.main import app

client = TestClient(app)


def test_predict_rejects_non_image_payload():
    response = client.post(
        "/predict",
        files={"file": ("notes.txt", b"hello-world", "text/plain")},
    )
    assert response.status_code == 400
    assert "Invalid image format" in response.json()["detail"]


def test_predict_requires_file_field():
    response = client.post("/predict")
    assert response.status_code == 422
