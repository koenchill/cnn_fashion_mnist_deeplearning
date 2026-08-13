# Infrastructure

Configs recovered from the original Colab notebook (cells 22–81), filed as real Docker / Kubernetes / Helm / Argo CD files instead of Python cells. Terraform is cloud-agnostic: code in `.tf` files, environment values in `terraform/data/`.

**Helm / Kubernetes / Argo CD are drafts.** See [DRAFT.md](DRAFT.md). Do not apply them until hosts, secrets, and DNS are real. They still use example hosts (`yourdomain.com`) and placeholder secrets. Helm and raw `k8s/` draft the frontend BFF join.

```text
infra/
├── docker/              # image, compose, nginx, TLS/certbot
├── k8s/                 # DRAFT raw API + frontend BFF join + quota/PDB
├── helm/                # DRAFT chart; S3/IRSA model pull when enabled
├── argocd/              # DRAFT Application + AppProject
├── sealed-secrets/      # kubeseal extras (`API_TOKEN`)
├── kyverno/             # DRAFT admission policies (Audit)
├── falco/               # DRAFT runtime rules
├── github/              # inactive Helm/cosign drafts (live lint is `.github/workflows/iac.yml`)
└── terraform/           # cloud-agnostic IaC; env data in terraform/data/
```

## Docker

The backend image installs **serving** packages only (`tflite-runtime` in `backend/requirements.txt`). Training extras (`tensorflow`, keras-tuner, matplotlib, kagglehub, seaborn) stay in the repo-root `requirements.txt` and are not copied into the API image.

Export `backend/artifacts/model_dynamic_quant.tflite` first (`py -3.11 scripts/export_tflite.py`). Compose mounts that directory read-only. The API process honors `WORKERS` via `entrypoint-api.sh`. nginx and certbot images are pinned by digest.

Backend only:

```bash
docker compose -f infra/docker/docker-compose.yml up --build
```

Frontend BFF + backend behind nginx (`/` and `/api/` → UI; UI calls the API). **Development only:**

```bash
docker compose -f infra/docker/docker-compose.nginx.yml up --build
```

Compose waits on backend `/ready` (interpreter loaded). CI join-smoke uses `docker-compose.ci-smoke.yml` (`/health` only, port 8080).

Production-shaped compose (required `API_TOKEN`, `CORS_ORIGINS`, `TRUSTED_HOSTS`, TLS nginx):

```bash
docker compose -f infra/docker/docker-compose.prod.yml up --build
```

TLS + Certbot lab file: `infra/docker/docker-compose.tls.yml`

Command cheatsheets from the notebook are in each subfolder as `commands.sh`.

## Kubernetes (draft)

Do not apply. Dry-run only, and only after reading [DRAFT.md](DRAFT.md).

```bash
kubectl apply --dry-run=client -f infra/k8s/deployment.yaml
```

## Helm (draft)

Lint and `--dry-run` are fine. Do not install into a cluster.

```bash
helm lint infra/helm/fashion-mnist-chart
helm upgrade --install fashion-mnist-staging infra/helm/fashion-mnist-chart \
  -f infra/helm/values-staging.yaml -n staging --create-namespace --dry-run
```

## Argo CD (draft)

Do not apply `infra/argocd/*.yaml`. Automated sync is disabled. Source repo is `koenchill/cnn_fashion_mnist_deeplearning`, path `infra/helm/fashion-mnist-chart`.

## Terraform

Cloud-agnostic root plus AWS modules (VPC, KMS, ECR ×2, EKS, GitHub OIDC). `data/*.tfvars.json` keeps `"cloud": ""` so `plan` creates nothing until you opt in. See [terraform/README.md](terraform/README.md). Do not apply until unique state buckets, an account, and real hosts exist.

CI runs Helm lint and this plan in `.github/workflows/iac.yml`. On PowerShell, quote the var-file path.

```bash
cd infra/terraform
terraform init
terraform plan -var-file="data/dev.tfvars.json"
```
