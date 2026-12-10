# 0017: Staging in its own namespace, promoted by pinning a commit

- **Status:** Accepted
- **Date:** 2026-12-10

## Context
Until now dev was the only environment Argo CD deployed. A change merged to main went straight
to it, and nothing showed that a change had worked somewhere before it went further. The chart
already had `values-staging.yaml` from Day 12, deployed by hand into dev's namespace.

## Options considered
1. **A branch per environment** (`staging`, `prod`): promotion is a merge between branches. The
   branches drift apart, hotfixes have to be merged several ways, and the diff between
   environments is hard to read.
2. **A tag per release, followed by staging:** a tag can be moved, so what runs can change without
   a commit (the reason everything else here is pinned by SHA).
3. **staging pins a full commit SHA:** promotion is a one-line PR moving the pin; rollback is the
   same with an older SHA. Everything at that commit moves together.
4. **Image tags per environment** (the common pattern with a registry): promotion copies an image
   tag. We load images by hand into kind with one tag, so this waits for a registry.

## Decision
Option 3. `gitops/apps/staging.yaml` deploys `charts/app` with `values-staging.yaml` into its own
namespace, `infra-ascent-staging` (restricted Pod Security), from a pinned full SHA.
`scripts/promote.py` moves the pin to the commit dev runs, and refuses unless dev is Synced and
Healthy; it shows the commits and chart files that the promotion brings. `check_apps.py` (with full
history in CI) accepts `main` or a full SHA that reached main, and nothing else.
`staging-secrets` follows main: Secrets belong to an environment and are never promoted. Traefik
gets the same Role in the new namespace.

## Consequences
- A merge reaches dev in minutes and staging only by a reviewed promotion PR; `git log` shows every
  promotion and rollback.
- `values-staging.yaml` is pinned too: a staging-only setting also needs a merge, then a promotion.
- Each environment needs its own SealedSecrets, sealed for its namespace (strict scope).
- A new environment means a namespace, a Traefik Role, a Secrets app and an app.
  ApplicationSet becomes worth it around the third environment.
- Production, image promotion through a registry, and automated promotion come later.
