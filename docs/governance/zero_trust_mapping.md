# Zero Trust target mapping

Mapped to identity, workload, network, application, data, visibility, and governance. Local Docker is a subset. This is **not** a Zero Trust architecture certification.

## Pillars

| Pillar | Control in this repo | Production bar |
|---|---|---|
| Identity | `API_TOKEN` plus `X-Workload-Id` and request MAC on `/predict` in production; UI BFF injects all three; anon predict forbidden in prod | IRSA/mTLS in a real account; token never in the browser |
| Workload | Separate frontend/backend images; UID 10001; k8s/Helm drop ALL + read-only root | Kyverno/Gatekeeper still draft; Falco rules are draft |
| Network | nginx publishes the UI only; frontend BFF reaches the API; NetworkPolicy frontend → :8000 and frontend DNS+API egress; DNS egress only unless S3 | S3 gateway VPC endpoint is in Terraform when `cloud=aws` |
| Application | nginx `limit_req` on `/api/predict`; Python limiter uses forwarded client IP only from trusted proxies; 1 MiB streamed upload cap; trusted hosts; security headers | Shared store/WAF when AWS is real |
| Data | No secrets in git; TFLite not committed; audit without pixels | Encrypt volumes/registry in the real cloud account |
| Visibility | JSON predict audit with `X-Request-Id`; `/health` liveness, `/ready` interpreter, `/metrics` up-gauge | Central logs/metrics product still out of scope |
| Automation | `ci-security.yml` SAST/SCA/DAST/join-smoke; `iac.yml` Helm+Terraform; QA pytest | Required checks listed in `branch_protection.md` |
| Governance | Intended use, AI RMF profile, FedRAMP *mapping*, residual-risk template | Signed acceptance outside git before a real ATO path |

## Environment expectations

| Environment | Bar |
|---|---|
| Local train/eval | Secrets hygiene + honest metrics |
| Local Docker demo | `APP_ENV=development`; TLS optional; do not call it production |
| Staging | Fail-closed identity + TLS |
| Production | Fail-closed + TLS + secret-backed token + explicit CORS/hosts |

## Explicit non-goals

- Device posture on developer laptops
- mTLS between nginx and the API (compose still uses Docker DNS HTTP upstream)
- OIDC/SSO (this API uses a workload token, not a human IdP)
