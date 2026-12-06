"""Shared pytest setup. Loaded automatically before any test in this folder."""

import pytest


@pytest.fixture(autouse=True)
def isolated_aws(monkeypatch, tmp_path):
    """Make sure no test can ever reach real AWS or your local profiles.

    autouse=True: applies to every test without being asked for.
    - Fake credentials, so boto3 never looks for real ones.
    - Empty config/credentials files, so your `local` profile (endpoint_url=localhost:5000)
      can't redirect calls away from moto's in-process mock.
    """
    for var in ("AWS_PROFILE", "AWS_DEFAULT_PROFILE", "AWS_SESSION_TOKEN", "AWS_ENDPOINT_URL"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "testing")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "testing")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "eu-west-2")
    monkeypatch.setenv("AWS_CONFIG_FILE", str(tmp_path / "config"))
    monkeypatch.setenv("AWS_SHARED_CREDENTIALS_FILE", str(tmp_path / "credentials"))
