"""Unit: Fashion-MNIST class contract and path layout."""

from __future__ import annotations

from backend.app.core.config import ARTIFACTS_DIR, CLASS_NAMES, MODEL_PATH, ROOT


FASHION_MNIST_CLASSES = [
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


def test_class_names_match_fashion_mnist_order():
    assert CLASS_NAMES == FASHION_MNIST_CLASSES
    assert len(CLASS_NAMES) == 10
    assert len(set(CLASS_NAMES)) == 10


def test_model_path_is_under_backend_artifacts():
    assert ARTIFACTS_DIR == ROOT / "backend" / "artifacts"
    assert MODEL_PATH == ARTIFACTS_DIR / "model_dynamic_quant.tflite"
    assert MODEL_PATH.name.endswith(".tflite")
