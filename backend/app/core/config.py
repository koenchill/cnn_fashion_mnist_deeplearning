"""Shared paths, class labels, and fail-closed runtime settings."""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

# backend/app/core/config.py -> repo root is parents[3]
ROOT = Path(__file__).resolve().parents[3]
ARTIFACTS_DIR = ROOT / "backend" / "artifacts"


def _model_path() -> Path:
    raw = os.getenv("MODEL_PATH")
    if not raw:
        return ARTIFACTS_DIR / "model_dynamic_quant.tflite"
    path = Path(raw)
    return path if path.is_absolute() else ROOT / path


MODEL_PATH = _model_path()

CLASS_NAMES = [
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

_TRUE = {"1", "true", "yes", "on"}
_DEFAULT_DEV_CORS = ("http://127.0.0.1:8001", "http://localhost:8001")
# Include the Compose service DNS the BFF uses (httpx sets Host from BACKEND_BASE).
_DEFAULT_DEV_HOSTS = ("localhost", "127.0.0.1", "testserver", "fashion-mnist-api")
_DEFAULT_TRUSTED_PROXIES = (
    "127.0.0.1/32",
    "::1/128",
    "10.0.0.0/8",
    "172.16.0.0/12",
    "192.168.0.0/16",
    "testserver",
    "localhost",
)


def _parse_csv(raw: str | None) -> tuple[str, ...]:
    if not raw:
        return ()
    return tuple(part.strip() for part in raw.split(",") if part.strip())


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in _TRUE


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        return int(raw.strip())
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer") from exc


@dataclass(frozen=True)
class Settings:
    app_env: str
    allow_anon_predict: bool
    api_token: str
    expected_workload_id: str
    cors_origins: tuple[str, ...]
    trusted_hosts: tuple[str, ...]
    max_upload_bytes: int
    rate_limit_per_minute: int
    trust_forwarded_client: bool
    trusted_proxy_cidrs: tuple[str, ...]
    require_request_mac: bool
    request_mac_max_age_sec: int

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"


def settings_from_env() -> Settings:
    app_env = os.getenv("APP_ENV", "development").strip().lower() or "development"
    is_production = app_env == "production"
    cors = _parse_csv(os.getenv("CORS_ORIGINS"))
    if not cors and not is_production:
        cors = _DEFAULT_DEV_CORS
    hosts = _parse_csv(os.getenv("TRUSTED_HOSTS"))
    if not hosts and not is_production:
        hosts = _DEFAULT_DEV_HOSTS
    return Settings(
        app_env=app_env,
        allow_anon_predict=_env_bool("ALLOW_ANON_PREDICT", default=not is_production),
        api_token=os.getenv("API_TOKEN", "").strip(),
        expected_workload_id=os.getenv("EXPECTED_WORKLOAD_ID", "").strip(),
        cors_origins=cors,
        trusted_hosts=hosts,
        max_upload_bytes=_env_int("MAX_UPLOAD_BYTES", 1_048_576),
        rate_limit_per_minute=_env_int("RATE_LIMIT_PER_MINUTE", 60),
        trust_forwarded_client=_env_bool("TRUST_FORWARDED_CLIENT", default=True),
        trusted_proxy_cidrs=_parse_csv(os.getenv("TRUSTED_PROXY_CIDRS")) or _DEFAULT_TRUSTED_PROXIES,
        require_request_mac=_env_bool("REQUIRE_REQUEST_MAC", default=is_production),
        request_mac_max_age_sec=_env_int("REQUEST_MAC_MAX_AGE_SEC", 90),
    )


def validate_settings(settings: Settings) -> None:
    """Fail closed for production. Mapping: NIST AI RMF Govern/Manage, FedRAMP AC/IA/SC."""
    if settings.app_env not in {"development", "production"}:
        raise ValueError("APP_ENV must be 'development' or 'production'")
    if settings.max_upload_bytes <= 0 or settings.max_upload_bytes > 5_000_000:
        raise ValueError("MAX_UPLOAD_BYTES must be between 1 and 5000000")
    if settings.rate_limit_per_minute <= 0 or settings.rate_limit_per_minute > 10_000:
        raise ValueError("RATE_LIMIT_PER_MINUTE must be between 1 and 10000")
    if settings.request_mac_max_age_sec <= 0 or settings.request_mac_max_age_sec > 600:
        raise ValueError("REQUEST_MAC_MAX_AGE_SEC must be between 1 and 600")
    if not settings.trusted_proxy_cidrs:
        raise ValueError("TRUSTED_PROXY_CIDRS must not be empty")
    if not settings.is_production:
        return
    if not settings.api_token:
        raise ValueError("API_TOKEN is required when APP_ENV=production")
    if not settings.expected_workload_id:
        raise ValueError("EXPECTED_WORKLOAD_ID is required when APP_ENV=production")
    if settings.allow_anon_predict:
        raise ValueError("ALLOW_ANON_PREDICT must be false when APP_ENV=production")
    if not settings.cors_origins or "*" in settings.cors_origins:
        raise ValueError("CORS_ORIGINS must be an explicit allow-list in production")
    if not settings.trusted_hosts or "*" in settings.trusted_hosts:
        raise ValueError("TRUSTED_HOSTS must be an explicit allow-list in production")


@lru_cache
def get_settings() -> Settings:
    settings = settings_from_env()
    validate_settings(settings)
    return settings


def reset_settings() -> None:
    get_settings.cache_clear()
