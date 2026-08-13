# DRAFT: Kubernetes / Helm / Argo CD

These GitOps manifests are **examples**, not a runnable production join.

Do **not** `kubectl apply`, `helm upgrade --install` (except `--dry-run`), or point Argo CD at this repo until all of the following are real:

1. Hostnames replace `yourdomain.com` / `staging.yourdomain.com`
2. Secrets (`API_TOKEN`, TLS, registry pull) are issued and stored outside git
3. DNS points at the cluster ingress

The Helm chart drafts the same join as compose: `/` and `/api/` → frontend BFF, which calls the backend with `API_TOKEN`. Raw `infra/k8s/deployment.yaml` is still API-only. Automated Argo CD sync is disabled.

Local serving uses Docker Compose, not these files.
