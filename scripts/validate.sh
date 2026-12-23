#!/usr/bin/env bash
set -euo pipefail

ENV_NAME="${1:-dev}"
NAMESPACE="p03-${ENV_NAME}"
HOST="p03-${ENV_NAME}.local"

echo "[1/4] Validating Kustomize overlay: k8s/overlays/${ENV_NAME}"
kubectl kustomize "k8s/overlays/${ENV_NAME}" > /dev/null
echo "  [OK] Kustomize render clean."

echo "[2/4] Checking pods, svc, secret, and ingress in ${NAMESPACE}"
kubectl get pods,svc,secret,ingress -n "${NAMESPACE}"

echo "[3/4] Waiting for s3-api deployment rollout..."
kubectl rollout status deployment/s3-api -n "${NAMESPACE}" --timeout=90s

echo "[4/4] Testing /health endpoint via Traefik Ingress (${HOST})"
curl -sf --max-time 5 -H "Host: ${HOST}" "http://localhost/health" && echo "" \
  || echo "  [WARN] Ingress unreachable on localhost:80. Try: kubectl port-forward -n ${NAMESPACE} svc/s3-api 8000:8000"
