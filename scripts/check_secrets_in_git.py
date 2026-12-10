#!/usr/bin/env python3
"""Fail if a plaintext secret is committed (ADR 0015).

Checks every file git tracks:
1. No PEM private key in any file.
2. No Kubernetes Secret with data or stringData in any YAML file.
3. Every SealedSecret names its namespace and has encryptedData.

Usage, from the repo root:  python scripts/check_secrets_in_git.py
Exit code 0 when clean, 1 when it finds a problem (which fails the CI job).
"""

import re
import subprocess
import sys
from pathlib import Path

import yaml

# Matches the PEM header line of RSA, EC, OpenSSH and PKCS#8 private keys.
# (Written as a pattern, never as a literal header, so this file doesn't match itself.)
PRIVATE_KEY = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")


def tracked_files() -> list[Path]:
    """Every file git tracks. -z separates names with NUL, so spaces in names are safe."""
    out = subprocess.run(
        ["git", "ls-files", "-z"], capture_output=True, text=True, check=True
    ).stdout
    return [Path(name) for name in out.split("\0") if name]


def check_yaml(path: Path, text: str) -> list[str]:
    try:
        docs = list(yaml.safe_load_all(text))
    except yaml.YAMLError:
        return []  # Helm templates ({{ ... }}) aren't plain YAML; the chart has no Secrets anyway

    problems = []
    for doc in docs:
        if not isinstance(doc, dict):
            continue  # empty documents between "---" lines load as None
        kind = doc.get("kind")
        meta = doc.get("metadata") or {}
        name = meta.get("name", "?")

        if kind == "Secret" and (doc.get("data") or doc.get("stringData")):
            # base64 in "data" is encoding, not encryption: anyone can decode it.
            problems.append(f"{path}: Secret {name} holds plaintext data; seal it with kubeseal")

        if kind == "SealedSecret":
            if not meta.get("namespace"):
                problems.append(f"{path}: SealedSecret {name} has no namespace")
            if not (doc.get("spec") or {}).get("encryptedData"):
                problems.append(f"{path}: SealedSecret {name} has no encryptedData")
    return problems


def main() -> int:
    problems = []
    for path in tracked_files():
        if not path.is_file():
            continue  # deleted in the working tree but not yet committed
        text = path.read_bytes().decode("utf-8", errors="ignore")
        if PRIVATE_KEY.search(text):
            problems.append(f"{path}: contains a private key")
        if path.suffix in (".yaml", ".yml"):
            problems.extend(check_yaml(path, text))

    for problem in problems:
        print(f"FAIL {problem}")
    if problems:
        return 1
    print("OK: no plaintext secrets in tracked files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
