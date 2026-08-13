"""Integration: k8s probes hit the backend health checkpoint."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_k8s_deployment_probes_health_on_api_port():
    text = (ROOT / "infra" / "k8s" / "deployment.yaml").read_text(encoding="utf-8")
    assert "path: /health" in text
    assert "containerPort: 8000" in text
    assert "livenessProbe:" in text
    assert "readinessProbe:" in text
