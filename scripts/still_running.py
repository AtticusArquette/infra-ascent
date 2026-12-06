#!/usr/bin/env python3
"""still_running.py - find AWS resources that cost money just by existing, in every Region.

Day 4 of infra-ascent. The end-of-session check for Phase 7 ("did terraform destroy
really get everything?"), developed against moto so it costs nothing to build.

    python scripts/still_running.py                       # all Regions, default profile chain
    python scripts/still_running.py --regions eu-west-2   # just London
    python scripts/still_running.py --fail-on-findings    # exit 2 if anything is found (for cron/CI)
    python scripts/still_running.py --json                # machine-readable output

Exit codes: 0 = clean (or findings without --fail-on-findings), 1 = error, 2 = findings.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass

import boto3
from botocore.exceptions import BotoCoreError, ClientError


@dataclass(frozen=True)
class Finding:
    """One resource that is costing (or may cost) money."""

    region: str
    kind: str
    resource_id: str
    detail: str


# ---------- one function per resource type ----------
# Each takes a boto3 Session and a Region and yields Findings. `yield` makes it a generator:
# results stream out one at a time instead of being collected into a list first.


def running_instances(session: boto3.Session, region: str) -> Iterator[Finding]:
    ec2 = session.client("ec2", region_name=region)
    # A paginator follows NextToken for us: without it we would silently see only the first page.
    pages = ec2.get_paginator("describe_instances").paginate(
        Filters=[{"Name": "instance-state-name", "Values": ["pending", "running"]}]
    )
    for page in pages:
        for reservation in page["Reservations"]:
            for inst in reservation["Instances"]:
                yield Finding(region, "ec2-instance", inst["InstanceId"], inst["InstanceType"])


def nat_gateways(session: boto3.Session, region: str) -> Iterator[Finding]:
    ec2 = session.client("ec2", region_name=region)
    pages = ec2.get_paginator("describe_nat_gateways").paginate(
        Filters=[{"Name": "state", "Values": ["pending", "available"]}]
    )
    for page in pages:
        for nat in page["NatGateways"]:
            yield Finding(region, "nat-gateway", nat["NatGatewayId"], f"in {nat['VpcId']}")


def unattached_elastic_ips(session: boto3.Session, region: str) -> Iterator[Finding]:
    ec2 = session.client("ec2", region_name=region)
    for addr in ec2.describe_addresses()["Addresses"]:  # not paginated: one call returns all
        if "AssociationId" not in addr:
            yield Finding(region, "elastic-ip", addr["AllocationId"], addr["PublicIp"])


def unattached_volumes(session: boto3.Session, region: str) -> Iterator[Finding]:
    ec2 = session.client("ec2", region_name=region)
    pages = ec2.get_paginator("describe_volumes").paginate(
        Filters=[{"Name": "status", "Values": ["available"]}]  # "available" = attached to nothing
    )
    for page in pages:
        for vol in page["Volumes"]:
            yield Finding(region, "ebs-volume", vol["VolumeId"], f"{vol['Size']} GiB")


def eks_clusters(session: boto3.Session, region: str) -> Iterator[Finding]:
    eks = session.client("eks", region_name=region)
    for page in eks.get_paginator("list_clusters").paginate():
        for name in page["clusters"]:
            yield Finding(region, "eks-cluster", name, "control plane bills hourly")


CHECKS: list[Callable[[boto3.Session, str], Iterator[Finding]]] = [
    running_instances,
    nat_gateways,
    unattached_elastic_ips,
    unattached_volumes,
    eks_clusters,
]


# ---------- the sweep ----------


def enabled_regions(session: boto3.Session) -> list[str]:
    ec2 = session.client("ec2", region_name=session.region_name or "us-east-1")
    regions = ec2.describe_regions()["Regions"]  # only Regions enabled for this account
    return sorted(r["RegionName"] for r in regions)


def scan_region(session: boto3.Session, region: str) -> tuple[list[Finding], list[str]]:
    """Run every check in one Region. Returns (findings, errors); never raises."""
    findings: list[Finding] = []
    errors: list[str] = []
    for check in CHECKS:
        try:
            findings.extend(check(session, region))
        except (ClientError, BotoCoreError) as err:
            # One broken check (no permission, service not in this Region) must not hide the rest.
            errors.append(f"{region} {check.__name__}: {err}")
    return findings, errors


def sweep(
    session: boto3.Session, regions: list[str], workers: int = 8
) -> tuple[list[Finding], list[str]]:
    """Scan Regions in parallel threads. API calls spend their time waiting on the network,
    so threads overlap that waiting: ~30 Regions take seconds instead of a minute."""
    findings: list[Finding] = []
    errors: list[str] = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(scan_region, session, region): region for region in regions}
        for future in as_completed(futures):
            region_findings, region_errors = future.result()
            findings.extend(region_findings)
            errors.extend(region_errors)
    findings.sort(key=lambda f: (f.region, f.kind, f.resource_id))
    return findings, sorted(errors)


# ---------- command line ----------


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Find AWS resources that cost money while idle.")
    parser.add_argument("--profile", help="AWS CLI profile (default: the normal credential chain)")
    parser.add_argument("--regions", help="comma-separated Regions (default: every enabled Region)")
    parser.add_argument("--json", action="store_true", help="print JSON instead of a table")
    parser.add_argument(
        "--fail-on-findings", action="store_true", help="exit 2 if anything is still running"
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        session = boto3.Session(profile_name=args.profile)
        regions = args.regions.split(",") if args.regions else enabled_regions(session)
        findings, errors = sweep(session, regions)
    except (ClientError, BotoCoreError) as err:
        print(f"Cannot start the sweep: {err}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps([asdict(f) for f in findings], indent=2))
    elif findings:
        print(f"{'REGION':<16}{'KIND':<14}{'ID':<28}DETAIL")
        for f in findings:
            print(f"{f.region:<16}{f.kind:<14}{f.resource_id:<28}{f.detail}")
        print(f"\n{len(findings)} resource(s) found in {len(regions)} Region(s).")
    else:
        print(f"Nothing found in {len(regions)} Region(s).")

    for e in errors:
        print(f"WARNING: {e}", file=sys.stderr)

    return 2 if (findings and args.fail_on_findings) else 0


if __name__ == "__main__":
    sys.exit(main())
