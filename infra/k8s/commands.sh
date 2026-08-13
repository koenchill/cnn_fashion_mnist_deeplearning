#!/usr/bin/env bash

# DRAFT. Do not apply until hosts, secrets, and DNS are real.
# Join is BFF: ingress → frontend; frontend calls the API with API_TOKEN.
# Commands recovered from Colab infra cells 33, 35.

# Apply resources to the active cluster context
kubectl apply -f deployment.yaml

# Verify API and frontend pods
kubectl get pods -l app=fashion-mnist-api
kubectl get pods -l app=fashion-mnist-frontend

# Inspect ingress (Prefix / → frontend)
kubectl get ingress fashion-mnist-ingress


# Ensure Metrics Server is installed in your cluster
kubectl apply -f https://github.com/kubernetes-sigs/metrics-server/releases/latest/download/components.yaml

# Apply the HPA manifest
kubectl apply -f hpa.yaml

# Monitor HPA target metrics and current replica counts
kubectl get hpa fashion-mnist-hpa -w
