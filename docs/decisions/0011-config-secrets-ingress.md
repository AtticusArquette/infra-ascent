# 0011: Generated ConfigMaps, hand-made Secrets, Traefik for ingress, manifest checks in CI

- **Status:** Accepted
- **Date:** 2026-12-08

## Context
Day 9 had its one setting inside the Deployment, no secrets, and no way in except
`kubectl port-forward`. Nothing checked the manifests before they reached a cluster.

## Options considered
1. **Ingress controller:** ingress-nginx (retired March 2026, no more security fixes), Traefik
   (maintained, also what k3s ships with), or Gateway API straight away (the successor to
   Ingress, but more objects to learn at once).
2. **Config:** a plain ConfigMap (pods keep old env vars until restarted) or Kustomize's
   configMapGenerator (a new name per change, so pods roll by themselves).
3. **Secrets:** plain YAML in git (base64 is not encryption), created by hand, or an encrypted or
   external store (SOPS, Sealed Secrets, External Secrets).

## Decision
- Traefik v3.8.1 from one plain manifest, NodePort 30080, reached on `127.0.0.1:8088`.
  Its access is limited to the `infra-ascent` namespace instead of cluster-wide Secrets.
- configMapGenerator for settings.
- The `app-secrets` Secret is created with kubectl, mounted as a file, and never committed.
- `k8s.yml` runs kubeconform (schemas) and `scripts/check_manifests.py` (our own rules).
- A 5-second preStop sleep, so a pod keeps serving while it is removed from routing.

## Consequences
- A new cluster needs the Secret created before the app pods can start.
- Old generated ConfigMaps stay in the cluster until deleted (harmless; rollbacks need them).
- Hand-made Secrets don't work with GitOps: Phase 4 has to pick an encrypted or external store.
- HTTP only for now. TLS and Gateway API are later steps.
