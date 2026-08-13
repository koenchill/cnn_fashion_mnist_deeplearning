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
    assert "APP_ENV" in text
    assert "API_TOKEN" in text


def test_k8s_network_policy_limits_api_ingress():
    text = (ROOT / "infra" / "k8s" / "networkpolicy.yaml").read_text(encoding="utf-8")
    assert "kind: NetworkPolicy" in text
    assert "app: fashion-mnist-api" in text
    assert "port: 8000" in text
    assert "Egress" in text


def test_gitops_manifests_are_marked_draft():
    paths = (
        ROOT / "infra" / "DRAFT.md",
        ROOT / "infra" / "README.md",
        ROOT / "infra" / "k8s" / "deployment.yaml",
        ROOT / "infra" / "helm" / "fashion-mnist-chart" / "Chart.yaml",
        ROOT / "infra" / "argocd" / "application-production.yaml",
        ROOT / "infra" / "argocd" / "application-staging.yaml",
    )
    for path in paths:
        text = path.read_text(encoding="utf-8")
        assert "DRAFT" in text, f"{path} missing DRAFT marker"


def test_argocd_drafts_do_not_auto_sync():
    for name in ("application-production.yaml", "application-staging.yaml"):
        text = (ROOT / "infra" / "argocd" / name).read_text(encoding="utf-8")
        assert "automated:" not in text
        assert "prune: true" not in text
        assert "selfHeal: true" not in text

