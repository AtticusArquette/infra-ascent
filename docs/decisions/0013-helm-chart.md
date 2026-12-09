# 0013: A Helm chart for the app, with a values file per environment

- **Status:** Accepted
- **Date:** 2026-12-09

## Context
Running the app twice, as dev and staging, with Kustomize means a folder of patches per
environment. There's also no record of what was deployed, and no one-command rollback of
config and manifests together.

## Options considered
1. **Kustomize overlays:** built into kubectl, no templating, but every difference is a patch,
   and `kubectl apply` keeps no history.
2. **Helm:** templates plus values files, and a release history in the cluster with
   `helm rollback`. The usual way third-party software is shipped, so worth knowing anyway.
3. **Both:** Helm renders, Kustomize patches the result. More moving parts than we need yet.

## Decision
Helm 4.3.3 and one chart in `charts/app`. `values.yaml` holds the defaults;
`values-dev.yaml` and `values-staging.yaml` hold only what differs. Every object is named after
the release, and the selector includes `app.kubernetes.io/instance`, so releases in the same
namespace never pick up each other's pods. A `checksum/config` annotation rolls the pods when
config changes. The Secret stays out of the chart. CI lints the chart and renders it for each
environment into the same kubeconform and house-rules checks.

## Consequences
- For now the app's manifests exist twice: in `k8s/app` (used by the smoke test) and in the
  chart. They must be changed together until the smoke test moves to the chart and `k8s/app`
  is deleted.
- Helm keeps each release's history as Secrets in the namespace (`sh.helm.release.v1.*`).
- Both releases share one hand-made Secret and the one Traefik, which only watches
  `infra-ascent`.
