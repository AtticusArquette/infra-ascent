# 0015: Secrets in git, encrypted with Sealed Secrets and a key we keep ourselves

- **Status:** Accepted
- **Date:** 2026-12-10

## Context
After Day 14, git describes everything except two Secrets: `app-secrets` and Argo CD's repo key.
Both are typed in by hand on every new cluster, so the environment can't be rebuilt from git, and
the steps for doing it live in someone's shell history. Plaintext Secrets can't go in git:
base64 is encoding, not encryption.

## Options considered
1. **SOPS with age:** encrypts the values inside the YAML file; whoever holds the age key
   decrypts. Works for any file, not just Kubernetes, but Argo CD needs a plugin (KSOPS or
   helm-secrets) to decrypt while rendering, and every developer who edits a secret holds a key
   that can decrypt everything.
2. **Sealed Secrets:** a controller in the cluster holds the private key. `kubeseal` encrypts
   with the public cert, so sealing needs no secret and no cluster. Argo CD applies SealedSecrets
   like any other resource, no plugin.
3. **External Secrets Operator:** the cluster pulls values from a secret store (Vault, AWS
   Secrets Manager). Nothing secret in git at all, but it needs a store to run, and we have none
   locally.

## Decision
Sealed Secrets v0.41.2, controller manifest vendored into `gitops/sealed-secrets`.

- **We bring our own key** (`scripts/sealing_key.sh`): an RSA-4096 key pair made once with
  openssl. The private key lives in `~/.secrets/infra-ascent`, backed up to Proton Drive, never
  in git. The public cert is committed so anyone can seal.
- **Automatic key renewal is off** (`--key-renew-period=0`). A key the controller makes inside a
  throwaway kind cluster would be missing from the backup, and anything sealed with it would be
  lost with the cluster. We renew deliberately instead: new key, back it up, re-seal.
- `app-secrets` is applied by its own Argo CD Application, `dev-secrets`. Argo CD's repo key is
  sealed too, but applied by `bootstrap_dev.sh`, since Argo CD can't read git before it has it.

## Consequences
- A new cluster is `kind create` plus `scripts/bootstrap_dev.sh`. No Secret is typed by hand.
- The sealing key is now the one secret everything depends on ("secret zero"). Lose it and
  nothing in git decrypts: every value has to be made again and re-sealed. Leak it and everything
  in git history can be read, so treat it like a root password.
- A SealedSecret is bound to its name and namespace (strict scope). It can't be copied into
  another namespace to read it there.
- Renewing the sealing key doesn't change the secret values. Rotating a leaked token still means
  a new token, sealed again.
- CI's smoke test still makes its own throwaway `app-secrets`. CI never holds the sealing key.
- `scripts/check_secrets_in_git.py` runs on every PR and fails on plaintext Secrets or private keys.
- On AWS later, External Secrets with Secrets Manager is the likely replacement: the store becomes
  the source of truth, and IAM decides who can read it.
