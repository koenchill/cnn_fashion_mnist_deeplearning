"""Unit tests for the OSV HIGH/CRITICAL gate."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "check_osv_severity.py"


def _load_mod():
    spec = importlib.util.spec_from_file_location("check_osv_severity", SCRIPT)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_osv_gate_fails_on_high(tmp_path: Path) -> None:
    mod = _load_mod()
    report = {
        "results": [
            {
                "packages": [
                    {
                        "package": {"name": "demo"},
                        "groups": [{"ids": ["GHSA-TEST"], "max_severity": "HIGH"}],
                    }
                ]
            }
        ]
    }
    path = tmp_path / "osv.json"
    path.write_text(json.dumps(report), encoding="utf-8")
    assert mod.main(["--report", str(path)]) == 1
    clean = tmp_path / "clean.json"
    clean.write_text(json.dumps({"results": []}), encoding="utf-8")
    assert mod.main(["--report", str(clean)]) == 0
    missing = tmp_path / "nope.json"
    assert mod.main(["--report", str(missing)]) == 2
