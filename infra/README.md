# Infrastructure

Configs recovered from the original Colab notebook (cells 22–81), filed as real Docker / Kubernetes / Helm / Argo CD files instead of Python cells. Terraform is a placeholder only.

These manifests still use example hosts (`yourdomain.com`) and placeholder secrets. Review before applying to a cluster.

```text
infra/
├── docker/              # image, compose, nginx, TLS/certbot
├── k8s/                 # raw Deployment, Service, Ingress, HPA
├── helm/                # fashion-mnist-chart + env values
├── argocd/              # Application + AppProject
├── sealed-secrets/      # kubeseal controller extras
├── github/              # Helm CI workflow drafts
└── terraform/           # placeholder (no resources yet)
```

## Docker

From the repo root:

```bash
docker compose -f infra/docker/docker-compose.yml up --build
```

Nginx proxy: `infra/docker/docker-compose.nginx.yml`  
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

See `infra/terraform/README.md`. No providers or resources are configured yet.
