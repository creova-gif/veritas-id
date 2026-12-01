from veritas_id import healthcheck


def test_healthcheck() -> None:
    assert healthcheck() == "ok"
