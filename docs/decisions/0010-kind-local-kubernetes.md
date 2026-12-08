# 0010: kind for local Kubernetes, images loaded directly, restricted pod security

- **Status:** Accepted
- **Date:** 2026-12-08

## Context
Phase 3 runs the app on Kubernetes. ADR 0004 keeps everything local and free until Phase 7 (EKS).
The ThinkCentre for a k3s home cluster isn't set up yet. The app image in GHCR is private.

## Options considered
1. **kind (Kubernetes in Docker):** a multi-node cluster as Docker containers, created and deleted
   in a minute; the upstream conformance-test tool, so it behaves like real Kubernetes.
2. **minikube:** similar, more add-ons, usually one node.
3. **k3s on the ThinkCentre:** a real always-on cluster on its own hardware; later.

## Decision
kind v0.33.0 with node image `kindest/node:v1.37.0` pinned by digest, 1 control plane + 2 workers
(`k8s/kind-config.yaml`). kubectl 1.37 from the pkgs.k8s.io apt repo. The app image is built
locally and copied onto the nodes with `kind load docker-image`, so no registry credentials are
needed. Manifests in `k8s/app/` applied with `kubectl apply -k`. The namespace enforces the
`restricted` Pod Security Standard.

## Consequences
- `kind delete cluster --name ascent` removes everything; nothing persists between sessions.
- After rebuilding the image, it has to be loaded again (`kind load docker-image ...`).
- Pulling from private GHCR needs an imagePullSecret: a later day, together with a registry
  workflow closer to Phase 7 (ECR).
- k3s on the ThinkCentre stays an option for an always-on cluster.
