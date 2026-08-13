"""Integration: Dockerfiles keep UI and inference images separate."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOCKER = ROOT / "infra" / "docker"


def test_backend_image_copies_backend_only():
    text = (DOCKER / "Dockerfile").read_text(encoding="utf-8")
    assert "COPY backend/ backend/" in text
    assert "frontend" not in text
    assert "backend.app.main:app" in text


def test_frontend_image_is_slim_and_does_not_copy_model_code():
    text = (DOCKER / "Dockerfile.frontend").read_text(encoding="utf-8")
    assert "COPY frontend/ frontend/" in text
    assert "backend" not in text
    assert "tensorflow" not in text.lower()
    assert "API_BROWSER_BASE=/api" in text
    assert "frontend.app.main:app" in text
    assert "--port" in text
    assert "8001" in text
