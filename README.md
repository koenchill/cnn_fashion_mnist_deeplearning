# Fashion-MNIST CNN

CNN classifier for [Fashion-MNIST](https://github.com/zalandoresearch/fashion-mnist), served as a FastAPI + TFLite API.

The Colab notebook trained an optimized CNN to **92.94%** test accuracy. Dynamic-range INT8 quantization reached **93.02%** at **0.49 MB**. Shirt remains the hard class (F1 **78.8%**).

## Folder structure (golden path)

```text
.
├── backend/                 # Python API
│   ├── app/
│   │   ├── main.py          # FastAPI entrypoint
│   │   ├── core/            # paths and class names
│   │   └── services/        # TFLite preprocess + predict
│   └── artifacts/           # exported .tflite weights (gitignored)
├── notebooks/               # training, eval, quantization
├── scripts/                 # local run helpers
├── infra/                   # Docker, K8s, Helm, Argo CD, Terraform placeholder
├── requirements.txt
└── README.md
```

## Prerequisites

- Python 3.10+
- TensorFlow (for TFLite inference and the training notebook)

## Setup

From the repo root:

```bash
pip install -r requirements.txt
```

Export `backend/artifacts/model_dynamic_quant.tflite` by running `notebooks/train_cnn.ipynb` through the quantization cells.

## Run the API

```bash
python -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```

On Windows:

```bat
start-api.bat
```

- `GET /health`
- `POST /predict` with an image file field named `file`

## Docker

```bash
docker compose -f infra/docker/docker-compose.yml up --build
```

The image expects the TFLite model at `backend/artifacts/model_dynamic_quant.tflite`. Kubernetes, Helm, Argo CD, and a Terraform placeholder live under `infra/`. See `infra/README.md`.
