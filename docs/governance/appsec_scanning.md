# Application Security Scanning (SAST / DAST / SCA)

| Field | Value |
|---|---|
| Workflow | `.github/workflows/ci-security.yml` |
| Permissions | `contents: read`, `id-token: none` (no deploy) |
| Artifacts | `sast-reports`, `sca-reports`, `dast-reports` |

This repository runs selected application-security gates. It does **not** claim FedRAMP authorization, NIST certification, or a complete enterprise SOC program.

## SAST (static)

| Tool | Scope | Gate |
|---|---|---|
| Bandit | `backend/`, `frontend/`, `scripts/` | Fail on findings (`pyproject.toml`) |
| Semgrep | same paths with `p/python` + `p/owasp-top-ten` | Fail on error-severity matches (`--error`) |

## SCA (software composition)

| Tool | Scope | Gate |
|---|---|---|
| pip-audit | `requirements-test.txt` + `frontend/requirements.txt` | New IDs must be allowlisted via `scripts/check_sca_allowlist.py` |
| Trivy fs | Repository filesystem | Fail on **CRITICAL** unfixed |
| OSV-Scanner | Source tree | Report artifact (inventory) |

Allowlist: `security/sca-allowlist.txt` (review/expiry **2026-11-01**). Add IDs only with risk acceptance and compensating controls.

Training/runtime TensorFlow is **not** installed in CI SCA. Scan `requirements.txt` before any production image that includes TensorFlow.

## DAST (dynamic)

| Tool | Target | Gate |
|---|---|---|
| OWASP ZAP baseline | Ephemeral API from `scripts/start_dast_target.py` | Fail on ZAP **FAIL** severities (`-I` ignores WARN noise) |

The DAST target is the FastAPI backend in development mode (anonymous `/predict` allowed so ZAP can crawl). Production identity controls are enforced by unit/contract tests, not by this ephemeral scan.
