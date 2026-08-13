"""Integration: nginx joins frontend and backend without mixing ports in the browser."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOCKER = ROOT / "infra" / "docker"


def _read(name: str) -> str:
    return (DOCKER / name).read_text(encoding="utf-8")


def test_nginx_routes_api_prefix_to_frontend_bff_and_root_to_frontend():
    conf = _read("nginx.conf")
    assert "server fashion-mnist-frontend:8001" in conf
    assert "location /api/" in conf
    assert "proxy_pass http://frontend;" in conf
    assert "proxy_pass http://backend" not in conf
    assert "client_max_body_size 1m" in conf
    assert "server_tokens off" in conf
    assert "X-Content-Type-Options nosniff" in conf
    assert "X-Frame-Options DENY" in conf
    api_at = conf.index("location /api/")
    root_at = conf.rindex("location / {")
    assert api_at < root_at, "/api/ must be declared before / so it is not swallowed"


def test_tls_nginx_keeps_the_same_split():
    conf = _read("nginx.tls.conf")
    assert "location /api/" in conf
    assert "proxy_pass http://frontend;" in conf
    assert "proxy_pass http://backend" not in conf
    assert "ssl_protocols TLSv1.2 TLSv1.3" in conf
    assert "Strict-Transport-Security" in conf
    assert "client_max_body_size 1m" in conf


def test_nginx_compose_wires_bff_and_honors_workers_and_ready():
    compose = _read("docker-compose.nginx.yml")
    assert "fashion-mnist-api:" in compose
    assert "fashion-mnist-frontend:" in compose
    assert "nginx:" in compose
    assert "API_BROWSER_BASE=/api" in compose
    assert "BACKEND_BASE=http://fashion-mnist-api:8000" in compose
    assert "API_TOKEN=${API_TOKEN:-}" in compose
    assert "WORKERS=2" in compose
    assert "localhost:8000/ready" in compose
    assert "Dockerfile.frontend" in compose
    assert "ports:" in compose
    assert '"80:80"' in compose
    assert "nginx:1.29.1-alpine@sha256:" in compose
    smoke = _read("docker-compose.ci-smoke.yml")
    assert "8080:80" in smoke
    assert "localhost:8000/health" in smoke


def test_tls_compose_pins_nginx_and_certbot_digests():
    compose = _read("docker-compose.tls.yml")
    assert "nginx:1.29.1-alpine@sha256:" in compose
    assert "certbot/certbot@sha256:" in compose
