#!/usr/bin/env bash

# DRAFT. Do not helm upgrade --install (except --dry-run) until hosts, secrets, and DNS are real.
# Live CI lint/template: .github/workflows/iac.yml
# Commands recovered from Colab infra cells 44, 53, 55, 59, 80.

# Validate chart template syntax
helm lint ./fashion-mnist-chart

# Perform a dry-run rendering of manifests
helm install fashion-mnist-prod ./fashion-mnist-chart --dry-run --debug

# Install the Helm release on your cluster
helm install fashion-mnist-prod ./fashion-mnist-chart

# Package chart into a .tgz archive
helm package ./fashion-mnist-chart


# Install Yamale
pip install yamale

# Validate values.yaml against values.schema.yaml
yamale -s fashion-mnist-chart/values.schema.yaml fashion-mnist-chart/values.yaml


# Validate values-staging.yaml against schema
yamale -s fashion-mnist-chart/values.schema.yaml values-staging.yaml

# Deploy Helm release to the staging namespace
helm upgrade --install fashion-mnist-staging ./fashion-mnist-chart \
  -f values-staging.yaml \
  -n staging \
  --create-namespace


# 1. Validate production values against Yamale schema
yamale -s fashion-mnist-chart/values.schema.yaml values-production.yaml

# 2. Perform a dry-run install/upgrade
helm upgrade --install fashion-mnist-prod ./fashion-mnist-chart \
  -f values-production.yaml \
  -n production \
  --create-namespace \
  --dry-run

# 3. Execute zero-downtime production deployment
helm upgrade --install fashion-mnist-prod ./fashion-mnist-chart \
  -f values-production.yaml \
  -n production \
  --atomic \
  --timeout 5m


# 1. Validate values-staging.yaml against your Yamale schema
yamale -s fashion-mnist-chart/values.schema.yaml values-staging.yaml

# 2. Perform a dry-run Helm upgrade/install
helm upgrade --install fashion-mnist-staging ./fashion-mnist-chart \
  -f values-staging.yaml \
  -n staging \
  --create-namespace \
  --dry-run

# 3. Deploy to the staging namespace
helm upgrade --install fashion-mnist-staging ./fashion-mnist-chart \
  -f values-staging.yaml \
  -n staging \
  --create-namespace \
  --atomic \
  --timeout 3m
