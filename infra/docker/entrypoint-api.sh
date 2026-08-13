#!/bin/sh
set -e
# Each uvicorn worker loads the TFLite interpreter. Keep WORKERS low (1–2).
workers="${WORKERS:-1}"
case "$workers" in
  ''|*[!0-9]*) workers=1 ;;
esac
if [ "$workers" -lt 1 ]; then
  workers=1
fi
exec uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --workers "$workers"
