#!/usr/bin/env bash
# Rebuild the dev environment on a new kind cluster from git plus one key (ADRs 0015, 0016).
# Only what must exist before Argo CD can read git is applied here. Everything else
# (namespace, Traefik, the app, its Secrets, even Argo CD's own settings) comes from the root
# Application in gitops/root.yaml.
#
# Before running:
#   kind create cluster --config k8s/kind-config.yaml
#   docker compose build app && kind load docker-image infra-ascent-app:0.2.0 --name ascent
# Needs: the sealing key in ~/.secrets/infra-ascent (scripts/sealing_key.sh)
#        and main on GitHub holding what you want deployed: Argo CD reads main, not your laptop.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
START=$SECONDS # bash counts seconds since the shell started; the difference is our run time

k() { kubectl --context kind-ascent "$@"; }

echo "==> 0/5 images onto the nodes (pulled once on the laptop, then copied locally)"
scripts/preload_images.sh

# The chain: Argo CD can't read the private repo without its key -> the key is a SealedSecret
# -> unsealing it needs the controller -> the controller needs the sealing key.
echo "==> 1/5 sealing key (before the controller, or it makes a key of its own)"
scripts/sealing_key.sh load

echo "==> 2/5 Sealed Secrets controller (Argo CD takes it over later)"
k apply --server-side -k gitops/sealed-secrets
k wait --for=condition=Established crd/sealedsecrets.bitnami.com --timeout=60s
k -n kube-system rollout status deploy/sealed-secrets-controller --timeout=180s

echo "==> 3/5 Argo CD"
k apply --server-side --force-conflicts -k gitops/argocd
k wait --for=condition=Established crd/applications.argoproj.io --timeout=60s
k -n argocd rollout status deploy/argocd-repo-server --timeout=600s

echo "==> 4/5 Argo CD's repo key, sealed in git"
k apply -f gitops/bootstrap/
for _ in $(seq 30); do
  k -n argocd get secret repo-infra-ascent >/dev/null 2>&1 && break
  sleep 2
done
k -n argocd get secret repo-infra-ascent >/dev/null # fails the script if it never appeared

echo "==> 5/5 the root Application"
k apply -f gitops/root.yaml

echo
echo "Done in $(( (SECONDS - START) / 60 ))m$(( (SECONDS - START) % 60 ))s. Argo CD builds the rest in sync waves. Watch with:"
echo "  kubectl -n argocd get applications -w"
