"""FastAPI backend for Fashion-MNIST garment classification."""

from __future__ import annotations

from typing import NoReturn

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware

from backend.app.core.config import MODEL_PATH, get_settings
from backend.app.core.errors import (
    InferenceError,
    InvalidImageError,
    ModelUnavailableError,
    install_exception_handlers,
    logger as error_logger,
    public_detail,
)
from backend.app.core.security import (
    SecurityHeadersMiddleware,
    audit_predict,
    enforce_predict_rate_limit,
    require_predict_auth,
)
from backend.app.core.uploads import validate_upload
from backend.app.services.inference import get_interpreter, predict_bytes


def _raise_predict_error(
    *,
    client: str,
    filename: str,
    size: int,
    status_code: int,
    detail: str,
) -> NoReturn:
    audit_predict(client=client, filename=filename, size=size, class_id=None)
    raise HTTPException(status_code=status_code, detail=detail)


def create_app() -> FastAPI:
    settings = get_settings()
    application = FastAPI(
        title="Fashion-MNIST TFLite Classifier API",
        version="1.0.0",
        docs_url=None if settings.is_production else "/docs",
        redoc_url=None if settings.is_production else "/redoc",
        openapi_url=None if settings.is_production else "/openapi.json",
    )
    application.add_middleware(SecurityHeadersMiddleware)
    application.add_middleware(TrustedHostMiddleware, allowed_hosts=list(settings.trusted_hosts))
    application.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_origins),
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Authorization", "Content-Type", "X-API-Key"],
    )
    install_exception_handlers(application)

    @application.get("/health")
    def health_check():
        """Liveness: process is up. Does not load TFLite (use GET /ready)."""
        try:
            model_present = MODEL_PATH.exists()
        except OSError:
            model_present = False
        except Exception:
            error_logger.exception("unhandled_health_error")
            raise HTTPException(status_code=500, detail="Internal server error") from None
        return {
            "status": "healthy",
            "model_present": model_present,
            "model_path": MODEL_PATH.name,
        }

    @application.get("/ready")
    def ready_check():
        """Readiness: TFLite interpreter loaded. Probe this, not /health."""
        try:
            get_interpreter()
        except ModelUnavailableError as exc:
            raise HTTPException(
                status_code=503,
                detail=public_detail(
                    production=settings.is_production,
                    public="Model not ready",
                    debug=str(exc),
                ),
            ) from None
        except Exception:
            error_logger.exception("unhandled_ready_error")
            raise HTTPException(status_code=500, detail="Internal server error") from None
        return {
            "status": "ready",
            "model_loaded": True,
            "model_path": MODEL_PATH.name,
        }

    @application.post("/predict")
    async def predict(request: Request, file: UploadFile = File(...)):
        cfg = get_settings()
        require_predict_auth(request, cfg)
        enforce_predict_rate_limit(request, cfg)

        content_length = request.headers.get("content-length")
        if content_length:
            try:
                declared_size = int(content_length)
            except ValueError as exc:
                raise HTTPException(status_code=400, detail="Invalid Content-Length") from exc
            if declared_size < 0:
                raise HTTPException(status_code=400, detail="Invalid Content-Length")
            if declared_size > cfg.max_upload_bytes + 4096:
                raise HTTPException(status_code=413, detail="Upload too large")

        try:
            file_bytes = await file.read()
        except Exception as exc:
            raise HTTPException(status_code=400, detail="Failed to read upload") from exc

        filename = validate_upload(file, file_bytes, cfg)
        client = request.client.host if request.client else "unknown"
        try:
            result = predict_bytes(file_bytes)
        except ModelUnavailableError as exc:
            _raise_predict_error(
                client=client,
                filename=filename,
                size=len(file_bytes),
                status_code=500,
                detail=public_detail(
                    production=cfg.is_production,
                    public="Model unavailable",
                    debug=str(exc),
                ),
            )
        except InvalidImageError as exc:
            _raise_predict_error(
                client=client,
                filename=filename,
                size=len(file_bytes),
                status_code=400,
                detail=public_detail(
                    production=cfg.is_production,
                    public="Invalid image format",
                    debug=f"Invalid image format: {exc}",
                ),
            )
        except InferenceError as exc:
            _raise_predict_error(
                client=client,
                filename=filename,
                size=len(file_bytes),
                status_code=500,
                detail=public_detail(
                    production=cfg.is_production,
                    public="Inference failed",
                    debug=str(exc),
                ),
            )
        except Exception:
            error_logger.exception("unhandled_predict_error")
            _raise_predict_error(
                client=client,
                filename=filename,
                size=len(file_bytes),
                status_code=500,
                detail="Internal server error",
            )

        result["filename"] = filename
        audit_predict(
            client=client,
            filename=filename,
            size=len(file_bytes),
            class_id=int(result["class_id"]),
        )
        return result

    return application


app = create_app()
