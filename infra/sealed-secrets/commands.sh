#!/usr/bin/env bash

# Commands recovered from Colab infra cells 65-67, 70-71, 75, 78.

# Add Bitnami Helm repository
helm repo add sealed-secrets https://bitnami-labs.github.io/sealed-secrets
helm repo update

# Install controller
helm install sealed-secrets-controller sealed-secrets/sealed-secrets \
  --namespace kube-system \
  --set autoReseed=true


KUBESEAL_VERSION="v0.26.0"
wget "https://github.com/bitnami-labs/sealed-secrets/releases/download/${KUBESEAL_VERSION}/kubeseal-${KUBESEAL_VERSION}-linux-amd64.tar.gz"
tar -xvzf kubeseal-${KUBESEAL_VERSION}-linux-amd64.tar.gz kubeseal
sudo install -m 755 kubeseal /usr/local/bin/kubeseal


# Generate unencrypted secret locally (dry-run)
kubectl create secret generic fashion-mnist-prod-secrets \
  --from-literal=API_TOKEN="prod-secret-token-value" \
  --from-literal=DB_PASSWORD="secure-prod-password" \
  --namespace production \
  --dry-run=client -o yaml > unsealed-secret.yaml

# Encrypt with kubeseal using the cluster's public key
kubeseal --controller-name=sealed-secrets-controller \
  --controller-namespace=kube-system \
  --format yaml < unsealed-secret.yaml > fashion-mnist-chart/templates/sealedsecret-prod.yaml

# Shred unencrypted temporary file immediately
rm -f unsealed-secret.yaml


# Apply SealedSecret
kubectl apply -f fashion-mnist-chart/templates/sealedsecret-prod.yaml

# Verify unsealed Secret generation
kubectl get secret fashion-mnist-prod-secrets -n production

# Inspect controller logs for decryption events
kubectl logs -l app.kubernetes.io/name=sealed-secrets-controller -n kube-system


# Enable 30-day key renewal via Helm
helm upgrade sealed-secrets-controller sealed-secrets/sealed-secrets \
  --namespace kube-system \
  --set keyRenewPeriod=720h \
  --reuse-values


# Backup all private sealing keys from kube-system
kubectl get secrets -n kube-system \
  -l sealedsecrets.bitnami.com/sealed-secrets-key \
  -o yaml > sealed-secrets-keys-backup.yaml


# Apply PrometheusRule and ServiceMonitor manifests
kubectl apply -f prometheus-rules-key-expiration.yaml
kubectl apply -f servicemonitor.yaml

# Verify rule state in Prometheus
kubectl get prometheusrule sealed-secrets-key-expiration -n monitoring

# Query current metric expiration timestamps via PromQL
# sealed_secrets_key_certificate_expiry_seconds - time()
