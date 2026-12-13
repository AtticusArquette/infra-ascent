#!/usr/bin/env bash
# Load the app images that dev and staging will ask for onto the kind nodes.
# The app image is built on this laptop (docker compose build app) and never pushed to a
# registry, so preload_images.sh can't pull it: it has to be copied in from local Docker.
#
# Which tags? Each Application that deploys charts/app is rendered at the commit IT deploys
# (dev: main; staging: its pinned SHA) with its own values files. So after a promotion this
# loads exactly the right tags, with nothing hard-coded here.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
CLUSTER=${CLUSTER:-ascent}
APP_IMAGE=infra-ascent-app

# One line per app Application: revision release valuefile...
app_sources() {
  python3 - <<'PY'
import glob
import yaml

for path in sorted(glob.glob("gitops/apps/*.yaml")):
    app = yaml.safe_load(open(path))
    spec = app.get("spec") or {}
    src = spec.get("source") or {}
    if src.get("path") != "charts/app":
        continue
    helm = src.get("helm") or {}
    release = helm.get("releaseName") or app["metadata"]["name"]
    print(src["targetRevision"], release, *(helm.get("valueFiles") or []))
PY
}

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

images=()
while read -r rev release valuefiles; do
  # The chart exactly as that revision has it (a branch name or a full SHA both work).
  dir="$tmp/$release"
  mkdir -p "$dir"
  git archive "$rev" charts/app | tar -x -C "$dir"
  args=()
  for f in $valuefiles; do args+=(-f "$dir/charts/app/$f"); done
  while read -r image; do
    images+=("$image")
    echo "  $release@${rev:0:7} wants $image"
  done < <(helm template "$release" "$dir/charts/app" "${args[@]}" \
    | sed -n 's/^ *image: *"\{0,1\}\([^" ]*\)"\{0,1\} *$/\1/p' | grep "^$APP_IMAGE:" | sort -u)
done < <(app_sources)

missing=0
for image in $(printf '%s\n' "${images[@]}" | sort -u); do
  if ! docker image inspect "$image" >/dev/null 2>&1; then
    echo "MISSING $image: build it from a commit whose charts/app/Chart.yaml has that appVersion,"
    echo "        e.g. git worktree add /tmp/app-src <commit> && (cd /tmp/app-src && docker compose build app)"
    missing=1
    continue
  fi
  echo "  load   $image"
  # Built here for one platform only, so plain kind load works (preload_images.sh explains
  # why the multi-platform images from registries need save + image-archive instead).
  kind load docker-image "$image" --name "$CLUSTER" >/dev/null
done
exit "$missing"
