# GitOps with Argo CD and Sealed Secrets (ADRs 0014, 0015, 0016)

Git is the only way to change what runs. Argo CD watches `main` and keeps the cluster matching it,
including Traefik, the Sealed Secrets controller and Argo CD itself (the app of apps). Secrets are
in git too, encrypted as SealedSecrets: only a cluster holding the sealing key can read them.

## Rebuild dev from nothing

```bash
kind create cluster --config k8s/kind-config.yaml
docker compose build app && kind load docker-image infra-ascent-app:0.1.0 --name ascent
scripts/bootstrap_dev.sh
kubectl -n argocd get applications -w   # all seven reach Synced / Healthy, in wave order
```

`bootstrap_dev.sh` needs the sealing key in `~/.secrets/infra-ascent`. Lost it? Restore it from
Proton Drive. If it's gone for good, nothing in git can be decrypted again: run
`scripts/sealing_key.sh create` and re-seal every Secret with new values.

## Layout

`bootstrap_dev.sh` applies only what must exist before Argo CD can read the private repo: the
sealing key, the Sealed Secrets controller, Argo CD, its sealed repo key and `root.yaml`. The root
Application then deploys `apps/`, lowest sync wave first, waiting for each wave to be Healthy.

| Wave | Application | Deploys | prune |
|---|---|---|---|
| -3 | `namespaces` | `k8s/namespace.yaml` | no |
| -3 | `sealed-secrets` | `sealed-secrets/` (controller v0.41.2, vendored) | no |
| -3 | `argocd` | `argocd/` (Argo CD v3.6.4 managing itself) | no |
| -2 | `traefik` | `k8s/traefik/` | no |
| -1 | `dev-secrets` | `secrets/dev/` (the app's SealedSecrets) | yes |
| 0 | `dev` | `charts/app` with `values-dev.yaml` | yes |

Platform apps never prune: a bad commit must not be able to delete a namespace, the ingress or
Argo CD itself. `bootstrap/` (Argo CD's sealed repo key) is applied by the script only.
To add an Application, add a file to `apps/` with a sync wave; `scripts/check_apps.py` runs in CI.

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
Don't `kubectl apply` anything Argo CD manages either: self-heal puts it back. Change git instead.
