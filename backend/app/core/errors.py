"""HTTP error mapping — no stack traces or internal paths to clients."""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from backend.app.core.config import get_settings

logger = logging.getLogger("fashion_mnist.errors")


class InvalidImageError(ValueError):
    """Uploaded bytes are not a usable image."""


class ModelUnavailableError(Exception):
    """TFLite weights or TensorFlow runtime cannot be loaded."""


class InferenceError(Exception):
    """Interpreter or closed-label output failed."""


def public_detail(*, production: bool, public: str, debug: str) -> str:
    return public if production else debug


def install_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(StarletteHTTPException)
    async def http_exc_handler(_request: Request, exc: StarletteHTTPException) -> JSONResponse:
        detail = exc.detail if isinstance(exc.detail, str) else "Request failed"
        headers = dict(exc.headers) if exc.headers else None
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": detail},
            headers=headers,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
        logger.info("validation_error errors=%s", exc.errors())
        return JSONResponse(
            status_code=422,
            content={"detail": "Missing or invalid request fields"},
        )

    @app.exception_handler(Exception)
    async def unhandled_handler(_request: Request, exc: Exception) -> JSONResponse:
        logger.exception("unhandled_error type=%s", type(exc).__name__)
        detail = public_detail(
            production=get_settings().is_production,
            public="Internal server error",
            debug="Internal server error",
        )
        return JSONResponse(status_code=500, content={"detail": detail})
