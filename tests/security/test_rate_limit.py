"""Rate limit on /predict (AC-7 / SC-5 analog)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from backend.app.core.config import reset_settings
from backend.app.core.security import reset_rate_limiter
from backend.app.main import app
from tests.conftest import png_bytes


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
