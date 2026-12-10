# GitOps with Argo CD and Sealed Secrets (ADRs 0014, 0015)

Git is the only way to change what runs. Argo CD watches `main` and keeps the cluster matching it.
Secrets are in git too, encrypted as SealedSecrets: only a cluster holding the sealing key can
read them.

## Rebuild dev from nothing

```bash
kind create cluster --config k8s/kind-config.yaml
docker compose build app && kind load docker-image infra-ascent-app:0.1.0 --name ascent
scripts/bootstrap_dev.sh
kubectl -n argocd get applications -w   # dev and dev-secrets reach Synced / Healthy
```

`bootstrap_dev.sh` needs the sealing key in `~/.secrets/infra-ascent`. Lost it? Restore it from
Proton Drive. If it's gone for good, nothing in git can be decrypted again: run
`scripts/sealing_key.sh create` and re-seal every Secret with new values.

## Layout

| Path | What | Applied by |
|---|---|---|
| `argocd/` | Argo CD v3.6.4, pinned by commit SHA | `bootstrap_dev.sh` |
| `sealed-secrets/` | the controller (v0.41.2, vendored) and the public sealing cert | `bootstrap_dev.sh` |
| `bootstrap/` | Argo CD's repo key, sealed: Argo CD can't fetch the key it needs to read git | `bootstrap_dev.sh` |
| `apps/` | the Applications: `dev` (the chart), `dev-secrets` | `bootstrap_dev.sh`, then Argo CD |
| `secrets/dev/` | the app's SealedSecrets | Argo CD (`dev-secrets`) |

## Seal a Secret

No cluster needed: sealing uses only the public cert in this folder.

```bash
kubectl create secret generic app-secrets -n infra-ascent \
  --from-literal=api-token="$(openssl rand -hex 16)" --dry-run=client -o yaml |
  kubeseal --cert gitops/sealed-secrets/sealing-cert.pem -o yaml > gitops/secrets/dev/app-secrets.yaml
```

The name and namespace are part of the encryption: a SealedSecret only unseals as that Secret
in that namespace. To change a value, seal it again and merge.

## Argo CD UI

`kubectl -n argocd port-forward svc/argocd-server 8443:443`, then https://localhost:8443
(user `admin`; password: `kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath='{.data.password}' | base64 -d`).

Don't run `scripts/smoke_k8s.sh` on this cluster: it would `helm upgrade` the release Argo CD owns.
