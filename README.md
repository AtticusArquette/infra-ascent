# infra-ascent

[![ci](https://github.com/AtticusArquette/infra-ascent/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/AtticusArquette/infra-ascent/actions/workflows/ci.yml)
[![terraform](https://github.com/AtticusArquette/infra-ascent/actions/workflows/terraform.yml/badge.svg?branch=main)](https://github.com/AtticusArquette/infra-ascent/actions/workflows/terraform.yml)
[![k8s](https://github.com/AtticusArquette/infra-ascent/actions/workflows/k8s.yml/badge.svg?branch=main)](https://github.com/AtticusArquette/infra-ascent/actions/workflows/k8s.yml)
[![gitops](https://github.com/AtticusArquette/infra-ascent/actions/workflows/gitops.yml/badge.svg?branch=main)](https://github.com/AtticusArquette/infra-ascent/actions/workflows/gitops.yml)
[![secrets](https://github.com/AtticusArquette/infra-ascent/actions/workflows/secrets.yml/badge.svg?branch=main)](https://github.com/AtticusArquette/infra-ascent/actions/workflows/secrets.yml)
[![OpenSSF Scorecard](https://api.securityscorecards.dev/projects/github.com/AtticusArquette/infra-ascent/badge)](https://scorecard.dev/viewer/?uri=github.com/AtticusArquette/infra-ascent)
[![licence](https://img.shields.io/github/license/AtticusArquette/infra-ascent)](LICENSE)

![Terraform](https://img.shields.io/badge/Terraform-844FBA?logo=terraform&logoColor=white)
![Kubernetes](https://img.shields.io/badge/Kubernetes-326CE5?logo=kubernetes&logoColor=white)
![Helm](https://img.shields.io/badge/Helm-0F1689?logo=helm&logoColor=white)
![Argo CD](https://img.shields.io/badge/Argo_CD-EF7B4D?logo=argo&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)
![Prometheus](https://img.shields.io/badge/Prometheus-E6522C?logo=prometheus&logoColor=white)
![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-2088FF?logo=githubactions&logoColor=white)

A DevOps platform built from scratch in the open: Terraform, Kubernetes, Helm, GitOps with Argo CD, secrets management, CI/CD with environment promotion, and observability. Every decision is written down as an ADR, and every outage I caused is written up.

It runs entirely on a laptop for free (kind in WSL, moto for AWS). Real AWS (EKS) is the final phase, and only starts once cost guardrails are in place ([ADR 0004](docs/decisions/0004-local-first.md)).

## What it demonstrates

- **Infrastructure as Code:** Terraform with remote S3 state and native locking, reusable modules, `moved` blocks for refactors, and `fmt`/`validate`/`plan` on every PR.
- **Kubernetes:** a multi-node kind cluster, Helm chart with probes and per-environment values, Traefik ingress, rolling updates and rollback.
- **GitOps:** Argo CD app of apps with sync waves. Git is the only way anything changes in the cluster.
- **Promotion between environments:** `dev` follows `main`; `staging` is pinned to a full commit SHA by `scripts/promote.py`, so a rollback is a `git revert`.
- **Secrets:** Sealed Secrets, so encrypted secrets live in git and plaintext never does, enforced by CI and pre-commit.
- **CI/CD:** GitHub Actions for lint and tests, image build, smoke test on a throwaway kind cluster, image scan, gitleaks over the full history, and push to GHCR. Dependabot keeps it all current.
- **Observability:** Prometheus and Grafana, with the app exposing `/metrics` through a ServiceMonitor.
- **Rebuildable:** one command takes a machine with no cluster to everything Synced and Healthy in about 7 minutes.

## How a change reaches staging

```mermaid
flowchart LR
  PR[Pull request] --> CI[GitHub Actions<br/>lint, test, build,<br/>smoke test on kind,<br/>scan, gitleaks]
  CI -->|checks pass,<br/>squash merge| main[(main)]
  main -->|CI on main| GHCR[(GHCR image)]
  main --> Argo[Argo CD<br/>app of apps]
  Argo --> dev[dev<br/>tracks main]
  main -->|scripts/promote.py<br/>pins a commit SHA| pin[(staging pin)]
  pin --> Argo
  Argo --> staging[staging<br/>pinned SHA]
```

## Quick start

Needs Docker, kind, kubectl and Helm in Linux or WSL2.

```bash
./scripts/bootstrap_dev.sh                  # creates the kind cluster, installs Argo CD, loads images
kubectl -n argocd get applications -w       # watch the sync waves bring everything up
kind delete cluster --name ascent           # tear it all down
```

The sealed secrets in `gitops/` are encrypted to my cluster's key. On your own cluster, re-seal them with your own key ([ADR 0015](docs/decisions/0015-sealed-secrets.md)).

The day-by-day build, including the Terraform and moto phases, is in [docs/runbook.md](docs/runbook.md).

## Decisions (ADRs)

| # | Decision |
|---|---|
| [0001](docs/decisions/0001-chose-aws.md) | AWS as the target cloud |
| [0002](docs/decisions/0002-account-baseline.md) | Account baseline |
| [0003](docs/decisions/0003-wsl-workstation.md) | WSL workstation ([lab-setup](https://github.com/AtticusArquette/lab-setup)) |
| [0004](docs/decisions/0004-local-first.md) | Local first: moto and kind, AWS last |
| [0005](docs/decisions/0005-github-actions-ci.md) | GitHub Actions for CI |
| [0006](docs/decisions/0006-terraform.md) | Terraform |
| [0007](docs/decisions/0007-remote-state.md) | Remote state in S3 with locking |
| [0008](docs/decisions/0008-modules.md) | Terraform modules |
| [0009](docs/decisions/0009-terraform-ci.md) | Terraform in CI |
| [0010](docs/decisions/0010-kind-local-kubernetes.md) | kind for local Kubernetes |
| [0011](docs/decisions/0011-config-secrets-ingress.md) | Config, secrets and ingress |
| [0012](docs/decisions/0012-smoke-test-on-kind.md) | Smoke test on kind in CI |
| [0013](docs/decisions/0013-helm-chart.md) | Helm chart |
| [0014](docs/decisions/0014-argocd-gitops.md) | Argo CD for GitOps |
| [0015](docs/decisions/0015-sealed-secrets.md) | Sealed Secrets |
| [0016](docs/decisions/0016-app-of-apps.md) | App of apps |
| [0017](docs/decisions/0017-staging-promotion.md) | Staging promotion by pinned commit |
| [0018](docs/decisions/0018-monitoring.md) | Monitoring |
| [0019](docs/decisions/0019-openssf-scorecard.md) | Supply-chain security score (OpenSSF Scorecard) |

## Things that broke

- **Argo CD went `Unknown` on library Wi-Fi.** `ComparisonError: DeadlineExceeded`: the network blocked outbound port 22. A `timeout`-wrapped `ssh -T` test told blocked (exit 124) apart from auth failures (255). Fix: pull over `ssh.github.com:443`.
- **Sync waves moved on too early.** A child Application reported Healthy while still OutOfSync mid-creation, so the root started the next wave before the previous one had landed. Fix: a custom health check that needs Synced *and* Healthy.
- **A fix vanished in a revert.** Reverting a PR also took out an unrelated fix that had been merged with it. Lesson: one change per PR, and check git rather than memory before saying something is fixed.
- **The build cache hid a security patch.** Trivy failed CI on a HIGH `shadow-utils` CVE that Debian had already fixed, even though the Dockerfile runs `apt-get upgrade`. That layer was coming from the GitHub Actions build cache (`CACHED`), because the base image digest hadn't changed, so the upgrade never ran, and the weekly rebuild meant to catch exactly this was doing nothing. Fix: a daily `OS_PATCH_DATE` build arg that busts just that layer. Lesson: a cached `RUN apt-get upgrade` is a no-op.
- **AWS refused a fresh Free plan account.** Rather than wait, the project went local-first on moto and kind ([ADR 0004](docs/decisions/0004-local-first.md)), which also made every lab free and repeatable.

## Roadmap

1. Foundations ✅ 2. Infrastructure as Code ✅ 3. Kubernetes ✅ 4. CI/CD and GitOps ✅ 5. Observability (in progress)
6. GPU workloads: NVIDIA GPU Operator, inference, cost guardrails on hourly GPUs
7. AWS: the same Terraform and pipelines on EKS, behind budget actions, a deny-spend policy and anomaly detection
