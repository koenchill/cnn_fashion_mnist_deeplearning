#!/usr/bin/env bash
# DRAFT lab helper. Creates a local CA plus server/frontend certs for compose mTLS.
# Requires openssl. Do not use these certs in a real account.
set -euo pipefail
dir="$(cd "$(dirname "$0")" && pwd)/certs"
mkdir -p "$dir"
cd "$dir"

openssl req -x509 -newkey rsa:2048 -days 30 -nodes \
  -keyout ca.key -out ca.pem \
  -subj "/CN=fashion-mnist-lab-ca"

openssl req -newkey rsa:2048 -nodes -keyout server.key -out server.csr \
  -subj "/CN=fashion-mnist-api"
openssl x509 -req -in server.csr -CA ca.pem -CAkey ca.key -CAcreateserial \
  -out server.pem -days 30 \
  -extfile <(printf "subjectAltName=DNS:fashion-mnist-api,DNS:localhost,IP:127.0.0.1")

openssl req -newkey rsa:2048 -nodes -keyout frontend.key -out frontend.csr \
  -subj "/CN=fashion-mnist-frontend"
openssl x509 -req -in frontend.csr -CA ca.pem -CAkey ca.key -CAcreateserial \
  -out frontend.pem -days 30 \
  -extfile <(printf "subjectAltName=DNS:fashion-mnist-frontend")

rm -f server.csr frontend.csr
chmod 600 ./*.key
echo "Wrote mTLS lab certs in $dir (gitignored)."
