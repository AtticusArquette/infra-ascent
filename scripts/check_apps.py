#!/usr/bin/env python3
"""Check the Argo CD Applications before Argo CD tries them (ADR 0016).

A typo in an Application only shows up after the merge, as an error in Argo CD
("app path does not exist"). This catches the common ones in the PR instead:
1. Every file in gitops/apps, plus gitops/root.yaml, is an Application in the argocd namespace.
2. All of them read the same repo, from main or from a full commit SHA that is on main's history
   (a pinned environment, ADR 0017). Branches other than main, tags and short SHAs fail.
3. source.path exists in this repo, and a directory include matches at least one file.
4. Every child Application has a whole-number sync-wave and a destination namespace.

Usage, from the repo root:  python scripts/check_apps.py   (exit 1 on a problem)
"""

import re
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path("gitops/root.yaml")
APPS_DIR = Path("gitops/apps")
WAVE = "argocd.argoproj.io/sync-wave"
FULL_SHA = re.compile(r"^[0-9a-f]{40}$")


def check_revision(path: Path, name: str, revision: str) -> list[str]:
    """main, or a full SHA that git knows and that is an ancestor of HEAD (so it reached main)."""
    if revision == "main":
        return []
    if not FULL_SHA.match(str(revision)):
        return [f"{path}: {name} targetRevision {revision!r} is neither main nor a full commit SHA"]
    if (
        subprocess.run(["git", "cat-file", "-e", f"{revision}^{{commit}}"], check=False).returncode
        != 0
    ):
        return [f"{path}: {name} pins {revision[:7]}, which isn't in this repo's history"]
    if (
        subprocess.run(
            ["git", "merge-base", "--is-ancestor", revision, "HEAD"], check=False
        ).returncode
        != 0
    ):
        return [f"{path}: {name} pins {revision[:7]}, which never reached main"]
    return []


def check(path: Path, app: dict, is_root: bool) -> list[str]:
    problems = []
    meta = app.get("metadata") or {}
    spec = app.get("spec") or {}
    source = spec.get("source") or {}
    name = meta.get("name", "?")

    if app.get("kind") != "Application":
        return [f"{path}: kind is {app.get('kind')!r}, not Application"]
    if meta.get("namespace") != "argocd":
        problems.append(f"{path}: {name} must live in the argocd namespace")

    source_path = Path(source.get("path", ""))
    if not source.get("path") or not source_path.is_dir():
        problems.append(f"{path}: {name} source.path {source.get('path')!r} is not a folder here")
    else:
        include = (source.get("directory") or {}).get("include")
        if include and not list(source_path.glob(include)):
            problems.append(f"{path}: {name} include {include!r} matches nothing in {source_path}")

    if not (spec.get("destination") or {}).get("namespace"):
        problems.append(f"{path}: {name} has no destination.namespace")

    if not is_root:
        wave = (meta.get("annotations") or {}).get(WAVE)
        try:
            int(wave)
        except TypeError, ValueError:
            problems.append(f"{path}: {name} needs a whole-number {WAVE}, got {wave!r}")
    return problems


def main() -> int:
    files = [(ROOT, True)] + [(p, False) for p in sorted(APPS_DIR.glob("*.yaml"))]
    problems, repos, names = [], set(), []
    for path, is_root in files:
        app = yaml.safe_load(path.read_text())
        problems += check(path, app, is_root)
        source = (app.get("spec") or {}).get("source") or {}
        repos.add(source.get("repoURL"))
        problems += check_revision(path, app["metadata"]["name"], source.get("targetRevision"))
        names.append(app["metadata"]["name"])

    if len(repos) > 1:
        problems.append(f"Applications disagree on the repo: {sorted(map(str, repos))}")
    if len(names) != len(set(names)):
        problems.append(f"two Applications share a name: {sorted(names)}")

    for problem in problems:
        print(f"FAIL {problem}")
    if problems:
        return 1
    print(f"OK: {len(files)} Applications ({', '.join(names)})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
