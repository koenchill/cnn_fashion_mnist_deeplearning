#!/usr/bin/env bash
# Scan the TensorFlow serving image for CVEs (CRITICAL, unfixed).
# CI runs the same Trivy image gate in .github/workflows/ci-security.yml.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
IMAGE="${IMAGE:-fashion-mnist-api:scan}"
mkdir -p "$ROOT/artifacts/security"
docker build -f "$ROOT/infra/docker/Dockerfile" -t "$IMAGE" "$ROOT"
docker run --rm \
  -v /var/run/docker.sock:/var/run/docker.sock \
  -v "$ROOT/artifacts/security:/out" \
  aquasec/trivy:0.66.0 image \
    --severity CRITICAL \
    --ignore-unfixed \
    --exit-code 1 \
    --format json \
    --output /out/sca-trivy-runtime-image.json \
    "$IMAGE"
