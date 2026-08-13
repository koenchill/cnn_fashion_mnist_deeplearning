#!/bin/sh
set -e
# Each uvicorn worker loads the TFLite interpreter. Keep WORKERS low (1–2).
# Optional mTLS: TLS_CERT_FILE + TLS_KEY_FILE (+ TLS_CLIENT_CA to require a client cert).
workers="${WORKERS:-1}"
case "$workers" in
  ''|*[!0-9]*) workers=1 ;;
esac
if [ "$workers" -lt 1 ]; then
  workers=1
fi
set -- uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --workers "$workers"
if [ -n "${TLS_CERT_FILE:-}" ] && [ -n "${TLS_KEY_FILE:-}" ]; then
  set -- "$@" --ssl-certfile "$TLS_CERT_FILE" --ssl-keyfile "$TLS_KEY_FILE"
  if [ -n "${TLS_CLIENT_CA:-}" ]; then
    set -- "$@" --ssl-ca-certs "$TLS_CLIENT_CA" --ssl-cert-reqs 2
  fi
fi
exec "$@"
