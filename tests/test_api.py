"""Integration tests for POST /v1/verify (T1/T2/T3 verify steps)."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture()
def client() -> TestClient:
    from api.main import create_app
    from api.routes.verify import limiter

    limiter.reset()  # module-level storage is shared across tests
    return TestClient(create_app())


def _post(client: TestClient, name: str, **kw):
    data = (FIXTURES / name).read_bytes()
    return client.post(
        "/v1/verify",
        files={"file": (name, data, "image/jpeg")},
        **kw,
    )


def test_healthcheck(client: TestClient) -> None:
    assert client.get("/healthcheck").status_code == 200


def test_signed_jpeg_returns_valid(client: TestClient) -> None:
    resp = _post(client, "signed.jpg")
    assert resp.status_code == 200
    body = resp.json()
    assert body["verdict"] == "valid"
    assert body["trust_score"] is None


def test_unsigned_returns_no_manifest(client: TestClient) -> None:
    resp = _post(client, "plain.jpg")
    assert resp.status_code == 200
    assert resp.json()["verdict"] == "no_manifest"


def test_tampered_returns_invalid_signature(client: TestClient) -> None:
    resp = _post(client, "tampered.jpg")
    assert resp.status_code == 200
    assert resp.json()["verdict"] == "invalid_signature"


def test_missing_file_field_422(client: TestClient) -> None:
    assert client.post("/v1/verify").status_code == 422


def test_empty_file_422(client: TestClient) -> None:
    resp = client.post(
        "/v1/verify", files={"file": ("empty.jpg", b"", "image/jpeg")}
    )
    assert resp.status_code == 422


def test_oversize_413(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    import api.routes.verify as verify_route

    monkeypatch.setattr(verify_route, "MAX_UPLOAD_BYTES", 1024)
    resp = _post(client, "signed.jpg")
    assert resp.status_code == 413


def test_wrong_media_415(client: TestClient) -> None:
    resp = client.post(
        "/v1/verify",
        files={"file": ("evil.txt", b"not an image at all", "text/plain")},
    )
    assert resp.status_code == 415


def test_rate_limit_429(client: TestClient) -> None:
    """VERITAS_RATE_LIMIT=5/minute in conftest; 6th request -> 429."""
    codes = [_post(client, "plain.jpg").status_code for _ in range(6)]
    assert codes[:5] == [200] * 5
    assert codes[5] == 429
    # Retry-After present per D6/D11 contract
    resp = _post(client, "plain.jpg")
    assert resp.status_code == 429
    assert "retry-after" in {k.lower() for k in resp.headers}
