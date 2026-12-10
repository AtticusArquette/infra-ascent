#!/usr/bin/env bash
# The Sealed Secrets key pair, kept OUTSIDE git (ADR 0015).
#
#   scripts/sealing_key.sh create   once ever: make the key pair
#   scripts/sealing_key.sh load     on every new cluster, BEFORE installing the controller
#
# The private key stays in ~/.secrets/infra-ascent (back it up to Proton Drive). The public cert
# is copied to gitops/sealed-secrets/sealing-cert.pem and committed: anyone can seal with it, and
# only a cluster holding the private key can unseal.
set -euo pipefail

DIR="${SEALING_KEY_DIR:-$HOME/.secrets/infra-ascent}"
KEY="$DIR/sealing-key.key"
CRT="$DIR/sealing-key.crt"
REPO_CERT="$(git rev-parse --show-toplevel)/gitops/sealed-secrets/sealing-cert.pem"

k() { kubectl --context kind-ascent "$@"; }

case "${1:-}" in
  create)
    if [[ -e "$KEY" ]]; then
      echo "$KEY already exists. Not overwriting it: every SealedSecret in git depends on it." >&2
      exit 1
    fi
    install -d -m 700 "$DIR"
    # umask 077 in a subshell: the key file is created readable by you only, from the first byte.
    (
      umask 077
      openssl req -x509 -nodes -newkey rsa:4096 -days 3650 \
        -keyout "$KEY" -out "$CRT" -subj "/CN=sealed-secret/O=infra-ascent" 2>/dev/null
    )
    cp "$CRT" "$REPO_CERT"
    echo "Private key: $KEY  <- back this up to Proton Drive, never commit it"
    echo "Public cert: $REPO_CERT  <- commit this"
    openssl x509 -in "$CRT" -noout -fingerprint -sha256
    ;;
  load)
    if [[ ! -r "$KEY" ]]; then
      echo "No key at $KEY. Restore it from your backup (or, for a brand new setup: $0 create)." >&2
      exit 1
    fi
    # The label is how the controller finds keys. create | label | apply is idempotent: running
    # it twice changes nothing.
    k -n kube-system create secret tls sealing-key --cert="$CRT" --key="$KEY" \
        --dry-run=client -o yaml |
      k label --local -f - sealedsecrets.bitnami.com/sealed-secrets-key=active -o yaml |
      k apply -f -
    ;;
  *)
    echo "usage: $0 create|load" >&2
    exit 2
    ;;
esac
