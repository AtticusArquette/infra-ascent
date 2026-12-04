# 0003: Chose Linux (WSL) over Windows PowerShell as the workstation

- **Status:** Accepted
- **Date:** 2026-12-04

## Context
infra-ascent needs a local shell for git, the AWS CLI, Terraform, kubectl, Docker and Python.
The laptop runs Windows with WSL2 (Ubuntu), which already hosts Docker, git and gh for acornhouse.
PowerShell is my strongest shell.

## Options considered
1. **Windows PowerShell:** strongest existing skill, native browser for `aws login`.
   Cons: every Terraform/K8s guide and CI runner is bash; tooling installed twice; line-ending
   and path differences between local runs and CI.
2. **WSL, repo on `/mnt/c`:** files visible from Windows. Cons: slow I/O for Docker, Terraform and
   Python; needs `safe.directory`, `core.fileMode false` and line-ending workarounds.
3. **WSL, repo in the Linux filesystem (`~/projects/infra-ascent`):** same OS family as CI runners,
   EKS nodes and containers; fast I/O; tools already installed.

## Decision
Option 3. GitHub is the shared copy of the repo, not a Windows folder.

## Consequences
- Scripts and commands written locally run unchanged in GitHub Actions.
- `aws login` may not open a browser from WSL: use `aws login --remote`.
- Python virtualenvs live in the repo (`.venv`, git-ignored) on the Linux filesystem.
- To open files from Windows: `explorer.exe .` from inside the repo, or `\\wsl$\Ubuntu\home\...`.
