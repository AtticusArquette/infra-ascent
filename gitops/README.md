# GitOps with Argo CD (Day 14, ADR 0014)

Git is the only way to change what runs. Argo CD watches `main`, renders `charts/app`, and keeps
the cluster matching it.

```bash
# once per cluster, after kind create cluster and kind load:
kubectl apply -f k8s/namespace.yaml
kubectl -n infra-ascent create secret generic app-secrets --from-literal=api-token="$(openssl rand -hex 16)"
kubectl apply -f k8s/traefik/traefik.yaml
kubectl apply --server-side --force-conflicts -k gitops/argocd
kubectl -n argocd rollout status deploy/argocd-repo-server
# read-only deploy key for the private repo (key file stays in ~/.ssh, never in git):
kubectl -n argocd create secret generic repo-infra-ascent --from-literal=type=git \
  --from-literal=url=git@github.com:AtticusArquette/infra-ascent.git \
  --from-file=sshPrivateKey="$HOME/.ssh/argocd-infra-ascent"
kubectl -n argocd label secret repo-infra-ascent argocd.argoproj.io/secret-type=repository
kubectl apply -f gitops/apps/dev.yaml
```

UI: `kubectl -n argocd port-forward svc/argocd-server 8443:443`, then https://localhost:8443
(user `admin`; password: `kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath='{.data.password}' | base64 -d`).

Don't run `scripts/smoke_k8s.sh` on this cluster: it would `helm upgrade` the release Argo CD owns.
