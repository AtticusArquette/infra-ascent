# 0007: Remote state in S3 with native lockfile locking

- **Status:** Accepted
- **Date:** 2026-12-07

## Context
Day 5 kept state in a local `terraform.tfstate`. That breaks as soon as there is a second
writer (another machine, CI on Day 8): each copy believes something different about what
exists, and two applies at once can corrupt state. The file also contains resource details
that shouldn't sit unencrypted on a laptop.

## Options considered
1. **Local state:** simplest; one machine only, no locking, lost with the disk.
2. **S3 + DynamoDB lock table:** the classic pattern; now deprecated in Terraform's S3 backend.
3. **S3 with `use_lockfile = true`:** native locking (Terraform 1.10+) via a `.tflock` object
   written with a conditional PUT. One service instead of two; moto supports it.
4. **HCP Terraform / other remote backends:** hosted state and locking, but another account
   and service outside the AWS path this project is building towards.

## Decision
Option 3. A separate `terraform/bootstrap` stack (local state) creates a versioned, encrypted,
private state bucket with `prevent_destroy`. Each stack has an empty `backend "s3" {}` block
and a `<env>.s3.tfbackend` file passed with `terraform init -backend-config=...`.
State key per stack: `<env>/<stack>.tfstate`.

## Consequences
- Every stack after bootstrap needs moto up (or AWS) just to run `plan`.
- moto keeps everything in memory: `docker compose down` deletes the state bucket and every
  state file in it. Re-run bootstrap after restarting moto. On AWS the bucket is permanent.
- Bucket versioning gives a history of every state write, and is the way to recover a bad state.
- A stale lock (a killed `terraform` process) has to be cleared with `terraform force-unlock`.
- Phase 7: `aws.s3.tfbackend` next to `local.s3.tfbackend`; bootstrap is run once per account.
