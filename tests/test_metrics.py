"""/metrics: the RED counters move when the app handles requests."""

from fastapi.testclient import TestClient
from prometheus_client import REGISTRY

from app.main import app

client = TestClient(app)


def count(route: str, status: str) -> float:
    # Current value of http_requests_total for one route/status (0 if never seen yet).
    labels = {"method": "GET", "route": route, "status": status}
    return REGISTRY.get_sample_value("http_requests_total", labels) or 0.0


def test_request_is_counted_by_route():
    before = count("/info", "200")
    client.get("/info")
    assert count("/info", "200") == before + 1


def test_unknown_urls_share_one_label():
    # Two different junk URLs must land on the same series (cardinality guard).
    before = count("unmatched", "404")
    client.get("/nope-1")
    client.get("/nope-2")
    assert count("unmatched", "404") == before + 2


def test_metrics_endpoint_serves_prometheus_text_and_skips_itself():
    before = count("/metrics", "200")
    response = client.get("/metrics")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    assert "http_request_duration_seconds_bucket" in response.text  # the histogram is there
    assert count("/metrics", "200") == before  # scraping doesn't count itself
