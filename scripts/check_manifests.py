"""House rules for Kubernetes manifests that the cluster does NOT enforce.

The "restricted" Pod Security Standard doesn't require a read-only root filesystem, memory
limits or pinned image tags, and it ignores service account tokens. This script does.

Usage:  helm template dev charts/app -f charts/app/values-dev.yaml | python scripts/check_manifests.py
Exit code 0 = all rules pass, 1 = at least one problem, or nothing to check.
"""

import sys

import yaml

# Deployments allowed to hold a Kubernetes API token, as "namespace/name".
TOKEN_ALLOWED = {"traefik/traefik"}


def check_deployment(doc: dict) -> list[str]:
    """Return one message per broken rule; an empty list means the Deployment is fine."""
    meta = doc["metadata"]
    name = f"{meta.get('namespace', 'default')}/{meta['name']}"
    pod = doc["spec"]["template"]["spec"]
    problems = []

    # "is not False" and not just "not ...": when the setting is missing, .get() returns None,
    # and Kubernetes treats missing as true. Only an explicit false passes.
    if name not in TOKEN_ALLOWED and pod.get("automountServiceAccountToken") is not False:
        problems.append(f"{name}: set automountServiceAccountToken: false")

    for container in pod.get("initContainers", []) + pod["containers"]:
        where = f"{name} [{container['name']}]"
        if container.get("securityContext", {}).get("readOnlyRootFilesystem") is not True:
            problems.append(f"{where}: set readOnlyRootFilesystem: true")
        if "memory" not in container.get("resources", {}).get("limits", {}):
            problems.append(f"{where}: set a memory limit")

        # Only look after the last "/", so the port in localhost:5000/app isn't taken for a tag.
        image = container["image"].rsplit("/", 1)[-1]
        if "@sha256:" not in image and (":" not in image or image.endswith(":latest")):
            problems.append(f"{where}: pin the image to a version, not {container['image']}")

    return problems


def main() -> int:
    docs = [doc for doc in yaml.safe_load_all(sys.stdin) if doc]  # skip empty documents
    deployments = [doc for doc in docs if doc["kind"] == "Deployment"]
    secrets = [doc for doc in docs if doc["kind"] == "Secret"]

    if not deployments:
        print("FAIL no Deployment found: is the input empty?")
        return 1

    problems = [p for doc in deployments for p in check_deployment(doc)]
    problems += [f"Secret {doc['metadata']['name']}: never commit Secrets" for doc in secrets]

    for problem in problems:
        print(f"FAIL {problem}")
    if not problems:
        print(f"OK   {len(deployments)} Deployment(s) follow the house rules")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
