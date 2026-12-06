"""Tests for scripts/cost_check.py. moto lets us queue the answer Cost Explorer will give."""

from datetime import date
from decimal import Decimal

import requests
from moto import mock_aws

from scripts import cost_check

TODAY = date(2026, 12, 6)


def queue_ce_result(groups):
    """Tell moto what the next get_cost_and_usage call should return.
    Inside @mock_aws this request never leaves the process."""
    payload = {
        "results": [
            {
                "ResultsByTime": [
                    {
                        "TimePeriod": {"Start": "2026-12-01", "End": "2026-12-07"},
                        "Total": {},
                        "Groups": [
                            {
                                "Keys": [service],
                                "Metrics": {"UnblendedCost": {"Amount": amount, "Unit": "USD"}},
                            }
                            for service, amount in groups
                        ],
                        "Estimated": True,
                    }
                ]
            }
        ]
    }
    r = requests.post(
        "http://motoapi.amazonaws.com/moto-api/static/ce/cost-and-usage-results",
        json=payload,
        timeout=5,
    )
    assert r.status_code == 201


def test_month_to_date_includes_today():
    assert cost_check.month_to_date(TODAY) == ("2026-12-01", "2026-12-07")


def test_month_to_date_on_the_first_of_the_month():
    assert cost_check.month_to_date(date(2026, 12, 1)) == ("2026-12-01", "2026-12-02")


@mock_aws
def test_sums_and_sorts_by_service(capsys):
    queue_ce_result([("Amazon EC2", "1.10"), ("Amazon S3", "0.20"), ("AWS Lambda", "0.0000001")])
    assert cost_check.main([], today=TODAY) == 0
    out = capsys.readouterr().out
    assert out.index("Amazon EC2") < out.index("Amazon S3")  # biggest first
    assert "AWS Lambda" not in out  # sub-cent noise hidden
    assert "$      1.30" in out  # 1.10 + 0.20 + 0.0000001, rounded


@mock_aws
def test_over_budget_exits_2(capsys):
    queue_ce_result([("Amazon EKS", "30.00")])
    assert cost_check.main(["--budget", "25"], today=TODAY) == 2
    assert "OVER BUDGET" in capsys.readouterr().err


@mock_aws
def test_under_budget_reports_percentage(capsys):
    queue_ce_result([("Amazon EC2", "5.00")])
    assert cost_check.main(["--budget", "25"], today=TODAY) == 0
    assert "20% of $25.00" in capsys.readouterr().out


def test_decimal_keeps_money_exact():
    # Why the script uses Decimal, in one line:
    assert 0.1 + 0.2 != 0.3
    assert Decimal("0.1") + Decimal("0.2") == Decimal("0.3")
