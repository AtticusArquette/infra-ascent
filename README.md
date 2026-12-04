# infra-ascent

A hands-on DevOps learning path, from foundations to GPU workloads on Kubernetes.

| Phase | Focus | Where it runs |
|---|---|---|
| 1. Foundations | AWS account baseline, Docker refresher, GitHub Actions, Python scripting | Laptop (WSL) + AWS |
| 2. Infrastructure as Code | Terraform: remote state, VPC, EC2 | AWS (eu-west-2) |
| 3. Kubernetes | k3s/kind locally, then EKS for focused sessions | ThinkCentre, then AWS |
| 4. CI/CD and GitOps | Build, push to ECR, Argo CD deploys | GitHub Actions + cluster |
| 5. Observability | Prometheus, Grafana, alerting | Cluster |
| 6. GPU | Hourly neocloud GPUs, Nvidia GPU Operator, inference, cost guardrails | Neocloud |
| 7. Capstone | AI agent / inference service, deployed end-to-end | Everything above |

## Layout

```
docs/decisions/   Architecture Decision Records (ADRs), numbered, never edited after "Accepted"
scripts/          Python and shell helpers (boto3)
terraform/        IaC, from phase 2
k8s/              Manifests / Helm values, from phase 3
diagrams/         Editable diagram sources (exported PDFs live outside the repo)
```

## Where everything else lives

- **Lab notes:** Notion, `infra-ascent` → Day 1, Day 2, ...
- **Learning modules:** Claude Docs, `infra-ascent Module 01 ...`
- **Diagrams:** PDF snapshots, `infra-ascent-architecture-vX.Y.pdf`

## Golden rules (cost)

1. Every session that creates paid resources ends with `terraform destroy` (or a manual check in the console).
2. Budget alerts stay on. Never ignore a budget email.
3. No long-lived access keys on the laptop. Use `aws login`.
4. Never enable AWS Organizations, Control Tower or IAM Identity Center while on the Free plan (see ADR 0002).

## Quick start

WSL (Ubuntu), repo at `~/projects/infra-ascent` (see ADR 0003):

```bash
aws login                                  # no browser? aws login --remote
aws sts get-caller-identity                # who am I?
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python scripts/whoami.py; echo "exit=$?"
```
