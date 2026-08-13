# Fashion-MNIST CNN

CNN classifier for [Fashion-MNIST](https://github.com/zalandoresearch/fashion-mnist). A FastAPI UI (BFF) and a TFLite FastAPI backend sit behind nginx.

Active development is on **`dev`**.

## Current status

| Area | Status |
|------|--------|
| Training notebook | Done — `notebooks/train_cnn.ipynb` |
| Backend API | Done — `GET /health` (liveness), `GET /ready` (loads TFLite), `GET /metrics` (up-gauge), `POST /predict` |
| Frontend UI | Done — Jinja shopper UI + BFF (`/api/health`, `/api/ready`, `/api/predict` injects `API_TOKEN`) |
| nginx join | Done — `/` and `/api/` → frontend; frontend calls the backend |
| QA tests | Done — `tests/` + `.github/workflows/qa.yml` |
| AppSec gates | Done — SAST / SCA / DAST / join-smoke in `.github/workflows/ci-security.yml` |
| IaC gates | Done — Helm lint + Terraform plan in `.github/workflows/iac.yml` |
| Governance | Mapped — NIST AI RMF + selected FedRAMP-like controls (`docs/governance/`) |
| TFLite weights | Not in git — `py -3.11 scripts/export_tflite.py` → `backend/artifacts/` |
| Docker | Slim serving image (`tflite-runtime`); nginx/certbot pinned by digest |
| Kubernetes / Helm / Argo CD | Draft BFF join + optional S3/IRSA model pull (`infra/DRAFT.md`) |
| Terraform | Scaffold — `"cloud": ""` so plan is outputs-only |

**Model results (from the notebook):** optimized CNN **92.94%** test accuracy. Dynamic-range INT8 TFLite **93.02%** at **0.49 MB**. Shirt is the weak class (F1 **78.8%**).

## Folder structure (golden path)

```text
.
├── backend/                      # TFLite inference API (no HTML)
│   ├── app/
│   └── artifacts/                # gitignored .tflite
├── frontend/                     # UI + BFF (no model)
│   ├── app/                      # includes bff.py
│   ├── templates/
│   └── static/
├── notebooks/train_cnn.ipynb
├── scripts/                      # export, local start, DAST, SCA/OSV gates
├── infra/
│   ├── docker/                   # images, nginx, TLS, CI smoke override
│   ├── k8s/                      # DRAFT: API + frontend BFF join
│   ├── helm/                     # DRAFT chart (S3/IRSA when enabled)
│   ├── argocd/
│   ├── sealed-secrets/           # API_TOKEN examples
│   ├── kyverno/                  # DRAFT admission policies
│   ├── falco/                    # DRAFT runtime rules
│   ├── github/                   # inactive Helm/cosign drafts
│   └── terraform/data/           # env values only
├── tests/
├── security/sca-allowlist.txt
├── docs/governance/
├── .github/workflows/
│   ├── qa.yml
│   ├── ci-security.yml
│   └── iac.yml
├── backend/requirements.txt      # serving (tflite-runtime + FastAPI)
├── frontend/requirements.txt     # UI + BFF (no TFLite)
├── requirements.txt              # notebook / training (TensorFlow)
└── requirements-test.txt
```

The UI never loads the model. The backend never serves HTML. The browser calls same-origin `/api/predict`; the frontend BFF forwards to the API and injects `API_TOKEN`. nginx only publishes the UI. Compose development sets `TRUSTED_HOSTS` to include `fashion-mnist-api` so the BFF `Host` header is accepted.

## Prerequisites

- Python **3.10–3.12** to **export** TFLite (`py -3.11` on Windows). TensorFlow does not install on 3.14.
- Serving can use `tflite-runtime` (API image) without full TensorFlow.
- Docker for the nginx golden path.

## Setup

Training extras stay in the repo-root file. The API image installs only `backend/requirements.txt`.

```bash
py -3.11 -m pip install -r requirements.txt
py -3.11 scripts/export_tflite.py
```

Default export is **3 epochs** so a serving artifact exists locally. The published **92.94% / 93.02%** figures are from the 15-epoch notebook run. `/ready` and `/predict` fail until the `.tflite` file exists. Compose mounts `backend/artifacts`.

Local API without the image:

```bash
py -3.11 -m pip install -r backend/requirements.txt
```

(`tflite-runtime` wheels target 3.10–3.12.)

## QA

Checkpoints cover preprocess, API `/health` vs `/ready`, BFF token injection, upload rejection, nginx `/` vs `/api/`, digest-pinned images, Helm S3/IRSA templates, and Terraform `data/` vs `.tf`. Inference tests mock TFLite so pytest does not need the model file.

```bash
pip install -r requirements-test.txt
pytest
```

## AppSec and governance

Selected controls, not a certification or FedRAMP authorization:

| Control | Where |
|---------|--------|
| SAST (Bandit + Semgrep) | `.github/workflows/ci-security.yml` job `sast` |
| SCA (pip-audit test/frontend/TFLite serving, Trivy fs + API/frontend images CRITICAL) | `security/sca-allowlist.txt` |
| OSV HIGH/CRITICAL | Serving, frontend, and test requirement files (`scripts/check_osv_severity.py`); not the root TensorFlow extras |
| DAST | Anon API, token-required API, nginx join (`join-smoke`) |
| Join smoke | `curl /` and `/api/health` via compose override |
| IaC | `.github/workflows/iac.yml` (Helm lint, Terraform plan) |
| Dependabot | pip + GitHub Actions (PRs only; no deploy) |
| OWASP Top 10 | fail-closed CORS/auth, BFF, headers, upload bounds, rate limit |
| Zero Trust | production `API_TOKEN` on the API; browser never holds it |
| NIST AI RMF / FedRAMP mapping | `docs/governance/` |

Production-shaped API:

```bash
set APP_ENV=production
set API_TOKEN=replace-me
set ALLOW_ANON_PREDICT=false
set CORS_ORIGINS=https://yourdomain.com
set TRUSTED_HOSTS=yourdomain.com,api.yourdomain.com
set EXPECTED_WORKLOAD_ID=fashion-mnist-frontend
```

`TRUSTED_HOSTS` must include every `Host` the API sees. The BFF uses the hostname from `BACKEND_BASE` (Compose: `fashion-mnist-api`; raw k8s draft: `fashion-mnist-service`). Omit that name and `/api/health` returns **400**.

Production also requires a short-lived request MAC (`X-Request-Ts` + `X-Request-Mac`) unless you set `REQUIRE_REQUEST_MAC=false` (DAST only). The BFF attaches the MAC from `API_TOKEN`. Replayed MACs are rejected. Rate limiting uses `X-Forwarded-For` only when the peer is in `TRUSTED_PROXY_CIDRS`. Responses include `X-Request-Id`. Both apps expose `GET /metrics` as an up-gauge only.

Put the same `API_TOKEN` on the frontend so the BFF can inject it, plus `WORKLOAD_ID=fashion-mnist-frontend`. Local demo stays `APP_ENV=development` (anonymous `/predict`). Compose uses that default.

`WORKERS` is honored by `infra/docker/entrypoint-api.sh` (each worker loads TFLite; keep it 1–2).

## Local run (no nginx)

Terminal 1 — backend on port 8000:

```bash
py -3.11 -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```

Terminal 2 — frontend on port 8001:

```bash
# Windows: scripts/start_frontend.bat
set API_BROWSER_BASE=/api
set BACKEND_BASE=http://127.0.0.1:8000
python -m uvicorn frontend.app.main:app --reload --host 127.0.0.1 --port 8001
```

Open http://127.0.0.1:8001

| Service | Method | Path |
|---------|--------|------|
| Frontend | `GET` | `/` UI |
| Frontend | `GET` | `/health`, `/metrics` |
| Frontend BFF | `GET` | `/api/health`, `/api/ready` |
| Frontend BFF | `POST` | `/api/predict` (injects `API_TOKEN`) |
| Backend | `GET` | `/health` liveness (`{"status":"healthy"}`) |
| Backend | `GET` | `/ready` readiness (`{"status":"ready"}`, loads interpreter) |
| Backend | `GET` | `/metrics` up-gauge (`fashion_mnist_up 1`) |
| Backend | `POST` | `/predict` multipart field `file` |

## Docker + nginx (golden path)

```bash
docker compose -f infra/docker/docker-compose.nginx.yml up --build
```

Then open http://localhost

| Public path | Upstream |
|-------------|----------|
| `/` and `/static/` | `fashion-mnist-frontend:8001` |
| `/api/` | frontend BFF → `fashion-mnist-api:8000` |

Compose waits on backend **`/ready`** (model must be exported). CI join-smoke uses `docker-compose.ci-smoke.yml` so `/health` is enough without a `.tflite` in git. `docker-compose.nginx.yml` is **development** (anonymous `/predict`). Production-shaped compose:

```bash
set API_TOKEN=replace-me
set CORS_ORIGINS=https://yourdomain.com
set TRUSTED_HOSTS=yourdomain.com,fashion-mnist-api
docker compose -f infra/docker/docker-compose.prod.yml up --build
```

Optional frontend→backend mTLS (lab certs, not production PKI):

```bash
bash infra/docker/gen_mtls_certs.sh
docker compose -f infra/docker/docker-compose.prod.yml -f infra/docker/docker-compose.mtls.yml up --build
```

Backend-only (no UI):

```bash
docker compose -f infra/docker/docker-compose.yml up --build
```

## Kubernetes / Helm / Argo CD

**Drafts.** See [infra/DRAFT.md](infra/DRAFT.md). Account-gated leftovers: [remaining work](docs/governance/remaining_work.md). Raw `infra/k8s` is production-shaped (fail-closed, non-root, mandatory `API_TOKEN`, restricted namespace PSS, frontend NetworkPolicy). Helm default values stay development for CI lint; `values-production.yaml` is fail-closed. Staging/prod values can set `model.fetchFromS3: true` plus an IRSA annotation so an init container copies the gitignored `.tflite` from the Terraform models bucket. Falco rules and Kyverno stay draft. Do not apply until hosts, secrets, unique bucket names, and DNS are real. Argo CD automated sync is off.

## Terraform

AWS modules exist but `data/*.tfvars.json` keeps `"cloud": ""`, so plan creates no account resources. CI runs `terraform plan -var-file="data/dev.tfvars.json"` in `iac.yml`. See [infra/terraform/README.md](infra/terraform/README.md).

```bash
cd infra/terraform
terraform init
terraform plan -var-file="data/dev.tfvars.json"
```
