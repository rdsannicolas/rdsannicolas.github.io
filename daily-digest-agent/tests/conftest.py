import pytest


@pytest.fixture(autouse=True)
def fake_aws_credentials(monkeypatch):
    """Tests must never use a real AWS account."""
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "testing")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "testing")
