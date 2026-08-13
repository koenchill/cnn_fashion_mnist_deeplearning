"""Shared fixtures for Fashion-MNIST QA."""

from __future__ import annotations

import io
import time
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from backend.app.core.config import reset_settings
from backend.app.core.security import (
    build_request_mac,
    reset_mac_replay_cache,
    reset_rate_limiter,
)
from backend.app.services.inference import reset_interpreter

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def _reset_tflite_cache():
    reset_interpreter()
    yield
    reset_interpreter()


@pytest.fixture(autouse=True)
def _reset_security_state(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv("ALLOW_ANON_PREDICT", "true")
    monkeypatch.delenv("API_TOKEN", raising=False)
    monkeypatch.delenv("BACKEND_BASE", raising=False)
    reset_settings()
    reset_rate_limiter()
    reset_mac_replay_cache()
    yield
    reset_rate_limiter()
    reset_mac_replay_cache()
    reset_settings()


def predict_auth_headers(
    token: str = "dast-not-for-production",
    workload_id: str = "fashion-mnist-frontend",
    *,
    timestamp: str | None = None,
) -> dict[str, str]:
    ts = timestamp if timestamp is not None else str(int(time.time()))
    return {
        "X-API-Key": token,
        "X-Workload-Id": workload_id,
        "X-Request-Ts": ts,
        "X-Request-Mac": build_request_mac(token, ts, workload_id),
    }


def png_bytes(size: tuple[int, int] = (64, 48), color: int = 180) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, color).save(buf, format="PNG")
    return buf.getvalue()


class FakeInterpreter:
    """Stand-in for tf.lite.Interpreter so tests do not need a .tflite file."""

    def __init__(self, probabilities: np.ndarray):
        self.probabilities = np.asarray(probabilities, dtype=np.float32)
        self.last_input = None

    def set_tensor(self, index, value):
        self.last_input = value

    def invoke(self):
        return None

    def get_tensor(self, index):
        return self.probabilities
