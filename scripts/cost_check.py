#!/usr/bin/env python3
"""cost_check.py - this month's AWS spend so far, by service, against a budget.

Day 4 of infra-ascent. Developed against moto; aimed at the Phase 7 real account.

    python scripts/cost_check.py                  # month to date, by service
    python scripts/cost_check.py --budget 25      # exit 2 if spend is over $25

NOTE: on real AWS each Cost Explorer API request costs $0.01. Fine for a daily check,
not for a loop. Cost data also lags by up to a day.

Exit codes: 0 = under budget (or no budget given), 1 = error, 2 = over budget.
"""

from __future__ import annotations

import argparse
import sys
from datetime import date, timedelta
from decimal import Decimal

import boto3
from botocore.exceptions import BotoCoreError, ClientError


def month_to_date(today: date) -> tuple[str, str]:
    """Cost Explorer wants [start, end): start inclusive, end exclusive, as YYYY-MM-DD.
    End is tomorrow so that today is included."""
    start = today.replace(day=1)
    end = today + timedelta(days=1)
    return start.isoformat(), end.isoformat()


def spend_by_service(session: boto3.Session, start: str, end: str) -> dict[str, Decimal]:
    # Cost Explorer is a global service served from us-east-1, whatever your usual Region.
    ce = session.client("ce", region_name="us-east-1")
    totals: dict[str, Decimal] = {}
    token = None
    while True:  # Cost Explorer pages with NextPageToken and has no boto3 paginator
        kwargs = {
            "TimePeriod": {"Start": start, "End": end},
            "Granularity": "MONTHLY",
            "Metrics": ["UnblendedCost"],
            "GroupBy": [{"Type": "DIMENSION", "Key": "SERVICE"}],
        }
        if token:
            kwargs["NextPageToken"] = token
        response = ce.get_cost_and_usage(**kwargs)
        for period in response["ResultsByTime"]:
            for group in period.get("Groups", []):
                service = group["Keys"][0]
                # Amounts arrive as strings. Decimal keeps money exact; float would give 0.30000000000000004.
                amount = Decimal(group["Metrics"]["UnblendedCost"]["Amount"])
                totals[service] = totals.get(service, Decimal(0)) + amount
        token = response.get("NextPageToken")
        if not token:
            return totals


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Month-to-date AWS spend by service.")
    parser.add_argument("--profile", help="AWS CLI profile (default: the normal credential chain)")
    parser.add_argument("--budget", type=Decimal, help="USD; exit 2 if month-to-date spend is over")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None, today: date | None = None) -> int:
    args = parse_args(argv)
    start, end = month_to_date(today or date.today())
    try:
        totals = spend_by_service(boto3.Session(profile_name=args.profile), start, end)
    except (ClientError, BotoCoreError) as err:
        print(f"Cost Explorer call failed: {err}", file=sys.stderr)
        return 1

    total = sum(totals.values(), Decimal(0))
    print(f"Spend {start} to {end} (end exclusive)")
    for service, amount in sorted(totals.items(), key=lambda kv: kv[1], reverse=True):
        if amount >= Decimal("0.01"):  # hide the long tail of $0.0000001 lines
            print(f"  {service:<45}${amount:>10.2f}")
    print(f"  {'TOTAL':<45}${total:>10.2f}")

    if args.budget is not None:
        if total > args.budget:
            print(f"\nOVER BUDGET: ${total:.2f} > ${args.budget:.2f}", file=sys.stderr)
            return 2
        print(f"\nUnder budget: {total / args.budget:.0%} of ${args.budget:.2f} used")
    return 0


if __name__ == "__main__":
    sys.exit(main())
