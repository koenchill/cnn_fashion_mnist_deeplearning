"""FastAPI UI for Fashion-MNIST. Inference stays in backend/; this app is the BFF."""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from frontend.app.bff import forward
from frontend.app.core.config import API_BROWSER_BASE, STATIC_DIR, TEMPLATES_DIR
from frontend.app.core.errors import install_exception_handlers, logger as error_logger
from frontend.app.core.security import SecurityHeadersMiddleware, enforce_predict_rate_limit

app = FastAPI(title="Fashion-MNIST Classifier UI", version="1.0.0")
app.add_middleware(SecurityHeadersMiddleware)
install_exception_handlers(app)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.get("/metrics")
def metrics():
    return PlainTextResponse(
        "fashion_mnist_up 1\n",
        media_type="text/plain; version=0.0.4; charset=utf-8",
    )


@app.get("/api/health")
async def proxy_api_health(request: Request):
    return await forward(request, "/health", inject_token=False)


@app.get("/api/ready")
async def proxy_api_ready(request: Request):
    return await forward(request, "/ready", inject_token=False)


@app.post("/api/predict")
async def proxy_api_predict(request: Request):
    enforce_predict_rate_limit(request)
    return await forward(request, "/predict", inject_token=True)


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    try:
        return templates.TemplateResponse(
            request=request,
            name="index.html",
            context={"api_browser_base": API_BROWSER_BASE},
        )
    except Exception:
        error_logger.exception("unhandled_index_error")
        return PlainTextResponse("Internal server error", status_code=500)
