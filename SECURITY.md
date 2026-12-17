# Security policy

infra-ascent is a learning and portfolio project, but security reports are taken seriously:
the same practices are meant to hold up in production.

## Reporting a vulnerability

Please **don't open a public issue** for a security problem.

Report it privately through GitHub: **Security → Report a vulnerability** on this repository
(private vulnerability reporting). Include what you found, how to reproduce it, and the impact
you think it has.

You'll get an acknowledgement within 5 working days, and an update on the fix or a decision
within 30 days.

## Scope

In scope:
- the application in `app/` and its container image (`ghcr.io/atticusarquette/infra-ascent-app`)
- the GitHub Actions workflows in `.github/workflows/`
- Terraform, Helm, Kubernetes and Argo CD configuration in this repo
- anything that could expose a secret, including a plaintext secret committed to git

Out of scope:
- third-party tools and base images (report those upstream; a fix here is a version bump)
- the local-only lab setup (kind, moto) running on your own machine

## Supported versions

Only the latest commit on `main` and the most recent image tag are supported.

## How this repo protects itself

- Every GitHub Action is pinned to a full commit SHA (ADR 0005); Dependabot keeps them current.
- Workflow tokens are least-privilege; CI never stores long-lived credentials.
- Images are scanned with Trivy and fail CI on fixable HIGH/CRITICAL vulnerabilities.
- gitleaks scans the full history; plaintext Kubernetes Secrets are blocked (ADR 0015).
- OpenSSF Scorecard measures all of the above weekly (ADR 0019).
