# 0005: GitHub Actions CI with SHA-pinned actions, pushing to GHCR with GITHUB_TOKEN

- **Status:** Accepted
- **Date:** 2026-12-06

## Context
Every change should be linted, tested, built, smoke-tested and scanned the same way, and only
images that pass should reach the registry. March 2026 showed that CI is itself a target: the
Trivy GitHub Action's version tags were repointed to credential-stealing code.

## Options considered
1. **Self-hosted runner** (as for acornhouse): free minutes, but the runner sits on my network and
   runs whatever a workflow says.
2. **GitHub-hosted runners, actions pinned by tag** (`@v7`): simple, but a tag can be moved.
3. **GitHub-hosted runners, actions pinned by full commit SHA**, Dependabot to bump them.

## Decision
Option 3.
- Jobs: `test` (ruff + pytest on Python 3.14) → `image` (build, smoke test, Trivy scan, push).
- Push only on `main`, version tags and the weekly schedule; pull requests build and scan but never push.
- Registry auth: the job's short-lived `GITHUB_TOKEN` with `packages: write`. No personal tokens stored as secrets.
- Workflow default `permissions: contents: read`; checkout with `persist-credentials: false`.
- Scanner: `aquasec/trivy:0.69.3` image run on a saved tar, not a marketplace action.
- Weekly scheduled rebuild picks up base-image and Debian security patches without a code change.

## Consequences
- Image tags: `sha-<7 chars>` (every build), `main`, `pr-<n>` (not pushed), and `X.Y.Z` from git tags `vX.Y.Z`.
- A new fixable HIGH/CRITICAL CVE fails the pipeline until the image is rebuilt or the dependency bumped.
- Dependabot PRs for actions and pip arrive weekly and must pass CI before merging.
- CI is the only publisher of images. The package pushed by hand on Day 2 refused the workflow
  (`permission_denied: write_package`) even after granting Actions access, so it was deleted and
  recreated by CI, which links it to this repo with write access.
