# Fashion-MNIST CNN

CNN classifier for [Fashion-MNIST](https://github.com/zalandoresearch/fashion-mnist), served as a FastAPI + TFLite API.

Active development is on **`dev`**. `main` still has the original single-notebook layout.

## Current status

| Area | Status |
|------|--------|
| Training notebook | Done — `notebooks/train_cnn.ipynb` (Colab outputs kept) |
| FastAPI serving | Done — `backend/app` (`GET /health`, `POST /predict`) |
| TFLite weights | Not in git — export `backend/artifacts/model_dynamic_quant.tflite` from the notebook |
| Docker | Draft — image + compose under `infra/docker/` |
| Kubernetes / Helm / Argo CD | Draft — example hosts (`yourdomain.com`), placeholder secrets |
| Terraform | Scaffold only — cloud-agnostic code + `data/{dev,prod}.tfvars.json`; no provider or resources yet |

**Model results (from the notebook):** optimized CNN **92.94%** test accuracy. Dynamic-range INT8 TFLite **93.02%** at **0.49 MB**. Shirt is the weak class (F1 **78.8%**).

## Folder structure (golden path)

```text
.
├── backend/                      # FastAPI + TFLite inference
│   ├── app/
│   │   ├── main.py
│   │   ├── core/                 # paths, class names
│   │   └── services/             # preprocess + predict
│   └── artifacts/                # gitignored .tflite export
├── notebooks/
│   └── train_cnn.ipynb           # train, eval, quantize
├── scripts/
│   └── start_api.bat
├── infra/
│   ├── docker/                   # Dockerfile, compose, nginx, TLS
│   ├── k8s/                      # raw Deployment / HPA
│   ├── helm/                     # chart + staging/prod values
│   ├── argocd/                   # Application + AppProject
│   ├── sealed-secrets/           # kubeseal extras
│   ├── github/                   # Helm CI workflow drafts
│   └── terraform/
│       ├── data/                 # env values only (dev/prod)
│       ├── main.tf
│       ├── variables.tf
│       ├── provider.tf           # cloud slot — unset
│       ├── output.tf
│       └── versions.tf
├── requirements.txt
└── README.md
```

Environment data stays in `infra/terraform/data/`. Terraform code stays in the `.tf` files so a later AWS / GCP / Azure choice does not fork the stack.

## Prerequisites

- Python 3.10+
- TensorFlow (notebook + TFLite interpreter)
- Docker (optional)
- Terraform >= 1.5 (optional; plan only until a cloud is chosen)

## Setup

From the repo root:

```bash
pip install -r requirements.txt
```

Run `notebooks/train_cnn.ipynb` through quantization so `backend/artifacts/model_dynamic_quant.tflite` exists. The API returns 500 from `/predict` until that file is present.

## Run the API

```bash
python -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```

On Windows: `start-api.bat`

| Method | Path | Notes |
|--------|------|--------|
| `GET` | `/health` | Reports whether the `.tflite` file is on disk |
| `POST` | `/predict` | Multipart field `file` — grayscale image, resized to 28×28 |

## Docker

```bash
docker compose -f infra/docker/docker-compose.yml up --build
```

Nginx and TLS compose files are in the same folder. See [infra/README.md](infra/README.md).

## Kubernetes / Helm / Argo CD

Manifests are under `infra/k8s`, `infra/helm`, and `infra/argocd`. They are not production-ready: replace `yourdomain.com`, generate real SealedSecrets, and do not apply blindly.

## Terraform

Code is cloud-agnostic. Fill `cloud` / `region` in the env files when a platform is chosen.

```bash
cd infra/terraform
terraform init
terraform plan -var-file=data/dev.tfvars.json
terraform plan -var-file=data/prod.tfvars.json
```

Do not `apply` until `provider.tf` has a live provider and `main.tf` defines resources. Details: [infra/terraform/README.md](infra/terraform/README.md).
