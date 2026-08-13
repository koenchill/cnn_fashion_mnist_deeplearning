"""Integration: k8s probes hit the backend health checkpoint."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_k8s_deployment_probes_health_on_api_port():
    text = (ROOT / "infra" / "k8s" / "deployment.yaml").read_text(encoding="utf-8")
    assert "path: /health" in text
    assert "path: /ready" in text
    assert "startupProbe:" in text
    assert "terminationGracePeriodSeconds: 30" in text
    assert "topologySpreadConstraints:" in text
    assert "podAntiAffinity:" in text
    assert "ssl-redirect" in text
    assert "priorityClassName: fashion-mnist" in text
    assert "name: http" in text
    live = text.index("livenessProbe:")
    ready = text.index("readinessProbe:")
    assert text.find("path: /health", live, ready) != -1
    assert text.find("path: /ready", ready) != -1
    assert "containerPort: 8000" in text
    assert "APP_ENV" in text
    assert 'value: "production"' in text
    assert 'value: "development"' not in text
    assert 'value: "false"' in text
    assert "ALLOW_ANON_PREDICT" in text
    assert "optional: false" in text
    assert "optional: true" not in text
    assert "runAsNonRoot: true" in text
    assert "runAsUser: 10001" in text
    assert "readOnlyRootFilesystem: true" in text
    assert "automountServiceAccountToken: false" in text
    assert "API_TOKEN" in text
    assert "EXPECTED_WORKLOAD_ID" in text
    assert "TRUST_FORWARDED_CLIENT" in text
    assert "REQUIRE_REQUEST_MAC" in text
    assert "WORKLOAD_ID" in text
    assert "fashion-mnist-frontend" in text
    assert "kind: ServiceAccount" in text
    assert "BACKEND_BASE" in text
    hosts_line = next(
        line for line in text.splitlines() if "yourdomain.com,www.yourdomain.com" in line
    )
    assert "fashion-mnist-service" in hosts_line
    assert "memory: \"2Gi\"" in text
    assert "limit-rps" in text


def test_k8s_network_policy_limits_api_ingress():
    text = (ROOT / "infra" / "k8s" / "networkpolicy.yaml").read_text(encoding="utf-8")
    assert "kind: NetworkPolicy" in text
    assert "app: fashion-mnist-api" in text
    assert "app: fashion-mnist-frontend" in text
    assert "name: fashion-mnist-frontend" in text
    assert "port: 8000" in text
    assert "port: 8001" in text
    assert "ingress-nginx" in text
    assert "Egress" in text
    assert "port: 443" not in text


def test_k8s_namespace_enforces_restricted_pss():
    text = (ROOT / "infra" / "k8s" / "namespace.yaml").read_text(encoding="utf-8")
    assert "kind: Namespace" in text
    assert "pod-security.kubernetes.io/enforce: restricted" in text
    assert "pod-security.kubernetes.io/audit: restricted" in text
    assert "pod-security.kubernetes.io/warn: restricted" in text
    assert "DRAFT" in text


def test_gitops_manifests_are_marked_draft():
    paths = (
        ROOT / "infra" / "DRAFT.md",
        ROOT / "infra" / "README.md",
        ROOT / "infra" / "k8s" / "deployment.yaml",
        ROOT / "infra" / "helm" / "fashion-mnist-chart" / "Chart.yaml",
        ROOT / "infra" / "argocd" / "application-production.yaml",
        ROOT / "infra" / "argocd" / "application-staging.yaml",
        ROOT / "infra" / "kyverno" / "clusterpolicy.yaml",
        ROOT / "infra" / "k8s" / "namespace.yaml",
        ROOT / "infra" / "falco" / "rules.yaml",
        ROOT / "infra" / "k8s" / "default-deny-networkpolicy.yaml",
        ROOT / "infra" / "k8s" / "resourcequota.yaml",
        ROOT / "infra" / "k8s" / "pdb.yaml",
        ROOT / "infra" / "github" / "workflows" / "scorecard.yml",
        ROOT / "infra" / "kyverno" / "clusterpolicy-enforce.yaml",
        ROOT / "infra" / "k8s" / "priorityclass.yaml",
        ROOT / "infra" / "k8s" / "servicemonitor.yaml",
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
    assert "WORKLOAD_ID" in frontend
    assert "mtls.enabled" in frontend
    assert "component: frontend" in frontend
    assert "API_BROWSER_BASE" in frontend
    assert "path: /ready" in backend
    assert "startupProbe" in backend
    assert "podPlacement" in backend
    assert "fashion-mnist.pullPolicy" in backend
    assert "imagePullSecrets" in backend
    assert "kind: ServiceMonitor" in (chart / "templates" / "servicemonitor.yaml").read_text(
        encoding="utf-8"
    )
    enforce = (ROOT / "infra" / "kyverno" / "clusterpolicy-enforce.yaml").read_text(
        encoding="utf-8"
    )
    assert "validationFailureAction: Enforce" in enforce
    assert "ssl-redirect" in values
    assert "fetch-tflite" in backend
    assert "s3://" in backend
    assert "serviceAccountName" in backend
    assert "runAsNonRoot: true" in backend
    assert "optional: {{ ne .Values.env.appEnv \"production\" }}" in backend
    assert "fashion-mnist.imageRef" in backend
    assert "automountServiceAccountToken" in backend
    np_text = (chart / "templates" / "networkpolicy.yaml").read_text(encoding="utf-8")
    assert "fetchFromS3" in np_text
    assert "port: 443" in np_text
    sa = (chart / "templates" / "serviceaccount.yaml").read_text(encoding="utf-8")
    assert "eks.amazonaws.com/role-arn" in (chart / ".." / "values-production.yaml").read_text(
        encoding="utf-8"
    )
    assert "kind: ServiceAccount" in sa
    assert "component: frontend" in sa
    assert "EXPECTED_WORKLOAD_ID" in backend
    assert 'printf "%s,%s" .Values.env.trustedHosts' in backend
    assert "TRUST_FORWARDED_CLIENT" in backend
    assert "REQUIRE_REQUEST_MAC" in backend
    assert "component: frontend" in np_text
    assert "fashion-mnist.frontendSelectorLabels" in np_text
    assert "default-deny" in np_text
    assert "ingress-nginx" in np_text
    assert "kind: PodDisruptionBudget" in (chart / "templates" / "pdb.yaml").read_text(
        encoding="utf-8"
    )
    assert "kind: ResourceQuota" in (chart / "templates" / "resourcequota.yaml").read_text(
        encoding="utf-8"
    )
    assert "MAX_UPLOAD_BYTES" in frontend
    assert "@sha256:" in values
    assert "amazon/aws-cli:2.17.56@sha256:" in values
    assert "frontend:" in values
    assert "targetPort: 8001" in values
    assert "app.kubernetes.io/component: backend" in (
        chart / "templates" / "deployment.yaml"
    ).read_text(encoding="utf-8")
    assert "backendSelectorLabels" in (chart / "templates" / "_helpers.tpl").read_text(
        encoding="utf-8"
    )


def test_sealed_secrets_use_api_token_not_api_key():
    commands = (ROOT / "infra" / "sealed-secrets" / "commands.sh").read_text(encoding="utf-8")
    sealed = (ROOT / "infra" / "sealed-secrets" / "sealedsecret-prod.yaml").read_text(
        encoding="utf-8"
    )
    assert "API_TOKEN" in commands
    assert "API_KEY" not in commands
    assert "API_TOKEN" in sealed
    assert "API_KEY" not in sealed


