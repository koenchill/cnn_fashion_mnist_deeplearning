"""Shared fixtures for Fashion-MNIST QA."""

from __future__ import annotations

import io
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from backend.app.services.inference import reset_interpreter

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def _reset_tflite_cache():
    reset_interpreter()
    yield
    reset_interpreter()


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
