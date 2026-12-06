#!/usr/bin/env python3
"""whoami.py - show which AWS identity this machine is using, and warn about bad habits.

Day 1 of infra-ascent. Run after `aws login`:
    python scripts/whoami.py
    python scripts/whoami.py --profile default
"""

import argparse
import sys

import boto3
from botocore.exceptions import (
    BotoCoreError,
    ClientError,
    NoCredentialsError,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Show the current AWS identity.")
    parser.add_argument("--profile", help="AWS CLI profile name (default: the default chain)")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    session = boto3.Session(profile_name=args.profile)

    # 1. Which credential provider did boto3 pick? (env vars, shared file, login, ...)
    creds = session.get_credentials()
    if creds is None:
        print("No credentials found. Run `aws login` first.", file=sys.stderr)
        return 1
    print(f"Credential source : {creds.method}")
    print(
        f"Region            : {session.region_name or '(not set - add one with aws configure set region eu-west-2)'}"
    )

    # 2. Ask STS who we are. get_caller_identity needs no IAM permissions at all.
    sts = session.client("sts")
    endpoint = sts.meta.endpoint_url
    is_local = "amazonaws.com" not in endpoint
    print(f"Endpoint          : {endpoint}{'  (local emulator, not real AWS)' if is_local else ''}")
    try:
        identity = sts.get_caller_identity()
    except NoCredentialsError:
        print("No credentials found. Run `aws login` first.", file=sys.stderr)
        return 1
    except (ClientError, BotoCoreError) as err:
        print(f"STS call failed: {err}", file=sys.stderr)
        return 1
    except Exception as err:  # noqa: BLE001 - deliberate safety net, e.g. a proxy answering with HTML
        print(f"Unexpected error talking to STS ({type(err).__name__}): {err}", file=sys.stderr)
        return 1

    arn = identity["Arn"]
    print(f"Account           : {identity['Account']}")
    print(f"ARN               : {arn}")

    # 3. Guardrails: shout about habits ADR 0002 rules out.
    warnings = []
    if arn.endswith(":root"):
        warnings.append("You are using the ROOT user. Sign in as ascent-admin instead.")
    if creds.method in (
        "shared-credentials-file",
        "env",
        "config-file",
    ) and creds.access_key.startswith("AKIA"):
        warnings.append("Long-lived access key (AKIA...) in use. ADR 0002 says: use `aws login`.")

    if warnings:
        print()
        for w in warnings:
            print(f"WARNING: {w}")
        return 2

    if is_local:
        print("\nOK: talking to the local emulator. Nothing here can cost money.")
    else:
        print("\nOK: short-lived credentials, non-root identity.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
