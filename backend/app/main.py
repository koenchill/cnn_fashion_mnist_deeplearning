"""FastAPI backend for Fashion-MNIST garment classification."""

from __future__ import annotations

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from PIL import UnidentifiedImageError
from starlette.middleware.trustedhost import TrustedHostMiddleware

from backend.app.core.config import MODEL_PATH, get_settings
from backend.app.core.security import (
    SecurityHeadersMiddleware,
    audit_predict,
    enforce_predict_rate_limit,
    require_predict_auth,
)
from backend.app.core.uploads import validate_upload
from backend.app.services.inference import predict_bytes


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

    @application.get("/health")
    def health_check():
        return {
            "status": "healthy",
            "model_loaded": MODEL_PATH.exists(),
            "model_path": MODEL_PATH.name,
        }

    @application.post("/predict")
    async def predict(request: Request, file: UploadFile = File(...)):
        cfg = get_settings()
        require_predict_auth(request, cfg)
        enforce_predict_rate_limit(request, cfg)
        file_bytes = await file.read()
        filename = validate_upload(file, file_bytes, cfg)
        client = request.client.host if request.client else "unknown"
        try:
            result = predict_bytes(file_bytes)
        except FileNotFoundError as exc:
            audit_predict(client=client, filename=filename, size=len(file_bytes), class_id=None)
            detail = "Model unavailable" if cfg.is_production else str(exc)
            raise HTTPException(status_code=500, detail=detail) from exc
        except ModuleNotFoundError as exc:
            audit_predict(client=client, filename=filename, size=len(file_bytes), class_id=None)
            raise HTTPException(
                status_code=500,
                detail="TensorFlow is required for TFLite inference.",
            ) from exc
        except (UnidentifiedImageError, OSError, ValueError) as exc:
            audit_predict(client=client, filename=filename, size=len(file_bytes), class_id=None)
            detail = "Invalid image format" if cfg.is_production else f"Invalid image format: {exc}"
            raise HTTPException(status_code=400, detail=detail) from exc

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
