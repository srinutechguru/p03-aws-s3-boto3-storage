#!/usr/bin/env bash
set -euo pipefail

echo "[1/3] Checking scripts executable permissions..."
chmod +x scripts/*.sh

echo "[2/3] Checking Kustomize base & overlays for deprecated fields..."
for dir in k8s/base k8s/overlays/dev k8s/overlays/qa k8s/overlays/perf k8s/overlays/uat k8s/overlays/pre-prod k8s/overlays/prod; do
  if [[ -f "${dir}/kustomization.yaml" ]]; then
    kubectl kustomize "${dir}" > /dev/null && echo "  [OK] ${dir}"
  fi
done

echo "[3/3] Checking .gitignore protects .env..."
if git check-ignore -q .env 2>/dev/null || grep -q "^\.env$" .gitignore; then
  echo "  [OK] .env is properly gitignored."
else
  echo "  [WARN] .env is NOT in .gitignore!"
fi

echo "[DONE] Autofix checks completed."
