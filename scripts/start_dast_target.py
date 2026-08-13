#!/usr/bin/env python3
"""Start the Fashion-MNIST API for DAST (OWASP ZAP baseline)."""

from __future__ import annotations

import argparse
import os
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _wait_ready(url: str, timeout_sec: float) -> None:
    deadline = time.time() + timeout_sec
    last_err = ""
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as resp:  # noqa: S310 — local DAST only
                if resp.status == 200:
                    return
        except (urllib.error.URLError, TimeoutError) as exc:
            last_err = str(exc)
        time.sleep(0.5)
    raise RuntimeError(f"DAST target not ready at {url}: {last_err}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--ready-timeout", type=float, default=120.0)
    args = parser.parse_args(argv)

    env = os.environ.copy()
    env.update(
        {
            "PYTHONPATH": str(ROOT),
            "APP_ENV": "development",
            "ALLOW_ANON_PREDICT": "true",
            "MAX_UPLOAD_BYTES": "1048576",
            "RATE_LIMIT_PER_MINUTE": "120",
            "CORS_ORIGINS": "http://127.0.0.1:8001",
            "TRUSTED_HOSTS": "127.0.0.1,localhost,testserver",
        }
    )

    cmd = [
        sys.executable,
        "-m",
        "uvicorn",
        "backend.app.main:app",
        "--host",
        args.host,
        "--port",
        str(args.port),
        "--log-level",
        "warning",
    ]
    proc = subprocess.Popen(cmd, cwd=ROOT, env=env)  # noqa: S603
    ready = f"http://{args.host}:{args.port}/health"
    try:
        _wait_ready(ready, args.ready_timeout)
        print(f"dast_target_ready url={ready} pid={proc.pid}", flush=True)
        proc.wait()
        return int(proc.returncode or 0)
    except Exception:
        proc.send_signal(signal.SIGTERM)
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
        raise


if __name__ == "__main__":
    raise SystemExit(main())
