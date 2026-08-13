"""Fail-closed production settings (Zero Trust / FedRAMP AC-3)."""

from __future__ import annotations

import pytest

from backend.app.core.config import reset_settings, settings_from_env, validate_settings


def test_development_defaults_allow_local_demo():
    settings = settings_from_env()
    validate_settings(settings)
    assert settings.app_env == "development"
    assert settings.allow_anon_predict is True
    assert settings.require_request_mac is False
    assert settings.trust_forwarded_client is True
    assert "*" not in settings.cors_origins
    assert settings.max_upload_bytes == 1_048_576
    assert "fashion-mnist-api" in settings.trusted_hosts
    assert "*" not in settings.trusted_hosts


def test_production_rejects_missing_workload_id(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("API_TOKEN", "token")
    monkeypatch.setenv("ALLOW_ANON_PREDICT", "false")
    monkeypatch.setenv("CORS_ORIGINS", "https://ui.example.com")
    monkeypatch.setenv("TRUSTED_HOSTS", "api.example.com")
    monkeypatch.delenv("EXPECTED_WORKLOAD_ID", raising=False)
    with pytest.raises(ValueError, match="EXPECTED_WORKLOAD_ID"):
        validate_settings(settings_from_env())


def test_production_rejects_missing_token(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("ALLOW_ANON_PREDICT", "false")
    monkeypatch.setenv("CORS_ORIGINS", "https://ui.example.com")
    monkeypatch.setenv("TRUSTED_HOSTS", "api.example.com")
    monkeypatch.setenv("EXPECTED_WORKLOAD_ID", "fashion-mnist-frontend")
    monkeypatch.delenv("API_TOKEN", raising=False)
    with pytest.raises(ValueError, match="API_TOKEN"):
        validate_settings(settings_from_env())


def test_production_rejects_anon_predict(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("API_TOKEN", "token")
    monkeypatch.setenv("EXPECTED_WORKLOAD_ID", "fashion-mnist-frontend")
    monkeypatch.setenv("ALLOW_ANON_PREDICT", "true")
    monkeypatch.setenv("CORS_ORIGINS", "https://ui.example.com")
    monkeypatch.setenv("TRUSTED_HOSTS", "api.example.com")
    with pytest.raises(ValueError, match="ALLOW_ANON_PREDICT"):
        validate_settings(settings_from_env())


def test_production_rejects_wildcard_cors(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("API_TOKEN", "token")
    monkeypatch.setenv("EXPECTED_WORKLOAD_ID", "fashion-mnist-frontend")
    monkeypatch.setenv("ALLOW_ANON_PREDICT", "false")
    monkeypatch.setenv("CORS_ORIGINS", "*")
    monkeypatch.setenv("TRUSTED_HOSTS", "api.example.com")
    with pytest.raises(ValueError, match="CORS_ORIGINS"):
        validate_settings(settings_from_env())


def test_production_accepts_explicit_allow_lists(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("API_TOKEN", "token")
    monkeypatch.setenv("EXPECTED_WORKLOAD_ID", "fashion-mnist-frontend")
    monkeypatch.setenv("ALLOW_ANON_PREDICT", "false")
    monkeypatch.setenv("CORS_ORIGINS", "https://ui.example.com")
    monkeypatch.setenv("TRUSTED_HOSTS", "api.example.com")
    reset_settings()
    settings = settings_from_env()
    validate_settings(settings)
    assert settings.is_production is True
    assert settings.require_request_mac is True
    assert settings.cors_origins == ("https://ui.example.com",)


def test_request_mac_max_age_must_be_in_range(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("REQUEST_MAC_MAX_AGE_SEC", "0")
    with pytest.raises(ValueError, match="REQUEST_MAC_MAX_AGE_SEC"):
        validate_settings(settings_from_env())
    monkeypatch.setenv("REQUEST_MAC_MAX_AGE_SEC", "601")
    with pytest.raises(ValueError, match="REQUEST_MAC_MAX_AGE_SEC"):
        validate_settings(settings_from_env())
