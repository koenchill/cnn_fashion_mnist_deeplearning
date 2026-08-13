#!/usr/bin/env bash

# DRAFT. Automated sync is disabled. Do not apply until the Helm chart hosts/secrets/DNS are real.
# Commands recovered from Colab infra cells 61, 64.

# 1. Register the Application with ArgoCD
kubectl apply -f argocd-production.yaml

# 2. Inspect sync status and deployment health
argocd app get fashion-mnist-production

# 3. Trigger a manual sync if automated sync is disabled
argocd app sync fashion-mnist-production


# Apply the AppProject manifest
kubectl apply -f argocd-appproject-production.yaml

# List active ArgoCD projects
argocd proj list

# Inspect RBAC rules and permissions for the project
argocd proj get production-project
