# DRAFT: Kubernetes / Helm / Argo CD

These GitOps manifests are **examples**, not a runnable production join.

Do **not** `kubectl apply`, `helm upgrade --install` (except `--dry-run`), or point Argo CD at this repo until all of the following are real:

1. Hostnames replace `yourdomain.com` / `staging.yourdomain.com`
2. Secrets (`API_TOKEN`, TLS, registry pull) are issued and stored outside git
3. The UI join exists in-cluster (frontend + nginx, same contract as `infra/docker/docker-compose.nginx.yml`)

Until then, the chart and raw YAML describe an **API-only** Deployment. Automated Argo CD sync is disabled so a draft cannot prune or self-heal a live cluster.

Local serving uses Docker Compose, not these files.
