#!/usr/bin/env bash
# Copy every image the platform needs onto the kind nodes before anything asks for them.
# Each image is pulled once to the laptop (skipped if Docker already has it), then copied
# onto the nodes locally: no registry, no internet, seconds not minutes.
# The list comes from the manifests themselves, so a version bump in git is picked up here too:
#   - kustomize output for Argo CD and Sealed Secrets, and Traefik's manifests
#   - every Helm chart source in gitops/apps (chart, exact version and our values files),
#     rendered with helm template (ADR 0018)
#
# Why save + image-archive, not `kind load docker-image`: most of these images are
# multi-platform, and the laptop holds only its own platform's layers. kind load exports the
# whole index and imports it with --all-platforms, so the node looks for (say) arm64 layers that
# were never pulled: "ctr: content digest ... not found". Saving one platform avoids that.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
CLUSTER=${CLUSTER:-ascent}
PLATFORM=${PLATFORM:-linux/amd64}

# One line per Helm chart source: repoURL chart version namespace release valuefile...
chart_sources() {
  python3 - <<'PY'
import glob
import yaml

for path in sorted(glob.glob("gitops/apps/*.yaml")):
    app = yaml.safe_load(open(path))
    spec = app.get("spec") or {}
    for src in spec.get("sources") or []:
        if "chart" not in src:
            continue
        helm = src.get("helm") or {}
        values = [v.split("/", 1)[1] for v in helm.get("valueFiles") or [] if v.startswith("$")]
        release = helm.get("releaseName") or app["metadata"]["name"]
        namespace = spec["destination"]["namespace"]
        print(src["repoURL"], src["chart"], src["targetRevision"], namespace, release, *values)
PY
}

rendered() {
  kubectl kustomize gitops/argocd
  kubectl kustomize gitops/sealed-secrets
  cat k8s/traefik/*.yaml
  while read -r repo chart version namespace release values; do
    args=()
    for v in $values; do args+=(-f "$v"); done
    helm template "$release" "$chart" --repo "$repo" --version "$version" \
      --namespace "$namespace" --skip-tests "${args[@]}"
  done < <(chart_sources)
}

mapfile -t images < <(
  rendered | sed -nE \
    -e 's/^[[:space:]-]*image:[[:space:]]*"?([^"[:space:]]+)"?.*/\1/p' \
    -e 's/.*--prometheus-config-reloader=([^"[:space:]]+).*/\1/p' |
    sort -u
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
