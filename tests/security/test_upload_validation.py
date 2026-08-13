"""Security: reject garbage uploads before inference."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from backend.app.core.config import reset_settings
from backend.app.main import app
from tests.conftest import png_bytes

client = TestClient(app)


def test_predict_rejects_non_image_payload():
    response = client.post(
        "/predict",
        files={"file": ("notes.txt", b"hello-world", "text/plain")},
    )
    assert response.status_code == 415
    assert "Unsupported media type" in response.json()["detail"]


def test_predict_requires_file_field():
    response = client.post("/predict")
    assert response.status_code == 422
    assert response.json()["detail"] == "Missing or invalid request fields"


def test_predict_rejects_empty_upload():
    response = client.post(
        "/predict",
        files={"file": ("empty.png", b"", "image/png")},
    )
    assert response.status_code == 400
    assert "Empty upload" in response.json()["detail"]


def test_predict_rejects_content_type_magic_mismatch():
    response = client.post(
        "/predict",
        files={"file": ("shirt.jpg", png_bytes(), "image/jpeg")},
    )
    assert response.status_code == 400
    assert "does not match" in response.json()["detail"]


def test_predict_rejects_corrupt_png_after_magic_bytes():
    payload = b"\x89PNG\r\n\x1a\n" + b"not-a-real-png-body"
    response = client.post(
        "/predict",
        files={"file": ("bad.png", payload, "image/png")},
    )
    assert response.status_code == 400
    assert "Invalid image" in response.json()["detail"]


def test_predict_rejects_oversized_upload(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("MAX_UPLOAD_BYTES", "32")
    reset_settings()
    response = client.post(
        "/predict",
        files={"file": ("shirt.png", png_bytes(), "image/png")},
    )
    assert response.status_code == 413
    assert "too large" in response.json()["detail"].lower()
