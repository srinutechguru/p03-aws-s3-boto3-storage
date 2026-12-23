#!/usr/bin/env bash
set -euo pipefail

TARGET_ENV="${1:-}"
IMAGE_TAG="${2:-}"

if [[ -z "${TARGET_ENV}" || -z "${IMAGE_TAG}" ]]; then
  echo "Usage: ./scripts/promote.sh <dev|qa|perf|uat|pre-prod|prod> <image_tag>"
  echo "Example: ./scripts/promote.sh qa v1.0.5"
  exit 1
fi

OVERLAY_DIR="k8s/overlays/${TARGET_ENV}"
if [[ ! -d "${OVERLAY_DIR}" ]]; then
  echo "ERROR: Overlay directory '${OVERLAY_DIR}' not found."
  exit 1
fi

echo "Promoting srinutechguru/p03-s3-storage:${IMAGE_TAG} to ${TARGET_ENV}..."
(
  cd "${OVERLAY_DIR}"
  kustomize edit set image "srinutechguru/p03-s3-storage=srinutechguru/p03-s3-storage:${IMAGE_TAG}"
)

kubectl kustomize "${OVERLAY_DIR}" > /dev/null
echo "[OK] ${OVERLAY_DIR}/kustomization.yaml updated and validated."
echo "Next steps:"
echo "  git add ${OVERLAY_DIR}/kustomization.yaml"
echo "  git commit -m \"chore(gitops): promote ${IMAGE_TAG} to ${TARGET_ENV} [skip ci]\""
echo "  git push origin main"
