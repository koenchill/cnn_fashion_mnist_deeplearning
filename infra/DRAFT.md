# DRAFT: Kubernetes / Helm / Argo CD

These GitOps manifests are **examples**, not a runnable production join.

Do **not** `kubectl apply`, `helm upgrade --install` (except `--dry-run`), or point Argo CD at this repo until all of the following are real:

1. Hostnames replace `yourdomain.com` / `staging.yourdomain.com`
2. Secrets (`API_TOKEN`, TLS, registry pull) are issued and stored outside git
3. DNS points at the cluster ingress

The Helm chart and raw `infra/k8s` draft the same join as compose: `/` and `/api/` → frontend BFF, which calls the backend with `API_TOKEN`. Raw k8s is **production-shaped** (fail-closed env, mandatory token, non-root). Helm default `values.yaml` stays development so `helm template` in CI does not need a secret. `values-production.yaml` is fail-closed and sets `API_TOKEN` `optional: false`.

Staging/prod Helm values can set `model.fetchFromS3` and an IRSA role annotation so an init container copies `models/model_dynamic_quant.tflite` from the Terraform S3 bucket. The API ServiceAccount mounts a token only when S3 fetch is on. Production-shaped API also requires `EXPECTED_WORKLOAD_ID` and a request MAC; the BFF sends `X-Workload-Id`, `X-Request-Ts`, and `X-Request-Mac`. That is service identity on top of the shared token, not IRSA. IRSA remains the S3 model-pull path. Frontend→backend mTLS is an opt-in compose overlay (`docker-compose.mtls.yml`) and a Helm `mtls.enabled` flag; generate lab certs with `infra/docker/gen_mtls_certs.sh`. Do not commit private keys. Automated Argo CD sync is disabled.

Kyverno examples live in `infra/kyverno/` (Audit by default; Enforce is a separate draft). Falco examples live in `infra/falco/` (do not load until reviewed). Cosign signing is an inactive draft in `infra/github/workflows/image-sign.yml`. The S3 init image is digest-pinned. CI already emits CycloneDX SBOMs. `infra/k8s/namespace.yaml` labels the example namespace for restricted Pod Security Standards. Default-deny NetworkPolicy, ResourceQuota/LimitRange, PodDisruptionBudgets, PriorityClass, and ServiceMonitor drafts live in `infra/k8s/` and the Helm chart. Deployments include startup probes, topology spread, and preStop. Frontend ingress is limited to the `ingress-nginx` namespace. OpenSSF Scorecard is an inactive draft in `infra/github/workflows/scorecard.yml`. Account-gated leftovers are listed in `docs/governance/remaining_work.md`.

Local serving uses Docker Compose, not these files. `docker-compose.nginx.yml` is the local/CI golden path. `docker-compose.prod.yml` is the production-shaped compose and requires `API_TOKEN`, `CORS_ORIGINS`, and `TRUSTED_HOSTS`.
