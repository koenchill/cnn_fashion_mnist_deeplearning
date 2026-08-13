"""TFLite image preprocessing and prediction."""

from __future__ import annotations

import io

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

from backend.app.core.config import CLASS_NAMES, MODEL_PATH
from backend.app.core.errors import InferenceError, InvalidImageError, ModelUnavailableError
from backend.app.core.prompt_policy import closed_label_result

_interpreter = None
_input_details = None
_output_details = None
_MAX_PIXELS = 20_000_000


def reset_interpreter() -> None:
    """Clear the cached TFLite interpreter (used by tests)."""
    global _interpreter, _input_details, _output_details
    _interpreter = None
    _input_details = None
    _output_details = None


def _interpreter_class():
    """Prefer the slim TFLite runtime; fall back to full TensorFlow if present."""
    try:
        from tflite_runtime.interpreter import Interpreter

        return Interpreter
    except ModuleNotFoundError:
        pass
    try:
        from ai_edge_litert.interpreter import Interpreter

        return Interpreter
    except ModuleNotFoundError:
        pass
    try:
        import tensorflow as tf

        return tf.lite.Interpreter
    except ModuleNotFoundError as exc:
        raise ModelUnavailableError(
            "A TFLite runtime is required. Install tflite-runtime "
            "(serving image) or TensorFlow (local export/notebook)."
        ) from exc


def get_interpreter():
    """Load the quantized TFLite model on first use."""
    global _interpreter, _input_details, _output_details
    if _interpreter is None:
        interpreter_cls = _interpreter_class()

        try:
            model_present = MODEL_PATH.exists()
        except OSError as exc:
            raise ModelUnavailableError("Failed to access TFLite model file.") from exc
        if not model_present:
            raise ModelUnavailableError(
                f"Model missing at {MODEL_PATH}. "
                "Export it with: py -3.11 scripts/export_tflite.py "
                "(TensorFlow needs Python 3.10–3.12)."
            )
        try:
            _interpreter = interpreter_cls(model_path=str(MODEL_PATH))
            _interpreter.allocate_tensors()
            _input_details = _interpreter.get_input_details()
            _output_details = _interpreter.get_output_details()
        except (OSError, ValueError, RuntimeError, TypeError) as exc:
            reset_interpreter()
            raise ModelUnavailableError("Failed to load TFLite interpreter.") from exc
    return _interpreter, _input_details, _output_details


def preprocess_image(file_bytes: bytes) -> np.ndarray:
    """Resize to 28x28 grayscale and normalize to [0, 1]. EXIF is not trusted."""
    try:
        image = Image.open(io.BytesIO(file_bytes))
        image.load()
        width, height = image.size
        if width <= 0 or height <= 0:
            raise InvalidImageError("Empty image")
        if width * height > _MAX_PIXELS:
            raise InvalidImageError("Image too large")
        image = ImageOps.exif_transpose(image)
        image = image.convert("L")
        info = getattr(image, "info", None)
        if isinstance(info, dict):
            info.clear()
        image = image.resize((28, 28))
        img_array = np.array(image, dtype=np.float32) / 255.0
        tensor = np.expand_dims(img_array, axis=(0, -1))
    except InvalidImageError:
        raise
    except Image.DecompressionBombError as exc:
        raise InvalidImageError("Image too large") from exc
    except (UnidentifiedImageError, OSError, ValueError, SyntaxError) as exc:
        raise InvalidImageError("Invalid image format") from exc
    if tensor.shape != (1, 28, 28, 1) or not np.isfinite(tensor).all():
        raise InvalidImageError("Invalid image format")
    return tensor


def predict_bytes(file_bytes: bytes) -> dict:
    input_tensor = preprocess_image(file_bytes)
    try:
        interpreter, input_details, output_details = get_interpreter()
        interpreter.set_tensor(input_details[0]["index"], input_tensor)
        interpreter.invoke()
        output_data = interpreter.get_tensor(output_details[0]["index"])
    except ModelUnavailableError:
        raise
    except (IndexError, KeyError, TypeError, RuntimeError, ValueError, OSError) as exc:
        raise InferenceError("Inference failed") from exc

    scores = np.asarray(output_data, dtype=np.float32).reshape(-1)
    if scores.size < len(CLASS_NAMES):
        raise InferenceError("Model output is invalid")
    scores = scores[: len(CLASS_NAMES)]
    if not np.isfinite(scores).all():
        raise InferenceError("Model confidence is not finite")
    class_id = int(np.argmax(scores))
    if class_id < 0 or class_id >= len(CLASS_NAMES):
        raise InferenceError("Model output escaped the closed label set")
    prediction = CLASS_NAMES[class_id]
    try:
        closed_label_result(prediction, class_id)
    except ValueError as exc:
        raise InferenceError("prediction escaped the closed label set") from exc
    confidence = float(scores[class_id])
    return {
        "prediction": prediction,
        "class_id": class_id,
        "confidence": round(confidence, 4),
    }
