# 0006: Terraform (not OpenTofu), one file per concern, local state for now

- **Status:** Accepted
- **Date:** 2026-12-06

## Context
Phase 2 starts Infrastructure as Code. HashiCorp moved Terraform to the Business Source
License in 2023; OpenTofu is the open-source (MPL) fork under the Linux Foundation and reads
the same HCL. Everything runs against moto until Phase 7 (ADR 0004).

## Options considered
1. **Terraform 1.17 + hashicorp/aws 6.x:** most job listings, docs and examples; free for this use.
2. **OpenTofu 1.13:** open-source licence, near drop-in compatible, extra features such as state encryption.

## Decision
Terraform, pinned with `required_version >= 1.14` and `hashicorp/aws ~> 6.75`, with the
`.terraform.lock.hcl` committed. Configuration lives in `terraform/local/`, split by concern
(`network.tf`, `storage.tf`, `iam.tf`, plus `versions.tf`, `providers.tf`, `variables.tf`,
`outputs.tf`). Every moto-specific line is marked `LOCAL ONLY`.

## Consequences
- Switching to OpenTofu later is mostly `tofu` instead of `terraform`; worth trying as an exercise.
- State is a local `terraform.tfstate` file (git-ignored) for Day 5. Remote state in S3 with
  locking comes next, and is a prerequisite for CI running Terraform.
- Phase 7 copies `terraform/local/` to `terraform/aws/` and deletes the `LOCAL ONLY` lines.
