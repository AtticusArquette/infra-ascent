# 0016: App of apps: Argo CD manages the platform and itself

- **Status:** Accepted
- **Date:** 2026-12-10

## Context
On Day 15 a rebuild from git left dev stuck at Progressing. A Traefik fix had been squashed into
an unrelated PR and went when that PR was reverted. Traefik was applied with `kubectl` from a
laptop, outside Argo CD, so nothing noticed that git and the cluster disagreed. The bootstrap
script also had to know the order of six steps by heart.

## Options considered
1. **Keep applying platform pieces by script:** simple, but drift stays invisible, as it was.
2. **App of apps:** a root Application deploys one Application per piece; sync waves order them.
3. **ApplicationSet:** generates Applications from a template (per folder, per cluster). Made for
   many similar apps or many clusters; we have one cluster and six different pieces.

## Decision
App of apps. `gitops/root.yaml` deploys every file in `gitops/apps`: `namespaces`,
`sealed-secrets` and `argocd` (wave -3), `traefik` (-2), `dev-secrets` (-1), `dev` (0).

- Argo CD gets back the health check for child Applications (a Lua check in `argocd-cm`), so the
  root app waits for each wave to be Healthy before starting the next. Argo CD dropped it in 1.8.
- Argo CD manages itself through the `argocd` Application: an upgrade is a PR that changes the
  pinned commit SHA.
- Platform Applications have `prune: false`. Pruning a Namespace deletes everything in it, and a
  bad commit must not be able to remove Argo CD, the thing that would apply the fix.
- Every Application retries a failed sync (5 times, backing off up to 3 minutes), because a first
  sync can race a controller that is still starting.
- The bootstrap keeps only what must exist before Argo CD can read git: the sealing key, the
  Sealed Secrets controller, Argo CD, its sealed repo key and the root Application.
- `scripts/check_apps.py` and a kustomize build run in CI (`gitops.yml`).

## Consequences
- A change made by hand to anything in the cluster is undone by self-heal, and anything missing
  from git shows as OutOfSync. The Day 15 Traefik bug can't hide again.
- `kubectl apply` on a managed object is now pointless; git is the only way to change the cluster.
- A broken commit to `gitops/argocd` can break Argo CD. Recovery is the bootstrap's
  `kubectl apply -k gitops/argocd` from a good commit, which is why the script keeps that step.
- The `default` AppProject still allows anything. Splitting platform and app projects, with
  limits on what each may deploy, comes with more apps or a second cluster.
