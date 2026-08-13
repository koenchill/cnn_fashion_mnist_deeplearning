# Zero Trust target mapping

Mapped to identity, workload, network, application, data, visibility, and governance. Local Docker is a subset. This is **not** a Zero Trust architecture certification.

## Pillars

| Pillar | Control in this repo | Production bar |
|---|---|---|
| Identity | `API_TOKEN` on `/predict` when `APP_ENV=production`; anon predict forbidden in prod | Token from a secret, never in git |
| Workload | Separate frontend/backend images; backend port not published in nginx compose | Non-root/PSS still draft on k8s |
| Network | nginx is the only public join; `infra/k8s/networkpolicy.yaml` default-deny style | Tighten egress and namespace selectors before apply |
| Application | Rate limit, 1 MiB upload cap, trusted hosts, security headers | Same plus WAF/ingress as needed |
| Data | No secrets in git; TFLite not committed; audit without pixels | Encrypt volumes/registry in the real cloud account |
| Visibility | Structured predict audit; `/health` for probes | Central logs/metrics still out of scope |
| Automation | `ci-security.yml` SAST/SCA/DAST; QA pytest | Branch protection should require `sast`, `sca`, `dast` |
| Governance | Intended use, AI RMF profile, FedRAMP *mapping* | Signed residual-risk acceptance before a real ATO path |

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
