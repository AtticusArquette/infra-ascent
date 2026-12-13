# infra-ascent runbook (day by day)

![ci](https://github.com/AtticusArquette/infra-ascent/actions/workflows/ci.yml/badge.svg)

A hands-on DevOps learning path, from foundations to GPU workloads on Kubernetes.
Built locally for free; real AWS is the final transition (ADR 0004).

| Phase | Focus | Where it runs |
|---|---|---|
| 1. Foundations | Local AWS emulator, Docker refresher, GitHub Actions, Python scripting | WSL + moto |
| 2. Infrastructure as Code | Terraform: state, modules, VPC/S3/IAM against moto | WSL + moto |
| 3. Kubernetes | k3s (or kind) | ThinkCentre |
| 4. CI/CD and GitOps | Build, push to a registry, Argo CD deploys | GitHub Actions + k3s |
| 5. Observability | Prometheus, Grafana, alerting | k3s |
| 6. GPU | Hourly neocloud GPUs, Nvidia GPU Operator, inference, cost guardrails | Neocloud |
| 7. Transition to AWS | Same Terraform and pipelines on a real account: EKS, ECR, IAM, budgets | AWS (eu-west-2) |

## Layout

```
compose.yaml      Local stack: moto (AWS emulator, :5000) + the app (:8000)
app/              Demo FastAPI app every phase deploys (Dockerfile at repo root)
.github/          CI workflow (test, build, smoke test, scan, push to GHCR) and Dependabot
tests/            pytest tests for app/
docs/decisions/   Architecture Decision Records (ADRs), numbered, never edited after "Accepted"
scripts/          Python and shell helpers (boto3)
policies/         IAM policy documents (JSON), incl. the deny-spend guardrail for phase 7
terraform/bootstrap/  the S3 bucket that holds Terraform state (local state, run once)
terraform/local/      Terraform against moto (network.tf, storage.tf, iam.tf, ...)
terraform/modules/    reusable modules (network: VPC, subnets per AZ, routing, app security group)
k8s/                  kind cluster config, namespace and Traefik
diagrams/         Editable diagram sources (exported PDFs live outside the repo)
```

## Where everything else lives

- **Lab notes:** Notion, `infra-ascent` → Day 1, Day 2, ...
- **Learning modules:** Claude Docs, `infra-ascent Module 01 ...`
- **Diagrams:** PDF snapshots, `infra-ascent-architecture-vX.Y.pdf`

## Golden rules

1. Local first: nothing in phases 1-5 needs a cloud account or a card.
2. No credentials in git. The `local` profile uses dummy keys; real AWS (phase 7) uses `aws login`, never access keys.
3. Phase 7 starts only with the guardrails in place: budget alerts, budget action with `policies/deny-spend.json`, anomaly detection.

## Quick start (WSL)

```bash
docker compose up -d                       # start the emulator

# one-off: a 'local' AWS profile pointing at it
aws configure set region eu-west-2 --profile local
aws configure set endpoint_url http://localhost:5000 --profile local
aws configure set aws_access_key_id test --profile local
aws configure set aws_secret_access_key test --profile local

export AWS_PROFILE=local
aws sts get-caller-identity
aws s3 mb s3://hello-infra-ascent && aws s3 ls

python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python scripts/whoami.py; echo "exit=$?"
```

## The app (Day 2)

```bash
pip install -r requirements-dev.txt
ruff check . && ruff format --check .               # lint (same as CI)
python -m pytest -q                                  # tests (same as CI)
docker compose up -d --build app                     # build + run the image
curl -s localhost:8000/ && curl -s localhost:8000/info
```

## Ops scripts (Day 4)

```bash
python scripts/still_running.py --profile local                    # anything left running, every Region
python scripts/still_running.py --profile local --fail-on-findings # exit 2 if so (cron / CI)
python scripts/cost_check.py --profile local --budget 25           # month-to-date spend; exit 2 if over
```

## Terraform (Day 5, against moto)

```bash
docker compose up -d moto
cd terraform/local
terraform init        # downloads the AWS provider, writes .terraform.lock.hcl (commit it)
terraform fmt -check && terraform validate
terraform plan        # what would change
terraform apply       # make it so (type yes)
terraform output
terraform destroy     # remove it all; then: python ../../scripts/still_running.py --profile local
```

## Remote state (Day 6)

State lives in S3 (on moto) with native locking, not in a local file (ADR 0007).

```bash
docker compose up -d moto
cd terraform/bootstrap && terraform init && terraform apply    # once per fresh moto: the state bucket
cd ../local && terraform init -backend-config=local.s3.tfbackend
terraform plan
```

moto is in-memory: after `docker compose down`, run the bootstrap apply again before using `terraform/local`.

## Modules (Day 7)

`terraform/modules/network` builds the VPC; `terraform/local/network.tf` calls it (ADR 0008).
After adding or changing a module's `source`, run `terraform init` again.
`moves.tf` maps the old resource addresses to the module's, so the refactor replaced nothing.

## Terraform in CI (Day 8)

`.github/workflows/terraform.yml` runs on pull requests and pushes that touch `terraform/` (ADR 0009):
`fmt -check` and `validate`, then a `plan` against a moto server started inside the job.
On a pull request the plan is posted as a comment. moto starts empty, so the plan always shows
every resource as new; real diffs come with real AWS state in Phase 7.

## Kubernetes (Day 9, kind)

```bash
kind create cluster --config k8s/kind-config.yaml       # 3 nodes in Docker, about a minute
docker compose build app && kind load docker-image infra-ascent-app:0.1.0 --name ascent
kubectl apply -f k8s/namespace.yaml
kubectl -n infra-ascent create secret generic app-secrets --from-literal=api-token=test   # first time only
kubectl apply -f k8s/traefik/traefik.yaml
helm upgrade --install dev charts/app -n infra-ascent -f charts/app/values-dev.yaml --wait
curl http://dev.app.localhost:8088/info                 # or test the lot: scripts/smoke_k8s.sh
kind delete cluster --name ascent                       # remove it all
```
