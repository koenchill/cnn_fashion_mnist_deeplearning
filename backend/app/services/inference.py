"""TFLite image preprocessing and prediction."""

from __future__ import annotations

import io

import numpy as np
from PIL import Image

from backend.app.core.config import CLASS_NAMES, MODEL_PATH

_interpreter = None
_input_details = None
_output_details = None


def reset_interpreter() -> None:
    """Clear the cached TFLite interpreter (used by tests)."""
    global _interpreter, _input_details, _output_details
    _interpreter = None
    _input_details = None
    _output_details = None


def get_interpreter():
    """Load the quantized TFLite model on first use."""
    global _interpreter, _input_details, _output_details
    if _interpreter is None:
        import tensorflow as tf

        if not MODEL_PATH.exists():
            raise FileNotFoundError(
                f"Model missing at {MODEL_PATH}. "
                "Export it from notebooks/train_cnn.ipynb into backend/artifacts/."
            )
        _interpreter = tf.lite.Interpreter(model_path=str(MODEL_PATH))
        _interpreter.allocate_tensors()
        _input_details = _interpreter.get_input_details()
        _output_details = _interpreter.get_output_details()
    return _interpreter, _input_details, _output_details


def preprocess_image(file_bytes: bytes) -> np.ndarray:
    """Resize to 28x28 grayscale and normalize to [0, 1]."""
    image = Image.open(io.BytesIO(file_bytes)).convert("L")
    image = image.resize((28, 28))
    img_array = np.array(image, dtype=np.float32) / 255.0
    return np.expand_dims(img_array, axis=(0, -1))


def predict_bytes(file_bytes: bytes) -> dict:
    input_tensor = preprocess_image(file_bytes)
    interpreter, input_details, output_details = get_interpreter()
    interpreter.set_tensor(input_details[0]["index"], input_tensor)
    interpreter.invoke()
    output_data = interpreter.get_tensor(output_details[0]["index"])
    class_id = int(np.argmax(output_data[0]))
    confidence = float(output_data[0][class_id])
    return {
        "prediction": CLASS_NAMES[class_id],
        "class_id": class_id,
        "confidence": round(confidence, 4),
    }
