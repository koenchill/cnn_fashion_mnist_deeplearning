# Fashion-MNIST CNN

CNN classifier for [Fashion-MNIST](https://github.com/zalandoresearch/fashion-mnist). A FastAPI UI and a FastAPI TFLite backend sit behind nginx.

Active development is on **`dev`**.

## Current status

| Area | Status |
|------|--------|
| Training notebook | Done — `notebooks/train_cnn.ipynb` |
| Backend API | Done — `backend/app` (`GET /health`, `GET /ready`, `POST /predict`) |
| Frontend UI | Done — `frontend/app` FastAPI + Jinja + BFF (`POST /api/predict`) |
| nginx join | Done — `/` and `/api/` → frontend; BFF calls backend with `API_TOKEN` |
| QA tests | Done — `tests/` unit, contract, security, integration + `.github/workflows/qa.yml` |
| AppSec gates | Done — SAST / SCA / DAST in `.github/workflows/ci-security.yml` |
| Governance | Mapped — NIST AI RMF + selected FedRAMP-like controls (`docs/governance/`) |
| TFLite weights | Not in git — `py -3.11 scripts/export_tflite.py` → `backend/artifacts/model_dynamic_quant.tflite` |
| Docker | Slim serving image (`backend/requirements.txt`); Compose under `infra/docker/` |
| Kubernetes / Helm / Argo CD | Draft — do not apply (`infra/DRAFT.md`) |
| Terraform | Scaffold — cloud-agnostic code + `data/{dev,prod}.tfvars.json` |

**Model results (from the notebook):** optimized CNN **92.94%** test accuracy. Dynamic-range INT8 TFLite **93.02%** at **0.49 MB**. Shirt is the weak class (F1 **78.8%**).

## Folder structure (golden path)

```text
.
├── backend/                      # inference API only
│   ├── app/
│   │   ├── main.py
│   │   ├── core/
│   │   └── services/
│   └── artifacts/                # gitignored .tflite
├── frontend/                     # FastAPI UI only
│   ├── app/
│   │   ├── main.py
│   │   └── core/
│   ├── templates/
│   └── static/
├── notebooks/
│   └── train_cnn.ipynb
├── scripts/                      # local start helpers
├── infra/
│   ├── docker/                   # backend + frontend images, nginx
│   ├── k8s/
│   ├── helm/
│   ├── argocd/
│   ├── sealed-secrets/
│   ├── github/
│   └── terraform/
│       └── data/                 # env values only
├── tests/                        # QA checkpoints (no TensorFlow required)
│   ├── unit/
│   ├── contract/
│   ├── security/
│   └── integration/
├── security/                     # SCA allowlist
├── docs/governance/              # OWASP, Zero Trust, AI RMF, FedRAMP mapping
├── .github/workflows/
│   ├── qa.yml
│   └── ci-security.yml
├── backend/requirements.txt      # serving API (TensorFlow + FastAPI)
├── requirements.txt              # notebook / training extras
├── requirements-test.txt
└── README.md
```

The UI never loads the model. The backend never serves HTML. nginx is the only join: the browser calls `/api/predict`, which is rewritten to the backend `/predict`.

## Prerequisites

- Python **3.10–3.12** for TensorFlow (3.14 cannot install TF; on Windows use `py -3.11`)
- Docker (recommended for nginx)

## Setup

Training extras (keras-tuner, matplotlib, …) stay in the repo-root file. The API image and local serving install only `backend/requirements.txt`.

```bash
py -3.11 -m pip install -r backend/requirements.txt
py -3.11 scripts/export_tflite.py
```

Default export is **3 epochs** of the notebook CNN so a serving artifact exists locally. The published **92.94% / 93.02%** figures are from the 15-epoch notebook run, not this short export. `/predict` returns 500 until the `.tflite` file exists. Weights are gitignored; Compose mounts `backend/artifacts`.

## QA

Checkpoints cover preprocess (28×28 grayscale), API contracts, upload rejection, nginx `/` vs `/api/` split, Docker image boundaries, k8s health probes, and Terraform `data/` vs `.tf` separation. Inference tests mock TFLite so CI does not need the model file or TensorFlow.

```bash
pip install -r requirements-test.txt
pytest
```

## AppSec and governance

Selected controls, not a certification or FedRAMP authorization:

| Control | Where |
|---------|--------|
| SAST (Bandit + Semgrep) | `.github/workflows/ci-security.yml` |
| SCA (pip-audit test/frontend/TF serving, Trivy fs+image CRITICAL, OSV) | `security/sca-allowlist.txt` |
| DAST (OWASP ZAP baseline) | `scripts/start_dast_target.py` |
| OWASP Top 10 | fail-closed CORS/auth, headers, upload bounds, rate limit |
| Zero Trust | production `API_TOKEN`, nginx join, NetworkPolicy draft |
| Prompt injection | closed labels, magic-byte uploads, sanitized filenames (this is not an LLM) |
| NIST AI RMF / FedRAMP mapping | `docs/governance/` |

Production-shaped run:

```bash
set APP_ENV=production
set API_TOKEN=replace-me
set ALLOW_ANON_PREDICT=false
set CORS_ORIGINS=https://yourdomain.com
set TRUSTED_HOSTS=yourdomain.com,api.yourdomain.com
```

Local demo stays `APP_ENV=development` (anonymous `/predict`, localhost CORS). Compose files use that default.

## Local run (no nginx)

Terminal 1 — backend on port 8000:

```bash
py -3.11 -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```

Terminal 2 — frontend on port 8001 (BFF at `/api/predict` injects `API_TOKEN` if set):

```bash
# Windows: start-frontend.bat
set API_BROWSER_BASE=/api
set BACKEND_BASE=http://127.0.0.1:8000
python -m uvicorn frontend.app.main:app --reload --host 127.0.0.1 --port 8001
```

Open http://127.0.0.1:8001

| Service | Method | Path |
|---------|--------|------|
| Frontend | `GET` | `/` UI |
| Frontend | `GET` | `/health` |
| Frontend BFF | `GET` | `/api/health`, `/api/ready` |
| Frontend BFF | `POST` | `/api/predict` (injects `API_TOKEN`) |
| Backend | `GET` | `/health` liveness (file present, no TFLite load) |
| Backend | `GET` | `/ready` readiness (loads interpreter) |
| Backend | `POST` | `/predict` multipart field `file` |

## Docker + nginx (golden path)

```bash
docker compose -f infra/docker/docker-compose.nginx.yml up --build
```

Then open http://localhost

| Public path | Upstream |
|-------------|----------|
| `/` and `/static/` | `fashion-mnist-frontend:8001` |
| `/api/` | frontend BFF → `fashion-mnist-api:8000` (`/api/predict` → `/predict` + token) |

Backend-only (no UI):

```bash
docker compose -f infra/docker/docker-compose.yml up --build
```

## Kubernetes / Helm / Argo CD

**Drafts.** See [infra/DRAFT.md](infra/DRAFT.md). Helm drafts the BFF join (`/` and `/api/` → frontend). Raw `infra/k8s` is still API-only. Example hosts and placeholder secrets. Do not apply until hosts, secrets, and DNS are real. Argo CD automated sync is disabled.

## Terraform

AWS modules exist (VPC, KMS, ECR, EKS, OIDC) but `data/*.tfvars.json` keeps `"cloud": ""` so plan creates no account resources. See [infra/terraform/README.md](infra/terraform/README.md). Do not apply until unique state buckets and real hosts exist.

```bash
cd infra/terraform
terraform init
terraform plan -var-file=data/dev.tfvars.json
```
