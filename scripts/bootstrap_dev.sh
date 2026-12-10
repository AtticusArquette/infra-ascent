#!/usr/bin/env bash
# Rebuild the dev environment on a new kind cluster from git plus one key (ADR 0015).
# No "kubectl create secret" anywhere: every Secret comes from a SealedSecret in git.
#
# Before running:
#   kind create cluster --config k8s/kind-config.yaml
#   docker compose build app && kind load docker-image infra-ascent-app:0.1.0 --name ascent
# Needs: the sealing key in ~/.secrets/infra-ascent (scripts/sealing_key.sh)
#        and main on GitHub holding the SealedSecrets, because Argo CD reads main, not your laptop.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"

k() { kubectl --context kind-ascent "$@"; }

echo "==> 1/6 namespace and Traefik"
k apply -f k8s/namespace.yaml
k apply -f k8s/traefik/traefik.yaml

echo "==> 2/6 sealing key (before the controller, or it makes a key of its own)"
scripts/sealing_key.sh load

echo "==> 3/6 Sealed Secrets controller"
k apply --server-side -k gitops/sealed-secrets
k wait --for=condition=Established crd/sealedsecrets.bitnami.com --timeout=60s
k -n kube-system rollout status deploy/sealed-secrets-controller --timeout=180s

echo "==> 4/6 Argo CD (first run on a new cluster: a few minutes of image pulls)"
k apply --server-side --force-conflicts -k gitops/argocd
k wait --for=condition=Established crd/applications.argoproj.io --timeout=60s
k -n argocd rollout status deploy/argocd-repo-server --timeout=600s

echo "==> 5/6 Argo CD's repo key, sealed in git"
k apply -f gitops/bootstrap/
for _ in $(seq 30); do
  k -n argocd get secret repo-infra-ascent >/dev/null 2>&1 && break
  sleep 2
done
k -n argocd get secret repo-infra-ascent >/dev/null # fails the script if it never appeared

echo "==> 6/6 Applications"
k apply -f gitops/apps/

echo
echo "Done. Argo CD takes it from here. Watch with:"
echo "  kubectl -n argocd get applications -w"
