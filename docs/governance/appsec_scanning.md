# Application Security Scanning (SAST / DAST / SCA)

| Field | Value |
|---|---|
| Workflow | `.github/workflows/ci-security.yml` |
| IaC workflow | `.github/workflows/iac.yml` |
| Permissions | `contents: read`, `id-token: none` (no deploy) |
| Artifacts | `sast-reports`, `sca-reports`, `sca-runtime-image-report` (incl. API SBOM), `sca-frontend-image-report` (incl. frontend SBOM), `dast-reports`, `dast-production-reports`, `join-smoke-reports` |

This repository runs selected application-security gates. It does **not** claim FedRAMP authorization, NIST certification, or a complete enterprise SOC program. Dependabot PRs and `SECURITY.md` are contact/update paths only.

## SAST (static)

| Tool | Scope | Gate |
|---|---|---|
| Bandit | `backend/`, `frontend/`, `scripts/` | Fail on findings (`pyproject.toml`) |
| Semgrep | same paths with `p/python` + `p/owasp-top-ten` | Fail on error-severity matches (`--error`) |

## SCA (software composition)

| Tool | Scope | Gate |
|---|---|---|
| pip-audit | `requirements-test.txt` + `frontend/requirements.txt` | New IDs must be allowlisted via `scripts/check_sca_allowlist.py` |
| pip-audit | TFLite serving stack `backend/requirements.txt` (`tflite-runtime`) | Same allowlist gate (`sca-pip-audit-runtime.json`) |
| Trivy fs | Repository filesystem + `backend/requirements.txt` | Fail on **CRITICAL** unfixed |
| Trivy image | `fashion-mnist-api:ci` (TFLite runtime image) | Fail on **CRITICAL** unfixed (`sca-runtime-image`) |
| Trivy image | `fashion-mnist-frontend:ci` | Fail on **CRITICAL** unfixed (`sca-frontend-image`) |
| Trivy SBOM | API + frontend images | CycloneDX artifacts (inventory; not a signature) |
| OSV-Scanner | Serving/test/frontend requirement files (not root TensorFlow extras) | Fail on **HIGH/CRITICAL** (`scripts/check_osv_severity.py`) |

Allowlist: `security/sca-allowlist.txt` (review/expiry **2026-11-01**). Add IDs only with risk acceptance and compensating controls.

Local image scan: `scripts/scan_runtime_image.sh`. Training extras (full TensorFlow) in the repo-root `requirements.txt` are not installed in the serving image.

## DAST (dynamic)

| Tool | Target | Gate |
|---|---|---|
| OWASP ZAP baseline | Anon API (`scripts/start_dast_target.py`) | Fail on ZAP **FAIL** severities (`-I` ignores WARN noise) |
| OWASP ZAP baseline | Token-required API (`--mode production`) | Same; ZAP sends `X-API-Key` and `X-Workload-Id`; request MAC is off because ZAP cannot HMAC |
| OWASP ZAP baseline | nginx join on `:8080` (`join-smoke`) | Same, after `curl /` and `/api/health` |

The default DAST target is the FastAPI backend in development mode (anonymous `/predict` so ZAP can crawl). Production identity is also scanned in `dast-production` and enforced by unit/contract tests. The join smoke uses `infra/docker/docker-compose.ci-smoke.yml` so it does not need a gitignored `.tflite`.

## IaC (no cloud apply)

| Tool | Scope | Gate |
|---|---|---|
| Helm | `helm lint` + `helm template` on the draft chart | `.github/workflows/iac.yml` |
| Terraform | `validate` + `plan -var-file=data/dev.tfvars.json` | Outputs-only while `"cloud": ""` |
