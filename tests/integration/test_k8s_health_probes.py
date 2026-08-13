"""Integration: k8s probes hit the backend health checkpoint."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_k8s_deployment_probes_health_on_api_port():
    text = (ROOT / "infra" / "k8s" / "deployment.yaml").read_text(encoding="utf-8")
    assert "path: /health" in text
    assert "path: /ready" in text
    live = text.index("livenessProbe:")
    ready = text.index("readinessProbe:")
    assert text.find("path: /health", live, ready) != -1
    assert text.find("path: /ready", ready) != -1
    assert "containerPort: 8000" in text
    assert "APP_ENV" in text
    assert "API_TOKEN" in text
    assert "memory: \"2Gi\"" in text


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


def test_helm_chart_joins_frontend_and_backend():
    chart = ROOT / "infra" / "helm" / "fashion-mnist-chart"
    ingress = (chart / "templates" / "ingress.yaml").read_text(encoding="utf-8")
    frontend = (chart / "templates" / "deployment-frontend.yaml").read_text(encoding="utf-8")
    backend = (chart / "templates" / "deployment.yaml").read_text(encoding="utf-8")
    values = (chart / "values.yaml").read_text(encoding="utf-8")
    assert "path: /" in ingress
    assert "-frontend" in ingress
    assert "BACKEND_BASE" in frontend
    assert "API_TOKEN" in frontend
    assert "component: frontend" in frontend
    assert "API_BROWSER_BASE" in frontend
    assert "path: /ready" in backend
    assert "frontend:" in values
    assert "targetPort: 8001" in values
    assert "app.kubernetes.io/component: backend" in (
        chart / "templates" / "deployment.yaml"
    ).read_text(encoding="utf-8")
    assert "backendSelectorLabels" in (chart / "templates" / "_helpers.tpl").read_text(
        encoding="utf-8"
    )


