# 0012: Smoke-test the app on a real kind cluster in CI

- **Status:** Accepted
- **Date:** 2026-12-08

## Context
The Day 10 checks only read the manifests. A wrong port or a broken probe is valid YAML, passes
every one of them, and still takes the app down.

## Options considered
1. **Static checks only:** fast, but blind to anything that only breaks when it runs.
2. **A permanent test cluster:** closer to production, but it costs money, drifts, and CI needs
   credentials for it.
3. **A throwaway kind cluster per run:** always clean, no credentials, a few minutes per run.

## Decision
`k8s.yml` gets a second job, `smoke`, that runs only if the manifest checks pass. It creates the
same 3-node cluster we use locally, builds and loads the image, then runs `scripts/smoke_k8s.sh`:
the app answers through Traefik, both pods take traffic, and a rollout drops no requests.
The script always uses the `kind-ascent` context, so it can't deploy anywhere else.

## Consequences
- Changes to the app, not just to `k8s/`, now start this workflow.
- It uses a few more of the private repo's monthly Actions minutes per PR.
- The zero-downtime result from Day 10 is now checked on every PR, not just once by hand.
- It tests an image built in the job, not the one `ci.yml` pushes to GHCR. Phase 4 joins those up.
