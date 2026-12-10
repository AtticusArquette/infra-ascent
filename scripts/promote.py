#!/usr/bin/env python3
"""Promote what dev is running to staging (ADR 0017).

Staging runs one pinned commit. This script moves the pin to the commit dev is running now,
but only if dev is Synced and Healthy: a commit is promoted after it has worked somewhere.
It edits gitops/apps/staging.yaml and shows what the promotion brings; the PR is yours.

Usage, from the repo root, with the kind cluster up:
    python scripts/promote.py              # dev -> staging
    python scripts/promote.py --dry-run    # show it, change nothing
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

CONTEXT = "kind-ascent"
STAGING_APP = Path("gitops/apps/staging.yaml")
# Matches the value after "targetRevision:" and keeps any comment after it.
PIN = re.compile(r"^(\s*targetRevision:\s*)(\S+)", re.MULTILINE)
FULL_SHA = re.compile(r"^[0-9a-f]{40}$")


def run(*cmd: str) -> str:
    """Run a command and return its output; stop the script with its error if it fails."""
    result = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        sys.exit(f"FAIL {' '.join(cmd)}\n{result.stderr.strip()}")
    return result.stdout


def source_app_state(name: str) -> tuple[str, str, str]:
    """The commit an Argo CD Application is synced to, and its sync and health status."""
    app = json.loads(
        run(
            "kubectl",
            "--context",
            CONTEXT,
            "-n",
            "argocd",
            "get",
            "application",
            name,
            "-o",
            "json",
        )
    )
    status = app.get("status", {})
    return (
        status.get("sync", {}).get("revision", ""),
        status.get("sync", {}).get("status", "Unknown"),
        status.get("health", {}).get("status", "Unknown"),
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--from", dest="source", default="dev", help="Application to promote from")
    parser.add_argument("--dry-run", action="store_true", help="show the change, write nothing")
    args = parser.parse_args()

    sha, sync, health = source_app_state(args.source)
    if sync != "Synced" or health != "Healthy":
        print(f"FAIL {args.source} is {sync}/{health}: promote only what runs Synced and Healthy")
        return 1
    if not FULL_SHA.match(sha):
        print(f"FAIL {args.source} reports revision {sha!r}, not a full commit SHA")
        return 1

    text = STAGING_APP.read_text()
    match = PIN.search(text)
    if match is None:
        print(f"FAIL no targetRevision line in {STAGING_APP}")
        return 1
    old = match.group(2)
    if old == sha:
        print(f"staging already runs {sha[:7]}: nothing to promote")
        return 0

    # The commit must be in this clone, or git log below can't show what changes.
    if subprocess.run(["git", "cat-file", "-e", f"{sha}^{{commit}}"], check=False).returncode != 0:
        print(f"FAIL {sha[:7]} isn't in this clone: run git pull, then try again")
        return 1

    print(f"Promoting {args.source} -> staging: {old[:7]} -> {sha[:7]}\n")
    if FULL_SHA.match(old):
        print("Commits this brings to staging:")
        print(run("git", "log", "--oneline", f"{old}..{sha}") or "  (none)")
        print("Files staging renders from that changed (charts/app):")
        print(run("git", "diff", "--stat", old, sha, "--", "charts/app") or "  (none)\n")
    else:
        print(f"(first promotion: staging was {old!r})\n")

    if args.dry_run:
        print("Dry run: nothing written.")
        return 0

    STAGING_APP.write_text(PIN.sub(lambda m: m.group(1) + sha, text, count=1))
    print(f"Wrote {STAGING_APP}. Next:")
    print(f"  git switch -c promote-staging-{sha[:7]}")
    print(f'  git commit -am "Promote {sha[:7]} to staging"')
    print("  git push -u origin HEAD && gh pr create --fill")
    return 0


if __name__ == "__main__":
    sys.exit(main())
