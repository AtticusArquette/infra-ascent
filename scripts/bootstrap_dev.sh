#!/usr/bin/env bash
# Rebuild the dev environment on a new kind cluster from git plus one key (ADRs 0015, 0016).
# Only what must exist before Argo CD can read git is applied here. Everything else
# (namespace, Traefik, the app, its Secrets, even Argo CD's own settings) comes from the root
# Application in gitops/root.yaml.
#
# Run from anywhere in the repo: ./scripts/bootstrap_dev.sh  (safe to run again on a live cluster)
# Needs: the sealing key in ~/.secrets/infra-ascent (scripts/sealing_key.sh),
#        the app image(s) built locally (docker compose build app; step 1 says if one is missing),
#        and main on GitHub holding what you want deployed: Argo CD reads main, not your laptop.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
START=$SECONDS # bash counts seconds since the shell started; the difference is our run time
CLUSTER=${CLUSTER:-ascent}

k() { kubectl --context "kind-$CLUSTER" "$@"; }

echo "==> 0/6 kind cluster '$CLUSTER'"
if kind get clusters 2>/dev/null | grep -qx "$CLUSTER"; then
  echo "  already there, using it"
else
  kind create cluster --name "$CLUSTER" --config k8s/kind-config.yaml
fi

echo "==> 1/6 images onto the nodes (platform: pulled once, then copied; app: from local Docker)"
CLUSTER=$CLUSTER scripts/preload_images.sh
CLUSTER=$CLUSTER scripts/load_app_images.sh

# The chain: Argo CD can't read the private repo without its key -> the key is a SealedSecret
# -> unsealing it needs the controller -> the controller needs the sealing key.
echo "==> 2/6 sealing key (before the controller, or it makes a key of its own)"
scripts/sealing_key.sh load

echo "==> 3/6 Sealed Secrets controller (Argo CD takes it over later)"
k apply --server-side -k gitops/sealed-secrets
k wait --for=condition=Established crd/sealedsecrets.bitnami.com --timeout=60s
k -n kube-system rollout status deploy/sealed-secrets-controller --timeout=180s

echo "==> 4/6 Argo CD"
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

echo "==> 6/6 the root Application"
k apply -f gitops/root.yaml

echo
echo "Done in $(( (SECONDS - START) / 60 ))m$(( (SECONDS - START) % 60 ))s. Argo CD builds the rest in sync waves. Watch with:"
echo "  kubectl -n argocd get applications -w"
