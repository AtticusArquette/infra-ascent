"""Tests for app/main.py. Run with: pytest -q"""
from fastapi.testclient import TestClient

import app.main as main


def test_root_reports_version(monkeypatch):
    monkeypatch.setattr(main, "APP_VERSION", "1.2.3")
    with TestClient(main.app) as client:
        assert client.get("/").json() == {"service": "infra-ascent", "version": "1.2.3"}


def test_healthz_is_always_ok():
    with TestClient(main.app) as client:
        assert client.get("/healthz").status_code == 200


def test_readyz_503_while_warming_up(monkeypatch):
    monkeypatch.setattr(main, "WARMUP_SECONDS", 3600)
    with TestClient(main.app) as client:
        r = client.get("/readyz")
        assert r.status_code == 503
        assert r.json() == {"status": "warming-up"}


def test_readyz_200_when_no_warmup(monkeypatch):
    monkeypatch.setattr(main, "WARMUP_SECONDS", 0)
    with TestClient(main.app) as client:
        assert client.get("/readyz").status_code == 200


def test_info_has_expected_keys():
    with TestClient(main.app) as client:
        assert set(client.get("/info").json()) == {"hostname", "uid", "python", "version"}
