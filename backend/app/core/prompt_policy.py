"""Prompt-injection and output-policy controls for a closed-label classifier.

This service is not an LLM. There is no instruction channel. Uploaded bytes are
untrusted image data only. Predictions must stay inside CLASS_NAMES.
"""

from __future__ import annotations

import re
from pathlib import Path

from backend.app.core.config import CLASS_NAMES

_FILENAME_SAFE = re.compile(r"[^A-Za-z0-9._-]+")
_INSTRUCTION_MARKERS = (
    b"<svg",
    b"<html",
    b"<!doctype",
    b"<?php",
    b"<script",
    b"<%",
    b"javascript:",
)
_CLOSED_LABELS = frozenset(CLASS_NAMES)


def sanitize_filename(name: str | None) -> str:
    raw = (name or "upload").replace("\\", "/")
    raw = Path(raw).name
    cleaned = _FILENAME_SAFE.sub("_", raw).strip("._")[:128]
    return cleaned or "upload"


def reject_embedded_markup(file_bytes: bytes) -> None:
    """Reject HTML/SVG/script polyglots that try to ride the upload path."""
    head = file_bytes[:256].lstrip().lower()
    if any(head.startswith(marker) or marker in head[:64] for marker in _INSTRUCTION_MARKERS):
        raise ValueError("Upload looks like markup or script, not an image")


def closed_label_result(prediction: str, class_id: int) -> None:
    """Refuse to return any string that did not come from the fixed class table."""
    if class_id < 0 or class_id >= len(CLASS_NAMES):
        raise ValueError("class_id escaped the closed label set")
    if prediction not in _CLOSED_LABELS or CLASS_NAMES[class_id] != prediction:
        raise ValueError("prediction escaped the closed label set")
