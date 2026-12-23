#!/usr/bin/env bash
set -euo pipefail

IMAGE_NAME="${1:-srinutechguru/p03-s3-storage:v1.0.0}"
KIND_CLUSTER="${2:-cka}"

echo "[1/3] Validating Python syntax..."
python3 -m py_compile app/main.py

echo "[2/3] Building Docker image: ${IMAGE_NAME}"
docker build -t "${IMAGE_NAME}" ./app

echo "[3/3] Loading image into KinD cluster: ${KIND_CLUSTER}"
kind load docker-image "${IMAGE_NAME}" --name "${KIND_CLUSTER}"

echo "[OK] ${IMAGE_NAME} built and loaded into KinD cluster '${KIND_CLUSTER}'."
