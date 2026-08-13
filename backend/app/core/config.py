"""Shared paths and class labels."""

from __future__ import annotations

from pathlib import Path

# backend/app/core/config.py -> repo root is parents[3]
ROOT = Path(__file__).resolve().parents[3]
ARTIFACTS_DIR = ROOT / "backend" / "artifacts"
MODEL_PATH = ARTIFACTS_DIR / "model_dynamic_quant.tflite"

CLASS_NAMES = [
    "T-shirt/top",
    "Trouser",
    "Pullover",
    "Dress",
    "Coat",
    "Sandal",
    "Shirt",
    "Sneaker",
    "Bag",
    "Ankle boot",
]
