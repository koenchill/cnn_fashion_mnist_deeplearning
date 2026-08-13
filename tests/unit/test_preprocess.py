"""Unit: image preprocess checkpoint (28x28 grayscale, [0, 1])."""

from __future__ import annotations

import numpy as np
import pytest

from backend.app.core.errors import InvalidImageError
from backend.app.services.inference import preprocess_image
from tests.conftest import png_bytes


def test_preprocess_emits_nchw_like_batch_of_grayscale_28():
    tensor = preprocess_image(png_bytes(size=(90, 40)))
    assert tensor.shape == (1, 28, 28, 1)
    assert tensor.dtype == np.float32
    assert float(tensor.min()) >= 0.0
    assert float(tensor.max()) <= 1.0


def test_preprocess_rejects_non_image_bytes():
    with pytest.raises(InvalidImageError):
        preprocess_image(b"not-an-image")
