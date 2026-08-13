# OWASP Top 10 mapping (2021)

Controls in this repo. This is a mapping, not a penetration-test report or certification.

| Item | Risk | Control in this project |
|---|---|---|
| A01 Broken Access Control | Anonymous predict, open CORS | Production requires `API_TOKEN` on the API; the UI BFF injects it so the browser never holds the secret; CORS is an explicit origin list; `/health` and `/ready` stay public for probes |
| A02 Cryptographic Failures | Cleartext, secrets in git | TLS nginx config (`nginx.tls.conf`); `.env` gitignored; no long-lived cloud keys in Terraform scaffold |
| A03 Injection | File/markup/template injection | Magic-byte + content-type allow-list; markup rejection; Jinja autoescape; closed class labels |
| A04 Insecure Design | Public ML API abuse | Intended use, fail-closed settings, upload cap, rate limit, prompt/output policy |
| A05 Security Misconfiguration | Missing headers, verbose errors, open docs | Security headers, `server_tokens off`, production hides OpenAPI, trusted hosts |
| A06 Vulnerable Components | Dependency CVEs | pip-audit (test, frontend, TFLite serving), Trivy fs + API/frontend images CRITICAL, OSV HIGH/CRITICAL gate, CycloneDX SBOM |
| A07 Identification and Auth Failures | Missing/weak auth | `hmac.compare_digest` on API token and request MAC; rate limit on `/predict` |
| A08 Software and Data Integrity | Supply-chain drift | Pin GitHub Actions by SHA; SCA gates; model file not in git |
| A09 Security Logging Failures | Pixel/secret leakage | JSON predict audit logs client, size, sanitized filename, class id, and request id — not pixels or tokens |
| A10 SSRF | User-controlled URL fetch | API accepts multipart image bytes only; no URL/fetch parameter |

Frontend CSP and nginx headers repeat A05 in depth. Local `start_frontend.bat` uses the BFF (`API_BROWSER_BASE=/api`, `BACKEND_BASE=http://127.0.0.1:8000`). nginx same-origin is the golden-path join.
