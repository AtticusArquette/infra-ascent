# 0014: GitOps with Argo CD, pulling from the private repo with a read-only deploy key

- **Status:** Accepted
- **Date:** 2026-12-09

## Context
On Day 12 a `helm rollback` changed the cluster but not git, so the next upgrade would have
brought the bad value back. Anyone with kubectl can change the cluster, and nothing puts it back.

## Options considered
1. **Push from CI:** a workflow runs `helm upgrade` against the cluster. Simple, but CI needs
   cluster credentials, and changes made by hand stay until the next deploy.
2. **Argo CD:** runs in the cluster, pulls from git, shows every app's state in a UI, and undoes
   hand-made changes (self-heal). The most widely used GitOps tool.
3. **Flux:** the same idea, lighter and CLI-first, no built-in UI.

## Decision
Argo CD v3.6.4, installed from its own manifest pinned by commit SHA (`gitops/argocd`). One
Application, `dev`, follows `main` with automated sync, prune and self-heal. Argo CD reads the
private repo with an SSH deploy key that is read-only and limited to this one repo; the key is
created on the workstation and given to the cluster as a Secret, never committed.

## Consequences
- Merging to main deploys dev within about three minutes; reverting the commit undoes it.
- `helm list` shows nothing: Argo CD renders the chart and applies it, it doesn't use Helm releases.
  Helm test hooks are skipped.
- Two Secrets are still made by hand (`app-secrets`, the repo key). Encrypted secrets in git
  (SOPS or Sealed Secrets) are the next step, so a new cluster can be rebuilt from git alone.
- Staging and promotion between environments come later.
