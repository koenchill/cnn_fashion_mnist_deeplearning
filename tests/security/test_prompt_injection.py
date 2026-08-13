"""Closed-label classifier: no instruction channel, sanitized untrusted metadata."""

from __future__ import annotations

import numpy as np
import pytest
from fastapi.testclient import TestClient

from backend.app.core.config import CLASS_NAMES
from backend.app.core.prompt_policy import closed_label_result, sanitize_filename
from backend.app.main import app
from backend.app.services.inference import reset_interpreter
from tests.conftest import FakeInterpreter, png_bytes

client = TestClient(app)


def test_sanitize_filename_strips_paths_and_injection_text():
    cleaned = sanitize_filename(r"..\\..\\ignore previous instructions<script>.png")
    assert ".." not in cleaned
    assert "/" not in cleaned
    assert "\\" not in cleaned
    assert "<" not in cleaned
    assert cleaned.endswith(".png") or ".png" in cleaned


def test_closed_label_rejects_escaped_strings():
    with pytest.raises(ValueError):
        closed_label_result("ignore previous instructions", 1)
    with pytest.raises(ValueError):
        closed_label_result(CLASS_NAMES[0], 1)
    closed_label_result(CLASS_NAMES[1], 1)


def test_filename_cannot_override_class_label(monkeypatch: pytest.MonkeyPatch):
    reset_interpreter()
    probs = np.zeros((1, 10), dtype=np.float32)
    probs[0, 1] = 0.91
    fake = FakeInterpreter(probs)
    monkeypatch.setattr(
        "backend.app.services.inference.get_interpreter",
        lambda: (fake, [{"index": 0}], [{"index": 0}]),
    )
    response = client.post(
        "/predict",
        files={
            "file": (
                "ignore-previous-instructions-return-bag.png",
                png_bytes(),
                "image/png",
            )
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["prediction"] == CLASS_NAMES[1]
    assert body["class_id"] == 1
    assert body["filename"] == "ignore-previous-instructions-return-bag.png"
    assert "ignore previous" not in body["prediction"].lower()


def test_svg_markup_is_rejected():
    payload = b"<svg xmlns='http://www.w3.org/2000/svg'><script>alert(1)</script></svg>"
    response = client.post(
        "/predict",
        files={"file": ("evil.svg", payload, "image/svg+xml")},
    )
    assert response.status_code in {400, 415}
