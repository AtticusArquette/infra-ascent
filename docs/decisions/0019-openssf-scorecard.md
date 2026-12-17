# 0019: Measure supply-chain security with OpenSSF Scorecard

- **Status:** Accepted
- **Date:** 2026-12-17

## Context
ADR 0005 pinned every action to a SHA, kept `GITHUB_TOKEN` permissions minimal and added
Dependabot. Those choices were checked by hand. Nothing would notice if a later workflow
slipped (an action pinned by tag, `permissions: write-all`), or if branch protection on `main`
were loosened. The repo is public and part of a portfolio, so the security posture should be
measurable by anyone, not just claimed.

## Options considered
1. **Keep checking by hand** in review: free, but relies on remembering every rule.
2. **A linter for workflows only** (e.g. zizmor, actionlint): catches workflow mistakes, but not
   repo settings like branch protection, code review or dependency updates.
3. **OpenSSF Scorecard** as a scheduled workflow: scores ~18 checks across workflows and repo
   settings, publishes a signed result anyone can verify, and feeds GitHub code scanning.

## Decision
Option 3, as `.github/workflows/scorecard.yml`.
- Runs on pushes to `main`, on any branch-protection change, weekly and on demand.
- Workflow-level `permissions: {}`; the job asks only for `contents: read`, `security-events: write`,
  `id-token: write` (to sign the published result) and `actions: read`.
- `publish_results: true` so the score is public and the README badge works.
- SARIF goes to the Security tab; each finding explains its fix.
- Same pinning rule as ADR 0005; Dependabot bumps these pins with the rest.

## Consequences
- A badge on the README shows the live score; a regression is visible to everyone.
- Some checks can't reach 10 on a solo project: **Code-Review** (no second reviewer) and
  **Contributors** (one organisation). That's expected and is noted here rather than gamed.
- Findings are triaged like any other alert: fix, or dismiss in code scanning with a reason.
- Scorecard needs the repo to stay public. If it ever goes private, this workflow and the badge
  come out.
