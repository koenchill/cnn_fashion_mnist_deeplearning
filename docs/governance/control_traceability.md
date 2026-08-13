# Control traceability

Maps implemented controls to evidence. Not a certification or ATO claim.

| Control | Source | Implementation | Verification |
|---|---|---|---|
| No secrets in source | supply chain | `.gitignore` for `.env` / tfstate / models | repo hygiene |
| Fail-closed production config | Zero Trust / AC-3 | `validate_settings` | `tests/security/test_config_fail_closed.py` |
| Predict authentication | IA-2 / AC-3 | API token + workload id + request MAC; frontend BFF injects all three | `tests/security/test_auth.py`, `tests/contract/test_frontend_bff.py` |
| Rate limiting | AC-7 / SC-5 | in-memory limiter keyed by forwarded client IP from trusted proxies | `tests/security/test_rate_limit.py` |
| Upload bounds + magic bytes | SI-10 / OWASP A03 | `uploads.py` | `tests/security/test_upload_validation.py` |
| Prompt / output policy | AI RMF Map/Measure | `prompt_policy.py` | `tests/security/test_prompt_injection.py` |
| Security headers | OWASP A05 | API, UI, nginx | `tests/security/test_headers.py` |
| Audit without pixels | AU-2 / AU-3 | JSON `audit_predict` with request id | code review + no image bytes in log fmt |
| Request correlation | AU-3 | `X-Request-Id` on API, BFF, nginx | `tests/security/test_headers.py` |
| MAC replay | IA-2 / AC-3 | in-process seen-MAC cache | `tests/security/test_auth.py` |
| SAST | SA-11 / RA-5 | Bandit + Semgrep | `ci-security.yml` job `sast` |
| SCA | RA-5 / A06 | pip-audit allowlist + Trivy fs/API+frontend images + OSV HIGH/CRITICAL | `security/sca-allowlist.txt` |
| DAST | SA-11 | OWASP ZAP: anon API, token-required API, nginx join | `ci-security.yml` jobs `dast`, `dast-production`, `join-smoke` |
| Intended use | AI RMF Govern/Map | `intended_use.md` | `tests/security/test_governance_docs.py` |
| FedRAMP alignment | mapping only | `fedramp_control_mapping.md` | claims tests |
| Network split | SC-7 / Zero Trust | nginx `/` vs `/api/` to frontend BFF | `tests/integration/test_nginx_routing.py` |
| Branch protection | CM-2 / SA-11 | Required job names | `docs/governance/branch_protection.md` |
| S3 TLS-only | SC-8 / SC-13 mapping | Deny `aws:SecureTransport=false` | `tests/integration/test_terraform_data.py` |
| Remaining work | Govern | Account-gated list; no more in-repo phases without AWS | `docs/governance/remaining_work.md` |
| TLS + HSTS | SC-8 | `nginx.tls.conf` | nginx tests |
