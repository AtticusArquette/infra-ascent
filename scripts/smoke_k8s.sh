#!/usr/bin/env bash
# Deploy the app's Helm chart (the dev release) to the local kind cluster and prove it works.
# The same script runs in CI and on your machine. Safe to run again: every step is idempotent.
#
# Needs:     kind, kubectl, helm
# Before it: kind create cluster --config k8s/kind-config.yaml
#            docker compose build app && kind load docker-image infra-ascent-app:0.2.0 --name ascent
# Usage:     scripts/smoke_k8s.sh
set -euo pipefail # stop on an error, on an unset variable, or if any part of a pipe fails
cd "$(dirname "$0")/.." # the repo root, wherever you call this from

URL=http://dev.app.localhost:8088
RELEASE=dev
NS=infra-ascent
WORK=$(mktemp -d)

# Always name the cluster, so this can never deploy to whatever kubectl happens to point at.
k() { kubectl --context kind-ascent "$@"; }
h() { helm --kube-context kind-ascent "$@"; }

# Runs on every exit. On a failure, print what you'd look at first: in CI the cluster is gone
# a minute later, so this output is all you get.
finish() {
  local code=$?
  touch "$WORK/stop" # ends the request loop in step 4
  wait
  if [ "$code" -ne 0 ]; then
    echo "--- FAILED (exit $code). Pods, warnings and logs:"
    k get pods -A -o wide || true
    k -n "$NS" get endpointslices || true
    k get events -A --field-selector type=Warning --sort-by=.lastTimestamp | tail -15 || true
    k -n "$NS" logs "deploy/$RELEASE" --tail=15 || true
    h -n "$NS" history "$RELEASE" || true
    k -n traefik logs deploy/traefik --tail=15 || true
  fi
  rm -rf "$WORK"
}
trap finish EXIT

echo "1. Deploy"
k apply -f k8s/namespace.yaml
# Create the Secret only if it isn't there, so a second run keeps the same value.
k -n "$NS" get secret app-secrets >/dev/null 2>&1 ||
  k -n "$NS" create secret generic app-secrets --from-literal=api-token="$(openssl rand -hex 16)"
k apply -f k8s/traefik/traefik.yaml
k -n traefik rollout status deploy/traefik --timeout=180s
# "upgrade --install" installs the first time and upgrades after that, so it's safe to repeat.
h upgrade --install "$RELEASE" charts/app -n "$NS" -f "charts/app/values-$RELEASE.yaml" --wait --timeout 3m

echo "1b. helm test: the Service answers from inside the cluster"
h test "$RELEASE" -n "$NS" --logs

echo "2. Wait for the app to answer through Traefik"
for attempt in $(seq 1 30); do
  code=$(curl -s -o /dev/null -m 2 -w '%{http_code}' "$URL/readyz" || true)
  [ "$code" = 200 ] && break
  [ "$attempt" = 30 ] && { echo "FAIL: still HTTP $code after 30 tries"; exit 1; }
  sleep 2
done

echo "3. Both pods take traffic"
# Retry: Traefik can start while only one pod is ready, and it waits about 2 seconds between
# updates to its routes, so the second pod may join a moment after the first one answers.
for attempt in $(seq 1 15); do
  for _ in $(seq 1 10); do curl -fsS -m 2 "$URL/info"; echo; done > "$WORK/info"
  pods=$(grep -o '"hostname":"[^"]*"' "$WORK/info" | sort -u | wc -l)
  [ "$pods" -ge 2 ] && break
  [ "$attempt" = 15 ] && { echo "FAIL: only $pods pod(s) answered after 15 tries"; exit 1; }
  sleep 2
done

echo "4. A rollout drops no requests"
while [ ! -e "$WORK/stop" ]; do
  curl -s -o /dev/null -m 2 -w '%{http_code}\n' "$URL/info" || true
  sleep 0.1
done > "$WORK/codes" &
k -n "$NS" rollout restart "deploy/$RELEASE"
k -n "$NS" rollout status "deploy/$RELEASE" --timeout=180s
sleep 8 # the last old pod is still in its 5-second preStop sleep
touch "$WORK/stop"
wait
sort "$WORK/codes" | uniq -c
total=$(wc -l < "$WORK/codes")
failed=$(grep -vc '^200$' "$WORK/codes" || true) # grep exits 1 when it counts 0: that's the good case
[ "$total" -gt 50 ] || { echo "FAIL: only $total requests sent, too few to prove anything"; exit 1; }
[ "$failed" -eq 0 ] || { echo "FAIL: $failed of $total requests failed"; exit 1; }

echo "PASS: $total requests during the rollout, 0 failed"
