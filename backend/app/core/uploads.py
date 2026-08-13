"""Upload bounds for OWASP A03/A04 and FedRAMP SI-10."""

from __future__ import annotations

import io

from fastapi import HTTPException, UploadFile
from PIL import Image, UnidentifiedImageError

from backend.app.core.config import Settings
from backend.app.core.prompt_policy import reject_embedded_markup, sanitize_filename

ALLOWED_CONTENT_TYPES = {
    "image/png",
    "image/jpeg",
    "image/jpg",
    "image/webp",
}

_PNG = b"\x89PNG\r\n\x1a\n"
_JPEG = b"\xff\xd8\xff"
_WEBP_RIFF = b"RIFF"
_WEBP_TAG = b"WEBP"
_MAX_PIXELS = 20_000_000
_READ_CHUNK = 65_536

Image.MAX_IMAGE_PIXELS = _MAX_PIXELS


def sniff_image_type(file_bytes: bytes) -> str | None:
    if file_bytes.startswith(_PNG):
        return "image/png"
    if file_bytes.startswith(_JPEG):
        return "image/jpeg"
    if len(file_bytes) >= 12 and file_bytes.startswith(_WEBP_RIFF) and file_bytes[8:12] == _WEBP_TAG:
        return "image/webp"
    return None


def _normalize_content_type(content_type: str | None) -> str:
    return (content_type or "").split(";")[0].strip().lower()


async def read_upload_limited(file: UploadFile, max_bytes: int) -> bytes:
    """Read the upload in chunks and stop at max_bytes (does not trust Content-Length)."""
    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = await file.read(_READ_CHUNK)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise HTTPException(status_code=413, detail="Upload too large")
        chunks.append(chunk)
    return b"".join(chunks)


def verify_decodable_image(file_bytes: bytes) -> None:
    """Fully decode headers and reject bombs / corrupt files before inference."""
    try:
        with Image.open(io.BytesIO(file_bytes)) as image:
            image.verify()
        with Image.open(io.BytesIO(file_bytes)) as image:
            image.load()
            width, height = image.size
            if width <= 0 or height <= 0:
                raise HTTPException(status_code=400, detail="Invalid image format")
            if width * height > _MAX_PIXELS:
                raise HTTPException(status_code=400, detail="Image too large")
            if image.mode not in {"1", "L", "P", "RGB", "RGBA", "CMYK", "LA", "PA"}:
                raise HTTPException(status_code=400, detail="Unsupported color mode")
    except HTTPException:
        raise
    except Image.DecompressionBombError as exc:
        raise HTTPException(status_code=400, detail="Image too large") from exc
    except (UnidentifiedImageError, OSError, ValueError, SyntaxError) as exc:
        raise HTTPException(status_code=400, detail="Invalid image format") from exc


def validate_upload(file: UploadFile, file_bytes: bytes, settings: Settings) -> str:
    """Return a sanitized filename or raise HTTPException."""
    if not file_bytes:
        raise HTTPException(status_code=400, detail="Empty upload")
    if len(file_bytes) > settings.max_upload_bytes:
        raise HTTPException(status_code=413, detail="Upload too large")

    declared = _normalize_content_type(file.content_type)
    if declared and declared not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(status_code=415, detail="Unsupported media type")

    try:
        reject_embedded_markup(file_bytes)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    sniffed = sniff_image_type(file_bytes)
    if sniffed is None:
        raise HTTPException(status_code=400, detail="Invalid image format")
    if declared in {"image/jpeg", "image/jpg"} and sniffed != "image/jpeg":
        raise HTTPException(status_code=400, detail="Content-Type does not match image bytes")
    if declared in {"image/png", "image/webp"} and sniffed != declared:
        raise HTTPException(status_code=400, detail="Content-Type does not match image bytes")

    verify_decodable_image(file_bytes)
    return sanitize_filename(file.filename)
