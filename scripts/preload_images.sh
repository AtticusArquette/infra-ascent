#!/usr/bin/env bash
# Copy every image the platform needs onto the kind nodes before anything asks for them.
# Each image is pulled once to the laptop (skipped if Docker already has it), then copied
# onto the nodes locally: no registry, no internet, seconds not minutes.
# The list comes from the manifests themselves, so a version bump in git is picked up here too.
#
# Why save + image-archive, not `kind load docker-image`: most of these images are
# multi-platform, and the laptop holds only its own platform's layers. kind load exports the
# whole index and imports it with --all-platforms, so the node looks for (say) arm64 layers that
# were never pulled: "ctr: content digest ... not found". Saving one platform avoids that.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
CLUSTER=${CLUSTER:-ascent}
PLATFORM=${PLATFORM:-linux/amd64}

mapfile -t images < <(
  {
    kubectl kustomize gitops/argocd
    kubectl kustomize gitops/sealed-secrets
    grep -rh 'image:' k8s/traefik
  } | sed -nE 's/^[[:space:]-]*image:[[:space:]]*"?([^"[:space:]]+)"?.*/\1/p' | sort -u
)

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

echo "Preloading ${#images[@]} images ($PLATFORM) onto kind cluster '$CLUSTER':"
for img in "${images[@]}"; do
  if docker image inspect "$img" >/dev/null 2>&1; then
    echo "  have   $img"
  else
    echo "  pull   $img"
    docker pull --quiet --platform "$PLATFORM" "$img" >/dev/null
  fi
  docker image save --platform "$PLATFORM" -o "$tmp/image.tar" "$img"
  kind load image-archive "$tmp/image.tar" --name "$CLUSTER" >/dev/null
done
echo "Preloaded."
