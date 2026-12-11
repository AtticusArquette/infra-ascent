#!/usr/bin/env python3
"""Check the Argo CD Applications before Argo CD tries them (ADRs 0016, 0017, 0018).

A typo in an Application only shows up after the merge, as an error in Argo CD
("app path does not exist"). This catches the common ones in the PR instead:
1. Every file in gitops/apps, plus gitops/root.yaml, is an Application in the argocd namespace.
2. Each has spec.source or spec.sources (a list of sources), not both.
3. Git sources all read this repo, from main or from a full commit SHA that is on main's history
   (a pinned environment, ADR 0017). Branches other than main, tags and short SHAs fail.
4. Helm chart sources (ADR 0018) come from a chart repo in CHART_REPOS and pin an exact
   version (96.2.1, not 96.* or a range). Their $ref/ value files exist in this repo, and the
   Application has a git source with that ref.
5. A git source's path exists here, and a directory include matches at least one file.
   A git source with only `ref:` (it supplies value files to a chart) needs no path.
6. Every child Application has a whole-number sync-wave and a destination namespace.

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
EXACT_VERSION = re.compile(r"^\d+\.\d+\.\d+$")
# Helm chart repos an Application may install from. Adding one is a reviewed change.
CHART_REPOS = {
    "https://prometheus-community.github.io/helm-charts",
}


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


def sources_of(spec: dict) -> list[dict] | None:
    """The Application's sources as a list, or None if it has both source and sources."""
    if "source" in spec and "sources" in spec:
        return None
    if "sources" in spec:
        return list(spec["sources"] or [])
    if "source" in spec:
        return [spec["source"] or {}]
    return []


def check_git_source(path: Path, name: str, source: dict) -> list[str]:
    """A source from this repo: its revision, and its path if it has one."""
    problems = check_revision(path, name, source.get("targetRevision"))
    if "path" not in source and source.get("ref"):
        return problems  # supplies value files to a chart source; no manifests of its own
    source_path = Path(source.get("path", ""))
    if not source.get("path") or not source_path.is_dir():
        problems.append(f"{path}: {name} source.path {source.get('path')!r} is not a folder here")
    else:
        include = (source.get("directory") or {}).get("include")
        if include and not list(source_path.glob(include)):
            problems.append(f"{path}: {name} include {include!r} matches nothing in {source_path}")
    return problems


def check_chart_source(path: Path, name: str, source: dict, refs: set[str]) -> list[str]:
    """A Helm chart from an outside repo: allowed repo, exact version, value files that exist."""
    problems = []
    repo, chart = source.get("repoURL"), source.get("chart")
    version = str(source.get("targetRevision", ""))
    if repo not in CHART_REPOS:
        problems.append(f"{path}: {name} chart repo {repo!r} is not in CHART_REPOS")
    if not EXACT_VERSION.match(version):
        problems.append(f"{path}: {name} chart {chart} version {version!r} must be exact (x.y.z)")
    for value_file in (source.get("helm") or {}).get("valueFiles") or []:
        if not value_file.startswith("$"):
            continue
        ref, _, rel = value_file[1:].partition("/")
        if ref not in refs:
            problems.append(f"{path}: {name} uses ${ref}/ but no git source has ref: {ref}")
        elif not Path(rel).is_file():
            problems.append(f"{path}: {name} value file {rel!r} doesn't exist here")
    return problems


def check(path: Path, app: dict, is_root: bool) -> tuple[list[str], set[str]]:
    """Problems with one Application, and the git repos its sources read."""
    problems: list[str] = []
    repos: set[str] = set()
    meta = app.get("metadata") or {}
    spec = app.get("spec") or {}
    name = meta.get("name", "?")

    if app.get("kind") != "Application":
        return [f"{path}: kind is {app.get('kind')!r}, not Application"], repos
    if meta.get("namespace") != "argocd":
        problems.append(f"{path}: {name} must live in the argocd namespace")

    sources = sources_of(spec)
    if sources is None:
        problems.append(f"{path}: {name} has both source and sources; use one")
        sources = []
    elif not sources:
        problems.append(f"{path}: {name} has no source")

    refs = {s["ref"] for s in sources if "chart" not in s and s.get("ref")}
    for source in sources:
        if "chart" in source:
            problems += check_chart_source(path, name, source, refs)
        else:
            repos.add(source.get("repoURL"))
            problems += check_git_source(path, name, source)

    if not (spec.get("destination") or {}).get("namespace"):
        problems.append(f"{path}: {name} has no destination.namespace")

    if not is_root:
        wave = (meta.get("annotations") or {}).get(WAVE)
        try:
            int(wave)
        except TypeError, ValueError:
            problems.append(f"{path}: {name} needs a whole-number {WAVE}, got {wave!r}")
    return problems, repos


def main() -> int:
    files = [(ROOT, True)] + [(p, False) for p in sorted(APPS_DIR.glob("*.yaml"))]
    problems: list[str] = []
    repos: set[str] = set()
    names: list[str] = []
    for path, is_root in files:
        app = yaml.safe_load(path.read_text())
        found, app_repos = check(path, app, is_root)
        problems += found
        repos |= app_repos
        names.append((app.get("metadata") or {}).get("name", "?"))

    if len(repos) > 1:
        problems.append(f"Applications disagree on the git repo: {sorted(map(str, repos))}")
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
