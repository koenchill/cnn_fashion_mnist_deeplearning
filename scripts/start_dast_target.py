#!/usr/bin/env python3
"""Start the Fashion-MNIST API for DAST (OWASP ZAP baseline)."""

from __future__ import annotations

import argparse
import http.client
import os
import sys
import threading
import time
from pathlib import Path

import uvicorn

ROOT = Path(__file__).resolve().parents[1]
_LOOPBACK = frozenset({"127.0.0.1", "localhost", "::1"})


def _require_loopback(host: str, port: int) -> None:
    if host not in _LOOPBACK:
        raise ValueError("DAST target host must be loopback")
    if port < 1 or port > 65535:
        raise ValueError("DAST target port is out of range")


def _wait_ready(host: str, port: int, timeout_sec: float) -> None:
    _require_loopback(host, port)
    deadline = time.time() + timeout_sec
    last_err = ""
    while time.time() < deadline:
        try:
            conn = http.client.HTTPConnection(host, port, timeout=2)
            try:
                conn.request("GET", "/health")
                resp = conn.getresponse()
                if resp.status == 200:
                    return
                last_err = f"status={resp.status}"
            finally:
                conn.close()
        except OSError as exc:
            last_err = str(exc)
        time.sleep(0.5)
    raise RuntimeError(f"DAST target not ready at http://{host}:{port}/health: {last_err}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--ready-timeout", type=float, default=120.0)
    parser.add_argument(
        "--mode",
        choices=("anon", "production"),
        default="anon",
        help="anon: open predict. production: fail-closed token on /predict.",
    )
    parser.add_argument("--api-token", default="dast-not-for-production")
    args = parser.parse_args(argv)
    _require_loopback(args.host, args.port)
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    env = {
        "PYTHONPATH": str(ROOT),
        "MAX_UPLOAD_BYTES": "1048576",
        "RATE_LIMIT_PER_MINUTE": "120",
        "TRUSTED_HOSTS": "127.0.0.1,localhost,testserver",
    }
    if args.mode == "production":
        env.update(
            {
                "APP_ENV": "production",
                "ALLOW_ANON_PREDICT": "false",
                "API_TOKEN": args.api_token,
                "EXPECTED_WORKLOAD_ID": "fashion-mnist-frontend",
                "REQUIRE_REQUEST_MAC": "false",
                "CORS_ORIGINS": "http://127.0.0.1:8001",
            }
        )
    else:
        env.update(
            {
                "APP_ENV": "development",
                "ALLOW_ANON_PREDICT": "true",
                "CORS_ORIGINS": "http://127.0.0.1:8001",
            }
        )
    os.environ.update(env)

    config = uvicorn.Config(
        "backend.app.main:app",
        host=args.host,
        port=args.port,
        log_level="warning",
    )
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, name="dast-uvicorn", daemon=True)
    thread.start()
    try:
        _wait_ready(args.host, args.port, args.ready_timeout)
        print(f"dast_target_ready url=http://{args.host}:{args.port}/health pid={os.getpid()}", flush=True)
        while thread.is_alive():
            thread.join(timeout=1.0)
        return 0 if server.started else 1
    except Exception:
        server.should_exit = True
        thread.join(timeout=10)
        raise


if __name__ == "__main__":
    raise SystemExit(main())
