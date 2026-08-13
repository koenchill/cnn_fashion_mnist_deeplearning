# Infrastructure

Configs recovered from the original Colab notebook (cells 22–81), filed as real Docker / Kubernetes / Helm / Argo CD files instead of Python cells. Terraform is cloud-agnostic: code in `.tf` files, environment values in `terraform/data/`.

These manifests still use example hosts (`yourdomain.com`) and placeholder secrets. Review before applying to a cluster.

```text
infra/
├── docker/              # image, compose, nginx, TLS/certbot
├── k8s/                 # raw Deployment, Service, Ingress, HPA
├── helm/                # fashion-mnist-chart + env values
├── argocd/              # Application + AppProject
├── sealed-secrets/      # kubeseal controller extras
├── github/              # Helm CI workflow drafts
└── terraform/           # cloud-agnostic IaC; env data in terraform/data/
```

## Docker

Backend only:

```bash
docker compose -f infra/docker/docker-compose.yml up --build
```

Frontend + backend behind nginx (`/` → UI, `/api/` → API):

```bash
docker compose -f infra/docker/docker-compose.nginx.yml up --build
```

TLS + Certbot: `infra/docker/docker-compose.tls.yml`

Command cheatsheets from the notebook are in each subfolder as `commands.sh`.

## Kubernetes

```bash
kubectl apply -f infra/k8s/deployment.yaml
kubectl apply -f infra/k8s/hpa.yaml
```

## Helm

```bash
helm lint infra/helm/fashion-mnist-chart
helm upgrade --install fashion-mnist-staging infra/helm/fashion-mnist-chart \
  -f infra/helm/values-staging.yaml -n staging --create-namespace --dry-run
```

## Argo CD

Apply `infra/argocd/appproject-production.yaml`, then the staging/production Applications. Source repo is `koenchill/cnn_fashion_mnist_deeplearning`, path `infra/helm/fashion-mnist-chart`.

## Terraform

Cloud-agnostic code in `infra/terraform/*.tf`. Environment values in `infra/terraform/data/{dev,prod}.tfvars.json`.

```bash
cd infra/terraform
terraform init
terraform plan -var-file=data/dev.tfvars.json
```

See `infra/terraform/README.md`.
