"""Cosign verify helper skips unless a digest reference is set."""

from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "check_cosign_verify.py"


def _load():
    spec = importlib.util.spec_from_file_location("check_cosign_verify", SCRIPT)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_cosign_verify_skips_without_image(monkeypatch):
    monkeypatch.delenv("COSIGN_IMAGE", raising=False)
    assert _load().main([]) == 0


def test_cosign_verify_rejects_tag_only(monkeypatch):
    monkeypatch.setenv("COSIGN_IMAGE", "ghcr.io/example/api:v1")
    assert _load().main([]) == 1


def test_cosign_verify_accepts_digest(monkeypatch):
    monkeypatch.setenv("COSIGN_IMAGE", "ghcr.io/example/api@sha256:" + ("ab" * 32))
    assert _load().main([]) == 0
