#!/usr/bin/env bash

# Commands recovered from Colab infra cells 23, 25, 28, 31.
# Golden path: nginx publishes the UI only; / and /api/ → frontend BFF.

# Build the Docker image
docker build -t fashion-mnist-api:v1 .

# Run the container in detached mode mapping port 8000
docker run -d -p 8000:8000 --name fashion_mnist_service fashion-mnist-api:v1

# Test liveness (process up) and readiness (interpreter loaded)
curl http://localhost:8000/health
curl http://localhost:8000/ready


# Start the service in the background
docker compose up -d

# View container logs
docker compose logs -f fashion-mnist-api

# Stop and remove container resources
docker compose down


# Spin up services in detached mode
docker compose up -d

# Verify health status across containers
docker compose ps

# Test UI and BFF through nginx on port 80
curl http://localhost/
curl http://localhost/api/health


# 1. Obtain initial SSL certificates via Certbot webroot mode
docker compose run --rm certbot certonly --webroot \
  --webroot-path=/var/www/certbot \
  -d yourdomain.com -d www.yourdomain.com \
  --email admin@yourdomain.com \
  --agree-tos \
  --no-eff-email

# 2. Reload Nginx to load the newly generated certificates
docker compose exec nginx nginx -s reload

# 3. Test automated certificate renewal dry run
docker compose run --rm certbot renew --dry-run
