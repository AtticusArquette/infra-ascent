# 0009: Terraform in CI: fmt, validate and plan on pull requests, no apply yet

- **Status:** Accepted
- **Date:** 2026-12-08

## Context
Terraform changes so far were checked by hand on the workstation. A reviewer of a pull request
can't see what a change would do without checking it out and running `plan` themselves, and
nothing stops unformatted code or a missing lock file reaching `main`.

## Options considered
1. **Checks only (fmt, validate):** fast, no AWS needed, but says nothing about what changes.
2. **Plan in CI against moto, posted to the PR:** proves the code inits and plans against an
   AWS API on every PR. moto starts empty in each run, so the plan always shows every resource
   as new; it is not a diff against the real state.
3. **Plan and apply in CI against real AWS (OIDC role, real remote state):** the production
   pattern, and the plan is a true diff. Needs an AWS account, which waits for Phase 7 (ADR 0004).

## Decision
Option 2, in its own workflow `.github/workflows/terraform.yml`, run only when `terraform/**`
or the workflow itself changes. Job `check` runs `fmt -check` and `validate` (with
`init -backend=false -lockfile=readonly`); job `plan` starts moto from PyPI, bootstraps the
state bucket, runs `plan -detailed-exitcode`, writes the plan to the run summary and, on a
pull request, edits one PR comment. Terraform is pinned to 1.17.3, matching the workstation.
No `apply` in CI yet.

## Consequences
- Day-to-day Terraform changes go through a branch and a pull request, not straight to `main`.
- `concurrency` does not cancel a running Terraform job, so a future apply job can't be killed mid-run and leave a stale lock.
- `-lockfile=readonly` makes CI fail when someone forgets to commit `.terraform.lock.hcl` changes.
- Phase 7 adds: an OIDC role for GitHub Actions, `aws.s3.tfbackend`, a plan that is a real diff,
  and an `apply` job on `main` gated by a GitHub environment with required reviewers.
