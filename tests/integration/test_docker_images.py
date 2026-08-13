"""Integration: Dockerfiles keep UI and inference images separate."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOCKER = ROOT / "infra" / "docker"
SERVING_REQS = ROOT / "backend" / "requirements.txt"
CI = ROOT / ".github" / "workflows" / "ci-security.yml"

TRAINING_PACKAGES = (
    "keras-tuner",
    "kagglehub",
    "matplotlib",
    "seaborn",
    "scikit-learn",
    "jinja2",
)


def test_backend_image_copies_backend_only():
    text = (DOCKER / "Dockerfile").read_text(encoding="utf-8")
    assert "COPY backend/ backend/" in text
    assert "frontend" not in text
    assert "entrypoint-api.sh" in text
    assert "backend.app.main:app" in text
    assert "WORKERS" in text
    entry = (DOCKER / "entrypoint-api.sh").read_text(encoding="utf-8")
    assert "TLS_CERT_FILE" in entry
    assert "ssl-cert-reqs" in entry
    assert "USER 10001:10001" in text
    assert "python:3.10-slim@sha256:" in text


def test_backend_image_installs_serving_requirements_only():
    dockerfile = (DOCKER / "Dockerfile").read_text(encoding="utf-8")
    serving = SERVING_REQS.read_text(encoding="utf-8").lower()
    assert "COPY backend/requirements.txt" in dockerfile
    stripped = dockerfile.replace("COPY backend/requirements.txt", "")
    assert "COPY requirements.txt" not in stripped
    serving_pkgs = "\n".join(
        line for line in serving.splitlines() if line.strip() and not line.startswith("#")
    )
    assert "tflite-runtime" in serving_pkgs
    assert "tensorflow" not in serving_pkgs
    for package in TRAINING_PACKAGES:
        assert package not in dockerfile.lower()
        assert package not in serving


def test_frontend_image_is_slim_and_does_not_copy_model_code():
    text = (DOCKER / "Dockerfile.frontend").read_text(encoding="utf-8")
    assert "COPY frontend/ frontend/" in text
    assert "backend" not in text
    assert "tensorflow" not in text.lower()
    assert "API_BROWSER_BASE=/api" in text
    assert "BACKEND_BASE=http://fashion-mnist-api:8000" in text
    assert "frontend.app.main:app" in text
    assert "--port" in text
    assert "8001" in text
    assert "USER 10001:10001" in text
    assert "python:3.10-slim@sha256:" in text


def test_serving_requirement_floors_cover_osv_high_critical():
    serving = SERVING_REQS.read_text(encoding="utf-8")
    test_reqs = (ROOT / "requirements-test.txt").read_text(encoding="utf-8")
    frontend = (ROOT / "frontend" / "requirements.txt").read_text(encoding="utf-8")
    assert "Pillow>=12.3.0" in serving
    assert "python-multipart>=0.0.32" in serving
    assert "h11>=0.16.0" in serving
    assert "Pillow>=12.3.0" in test_reqs
    assert "python-multipart>=0.0.32" in test_reqs
    assert "h11>=0.16.0" in frontend


def test_ci_scans_tflite_serving_stack():
    text = CI.read_text(encoding="utf-8")
    assert "-r backend/requirements.txt" in text
    assert "sca-pip-audit-runtime.json" in text
    assert "sca-runtime-image" in text
    assert "fashion-mnist-api:ci" in text
    assert "fashion-mnist-frontend:ci" in text
    assert "sca-frontend-image" in text
    assert "join-smoke" in text
    assert "dast-production" in text
    assert "check_osv_severity.py" in text
    assert "-L /src/backend/requirements.txt" in text
    assert "-L /src/frontend/requirements.txt" in text
    assert "-L /src/requirements-test.txt" in text
    assert "trivy" in text.lower()
    assert "sbom-api.cdx.json" in text
    assert "sbom-frontend.cdx.json" in text


def test_qa_and_iac_workflows_pin_actions_by_sha():
    qa = (ROOT / ".github" / "workflows" / "qa.yml").read_text(encoding="utf-8")
    iac = (ROOT / ".github" / "workflows" / "iac.yml").read_text(encoding="utf-8")
    for text in (qa, iac):
        assert "actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683" in text
        assert "actions/checkout@v4" not in text
    assert "actions/setup-python@8d9ed9ac5c53483de85588cdf95a591a75ab9f55" in qa
    assert "azure/setup-helm@1a275c3b69536ee54be43f2070a358922e12c8d4" in iac
    assert "hashicorp/setup-terraform@b9cd54a3c349d3f38e8881555d616ced269862dd" in iac
    assert 'terraform plan -input=false -no-color -var-file="data/dev.tfvars.json"' in iac
    assert "helm lint" in iac
