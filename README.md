# p03-aws-s3-boto3-storage
├── app
│   ├── Dockerfile
│   ├── main.py
│   └── requirements.txt
├── argocd
│   └── applicationset.yaml
├── docker-compose.yml
├── docs
│   ├── jenkins_instructions_execution_validation.txt
│   ├── jenkins.gitops_instructions_execution_validation.txt
│   └── local_instructions_execution_validation.txt
├── iam
│   └── s3-least-privilege-policy.json
├── Jenkinsfile
├── Jenkinsfile.gitops
├── k8s
│   ├── base
│   │   ├── app.yaml
│   │   ├── ingress.yaml
│   │   ├── kustomization.yaml
│   │   ├── namespace.yaml
│   │   └── secret.yaml
│   └── overlays
│       ├── dev
│       │   ├── ingress-patch.yaml
│       │   └── kustomization.yaml
│       ├── perf
│       │   ├── hpa.yaml
│       │   ├── ingress-patch.yaml
│       │   └── kustomization.yaml
│       ├── pre-prod
│       │   ├── ingress-patch.yaml
│       │   ├── kustomization.yaml
│       │   └── pdb.yaml
│       ├── prod
│       │   ├── hpa.yaml
│       │   ├── ingress-patch.yaml
│       │   ├── kustomization.yaml
│       │   └── pdb.yaml
│       ├── qa
│       │   ├── ingress-patch.yaml
│       │   └── kustomization.yaml
│       └── uat
│           ├── ingress-patch.yaml
│           └── kustomization.yaml
├── README.md
└── scripts
    ├── autofix.sh
    ├── build-and-load.sh
    ├── promote.sh
    └── validate.sh

15 directories, 37 files



==============================

# p03-aws-s3-boto3-storage

Production-style **FastAPI + Boto3 S3 Storage API** by **SrinuTechGuru**, designed to run seamlessly against **LocalStack** (local Docker Compose / OrbStack KinD) and real **AWS S3** (EKS with IRSA and least-privilege IAM).

## Architecture Overview
- **API:** FastAPI (`app/main.py`) with `/health`, `/metrics` (Prometheus), `/upload`, `/files`, `DELETE /files/{filename}`, and `/presign/{filename}`.
- **Container:** Multi-stage `python:3.12-slim` Dockerfile running as non-root `stguser`.
- **Security:** Zero hardcoded credentials in Git; least-privilege IAM policy in `iam/s3-least-privilege-policy.json`.
- **Kubernetes & GitOps:** Kustomize `base/` + 6 environment overlays (`dev`, `qa`, `perf` with HPA, `uat`, `pre-prod` with PDB, `prod` with HPA + PDB) managed by ArgoCD `ApplicationSet`.
- **CI/CD:** `Jenkinsfile` (direct deploy with 6 approval gates) and `Jenkinsfile.gitops` (auto-bump `dev` tag with `[skip ci]`) with SonarQube, Trivy, and Slack (`#srinutechguru-cicd`).

## Quick Start (LocalStack + Docker Compose)
```bash
cp .env.example .env
docker compose up -d --build
curl -sf http://localhost:8000/health && echo ""
