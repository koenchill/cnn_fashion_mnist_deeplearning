"""DAST helper stays on loopback and does not use subprocess/urlopen."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "start_dast_target.py"


def _load_mod():
    spec = importlib.util.spec_from_file_location("start_dast_target", SCRIPT)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_dast_helper_rejects_non_loopback_host() -> None:
    mod = _load_mod()
    with pytest.raises(ValueError, match="loopback"):
        mod._require_loopback("0.0.0.0", 8765)
    with pytest.raises(ValueError, match="out of range"):
        mod._require_loopback("127.0.0.1", 0)
    mod._require_loopback("127.0.0.1", 8765)


def test_dast_helper_source_avoids_bandit_hotspots() -> None:
    source = SCRIPT.read_text(encoding="utf-8")
    assert "subprocess" not in source
    assert "urlopen" not in source
    assert "urllib.request" not in source
    assert "--mode" in source
    assert "production" in source
    assert "EXPECTED_WORKLOAD_ID" in source
    assert "REQUIRE_REQUEST_MAC" in source
