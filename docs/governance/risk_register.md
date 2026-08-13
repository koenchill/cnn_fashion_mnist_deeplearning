# Risk register (selected)

| ID | Risk | Treatment | Residual | Expiry |
|---|---|---|---|---|
| AI-01 | Shirt misclassification / overclaimed accuracy | Disclose in intended use and README; no safety-critical use | Medium | 2026-11-01 |
| AI-02 | OOD images still labeled as a garment | Closed 10-class output; no “unknown” class | Medium | 2026-11-01 |
| AI-03 | Adversarial pixels change the label | Input bounds only; no adversarial training | Medium | 2026-11-01 |
| CYB-01 | Unauthenticated public `/predict` | Fail-closed Python + production-shaped raw k8s/Helm/prod compose; local nginx compose stays demo | Low if prod manifests are used | 2026-11-01 |
| CYB-02 | Dependency CVEs (runtime image) | CI pip-audit + Trivy on `tflite-runtime` serving stack; Trivy CRITICAL on API and frontend images; OSV HIGH/CRITICAL gate; CycloneDX SBOM | Medium | 2026-11-01 |
| CYB-03 | Compose nginx uses HTTP upstream | Network isolation on Docker bridge; TLS at edge; prod compose uses TLS nginx | Low for lab | 2026-11-01 |
| CYB-04 | Container runs as root | UID 10001 in images; k8s/Helm securityContext drop ALL, read-only root | Low | 2026-11-01 |
| CYB-05 | In-process rate limit is per worker | nginx `limit_req` on `/api/predict`; ingress limit-rps; Python limiter keys forwarded client IP only from trusted proxies | Medium until a shared store/WAF | 2026-11-01 |
| CYB-06 | Shared static API_TOKEN | BFF injects token, `X-Workload-Id`, and a short-lived request MAC; replayed MACs are rejected in-process; IRSA for S3 only; mTLS is opt-in lab overlay | Medium until a real IdP | 2026-11-01 |
| CYB-07 | Missing request correlation | `X-Request-Id` on API, BFF, and nginx; JSON predict audit includes it | Low | 2026-11-01 |
| CYB-08 | Single-node replica pile-up / slow ready | startupProbe + topology spread + preStop; BFF rate limit on `/api/predict` | Medium until a real cluster | 2026-11-01 |
| GOV-01 | Readers infer FedRAMP/NIST certification | Explicit non-claims + tests | Low | 2026-11-01 |
| GOV-02 | Further hardening needs a live account | Listed in `remaining_work.md`; residual acceptance is a template only | Medium until AWS is real | 2026-11-01 |
