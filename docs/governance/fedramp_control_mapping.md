# FedRAMP control alignment (selected)

This document maps **key** NIST SP 800-53 Rev. 5 families that appear in FedRAMP baselines to controls **in this repository**.

It is **not**:

- a FedRAMP authorization
- an Agency ATO package
- a complete baseline (Low/Moderate/High)
- proof that this application has completed a JAB review or Agency ATO

Use it as an engineering traceability aid.

| Control | Title (short) | Implementation | Verification |
|---|---|---|---|
| AC-3 | Access enforcement | `/predict` requires `API_TOKEN`, `X-Workload-Id`, and a request MAC when `APP_ENV=production`; UI BFF injects all three | `tests/security/test_auth.py`, `test_frontend_bff.py` |
| AC-7 | Unsuccessful login / brute force (analog) | Per-client rate limit on `/predict`; forwarded IP used only from trusted proxies | `tests/security/test_rate_limit.py` |
| AU-2 / AU-3 | Audit events / content | JSON predict audit: client, bytes, sanitized filename, class id, request id | `backend/app/core/security.py` |
| CM-2 | Baseline configuration | Golden-path folders, Terraform data split, Helm values | QA integration tests |
| IA-2 | Identification and authentication | Workload API token (`X-API-Key` or Bearer) plus short-lived request MAC | `test_auth.py` |
| RA-5 | Vulnerability monitoring | pip-audit (TFLite serving) + Trivy fs/API+frontend images CRITICAL + OSV HIGH/CRITICAL + ZAP | `ci-security.yml` |
| SA-11 | Developer security testing | SAST Bandit/Semgrep + pytest security suite | `ci-security.yml`, `tests/security/` |
| SC-5 | Denial of service (partial) | Upload cap 1 MiB; rate limit; nginx `client_max_body_size 1m` | `test_upload_validation.py`, nginx tests |
| SC-7 | Boundary protection | nginx publishes UI; BFF calls ClusterIP API; NetworkPolicy allows frontend → API and restricts frontend egress | `test_nginx_routing.py`, `networkpolicy.yaml` |
| SC-8 | Transmission confidentiality | TLS server block + HSTS in `nginx.tls.conf`; S3 deny insecure transport | `test_nginx_routing.py`, `test_terraform_data.py` |
| SI-10 | Information input validation | Content-type, magic bytes, markup reject | `test_upload_validation.py`, `test_prompt_injection.py` |
| SI-11 | Error handling | Production messages do not echo exception text | `test_config_fail_closed.py` / auth tests |

## Explicitly not covered (examples)

- CA-2 / CA-6 formal assessment and authorization
- CP-2 contingency planning
- IA-5(1) password complexity for human accounts (no human IdP yet)
- AU-9 audit log protection / remote retention
- SC-13 FIPS-validated cryptography modules
