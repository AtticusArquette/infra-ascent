# 0018: Monitoring with kube-prometheus-stack, deployed by Argo CD

- **Status:** Accepted
- **Date:** 2026-12-11

## Context
Phase 5 needs metrics and dashboards for the cluster and the app. Until now the only signals
were `kubectl get`, Argo CD's health and pod logs.

## Options considered
1. **kube-prometheus-stack** (Prometheus Operator, Prometheus, Grafana, node-exporter,
   kube-state-metrics, Alertmanager, ready-made rules and dashboards): the common default.
2. **Prometheus and Grafana charts installed separately:** lighter, but every dashboard, rule
   and scrape config is ours to write.
3. **A managed service** (Grafana Cloud, Amazon Managed Prometheus): no cluster resources,
   but an account, an agent and data leaving the laptop. Revisit for the AWS phase.

## Decision
Option 1, chart 96.2.1, as an Argo CD Application with two sources: the chart from its Helm
repo at an exact version, and `gitops/monitoring/values.yaml` from this repo via `$values`.
Namespace `monitoring`, Pod Security `privileged` (node-exporter needs host access). Sync wave
1, after the apps. ServerSideApply for the large CRDs. Lean for kind: 2 days' retention, small
requests, Alertmanager off, and kind's unreachable control-plane targets (etcd, scheduler,
controller-manager, kube-proxy) not scraped.

`check_apps.py` now accepts chart sources only from `CHART_REPOS` and only at an exact
version, the chart equivalent of pinning by full SHA.

## Consequences
- A chart upgrade is a one-line PR; Renovate/Dependabot can propose it.
- The stack adds roughly 1.5–2 GB of memory to the kind cluster.
- Its images aren't preloaded yet: the first bootstrap pulls them.
- Grafana is reached by port-forward for now; an Ingress through Traefik comes later.
